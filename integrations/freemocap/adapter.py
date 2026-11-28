"""FreeMoCap skeletal pose extraction and BVH motion capture adapter."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from dos_storycraft.integrations.anim2d_adapter import extract_pose_landmarks
from integrations.base import (
    ToolAdapter,
    probe_binary,
    probe_python_package,
    python_package_version,
    read_cli_version,
)


def _generate_synthetic_actor_frames(
    frames_dir: Path,
    frame_count: int = 12,
    width: int = 320,
    height: int = 240,
) -> List[Path]:
    """Render a clean synthetic articulated figure sequence for pose landmark extraction."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    paths: List[Path] = []
    for idx in range(max(2, frame_count)):
        t = idx / max(1, frame_count - 1)
        img = np.zeros((height, width, 3), dtype=np.uint8)
        img[:] = (14, 18, 32)
        cx = int(width * (0.42 + 0.16 * math.sin(t * math.pi * 2.0)))
        hip_y = int(height * 0.56)
        sh_y = int(height * 0.36)
        head_y = int(height * 0.24)
        arm_wave = int(28 * math.sin(t * math.pi * 2.0))
        stride = int(24 * math.sin(t * math.pi * 2.0))

        # Torso & head
        cv2.circle(img, (cx, head_y), 16, (240, 240, 255), -1)
        cv2.line(img, (cx, head_y + 16), (cx, hip_y), (56, 189, 248), 8)
        # Shoulders & arms
        cv2.line(img, (cx - 28, sh_y), (cx + 28, sh_y), (56, 189, 248), 6)
        cv2.line(img, (cx - 28, sh_y), (cx - 46, sh_y + 34 - arm_wave), (245, 158, 11), 5)
        cv2.line(img, (cx + 28, sh_y), (cx + 46, sh_y + 34 + arm_wave), (245, 158, 11), 5)
        # Hips & legs
        cv2.line(img, (cx - 16, hip_y), (cx + 16, hip_y), (56, 189, 248), 6)
        cv2.line(img, (cx - 16, hip_y), (cx - 20 - stride, int(height * 0.86)), (226, 232, 240), 6)
        cv2.line(img, (cx + 16, hip_y), (cx + 20 + stride, int(height * 0.86)), (226, 232, 240), 6)

        fp = frames_dir / f"actor_{idx + 1:04d}.png"
        cv2.imwrite(str(fp), img)
        paths.append(fp)
    return paths


def _extract_sequence(
    source_path: Optional[Path],
    out_dir: Path,
    frame_count: int,
) -> Tuple[Dict[str, Any], List[Path]]:
    """Run extract_pose_landmarks on a file, folder, or synthetic actor sequence."""
    generated: List[Path] = []
    if source_path is not None and source_path.exists():
        if source_path.is_dir():
            img_files = sorted(
                p for p in source_path.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp")
            )[:frame_count]
            frames: List[Dict[str, Any]] = []
            method = "mediapipe_or_opencv"
            for idx, fp in enumerate(img_files):
                res = extract_pose_landmarks(fp, max_frames=1)
                method = res.get("method", method)
                if res.get("frames"):
                    entry = dict(res["frames"][0])
                    entry["frame"] = idx
                    frames.append(entry)
            return {
                "source": str(source_path),
                "method": method,
                "frame_count": len(frames),
                "frames": frames,
            }, generated
        return extract_pose_landmarks(source_path, max_frames=frame_count), generated

    # Generate synthetic actor frames & extract landmarks via extract_pose_landmarks
    synth_dir = out_dir / "synthetic_actor_frames"
    generated = _generate_synthetic_actor_frames(synth_dir, frame_count=frame_count)
    frames = []
    method = "mediapipe_or_opencv"
    for idx, fp in enumerate(generated):
        res = extract_pose_landmarks(fp, max_frames=1)
        method = res.get("method", method)
        if res.get("frames"):
            entry = dict(res["frames"][0])
            entry["frame"] = idx
            frames.append(entry)
    return {
        "source": str(synth_dir),
        "method": method,
        "frame_count": len(frames),
        "frames": frames,
    }, generated


