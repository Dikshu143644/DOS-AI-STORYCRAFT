---
name: motion-retargeting
description: Retargets MediaPipe mocap JSON, BVH, or Mixamo skeleton animations onto arbitrary 3D Blender armatures and 2D cutout rigs with proportion scaling, rest-pose delta alignment, and IK foot locking.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`motion-retargeting` bridges source motion data (`mocap_track.json`, `.bvh`, or donor `.fbx`/`.glb` rigs) onto target character rigs that have different bone names, rest-pose orientations (T-pose vs A-pose), and limb proportions. It preserves the expressive timing and silhouette of the source performance while eliminating candy-wrapper twists, shoulder pops, and floor penetration on the destination character.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`, `mathutils`)**: Armature pose bone matrix computation, `COPY_ROTATION` / `LIMIT_ROTATION`, action baking (`bpy.ops.nla.bake`), root Z-grounding.
- **Python 3.11+**: `numpy`, `json` for bone map tables (`source_bone -> target_bone`), rest-pose offset quaternions, and limb-ratio root translation scaling.

## Workflow

1. **Build Bone Mapping & Coordinate Normalization**:
   - Load `bone_map.json` mapping source joints (e.g., MediaPipe `11/12` shoulders, `23/24` hips or BVH `mixamorig:*`) to target rig bones (`upper_arm.L`, `thigh.R`, `spine`, `head`).
   - Convert coordinate spaces (MediaPipe `Y-down / Z-toward-camera` -> Blender `Z-up / -Y-forward`).
2. **Compute Rest-Pose Offset Quaternions**:
   - For each mapped bone pair, calculate `Q_offset = Q_source_rest.inverted() @ Q_target_rest` so a neutral T-pose vs A-pose difference never adds a permanent `30°` shoulder slump.
3. **Scale Root Translation by Leg-Length Ratio**:
   - Compute `scale_ratio = target_hip_height / source_hip_height`; multiply root `(tx, ty, tz)` displacement by `scale_ratio` so a tall hero or chibi mascot walks without skating.
4. **Enforce IK Ground Pinning & Pole Vectors**:
   - Drive target `foot_ik.L/R` with contact detection (`foot_velocity < 0.02 m/frame` and `foot_z <= threshold`) and lock `z = ankle_rest_z` during stance phases.
5. **Bake Clean Target Action**:
   - Bake evaluated matrices directly into target `Action` (`visual_keying=True`), run shortest-arc quaternion continuity pass, and unlink temporary helper armatures.

## Examples

### Example 1: MediaPipe World Space to Blender Z-Up + Rest-Offset Retargeting
```python
from mathutils import Quaternion, Vector

def mp_to_blender_vec(mp_xyz: tuple[float, float, float]) -> Vector:
    """Convert MediaPipe world (X right, Y down, Z camera-depth) to Blender (X, -Z, -Y)."""
    x, y, z = mp_xyz
    return Vector((x, -z, -y))

def retarget_bone_world_dir(source_dir: Vector, target_rest_vec: Vector, parent_world_rot: Quaternion) -> Quaternion:
    """Compute local rotation quaternion aligning target bone's rest axis with source direction."""
    local_dir = parent_world_rot.inverted() @ source_dir.normalized()
    return target_rest_vec.normalized().rotation_difference(local_dir)
```

## Input / Output Formats

- **Inputs**:
  - `mocap_track.json` or `.bvh` source animation
  - Target `.blend` / `.glb` armature + optional `bone_map.json`
- **Outputs**:
  - Baked Blender `Action` (`retargeted_<char_id>.blend`) or `retargeted_pose.json`
  - Foot-contact & retargeting error report (`retarget_metrics.json`)

## Quality Standards

- **Zero T/A-Pose Offset Error**: Neutral input produces target rest pose within `<= 2.0°` angular error per limb.
- **No Foot Skate / Floor Penetration**: Stance foot drift `< 0.008 m` and `min_foot_z >= -0.003 m`.
- **Anatomical Joint Limits**: Elbows and knees do not invert past `-5°` hyperextension.
- **Twisting Hygiene**: Upper-arm/thigh roll distributes cleanly across twist bones (`<= 45°` per segment).

## Error Handling

- **Unmapped Bone Names**: Fuzzy-match common prefixes (`mixamorig:`, `DEF-`, `ORG-`, `_L`/`_R` vs `.L`/`.R`); warn and leave unmapped finger/accessory bones in rest pose rather than failing whole body.
- **Extreme Limb-Ratio Mismatch (e.g., Human -> Chibi Mascot)**: Clamp root stride scaling and switch arms from pure FK direction copy to relative shoulder-target space to avoid chest clipping.
- **Quaternion Flip During Bake**: Apply `q.negate()` whenever `q.dot(prev_q) < 0` across every frame before saving action.

## Reference Documentation

- `skills/motion-capture/SKILL.md`
- `skills/3d-character-animation/SKILL.md`
- `skills/2d-character-animation/SKILL.md`
