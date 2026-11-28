# DOS Sound Design Agent (`sound_design`)

**Department:** `post_audio`  
**Python Implementation:** `dos_storycraft.agents.post_audio:SoundDesignAgent`  
**Memory Strategy:** `audio_cue_timeline`

## Mission
Builds timecoded foley, ambience, and SFX mix sheets mastered to -14.0 LUFS / -1.0 dBTP.

## Inputs
- `ProjectState.scenes`

## Expected Outputs
- `sound_mix_sheet.json`

## Core Skills & Integrations
- **Skills:** foley-spotting, loudness-mastering, sfx-layering
- **Integrations:** ffmpeg, audio

## Quality Gates
- [ ] `target_lufs_minus_14`
- [ ] `true_peak_safe`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
