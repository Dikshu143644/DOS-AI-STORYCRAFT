"""Audio synthesis adapter: Edge-TTS speech, pure-NumPy SFX & music beds, LUFS mastering, and visemes."""

from __future__ import annotations

import asyncio
import math
import re
import threading
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter
from dos_storycraft.integrations.ffmpeg_adapter import FFmpegAdapter


def _write_wav_stereo(path: Path, stereo: np.ndarray, sample_rate: int = 44100) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(stereo, dtype=np.float32)
    if arr.ndim == 1:
        arr = np.stack([arr, arr], axis=1)
    elif arr.shape[0] == 2 and arr.shape[1] != 2:
        arr = arr.T
    arr = np.clip(arr, -0.99, 0.99)
    pcm = (arr * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    return path


def _read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    if sampwidth == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sampwidth == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sampwidth == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, sr


def _soft_limit_and_normalize(stereo: np.ndarray, target_lufs: float = -14.0) -> np.ndarray:
    """Soft-limit peaks and RMS-normalize stereo signal to approximate LUFS loudness."""
    arr = np.asarray(stereo, dtype=np.float32)
    if arr.size == 0:
        return arr

    # Remove DC offset & cap quiet-passage noise amplification
    arr = arr - np.mean(arr, axis=0, keepdims=True)
    rms = float(np.sqrt(np.mean(arr * arr)))
    if rms > 1e-5:
        target_rms = 10.0 ** ((target_lufs + 0.691) / 20.0)
        gain = min(5.0, target_rms / rms)
        arr = arr * gain

    # Smooth tanh soft limiter
    arr = np.tanh(arr * 1.15) * 0.92
    peak = float(np.max(np.abs(arr)))
    if peak > 0.96:
        arr = arr * (0.96 / peak)
    return arr


def _run_coro_sync(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
        result_box: Dict[str, Any] = {}
        err_box: Dict[str, BaseException] = {}

        def _runner() -> None:
            try:
                result_box["val"] = asyncio.run(coro)
            except BaseException as exc:  # noqa: BLE001
                err_box["err"] = exc

        t = threading.Thread(target=_runner, daemon=True)
        t.start()
        t.join(timeout=60)
        if "err" in err_box:
            raise err_box["err"]
        return result_box.get("val")
    except RuntimeError:
        return asyncio.run(coro)


def _format_srt_ts(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hrs = ms // 3_600_000
    ms %= 3_600_000
    mins = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    rem = ms % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{rem:03d}"


def write_srt_entries(entries: Sequence[Dict[str, Any]], srt_path: Path | str) -> Path:
    """Write pre-timed SRT caption entries [{start_sec, end_sec, text}, ...]."""
    out = Path(srt_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines: List[str] = []
    for idx, item in enumerate(entries, start=1):
        txt = str(item.get("text", "")).strip()
        if not txt:
            continue
        t0 = max(0.0, float(item.get("start_sec", 0.0)))
        t1 = max(t0 + 0.25, float(item.get("end_sec", t0 + 2.0)))
        lines.append(f"{idx}\n{_format_srt_ts(t0)} --> {_format_srt_ts(t1)}\n{txt}\n")
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _write_srt_from_text(text: str, duration_sec: float, srt_path: Path) -> Path:
    words = [w for w in text.strip().split() if w]
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    if not words:
        srt_path.write_text("", encoding="utf-8")
        return srt_path
    chunk_size = 7
    chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
    per = max(0.8, duration_sec / max(1, len(chunks)))
    lines: List[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        start_t = (idx - 1) * per
        end_t = min(duration_sec, idx * per)
        lines.append(f"{idx}\n{_format_srt_ts(start_t)} --> {_format_srt_ts(end_t)}\n{chunk}\n")
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def _generate_offline_formant_narrator(
    text: str,
    output_wav: Path,
    duration_sec: Optional[float] = None,
    sample_rate: int = 44100,
) -> Path:
    """Offline fallback: pleasant syllabic formant + warm chime speech-cadence bed."""
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    est_dur = duration_sec if duration_sec and duration_sec > 0.3 else max(1.6, len(words) * 0.36 + 0.5)
    n_samples = int(round(est_dur * sample_rate))
    t = np.linspace(0.0, est_dur, n_samples, endpoint=False, dtype=np.float32)

    out = np.zeros(n_samples, dtype=np.float32)
    syllables = max(2, sum(max(1, len(re.findall(r"[aeiouyAEIOUY]+", w))) for w in words) if words else 4)
    step = (est_dur * 0.86) / syllables
    rng = np.random.default_rng(abs(hash(text)) % (2**31))

    for i in range(syllables):
        t0 = 0.12 + i * step
        dur = min(step * 0.82, 0.24)
        idx0 = int(t0 * sample_rate)
        idx1 = min(n_samples, int((t0 + dur) * sample_rate))
        if idx1 <= idx0:
            continue
        seg_t = t[idx0:idx1] - t0
        env = np.sin(np.pi * np.clip(seg_t / max(1e-4, dur), 0.0, 1.0)) ** 1.3
        f0 = 155.0 + 38.0 * math.sin(i * 0.7) + float(rng.uniform(-8, 12))
        f1 = 520.0 + 180.0 * math.sin(i * 1.1)
        f2 = 1480.0 + 320.0 * math.cos(i * 0.9)
        sig = (
            0.48 * np.sin(2.0 * np.pi * f0 * seg_t)
            + 0.30 * np.sin(2.0 * np.pi * f1 * seg_t)
            + 0.14 * np.sin(2.0 * np.pi * f2 * seg_t)
        )
        out[idx0:idx1] += env * sig * 0.45

    stereo = np.stack([out, out], axis=1)
    stereo = _soft_limit_and_normalize(stereo, target_lufs=-16.0)
    return _write_wav_stereo(output_wav, stereo, sample_rate=sample_rate)


def _butter_lowpass_1pole(x: np.ndarray, cutoff_hz: float, sr: int) -> np.ndarray:
    """Pure-NumPy single-pole low-pass filter using FFT/cumulative smoothing or block IIR."""
    dt = 1.0 / sr
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    alpha = dt / (rc + dt)
    # Vectorized FFT spectral roll-off (fast and zero scipy dependency)
    freqs = np.fft.rfftfreq(len(x), d=dt)
    spec = np.fft.rfft(x)
    gain = 1.0 / np.sqrt(1.0 + (freqs / max(20.0, cutoff_hz)) ** 2)
    # Blend alpha slightly to avoid ringing
    gain = gain * (1.0 - 0.05 * alpha)
    return np.fft.irfft(spec * gain, n=len(x)).astype(np.float32)


def generate_sfx(
    cue: str,
    output_wav: Path | str,
    duration_sec: float = 1.5,
    sample_rate: int = 44100,
) -> Path:
    """Synthesize zero-noise harmonic & modal stereo SFX using pure NumPy."""
    out = Path(output_wav)
    dur = max(0.25, float(duration_sec))
    n = int(round(dur * sample_rate))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    rng = np.random.default_rng(abs(hash(cue)) % (2**31))
    key = cue.lower().strip()

    if "wind" in key or "breeze" in key:
        sway = 0.45 + 0.55 * np.sin(2.0 * np.pi * (0.42 / max(0.5, dur * 0.5)) * t + 0.3) ** 2
        env = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (dur - t) / 0.25)
        pad_l = 0.38 * np.sin(2.0 * np.pi * 146.83 * t) + 0.24 * np.sin(2.0 * np.pi * 220.0 * t + 0.4)
        pad_r = 0.38 * np.sin(2.0 * np.pi * 147.2 * t) + 0.24 * np.sin(2.0 * np.pi * 293.66 * t + 0.9)
        left = pad_l * sway * env * 0.55
        right = pad_r * sway * env * 0.55
    elif "rain" in key or "water" in key:
        droplets_l = np.zeros(n, dtype=np.float32)
        droplets_r = np.zeros(n, dtype=np.float32)
        scale_notes = [587.33, 659.25, 783.99, 987.77, 1174.66]
        for k in range(max(4, int(dur * 10))):
            pos = int(rng.integers(0, max(1, n - 1800)))
            dt = np.arange(1600, dtype=np.float32) / sample_rate
            f = scale_notes[k % len(scale_notes)]
            drop = np.exp(-dt * 24.0) * np.sin(2.0 * np.pi * (f + 160.0 * np.exp(-dt * 40.0)) * dt) * 0.28
            pan = float(rng.uniform(0.2, 0.8))
            droplets_l[pos : pos + 1600] += drop * (1.0 - pan)
            droplets_r[pos : pos + 1600] += drop * pan
        env = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (dur - t) / 0.15)
        left = droplets_l * env
        right = droplets_r * env
    elif "fire" in key or "crackle" in key or "torch" in key:
        warm = 0.22 * np.sin(2.0 * np.pi * 82.41 * t) + 0.14 * np.sin(2.0 * np.pi * 123.47 * t)
        crackles_l = np.zeros(n, dtype=np.float32)
        crackles_r = np.zeros(n, dtype=np.float32)
        for _ in range(max(4, int(dur * 10))):
            pos = int(rng.integers(0, max(1, n - 900)))
            dt = np.arange(800, dtype=np.float32) / sample_rate
            f_pop = float(rng.uniform(520.0, 980.0))
            pop = np.exp(-dt * 42.0) * np.sin(2.0 * np.pi * f_pop * dt) * float(rng.uniform(0.18, 0.38))
            pan = float(rng.uniform(0.25, 0.75))
            crackles_l[pos : pos + 800] += pop * (1.0 - pan)
            crackles_r[pos : pos + 800] += pop * pan
        env = np.minimum(1.0, t / 0.12) * np.minimum(1.0, (dur - t) / 0.18)
        left = (warm + crackles_l) * env
        right = (warm + crackles_r) * env
    elif "chime" in key or "magic" in key or "sparkle" in key or "twinkle" in key:
        notes = [523.25, 659.25, 783.99, 1046.5, 1318.5]
        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        for idx, freq in enumerate(notes):
            t0 = idx * dur * 0.13
            mask = t >= t0
            dt = np.maximum(0.0, t - t0)
            tone = np.where(mask, np.exp(-dt * 3.6) * np.minimum(1.0, dt / 0.008) * (np.sin(2.0 * np.pi * freq * dt) + 0.25 * np.sin(4.0 * np.pi * freq * dt)), 0.0)
            pan = 0.28 + 0.44 * (idx / max(1, len(notes) - 1))
            left += tone * (1.0 - pan) * 0.46
            right += tone * pan * 0.46
    elif "whoosh" in key or "riser" in key or "swoosh" in key:
        # Clean harmonic stereo filter sweep (zero hiss)
        bell = (np.sin(np.pi * (t / dur)) ** 1.7) * np.minimum(1.0, t / 0.04)
        freq_l = 95.0 + 320.0 * (t / dur) ** 1.8
        freq_r = 96.5 + 324.0 * (t / dur) ** 1.8
        phase_l = 2.0 * np.pi * np.cumsum(freq_l) / sample_rate
        phase_r = 2.0 * np.pi * np.cumsum(freq_r) / sample_rate
        left = (0.62 * np.sin(phase_l) + 0.25 * np.sin(2.0 * phase_l)) * bell
        right = (0.62 * np.sin(phase_r) + 0.25 * np.sin(2.0 * phase_r)) * bell
    elif "clock" in key or "gear" in key or "tick" in key:
        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        tick_step = 0.25
        for k in range(max(1, int(dur / tick_step))):
            pos = int(k * tick_step * sample_rate)
            seg_len = min(n - pos, int(0.08 * sample_rate))
            if seg_len <= 8:
                continue
            dt = np.arange(seg_len, dtype=np.float32) / sample_rate
            f_click = 1320.0 if k % 2 == 0 else 1046.5
            tick = np.minimum(1.0, dt / 0.003) * np.exp(-dt * 68.0) * (np.sin(2.0 * np.pi * f_click * dt) + 0.4 * np.sin(2.0 * np.pi * 440.0 * dt))
            pan = 0.38 if k % 2 == 0 else 0.62
            left[pos : pos + seg_len] += tick * (1.0 - pan) * 0.85
            right[pos : pos + seg_len] += tick * pan * 0.85
        brass = np.sin(2.0 * np.pi * 110.0 * t) * 0.12 * np.minimum(1.0, t / 0.08) * np.minimum(1.0, (dur - t) / 0.08)
        left += brass
        right += brass
    elif "stone" in key or "gate" in key or "rumble" in key:
        freq = 82.0 * np.exp(-t * 1.3) + 38.0
        phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
        env = np.minimum(1.0, t / 0.14) * np.minimum(1.0, (dur - t) / 0.22)
        fifth = np.sin(phase * 1.5) * 0.35
        warm_harmonic = np.sin(phase * 2.0) * 0.18
        left = (np.sin(phase) * 0.68 + fifth + warm_harmonic) * env
        right = (np.sin(phase + 0.12) * 0.68 + fifth + warm_harmonic) * env
    elif "boom" in key or "impact" in key or "thunder" in key:
        freq = 115.0 * np.exp(-t * 4.2) + 38.0
        phase = 2.0 * np.pi * np.cumsum(freq) / sample_rate
        env = np.exp(-t * 2.5) * np.minimum(1.0, t / 0.012)
        sub_body = np.sin(phase) * 0.78 + np.sin(phase * 1.5) * 0.22
        left = sub_body * env
        right = sub_body * env
    elif "ambience" in key or "room" in key:
        env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, (dur - t) / 0.35)
        drone = 0.22 * np.sin(2.0 * np.pi * 110.0 * t) + 0.16 * np.sin(2.0 * np.pi * 164.81 * t) + 0.10 * np.sin(2.0 * np.pi * 246.94 * t)
        left = drone * env
        right = (drone * 0.96 + 0.08 * np.sin(2.0 * np.pi * 220.0 * t)) * env
    else:
        env = np.exp(-t * 3.4) * np.minimum(1.0, t / 0.025)
        left = (0.52 * np.sin(2.0 * np.pi * 261.63 * t) + 0.26 * np.sin(2.0 * np.pi * 523.25 * t)) * env
        right = (0.52 * np.sin(2.0 * np.pi * 261.63 * t + 0.15) + 0.26 * np.sin(2.0 * np.pi * 392.0 * t)) * env

    # Strict de-hiss safety fade & lowpass < 7.5kHz on synthetic SFX
    fade_edge = np.minimum(1.0, t / 0.025) * np.minimum(1.0, (dur - t) / 0.03)
    left = _butter_lowpass_1pole(left * fade_edge, 7500.0, sample_rate)
    right = _butter_lowpass_1pole(right * fade_edge, 7500.0, sample_rate)
    target_db = -24.0 if ("ambience" in key or "room" in key) else -17.0
    stereo = _soft_limit_and_normalize(np.stack([left, right], axis=1), target_lufs=target_db)
    return _write_wav_stereo(out, stereo, sample_rate=sample_rate)


def generate_music_bed(
    mood: str,
    output_wav: Path | str,
    duration_sec: float = 10.0,
    sample_rate: int = 44100,
    bpm: int = 92,
) -> Path:
    """Generate procedural stereo cinematic music bed (pads + arpeggio + sub-bass pulse)."""
    out = Path(output_wav)
    dur = max(1.0, float(duration_sec))
    n = int(round(dur * sample_rate))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)

    mood_l = mood.lower()
    if "scifi" in mood_l or "cyber" in mood_l or "tech" in mood_l:
        chords = [[110.0, 164.81, 220.0, 293.66], [98.0, 146.83, 196.0, 261.63]]
    elif "upbeat" in mood_l or "comedy" in mood_l or "bright" in mood_l:
        chords = [[130.81, 196.0, 261.63, 329.63], [146.83, 220.0, 293.66, 369.99]]
    elif "epic" in mood_l or "dramatic" in mood_l or "action" in mood_l:
        chords = [[87.31, 130.81, 174.61, 261.63], [98.0, 146.83, 196.0, 293.66]]
    else:
        # Warm emotional cinematic progression (Am9 -> Fmaj7 -> Cmaj7 -> G6)
        chords = [
            [110.0, 164.81, 220.0, 261.63, 329.63],
            [87.31, 130.81, 174.61, 220.0, 261.63],
            [130.81, 196.0, 246.94, 329.63, 392.0],
            [98.0, 146.83, 196.0, 246.94, 329.63],
        ]

    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)
    beat_sec = 60.0 / max(50, bpm)
    bar_sec = beat_sec * 4.0

    # Warm pad + sub bass per chord bar
    num_bars = max(1, int(math.ceil(dur / bar_sec)))
    for b in range(num_bars):
        t0 = b * bar_sec
        t1 = min(dur, (b + 1) * bar_sec)
        i0 = int(t0 * sample_rate)
        i1 = int(t1 * sample_rate)
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - t0
        seg_dur = t1 - t0
        env = np.minimum(1.0, seg_t / 0.35) * np.minimum(1.0, (seg_dur - seg_t) / 0.35)
        chord = chords[b % len(chords)]

        pad_l = np.zeros(i1 - i0, dtype=np.float32)
        pad_r = np.zeros(i1 - i0, dtype=np.float32)
        for freq in chord:
            pad_l += np.sin(2.0 * np.pi * (freq * 0.998) * seg_t) * 0.16
            pad_r += np.sin(2.0 * np.pi * (freq * 1.002) * seg_t) * 0.16
        # Sub-bass pulse
        bass_f = chord[0] * 0.5
        pulse = 0.65 + 0.35 * np.sin(2.0 * np.pi * (1.0 / beat_sec) * seg_t)
        bass = np.sin(2.0 * np.pi * bass_f * seg_t) * pulse * 0.28

        left[i0:i1] += (pad_l + bass) * env
        right[i0:i1] += (pad_r + bass) * env

    # Delicate piano / harp arpeggio notes on eighth-note grid
    step_sec = beat_sec * 0.5
    n_notes = int(dur / step_sec)
    for k in range(n_notes):
        t0 = k * step_sec
        bar_idx = int(t0 / bar_sec)
        chord = chords[bar_idx % len(chords)]
        freq = chord[(k % len(chord))] * 2.0
        i0 = int(t0 * sample_rate)
        note_len = min(n - i0, int(1.4 * sample_rate))
        if note_len <= 10:
            continue
        dt = np.arange(note_len, dtype=np.float32) / sample_rate
        n_env = np.minimum(1.0, dt / 0.012) * np.exp(-dt * 2.6)
        tone = (np.sin(2.0 * np.pi * freq * dt) + 0.25 * np.sin(4.0 * np.pi * freq * dt)) * n_env * 0.22
        pan = 0.3 + 0.4 * ((k % 4) / 3.0)
        left[i0 : i0 + note_len] += tone * (1.0 - pan)
        right[i0 : i0 + note_len] += tone * pan

    fade = np.minimum(1.0, t / 0.4) * np.minimum(1.0, (dur - t) / 0.6)
    stereo = np.stack([left * fade, right * fade], axis=1)
    stereo = _soft_limit_and_normalize(stereo, target_lufs=-18.0)
    return _write_wav_stereo(out, stereo, sample_rate=sample_rate)


