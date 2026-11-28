# DOS Storyboard Agent (`storyboard`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:StoryboardAgent`  
**Memory Strategy:** `visual_beat_board`

## Mission
Generates a multi-panel visual storyboard PNG using Pillow and structured storyboard.json with camera blocking notes.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `assets/storyboard.png`
- `storyboard.json`

## Core Skills & Integrations
- **Skills:** visual-storyboard, shot-blocking, pil-rendering
- **Integrations:** pillow

## Quality Gates
- [ ] `storyboard_png_exists`
- [ ] `all_shots_paneled`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
