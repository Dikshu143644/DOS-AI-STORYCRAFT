# DOS Software Integration Agent (`software_integration`)

**Department:** `studio_ops`  
**Python Implementation:** `dos_storycraft.agents.studio_ops:SoftwareIntegrationAgent`  
**Memory Strategy:** `host_capability_cache`

## Mission
Probes local CLI binaries and Python packages and maps graceful fallback adapters (OpenToonz, Synfig, Krita, Natron, Godot, Manim).

## Inputs
- `ProductionPlan`

## Expected Outputs
- `software_capabilities.json`

## Core Skills & Integrations
- **Skills:** tool-discovery, adapter-routing, graceful-fallback
- **Integrations:** blender, ffmpeg, chromium, python

## Quality Gates
- [ ] `capabilities_probed`
- [ ] `fallbacks_mapped`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
