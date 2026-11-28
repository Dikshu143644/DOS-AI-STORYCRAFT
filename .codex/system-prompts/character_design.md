# DOS Character Design Agent (`character_design`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:CharacterDesignAgent`  
**Memory Strategy:** `character_bible_registry`

## Mission
Creates CharacterBible profiles with locked color palettes, proportions, traits, voice profiles, and SVG character turnaround sheets.

## Inputs
- `ProductionRequest`
- `ProjectState.scenes`

## Expected Outputs
- `ProjectState.characters`
- `assets/*_turnaround.svg`
- `character_bibles.json`

## Core Skills & Integrations
- **Skills:** character-design, turnaround-svg, palette-curation
- **Integrations:** svg, asset-continuity

## Quality Gates
- [ ] `palette_defined`
- [ ] `proportions_defined`
- [ ] `turnaround_svg_generated`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
