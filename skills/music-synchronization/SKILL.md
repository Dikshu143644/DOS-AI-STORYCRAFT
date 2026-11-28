---
name: music-synchronization
description: Beat-grid extraction, procedural underscore synthesis, BPM-locked cut/motion alignment, dialogue-triggered sidechain ducking, and EBU R128 (-14 LUFS) stereo audio mastering.
tools:
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`music-synchronization` scores, aligns, ducks, and masters the musical underscore for every production. It extracts beat grids (`BPM`, downbeats, phrase bars) from existing music tracks—or synthesizes mood-matched procedural stems (`ambient_pad`, `cinematic_pulse`, `upbeat_synth`, `playful_marimba`) in Python—aligns visual cuts and motion-graphic hits to musical downbeats, applies smooth dialogue-triggered ducking (`-6 dB` to `-10 dB`), and masters the final A/V mix to **-14 LUFS integrated / -1.0 dBTP**.

## Tools & Dependencies

- **Python 3.11+**: `numpy`, `scipy.signal` (onset strength envelope, autocorrelation BPM estimation, ADSR chord/arpeggio synthesis), `wave`.
- **FFmpeg**: `sidechaincompress` (music ducking under `dialogue_stem`), `loudnorm=I=-14:TP=-1.0:LRA=11` (two-pass or single-pass EBU R128 mastering), `afade` intro/outro tails.

## Workflow

1. **Determine Tempo & Beat Grid (`beat_grid.json`)**:
   - If an external `.wav`/`.mp3` score is provided: compute spectral flux onset envelope and dominant BPM (`60`–`160 BPM`), emitting exact `beat_times_sec` and `downbeat_times_sec` (every 4th beat).
   - If generating procedural underscore: choose key, mode (major/minor/dorian), and BPM from `SceneSpec.mood` (`comedy -> 118 BPM major`, `noir/scifi -> 88 BPM minor`, `anime/action -> 132 BPM`), synthesizing warm pad + bass pulse + gentle percussion aligned cleanly to exact `target_duration_sec`.
2. **Snap Visual Cuts & Kinetic Beats**:
   - Export `beat_grid.json` for `video-editing` and `motion-graphics` so major scene cuts snap within `+/- 1` frame (`41 ms`) of a musical beat/downbeat.
3. **Sidechain Ducking Under Dialogue**:
   - Route `dialogue_stem.wav` as sidechain key into FFmpeg `sidechaincompress` on `music_stem.wav` (`threshold=0.04:ratio=4:attack=80:release=450:makeup=1`) so music smoothly dips `-7 dB` during speech and swells back naturally in pauses.
4. **Combine Stems & Master to `-14 LUFS`**:
   - Mix `dialogue` (`-16 LUFS`), `sfx` (`-20 LUFS`), and ducked `music` (`-22 LUFS` under voice / `-16 LUFS` solo), apply `afade=t=out` tail (`0.8s`), and run FFmpeg `loudnorm` to `-14 LUFS`, `-1.0 dBTP`.
5. **Measure & Verify Loudness**:
   - Run `ffmpeg -af loudnorm=print_format=json` to confirm integrated loudness (`[-15.0, -13.0] LUFS`) and True Peak (`<= -1.0 dBTP`).

## Examples

### Example 1: FFmpeg Sidechain Music Ducking + EBU R128 `-14 LUFS` Master Mix
```bash
ffmpeg -y -i dialogue_stem.wav -i music_stem.wav -i sfx_stem.wav \
  -filter_complex "\
    [1:a]asplit=2[m_sc][m_raw]; \
    [0:a]asplit=2[d_mix][d_key]; \
    [m_sc][d_key]sidechaincompress=threshold=0.03:ratio=4.5:attack=60:release=420[m_ducked]; \
    [d_mix][m_ducked][2:a]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=9[master]" \
  -map "[master]" -ar 48000 -ac 2 master_audio.wav
```

## Input / Output Formats

- **Inputs**: `dialogue_stem.wav`, `sfx_stem.wav`, optional external `music.wav`/`.mp3`, `SceneSpec` (`mood`, `duration_sec`).
- **Outputs**: `beat_grid.json` (`bpm`, `beats_sec`, `downbeats_sec`), `music_stem.wav`, `master_audio.wav` (`-14 LUFS`, `48 kHz` stereo).

## Quality Standards

- **Integrated Loudness**: Final master within `-14.0 +/- 1.0 LUFS` (streaming broadcast standard).
- **True Peak Ceiling**: `<= -1.0 dBTP` (zero inter-sample clipping).
- **Dialogue Clarity**: Music-to-dialogue ratio `<= -8 dB` while speech is active.
- **Clean Outro**: Music resolves on tonic chord or fades smoothly (`>= 0.75s` tail) with zero abrupt mid-bar chop.

## Error Handling

- **Silent Dialogue Stem (Instrumental / No-Voice Project)**: Bypass `sidechaincompress` cleanly and raise music bed to `-15 LUFS` so underscore fills the mix properly.
- **Music Track Shorter Than Video**: Loop an exact bar-aligned segment (`crossfade` at beat boundary) or extend final pad chord tail via `afade` + reverb tail.
- **BPM Estimator Ambiguity (Half/Double-Time)**: Constrain search window to `[70, 150] BPM` biased by workflow energy.

## Reference Documentation

- `skills/dialogue-generation/SKILL.md`
- `skills/sound-effects/SKILL.md`
- `skills/video-editing/SKILL.md`
