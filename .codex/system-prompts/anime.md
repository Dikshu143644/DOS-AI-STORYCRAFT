# DOS Anime Agent (`anime`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:AnimeAgent`  
**Memory Strategy:** `dope_sheet`

## Mission
Authors anime production x-sheets with on-twos/on-threes cadence, sakuga impact flags, speed-line overlays, and cel rim highlights.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `anime_production_sheet.json`

## Core Skills & Integrations
- **Skills:** anime-xsheet, cel-shading, sakuga-pacing
- **Integrations:** krita, opentoonz, ffmpeg

## Quality Gates
- [ ] `cadence_defined`
- [ ] `cel_layers_mapped`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
