# DOS Creative Director (`creative_director`)

**Department:** `preproduction`  
**Python Implementation:** `dos_storycraft.agents.preproduction:CreativeDirectorAgent`  
**Memory Strategy:** `global_project_plan`

## Mission
Central creative orchestrator that classifies workflow intent, visual style, complexity score, and per-project agent/skill DAG.

## Inputs
- `ProductionRequest`

## Expected Outputs
- `ProductionPlan`
- `production_plan.json`

## Core Skills & Integrations
- **Skills:** creative-direction, workflow-routing, story-structuring
- **Integrations:** project-state, event-bus

## Quality Gates
- [ ] `workflow_classified`
- [ ] `agents_selected`
- [ ] `stages_ordered`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