def mix_audio_tracks(
    tracks: Sequence[Dict[str, Any]],
    output_wav: Path | str,
    duration_sec: float,
    sample_rate: int = 44100,
    target_lufs: float = -14.0,
) -> Path:
    """Mix dialogue, SFX, and music WAV tracks with auto-ducking and -14 LUFS mastering."""
    out = Path(output_wav)
    dur = max(0.5, float(duration_sec))
    n = int(round(dur * sample_rate))
    mix = np.zeros((n, 2), dtype=np.float32)
    dialogue_mask = np.zeros(n, dtype=np.float32)

    # First pass: locate dialogue energy for gentle music ducking
    loaded: List[tuple[Dict[str, Any], np.ndarray]] = []
    for tr in tracks:
        p = Path(tr["path"])
        if not p.exists():
            continue
        mono, sr = _read_wav_mono(p)
        if sr != sample_rate and len(mono) > 1:
            old_idx = np.linspace(0.0, len(mono) - 1, len(mono), dtype=np.float32)
            new_len = int(round(len(mono) * (sample_rate / sr)))
            new_idx = np.linspace(0.0, len(mono) - 1, max(1, new_len), dtype=np.float32)
            mono = np.interp(new_idx, old_idx, mono).astype(np.float32)
        loaded.append((tr, mono))
        if tr.get("role", "") == "dialogue":
            offset = int(round(float(tr.get("start_sec", 0.0)) * sample_rate))
            end = min(n, offset + len(mono))
            if end > offset and offset >= 0:
                dialogue_mask[offset:end] = np.maximum(dialogue_mask[offset:end], np.abs(mono[: end - offset]))

    # Smooth ducking envelope (1.0 when silent, ~0.38 during dialogue)
    if np.max(dialogue_mask) > 0.01:
        win = max(1, int(0.18 * sample_rate))
        kernel = np.ones(win, dtype=np.float32) / win
        smooth_speech = np.convolve(dialogue_mask, kernel, mode="same")
        duck_env = np.clip(1.0 - smooth_speech * 3.5, 0.35, 1.0)
    else:
        duck_env = np.ones(n, dtype=np.float32)

    for tr, mono in loaded:
        gain = float(tr.get("gain", 1.0))
        pan = float(tr.get("pan", 0.5))  # 0.0 left .. 1.0 right
        role = tr.get("role", "sfx")
        offset = max(0, int(round(float(tr.get("start_sec", 0.0)) * sample_rate)))
        avail = min(n - offset, len(mono))
        if avail <= 0:
            continue
        seg = mono[:avail] * gain
        if role == "music":
            seg = seg * duck_env[offset : offset + avail]
        l_gain = math.cos(pan * math.pi * 0.5)
        r_gain = math.sin(pan * math.pi * 0.5)
        mix[offset : offset + avail, 0] += seg * l_gain * 1.25
        mix[offset : offset + avail, 1] += seg * r_gain * 1.25

    mastered = _soft_limit_and_normalize(mix, target_lufs=target_lufs)
    return _write_wav_stereo(out, mastered, sample_rate=sample_rate)


