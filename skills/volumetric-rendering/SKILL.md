---
name: volumetric-rendering
description: Atmospheric fog, god rays, Tyndall light shafts, underwater caustics, and depth-mist passes in Blender 5.1 EEVEE and 2D/compositor Z-depth haze pipelines.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`volumetric-rendering` adds atmospheric depth, light shafts (crepuscular/god rays), ground mist, and aerial perspective to 3D and 2.5D scenes. In Blender 5.1 EEVEE, it balances `Principled Volume` scattering (`Anisotropy = 0.45`–`0.75` for forward-scattered sunbeams) with tight frustum bounds (`volumetric_start/end`) and optional Mist-pass Z-depth compositing so 8 GB RAM integrated-GPU renders stay crisp and fast.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `BLENDER_EEVEE` volumetric froxel grid (`volumetric_tile_size`, `volumetric_samples`, `volumetric_light_clamp`), `ShaderNodeVolumePrincipled`, `ShaderNodeVolumeScatter`, ViewLayer Mist Pass (`use_pass_mist`).
- **Python 3.11+ (`numpy`, `Pillow`)**: 2D radial god-ray / Z-depth haze synthesis when running pure 2D workflows.
- **FFmpeg**: Screen/addition blending of god-ray passes over background plates.

## Workflow

1. **Scope Atmospheric Strategy (World vs Bounded Fog Box vs Mist Pass)**:
   - Avoid attaching dense `Volume Scatter` directly to the infinite `World` shader when `SUN` lights are active (can darken distant sky to black). Instead, place a bounded `Fog_Domain` cube covering the visible camera frustum (`density = 0.008`–`0.035`), or use `Mist Pass` for pure aerial perspective.
2. **Tune Anisotropy & Frustum Precision**:
   - Set `Anisotropy` in `[0.45, 0.72]` for directional sun shafts / spotlight beams (Mie forward scattering).
   - Clamp `scene.eevee.volumetric_start = 0.3`, `volumetric_end = max_subject_dist * 1.4` (never leave at `1000 m` if scene is `40 m` deep).
3. **Add Subtle 3D Noise Breakup**:
   - Modulate volume density (`0.005` to `0.03`) with low-frequency 3D/4D `Noise Texture` (`Scale = 0.25`) or vertical height falloff (`1.0 - smoothstep(0, 4.0, z)`) for natural low-lying morning mist.
4. **Configure EEVEE Froxel Budget**:
   - `DRAFT/PREVIEW`: `volumetric_tile_size = '16px'`, `volumetric_samples = 24`.
   - `STANDARD/HIGH/CINEMATIC`: `volumetric_tile_size = '8px'`, `volumetric_samples = 48`–`64`, `use_volumetric_shadows = True`.
5. **Composite & Verify Contrast**:
   - Ensure foreground character luminance contrast remains intact (`density` near camera `0`–`3 m` attenuated via camera-distance ramp so characters never wash out).

## Examples

### Example 1: Bounded Fog Domain with Height Falloff & Forward Scattering in Blender 5.1
```python
import bpy

def setup_eevee_volumetrics(scene: bpy.types.Scene, end_dist: float = 60.0, samples: int = 48) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    eevee = scene.eevee
    eevee.volumetric_start = 0.3
    eevee.volumetric_end = end_dist
    eevee.volumetric_samples = samples
    eevee.volumetric_tile_size = "8px"
    eevee.use_volumetric_lights = True
    eevee.use_volumetric_shadows = True

def create_ground_mist_material(density: float = 0.025, anisotropy: float = 0.6) -> bpy.types.Material:
    mat = bpy.data.materials.new("GroundMistVol")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.78, 0.85, 0.95, 1.0)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat
```

## Input / Output Formats

- **Inputs**: Scene `.blend` with active `Camera` and `Lights_Rig`, `ShotSpec` (`mood`, `lighting_preset`), `QualityPresetConfig`.
- **Outputs**: Configured volumetric domain + EEVEE settings in `.blend`, optional standalone Mist/Volume AOV pass (`vfx_mist_%04d.png`).

## Quality Standards

- **No Washed-Out Foreground**: Character face contrast preserves `>= 75%` of un-fogged dynamic range (`camera_near_fade` active within `0`–`2.5 m`).
- **Zero World-Blackout Bug**: Sky / background dome remains visible behind bounded `Fog_Domain`.
- **Smooth Froxel Gradient**: No visible stair-stepped depth slices or bright firefly spikes (`volumetric_light_clamp <= 10.0`).

## Error Handling

- **Sky Turns Pure Black with Volume World**: Remove volume link from `World Output` and move `Principled Volume` onto a finite `Fog_Domain` cube enclosing the set.
- **Noisy / Flickering Light Shafts**: Increase `volumetric_samples` to `64`, set `volumetric_light_clamp = 8.0`, and enable temporal reprojection/TAA.
- **2D Workflow Requested**: Bypass Blender froxels and apply Z-depth Mist pass + radial blur shafts via `node-compositing` / FFmpeg.

## Reference Documentation

- `skills/cinematic-lighting/SKILL.md`
- `skills/fire-and-smoke-effects/SKILL.md`
- `skills/node-compositing/SKILL.md`
