# DOS Music Scoring Agent (`music_scoring`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:MusicScoringAgent`  
**Memory Strategy:** `musical_cue_sheet`

## Mission
Creates an adaptive musical score plan (key, BPM, act energy curve, stem layers, and dialogue auto-ducking keyframes).

## Inputs
- `ProjectState.scenes`
- `ProductionRequest`

## Expected Outputs
- `music_score_plan.json`

## Core Skills & Integrations
- **Skills:** adaptive-scoring, beat-mapping, audio-ducking
- **Integrations:** ffmpeg, audio

## Quality Gates
- [ ] `bpm_matches_workflow`
- [ ] `ducking_under_dialogue`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
