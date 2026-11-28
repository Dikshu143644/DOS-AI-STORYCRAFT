---
name: cinematic-lighting
description: Designs three-point, chiaroscuro, rim, volumetric, and mood-driven lighting rigs in Blender 5.1 EEVEE and 2D/compositor light passes with Kelvin color temperature discipline and contrast control.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`cinematic-lighting` orchestrates scene illumination to sculpt depth, direct viewer attention, and express narrative emotion. It configures physical light types (`AREA`, `SUN`, `SPOT`, `POINT`) in Blender 5.1 (`BLENDER_EEVEE`), converts artistic moods into Kelvin color temperatures (`2700 K` warm tungsten to `7500 K` cool moonlight), enforces key-to-fill contrast ratios (`2:1` comedy up to `8:1` noir), and ensures 8 GB-safe shadow map budgets.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: `BLENDER_EEVEE`, Nishita/Physical Sky or procedural World nodes, `AREA` softboxes, `SPOT` motivated practicals, `AgX` view transform (`scene.view_settings.view_transform = 'AgX'`).
- **Python 3.11+**: Planckian locus Kelvin-to-linear-RGB helper, preset catalog (`cinematic_rim`, `golden_hour`, `noir_chiaroscuro`, `overcast_soft`, `neon_cyber`).
- **FFmpeg**: Exposure/waveform histogram inspection (`signalstats`, `waveform`) during lighting QA.

## Workflow

1. **Read Mood & `lighting_preset` from `SceneSpec` / `ShotSpec`**:
   - Map `mood` and `lighting_preset` to target key-to-fill ratio, Kelvin delta (`key_k` vs `fill_k`), and rim intensity.
2. **Establish Motivated Three-Point + World Base**:
   - **Key Light**: Primary directional `AREA` or `SUN` positioned `35°`–`55°` off camera axis, `20°`–`40°` elevation (`shadow_soft_size` tuned for penumbra softness).
   - **Fill Light**: Large soft `AREA` on opposite side at `1/(ratio)` intensity (`3500 K`–`6500 K` cool/warm contrast), or subtle World bounce (`strength <= 0.35`) so shadows never turn flat gray.
   - **Rim / Back Light**: Narrow `SPOT` or `AREA` behind subject (`135°`–`165°` from camera) separating character silhouette from background.
3. **Configure Color Management (`AgX`)**:
   - Set `scene.view_settings.view_transform = 'AgX'` and `look = 'AgX - Medium High Contrast'` (or `'AgX - Punchy'` for stylized/sci-fi) to preserve highlight roll-off without clipping.
4. **Budget Shadows & Probes for 8 GB Hosts**:
   - Clamp `eevee.shadow_resolution_scale = 0.75` or `1.0`, cap active shadow-casting lights to `<= 4` per shot, and avoid dense `8K` HDRI worlds (prefer `2K` `.exr` or procedural `ShaderNodeTexSky`).
5. **Verify Luminance & Dynamic Range**:
   - Render a single mid-shot diagnostic frame and verify no clipped white blowout (`> 2%` pixels at `Y >= 250`) and readable shadow detail (`mean_luma` within `[35, 195]`).

## Examples

### Example 1: Blender 5.1 Three-Point Rig + Kelvin Color Helper
```python
import bpy
from mathutils import Vector

def kelvin_to_rgb(kelvin: int) -> tuple[float, float, float]:
    """Approximate linear sRGB triplet for correlated color temperature (1800K-10000K)."""
    t = max(1800, min(10000, kelvin)) / 100.0
    r = 1.0 if t <= 66 else min(1.0, max(0.0, 1.292936 * ((t - 60) ** -0.1332047592)))
    g = min(1.0, max(0.0, 0.3900815787 * (t ** 0.0) if t <= 0 else (0.39008157 * (max(1.0, t) ** 0.5) * 0.25 + 0.35)))
    # Exact Tanner Helland curve normalized to [0, 1]
    if t <= 66:
        g = max(0.0, min(1.0, (99.4708025861 * (t ** 0.0 if t <= 1 else __import__("math").log(t)) - 161.1195681661) / 255.0))
        b = 0.0 if t <= 19 else max(0.0, min(1.0, (138.5177312231 * __import__("math").log(t - 10) - 305.0447927307) / 255.0))
    else:
        g = max(0.0, min(1.0, (288.1221695283 * ((t - 60) ** -0.0755148492)) / 255.0))
        b = 1.0
    return (round(r ** 2.2, 4), round(g ** 2.2, 4), round(b ** 2.2, 4))

def create_area_light(name: str, location: tuple, target: tuple, energy: float, size: float, kelvin: int) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = kelvin_to_rgb(kelvin)
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = Vector(location)
    direction = Vector(target) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj
```

## Input / Output Formats

- **Inputs**: `SceneSpec` (`mood`, `environment`), `ShotSpec` (`lighting_preset`), character world anchor coordinates.
- **Outputs**: Configured `.blend` lighting collection (`Lights_Rig`), lighting manifest `lighting_config.json` (light positions, Kelvin, energy, ratio), diagnostic frame PNG.

## Quality Standards

- **Subject Separation**: Rim or background contrast separates subject silhouette from backdrop across `>= 85%` of perimeter.
- **Highlight Roll-off**: Clipped white pixels (`RGB >= 252`) `< 2.0%` of frame area (except visible practical light sources).
- **Shadow Floor**: Crushed pure-black pixels (`Y <= 4`) `< 25%` unless `noir_chiaroscuro` is explicitly requested.
- **Color Management**: `AgX` active for 3D PBR; `Standard` preserved only for flat 2D graphic passes needing exact hex reproduction.

## Error Handling

- **Overexposed / Blown-Out Frame**: Halve `key.energy` or adjust `scene.view_settings.exposure -= 1.0` and re-sample single diagnostic frame.
- **Flat / Shadowless Scene**: Check `World.Background.Strength`; clamp ambient world strength to `<= 0.35` and move key light off camera axis (`>= 30°`).
- **Missing Target Object for Track-To**: Fall back to `(0.0, 0.0, 1.2)` character chest centroid.

## Reference Documentation

- `dos_storycraft/core/models.py` (`ShotSpec.lighting_preset`)
- `skills/volumetric-rendering/SKILL.md`
- `skills/color-grading/SKILL.md`
- `skills/blender-automation/SKILL.md`
