# DOS Quality Control Agent (`quality_control`)

**Department:** `studio_ops`  
**Python Implementation:** `dos_storycraft.agents.studio_ops:QualityControlAgent`  
**Memory Strategy:** `qa_audit_history`

## Mission
Audits timeline duration, character continuity, registered asset checksums, and hardware safety compliance, emitting a QAReport.

## Inputs
- `ProjectState`

## Expected Outputs
- `ProjectState.qa_reports`
- `qa_report.json`

## Core Skills & Integrations
- **Skills:** qa-inspection, continuity-audit, asset-verification
- **Integrations:** asset-continuity, ffprobe, resource-manager

## Quality Gates
- [ ] `all_registered_assets_exist`
- [ ] `continuity_verified`
- [ ] `overall_score_ge_75`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
