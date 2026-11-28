# DOS Character Consistency Agent (`character_consistency`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:CharacterConsistencyAgent`  
**Memory Strategy:** `identity_lock_ledger`

## Mission
Enforces character identity locks, palette hex normalization, proportion tolerances, and shot-character reference integrity.

## Inputs
- `ProjectState.characters`
- `ProjectState.scenes`

## Expected Outputs
- `continuity_lock.json`

## Core Skills & Integrations
- **Skills:** continuity-verification, palette-lock, identity-hashing
- **Integrations:** asset-continuity

## Quality Gates
- [ ] `all_hashes_valid`
- [ ] `all_shot_characters_registered`
- [ ] `palettes_locked`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
