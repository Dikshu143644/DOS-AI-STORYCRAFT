---
name: cartoon-production
description: Stylized Western 2D/2.5D cartoon production workflow featuring bold tapered ink outlines, high-saturation flat/gradient fills, expressive smears, snappy ease-in/out timing, and layered parallax backgrounds.
tools:
  - python
  - chromium
  - ffmpeg
  - blender
  - opentoonz_adapter
version: "1.0.0"
---

## Overview

`cartoon-production` delivers vibrant, broadcast-ready Western cartoon animation (rubber-hose, modern UPA/CalArts vector, or stylized 2.5D cutouts). It prioritizes immediate silhouette readability, snappy `3`–`5` frame holds between exaggerated extremes, motion smear frames during rapid arcs, and rich hand-painted/vector parallax backgrounds separated from thick-inked foreground characters.

## Tools & Dependencies

- **Python 3.11+**: `svgwrite`, `Pillow`, `numpy`, `cairosvg` (optional fallback).
- **Chromium Headless**: Deterministic SVG + CSS/JS animation renderer with tapered `<path>` strokes and SVG `<filter>` drop-shadows/textures.
- **FFmpeg**: Alpha layering, multi-plane parallax panning, and `yuv420p` encoding.
- **Blender 5.1 (`bpy`)**: Optional 2.5D multi-plane Grease Pencil staging.

## Workflow

1. **Silhouette & Palette Separation**:
   - Validate `CharacterBible.palette_hex` against `SceneSpec` background palette so foreground saturation/value contrast exceeds `30%` luminance separation (`WCAG`-style readability check).
   - Enforce thick outer ink (`3.0 px`–`4.5 px` at `1080p`) and thinner interior detail lines (`1.5 px`–`2.0 px`).
2. **Exaggerated Pose Blocking & Snappy Timing**:
   - Block poses with clear line-of-action (`C`-curve or `S`-curve spine) and asymmetrical limbs.
   - Use snappy acceleration curves (`easeInBack` into anticipation, `easeOutBack` overshoot on arrival with `2`–`3` frame settle).
3. **Generate Motion Smears & Multi-Limb Echoes**:
   - Whenever angular velocity `omega > 45 deg/frame` or linear displacement `> 12%` of frame width per frame, substitute a `1`-`2` frame directional smear shape or dry-brush arc path.
4. **Stage Multi-Plane Parallax Backgrounds**:
   - Separate background into `far_sky` (`0.1x` camera pan), `mid_props` (`0.5x`), `ground_stage` (`1.0x`), and `fg_framing` (`1.3x` optional blur).
5. **Composite & Render**:
   - Stack character RGBA passes over parallax layers with subtle contact shadows (`opacity=0.28`, `ry=0.25 * rx`), then encode MP4.

## Examples

### Example 1: FFmpeg Multi-Plane Parallax + Contact Shadow Composite
```bash
ffmpeg -y -i bg_far.png -i bg_mid.png -i char_rgba_%04d.png \
  -filter_complex "\
    [0:v]scale=2240:1080,crop=1920:1080:'t*12':0[sky]; \
    [1:v]scale=2560:1080,crop=1920:1080:'t*45':0[mid]; \
    [sky][mid]overlay=0:0:shortest=1[bg]; \
    [bg][2:v]overlay=0:0:shortest=1[out]" \
  -map "[out]" -r 24 -c:v libx264 -crf 18 -pix_fmt yuv420p cartoon_shot.mp4
```

### Example 2: Procedural Motion Smear Arc Check
```python
def should_insert_smear(prev_xy: tuple[float, float], curr_xy: tuple[float, float], frame_width: int) -> bool:
    dx = curr_xy[0] - prev_xy[0]
    dy = curr_xy[1] - prev_xy[1]
    dist = (dx * dx + dy * dy) ** 0.5
    return dist > (0.12 * frame_width)
```

## Input / Output Formats

- **Inputs**: `CharacterBible`, `SceneSpec`, `ShotSpec` (`comedy`, `2d_cartoon`, `childrens_animation`, `animal_story`).
- **Outputs**: Layered SVG/PNG character plates, parallax background plates, final composited `.mp4` (`24 fps`).

## Quality Standards

- **Silhouette Readability**: Solid-black alpha fill of character pose remains immediately recognizable with zero muddy self-overlap.
- **Foreground/Background Contrast**: Mean HSV value/saturation delta between character bbox and local background `>= 0.20`.
- **Snappy Settle**: Overshoot settles cleanly within `2`–`4` frames without robotic linear sliding.
- **Clean Strokes**: `stroke-linecap="round"`, `stroke-linejoin="round"` on all SVG limbs to prevent miter spikes.

## Error Handling

- **Miter Spikes on Acute Elbow/Knee Bends**: Force `stroke-linejoin="round"` and `stroke-miterlimit="2"` on all SVG paths.
- **Character Blending Into Background**: Automatically boost background haze/desaturation by `+15%` or insert a subtle `12%` brightness separation rim behind character layer.
- **Parallax Seam / Crop Out-of-Bounds**: Pre-validate `bg_width >= target_width + max_pan_px` before invoking FFmpeg `crop`.

## Reference Documentation

- `skills/2d-character-animation/SKILL.md`
- `skills/storyboarding/SKILL.md`
- `skills/character-consistency/SKILL.md`
