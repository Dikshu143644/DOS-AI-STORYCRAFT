---
name: node-compositing
description: Multi-layer AOV compositing in Blender 5.1 Compositor, FFmpeg filtergraphs, and Natron project-file adapters covering premultiplied alpha over, light wrap, bloom/glare, Z-depth DOF, and film grain.
tools:
  - blender
  - ffmpeg
  - python
  - natron_adapter
version: "1.0.0"
---

## Overview

`node-compositing` unifies disparate production layers—painted/3D backgrounds, character beauty passes, shadow catchers, particle/smoke VFX, HUD/motion graphics, and subtle optical finishes—into cohesive final plates. It drives Blender 5.1's node-based Compositor (`scene.use_nodes = True`), streaming **FFmpeg** `filter_complex` DAGs (critical for low-RAM multi-layer assembly), and graceful **Natron** `.ntp` project exports.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: Compositor node tree (`CompositorNodeRLayers`, `CompositorNodeAlphaOver`, `CompositorNodeGlare`, `CompositorNodeLensdist`, `CompositorNodeComposite`).
- **FFmpeg**: Multi-input `filter_complex` (`overlay`, `blend=all_mode=screen`, `unsharp`, `gblur`, `lut3d`, `format=yuv420p`).
- **Python 3.11+ (`Pillow`, `numpy`)**: Pre-flight alpha premultiplication verification and Natron XML/Python project adapter.

## Workflow

1. **Validate Layer Stack & Alpha Premultiplication**:
   - Inspect every input pass (`bg`, `char`, `shadow`, `vfx_particles`, `fg_hud`) for matching dimensions, FPS, and straight vs premultiplied alpha (`convert_premul` where needed to prevent dark edge halos).
2. **Assemble Primary Layer Hierarchy**:
   - Stack strictly bottom-to-top:
     1. `01_Background` (sky + environment + mist)
     2. `02_ContactShadow` (`multiply` blend, `opacity 0.30`–`0.55`)
     3. `03_Character_Beauty` (`alpha_over` with subtle `2 px`–`4 px` edge **light wrap** from local background luminance)
     4. `04_Volumetric_VFX` (`screen` / `plus` additive for sparks, fire, glow, speedlines)
     5. `05_Foreground_HUD_Overlays` (`alpha_over`)
3. **Apply Optical Realism & Cohesion Passes**:
   - Add subtle highlight bloom (`FOG_GLOW` threshold `0.85`), optional `0.5 px` radial lens dispersion, subtle vignette (`<= 15%` corner falloff), and temporal film grain so CGI/2D layers sit in the same optical plane.
4. **Execute Streaming FFmpeg or Blender Compositor**:
   - Prefer FFmpeg `filter_complex` for combining pre-rendered PNG/MOV layers (zero full-frame-buffer RAM bloat on 8 GB hosts).
   - Use Blender Compositor when native Z-depth, Cryptomatte, or Mist AOVs from `.exr` renders are required.
5. **Verify Composite Integrity**:
   - Check output frame count, zero NaN/magenta missing-texture pixels, and clean alpha edges.

## Examples

### Example 1: Streaming Multi-Layer FFmpeg Filtergraph (Shadow + Char + Additive VFX + Vignette)
```bash
ffmpeg -y \
  -i bg_plate_%04d.png \
  -i shadow_pass_%04d.png \
  -i char_rgba_%04d.png \
  -i vfx_sparks_%04d.png \
  -filter_complex "\
    [0:v][1:v]blend=all_mode=multiply:all_opacity=0.45[bg_shad]; \
    [bg_shad][2:v]overlay=0:0:format=auto[with_char]; \
    [with_char][3:v]blend=all_mode=screen:all_opacity=0.90,vignette=PI/6[out]" \
  -map "[out]" -r 24 -c:v libx264 -crf 18 -pix_fmt yuv420p shot_composited.mp4
```

### Example 2: Blender 5.1 Compositor Fog Glow & AlphaOver Setup
```python
import bpy

def setup_blender_compositor_glow(scene: bpy.types.Scene, threshold: float = 0.85, mix: float = -0.6) -> None:
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = threshold
    glare.mix = mix
    comp = nt.nodes.new("CompositorNodeComposite")

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
```

## Input / Output Formats

- **Inputs**: Ordered layer manifest JSON (`layers: [{role, path, blend_mode, opacity}]`), frame rate, target resolution.
- **Outputs**: Composited shot `.mp4` or lossless intermediate `.mov` / PNG sequence; optional Natron `.ntp` project file.

## Quality Standards

- **Zero Dark Alpha Halos**: Straight/premultiplied alpha handled cleanly (`format=auto` or explicit `unpremul` before color ops).
- **Color-Space Alignment**: Linear EXR inputs converted cleanly to sRGB/Rec.709 prior to FFmpeg `yuv420p` encoding (`zscale` / `AgX` baked).
- **Duration Parity**: All layer streams align to exact frame count (`shortest=1` verified against `ShotSpec.duration_sec`).

## Error Handling

- **Resolution Mismatch Across Layers**: Insert `scale=W:H:flags=lanczos` on any mismatched pass before `overlay`/`blend` so FFmpeg filtergraph never fails with `Input link parameters do not match`.
- **Missing Optional VFX Layer**: Omit absent optional layer from filtergraph DAG rather than crashing; fail only if primary `bg` or `char` beauty pass is missing.
- **FFmpeg Filtergraph Too Long / Windows CLI Limit**: Write complex filtergraph to `filter_script.txt` and invoke `ffmpeg -filter_complex_script filter_script.txt`.

## Reference Documentation

- `skills/color-grading/SKILL.md`
- `skills/rendering/SKILL.md`
- `skills/hybrid-animation/SKILL.md`