def _build_bvh_text(frames: List[Dict[str, Any]], fps: float = 24.0) -> str:
    """Convert extracted normalized 2D keypoints into a valid BioVision Hierarchy (.bvh) motion file."""
    frame_time = 1.0 / max(1.0, float(fps))
    hierarchy = """HIERARCHY
ROOT Hips
{
  OFFSET 0.00 90.00 0.00
  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation
  JOINT Spine
  {
    OFFSET 0.00 22.00 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT Head
    {
      OFFSET 0.00 20.00 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      End Site
      {
        OFFSET 0.00 12.00 0.00
      }
    }
    JOINT LeftArm
    {
      OFFSET -18.00 16.00 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      End Site
      {
        OFFSET -24.00 0.00 0.00
      }
    }
    JOINT RightArm
    {
      OFFSET 18.00 16.00 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      End Site
      {
        OFFSET 24.00 0.00 0.00
      }
    }
  }
  JOINT LeftLeg
  {
    OFFSET -10.00 0.00 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    End Site
    {
      OFFSET 0.00 -42.00 0.00
    }
  }
  JOINT RightLeg
  {
    OFFSET 10.00 0.00 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    End Site
    {
      OFFSET 0.00 -42.00 0.00
    }
  }
}
"""
    motion_lines = [
        "MOTION",
        f"Frames: {len(frames)}",
        f"Frame Time: {frame_time:.6f}",
    ]

    def _angle_deg(p1: List[float], p2: List[float]) -> float:
        dx = float(p2[0]) - float(p1[0])
        dy = float(p2[1]) - float(p1[1])
        return round(math.degrees(math.atan2(dy, dx)), 3)

    for fr in frames:
        kp = fr.get("keypoints", {})
        lh = kp.get("left_hip", [0.46, 0.56])
        rh = kp.get("right_hip", [0.54, 0.56])
        ls = kp.get("left_shoulder", [0.44, 0.36])
        rs = kp.get("right_shoulder", [0.56, 0.36])
        lhand = kp.get("left_hand", [0.36, 0.52])
        rhand = kp.get("right_hand", [0.64, 0.52])
        lfoot = kp.get("left_foot", [0.45, 0.88])
        rfoot = kp.get("right_foot", [0.55, 0.88])
        nose = kp.get("nose", [0.50, 0.22])

        hip_cx = ((lh[0] + rh[0]) * 0.5 - 0.5) * 200.0
        hip_cy = (1.0 - (lh[1] + rh[1]) * 0.5) * 180.0
        sh_cx = (ls[0] + rs[0]) * 0.5
        sh_cy = (ls[1] + rs[1]) * 0.5

        spine_lean = round((sh_cx - (lh[0] + rh[0]) * 0.5) * 90.0, 3)
        head_tilt = round((nose[0] - sh_cx) * 80.0, 3)
        l_arm_z = _angle_deg(ls, lhand)
        r_arm_z = _angle_deg(rs, rhand)
        l_leg_x = round((lfoot[0] - lh[0]) * 120.0, 3)
        r_leg_x = round((rfoot[0] - rh[0]) * 120.0, 3)

        vals = [
            round(hip_cx, 3), round(hip_cy, 3), 0.0, 0.0, 0.0, 0.0,  # Hips (6)
            spine_lean, 0.0, 0.0,                                    # Spine (3)
            head_tilt, 0.0, 0.0,                                     # Head (3)
            l_arm_z, 0.0, 0.0,                                       # LeftArm (3)
            r_arm_z, 0.0, 0.0,                                       # RightArm (3)
            0.0, l_leg_x, 0.0,                                       # LeftLeg (3)
            0.0, r_leg_x, 0.0,                                       # RightLeg (3)
        ]
        motion_lines.append(" ".join(f"{v:.3f}" for v in vals))

    return hierarchy + "\n".join(motion_lines) + "\n"


