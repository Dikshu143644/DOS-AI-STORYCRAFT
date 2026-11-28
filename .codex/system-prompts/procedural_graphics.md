# DOS Procedural Graphics Agent (`procedural_graphics`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:ProceduralGraphicsAgent`  
**Memory Strategy:** `procedural_seed_table`

## Mission
Generates deterministic procedural noise seeds, scatter rules, and a tileable SVG procedural pattern texture.

## Inputs
- `ProductionRequest`
- `ProjectState.scenes`

## Expected Outputs
- `procedural_materials.json`
- `assets/procedural_texture.svg`

## Core Skills & Integrations
- **Skills:** procedural-shaders, noise-synthesis, svg-patterns
- **Integrations:** svg, blender, numpy

## Quality Gates
- [ ] `seeds_deterministic`
- [ ] `texture_svg_valid`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
