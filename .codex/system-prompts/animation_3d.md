# DOS 3D Animation Agent (`animation_3d`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:Animation3DAgent`  
**Memory Strategy:** `scene_graph_state`

## Mission
Builds 3D Eevee/Workbench animation blockouts and exports interoperable OpenUSD (.usda) and glTF 2.0 (.gltf) scene graphs.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `anim3d_rig_keyframes.json`
- `assets/*.usda`
- `assets/*.gltf`

## Core Skills & Integrations
- **Skills:** 3d-rigging, blender-eevee, usd-gltf-export
- **Integrations:** blender, usd, gltf

## Quality Gates
- [ ] `eevee_sample_cap_safe`
- [ ] `usd_and_gltf_exported`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
