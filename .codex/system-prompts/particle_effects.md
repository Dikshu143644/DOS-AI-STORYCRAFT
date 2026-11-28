# DOS Particle Effects Agent (`particle_effects`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:ParticleEffectsAgent`  
**Memory Strategy:** `emitter_registry`

## Mission
Configures memory-capped particle emitters (embers, dust motes, rain, magic sparks) tuned for 8 GB RAM systems.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `particle_systems.json`

## Core Skills & Integrations
- **Skills:** particle-emitters, physics-damping, ram-safe-caps
- **Integrations:** blender, numpy

## Quality Gates
- [ ] `particle_cap_under_5000`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
