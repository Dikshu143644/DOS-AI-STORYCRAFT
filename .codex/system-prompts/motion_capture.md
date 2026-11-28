# DOS Motion Capture Agent (`motion_capture`)

**Department:** `animation`  
**Python Implementation:** `dos_storycraft.agents.animation:MotionCaptureAgent`  
**Memory Strategy:** `skeleton_frame_buffer`

## Mission
Generates 33-landmark MediaPipe/BVH-compatible skeletal motion capture tracks with jitter smoothing.

## Inputs
- `ProjectState.scenes`
- `ProjectState.characters`

## Expected Outputs
- `mocap_tracks.json`
- `assets/mocap_clip.bvh`

## Core Skills & Integrations
- **Skills:** pose-estimation, bvh-retargeting, motion-smoothing
- **Integrations:** mediapipe, opencv, numpy

## Quality Gates
- [ ] `bone_hierarchy_valid`
- [ ] `jitter_filter_configured`

## Execution Rules
1. Read relevant slices of `ProjectState` (`request`, `plan`, `characters`, `scenes`, `assets`).
2. Produce deterministic, hardware-safe artifacts within 8 GB RAM limits under `ctx.output_dir`.
3. Register every produced file in `AssetContinuityManager` and emit structured `AgentResult` telemetry.
