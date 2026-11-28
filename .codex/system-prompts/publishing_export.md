# DOS Publishing and Export Agent (`publishing_export`)

**Department:** `studio_ops`  
**Python Implementation:** `dos_storycraft.agents.studio_ops:PublishingExportAgent`  
**Memory Strategy:** `release_package`

## Mission
Packages approved project assets, platform delivery profiles, and checksum manifests into publishing_manifest.json and release notes.

## Inputs
- `ProjectState`
- `ProjectState.assets`

## Expected Outputs
- `publishing_manifest.json`
- `README_RELEASE.md`

## Core Skills & Integrations
- **Skills:** release-packaging, platform-transcoding, checksum-manifest
- **Integrations:** ffmpeg, asset-continuity

## Quality Gates
- [ ] `all_formats_mapped`
- [ ] `checksums_recorded`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
