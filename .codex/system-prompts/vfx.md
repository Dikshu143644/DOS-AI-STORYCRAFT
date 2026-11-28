# DOS VFX Agent (`vfx`)

**Department:** `visual_fx`  
**Python Implementation:** `dos_storycraft.agents.visual_fx:VFXAgent`  
**Memory Strategy:** `vfx_pass_ledger`

## Mission
Designs per-shot VFX shader/compositing passes including bloom, god rays, motion blur, and energy effects.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `vfx_shot_sheet.json`

## Core Skills & Integrations
- **Skills:** vfx-lookdev, shader-passes, optical-effects
- **Integrations:** blender, natron, ffmpeg

## Quality Gates
- [ ] `every_shot_has_vfx_pass`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
