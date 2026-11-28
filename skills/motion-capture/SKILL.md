---
name: motion-capture
description: Markerless video-to-pose motion capture extraction using MediaPipe Pose (33 landmarks), FaceMesh (468 landmarks), and Hand landmarks with temporal Savitzky-Golay smoothing and 3D bone JSON export.
tools:
  - python
  - mediapipe
  - opencv
  - ffmpeg
version: "1.0.0"
---

## Overview

`motion-capture` extracts clean, jitter-free 2D/3D skeletal, hand, and facial motion tracks from reference video footage (`MP4`/`MOV`) or live webcam captures using **MediaPipe** and **OpenCV**. It solves raw landmark jitter via confidence-weighted visibility gating and Savitzky-Golay / One-Euro temporal filtering, outputting standardized JSON pose tracks ready for `motion-retargeting` and `facial-animation`.

## Tools & Dependencies

- **Python 3.11+**: `mediapipe` (`mp.solutions.pose`, `mp.solutions.face_mesh`, `mp.solutions.hands` or MediaPipe Tasks `PoseLandmarker` / `FaceLandmarker`), `opencv-python` (`cv2`), `numpy`, `scipy.signal.savgol_filter`.
- **FFmpeg**: Pre-normalizes variable-frame-rate (VFR) phone recordings into constant-frame-rate (`CFR 24/30 fps`) streams prior to tracking.

## Workflow

1. **Pre-Normalize Reference Video (CFR Conversion)**:
   - Probe input video with `ffprobe`; if VFR or rotation metadata exists, transcode to constant `fps` (`-vsync cfr -r 24`) so frame index maps linearly to time.
2. **Run MediaPipe Pose + FaceMesh + Hands Extraction**:
   - Process frames sequentially (`static_image_mode=False`, `model_complexity=1` or `2`, `min_detection_confidence=0.6`, `min_tracking_confidence=0.6`).
   - Capture `pose_world_landmarks` (33 metric 3D coordinates centered at hip midpoint) alongside normalized image landmarks.
3. **Handle Occlusions & Confidence Drops**:
   - Mask landmarks where `visibility < 0.5`; linearly or cubic-spline interpolate gaps `<= 6` frames (`0.25 s`) and flag longer occlusions in metadata.
4. **Apply Temporal Smoothing**:
   - Filter XYZ trajectories per landmark with Savitzky-Golay (`window_length=7`, `polyorder=2`) or adaptive One-Euro filter to eliminate high-frequency webcam shimmer while preserving crisp punches/footfalls.
5. **Compute Local Bone Quaternions / Euler Angles**:
   - Derive segment vectors (`hip->knee`, `knee->ankle`, `shoulder->elbow`, `elbow->wrist`, `hip_center->shoulder_center`) and export canonical `mocap_track.json`.

## Examples

### Example 1: MediaPipe Pose Extraction + Savitzky-Golay Smoothing
```python
import cv2
import numpy as np
from scipy.signal import savgol_filter

def smooth_landmark_series(series: np.ndarray, window: int = 7, poly: int = 2) -> np.ndarray:
    """Smooth (T, J, 3) landmark array along time axis T."""
    if series.shape[0] < window:
        return series
    return savgol_filter(series, window_length=window, polyorder=poly, axis=0)

def normalize_hip_center(world_pts: np.ndarray) -> np.ndarray:
    """Center 33 MediaPipe world landmarks at midpoint of left (23) and right (24) hips."""
    hip_mid = 0.5 * (world_pts[:, 23:24, :] + world_pts[:, 24:25, :])
    return world_pts - hip_mid
```

## Input / Output Formats

- **Inputs**: Reference video (`.mp4`, `.mov`, `.webm`), target `fps` (`24` or `30`), capture mode (`full_body`, `upper_body`, `face_only`).
- **Outputs**:
  - `mocap_track.json` (`fps`, `frame_count`, `landmarks_33`, `face_468` optional, `visibility_scores`, `occlusion_spans`)
  - Optional preview debug overlay video (`mocap_skeleton_preview.mp4`)

## Quality Standards

- **Tracking Coverage**: Mean landmark visibility `>= 0.75` across active performance frames.
- **Jitter Suppression**: Frame-to-frame high-frequency landmark noise RMS `< 0.008` metric units on static holds.
- **Temporal Alignment**: Zero VFR drift (`frame_count == round(duration_sec * target_fps)`).
- **Metric Scale Consistency**: Bone segment lengths vary `< 6%` standard deviation across non-foreshortened frames.

## Error Handling

- **No Person Detected in Frame Span**: Hold last valid confident pose for `<= 4` frames; if gap `> 12` frames, emit warning and interpolate rest pose blend rather than snapping to `(0, 0, 0)`.
- **VFR Smartphone Footage Desync**: Force `ffmpeg -i raw.mp4 -vf fps=24 -c:v libx264 cfr_input.mp4` before running MediaPipe.
- **MediaPipe Model Download / Missing Asset**: Check local cache path or fall back cleanly to OpenCV/lightweight landmark estimator with explicit error message.

## Reference Documentation

- `ARCHITECTURE.md` (OpenCV / MediaPipe integration bus)
- `skills/motion-retargeting/SKILL.md`
- `skills/facial-animation/SKILL.md`
- `skills/hybrid-animation/SKILL.md`
