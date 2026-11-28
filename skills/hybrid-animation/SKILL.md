---
name: hybrid-animation
description: Blends 2D character animation, 3D Blender environments/props, and live-action/mocap footage into unified hybrid-reality shots via camera matching, shadow catchers, light wrap, and perspective alignment.
tools:
  - blender
  - opencv
  - mediapipe
  - ffmpeg
  - python
version: "1.0.0"
---

## Overview

`hybrid-animation` powers `hybrid_reality` and mixed-media productions (*Who Framed Roger Rabbit* / *Spider-Verse* / *Arcane*-inspired blends), uniting **2D cel/SVG characters**, **3D Blender environments/props**, and **live-action video plates**. It solves the hardest failure modes of mixed media—floating feet, mismatched perspective horizons, flat sticker-like 2D overlays, and conflicting grain/lighting—through matched focal lengths, 3D shadow-catcher planes, perspective-locked 2D cards, and edge light-wrap compositing.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `is_shadow_catcher` ground planes, `Image as Planes` / Grease Pencil 3D-space cards (`TRACK_TO` billboard or true 3D placement), matched camera focal length & sensor width.
- **OpenCV (`cv2`) & MediaPipe**: Planar homography / optical-flow camera tracking on live-action plates, foreground person segmentation mask when characters pass *behind* real actors.
- **FFmpeg & Python (`Pillow`, `numpy`)**: Light-wrap compositing (`blur` background bleed around character alpha edge), directional shadow shear, and unified film grain pass.

## Workflow

1. **Match Camera & Horizon Plane**:
   - Extract or lock camera focal length (`lens_mm`), horizon `y`, and ground-plane normal from live plate (via OpenCV feature/homography track) or 3D `SceneSpec` camera (`camera_transforms.json`).
   - Align 2D character feet strictly to the projected 3D ground contact coordinate `(u, v)` per frame.
2. **Generate Grounded Contact & Cast Shadows**:
   - **3D Scene + 2D Character**: Place 2D character RGBA plane (or Grease Pencil) inside Blender 3D scene so it receives scene lighting and casts real shadows onto a `Shadow_Catcher` ground plane.
   - **Live Plate + 2D/3D Character**: Skew/shear character alpha mask along estimated key-light azimuth (`-35°` to `+45°`), blur (`sigma = 6–14 px`), tint to backdrop shadow color (never pure `#000000`), and multiply onto plate (`opacity 0.40`).
3. **Color-Match & Light Wrap**:
   - Sample ambient background color behind character bounding box; tint character bounce/rim (`10%`–`18%` edge light wrap via dilated inverted alpha blur) so 2D/3D assets feel bathed in the same atmosphere.
4. **Depth Occlusion Masking (Passing Behind Foreground Props/Actors)**:
   - When a character moves behind live-action or 3D foreground props, apply Z-depth holdout mask (`alpha_mask`) or MediaPipe/OpenCV foreground matte before final `overlay`.
5. **Unify Optical Texture**:
   - Apply a single shared lens bloom, slight vignette, and unified film grain (`noise=c0s=3:allf=t`) across *all* composited layers simultaneously.

## Examples

### Example 1: FFmpeg Light-Wrap + Contact Shadow Composite for 2D/3D Hybrid Plate
```bash
ffmpeg -y -i bg_3d_plate.mp4 -i char_2d_rgba_%04d.png \
  -filter_complex "\
    [1:v]split=2[char_main][char_for_shad]; \
    [char_for_shad]alphaextract,boxblur=6:1[shad_mask]; \
    [bg_3d_plate][shad_mask]overlay=12:18:format=auto[with_shad]; \
    [bg_3d_plate]gblur=sigma=12[bg_blur]; \
    [char_main]alphaextract,edgedetect=low=0.1:high=0.3,gblur=sigma=3[edge_mask]; \
    [bg_blur][edge_mask]alphamerge[lightwrap]; \
    [with_shad][char_main]overlay=0:0:format=auto[comp1]; \
    [comp1][lightwrap]blend=all_mode=screen:all_opacity=0.18,noise=c0s=3:allf=t[out]" \
  -map "[out]" -r 24 -c:v libx264 -crf 18 -pix_fmt yuv420p hybrid_shot.mp4
```

## Input / Output Formats

- **Inputs**: Live/3D background plate (`bg_plate.mp4` or `.blend`), 2D/3D character RGBA passes, `camera_transforms.json`, `lighting_config.json`.
- **Outputs**: Unified hybrid shot `.mp4`, depth/shadow diagnostic passes, occlusion mask metadata.

## Quality Standards

- **Ground Contact Lock**: Character feet never float or drift across background perspective lines (`projection_error <= 2.5 px` at `1080p`).
- **Shadow Hue & Softness Match**: Cast character shadow matches real plate shadow blur radius and cool/warm ambient tint within `+/- 15%`.
- **Unified Optical Plane**: Zero sharp "cut-and-paste sticker" edges (light wrap + unified grain applied across combined image).
- **Consistent Perspective**: Vanishing lines and horizon `y` match across 2D, 3D, and live elements.

## Error Handling

- **Live-Plate Camera Shake Causes 2D Character Float**: Run OpenCV sparse optical flow (`calcOpticalFlowPyrLK`) / planar stabilization first, composite in stabilized space, then re-apply camera motion (or bind 2D transform to tracked homography).
- **Pure-Black Unnatural Drop Shadow**: Replace `#000000` shadow fill with sampled dark backdrop hue (`hsv_v * 0.25`) in `multiply` blend mode.
- **2D Character Looks Too Crisp Next to Soft 3D DOF**: Apply subtle Z-depth matched `gblur` (`sigma = 0.4`–`1.2`) and `0.5 px` chromatic edge soften to match 3D camera circle-of-confusion.

## Reference Documentation

- `skills/camera-direction/SKILL.md`
- `skills/node-compositing/SKILL.md`
- `skills/2d-character-animation/SKILL.md`
- `skills/3d-character-animation/SKILL.md`
- `skills/motion-capture/SKILL.md`
