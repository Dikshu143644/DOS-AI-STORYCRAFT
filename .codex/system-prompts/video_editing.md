# DOS Video Editing Agent (`video_editing`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:VideoEditingAgent`  
**Memory Strategy:** `timeline_edit_state`

## Mission
Assembles frame-accurate timeline EDLs (JSON + CMX 3600 .edl) with transitions and J/L-cut audio overlaps.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `timeline_edl.json`
- `assets/timeline.edl`

## Core Skills & Integrations
- **Skills:** non-linear-editing, edl-assembly, pacing-cuts
- **Integrations:** ffmpeg

## Quality Gates
- [ ] `timeline_contiguous`
- [ ] `edl_cmx3600_valid`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
