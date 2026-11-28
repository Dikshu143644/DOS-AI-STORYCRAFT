"""Blender 3D / EEVEE tool integration adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from dos_storycraft.integrations.blender_adapter import (
    BlenderAdapter as CoreBlenderAdapter,
    build_cinematic_3d_vfx_script,
    build_hybrid_3d_backdrop_script,
    find_blender_exe,
)
from integrations.base import ToolAdapter, read_cli_version


class BlenderToolAdapter(ToolAdapter):
    """Dedicated adapter wrapping headless Blender 5.1+ EEVEE scene rendering."""

    tool_id = "blender"
    name = "Blender 3D / EEVEE"
    category = "3d_rendering_vfx"
    description = "Headless Blender 3D scene authoring, .blend generation, and EEVEE frame rendering."

    def __init__(self, blender_path: Optional[Path | str] = None) -> None:
        super().__init__()
        self._core = CoreBlenderAdapter(blender_path=blender_path)
        self._explicit_path = Path(blender_path) if blender_path else None

    def _exe(self) -> Optional[Path]:
        if self._explicit_path and self._explicit_path.exists():
            return self._explicit_path
        return find_blender_exe()

    def detect(self) -> Dict[str, Any]:
        exe = self._exe()
        ver = self.version() if exe else None
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "installed": bool(exe),
            "available": True,
            "execution_mode": "native" if exe else "partial_project_export",
            "executable_path": str(exe) if exe else None,
            "version": ver,
            "details": "Blender CLI ready for headless EEVEE rendering." if exe else "Blender binary not found; exports bpy scene scripts.",
        }

    def version(self) -> Optional[str]:
        exe = self._exe()
        if not exe:
            return None
        return read_cli_version(exe, args=("--version",), pattern=r"Blender\s+([^\s]+)")

    def check_dependencies(self) -> Dict[str, Any]:
        exe = self._exe()
        deps = {
            "blender_executable": {"present": bool(exe), "path": str(exe) if exe else None},
            "dos_storycraft_blender_adapter": {"present": True},
        }
        missing = [] if exe else ["blender_executable"]
        return {"ok": bool(exe), "dependencies": deps, "missing": missing}

    def validate_environment(self) -> Dict[str, Any]:
        det = self.detect()
        deps = self.check_dependencies()
        warnings = [] if det["installed"] else ["Blender executable missing; will fall back to bpy script export."]
        return {
            "tool_id": self.tool_id,
            "valid": True,
            "native_ready": det["installed"],
            "execution_mode": det["execution_mode"],
            "detected": det,
            "dependencies": deps,
            "warnings": warnings,
            "errors": [],
        }

    def operations(self) -> List[str]:
        return ["render_3d_scene", "render_hybrid_backdrop", "render_custom_script"]

    def execute(self, operation: str, payload: Dict[str, Any], output_dir: Path | str) -> Dict[str, Any]:
        invalid = self._validate_operation(operation)
        if invalid:
            return invalid
        try:
            out_dir = self._prepare_output_dir(output_dir)
            exe = self._exe()
            width = int(payload.get("width", 640))
            height = int(payload.get("height", 360))
            fps = int(payload.get("fps", 12))
            duration_sec = float(payload.get("duration_sec", 0.5))
            samples = int(payload.get("samples", 4))
            palette = payload.get("palette")
            blend_path = out_dir / str(payload.get("blend_name", "scene.blend"))

            if operation == "render_custom_script":
                script_body = str(payload.get("script_body", ""))
                if not script_body.strip():
                    raise ValueError("Payload 'script_body' is required for render_custom_script.")
            elif operation == "render_hybrid_backdrop":
                script_body = build_hybrid_3d_backdrop_script(
                    output_dir=out_dir,
                    output_blend=blend_path,
                    width=width,
                    height=height,
                    fps=fps,
                    duration_sec=duration_sec,
                    samples=samples,
                    palette=palette,
                    film_transparent=bool(payload.get("film_transparent", True)),
                )
            else:
                script_body = build_cinematic_3d_vfx_script(
                    output_dir=out_dir,
                    output_blend=blend_path,
                    width=width,
                    height=height,
                    fps=fps,
                    duration_sec=duration_sec,
                    samples=samples,
                    palette=palette,
                    mood=str(payload.get("mood", "cinematic")),
                    camera_move=str(payload.get("camera_move", "orbit_push")),
                    title=str(payload.get("title", "Storycraft 3D")),
                    particle_count=int(payload.get("particle_count", 24)),
                    film_transparent=bool(payload.get("film_transparent", False)),
                )

            script_path = out_dir / "render_scene.py"
            script_path.write_text(script_body, encoding="utf-8")

            if exe is None:
                return self._succeed(
                    operation=operation,
                    execution_mode="partial_project_export",
                    outputs={"script_path": str(script_path), "blend_path": str(blend_path), "frames": [], "frame_count": 0},
                    artifacts=[str(script_path)],
                    metadata={"reason": "Blender binary not installed locally."},
                )

            res = self._core.render_scene_script(
                script_body=script_body,
                output_blend=blend_path,
                output_dir=out_dir,
                timeout_sec=int(payload.get("timeout_sec", 300)),
            )
            artifacts = [str(script_path)]
            if res.get("blend_exists"):
                artifacts.append(str(res["blend_path"]))
            artifacts.extend(res.get("frames", []))
            return self._succeed(
                operation=operation,
                execution_mode="native",
                outputs=res,
                artifacts=artifacts,
                metadata={"executable": str(exe)},
            )
        except Exception as exc:
            return self._fail(operation, exc)
