---
name: dialogue-generation
description: Multi-character neural TTS voice acting, SSML prosody/emotion control, word-level timestamp extraction, loudness normalization (-16 LUFS dialogue stem), and offline voice synthesis fallback.
tools:
  - python
  - edge_tts
  - ffmpeg
version: "1.0.0"
---

## Overview

`dialogue-generation` synthesizes expressive, consistent character dialogue stems mapped directly to `CharacterBible.voice_profile`. It pairs neural TTS (`edge-tts` / local Piper/pyttsx3 fallback when offline) with SSML rate/pitch/style tuning, extracts exact word-boundary timestamps (`word_timestamps.json`) for kinetic captions and lip-sync, trims leading/trailing dead air, and levels speech cleanly (`-16 LUFS` stem before final `-14 LUFS` master mix).

## Tools & Dependencies

- **Python 3.11+**: `edge_tts` (`Communicate`, `SubMaker` / `WordBoundary` events), `pyttsx3` / `piper` (offline fallback), `wave`, `json`.
- **FFmpeg**: Trims silence (`silenceremove`), high-pass filters sub-80Hz rumble (`highpass=f=85`), compresses speech dynamics (`acompressor`), and converts MP3/OGG TTS output to `48 kHz` `16-bit`/`24-bit` PCM `.wav`.

## Workflow

1. **Resolve Voice Profile & Emotional Prosody**:
   - Look up `speaker_id` in `CharacterBible.voice_profile` (e.g., `en-US-AriaNeural`, `en-US-GuyNeural`, `en-GB-SoniaNeural`).
   - Adjust rate (`-10%` contemplative, `+8%` urgent) and pitch (`-4 Hz` to `+6 Hz`) based on `SceneSpec.mood`.
2. **Synthesize Speech + Capture Word Boundaries**:
   - Stream `edge_tts.Communicate(text, voice, rate=..., pitch=...)`, recording every `WordBoundary` (`offset`, `duration`, `text`) in seconds.
   - If network/API is unavailable, transparently fall back to local offline TTS (`pyttsx3` / SAPI5 on Windows) and estimate uniform syllable-weighted word boundaries.
3. **Clean & Normalize Dialogue Stem**:
   - Convert to `48000 Hz` mono WAV via FFmpeg: strip leading/trailing silence (`silenceremove=start_periods=1:start_threshold=-45dB`), apply `highpass=f=85`, and normalize dialogue stem to `-16 LUFS` (`loudnorm=I=-16:TP=-2.0:LRA=7`).
4. **Reconcile Duration with `ShotSpec`**:
   - Compare actual spoken duration `audio_dur` against `ShotSpec.duration_sec`. Leave `0.25s` breathing pad at head/tail; if `audio_dur > shot.duration_sec - 0.15`, signal `storyboarding` / `video-editing` to extend shot hold or speed up TTS rate (`<= +15%` max to avoid chipmunk artifacts).
5. **Register Dialogue Stem & Timestamps**:
   - Save `dialogue_<shot_id>.wav` and `word_timestamps_<shot_id>.json` in `AssetManager`.

## Examples

### Example 1: Async `edge-tts` Synthesis with Word-Boundary Capture & FFmpeg WAV Cleanup
```python
import asyncio
import edge_tts

async def synthesize_dialogue(text: str, voice: str, out_mp3: str) -> list[dict]:
    comm = edge_tts.Communicate(text, voice, rate="+0%", pitch="+0Hz")
    boundaries = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000.0
                dur = chunk["duration"] / 10_000_000.0
                boundaries.append({"word": chunk["text"], "start": round(start, 4), "end": round(start + dur, 4)})
    return boundaries
```

### Example 2: FFmpeg Speech Conditioning (`85 Hz` HPF + `-16 LUFS` Stem)
```bash
ffmpeg -y -i raw_tts.mp3 -af "highpass=f=85,silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-16:TP=-2.0:LRA=7" -ar 48000 -ac 1 dialogue_clean.wav
```

## Input / Output Formats

- **Inputs**: `ShotSpec` (`dialogue`, `speaker_id`, `duration_sec`), `CharacterBible` (`voice_profile`).
- **Outputs**: `48 kHz` mono PCM WAV (`dialogue_<shot_id>.wav`), `word_timestamps_<shot_id>.json`.

## Quality Standards

- **Intelligibility & Headroom**: Dialogue stem sits at `-16 LUFS +/- 1.0 LU`, True Peak `<= -2.0 dBTP`, zero clipping.
- **Voice Continuity**: Same `speaker_id` uses identical `voice_profile` across every scene.
- **Clean Silence Trimming**: Leading dead air `< 80 ms`; zero clipped first consonants (`silenceremove` threshold `<= -45 dB`).
- **Natural Pacing**: Speech rate constrained within `[-18%, +15%]` (`~135–175 WPM`).

## Error Handling

- **Offline / `edge-tts` Network Failure**: Catch `ClientError` / `aiohttp` timeout and automatically fall back to Windows SAPI5 (`pyttsx3`) or procedural formant placeholder with warning logged in `AgentResult`.
- **Dialogue Longer Than Shot**: Flag `duration_overrun_sec` so orchestrator extends `ShotSpec.duration_sec` before video render rather than truncating mid-sentence.
- **Empty / Punctuation-Only Line**: Skip TTS invocation and generate deterministic silent `0.5s` WAV pad.

## Reference Documentation

- `dos_storycraft/core/models.py` (`CharacterBible.voice_profile`, `ShotSpec.dialogue`)
- `skills/lip-synchronization/SKILL.md`
- `skills/music-synchronization/SKILL.md`
