---
name: 2d-character-animation
description: Vector, cutout, and frame-by-frame 2D character animation using SVG/Canvas rigging, Grease Pencil, and Pillow/FFmpeg render pipelines with squash-and-stretch, anticipation, follow-through, and twos/ones timing.
tools:
  - python
  - blender
  - ffmpeg
  - chromium
  - opentoonz_adapter
version: "1.0.0"
---

## Overview

`2d-character-animation` governs the rigging, keyframe blocking, inbetweening, and frame-sequence rendering of 2D characters across vector cutout rigs, SVG/CSS/JS DOM rigs, and Blender 5.1 Grease Pencil (`GREASE_PENCIL`) objects. It enforces Disney's 12 principles of animation—specifically squash-and-stretch (volume-preserving `scale_x * scale_y = 1.0`), anticipation, overlapping action, arcs, and timing on ones (`24 fps`) or twos (`12 fps` held over `24 fps` delivery).

## Tools & Dependencies

- **Python 3.11+**: `svgwrite`, `Pillow` (`Image`, `ImageDraw`), `numpy`, `scipy.interpolate` (Catmull-Rom / cubic Bezier easing).
- **Blender 5.1.2 (`bpy`)**: Grease Pencil v3 (`bpy.types.GreasePencil`), `GPENCIL` / `GREASE_PENCIL` layers, Time Offset & Noise modifiers, `BLENDER_WORKBENCH` / `BLENDER_EEVEE` headless render.
- **Chromium + Headless SVG/Canvas Runner**: Renders deterministic `<svg>` bone hierarchies driven by `window.__renderFrame(frameIdx, fps)`.
- **FFmpeg**: Assembles PNG RGBA sequences (`-framerate 24 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p`) or ProRes 4444 alpha intermediates (`-c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le`).
- **OpenToonz Project Adapter**: Exports `.tnz` / `.pli` / `.tlv` level layouts when external cel cleanup is requested.

## Workflow

1. **Ingest Character Bible & Shot Spec**: Read `CharacterBible` (`palette_hex`, `proportions`, `signature_traits`, `consistency_hash`) and `ShotSpec` (`duration_sec`, `fps`, `camera_move`, `dialogue`, `render_engine`).
2. **Construct Hierarchical 2D Rig**:
   - Define pivot-anchored SVG `<g id="bone_...">` groups (`root -> pelvis -> torso -> neck -> head`, `shoulder_L/R -> upper_arm -> forearm -> hand`, `hip_L/R -> thigh -> shin -> foot`) or Blender Grease Pencil bone armature (`ARMATURE` deform).
   - Clamp rotation limits per joint (e.g., elbow `[-145°, 5°]`, knee `[0°, 140°]`) to prevent hyperextension flips.
3. **Block Key Poses (Storytelling Extremes)**:
   - Place key poses at beat timestamps (`t_0`, `anticipation`, `contact`, `recoil`, `hold`) with explicit exposure holds (`twos` for dialogue/acting, `ones` for fast whip-pans or smears).
4. **Apply Squash-and-Stretch & Secondary Overlap**:
   - Compute volume-preserving scale factors `sx = 1.0 / sy` around the contact pivot during impact frames.
   - Offset hair, cape, and tail bone chains by `+2` to `+4` frames (drag and follow-through).
5. **Interpolate & Render Layer Sequence**:
   - Evaluate cubic-bezier (`cubic-bezier(0.22, 1, 0.36, 1)`) or stepped hold curves per bone channel.
   - Render transparent RGBA PNG frames (`frame_0001.png` ... `frame_NNNN.png`) at target preset resolution (`QUALITY_PRESETS[tier]`).
6. **Verify & Register Asset**:
   - Check frame count `N == round(duration_sec * fps)`, non-empty alpha bounding box, and palette fidelity against `CharacterBible.palette_hex`, then register in `AssetRecord`.

## Examples

### Example 1: Volume-Preserving Squash-and-Stretch & Cubic Easing in Python
```python
def squash_stretch_matrix(sy: float, pivot_x: float, pivot_y: float) -> str:
    """Return an SVG transform matrix preserving 2D area (sx * sy == 1.0) at a contact pivot."""
    sy_clamped = max(0.65, min(1.45, sy))
    sx = 1.0 / sy_clamped
    tx = pivot_x * (1.0 - sx)
    ty = pivot_y * (1.0 - sy_clamped)
    return f"matrix({sx:.4f} 0 0 {sy_clamped:.4f} {tx:.2f} {ty:.2f})"
```

### Example 2: Headless Blender 5.1 Grease Pencil Frame Bake
```python
import bpy

def configure_gp_twos(gp_obj_name: str, fps: int = 24) -> None:
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.film_transparent = True
    gp = bpy.data.objects[gp_obj_name]
    mod = gp.modifiers.new(name="HoldTwos", type="TIME")
    mod.mode = "FIX" if hasattr(mod, "mode") else mod.mode
```

## Input / Output Formats

- **Inputs**:
  - `CharacterBible` JSON (`character_id`, `palette_hex`, `proportions`, `consistency_hash`)
  - `ShotSpec` JSON (`shot_id`, `duration_sec`, `description`, `dialogue`, `characters`)
  - Optional `viseme_track.json` (`[{"time": 0.12, "viseme": "B"}]`)
- **Outputs**:
  - RGBA frame sequence: `output/shots/<shot_id>/char_<character_id>/frame_%04d.png`
  - Alpha-preserved intermediate: `output/shots/<shot_id>/char_<character_id>.mov` (ProRes 4444 `yuva444p10le`)
  - Rig pose manifest: `output/shots/<shot_id>/rig_keyframes.json`

## Quality Standards

- **Timing Accuracy**: Exact frame count `round(duration_sec * fps)` with zero dropped or zero-byte PNGs.
- **Volume Conservation**: Squash-and-stretch scale product `|sx * sy - 1.0| <= 0.02` across all deformation keys.
- **Line & Palette Consistency**: Dominant character fills match `CharacterBible.palette_hex` within Delta-E <= 4.0.
- **Pivot Integrity**: No detached limbs (`joint_gap_px <= 1.5` at target resolution) and no unrequested Z-order pops.
- **Alpha Cleanliness**: Premultiplied/straight alpha fringes < 2% halo pixels on `#00000000` background.

## Error Handling

- **Missing Joint Pivot / Disconnected Bone**: Fallback to parent bounding-box bottom-center anchor and emit a `needs_revision` diagnostic identifying the unlinked SVG group ID.
- **Frame Count Mismatch**: Re-evaluate timeline quantization with `round(t * fps)` and pad/clamp tail hold frame rather than truncating audio sync.
- **Chromium/SVG Render Timeout**: Split shot into `24`-frame chunks, enforce `--disable-gpu-sandbox --headless=new`, or fall back to Python `Pillow` / `cairosvg` rasterizer.
- **RAM Pressure (< 1.5 GB free)**: Reduce `max_concurrent_renders` to `1` via `ResourceManager` and stream frames directly to FFmpeg pipe (`-f rawvideo`).

## Reference Documentation

- `dos_storycraft/core/models.py` (`CharacterBible`, `ShotSpec`, `QUALITY_PRESETS`)
- `dos_storycraft/resources/manager.py` (`ResourceManager`, `inspect_system_resources`)
- `skills/character-consistency/SKILL.md`
- `skills/lip-synchronization/SKILL.md`