def _char_to_viseme(ch: str) -> str:
    c = ch.lower()
    if c in ("p", "b", "m"):
        return "A"  # Closed bilabial
    if c in ("f", "v"):
        return "F"  # Lower lip under teeth
    if c in ("o", "u", "w", "q"):
        return "E"  # Rounded O/U
    if c in ("a",):
        return "D"  # Wide open AH
    if c in ("e", "i", "y"):
        return "C"  # Mid-open EE/EH
    if c in ("l", "r"):
        return "H"  # Tongue tip / liquid
    if c in ("c", "d", "g", "k", "n", "s", "t", "x", "z", "j"):
        return "B"  # Consonant teeth together
    return "C"


def extract_viseme_timeline(
    wav_path: Path | str,
    text: str = "",
    fps: int = 24,
) -> List[Dict[str, Any]]:
    """Extract frame-accurate Preston Blair viseme cues (A-H, X) from WAV amplitude envelopes."""
    p = Path(wav_path)
    if not p.exists():
        return []
    mono, sr = _read_wav_mono(p)
    if len(mono) == 0:
        return []

    dur = len(mono) / sr
    total_frames = max(1, int(round(dur * fps)))
    samples_per_frame = max(1, int(sr / max(1, fps)))
    peak = max(1e-5, float(np.max(np.abs(mono))))
    norm = np.abs(mono) / peak

    letters = [ch for ch in text if ch.isalpha()] or list("aeiobmpfl")
    timeline: List[Dict[str, Any]] = []
    active_idx = 0

    for frame_idx in range(total_frames):
        s0 = frame_idx * samples_per_frame
        s1 = min(len(norm), s0 + samples_per_frame)
        seg = norm[s0:s1] if s1 > s0 else np.array([0.0], dtype=np.float32)
        rms = float(np.sqrt(np.mean(seg * seg)))

        if rms < 0.045:
            viseme = "X"  # Rest / closed
        else:
            # Blend phonetic cue from text with acoustic energy so wide syllables map to D/C
            base_v = _char_to_viseme(letters[active_idx % len(letters)])
            if rms > 0.42 and base_v in ("B", "C"):
                viseme = "D"
            elif rms < 0.14 and base_v == "D":
                viseme = "C"
            else:
                viseme = base_v
            active_idx += 1

        timeline.append(
            {
                "frame": frame_idx,
                "time_sec": round(frame_idx / max(1, fps), 4),
                "viseme": viseme,
                "energy": round(rms, 4),
            }
        )
    return timeline


