---
name: camera-direction
description: Procedural cinematography in Blender 5.1, Three.js, and 2D/FFmpeg viewports covering focal length choice, dolly/crane/orbit rigs, rack focus DOF, Dutch angles, and handheld noise curves.
tools:
  - blender
  - python
  - chromium
  - ffmpeg
version: "1.0.0"
---

## Overview

`camera-direction` translates `ShotSpec.camera_move` and narrative tension into physically grounded camera rigs. It governs focal lengths (`24mm` wide, `35mm` narrative standard, `50mm` natural portrait, `85mm`–`135mm` telephoto compression), smooth dolly/crane splines, `TRACK_TO` / `FOLLOW_PATH` constraints in Blender 5.1, Three.js `PerspectiveCamera` keyframe curves, and 2D sub-pixel zoom/pan transforms via FFmpeg `zoompan` or Pillow affine warps.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `bpy.types.Camera`, `TRACK_TO` / `DAMPED_TRACK` constraints, `dof.use_dof = True`, `fcurves` noise modifiers for organic handheld micro-shake.
- **Three.js / Chromium**: `THREE.PerspectiveCamera` + `CatmullRomCurve3` rail paths.
- **FFmpeg**: `zoompan` / `crop` expressions for 2D camera moves without stair-step jitter (upscale `2x` before sub-pixel pan/zoom).

## Workflow

1. **Map Narrative Intent to Lens & Move**:
   - `establishing` -> `24mm`–`28mm`, slow crane/boom or lateral truck.
   - `dialogue_intimate` -> `50mm`–`85mm`, subtle `push_in` (`3%`–`6%` FOV/dolly over shot) with shallow DOF (`f/2.8`).
   - `action_urgent` -> `28mm`–`35mm`, whip pan, tracking orbit, or handheld Perlin noise (`0.4°`–`1.2°` amplitude).
2. **Construct Aimed Camera Rig (Blender 5.1)**:
   - Create `Cam_Target` empty at subject eye/chest height (`z ≈ 1.45 m`), parent or animate along beat curve, and attach `DAMPED_TRACK` (`track_axis = 'TRACK_NEGATIVE_Z'`, `up_axis = 'UP_Y'`) on `MainCamera`.
   - Never animate raw Euler angles directly for tracking shots; drive `Cam_Root` and `Cam_Target` separately so parallax stays natural.
3. **Configure Depth of Field & Clipping**:
   - Set `cam.dof.use_dof = True`, `cam.dof.focus_object = cam_target`, `cam.dof.aperture_fstop = 2.8` (or `5.6` for wide shots).
   - Clamp `clip_start = 0.05`, `clip_end = 500.0` to prevent Z-fighting on 16-bit/32-bit depth buffers.
4. **Apply 2D Overscan Rule (for 2D/FFmpeg Shots)**:
   - Render 2D plates at `1.25x`–`1.5x` target resolution (`overscan`) so `zoompan` / `crop` moves never reveal black borders or blur soft pixels.
5. **Export Camera Matrix Telemetry**:
   - Save per-frame `camera_transforms.json` (world matrix, focal length, focus distance) for downstream hybrid-reality compositing.

## Examples

### Example 1: Blender 5.1 Aimed Dolly Rig with Rack Focus & Handheld Micro-Shake
```python
import bpy
from mathutils import Vector

def build_camera_rig(name: str, start_loc: tuple, end_loc: tuple, target_loc: tuple,
                       frame_start: int, frame_end: int, lens_mm: float = 50.0) -> bpy.types.Object:
    target = bpy.data.objects.new(f"{name}_Target", None)
    target.location = Vector(target_loc)
    bpy.context.collection.objects.link(target)

    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = 2.8

    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type="DAMPED_TRACK")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"

    cam_obj.location = Vector(start_loc)
    cam_obj.keyframe_insert(data_path="location", frame=frame_start)
    cam_obj.location = Vector(end_loc)
    cam_obj.keyframe_insert(data_path="location", frame=frame_end)
    return cam_obj
```

### Example 2: Smooth 2D Sub-Pixel Push-In with FFmpeg (Overscan Source)
```bash
ffmpeg -y -loop 1 -i plate_2880x1620.png -t 4.0 \
  -vf "zoompan=z='1.0+0.12*(on/96)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=96:s=1920x1080:fps=24" \
  -c:v libx264 -pix_fmt yuv420p shot_pushin.mp4
```

## Input / Output Formats

- **Inputs**: `ShotSpec` (`camera_move`, `duration_sec`, `characters`), scene bounding boxes, `QualityPresetConfig`.
- **Outputs**: `camera_transforms.json`, active `MainCamera` in `.blend`, or 2D cropped/warped camera sequence.

## Quality Standards

- **Zero Gimbal Lock**: Camera never flips upside-down when crossing zenith (`DAMPED_TRACK` or quaternion path enforced).
- **Safe Overscan Margin**: `0` black border pixels on 2D pans/shakes; `>= 15%` overscan buffer verified.
- **Motion Smoothness**: Acceleration/jerk spikes bounded; handheld shake amplitude `<= 1.5°` unless `impact_shake` event.
- **Framing Rule**: Subject eyes sit within upper-third band (`y` in `[0.25H, 0.42H]`) with proper lead/look room.

## Error Handling

- **Camera Target Coincident with Camera Origin**: Offset `Cam_Target` by minimum `0.5 m` forward along view vector before adding `DAMPED_TRACK` to avoid NaN orientation.
- **FFmpeg `zoompan` Jitter**: Upscale source plate `2x` (`scale=3840:-1`) prior to `zoompan`, or use continuous floating-point `crop` with `eval=frame`.
- **Subject Clipped by Frustum**: Run bounding-box projection check at `frame_start`, `frame_mid`, `frame_end`; automatically pull camera back along `-forward` by `15%` if subject clips frame edge.

## Reference Documentation

- `dos_storycraft/core/models.py` (`ShotSpec`)
- `skills/storyboarding/SKILL.md`
- `skills/hybrid-animation/SKILL.md`
