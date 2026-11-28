# DOS Explainer Video Agent (`explainer_video`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:ExplainerVideoAgent`  
**Memory Strategy:** `concept_slide_deck`

## Mission
Structures educational/tech/scientific briefs into didactic visual beats, callout cards, and clean SVG diagram graphics.

## Inputs
- `ProductionRequest`
- `ProjectState.scenes`

## Expected Outputs
- `explainer_deck.json`
- `assets/explainer_diagram.svg`

## Core Skills & Integrations
- **Skills:** didactic-pacing, diagram-layout, manim-vector-scenes
- **Integrations:** manim, svg, chromium

## Quality Gates
- [ ] `didactic_beats_ordered`
- [ ] `diagram_svg_valid`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
