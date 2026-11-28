# DOS Cinematography Agent (`cinematography`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:CinematographyAgent`  
**Memory Strategy:** `camera_package`

## Mission
Enriches every ShotSpec with focal length, camera move, lighting preset, aperture, and rule-of-thirds framing metadata.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `ProjectState.scenes`
- `cinematography_plan.json`

## Core Skills & Integrations
- **Skills:** camera-framing, lens-selection, lighting-keys
- **Integrations:** blender, project-state

## Quality Gates
- [ ] `every_shot_framed`
- [ ] `focal_length_assigned`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
