"""FFmpeg adapter for video encoding, muxing, concatenation, color grading, and media probing."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


def find_ffmpeg_exe() -> Optional[Path]:
    """Locate FFmpeg binary via imageio_ffmpeg, system PATH, or Playwright cache."""
    try:
        import imageio_ffmpeg  # type: ignore

        exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
        if exe.exists():
            return exe
    except Exception:
        pass

    which_exe = shutil.which("ffmpeg")
    if which_exe:
        return Path(which_exe)

    # Fallback: Playwright bundled ffmpeg on Windows
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        pw_root = Path(local_app) / "ms-playwright"
        if pw_root.exists():
            for candidate in sorted(pw_root.glob("ffmpeg-*/ffmpeg-win64.exe"), reverse=True):
                if candidate.exists():
                    return candidate
            for candidate in sorted(pw_root.glob("ffmpeg-*/ffmpeg"), reverse=True):
                if candidate.exists():
                    return candidate
    return None


def _run_ffmpeg(
    ffmpeg_exe: Path,
    args: Sequence[str],
    check: bool = True,
    timeout_sec: int = 300,
) -> subprocess.CompletedProcess[str]:
    cmd = [str(ffmpeg_exe), "-y", "-hide_banner", *args]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_sec,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"FFmpeg command failed (code {proc.returncode}): {' '.join(cmd)}\n{proc.stderr[-1500:]}")
    return proc


COLOR_GRADE_PRESETS: Dict[str, str] = {
    "cinematic_teal_orange": (
        "colorbalance=rs=0.05:gs=-0.02:bs=-0.07:rm=0.03:gm=0.00:bm=-0.04:rh=0.06:gh=0.01:bh=-0.05,"
        "eq=contrast=1.07:saturation=1.10:brightness=0.01,"
        "vignette=angle=PI/6"
    ),
    "warm_golden_hour": (
        "colorbalance=rs=0.09:gs=0.03:bs=-0.08:rm=0.06:gm=0.02:bm=-0.06,"
        "eq=contrast=1.04:saturation=1.14:gamma=1.03,"
        "vignette=angle=PI/7"
    ),
    "anime_vibrant": (
        "eq=contrast=1.08:saturation=1.22:brightness=0.02,"
        "unsharp=3:3:0.35:3:3:0.0"
    ),
    "scifi_cyan": (
        "colorbalance=rs=-0.07:gs=0.02:bs=0.09:rm=-0.04:gm=0.02:bm=0.06,"
        "eq=contrast=1.10:saturation=1.06,"
        "vignette=angle=PI/6"
    ),
    "noir_dramatic": (
        "eq=contrast=1.22:saturation=0.28:brightness=-0.02,"
        "vignette=angle=PI/5"
    ),
    "soft_storybook": (
        "colorbalance=rs=0.04:gs=0.02:bs=-0.02,"
        "eq=contrast=1.02:saturation=1.08:gamma=1.05"
    ),
    "neutral": "null",
}


class FFmpegAdapter(SoftwareAdapter):
    """Native FFmpeg adapter supporting encoding, muxing, concatenation, grading, and media probing."""

    adapter_id = "ffmpeg"
    name = "FFmpeg"
    category = "video_audio_encoding"

    def __init__(self, ffmpeg_path: Optional[Path | str] = None) -> None:
        self._explicit_path = Path(ffmpeg_path) if ffmpeg_path else None

    def executable(self) -> Path:
        exe = self._explicit_path if (self._explicit_path and self._explicit_path.exists()) else find_ffmpeg_exe()
        if exe is None:
            raise FileNotFoundError("FFmpeg executable could not be located via imageio_ffmpeg, PATH, or Playwright.")
        return exe

    def probe(self) -> AdapterStatus:
        exe = self._explicit_path if (self._explicit_path and self._explicit_path.exists()) else find_ffmpeg_exe()
        caps = [
            AdapterCapability(
                name="frames_to_mp4",
                description="Encode PNG/JPEG frame sequences into H.264 MP4",
                supported_formats=["png", "jpg", "mp4"],
                native_execution=True,
            ),
            AdapterCapability(
                name="mux_audio_video",
                description="Mux video and WAV/MP3 audio streams with AAC encoding",
                supported_formats=["mp4", "wav", "mp3", "aac"],
                native_execution=True,
            ),
            AdapterCapability(
                name="concat_videos",
                description="Concatenate multiple video clips seamlessly",
                supported_formats=["mp4", "mov", "webm"],
                native_execution=True,
            ),
            AdapterCapability(
                name="apply_color_grade",
                description="Apply cinematic LUT-style color grading and vignette filters",
                supported_formats=["mp4"],
                native_execution=True,
            ),
            AdapterCapability(
                name="probe_media",
                description="Inspect media duration, resolution, fps, codecs, and bitrate",
                supported_formats=["mp4", "wav", "mp3", "webm", "mov"],
                native_execution=True,
            ),
        ]
        if exe is None:
            return AdapterStatus(
                adapter_id=self.adapter_id,
                name=self.name,
                category=self.category,
                available=False,
                execution_mode="unavailable",
                capabilities=caps,
                notes="FFmpeg binary not found.",
            )

        version_str: Optional[str] = None
        try:
            proc = subprocess.run(
                [str(exe), "-version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
            first_line = (proc.stdout or proc.stderr).splitlines()[0] if (proc.stdout or proc.stderr) else ""
            m = re.search(r"ffmpeg version\s+([^\s]+)", first_line)
            version_str = m.group(1) if m else first_line[:60]
        except Exception:
            pass

        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native",
            executable_path=str(exe),
            version=version_str,
            capabilities=caps,
            notes="Verified FFmpeg binary ready for H.264/AAC encoding and probing.",
        )

    def frames_to_mp4(
        self,
        frames_dir: Path | str,
        pattern: str = "frame_%05d.png",
        output_mp4: Path | str = "output.mp4",
        fps: int = 24,
        crf: int = 20,
        pix_fmt: str = "yuv420p",
        scale: Optional[Tuple[int, int]] = None,
    ) -> Path:
        exe = self.executable()
        fdir = Path(frames_dir)
        out = Path(output_mp4)
        out.parent.mkdir(parents=True, exist_ok=True)

        vf_parts: List[str] = []
        if scale is not None:
            w, h = int(scale[0]), int(scale[1])
            w += w % 2
            h += h % 2
            vf_parts.append(f"scale={w}:{h}:flags=lanczos")
        else:
            vf_parts.append("pad=ceil(iw/2)*2:ceil(ih/2)*2")
        vf_str = ",".join(vf_parts)

        # Support printf-style sequence patterns (e.g., frame_%05d.png) or glob patterns (e.g., *.png)
        if "%" in pattern:
            input_path = str(fdir / pattern)
            args = [
                "-framerate",
                str(fps),
                "-i",
                input_path,
                "-vf",
                vf_str,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                str(crf),
                "-pix_fmt",
                pix_fmt,
                "-movflags",
                "+faststart",
                str(out),
            ]
            _run_ffmpeg(exe, args)
            return out

        matched = sorted(fdir.glob(pattern))
        if not matched:
            raise FileNotFoundError(f"No frames matching '{pattern}' found in {fdir}")
        frame_dur = 1.0 / max(1, fps)
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
            for fp in matched:
                safe = fp.resolve().as_posix().replace("'", r"'\''")
                tf.write(f"file '{safe}'\n")
                tf.write(f"duration {frame_dur:.6f}\n")
            last_safe = matched[-1].resolve().as_posix().replace("'", r"'\''")
            tf.write(f"file '{last_safe}'\n")
            list_path = Path(tf.name)
        try:
            args = [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-vsync",
                "vfr",
                "-r",
                str(fps),
                "-vf",
                vf_str,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                str(crf),
                "-pix_fmt",
                pix_fmt,
                "-movflags",
                "+faststart",
                str(out),
            ]
            _run_ffmpeg(exe, args)
        finally:
            list_path.unlink(missing_ok=True)
        return out

    def mux_audio_video(
        self,
        video_path: Path | str,
        audio_path: Path | str,
        output_mp4: Path | str,
        audio_bitrate: str = "192k",
        match_video_duration: bool = True,
    ) -> Path:
        exe = self.executable()
        vpath = Path(video_path)
        apath = Path(audio_path)
        out = Path(output_mp4)
        out.parent.mkdir(parents=True, exist_ok=True)

        args = [
            "-i",
            str(vpath),
            "-i",
            str(apath),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            audio_bitrate,
            "-ac",
            "2",
        ]
        if match_video_duration:
            args.extend(["-af", "apad", "-shortest"])
        args.extend(["-movflags", "+faststart", str(out)])
        _run_ffmpeg(exe, args)
        return out

    def concat_videos(
        self,
        video_paths: Sequence[Path | str],
        output_mp4: Path | str,
        reencode: bool = False,
        fps: int = 24,
        crf: int = 20,
    ) -> Path:
        exe = self.executable()
        paths = [Path(p) for p in video_paths]
        if not paths:
            raise ValueError("concat_videos requires at least one video path")
        out = Path(output_mp4)
        out.parent.mkdir(parents=True, exist_ok=True)

        if len(paths) == 1 and not reencode:
            shutil.copy2(paths[0], out)
            return out

        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
            for vp in paths:
                safe = vp.resolve().as_posix().replace("'", r"'\''")
                tf.write(f"file '{safe}'\n")
            list_path = Path(tf.name)

        try:
            if not reencode:
                try:
                    _run_ffmpeg(
                        exe,
                        [
                            "-f",
                            "concat",
                            "-safe",
                            "0",
                            "-i",
                            str(list_path),
                            "-c",
                            "copy",
                            "-movflags",
                            "+faststart",
                            str(out),
                        ],
                    )
                    return out
                except RuntimeError:
                    pass  # Fall back to normalized re-encoding if streams differ

            _run_ffmpeg(
                exe,
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_path),
                    "-r",
                    str(fps),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "medium",
                    "-crf",
                    str(crf),
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    str(out),
                ],
            )
        finally:
            list_path.unlink(missing_ok=True)
        return out

    def apply_color_grade(
        self,
        video_path: Path | str,
        output_mp4: Path | str,
        preset: str = "cinematic_teal_orange",
        crf: int = 19,
    ) -> Path:
        exe = self.executable()
        vpath = Path(video_path)
        out = Path(output_mp4)
        out.parent.mkdir(parents=True, exist_ok=True)

        vf = COLOR_GRADE_PRESETS.get(preset, COLOR_GRADE_PRESETS["cinematic_teal_orange"])
        if vf == "null":
            shutil.copy2(vpath, out)
            return out

        _run_ffmpeg(
            exe,
            [
                "-i",
                str(vpath),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(out),
            ],
        )
        return out

    def probe_media(self, media_path: Path | str) -> Dict[str, Any]:
        p = Path(media_path)
        if not p.exists():
            return {
                "path": str(p),
                "exists": False,
                "file_size_bytes": 0,
                "duration_sec": 0.0,
                "width": None,
                "height": None,
                "resolution": None,
                "fps": None,
                "video_codec": None,
                "audio_codec": None,
                "bitrate_kbps": None,
                "has_video": False,
                "has_audio": False,
            }

        exe = self.executable()
        proc = subprocess.run(
            [str(exe), "-hide_banner", "-i", str(p)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        stderr = proc.stderr or ""

        duration_sec = 0.0
        bitrate_kbps: Optional[int] = None
        dur_match = re.search(
            r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)(?:,\s*start:[^,]+)?(?:,\s*bitrate:\s*(\d+)\s*kb/s)?",
            stderr,
        )
        if dur_match:
            hrs, mins, secs = int(dur_match.group(1)), int(dur_match.group(2)), float(dur_match.group(3))
            duration_sec = round(hrs * 3600 + mins * 60 + secs, 3)
            if dur_match.group(4):
                bitrate_kbps = int(dur_match.group(4))

        video_codec: Optional[str] = None
        pixel_format: Optional[str] = None
        width: Optional[int] = None
        height: Optional[int] = None
        fps: Optional[float] = None
        vid_match = re.search(
            r"Stream\s+#\d+:\d+(?:\[[^\]]+\])?(?:\([^)]*\))?:\s*Video:\s*([^,\s]+)(?:[^,]*),\s*([^,\s(]+)(?:\([^)]*\))?,\s*(\d+)x(\d+)(?:[^,]*,)?(?:.*?(\d+(?:\.\d+)?)\s*(?:fps|tbr))?",
            stderr,
        )
        if vid_match:
            video_codec = vid_match.group(1)
            pixel_format = vid_match.group(2)
            width = int(vid_match.group(3))
            height = int(vid_match.group(4))
            if vid_match.group(5):
                fps = float(vid_match.group(5))

        audio_codec: Optional[str] = None
        audio_sample_rate: Optional[int] = None
        audio_channels: Optional[str] = None
        aud_match = re.search(
            r"Stream\s+#\d+:\d+(?:\[[^\]]+\])?(?:\([^)]*\))?:\s*Audio:\s*([^,\s]+)(?:[^,]*),\s*(\d+)\s*Hz,\s*([^,\r\n]+)",
            stderr,
        )
        if aud_match:
            audio_codec = aud_match.group(1)
            audio_sample_rate = int(aud_match.group(2))
            audio_channels = aud_match.group(3).strip()

        return {
            "path": str(p),
            "exists": True,
            "file_size_bytes": p.stat().st_size,
            "duration_sec": duration_sec,
            "width": width,
            "height": height,
            "resolution": f"{width}x{height}" if width and height else None,
            "fps": fps,
            "video_codec": video_codec,
            "pixel_format": pixel_format,
            "audio_codec": audio_codec,
            "audio_sample_rate": audio_sample_rate,
            "audio_channels": audio_channels,
            "bitrate_kbps": bitrate_kbps,
            "has_video": video_codec is not None,
            "has_audio": audio_codec is not None,
        }


_DEFAULT_FFMPEG = FFmpegAdapter()


def frames_to_mp4(
    frames_dir: Path | str,
    pattern: str = "frame_%05d.png",
    output_mp4: Path | str = "output.mp4",
    fps: int = 24,
    crf: int = 20,
    pix_fmt: str = "yuv420p",
    scale: Optional[Tuple[int, int]] = None,
) -> Path:
    return _DEFAULT_FFMPEG.frames_to_mp4(
        frames_dir=frames_dir,
        pattern=pattern,
        output_mp4=output_mp4,
        fps=fps,
        crf=crf,
        pix_fmt=pix_fmt,
        scale=scale,
    )


def mux_audio_video(
    video_path: Path | str,
    audio_path: Path | str,
    output_mp4: Path | str,
    audio_bitrate: str = "192k",
    match_video_duration: bool = True,
) -> Path:
    return _DEFAULT_FFMPEG.mux_audio_video(
        video_path=video_path,
        audio_path=audio_path,
        output_mp4=output_mp4,
        audio_bitrate=audio_bitrate,
        match_video_duration=match_video_duration,
    )


def concat_videos(
    video_paths: Sequence[Path | str],
    output_mp4: Path | str,
    reencode: bool = False,
    fps: int = 24,
    crf: int = 20,
) -> Path:
    return _DEFAULT_FFMPEG.concat_videos(
        video_paths=video_paths,
        output_mp4=output_mp4,
        reencode=reencode,
        fps=fps,
        crf=crf,
    )


def apply_color_grade(
    video_path: Path | str,
    output_mp4: Path | str,
    preset: str = "cinematic_teal_orange",
    crf: int = 19,
) -> Path:
    return _DEFAULT_FFMPEG.apply_color_grade(
        video_path=video_path,
        output_mp4=output_mp4,
        preset=preset,
        crf=crf,
    )


def probe_media(media_path: Path | str) -> Dict[str, Any]:
    return _DEFAULT_FFMPEG.probe_media(media_path)
