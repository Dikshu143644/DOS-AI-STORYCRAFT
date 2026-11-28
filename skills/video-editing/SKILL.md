---
name: video-editing
description: Automated non-linear timeline assembly, J/L-cut audio overlaps, beat-synced transitions (hard cut, cross-dissolve, whip wipe), speed ramping, and A/V muxing via FFmpeg.
tools:
  - ffmpeg
  - ffprobe
  - python
version: "1.0.0"
---

## Overview

`video-editing` assembles individually rendered `ShotSpec` clips into a cohesive master timeline. It handles pacing rhythm, **J-cuts / L-cuts** (audio leading or trailing picture by `0.25s`–`0.5s`), intentional transitions (`cut`, `xfade` cross-dissolve, directional wipe, dip-to-black), beat-snapped trim points from `beat_grid.json`, and lossless/high-quality A/V muxing with strict `ffprobe` sync verification.

## Tools & Dependencies

- **FFmpeg (`xfade`, `acrossfade`, `concat`, `trim`, `setpts`)**: Frame-accurate timeline assembly and hardware-agnostic `libx264` / `aac` muxing.
- **FFprobe**: Inspects every input clip's `width`, `height`, `r_frame_rate`, `pix_fmt`, and `duration` prior to assembly.
- **Python 3.11+**: Generates exact Edit Decision Lists (`edl.json`) and computes cumulative `xfade` offset timestamps.

## Workflow

1. **Probe & Normalize All Shot Clips**:
   - Run `ffprobe` on every shot video; standardize differing FPS/resolution/pixel-format inputs (`fps=24,scale=W:H,setsar=1,format=yuv420p`) before `concat` or `xfade` so FFmpeg never rejects mismatched timebases.
2. **Apply Beat-Snapping & Pacing Rules**:
   - Where `beat_grid.json` is active (`music_sync`, `product_commercial`, `anime`), align transition offsets within `+/- 1` frame of nearest beat.
   - Default to crisp **hard cuts** (`90%+` of narrative edits); reserve `xfade=fade` (`0.4s`–`0.8s`) for time jumps or dream sequences and `fadeblack` (`0.5s`) for act breaks.
3. **Compute Exact `xfade` Offset Chain**:
   - Note that each `xfade` of duration `d` shortens cumulative timeline length by `d`: `offset[i] = running_len - d`. Account for this in `edl.json` so `master_audio.wav` stays locked!
4. **Assemble Picture Track & Mux Master Audio**:
   - Build FFmpeg `filter_complex_script` combining video transitions, optional intro/outro fade (`fade=t=in:st=0:d=0.4`), and mux `master_audio.wav` (`-c:a aac -b:a 192k -shortest`).
5. **Run Final `ffprobe` Sync & Integrity Gate**:
   - Verify output duration `abs(video_dur - audio_dur) <= 0.10s`, zero corrupt frames, and exact target `width x height`.

## Examples

### Example 1: Accurate `xfade` Offset Calculator in Python
```python
def compute_xfade_offsets(durations: list[float], xfade_durs: list[float]) -> tuple[list[float], float]:
    """Compute cumulative FFmpeg xfade offsets and exact final video duration."""
    offsets = []
    running = durations[0]
    for i in range(1, len(durations)):
        d_tr = xfade_durs[i - 1]
        offset = max(0.0, running - d_tr)
        offsets.append(round(offset, 4))
        running = offset + durations[i]
    return offsets, round(running, 4)
```

### Example 2: Normalization + Hard-Cut Concatenation + Audio Mux
```bash
ffmpeg -y -f concat -safe 0 -i clips_list.txt -i master_audio.wav \
  -map 0:v:0 -map 1:a:0 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart \
  edited_master.mp4
```

## Input / Output Formats

- **Inputs**: Ordered shot clips (`shot_*.mp4`), `master_audio.wav`, optional `beat_grid.json`, transition plan.
- **Outputs**: `edl.json` (cut list + timecodes), `edited_master.mp4` (`H.264 + AAC`, `+faststart`).

## Quality Standards

- **A/V Sync Tolerance**: Video duration vs audio duration drift `<= 0.08s` across entire timeline.
- **Seamless Cuts**: Zero black single-frame flashes or audio pops at edit boundaries (`afade` micro-crossfade `10 ms` where needed).
- **Web/Player Compatibility**: `+faststart` moov atom relocated to file head, `yuv420p` pixel format enforced.
- **Consistent Geometry**: Every clip normalized to identical SAR (`1:1`), DAR, and FPS.

## Error Handling

- **Timebase / Resolution Mismatch on `xfade`**: Pre-pass normalize every clip with `fps=<fps>,scale=<W>:<H>:force_original_aspect_ratio=decrease,pad=<W>:<H>:(ow-iw)/2:(oh-ih)/2,setsar=1,settb=AVTB`.
- **Negative `xfade` Offset (Transition Longer Than Clip)**: Clamp `d_tr <= min(clip_a_dur, clip_b_dur) * 0.4` automatically.
- **Audio Longer Than Video by > 0.2s**: Pad final frame cleanly (`tpad=stop_mode=clone:stop_duration=...`) or apply smooth audio fade-out at `video_dur`.

## Reference Documentation

- `skills/music-synchronization/SKILL.md`
- `skills/color-grading/SKILL.md`
- `skills/rendering/SKILL.md`
