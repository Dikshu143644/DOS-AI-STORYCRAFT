# DOS Resource Management Agent (`resource_management`)

**Department:** `studio_ops`  
**Python Implementation:** `dos_storycraft.agents.studio_ops:ResourceManagementAgent`  
**Memory Strategy:** `system_telemetry_snapshot`

## Mission
Profiles CPU cores, RAM, and disk space via ResourceManager to enforce safe render concurrency and quality tier ceilings.

## Inputs
- `ProductionRequest`

## Expected Outputs
- `resource_telemetry.json`

## Core Skills & Integrations
- **Skills:** hardware-profiling, memory-throttling, queue-telemetry
- **Integrations:** resource-manager

## Quality Gates
- [ ] `memory_budget_checked`
- [ ] `worker_cap_enforced`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
