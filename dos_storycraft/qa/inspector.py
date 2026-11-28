"""Automated Quality Control & Media Integrity Inspector for DOS AI STORYCRAFT."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import cv2
import numpy as np

from dos_storycraft.core import GLOBAL_EVENT_BUS
from dos_storycraft.core.models import (
    QUALITY_PRESETS,
    CharacterBible,
    ProductionRequest,
    QACheckResult,
    QAReport,
    QualityTier,
    WorkflowType,
)


def _hex_to_rgb(hex_color: str) -> Optional[Tuple[int, int, int]]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return None
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return None


def _resolve_ffmpeg_binaries() -> Tuple[Optional[str], Optional[str]]:
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin:
        try:
            import imageio_ffmpeg

            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg_bin = None
    return ffmpeg_bin, ffprobe_bin


class QualityControlInspector:
    """Probes rendered media with FFmpeg/OpenCV/WAV analysis and emits actionable QAReports."""

    DEFAULT_THRESHOLDS: Dict[str, float] = {
        "min_overall_score": 70.0,
        "min_sharpness": 18.0,
        "min_motion_delta": 0.15,
        "min_brightness": 14.0,
        "max_brightness": 242.0,
        "min_contrast": 12.0,
        "min_audio_rms_db": -40.0,
        "max_audio_rms_db": -1.5,
        "max_clip_ratio": 0.05,
        "max_av_drift_sec": 0.75,
        "min_palette_match": 0.40,
    }

    def __init__(self, ffmpeg_path: Optional[str] = None, ffprobe_path: Optional[str] = None) -> None:
        detected_ffmpeg, detected_ffprobe = _resolve_ffmpeg_binaries()
        self.ffmpeg_path = ffmpeg_path or detected_ffmpeg
        self.ffprobe_path = ffprobe_path or detected_ffprobe

    def probe_media(self, media_path: Path | str) -> Dict[str, Any]:
        """Probe video/audio container metadata via ffprobe (if present) or ffmpeg -i."""
        p = Path(media_path)
        info: Dict[str, Any] = {
            "path": str(p),
            "exists": p.exists(),
            "file_size": p.stat().st_size if p.exists() else 0,
            "duration": 0.0,
            "width": 0,
            "height": 0,
            "fps": 0.0,
            "video_codec": None,
            "audio_codec": None,
            "has_video": False,
            "has_audio": False,
            "probe_tool": None,
        }
        if not p.exists() or info["file_size"] <= 0:
            return info

        # Prefer ffprobe JSON output when installed
        if self.ffprobe_path:
            try:
                proc = subprocess.run(
                    [
                        self.ffprobe_path,
                        "-v",
                        "quiet",
                        "-print_format",
                        "json",
                        "-show_format",
                        "-show_streams",
                        str(p),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    data = json.loads(proc.stdout)
                    info["probe_tool"] = "ffprobe"
                    fmt = data.get("format", {})
                    if fmt.get("duration"):
                        info["duration"] = round(float(fmt["duration"]), 4)
                    for st in data.get("streams", []):
                        if st.get("codec_type") == "video" and not info["has_video"]:
                            info["has_video"] = True
                            info["video_codec"] = st.get("codec_name")
                            info["width"] = int(st.get("width", 0) or 0)
                            info["height"] = int(st.get("height", 0) or 0)
                            rate = st.get("avg_frame_rate") or st.get("r_frame_rate") or "0/1"
                            if "/" in str(rate):
                                num, den = str(rate).split("/", 1)
                                if float(den) > 0:
                                    info["fps"] = round(float(num) / float(den), 3)
                        elif st.get("codec_type") == "audio" and not info["has_audio"]:
                            info["has_audio"] = True
                            info["audio_codec"] = st.get("codec_name")
                    return info
            except Exception:
                pass

        # Fallback: parse `ffmpeg -i` stderr (always available via imageio-ffmpeg)
        if self.ffmpeg_path:
            try:
                proc = subprocess.run(
                    [self.ffmpeg_path, "-hide_banner", "-i", str(p)],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                stderr = proc.stderr or ""
                info["probe_tool"] = "ffmpeg"

                dur_m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
                if dur_m:
                    h, m, s = int(dur_m.group(1)), int(dur_m.group(2)), float(dur_m.group(3))
                    info["duration"] = round(h * 3600 + m * 60 + s, 4)

                vid_m = re.search(
                    r"Stream\s+#\d+:\d+.*?Video:\s*([a-zA-Z0-9_]+).*?,\s*(\d{2,5})x(\d{2,5}).*?(\d+(?:\.\d+)?)\s*fps",
                    stderr,
                )
                if vid_m:
                    info["has_video"] = True
                    info["video_codec"] = vid_m.group(1)
                    info["width"] = int(vid_m.group(2))
                    info["height"] = int(vid_m.group(3))
                    info["fps"] = round(float(vid_m.group(4)), 3)

                aud_m = re.search(r"Stream\s+#\d+:\d+.*?Audio:\s*([a-zA-Z0-9_]+)", stderr)
                if aud_m:
                    info["has_audio"] = True
                    info["audio_codec"] = aud_m.group(1)
            except Exception:
                pass

        # OpenCV safety fill if container dimensions/fps still zero
        if info["width"] == 0 or info["fps"] == 0:
            cap = cv2.VideoCapture(str(p))
            if cap.isOpened():
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
                fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
                fc = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                if w > 0 and h > 0:
                    info["has_video"] = True
                    info["width"] = info["width"] or w
                    info["height"] = info["height"] or h
                if fps > 0:
                    info["fps"] = info["fps"] or round(fps, 3)
                if info["duration"] == 0.0 and fps > 0 and fc > 0:
                    info["duration"] = round(fc / fps, 4)
            cap.release()

        return info

    def _sample_video_metrics(
        self,
        video_path: Path,
        characters: List[CharacterBible],
        num_pairs: int = 10,
    ) -> Dict[str, Any]:
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return {"readable": False, "sampled_frames": 0}

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
        if total_frames <= 0:
            # Count sequentially if header missing
            frames_seq: List[np.ndarray] = []
            while len(frames_seq) < 120:
                ok, fr = cap.read()
                if not ok:
                    break
                frames_seq.append(fr)
            cap.release()
            total_frames = len(frames_seq)
            if total_frames == 0:
                return {"readable": False, "sampled_frames": 0}
            sample_indices = np.linspace(0, total_frames - 1, min(num_pairs * 2, total_frames), dtype=int).tolist()
            sampled_pairs = [(frames_seq[i], frames_seq[min(i + 1, total_frames - 1)]) for i in sample_indices[::2]]
        else:
            step_anchors = np.linspace(0, max(0, total_frames - 2), min(num_pairs, max(1, total_frames - 1)), dtype=int)
            sampled_pairs = []
            for idx in step_anchors:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
                ok1, f1 = cap.read()
                if not ok1 or f1 is None:
                    continue
                ok2, f2 = cap.read()
                sampled_pairs.append((f1, f2 if ok2 and f2 is not None else f1))
            cap.release()

        if not sampled_pairs:
            return {"readable": False, "sampled_frames": 0}

        brightness_vals: List[float] = []
        contrast_vals: List[float] = []
        sharpness_vals: List[float] = []
        motion_deltas: List[float] = []
        transition_deltas: List[float] = []
        palette_scores: List[float] = []

        target_rgbs: List[Tuple[int, int, int]] = []
        for ch in characters:
            for hx in ch.palette_hex:
                rgb = _hex_to_rgb(hx)
                if rgb is not None:
                    target_rgbs.append(rgb)
        palette_arr = np.array(target_rgbs, dtype=np.float32) if target_rgbs else None

        prev_hist: Optional[np.ndarray] = None
        for f1, f2 in sampled_pairs:
            gray1 = cv2.cvtColor(f1, cv2.COLOR_BGR2GRAY)
            brightness_vals.append(float(np.mean(gray1)))
            contrast_vals.append(float(np.std(gray1)))
            sharpness_vals.append(float(cv2.Laplacian(gray1, cv2.CV_64F).var()))

            if total_frames > 1:
                delta = float(np.mean(np.abs(f1.astype(np.float32) - f2.astype(np.float32))))
                motion_deltas.append(delta)

            # Histogram transition smoothness across timeline anchors
            hsv = cv2.cvtColor(f1, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if prev_hist is not None:
                corr = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL))
                transition_deltas.append(1.0 - max(-1.0, min(1.0, corr)))
            prev_hist = hist

            if palette_arr is not None and len(palette_arr) > 0:
                small_rgb = cv2.cvtColor(cv2.resize(f1, (64, 36)), cv2.COLOR_BGR2RGB).reshape(-1, 3).astype(np.float32)
                # Minimum Euclidean color distance in RGB normalized to [0..1]
                dists = np.linalg.norm(small_rgb[:, None, :] - palette_arr[None, :, :], axis=2)
                min_dist = np.min(dists, axis=1)
                # Pixels within 95 RGB distance count as palette-harmonious
                match_ratio = float(np.mean(min_dist <= 95.0))
                palette_scores.append(match_ratio)

        cuts_detected = sum(1 for td in transition_deltas if td >= 0.45)
        return {
            "readable": True,
            "total_frames": total_frames,
            "fps_cap": round(fps, 3),
            "sampled_frames": len(sampled_pairs),
            "mean_brightness": round(float(np.mean(brightness_vals)), 2),
            "mean_contrast": round(float(np.mean(contrast_vals)), 2),
            "mean_sharpness": round(float(np.mean(sharpness_vals)), 2),
            "mean_motion_delta": round(float(np.mean(motion_deltas)) if motion_deltas else 0.0, 3),
            "max_motion_delta": round(float(np.max(motion_deltas)) if motion_deltas else 0.0, 3),
            "transitions_detected": cuts_detected,
            "palette_match_ratio": round(float(np.mean(palette_scores)), 3) if palette_scores else None,
        }

    def _analyze_wav_pcm(self, wav_path: Path) -> Dict[str, Any]:
        with wave.open(str(wav_path), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            n_frames = wf.getnframes()
            raw = wf.readframes(n_frames)

        if n_frames == 0 or sample_rate <= 0:
            return {"valid": False, "duration_sec": 0.0}

        if sample_width == 2:
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sample_width == 4:
            samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0

        if channels > 1:
            samples = samples.reshape(-1, channels).mean(axis=1)

        rms = float(np.sqrt(np.mean(samples ** 2))) if len(samples) else 0.0
        rms_db = round(20.0 * math.log10(max(rms, 1e-9)), 2)
        peak = round(float(np.max(np.abs(samples))) if len(samples) else 0.0, 4)
        clip_ratio = round(float(np.mean(np.abs(samples) >= 0.99)) if len(samples) else 0.0, 5)

        # Measure non-silent 50ms windows
        win = max(1, int(sample_rate * 0.05))
        trimmed = samples[: (len(samples) // win) * win]
        if len(trimmed) > 0:
            blocks = trimmed.reshape(-1, win)
            block_rms = np.sqrt(np.mean(blocks ** 2, axis=1))
            non_silent_ratio = round(float(np.mean(block_rms > 0.005)), 3)
        else:
            non_silent_ratio = 1.0 if rms > 0.005 else 0.0

        return {
            "valid": True,
            "duration_sec": round(n_frames / sample_rate, 4),
            "sample_rate": sample_rate,
            "rms_db": rms_db,
            "peak_amplitude": peak,
            "clipped_ratio": clip_ratio,
            "non_silent_ratio": non_silent_ratio,
        }

    def analyze_audio(
        self,
        video_path: Optional[Path] = None,
        audio_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Analyze audio from an external WAV or extracted from an MP4 via FFmpeg."""
        if audio_path and Path(audio_path).exists() and Path(audio_path).suffix.lower() == ".wav":
            try:
                return self._analyze_wav_pcm(Path(audio_path))
            except Exception as exc:
                return {"valid": False, "error": str(exc)}

        target = Path(audio_path) if audio_path else video_path
        if not target or not target.exists() or not self.ffmpeg_path:
            return {"valid": False, "error": "No audio source or ffmpeg unavailable"}

        with tempfile.TemporaryDirectory() as tmpdir:
            wav_tmp = Path(tmpdir) / "qa_audio.wav"
            proc = subprocess.run(
                [
                    self.ffmpeg_path,
                    "-y",
                    "-i",
                    str(target),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "22050",
                    "-acodec",
                    "pcm_s16le",
                    str(wav_tmp),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0 or not wav_tmp.exists():
                return {"valid": False, "error": "Failed to extract audio stream"}
            return self._analyze_wav_pcm(wav_tmp)

    def inspect(
        self,
        video_path: Path | str,
        request: Optional[ProductionRequest] = None,
        characters: Optional[Dict[str, CharacterBible] | Iterable[CharacterBible]] = None,
        expected_duration_sec: Optional[float] = None,
        audio_path: Optional[Path | str] = None,
        thresholds: Optional[Dict[str, float]] = None,
        require_audio: bool = True,
        revision_count: int = 0,
    ) -> QAReport:
        """Execute full video + audio + continuity inspection and return a QAReport."""
        vpath = Path(video_path)
        cfg = {**self.DEFAULT_THRESHOLDS, **(thresholds or {})}
        project_id = request.project_id if request else vpath.stem
        target_dur = expected_duration_sec if expected_duration_sec is not None else (request.target_duration_sec if request else None)

        char_list: List[CharacterBible] = []
        if isinstance(characters, dict):
            char_list = list(characters.values())
        elif characters is not None:
            char_list = list(characters)

        motion_agent = "animator_3d" if request and request.workflow == WorkflowType.STORY_3D else "animation_2d_director"

        probe = self.probe_media(vpath)
        checks: List[QACheckResult] = []

        # 1. Container & Video Stream Integrity
        min_w, min_h = 320, 240
        if request and request.quality_tier in QUALITY_PRESETS:
            preset = QUALITY_PRESETS[request.quality_tier]
            min_w = int(preset.width * 0.75)
            min_h = int(preset.height * 0.75)

        container_ok = bool(probe["exists"] and probe["file_size"] > 1024 and probe["has_video"] and probe["width"] >= min_w and probe["height"] >= min_h)
        checks.append(
            QACheckResult(
                check_name="container_and_stream_integrity",
                passed=container_ok,
                score=100.0 if container_ok else 0.0,
                details=(
                    f"MP4 valid ({probe['width']}x{probe['height']}, codec={probe['video_codec']}, size={probe['file_size']}B)"
                    if container_ok
                    else f"Invalid/undersized video container (exists={probe['exists']}, size={probe['file_size']}, dims={probe['width']}x{probe['height']}, min={min_w}x{min_h})"
                ),
                remediation_agent=None if container_ok else "video_editor",
                remediation_action=None if container_ok else "Re-encode master MP4 with valid H.264 stream matching target quality preset.",
            )
        )

        # Short-circuit if file cannot be read at all
        if not probe["exists"] or not probe["has_video"]:
            report = QAReport(
                project_id=project_id,
                passed=False,
                overall_score=0.0,
                checks=checks,
                media_probe=probe,
                revision_count=revision_count,
            )
            GLOBAL_EVENT_BUS.emit("qa_completed", "qa_inspector", f"QA failed early for {project_id}", {"passed": False, "score": 0.0})
            return report

        # 2. Duration & FPS Check
        dur = float(probe["duration"] or 0.0)
        fps = float(probe["fps"] or 0.0)
        dur_ok = dur > 0.2
        if target_dur and target_dur > 0:
            dur_ok = abs(dur - target_dur) <= max(1.5, target_dur * 0.25)
        fps_ok = fps >= 10.0
        timing_ok = dur_ok and fps_ok
        timing_score = 100.0 if timing_ok else (50.0 if (dur_ok or fps_ok) else 10.0)
        checks.append(
            QACheckResult(
                check_name="duration_and_fps_accuracy",
                passed=timing_ok,
                score=timing_score,
                details=f"duration={dur:.2f}s (target={target_dur}), fps={fps:.2f}",
                remediation_agent=None if timing_ok else "video_editor",
                remediation_action=None if timing_ok else "Adjust shot pacing or ffmpeg frame rate to align final duration and FPS.",
            )
        )

        # Sample frames via OpenCV
        vmetrics = self._sample_video_metrics(vpath, char_list)
        probe.update({k: v for k, v in vmetrics.items() if k != "readable"})

        if not vmetrics.get("readable"):
            checks.append(
                QACheckResult(
                    check_name="frame_decode_readability",
                    passed=False,
                    score=0.0,
                    details="OpenCV VideoCapture could not decode video frames.",
                    remediation_agent="video_editor",
                    remediation_action="Re-mux or re-encode video with standard yuv420p pixel format.",
                )
            )
        else:
            # 3. Brightness / Exposure
            bright = vmetrics["mean_brightness"]
            bright_ok = cfg["min_brightness"] <= bright <= cfg["max_brightness"]
            bright_score = 100.0 if bright_ok else max(0.0, 100.0 - min(abs(bright - cfg["min_brightness"]), abs(bright - cfg["max_brightness"])) * 2.5)
            checks.append(
                QACheckResult(
                    check_name="brightness_and_exposure",
                    passed=bright_ok,
                    score=round(bright_score, 2),
                    details=f"Mean luma={bright:.2f} (allowed [{cfg['min_brightness']}, {cfg['max_brightness']}])",
                    remediation_agent=None if bright_ok else "lighting_director",
                    remediation_action=None if bright_ok else "Rebalance scene key/ambient lighting exposure to prevent crushed blacks or clipped highlights.",
                )
            )

            # 4. Contrast Dynamic Range
            contrast = vmetrics["mean_contrast"]
            contrast_ok = contrast >= cfg["min_contrast"]
            contrast_score = round(min(100.0, (contrast / max(1.0, cfg["min_contrast"] * 2.2)) * 100.0), 2)
            checks.append(
                QACheckResult(
                    check_name="contrast_dynamic_range",
                    passed=contrast_ok,
                    score=contrast_score,
                    details=f"Luma std-dev={contrast:.2f} (min={cfg['min_contrast']})",
                    remediation_agent=None if contrast_ok else "color_grader",
                    remediation_action=None if contrast_ok else "Increase tonal contrast curve and highlight/shadow separation.",
                )
            )

            # 5. Sharpness (Laplacian Variance)
            sharp = vmetrics["mean_sharpness"]
            sharp_ok = sharp >= cfg["min_sharpness"]
            sharp_score = round(min(100.0, (sharp / max(1.0, cfg["min_sharpness"] * 2.5)) * 100.0), 2)
            checks.append(
                QACheckResult(
                    check_name="frame_sharpness",
                    passed=sharp_ok,
                    score=sharp_score,
                    details=f"Laplacian variance={sharp:.2f} (min={cfg['min_sharpness']})",
                    remediation_agent=None if sharp_ok else "cinematographer",
                    remediation_action=None if sharp_ok else "Sharpen render scale, raise sample sharpness, or reduce excessive blur.",
                )
            )

            # 6. Motion Continuity (No frozen/dead video)
            mdelta = vmetrics["mean_motion_delta"]
            motion_ok = mdelta >= cfg["min_motion_delta"]
            motion_score = round(min(100.0, (mdelta / max(0.01, cfg["min_motion_delta"] * 6.0)) * 100.0), 2) if motion_ok else 15.0
            checks.append(
                QACheckResult(
                    check_name="motion_continuity",
                    passed=motion_ok,
                    score=motion_score,
                    details=f"Mean frame-to-frame delta={mdelta:.3f} (min={cfg['min_motion_delta']})",
                    remediation_agent=None if motion_ok else motion_agent,
                    remediation_action=None if motion_ok else "Inject character/camera keyframe interpolation; rendered video appears static/frozen.",
                )
            )

            # 7. Transition Detection
            trans_count = int(vmetrics.get("transitions_detected", 0))
            checks.append(
                QACheckResult(
                    check_name="transition_detection",
                    passed=True,
                    score=100.0,
                    details=f"Sampled {vmetrics['sampled_frames']} frame anchors; detected {trans_count} shot transitions.",
                )
            )

            # 8. Palette Consistency against CharacterBible
            pal_ratio = vmetrics.get("palette_match_ratio")
            if pal_ratio is not None:
                pal_ok = pal_ratio >= cfg["min_palette_match"]
                pal_score = round(min(100.0, (pal_ratio / max(0.01, cfg["min_palette_match"] * 1.4)) * 100.0), 2)
                checks.append(
                    QACheckResult(
                        check_name="character_palette_consistency",
                        passed=pal_ok,
                        score=pal_score,
                        details=f"CharacterBible palette presence={pal_ratio:.3f} (min={cfg['min_palette_match']})",
                        remediation_agent=None if pal_ok else "character_designer",
                        remediation_action=None if pal_ok else "Re-lock character fill/accent colors to CharacterBible palette_hex before re-render.",
                    )
                )
            else:
                checks.append(
                    QACheckResult(
                        check_name="character_palette_consistency",
                        passed=True,
                        score=90.0,
                        details="No CharacterBible palette provided; skipped strict palette lock.",
                    )
                )

        # 9 & 10. Audio Analysis (non-silence, clipping, RMS loudness, A/V sync)
        if probe["has_audio"] or audio_path is not None:
            ametrics = self.analyze_audio(video_path=vpath, audio_path=Path(audio_path) if audio_path else None)
            probe["audio_metrics"] = ametrics
            if not ametrics.get("valid"):
                checks.append(
                    QACheckResult(
                        check_name="audio_presence_and_levels",
                        passed=False,
                        score=0.0,
                        details=f"Audio stream unreadable: {ametrics.get('error', 'unknown')}",
                        remediation_agent="sound_mixer_master",
                        remediation_action="Re-export WAV master and remux AAC audio stream into MP4.",
                    )
                )
            else:
                rms_db = ametrics["rms_db"]
                non_silent = ametrics["non_silent_ratio"]
                lvl_ok = (cfg["min_audio_rms_db"] <= rms_db <= cfg["max_audio_rms_db"]) and (non_silent >= 0.15)
                lvl_score = 100.0 if lvl_ok else max(10.0, 100.0 - abs(rms_db - (-18.0)) * 2.0)
                checks.append(
                    QACheckResult(
                        check_name="audio_presence_and_levels",
                        passed=lvl_ok,
                        score=round(min(100.0, lvl_score), 2),
                        details=f"RMS={rms_db} dBFS, non_silent_ratio={non_silent:.3f}",
                        remediation_agent=None if lvl_ok else "sound_mixer_master",
                        remediation_action=None if lvl_ok else "Normalize audio loudness toward -16/-14 LUFS and remove dead silence.",
                    )
                )

                clip_ratio = ametrics["clipped_ratio"]
                adur = ametrics["duration_sec"]
                av_drift = abs(adur - dur) if dur > 0 else 0.0
                sync_clip_ok = (clip_ratio <= cfg["max_clip_ratio"]) and (av_drift <= cfg["max_av_drift_sec"])
                sync_score = 100.0 if sync_clip_ok else max(10.0, 100.0 - av_drift * 40.0 - clip_ratio * 500.0)
                checks.append(
                    QACheckResult(
                        check_name="audio_clipping_and_av_sync",
                        passed=sync_clip_ok,
                        score=round(min(100.0, sync_score), 2),
                        details=f"clipped_ratio={clip_ratio:.5f}, audio_dur={adur:.2f}s, video_dur={dur:.2f}s, drift={av_drift:.3f}s",
                        remediation_agent=None if sync_clip_ok else "sound_mixer_master",
                        remediation_action=None if sync_clip_ok else "Apply true-peak limiter (-1.0 dBTP) and pad/trim audio stem to match video duration.",
                    )
                )
        elif require_audio:
            checks.append(
                QACheckResult(
                    check_name="audio_presence_and_levels",
                    passed=False,
                    score=0.0,
                    details="No audio stream found in rendered MP4.",
                    remediation_agent="sound_mixer_master",
                    remediation_action="Synthesize voice/SFX/music stems and mux AAC audio into final MP4.",
                )
            )

        overall_score = round(sum(c.score for c in checks) / max(1, len(checks)), 2)
        all_passed = all(c.passed for c in checks) and overall_score >= cfg["min_overall_score"]

        report = QAReport(
            project_id=project_id,
            passed=all_passed,
            overall_score=overall_score,
            checks=checks,
            media_probe=probe,
            revision_count=revision_count,
        )
        GLOBAL_EVENT_BUS.emit(
            "qa_completed",
            "qa_inspector",
            f"QA {'PASSED' if all_passed else 'FAILED'} for {project_id} (score={overall_score})",
            {"project_id": project_id, "passed": all_passed, "overall_score": overall_score},
        )
        return report
