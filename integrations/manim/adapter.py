"""Manim Community mathematical/scientific animation adapter."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from dos_storycraft.integrations.external_adapters import ManimAdapter as CoreManimAdapter
from integrations.base import (
    ToolAdapter,
    probe_binary,
    probe_python_package,
    python_package_version,
    read_cli_version,
)


class ManimToolAdapter(ToolAdapter):
    """Dedicated adapter for Manim Community Python scene scripts and CLI rendering."""

    tool_id = "manim"
    name = "Manim Community"
    category = "scientific_explainer"
    description = "Exports Manim Community .py scene scripts and renders MP4 when manim CLI is installed."

    def __init__(self) -> None:
        super().__init__()
        self._core = CoreManimAdapter()

    def _exe(self) -> Optional[Path]:
        return probe_binary(["manim", "manimce"])

    def detect(self) -> Dict[str, Any]:
        exe = self._exe()
        has_pkg = probe_python_package("manim")
        native = bool(exe or has_pkg)
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "installed": native,
            "available": True,
            "execution_mode": "native" if native else "partial_project_export",
            "executable_path": str(exe) if exe else None,
            "python_package": has_pkg,
            "version": self.version(),
            "details": "Manim runtime detected." if native else "Manim not installed; exports valid Manim Community .py scene scripts.",
        }

    def version(self) -> Optional[str]:
        if probe_python_package("manim"):
            v = python_package_version("manim")
            if v:
                return v
        exe = self._exe()
        if exe:
            return read_cli_version(exe, args=("--version",))
        return None

    def check_dependencies(self) -> Dict[str, Any]:
        exe = self._exe()
        has_pkg = probe_python_package("manim")
        deps = {
            "manim_cli": {"present": bool(exe), "path": str(exe) if exe else None},
            "manim_python_package": {"present": has_pkg},
        }
        return {"ok": True, "native_ready": bool(exe or has_pkg), "dependencies": deps, "missing": [] if (exe or has_pkg) else ["manim"]}

    def validate_environment(self) -> Dict[str, Any]:
        det = self.detect()
        deps = self.check_dependencies()
        warnings = [] if det["installed"] else ["Manim CLI/package not installed; operating in partial_project_export mode."]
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
        return ["export_scene_script", "render_scene"]

    def execute(self, operation: str, payload: Dict[str, Any], output_dir: Path | str) -> Dict[str, Any]:
        invalid = self._validate_operation(operation)
        if invalid:
            return invalid
        try:
            out_dir = self._prepare_output_dir(output_dir)
            class_name = str(payload.get("class_name", "ExplainerScene"))
            title = str(payload.get("title", "DOS AI STORYCRAFT Explainer"))
            formula = str(payload.get("formula", r"E = mc^2"))
            script_path = out_dir / str(payload.get("script_name", "scene.py"))

            self._core.export_scene_script(
                output_py=script_path,
                class_name=class_name,
                title=title,
                formula=formula,
            )

            exe = self._exe()
            if operation == "render_scene" and exe is not None:
                quality = str(payload.get("quality", "l"))
                cmd = [str(exe), f"-q{quality}", "--media_dir", str(out_dir / "media"), str(script_path), class_name]
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
                if proc.returncode != 0:
                    raise RuntimeError(f"Manim CLI failed ({proc.returncode}): {proc.stderr[-600:]}")
                videos = sorted((out_dir / "media").rglob("*.mp4"))
                return self._succeed(
                    operation=operation,
                    execution_mode="native",
                    outputs={"script_path": str(script_path), "videos": [str(v) for v in videos]},
                    artifacts=[str(script_path), *[str(v) for v in videos]],
                )

            mode = "native" if (operation == "export_scene_script" and (exe or probe_python_package("manim"))) else "partial_project_export"
            return self._succeed(
                operation=operation,
                execution_mode=mode,
                outputs={"script_path": str(script_path), "class_name": class_name},
                artifacts=[str(script_path)],
                metadata={"note": "Manim .py script exported; install manim for native MP4 render."} if mode == "partial_project_export" else {},
            )
        except Exception as exc:
            return self._fail(operation, exc)
