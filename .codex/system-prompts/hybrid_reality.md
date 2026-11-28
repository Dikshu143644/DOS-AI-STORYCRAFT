# DOS Hybrid Reality Agent (`hybrid_reality`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:HybridRealityAgent`  
**Memory Strategy:** `camera_solve_cache`

## Mission
Aligns synthetic 2D/3D CG characters with real-world camera-tracked plates using intrinsics, ground shadow catchers, and occlusion mattes.

## Inputs
- `ProjectState.scenes`
- `ProductionRequest`

## Expected Outputs
- `hybrid_reality_tracking.json`

## Core Skills & Integrations
- **Skills:** camera-tracking, shadow-catcher, depth-occlusion
- **Integrations:** opencv, mediapipe, blender

## Quality Gates
- [ ] `camera_intrinsics_valid`
- [ ] `shadow_catcher_enabled`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
