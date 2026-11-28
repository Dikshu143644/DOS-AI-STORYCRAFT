# DOS Motion Graphics Agent (`motion_graphics`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:MotionGraphicsAgent`  
**Memory Strategy:** `overlay_template_pack`

## Mission
Creates kinetic typography templates, lower-thirds, transition wipes, and an SVG title-card asset.

## Inputs
- `ProductionRequest`
- `ProjectState.scenes`

## Expected Outputs
- `motion_graphics_templates.json`
- `assets/title_card.svg`

## Core Skills & Integrations
- **Skills:** kinetic-typography, lower-thirds, svg-motion
- **Integrations:** svg, chromium, ffmpeg

## Quality Gates
- [ ] `safe_margins_respected`
- [ ] `title_svg_valid`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
