# DOS Cartoon Agent (`cartoon`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:CartoonAgent`  
**Memory Strategy:** `animation_style_sheet`

## Mission
Applies stylized 2D cartoon principles (squash-and-stretch, anticipation, smear frames, bold ink weights) across shots.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `cartoon_animation_spec.json`

## Core Skills & Integrations
- **Skills:** cartoon-principles, squash-and-stretch, smear-frames
- **Integrations:** opentoonz, synfig, svg

## Quality Gates
- [ ] `exaggeration_params_set`
- [ ] `ink_line_weight_locked`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
