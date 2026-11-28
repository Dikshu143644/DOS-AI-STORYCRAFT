# DOS Environment Design Agent (`environment_design`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:EnvironmentDesignAgent`  
**Memory Strategy:** `world_bible`

## Mission
Designs scene environments, lighting keys, atmospheric depth fog, parallax layers, and SVG environment layout blueprints.

## Inputs
- `ProjectState.scenes`
- `ProductionPlan`

## Expected Outputs
- `environment_specs.json`
- `assets/environment_layout.svg`

## Core Skills & Integrations
- **Skills:** environment-concept, color-script, parallax-layout
- **Integrations:** svg

## Quality Gates
- [ ] `every_scene_environment_specd`
- [ ] `parallax_layers_defined`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
