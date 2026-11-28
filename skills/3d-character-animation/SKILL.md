---
name: 3d-character-animation
description: Keyframe, NLA, IK/FK, and procedural 3D character animation in Blender 5.1 using bpy armatures, Action strips, curve easing, and hardware-tuned EEVEE/Workbench passes.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`3d-character-animation` drives articulated 3D character armatures in Blender 5.1.2 (`bpy`). It manages IK/FK limb switching, root-motion grounding, NLA (`nla_tracks`) layering, F-curve interpolation (`BEZIER` / `CONSTANT` / `AUTO_CLAMPED`), secondary cloth/hair spring bones, and multi-pass viewport/EEVEE rendering optimized for 8 GB RAM CPU/integrated-GPU hosts.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`, `mathutils`)**: Headless CLI `blender -b scene.blend -P animate_shot.py -- ...`.
- **Python 3.11+**: `numpy`, `json` for trajectory splines and motion-curve export.
- **FFmpeg**: Frame-sequence assembly and contact-sheet generation for QA inspection.

## Workflow

1. **Validate Rig & Rest Pose**:
   - Inspect `ARMATURE` object (`rig.data.bones`), verify naming conventions (`spine`, `chest`, `neck`, `head`, `hand_ik.L/R`, `foot_ik.L/R`, `pole_knee.L/R`), and clear stale transforms (`location = (0,0,0)`, `rotation_quaternion = (1,0,0,0)`).
2. **Initialize Action & NLA Base Layer**:
   - Create or bind `bpy.data.actions.new(name=f"{shot_id}_{char_id}_act")`, assign `rig.animation_data_create()`, and set `rotation_mode = 'QUATERNION'` on gimbal-prone bones (`shoulder`, `hip`, `head`) and `'XYZ'` on single-axis hinge joints (`forearm`, `shin`).
3. **Block Keyframes & Ground Contacts**:
   - Lock foot IK targets (`z = floor_z`) during stance phases (`foot_roll` driven along contact-to-toe-off) to eliminate foot sliding (`< 0.005 m` drift).
   - Set `interpolation = 'BEZIER'` and `handle_type = 'AUTO_CLAMPED'` on F-curves to prevent spline overshoot.
4. **Layer Secondary Motion & Breathing**:
   - Add additive breathing sine oscillation (`0.25 Hz`–`0.35 Hz`) on `spine.002` and `clavicle.L/R` via NLA strip blending (`blend_type = 'ADD'`, `influence = 0.35`).
5. **Configure Memory-Safe Render Pass**:
   - Select `BLENDER_EEVEE` (or `BLENDER_WORKBENCH` for `DRAFT` tier), set `scene.eevee.taa_render_samples` from `QUALITY_PRESETS[tier].blender_samples`, enable `use_persistent_data = False` on low-RAM hosts to avoid memory bloat across shots.
6. **Render & Export Telemetry**:
   - Output PNG sequence + `rig_telemetry.json` (world-space root trajectory, bounding box per frame, foot-contact flags).

## Examples

### Example 1: Blender 5.1 IK Keyframe Blocking with `AUTO_CLAMPED` F-Curves
```python
import bpy
from mathutils import Vector

def key_ik_foot(arm_obj: bpy.types.Object, bone_name: str, frame: int, loc: tuple[float, float, float]) -> None:
    pb = arm_obj.pose.bones[bone_name]
    pb.location = Vector(loc)
    pb.keyframe_insert(data_path="location", frame=frame)
    action = arm_obj.animation_data.action
    if action:
        for fcurve in action.fcurves:
            if bone_name in fcurve.data_path:
                for kp in fcurve.keyframe_points:
                    if int(kp.co.x) == frame:
                        kp.interpolation = "BEZIER"
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"
```

### Example 2: Additive NLA Breathing Strip
```python
def add_nla_layer(arm_obj: bpy.types.Object, action_name: str, start_frame: int = 1, influence: float = 0.35) -> None:
    anim = arm_obj.animation_data_create()
    track = anim.nla_tracks.new()
    track.name = f"Layer_{action_name}"
    strip = track.strips.new(action_name, start_frame, bpy.data.actions[action_name])
    strip.blend_type = "ADD"
    strip.influence = influence
    strip.extrapolation = "HOLD"
```

## Input / Output Formats

- **Inputs**:
  - Character asset `.blend` or `.glb` with named rig + `CharacterBible` JSON
  - `ShotSpec` JSON (`duration_sec`, `camera_move`, `characters`, `dialogue`)
  - Optional retargeted `.bvh` or `pose_track.json`
- **Outputs**:
  - Animated `.blend` scene snapshot: `output/shots/<shot_id>/char_3d.blend`
  - Rendered RGBA/RGB frames: `output/shots/<shot_id>/passes/beauty_%04d.png`
  - Motion telemetry JSON: `output/shots/<shot_id>/rig_telemetry.json`

## Quality Standards

- **Zero Foot Skate**: Locked stance feet displace `< 0.005` Blender meters between contact and lift frames.
- **No Gimbal Flip**: Adjacent quaternion dot-products `q[t] · q[t+1] >= 0` (shortest-arc hemisphere continuity enforced).
- **Mesh Intersection Check**: Self-intersection or floor penetration (`min_vertex_z < floor_z - 0.002`) flagged in telemetry.
- **Frame & Sample Compliance**: Exact `width x height`, `fps`, and `blender_samples` matching `QUALITY_PRESETS[tier]`.

## Error Handling

- **Missing Pose Bone**: Log missing bone name against `arm_obj.pose.bones.keys()`, attempt alias map (`mixamorig:Hips` -> `hips`), or abort with actionable rig-mapping error.
- **Blender OOM / Exit Code 137 / `-1073741819`**: Drop `taa_render_samples` by 50%, disable `use_denoising` or switch to `BLENDER_WORKBENCH`, and render in frame ranges (`--frame-start`, `--frame-end` chunks of 24 frames).
- **Quaternion Flip**: Run hemisphere continuity pass (`if q.dot(prev_q) < 0: q.negate()`) before inserting keyframes.

## Reference Documentation

- `dos_storycraft/core/models.py` (`QUALITY_PRESETS`, `ShotSpec`)
- `skills/blender-automation/SKILL.md`
- `skills/motion-retargeting/SKILL.md`
- `skills/facial-animation/SKILL.md`