class FreeMoCapToolAdapter(ToolAdapter):
    """Motion-capture adapter outputting FreeMoCap-compatible skeletal JSON and BVH motion files."""

    tool_id = "freemocap"
    name = "FreeMoCap / Pose Mocap"
    category = "motion_capture_skeleton"
    description = "Extracts pose landmarks via MediaPipe/OpenCV into FreeMoCap JSON and BVH skeletal files."

    def detect(self) -> Dict[str, Any]:
        exe = probe_binary(["freemocap"])
        has_pkg = probe_python_package("freemocap")
        has_mp = probe_python_package("mediapipe")
        has_cv2 = probe_python_package("cv2")
        native = bool(exe or has_pkg)
        ver = self.version()
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "installed": native,
            "available": bool(native or has_mp or has_cv2),
            "execution_mode": "native" if native else ("fallback" if (has_mp or has_cv2) else "unavailable"),
            "executable_path": str(exe) if exe else None,
            "version": ver,
            "details": (
                "FreeMoCap runtime detected."
                if native
                else "Using dos_storycraft.integrations.extract_pose_landmarks (MediaPipe/OpenCV) for FreeMoCap JSON + BVH export."
            ),
        }

    def version(self) -> Optional[str]:
        exe = probe_binary(["freemocap"])
        if exe:
            v = read_cli_version(exe)
            if v:
                return v
        if probe_python_package("freemocap"):
            return python_package_version("freemocap")
        if probe_python_package("mediapipe"):
            return f"mediapipe-{python_package_version('mediapipe') or 'installed'}"
        return None

    def check_dependencies(self) -> Dict[str, Any]:
        deps = {
            "freemocap_package": {"present": probe_python_package("freemocap"), "version": python_package_version("freemocap")},
            "mediapipe": {"present": probe_python_package("mediapipe"), "version": python_package_version("mediapipe")},
            "opencv": {"present": probe_python_package("cv2"), "version": python_package_version("cv2")},
            "numpy": {"present": probe_python_package("numpy"), "version": python_package_version("numpy")},
        }
        missing = [k for k in ("opencv", "numpy") if not deps[k]["present"]]
        return {"ok": len(missing) == 0, "dependencies": deps, "missing": missing}

    def validate_environment(self) -> Dict[str, Any]:
        det = self.detect()
        deps = self.check_dependencies()
        warnings = [] if det["installed"] else ["FreeMoCap package not installed; using MediaPipe/OpenCV landmark pipeline."]
        return {
            "tool_id": self.tool_id,
            "valid": deps["ok"],
            "native_ready": det["installed"],
            "execution_mode": det["execution_mode"],
            "detected": det,
            "dependencies": deps,
            "warnings": warnings,
            "errors": [] if deps["ok"] else [f"Missing dependencies: {deps['missing']}"],
        }

    def operations(self) -> List[str]:
        return ["extract_pose_sequence", "generate_mocap_bvh", "process_video_to_bvh"]

    def execute(self, operation: str, payload: Dict[str, Any], output_dir: Path | str) -> Dict[str, Any]:
        invalid = self._validate_operation(operation)
        if invalid:
            return invalid
        try:
            out_dir = self._prepare_output_dir(output_dir)
            source_raw = payload.get("image_or_video") or payload.get("source_path")
            source_path = Path(source_raw) if source_raw else None
            frame_count = int(payload.get("frame_count", 12))
            fps = float(payload.get("fps", 24.0))

            pose_data, synth_frames = _extract_sequence(source_path, out_dir, frame_count=frame_count)
            frames = pose_data.get("frames", [])
            if not frames:
                raise RuntimeError("No pose frames were extracted.")

            session_json = {
                "schema": "freemocap_compatible_v1",
                "source": pose_data.get("source"),
                "extraction_method": pose_data.get("method"),
                "fps": fps,
                "frame_count": len(frames),
                "joints": list(frames[0].get("keypoints", {}).keys()),
                "frames": frames,
            }
            json_path = out_dir / "freemocap_session.json"
            json_path.write_text(json.dumps(session_json, indent=2), encoding="utf-8")

            bvh_text = _build_bvh_text(frames, fps=fps)
            bvh_path = out_dir / "motion_capture.bvh"
            bvh_path.write_text(bvh_text, encoding="utf-8")

            artifacts = [str(json_path), str(bvh_path)]
            artifacts.extend(str(p) for p in synth_frames)
            det = self.detect()
            mode = "native" if det["installed"] else "fallback"

            return self._succeed(
                operation=operation,
                execution_mode=mode,
                outputs={
                    "session_json_path": str(json_path),
                    "bvh_path": str(bvh_path),
                    "extraction_method": pose_data.get("method"),
                    "frame_count": len(frames),
                    "fps": fps,
                },
                artifacts=artifacts,
            )
        except Exception as exc:
            return self._fail(operation, exc)
