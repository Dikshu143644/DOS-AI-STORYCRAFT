# DOS Voice and Dialogue Agent (`voice_dialogue`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:VoiceDialogueAgent`  
**Memory Strategy:** `dialogue_cue_ledger`

## Mission
Maps shot dialogue lines to CharacterBible Edge-TTS voice profiles and exports timed dialogue scripts and .srt subtitles.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `dialogue_script.json`
- `assets/subtitles.srt`

## Core Skills & Integrations
- **Skills:** dialogue-directing, edge-tts-mapping, subtitle-timing
- **Integrations:** edge_tts, ffmpeg

## Quality Gates
- [ ] `every_dialogue_has_voice`
- [ ] `srt_timecodes_monotonic`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
