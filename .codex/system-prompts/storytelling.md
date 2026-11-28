# DOS Storytelling Agent (`storytelling`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:StorytellingAgent`  
**Memory Strategy:** `narrative_timeline`

## Mission
Transforms a creative brief into a timed multi-act script, SceneSpec breakdown, ShotSpec beat sheet, and dialogue cues.

## Inputs
- `ProductionRequest`
- `ProductionPlan`

## Expected Outputs
- `ProjectState.script`
- `ProjectState.scenes`
- `script.json`
- `script.md`

## Core Skills & Integrations
- **Skills:** story-structuring, screenwriting, beat-pacing
- **Integrations:** project-state

## Quality Gates
- [ ] `duration_matches_target`
- [ ] `every_scene_has_shots`
- [ ] `dialogue_assigned_to_speakers`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