class AudioAdapter(SoftwareAdapter):
    """Unified audio engine: Edge-TTS speech (with offline fallback), procedural SFX/music, and visemes."""

    adapter_id = "audio"
    name = "Edge-TTS & NumPy Procedural Audio"
    category = "audio_tts_sfx"

    def probe(self) -> AdapterStatus:
        edge_ok = False
        try:
            import edge_tts  # type: ignore  # noqa: F401

            edge_ok = True
        except Exception:
            edge_ok = False

        caps = [
            AdapterCapability(
                name="synthesize_speech",
                description="Neural TTS via Edge-TTS with automatic offline formant narrator fallback",
                supported_formats=["wav", "mp3", "srt"],
                native_execution=edge_ok,
            ),
            AdapterCapability(
                name="generate_sfx",
                description="Pure-NumPy procedural SFX synthesis (wind, rain, fire, chimes, whoosh, boom)",
                supported_formats=["wav"],
                native_execution=True,
            ),
            AdapterCapability(
                name="generate_music_bed",
                description="Multi-layer procedural stereo music beds with pads, arpeggios, and bass",
                supported_formats=["wav"],
                native_execution=True,
            ),
            AdapterCapability(
                name="extract_viseme_timeline",
                description="Preston Blair A-H/X lip-sync viseme timeline synced to audio amplitude",
                supported_formats=["json"],
                native_execution=True,
            ),
        ]
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if edge_ok else "fallback",
            version=f"numpy-{np.__version__}",
            capabilities=caps,
            notes="Edge-TTS available for online neural voices; pure-NumPy studio always available offline.",
        )

    def synthesize_speech(
        self,
        text: str,
        output_path: Path | str,
        voice: str = "en-US-AriaNeural",
        rate: str = "+0%",
        pitch: str = "+0Hz",
        duration_sec: Optional[float] = None,
        allow_offline_fallback: bool = True,
    ) -> Dict[str, Any]:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        srt_path = out.with_suffix(".srt")
        used_mode = "edge_tts"

        try:
            import edge_tts  # type: ignore

            mp3_tmp = out if out.suffix.lower() == ".mp3" else out.with_suffix(".tmp.mp3")

            async def _run_tts() -> None:
                comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
                await comm.save(str(mp3_tmp))

            _run_coro_sync(_run_tts())
            if not mp3_tmp.exists() or mp3_tmp.stat().st_size == 0:
                raise RuntimeError("Edge-TTS returned empty audio output")

            if out.suffix.lower() == ".wav":
                ff = FFmpegAdapter().executable()
                import subprocess

                proc = subprocess.run(
                    [str(ff), "-y", "-hide_banner", "-i", str(mp3_tmp), "-ar", "44100", "-ac", "2", str(out)],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                mp3_tmp.unlink(missing_ok=True)
                if proc.returncode != 0:
                    raise RuntimeError(f"FFmpeg MP3->WAV conversion failed: {proc.stderr[-500:]}")
        except Exception as exc:
            if not allow_offline_fallback:
                raise
            used_mode = f"offline_fallback ({type(exc).__name__})"
            wav_target = out if out.suffix.lower() == ".wav" else out.with_suffix(".wav")
            _generate_offline_formant_narrator(text=text, output_wav=wav_target, duration_sec=duration_sec)
            if out.suffix.lower() != ".wav":
                ff = FFmpegAdapter().executable()
                import subprocess

                subprocess.run(
                    [str(ff), "-y", "-hide_banner", "-i", str(wav_target), str(out)],
                    capture_output=True,
                    timeout=30,
                )

        # Determine exact audio duration
        actual_dur = duration_sec or 2.0
        if out.suffix.lower() == ".wav" and out.exists():
            mono, sr = _read_wav_mono(out)
            actual_dur = round(len(mono) / max(1, sr), 3)
        else:
            info = FFmpegAdapter().probe_media(out)
            if info.get("duration_sec"):
                actual_dur = float(info["duration_sec"])

        _write_srt_from_text(text=text, duration_sec=actual_dur, srt_path=srt_path)
        return {
            "audio_path": str(out),
            "srt_path": str(srt_path),
            "mode": used_mode,
            "voice": voice,
            "duration_sec": actual_dur,
        }

    def generate_sfx(self, cue: str, output_wav: Path | str, duration_sec: float = 1.5) -> Path:
        return generate_sfx(cue=cue, output_wav=output_wav, duration_sec=duration_sec)

    def generate_music_bed(
        self,
        mood: str,
        output_wav: Path | str,
        duration_sec: float = 10.0,
        bpm: int = 92,
    ) -> Path:
        return generate_music_bed(mood=mood, output_wav=output_wav, duration_sec=duration_sec, bpm=bpm)

    def mix_tracks(
        self,
        tracks: Sequence[Dict[str, Any]],
        output_wav: Path | str,
        duration_sec: float,
        target_lufs: float = -14.0,
    ) -> Path:
        return mix_audio_tracks(tracks=tracks, output_wav=output_wav, duration_sec=duration_sec, target_lufs=target_lufs)

    def extract_viseme_timeline(self, wav_path: Path | str, text: str = "", fps: int = 24) -> List[Dict[str, Any]]:
        return extract_viseme_timeline(wav_path=wav_path, text=text, fps=fps)
