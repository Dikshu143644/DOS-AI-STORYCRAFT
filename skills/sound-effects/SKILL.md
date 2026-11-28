---
name: sound-effects
description: Procedural Foley and SFX synthesis (whooshes, footsteps, impacts, UI chimes, ambient room tone/wind/rain) in Python/NumPy/SciPy and FFmpeg with exact frame-cue placement and panning.
tools:
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`sound-effects` designs and synthesizes royalty-free, frame-locked **Foley, hard SFX, UI chimes, and environmental ambience** directly from `ShotSpec.sfx_cues` using deterministic DSP (Digital Signal Processing) in Python (`numpy`/`scipy`) and FFmpeg `aevalsrc`/`anoisesrc` filtergraphs. Every visual event—footstep, door slam, laser beam, UI pop, wind gust—receives a tailored, band-shaped sound positioned accurately on the master timeline with stereo panning and headroom discipline.

## Tools & Dependencies

- **Python 3.11+**: `numpy`, `scipy.signal` (Butterworth bandpass/lowpass envelopes, ADSR shaping, FM/additive bell synthesis, pink/brown noise generators), `wave`.
- **FFmpeg**: Stereo `adelay`, `pan`, `amix`, `afade`, and `aevalsrc` / `anoisesrc` mixing.

## Workflow

1. **Extract Visual Impact & Ambience Cue Sheet**:
   - Parse `ShotSpec.sfx_cues` and animation telemetry (`foot_contact`, `smear_peak`, `impact_frame`) into timestamped cues (`time_sec`, `category`, `pan` in `[-0.8, +0.8]`, `gain_db`).
2. **Synthesize Continuous Ambient Bed**:
   - Generate non-loop-clicking ambient beds (`room_tone`, `forest_wind`, `rain`, `cyber_hum`) at `-32 LUFS` to `-26 LUFS` so cuts between dialogue never drop into jarring digital silence.
3. **Synthesize Transient Hard SFX & Foley**:
   - **Impacts / Footsteps**: Sub-bass sine pitch-drop (`140 Hz -> 42 Hz` in `70 ms`) + band-limited noise transient (`300 Hz–2500 Hz`, `25 ms` decay).
   - **Whooshes / Motion Swipes**: Stereo pink noise swept through a moving bandpass filter (`220 Hz -> 1800 Hz -> 350 Hz` synced to motion velocity curve).
   - **UI / Sci-Fi Chimes**: Harmonic sine/triangle triad (`C5-E5-G5` or fifths) with exponential `180 ms` release and zero zero-crossing click.
4. **Apply Stereo Panning & Frequency Carving**:
   - Pan off-center screen events (`pan = (x_norm - 0.5) * 1.4`), and carve `-3 dB` around `1.5 kHz–3.5 kHz` on loud ambience so dialogue stays crisp.
5. **Mix & Export SFX Stem**:
   - Render `48 kHz` stereo PCM WAV (`sfx_stem.wav`) aligned to exact video duration.

## Examples

### Example 1: Procedural Whoosh & Sub-Impact DSP Generator in Python
```python
import numpy as np
from scipy.signal import butter, sosfilt

def synth_impact(sr: int = 48000, dur: float = 0.35) -> np.ndarray:
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
    freq = 140.0 * np.exp(-t * 18.0) + 38.0
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    sub = np.sin(phase) * np.exp(-t * 11.0)
    rng = np.random.default_rng(7)
    noise = rng.normal(0.0, 1.0, size=t.shape)
    sos = butter(2, [250.0, 2200.0], btype="bandpass", fs=sr, output="sos")
    crack = sosfilt(sos, noise) * np.exp(-t * 32.0) * 0.55
    sig = 0.75 * sub + crack
    sig[:64] *= np.linspace(0.0, 1.0, 64)  # anti-click fade-in
    return np.clip(sig, -0.95, 0.95).astype(np.float32)
```

## Input / Output Formats

- **Inputs**: `SceneSpec[]` / `ShotSpec[]` (`sfx_cues`), optional `rig_telemetry.json` contact frames, total project duration.
- **Outputs**: Stereo `48 kHz` WAV (`sfx_stem.wav`), cue timing manifest (`sfx_cuesheet.json`).

## Quality Standards

- **Transient Sync**: Hard SFX peak aligns within `+/- 1` frame (`<= 41.6 ms`) of visual impact frame.
- **Zero Clicks / DC Offset**: Every synthesized clip begins/ends with `>= 2 ms` zero-crossing fade and `< 0.005` DC offset.
- **Headroom**: Individual SFX peaks stay `<= -3.0 dBFS` before master limiter.
- **Continuous Ambience**: Zero audible loop-seam pops across scene transitions (`>= 200 ms` crossfade).

## Error Handling

- **Unrecognized `sfx_cue` Label**: Map via keyword heuristics (`step|walk` -> footstep, `boom|hit|crash` -> impact, `whoosh|swipe|pan` -> whoosh, `beep|ui|click` -> ui_chime, default -> subtle_whoosh) rather than dropping cue.
- **Overlapping SFX Clipping**: Apply soft `tanh` saturation (`np.tanh(mix * 0.9)`) and per-event gain scaling when `> 4` simultaneous transients fire.
- **Sample Rate Mismatch**: Force `48000 Hz` stereo output on every exported WAV buffer.

## Reference Documentation

- `skills/music-synchronization/SKILL.md`
- `skills/dialogue-generation/SKILL.md`
- `skills/video-editing/SKILL.md`
