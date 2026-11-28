# DOS Volumetric Simulation Agent (`volumetric_simulation`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:VolumetricSimulationAgent`  
**Memory Strategy:** `volume_domain_spec`

## Mission
Configures lightweight Eevee volumetric fog, god-ray scatter, and smoke domains within integrated-GPU tile budgets.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `volumetric_sim_config.json`

## Core Skills & Integrations
- **Skills:** volumetric-scattering, eevee-volume-budget
- **Integrations:** blender

## Quality Gates
- [ ] `eevee_tile_size_safe`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
