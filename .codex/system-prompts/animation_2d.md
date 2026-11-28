# DOS 2D Animation Agent (`animation_2d`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:Animation2DAgent`  
**Memory Strategy:** `keyframe_curve_store`

## Mission
Computes 2D skeletal/vector keyframe curves, parallax layer transforms, and an SVG motion-arc keyframe preview strip.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `anim2d_keyframes.json`
- `assets/anim2d_preview.svg`

## Core Skills & Integrations
- **Skills:** 2d-keyframing, bezier-interpolation, svg-rigging
- **Integrations:** svg, opencv, synfig

## Quality Gates
- [ ] `keyframes_monotonic`
- [ ] `bezier_handles_valid`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
