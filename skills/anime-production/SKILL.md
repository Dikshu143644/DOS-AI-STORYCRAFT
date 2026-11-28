---
name: anime-production
description: End-to-end Japanese anime style production pipeline covering cel-shaded 2-tone/3-tone lighting, stepped keyframe timing on twos/threes, dynamic speedlines, sakuga impact frames, and halation compositing.
tools:
  - blender
  - python
  - ffmpeg
  - chromium
version: "1.0.0"
---

## Overview

`anime-production` implements authentic anime visual grammar across 2D cel pipelines and 3D-to-2D NPR (Non-Photorealistic Rendering) shaders in Blender 5.1. It pairs stepped cel-shading (`ShaderToRGB` + constant `ColorRamp`), variable line-weight ink outlines (Grease Pencil `LineArt` or inverted-hull solidify), limited-animation cadence (`twos` / `threes` with `ones` reserved for *sakuga* bursts), and atmospheric post-processing (directional speedlines, impact frames, and subtle optical halation).

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `BLENDER_EEVEE`, `ShaderNodeShaderToRGB`, `ShaderNodeValToRGB` (`CONSTANT` interpolation), Grease Pencil `LINEART` modifier, Compositor Glare (`FOG_GLOW`).
- **Python 3.11+ (`Pillow`, `numpy`, `cv2`)**: Procedural speedline overlays, chromatic aberration, impact-frame inversion, film grain.
- **FFmpeg**: Stepped frame-rate cadence muxing (`fps=24` container with `twos`/`threes` frame duplication) and optical bloom compositing.

## Workflow

1. **Enforce Anime Design Sheet (`CharacterBible`)**:
   - Lock crisp cel-shadow color ramps (base tone, 1st shadow shifted `-12%` luminance / `+8°` cool hue, optional specular rim highlight).
   - Configure variable contour stroke width (`1.5 px` interior facial features, `2.5 px`–`3.5 px` silhouette) at target resolution.
2. **Build Stepped Cel Shader / 2D Cel Layers**:
   - In Blender 5.1 EEVEE: route `Diffuse BSDF -> ShaderToRGB -> ColorRamp (CONSTANT)` using a single directional sun/key light so shadow boundaries stay razor-sharp without muddy gradients.
   - Disable soft ambient occlusion bleed on skin surfaces; drive shadow-shape control via custom face normal editing (`Data Transfer` from sphere proxy) for clean anime chin/cheek shadows.
3. **Block Limited Animation Cadence**:
   - Animate dialogue and subtle acting on **twos** (`12` unique drawings/sec) or **threes** (`8` unique drawings/sec).
   - Switch to **ones** (`24 fps`) exclusively for fast camera whips, fight choreography, or *sakuga* bursts, inserting 1–2 high-contrast black/white **impact frames** on peak strike frames.
4. **Generate Stylized VFX Overlays**:
   - Render radial/linear **speedlines** (`集中線`), **kanji/katakana SFX**, and cel-shaded dust/energy arcs as separate alpha layers.
5. **Composite Anime Optical Finish**:
   - Apply subtle warm halation (`FOG_GLOW`, threshold `0.85`, mix `0.15`), `0.5 px`–`1.0 px` edge chromatic dispersion, and subtle `35mm` anime cel grain (`noise=alls:allf=t+u:c0s=3`).

## Examples

### Example 1: Blender 5.1 Sharp Cel-Shader Node Graph
```python
import bpy

def build_anime_cel_material(name: str, base_rgba: tuple, shadow_rgba: tuple) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = shadow_rgba
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = base_rgba

    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], out.inputs["Surface"])
    return mat
```

### Example 2: FFmpeg Anime Optical Finish (Halation Glow + Subtle Grain)
```bash
ffmpeg -y -i raw_anime.mp4 \
  -vf "split[base][glow];[glow]gblur=sigma=8,eq=brightness=-0.12:contrast=1.3[bloom];[base][bloom]blend=all_mode=screen:all_opacity=0.22,noise=c0s=3:allf=t" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p anime_final.mp4
```

## Input / Output Formats

- **Inputs**:
  - `CharacterBible` with cel base + shadow hex tokens (`base`, `shadow_1`, `rim`)
  - `ShotSpec` with `cadence` (`twos`, `threes`, `sakuga_ones`) and `vfx_cues`
- **Outputs**:
  - Cel character pass (`RGBA` PNG sequence)
  - Painted-style background plate (`PNG` / parallax layers)
  - Composite final `MP4` (`24 fps`, `yuv420p`)

## Quality Standards

- **Shadow Crispness**: >= 95% of cel shadow transitions span `<= 2 px` width (no accidental PBR soft gradients on characters).
- **Cadence Fidelity**: Held drawings exhibit `0.0` pixel jitter on static holds (no unintentional interpolation drift on `twos`/`threes` holds).
- **Halation Restraint**: Highlights retain readable line art; bloom opacity `<= 0.25`.
- **Line Integrity**: No broken silhouette gaps > `2 px` at `1080p`.

## Error Handling

- **Muddy PBR Gradients Appearing on Cel Mesh**: Verify `ShaderNodeBsdfPrincipled` was not left active; enforce `Diffuse BSDF -> ShaderToRGB -> ColorRamp(CONSTANT)` and disable multiple competing fill lights.
- **LineArt Modifier Flicker Across Frames**: Increase `LineArt` crease threshold (`140°`), enable `chaining_image_threshold`, or switch to inverted-hull `Solidify` (`flip_normals = True`, `material_offset = 1`).
- **Missing Impact Frame Timing**: Snap impact-frame trigger to exact audio transient peak (`sfx_cues`) within `+/- 1` frame (`41.6 ms`).

## Reference Documentation

- `skills/2d-character-animation/SKILL.md`
- `skills/character-consistency/SKILL.md`
- `skills/node-compositing/SKILL.md`
- `skills/color-grading/SKILL.md`
