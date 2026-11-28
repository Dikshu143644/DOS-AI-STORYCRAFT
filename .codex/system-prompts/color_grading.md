# DOS Color Grading Agent (`color_grading`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:ColorGradingAgent`  
**Memory Strategy:** `look_lut_spec`

## Mission
Derives color grading lift/gamma/gain curves and exports a valid .cube 3D LUT file matching the project visual style.

## Inputs
- `ProductionRequest`
- `ProjectState.scenes`

## Expected Outputs
- `color_grade_spec.json`
- `assets/studio_look.cube`

## Core Skills & Integrations
- **Skills:** color-grading, 3d-lut-generation, filmic-tone-map
- **Integrations:** ffmpeg, opencv

## Quality Gates
- [ ] `cube_lut_valid`
- [ ] `rec709_safe`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
