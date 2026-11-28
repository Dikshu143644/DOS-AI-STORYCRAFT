# DOS Research and Innovation Agent (`research_innovation`)

**Department:** `studio_ops`  
**Python Implementation:** `dos_storycraft.agents.studio_ops:ResearchInnovationAgent`  
**Memory Strategy:** `rd_knowledge_base`

## Mission
Evaluates workflow complexity and recommends open-source rendering, caching, and look-dev optimizations.

## Inputs
- `ProductionRequest`
- `ProductionPlan`

## Expected Outputs
- `research_recommendations.json`

## Core Skills & Integrations
- **Skills:** pipeline-benchmarking, lookdev-rd, open-source-evaluation
- **Integrations:** project-state

## Quality Gates
- [ ] `actionable_recommendations_generated`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
