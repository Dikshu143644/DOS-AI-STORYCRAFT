---
name: fire-and-smoke-effects
description: Volumetric Mantaflow smoke/fire baking, procedural noise-driven 3D volume shaders, and stylized 2D cel-animated flame/smoke loops for Blender 5.1 EEVEE and FFmpeg compositing.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`fire-and-smoke-effects` generates believable or stylized fire, smoke plumes, explosions, and mist without blowing out 8 GB RAM budgets. It supports two distinct tracks matched to workflow: (1) **3D Volumetric / Procedural Shader Fire & Smoke** in Blender 5.1 EEVEE (preferring lightweight procedural `Principled Volume` + animated 4D noise over heavy high-res Mantaflow caches, or capped `64`–`96` voxel Mantaflow bakes when true advection is needed), and (2) **Stylized 2D/Anime Cel Fire & Smoke** rendered as crisp multi-tone RGBA sequences.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `FLUID` modifier (`MODULAR` / `FINAL` Mantaflow cache, `resolution_max <= 96`), `ShaderNodeVolumePrincipled` (density, blackbody intensity/temperature), `BLENDER_EEVEE` volumetric step rate (`volumetric_tile_size = '8px'`).
- **Python 3.11+ (`Pillow`, `numpy`)**: Procedural 2D cel-flame morphing & smoke puff dissolution.
- **FFmpeg**: Emission glow + `screen` / `over` compositing onto shot plates.

## Workflow

1. **Choose Simulation Strategy by Workflow & Hardware**:
   - `2d_cartoon` / `anime` -> Stylized 2D/3D cel-shaded metaball/noise-displaced shapes or 2D hand-styled procedural flame shapes (sharp orange `#FF6B1A` -> yellow core `#FFE066` -> dark cel smoke `#3B3745`).
   - `3d_story` / `cinematic_film` / `scifi` -> Procedural 4D noise `Principled Volume` on bounding mesh, or capped Mantaflow `FLUID` domain (`resolution_max = 64` for `STANDARD`, `96` for `HIGH`, adaptive domain enabled).
2. **Configure EEVEE Volumetrics Safely**:
   - Set `scene.eevee.use_volumetric_lights = True`, `volumetric_tile_size = '8px'` (or `'16px'` on `DRAFT`/`PREVIEW`), `volumetric_samples = 32`–`64`, `volumetric_start = 0.2`, `volumetric_end = 80.0` (tight frustum range maximizes slice precision).
3. **Tune Blackbody Fire & Smoke Density**:
   - Route `flame` / noise mask to `Blackbody Intensity` (`2.5`–`6.0`) at `Temperature = 2200 K`–`3800 K`, and smoke `Density` (`1.5`–`4.0`) with `Anisotropy = 0.35` so backlighting catches smoke rims.
4. **Bake or Render Isolated Fire/Smoke Pass**:
   - Enable `Adaptive Domain` in Mantaflow so empty air consumes zero voxels/RAM; bake OpenVDB (`OPENVDB`, `HALF` float precision) to temp cache, render isolated pass, and purge cache after shot completion.
5. **Composite with Light Wrap & Flicker**:
   - Add warm local `POINT` light flicker (`1800 K`–`2400 K`) synchronized with fire intensity peaks so characters nearby receive realistic bounce light.

## Examples

### Example 1: Blender 5.1 Procedural Volume Fire/Smoke Material (Zero Heavy Cache)
```python
import bpy

def create_procedural_smoke_material(name: str = "ProcSmoke") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)

    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 2.8

    vol.inputs["Color"].default_value = (0.28, 0.27, 0.30, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.35

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat
```

## Input / Output Formats

- **Inputs**: `ShotSpec` (`vfx_cues`), emitter position/scale, workflow style (`cel_2d` vs `volumetric_3d`).
- **Outputs**: Isolated fire/smoke RGBA pass (`vfx_fire_%04d.png`), optional `.vdb` cache, synced practical flicker light curve.

## Quality Standards

- **Domain Box Invisible**: Zero hard rectangular clipping edges on smoke domain boundaries (smooth spherical/vertical gradient falloff to `0.0` density before box wall).
- **Volumetric Slice Cleanliness**: No coarse voxel banding (`volumetric_end <= 100 m` and `samples >= 32` for `STANDARD+`).
- **Memory Discipline**: Mantaflow `resolution_max <= 96` and `HALF` float OpenVDB keeps cache `< 500 MB`.
- **Style Match**: Cel workflows strictly use stepped color ramps (`CONSTANT`), never blurry photographic smoke unless hybrid style requested.

## Error Handling

- **Blocky / Stepped Volume Artifacts**: Tighten `scene.eevee.volumetric_start/end` around camera-to-subject range and increase `volumetric_samples` from `32` to `64`.
- **Mantaflow Bake Fails or Exceeds RAM**: Automatically fall back to procedural 4D-noise `Principled Volume` mesh dome (zero voxel memory footprint).
- **Fire Invisible in Render**: Verify `Blackbody Intensity > 0`, material is linked to `Volume` socket (not `Surface`), and `volumetric_tile_size` is enabled.

## Reference Documentation

- `skills/volumetric-rendering/SKILL.md`
- `skills/particle-simulations/SKILL.md`
- `skills/cinematic-lighting/SKILL.md`
