---
name: facial-animation
description: Expressive 3D ARKit/FACS 52-blendshape and 2D rig facial animation covering eye blinks, micro-saccades, brow/cheek emotions, gaze tracking, and MediaPipe 468-landmark face driving.
tools:
  - blender
  - python
  - mediapipe
  - chromium
version: "1.0.0"
---

## Overview

`facial-animation` brings characters to life with believable micro-expressions, natural blink cadence, eye darts/saccades, and emotion transitions aligned to `CharacterBible.expressions` and script beats. It supports **ARKit / FACS 52 shape keys** in Blender 5.1, layered 2D SVG/Grease Pencil face-part swaps, and live performance driving from **MediaPipe FaceMesh (468 landmarks)**.

## Tools & Dependencies

- **Blender 5.1.2 (`bpy`)**: Mesh `shape_keys.key_blocks` (`jawOpen`, `eyeBlinkLeft`, `mouthSmileLeft`, `browInnerUp`, etc.), `DAMPED_TRACK` eye-target bone rig.
- **Python 3.11+**: `numpy`, `scipy` for asymmetric blink curves (`2`-frame close, `4`-frame open) and emotion envelope blending.
- **MediaPipe (`FaceMesh` / `FaceLandmarker`)**: Extracts blendshape weights or EAR (Eye Aspect Ratio) / MAR (Mouth Aspect Ratio) from reference video.

## Workflow

1. **Map Expression & Emotion Timeline**:
   - Read `ShotSpec.description`, `dialogue`, and `CharacterBible.expressions` (`neutral`, `happy`, `sad`, `surprised`, `determined`).
   - Place broad emotional base states (`0.4s` smooth ease-in/out transitions) before layering rapid reflexes.
2. **Generate Natural Eye Blinks & Micro-Saccades**:
   - Schedule involuntary blinks every `2.8s`–`4.8s` (avoid robotic periodicity via jittered intervals) plus **cognitive blinks** at gaze shifts or emotion changes.
   - Asymmetric blink profile: fast close (`2` frames / `~80 ms`), `1`-frame hold, softer open (`4` frames / `~160 ms`).
   - Add subtle eye saccades (`1°`–`3°` crisp jumps over `1`–`2` frames) between focal targets (`speaker`, `prop`, `offscreen`)—eyes never float slowly like a camera pan!
3. **Engage Upper Face (Brows & Squint) with Speech**:
   - Drive `browInnerUp`, `browOuterUp`, and `cheekSquint` on stressed dialogue syllables (`>= +4 dB` vocal energy peaks) so speech feels embodied rather than "dead-eye" mouth flapping.
4. **Prevent Shape-Key Over-Stacking**:
   - Clamp combined antagonist shape keys (`mouthSmile + mouthFrown <= 1.0`, `jawOpen` attenuated when `mouthFunnel` is active) to prevent mesh tearing.
5. **Merge with Lip-Sync Layer**:
   - Keep jaw/mouth `lip-synchronization` viseme channels separate or additively clamped against emotional smile/frown weights.

## Examples

### Example 1: Asymmetric Blink & ARKit Shape Key Driver in Blender 5.1
```python
import bpy

def insert_blink(mesh_obj: bpy.types.Object, start_frame: int) -> None:
    """Insert natural asymmetric blink (2-frame snap shut, 1-frame hold, 4-frame open)."""
    keys = mesh_obj.data.shape_keys.key_blocks
    profile = [(0, 0.0), (2, 1.0), (3, 1.0), (7, 0.0)]
    for offset, val in profile:
        f = start_frame + offset
        for kname in ("eyeBlinkLeft", "eyeBlinkRight"):
            if kname in keys:
                keys[kname].value = val
                keys[kname].keyframe_insert(data_path="value", frame=f)
```

## Input / Output Formats

- **Inputs**: `ShotSpec`, `CharacterBible`, optional `mocap_track.json` (`face_468` / ARKit weights), vocal stress timestamps.
- **Outputs**: `facial_keyframes.json` (`blinks`, `gaze_targets`, `emotion_curves`, `shape_key_weights`) or baked Blender `Key` action.

## Quality Standards

- **No Dead-Eye Stare**: Every shot `>= 2.0s` contains at least 1 natural blink or micro-saccade.
- **Brows Coupled to Emotion/Stress**: Emotional shifts engage `brow` + `eyeSquint` (`>= 0.25` weight), not mouth alone.
- **Mesh Integrity**: Zero eyelid-to-cornea clipping or lip self-intersection (`jawOpen + mouthClose` conflict guarded).
- **2D/3D Feature Alignment**: Pupils track `gaze_target` cleanly inside sclera bounds.

## Error Handling

- **Missing ARKit Shape Key Name**: Map aliases (`blink_L` -> `eyeBlinkLeft`, `mouth_open` -> `jawOpen`); fall back to bone-driven jaw/eyelid rotation if shape keys are absent.
- **Symmetrical Robotic Blinks**: Offset `eyeBlinkRight` by `0`–`1` frame or vary blink interval with seeded RNG per character.
- **Conflict Between Emotion Smile and O/U Viseme**: Attenuate `mouthSmile` by `(1.0 - 0.55 * viseme_roundness)` during rounded `O`/`U` phonemes.

## Reference Documentation

- `skills/lip-synchronization/SKILL.md`
- `skills/motion-capture/SKILL.md`
- `skills/character-consistency/SKILL.md`
