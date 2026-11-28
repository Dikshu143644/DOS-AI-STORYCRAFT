"""FFmpeg video/audio encoding and probing tool integration adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from dos_storycraft.integrations.ffmpeg_adapter import FFmpegAdapter as CoreFFmpegAdapter, find_ffmpeg_exe
from integrations.base import ToolAdapter, read_cli_version


class FFmpegToolAdapter(ToolAdapter):
    """Dedicated adapter wrapping FFmpeg encoding, muxing, grading, and media probing."""

    tool_id = "ffmpeg"
    name = "FFmpeg"
    category = "video_audio_encoding"
    description = "Video frame-to-MP4 encoding, audio muxing, concatenation, color grading, and media probing."

    def __init__(self, ffmpeg_path: Optional[Path | str] = None) -> None:
        super().__init__()
        self._core = CoreFFmpegAdapter(ffmpeg_path=ffmpeg_path)
        self._explicit_path = Path(ffmpeg_path) if ffmpeg_path else None

    def _exe(self) -> Optional[Path]:
        if self._explicit_path and self._explicit_path.exists():
            return self._explicit_path
        return find_ffmpeg_exe()

    def detect(self) -> Dict[str, Any]:
        exe = self._exe()
        ver = self.version() if exe else None
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "installed": bool(exe),
            "available": bool(exe),
            "execution_mode": "native" if exe else "unavailable",
            "executable_path": str(exe) if exe else None,
            "version": ver,
            "details": "FFmpeg binary ready for H.264/AAC encoding and probing." if exe else "FFmpeg binary not found.",
        }

    def version(self) -> Optional[str]:
        exe = self._exe()
        if not exe:
            return None
        return read_cli_version(exe, args=("-version",), pattern=r"ffmpeg version\s+([^\s]+)")

    def check_dependencies(self) -> Dict[str, Any]:
        exe = self._exe()
        deps = {
            "ffmpeg_executable": {"present": bool(exe), "path": str(exe) if exe else None},
            "dos_storycraft_ffmpeg_adapter": {"present": True},
        }
        missing = [] if exe else ["ffmpeg_executable"]
        return {"ok": bool(exe), "dependencies": deps, "missing": missing}

    def validate_environment(self) -> Dict[str, Any]:
        det = self.detect()
        deps = self.check_dependencies()
        errors = [] if det["installed"] else ["FFmpeg executable not found via imageio_ffmpeg, PATH, or Playwright."]
        return {
            "tool_id": self.tool_id,
            "valid": bool(det["installed"]),
            "native_ready": bool(det["installed"]),
            "execution_mode": det["execution_mode"],
            "detected": det,
            "dependencies": deps,
            "warnings": [],
            "errors": errors,
        }

    def operations(self) -> List[str]:
        return ["frames_to_mp4", "probe_media", "mux_audio_video", "concat_videos", "apply_color_grade"]

    def execute(self, operation: str, payload: Dict[str, Any], output_dir: Path | str) -> Dict[str, Any]:
        invalid = self._validate_operation(operation)
        if invalid:
            return invalid
        try:
            out_dir = self._prepare_output_dir(output_dir)
            if self._exe() is None:
                return self._fail(operation, FileNotFoundError("FFmpeg executable not found."), execution_mode="unavailable")

            if operation == "frames_to_mp4":
                frames_dir = payload.get("frames_dir")
                if not frames_dir:
                    raise ValueError("Payload 'frames_dir' is required for frames_to_mp4.")
                pattern = str(payload.get("pattern", "frame_%05d.png"))
                output_mp4 = Path(payload.get("output_mp4") or (out_dir / "output.mp4"))
                fps = int(payload.get("fps", 24))
                crf = int(payload.get("crf", 20))
                scale = tuple(payload["scale"]) if payload.get("scale") else None
                mp4 = self._core.frames_to_mp4(
                    frames_dir=frames_dir,
                    pattern=pattern,
                    output_mp4=output_mp4,
                    fps=fps,
                    crf=crf,
                    pix_fmt=str(payload.get("pix_fmt", "yuv420p")),
                    scale=scale,  # type: ignore[arg-type]
                )
                probe = self._core.probe_media(mp4)
                return self._succeed(
                    operation=operation,
                    execution_mode="native",
                    outputs={"mp4_path": str(mp4), "probe": probe},
                    artifacts=[str(mp4)],
                )

            if operation == "probe_media":
                media_path = payload.get("media_path")
                if not media_path:
                    raise ValueError("Payload 'media_path' is required for probe_media.")
                probe = self._core.probe_media(media_path)
                probe_json = out_dir / "probe.json"
                import json

                probe_json.write_text(json.dumps(probe, indent=2), encoding="utf-8")
                return self._succeed(
                    operation=operation,
                    execution_mode="native",
                    outputs={"probe": probe, "probe_json": str(probe_json)},
                    artifacts=[str(probe_json)],
                )

            if operation == "mux_audio_video":
                video_path = payload.get("video_path")
                audio_path = payload.get("audio_path")
                if not video_path or not audio_path:
                    raise ValueError("Payloads 'video_path' and 'audio_path' are required for mux_audio_video.")
                output_mp4 = Path(payload.get("output_mp4") or (out_dir / "muxed.mp4"))
                mp4 = self._core.mux_audio_video(
                    video_path=video_path,
                    audio_path=audio_path,
                    output_mp4=output_mp4,
                    audio_bitrate=str(payload.get("audio_bitrate", "192k")),
                    match_video_duration=bool(payload.get("match_video_duration", True)),
                )
                probe = self._core.probe_media(mp4)
                return self._succeed(
                    operation=operation,
                    execution_mode="native",
                    outputs={"mp4_path": str(mp4), "probe": probe},
                    artifacts=[str(mp4)],
                )

            if operation == "concat_videos":
                video_paths = payload.get("video_paths") or []
                output_mp4 = Path(payload.get("output_mp4") or (out_dir / "concat.mp4"))
                mp4 = self._core.concat_videos(
                    video_paths=video_paths,
                    output_mp4=output_mp4,
                    reencode=bool(payload.get("reencode", False)),
                    fps=int(payload.get("fps", 24)),
                    crf=int(payload.get("crf", 20)),
                )
                probe = self._core.probe_media(mp4)
                return self._succeed(
                    operation=operation,
                    execution_mode="native",
                    outputs={"mp4_path": str(mp4), "probe": probe},
                    artifacts=[str(mp4)],
                )

            # apply_color_grade
            video_path = payload.get("video_path")
            if not video_path:
                raise ValueError("Payload 'video_path' is required for apply_color_grade.")
            output_mp4 = Path(payload.get("output_mp4") or (out_dir / "graded.mp4"))
            mp4 = self._core.apply_color_grade(
                video_path=video_path,
                output_mp4=output_mp4,
                preset=str(payload.get("preset", "cinematic_teal_orange")),
                crf=int(payload.get("crf", 19)),
            )
            probe = self._core.probe_media(mp4)
            return self._succeed(
                operation=operation,
                execution_mode="native",
                outputs={"mp4_path": str(mp4), "probe": probe},
                artifacts=[str(mp4)],
            )
        except Exception as exc:
            return self._fail(operation, exc)
