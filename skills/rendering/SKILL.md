---
name: rendering
description: Hardware-aware multi-format export pipeline managing QUALITY_PRESETS, Blender EEVEE/Workbench chunking, FFmpeg libx264/ProRes/WebM/GIF encoding, and ffprobe QA verification.
tools:
  - blender
  - ffmpeg
  - ffprobe
  - python
version: "1.0.0"
---

## Overview

`rendering` orchestrates final encoding and multi-format delivery across all DOS AI STORYCRAFT `QualityTier` presets (`draft`, `preview`, `standard`, `high`, `cinematic`). Guided by `ResourceManager` (`dos_storycraft/resources/manager.py`), it enforces 8 GB RAM concurrency limits, cleans up intermediate PNG/EXR caches safely after verification, encodes delivery masters (`MP4 H.264`, `ProRes 4444`, `WebM VP9`, `GIF`), and runs mandatory `ffprobe` media validation.

## Tools & Dependencies

- **FFmpeg & FFprobe**: Primary encoder and structural verifier (`-v error -show_format -show_streams -of json`).
- **Blender 5.1.2 (`bpy`)**: Frame-sequence renderer (`BLENDER_EEVEE` / `BLENDER_WORKBENCH`) triggered via `blender-automation`.
- **DOS `ResourceManager`**: Resolves `QUALITY_PRESETS[tier]` (`width`, `height`, `fps`, `blender_samples`, `crf`, `max_concurrent_renders`).

## Workflow

1. **Profile Host & Lock Preset (`ResourceManager`)**:
   - Inspect available RAM and disk space via `inspect_system_resources()`.
   - Load `QUALITY_PRESETS[tier]`: e.g., `STANDARD` -> `1280x720`, `24 fps`, `16` samples, `crf=20`, `max_concurrent_renders=1`.
   - Downgrade concurrency to `1` whenever `available_ram_mb < 1500` or `total_ram_mb <= 8500`.
2. **Execute Frame-Safe Intermediate Render**:
   - Render intermediate PNG sequences (never directly to lossy MP4 inside Blender, so crash recovery resumes cleanly from the last completed frame!).
3. **Encode Delivery Targets (`export_formats`)**:
   - **`mp4` (Default)**: `libx264`, `-preset medium` (or `fast` on `DRAFT`), `-crf <preset.crf>`, `-pix_fmt yuv420p`, `-movflags +faststart`, AAC `192 kbps`.
   - **`mov` / `prores`**: `prores_ks -profile:v 4444 -pix_fmt yuva444p10le` (alpha-preserving master).
   - **`webm`**: `libvpx-vp9 -crf 28 -b:v 0 -row-mt 1`.
   - **`gif`**: Two-pass `palettegen=stats_mode=diff` + `paletteuse=dither=bayer` at `12–15 fps`.
4. **Verify Output via `ffprobe` & Frame Audit**:
   - Confirm file exists, size `> 10 KB`, video stream `width/height/r_frame_rate` match preset, duration matches target within `+/- 0.15s`, and audio stream is present when expected.
5. **Prune Temporary Frame Caches**:
   - Only *after* `ffprobe` passes, remove bulky raw intermediate PNG sequences if disk free space `< 10 GB` (retaining final masters and `.blend` sources).

## Examples

### Example 1: Preset-Driven Python FFmpeg Encoder & `ffprobe` Validator
```python
import json
import subprocess

def encode_mp4(frame_pattern: str, audio_wav: str | None, out_mp4: str, fps: int, crf: int) -> None:
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", frame_pattern]
    if audio_wav:
        cmd += ["-i", audio_wav, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)

def probe_media(media_path: str) -> dict:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", media_path],
        capture_output=True, text=True, check=True
    )
    return json.loads(res.stdout)
```

## Input / Output Formats

- **Inputs**: Frame sequence or intermediate clip, `master_audio.wav`, `QualityTier` (`draft`..`cinematic`), `export_formats`.
- **Outputs**: Final deliverable files (`final_<project_id>.mp4`, `.mov`, `.webm`, `.gif`), `ffprobe_report.json`.

## Quality Standards

- **Exact Preset Fidelity**: `ffprobe` confirms exact `width`, `height`, `fps`, and `yuv420p` compliance.
- **Zero Corrupt Frames**: `ffmpeg -v error -i final.mp4 -f null -` returns `0` decode errors.
- **Crash Resumability**: PNG frame sequence rendering skips existing valid frames (`render.use_overwrite = False`) on retry.
- **Disk Hygiene**: Minimum `2.0 GB` free disk space verified prior to launching multi-pass exports.

## Error Handling

- **Odd Pixel Dimensions Breaking `libx264` (`height not divisible by 2`)**: Automatically append `scale=trunc(iw/2)*2:trunc(ih/2)*2` before encoding.
- **Disk Space Exhausted Mid-Render**: Abort gracefully, pause queue via `ResourceManager`, preserve already-rendered frames, and report exact required MB.
- **Audio Missing on Silent Animation**: Omit `-i audio` cleanly without failing muxer; log `has_audio: false` in `ffprobe_report.json`.

## Reference Documentation

- `dos_storycraft/core/models.py` (`QualityTier`, `QUALITY_PRESETS`)
- `dos_storycraft/resources/manager.py` (`ResourceManager`)
- `skills/blender-automation/SKILL.md`
- `skills/video-editing/SKILL.md`
