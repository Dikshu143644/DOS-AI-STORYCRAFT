---
name: particle-simulations
description: Hardware-conscious particle VFX in Blender 5.1 Geometry Nodes / Particle Systems and 2D Canvas/SVG overlays for rain, snow, dust motes, sparks, magic trails, and stylized debris.
tools:
  - blender
  - python
  - chromium
  - ffmpeg
version: "1.0.0"
---

## Overview

`particle-simulations` builds deterministic, art-directable particle effects—environmental weather (rain, snow, drifting embers, dust motes), magical energy bursts, and stylized 2D impact sparks—using Blender 5.1 **Geometry Nodes Simulation Zones** (`Simulation Input/Output`), legacy particle systems where appropriate, or lightweight 2D Python/Canvas/SVG emitters. Particle counts and shader complexity are tuned to stay responsive on integrated GPUs and 8 GB RAM hosts.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: Geometry Nodes (`GeometryNodeSimulationInput` / `GeometryNodeSimulationOutput`), `Instance on Points`, `Set Position` with 4D Noise turbulence, `BLENDER_EEVEE` additive/emission shaders.
- **Python 3.11+ (`numpy`, `Pillow`)**: Deterministic seeded 2D particle physics (`seed = hash(shot_id)`) for fast 2D RGBA spark/snow/rain overlays.
- **FFmpeg**: Additive (`screen` / `plus`) blend compositing of particle passes over beauty plates.

## Workflow

1. **Select Engine & Budget Particle Count**:
   - For 2D/Anime/Cartoon shots: generate deterministic 2D RGBA particle sequences via seeded Python/Canvas (`<= 2,500` particles/frame, sub-second/frame).
   - For 3D shots: build Blender Geometry Nodes Simulation Zone (`<= 15,000` active points on 8 GB hosts; use low-poly icosphere/quad cards instead of heavy meshes).
2. **Define Emitter, Velocity & Force Fields**:
   - Configure deterministic RNG seed (`shot_id`), initial velocity cone, gravity (`-9.81` for sparks/debris, `-0.4` + curl noise for dust/snow), and lifetime age normalization (`age / lifetime in [0, 1]`).
3. **Drive Size & Alpha Over Lifetime**:
   - Taper particle radius (`0 -> peak -> 0`) and emission strength via `FloatCurve` or cubic ease-out so particles never pop abruptly on birth or death.
4. **Render Isolated VFX Pass**:
   - Render particles on pure transparent (`RGBA`) or black (`screen`-blendable) background with motion blur / directional stretch along velocity vector (`scale_y = 1 + k * |v|`).
5. **Bake Simulation Cache (3D)**:
   - Bake Geometry Nodes simulation cache before final render so frame scrubbing and chunked CLI rendering (`-s 25 -e 48`) match frame-for-frame.

## Examples

### Example 1: Deterministic Seeded 2D Ember/Spark Emitter in Python
```python
import numpy as np

def simulate_2d_sparks(num_frames: int, count: int, width: int, height: int, seed: int = 42) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    pos = np.column_stack([rng.uniform(0.3*width, 0.7*width, count), rng.uniform(0.6*height, 0.9*height, count)])
    vel = np.column_stack([rng.normal(0.0, 2.5, count), rng.uniform(-9.0, -3.0, count)])
    frames = []
    for f in range(num_frames):
        turbulence = rng.normal(0.0, 0.35, size=vel.shape)
        vel = vel * 0.98 + turbulence + np.array([0.0, 0.12])
        pos = pos + vel
        frames.append(pos.copy())
    return frames
```

## Input / Output Formats

- **Inputs**: `ShotSpec` (`vfx_cues`, `duration_sec`), emitter anchor coordinates, `QualityPresetConfig`.
- **Outputs**: Isolated RGBA particle pass (`output/shots/<shot_id>/vfx/particles_%04d.png`) or baked `.blend` Geometry Nodes asset.

## Quality Standards

- **Determinism**: Re-running with the same `shot_id` seed yields bit-identical particle trajectories (crucial for chunked renders).
- **No Pop-In / Pop-Out**: `100%` of particles smoothly ramp alpha/scale on birth and death (`>= 3` frame fade).
- **Render Budget**: Particle pass adds `< 20%` overhead to per-frame render time.
- **Screen-Space Readability**: Particle density never obscures focal character face (`coverage < 18%` inside face bbox).

## Error Handling

- **Unbaked Simulation Resetting on Chunked Render**: Always bake Geometry Nodes simulation (`bpy.ops.object.simulation_bake_data_blocks`) or evaluate deterministic analytical/seeded trajectory from `frame = 1` before chunked `-s/-e` render.
- **Particle Count Blowup / RAM Spike**: Hard-cap active points at `15000` (3D) or `3000` (2D) and delete dead particles (`age >= lifetime`) immediately via `Delete Geometry`.
- **Static Frozen Particles**: Verify `Scene Time` / `Delta Time` socket is wired inside Simulation Zone and timeline `frame_current` advances monotonically.

## Reference Documentation

- `skills/fire-and-smoke-effects/SKILL.md`
- `skills/node-compositing/SKILL.md`
- `skills/blender-automation/SKILL.md`
