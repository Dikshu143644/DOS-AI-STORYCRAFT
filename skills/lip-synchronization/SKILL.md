---
name: lip-synchronization
description: Audio-driven phoneme-to-viseme alignment using Preston Blair mouth shapes (A-H, X), forced alignment / Rhubarb-compatible JSON cues, 2-frame anticipation lead, and 2D/3D mouth swapping.
tools:
  - python
  - ffmpeg
  - blender
  - chromium
version: "1.0.0"
---

## Overview

`lip-synchronization` converts dialogue WAV audio + transcript text into frame-accurate mouth animation using the industry-standard **Preston Blair 9-viseme set (`A, B, C, D, E, F, G, H, X`)**. It supports forced-alignment phoneme timing, acoustic envelope / formant fallback when transcripts are absent, `1`–`2` frame visual anticipation (mouth forms shape ~`40 ms` before audible acoustic onset), and co-articulation smoothing so speech looks crisp rather than chattering wildly on every frame.

## Tools & Dependencies

- **Python 3.11+**: `wave` / `scipy.io.wavfile`, `numpy` (RMS envelope + zero-crossing rate / spectral centroid), `g2p_en` or ARPAbet phoneme dictionary, optional `rhubarb` CLI if installed.
- **Blender 5.1.2 (`bpy`)**: Drives 3D viseme shape keys (`viseme_A`..`viseme_X`) or Grease Pencil mouth layer switches.
- **Chromium / SVG**: Swaps `<g id="mouth_A">` .. `<g id="mouth_X">` visibility or morphs SVG mouth `<path>`.

## Workflow

1. **Ingest Dialogue Audio & Transcript**:
   - Load mono `16 kHz`–`48 kHz` WAV (`dialogue_<shot_id>.wav`) and optional word/phoneme timestamps from `dialogue-generation`.
2. **Map Phonemes to Preston Blair Visemes (`A-H, X`)**:
   - `A`: Closed lips (`P, B, M`)
   - `B`: Slightly open / clenched teeth (`K, S, T, D, Z, N, R, EE`)
   - `C`: Open medium (`EH, AE, ER`)
   - `D`: Wide open (`AA, AY, AW`)
   - `E`: Slightly rounded (`AO, OW`)
   - `F`: Puckered (`UW, W, OO`)
   - `G`: Lower lip under upper teeth (`F, V`)
   - `H`: Tongue visible (`L, TH, DH`)
   - `X`: Relaxed idle closed mouth (silence / pauses `>= 120 ms`)
3. **Apply Co-Articulation & Visual Anticipation**:
   - Shift viseme onset earlier by `1` frame (`~41 ms` at `24 fps`) so jaw opening leads sound perceptually.
   - Enforce minimum viseme hold `>= 2` frames (`83 ms`) on twos/normal dialogue (except plosives `A` before vowels, which may hold `1`–`2` frames) to eliminate hyperactive frame-by-frame chatter.
4. **Fallback Acoustic Formant Mode (No Transcript / Non-Speech)**:
   - When transcript alignment is unavailable, segment voiced frames via RMS energy (`> -34 dBFS`) and classify `A/X` (silence), `B` (high ZCR fricative), `C/D` (high low-band energy open vowel), `E/F` (mid-centroid rounded vowel).
5. **Export `viseme_track.json` & Drive Rig**:
   - Emit `[{"frame": int, "time_sec": float, "viseme": "A..H|X", "openness": float}]` and bind to 2D SVG mouth slots or 3D Blender shape keys.

## Examples

### Example 1: ARPAbet-to-Preston Blair Viseme Mapper & Co-Articulation Filter
```python
ARPABET_TO_BLAIR = {
    "P": "A", "B": "A", "M": "A",
    "K": "B", "G": "B", "S": "B", "Z": "B", "T": "B", "D": "B", "N": "B", "NG": "B", "R": "B", "IY": "B", "IH": "B", "Y": "B", "CH": "B", "JH": "B", "SH": "B", "ZH": "B", "HH": "B",
    "EH": "C", "AE": "C", "AH": "C", "EY": "C", "ER": "C",
    "AA": "D", "AY": "D", "AW": "D",
    "AO": "E", "OW": "E", "OY": "E",
    "UW": "F", "UH": "F", "W": "F",
    "F": "G", "V": "G",
    "L": "H", "TH": "H", "DH": "H",
    "SIL": "X", "SP": "X",
}

def collapse_short_visemes(frames: list[str], min_hold: int = 2) -> list[str]:
    """Suppress 1-frame chatter except essential bilabial plosives ('A')."""
    out = list(frames)
    for i in range(1, len(out) - 1):
        if out[i] != out[i - 1] and out[i] != out[i + 1] and out[i] != "A":
            out[i] = out[i - 1]
    return out
```

## Input / Output Formats

- **Inputs**: `dialogue_<shot_id>.wav`, optional `word_timestamps.json` / transcript text, target `fps`.
- **Outputs**: `viseme_track.json` (`fps`, `mouthCues`: `start`, `end`, `value` in `A-H, X`), per-frame mouth weights.

## Quality Standards

- **A/V Sync Precision**: Mouth closure on bilabials (`P/B/M` -> `A`) aligns within `+/- 1` frame (`<= 42 ms`) of acoustic burst.
- **No Chatter**: `< 5%` single-frame flicker outside `P/B/M` plosive closures.
- **Silence Discipline**: Pauses `>= 150 ms` settle cleanly to `X` (closed/relaxed), never frozen open.
- **Complete Coverage**: `viseme_track.json` covers `0` to `total_frames - 1` continuously.

## Error Handling

- **Silent or Empty Audio File**: Emit valid `X` idle visemes across full shot duration with info warning.
- **Sample Rate / Stereo Mismatch**: Downmix to mono `16000 Hz` in memory or via FFmpeg (`-ac 1 -ar 16000`) before envelope/formant analysis.
- **Unknown Phoneme Token**: Map unknown/unrecognized phonemes safely to `"C"` (neutral mid-open) rather than raising `KeyError`.

## Reference Documentation

- `skills/dialogue-generation/SKILL.md`
- `skills/facial-animation/SKILL.md`
- `skills/2d-character-animation/SKILL.md`
