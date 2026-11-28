# DOS Compositing Agent (`compositing`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:CompositingAgent`  
**Memory Strategy:** `composite_dag`

## Mission
Builds multi-layer node compositing DAGs and FFmpeg filtergraph strings combining plates, characters, VFX, and overlays.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `compositing_graph.json`

## Core Skills & Integrations
- **Skills:** node-compositing, ffmpeg-filtergraph, alpha-blending
- **Integrations:** ffmpeg, natron

## Quality Gates
- [ ] `layer_order_valid`
- [ ] `filtergraph_compiled`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
