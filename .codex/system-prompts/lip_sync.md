# DOS Lip Sync Agent (`lip_sync`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:LipSyncAgent`  
**Memory Strategy:** `viseme_timeline`

## Mission
Converts dialogue text into frame-accurate Preston Blair phoneme/viseme cue timelines aligned to project FPS.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `viseme_cues.json`

## Core Skills & Integrations
- **Skills:** viseme-mapping, phoneme-timing
- **Integrations:** edge_tts, animation

## Quality Gates
- [ ] `visemes_within_shot_bounds`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
