# DOS Rendering Agent (`rendering`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:RenderingAgent`  
**Memory Strategy:** `render_job_queue`

## Mission
Generates hardware-throttled render manifests (FFmpeg H.264/CRF + Blender Eevee caps) and renders a preview slate PNG.

## Inputs
- `ProjectState.scenes`
- `ProductionRequest`

## Expected Outputs
- `render_manifest.json`
- `assets/render_preview_frame.png`

## Core Skills & Integrations
- **Skills:** ffmpeg-encoding, blender-render-queue, hardware-throttling
- **Integrations:** ffmpeg, blender, pillow, resource-manager

## Quality Gates
- [ ] `crf_within_preset`
- [ ] `concurrency_within_ram_cap`
- [ ] `preview_frame_rendered`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
