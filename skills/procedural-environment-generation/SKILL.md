---
name: procedural-environment-generation
description: Procedural 3D terrain, architecture, foliage scatter, and 2D parallax matte environments in Blender 5.1 Geometry Nodes / Shader Nodes and Python/SVG generators tuned for 8 GB RAM.
tools:
  - blender
  - python
  - pillow
version: "1.0.0"
---

## Overview

`procedural-environment-generation` constructs cohesive, story-ready worlds—forest clearings, neon cyberpunk alleys, cozy interiors, sci-fi corridors, and fantasy valleys—without heavy multi-gigabyte external asset downloads. In 3D, it uses **Blender 5.1 Geometry Nodes** (`Noise Texture`, `Set Position`, `Distribute Points on Faces`, `Instance on Points` with camera-frustum culling) and procedural PBR/NPR shaders; in 2D, it generates layered parallax horizon/midground/foreground matte paintings.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`, `bmesh`)**: Geometry Nodes modifiers, procedural materials (`Noise`, `Voronoi`, `Musgrave`-equivalent Fractal Noise, `Principled BSDF`), `Collection` instancing (`use_instance = True`).
- **Python 3.11+ (`numpy`, `Pillow`)**: Perlin/Simplex 2D heightmaps, layered parallax sky/mountain/tree silhouettes.

## Workflow

1. **Parse Environment Brief & Camera Bounds**:
   - Extract biome, era, time of day, and hero staging radius (`hero_stage_radius = 12 m`) from `SceneSpec.environment`.
   - Keep central `2.5 m` hero action zone flat/clear of random scatter collisions (`Proximity` distance mask).
2. **Build Base Terrain & Architecture (3D)**:
   - Subdivide base grid (`<= 128 x 128` vertices for hero ground; low-poly distant ring `<= 32 x 32`) and displace via `Noise Texture` + smooth path mask.
   - Generate modular walls/buildings/pillars with `bmesh` or Geometry Nodes arrays (`Instancing` shares mesh data in RAM).
3. **Scatter Foliage & Set Dressing with Frustum/Distance Culling**:
   - Use `Distribute Points on Faces (POISSON)` (`distance_min >= 0.45 m`) so instances never interpenetrate.
   - Apply `Instance on Points` with randomized Z-rotation (`[0, 2pi]`) and scale (`[0.8, 1.25]`), and cap total instanced triangles via camera-distance LOD culling (`<= 150k` visible tris on 8 GB hosts).
4. **Apply Procedural Surface Shaders**:
   - Blend moss/dirt/rock via `Normal.Z` slope mask (`Separate XYZ -> Z -> ColorRamp`) and subtle ambient-occlusion grime (`ShaderNodeAmbientOcclusion`, `samples=4`).
5. **Export Hero Stage Anchor & Collision Bounds**:
   - Output `env_manifest.json` (`floor_z`, `hero_spawn`, `light_portals`, `horizon_y`) so character and camera rigs align accurately.

## Examples

### Example 1: Blender 5.1 Procedural Displaced Ground + Geometry Nodes Scatter Setup
```python
import bpy

def create_procedural_terrain(name: str = "Terrain", size: float = 40.0, subdiv: int = 64) -> bpy.types.Object:
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subdiv, y_subdivisions=subdiv, size=size)
    obj = bpy.context.active_object
    obj.name = name

    tex = bpy.data.textures.new("TerrainNoise", type="CLOUDS")
    tex.noise_scale = 4.5
    tex.noise_depth = 3

    disp = obj.modifiers.new("TerrainDisp", type="DISPLACE")
    disp.texture = tex
    disp.strength = 1.6
    disp.mid_level = 0.5
    return obj
```

## Input / Output Formats

- **Inputs**: `SceneSpec` (`environment`, `mood`), `ShotSpec` camera bounds, workflow style (`3d_pbr`, `anime_cel`, `2d_parallax`).
- **Outputs**: `.blend` environment scene (`01_Environment` collection) or layered 2D parallax PNGs, plus `env_manifest.json`.

## Quality Standards

- **Hero Stage Clearance**: `100%` of hero walk/standing path free of accidental rock/tree intersections.
- **Instancing Memory Efficiency**: Repeated props use shared mesh data (`obj.data`) or Geometry Nodes instances (`< 250 MB` scene mesh memory).
- **Scale Grounding**: Doors (`~2.1 m`), stairs (`~0.18 m` riser), trees, and props conform to real-world metric scale (`1 BU = 1 m`) unless stylized miniature preset.
- **No Horizon Edge Cutoffs**: Ground plane extends beyond camera `clip_end` or meets atmospheric fog seamlessly.

## Error Handling

- **High Triangle Count / Slow Viewport**: Reduce terrain `subdivisions` by 50%, enable Geometry Nodes camera-cone `Delete Geometry` culling outside `FOV + 15°`, and replace high-poly leaves with alpha-cards.
- **Floating Props on Displaced Terrain**: Snap prop Z using `Geometry Proximity` / `Raycast` onto evaluated terrain surface before rendering.
- **Missing Texture Pack**: Synthesize 100% procedural shader textures (zero external image dependencies).

## Reference Documentation

- `skills/volumetric-rendering/SKILL.md`
- `skills/cinematic-lighting/SKILL.md`
- `skills/blender-automation/SKILL.md`
