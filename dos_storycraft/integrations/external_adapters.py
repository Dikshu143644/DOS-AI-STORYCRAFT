"""Interoperable external software adapters with binary auto-detection and project-file exporters."""

from __future__ import annotations

import json
import shutil
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


def _probe_binary(
    candidates: List[str],
    windows_paths: List[Path],
) -> Optional[Path]:
    for name in candidates:
        found = shutil.which(name)
        if found:
            return Path(found)
    for p in windows_paths:
        if p.exists():
            return p
    return None


class OpenToonzAdapter(SoftwareAdapter):
    adapter_id = "opentoonz"
    name = "OpenToonz"
    category = "2d_animation_external"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["OpenToonz", "opentoonz"],
            [Path(r"C:\Program Files\OpenToonz\OpenToonz.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_tnz_scene",
                    description="Export valid OpenToonz .tnz XML scene manifests",
                    supported_formats=["tnz"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports valid .tnz scene manifests.",
        )

    def export_scene(
        self,
        output_tnz: Path | str,
        scene_title: str,
        fps: int = 24,
        width: int = 1280,
        height: int = 720,
        frame_count: int = 72,
        levels: Optional[List[str]] = None,
    ) -> Path:
        out = Path(output_tnz)
        out.parent.mkdir(parents=True, exist_ok=True)
        lvls = levels or ["Background", "Character_Hero", "Effects"]
        level_xml = "\n".join(
            f'      <level id="{idx + 1}" name="{escape(name)}" type="vector" />'
            for idx, name in enumerate(lvls)
        )
        content = f'''<?xml version="1.0" encoding="utf-8"?>
<tnz framecount="{int(frame_count)}" version="71.1">
  <generator>DOS AI STORYCRAFT OpenToonzAdapter</generator>
  <properties>
    <title>{escape(scene_title)}</title>
    <cameras>
      <camera>
        <name>MainCamera</name>
        <res>{int(width)} {int(height)}</res>
        <fps>{int(fps)}</fps>
      </camera>
    </cameras>
  </properties>
  <levelSet>
{level_xml}
  </levelSet>
</tnz>
'''
        out.write_text(content, encoding="utf-8")
        return out


class SynfigAdapter(SoftwareAdapter):
    adapter_id = "synfig"
    name = "Synfig Studio"
    category = "2d_vector_external"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["synfig", "synfigstudio"],
            [Path(r"C:\Program Files\Synfig\bin\synfig.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_sif_canvas",
                    description="Export valid Synfig .sif XML vector animation files",
                    supported_formats=["sif"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports valid .sif XML animation canvases.",
        )

    def export_canvas(
        self,
        output_sif: Path | str,
        title: str,
        width: int = 1280,
        height: int = 720,
        fps: float = 24.0,
        duration_sec: float = 3.0,
    ) -> Path:
        out = Path(output_sif)
        out.parent.mkdir(parents=True, exist_ok=True)
        end_frame = max(1, int(round(fps * duration_sec)))
        content = f'''<?xml version="1.0" encoding="UTF-8"?>
<canvas version="1.2" width="{int(width)}" height="{int(height)}" xres="2834.645752" yres="2834.645752" view-box="-4.0 2.25 4.0 -2.25" antialias="1" fps="{fps:.2f}" begin-time="0f" end-time="{end_frame}f" bgcolor="0.050000 0.080000 0.140000 1.000000">
  <name>{escape(title)}</name>
  <layer type="SolidColor" active="true" version="0.1" desc="Backdrop">
    <param name="color">
      <color><r>0.06</r><g>0.10</g><b>0.18</b><a>1.0</a></color>
    </param>
  </layer>
</canvas>
'''
        out.write_text(content, encoding="utf-8")
        return out


class KritaAdapter(SoftwareAdapter):
    adapter_id = "krita"
    name = "Krita"
    category = "2d_painting_storyboard"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["krita"],
            [Path(r"C:\Program Files\Krita (x64)\bin\krita.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_kra_document",
                    description="Export valid Krita .kra ZIP document container with XML metadata",
                    supported_formats=["kra"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports valid .kra OpenRaster-compatible archive.",
        )

    def export_document(
        self,
        output_kra: Path | str,
        title: str,
        width: int = 1280,
        height: int = 720,
        layers: Optional[List[str]] = None,
    ) -> Path:
        out = Path(output_kra)
        out.parent.mkdir(parents=True, exist_ok=True)
        layer_names = layers or ["LineArt", "BaseColor", "Background"]
        layer_xml = "\n".join(
            f'    <layer name="{escape(ln)}" nodetype="paintlayer" opacity="255" visible="1" />'
            for ln in layer_names
        )
        maindoc = f'''<?xml version="1.0" encoding="UTF-8"?>
<DOC xmlns="http://www.calligra.org/DTD/krita" kritaVersion="5.2" syntaxVersion="2.0">
  <IMAGE name="{escape(title)}" width="{int(width)}" height="{int(height)}" colorspacename="RGBA" mime="application/x-kra">
    <layers>
{layer_xml}
    </layers>
  </IMAGE>
</DOC>
'''
        docinfo = f'''<?xml version="1.0" encoding="UTF-8"?>
<document-info xmlns="http://www.calligra.org/DTD/document-info">
  <about><title>{escape(title)}</title><subject>DOS AI STORYCRAFT Concept Sheet</subject></about>
</document-info>
'''
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("mimetype", "application/x-kra", compress_type=zipfile.ZIP_STORED)
            zf.writestr("maindoc.xml", maindoc)
            zf.writestr("documentinfo.xml", docinfo)
        return out


class NatronAdapter(SoftwareAdapter):
    adapter_id = "natron"
    name = "Natron Compositor"
    category = "compositing_vfx"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["Natron", "NatronRenderer"],
            [Path(r"C:\Program Files\INRIA\Natron\bin\NatronRenderer.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_ntp_script",
                    description="Export Natron .ntp Python compositing node graph script",
                    supported_formats=["ntp", "py"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports Natron .ntp Python node script.",
        )

    def export_compositing_script(
        self,
        output_ntp: Path | str,
        bg_frames_pattern: str,
        fg_frames_pattern: str,
        output_pattern: str,
    ) -> Path:
        out = Path(output_ntp)
        out.parent.mkdir(parents=True, exist_ok=True)
        script = f'''# -*- coding: utf-8 -*-
# DOS AI STORYCRAFT Natron (.ntp) Node Graph Script
import NatronEngine

def createInstance(app, group):
    read_bg = app.createNode("fr.inria.built-in.Read")
    read_bg.getParam("filename").set({bg_frames_pattern!r})
    read_fg = app.createNode("fr.inria.built-in.Read")
    read_fg.getParam("filename").set({fg_frames_pattern!r})
    merge = app.createNode("net.sf.openfx.MergePlugin")
    merge.connectInput(0, read_bg)
    merge.connectInput(1, read_fg)
    grade = app.createNode("net.sf.openfx.GradePlugin")
    grade.connectInput(0, merge)
    write = app.createNode("fr.inria.built-in.Write")
    write.getParam("filename").set({output_pattern!r})
    write.connectInput(0, grade)
'''
        out.write_text(script, encoding="utf-8")
        return out


class GodotAdapter(SoftwareAdapter):
    adapter_id = "godot"
    name = "Godot Engine"
    category = "realtime_3d_2d"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["godot", "godot4", "Godot"],
            [Path(r"C:\Program Files\Godot\Godot.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_tscn_scene",
                    description="Export Godot 4 .tscn text scene with camera, lights, and nodes",
                    supported_formats=["tscn"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports Godot 4 .tscn scene definitions.",
        )

    def export_scene(
        self,
        output_tscn: Path | str,
        scene_name: str,
        nodes: Optional[List[Dict[str, Any]]] = None,
    ) -> Path:
        out = Path(output_tscn)
        out.parent.mkdir(parents=True, exist_ok=True)
        node_list = nodes or [{"name": "HeroRig", "position": [0.0, 1.0, 0.0]}]
        lines = [
            f'[gd_scene format=3]',
            f'',
            f'[node name="{scene_name}" type="Node3D"]',
            f'',
            f'[node name="MainCamera" type="Camera3D" parent="."]',
            f'transform = Transform3D(1, 0, 0, 0, 0.96, 0.28, 0, -0.28, 0.96, 0, 2.5, 8)',
            f'',
            f'[node name="KeyLight" type="DirectionalLight3D" parent="."]',
            f'light_energy = 1.4',
            f'',
        ]
        for node in node_list:
            nname = str(node.get("name", "Prop"))
            pos = node.get("position", [0.0, 0.0, 0.0])
            lines.append(f'[node name="{nname}" type="Node3D" parent="."]')
            lines.append(f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {pos[0]}, {pos[1]}, {pos[2]})")
            lines.append("")
        out.write_text("\n".join(lines), encoding="utf-8")
        return out


class ManimAdapter(SoftwareAdapter):
    adapter_id = "manim"
    name = "Manim Mathematical Animation"
    category = "scientific_explainer"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(["manim"], [])
        has_pkg = False
        try:
            import manim  # type: ignore  # noqa: F401

            has_pkg = True
        except Exception:
            has_pkg = False
        native = bool(exe or has_pkg)
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if native else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_manim_script",
                    description="Export clean Manim Community scene .py scripts for scientific explainers",
                    supported_formats=["py"],
                    native_execution=native,
                )
            ],
            notes="Manim available." if native else "Manim not installed; exports valid Manim Community .py scripts.",
        )

    def export_scene_script(
        self,
        output_py: Path | str,
        class_name: str = "ExplainerScene",
        title: str = "Scientific Concept",
        formula: str = r"E = mc^2",
    ) -> Path:
        out = Path(output_py)
        out.parent.mkdir(parents=True, exist_ok=True)
        script = f'''from manim import *


class {class_name}(Scene):
    def construct(self):
        header = Text({title!r}, font_size=42, color=BLUE_B).to_edge(UP)
        eq = MathTex({formula!r}, font_size=64, color=YELLOW)
        self.play(Write(header))
        self.play(FadeIn(eq, shift=UP * 0.3))
        self.wait(1.5)
'''
        out.write_text(script, encoding="utf-8")
        return out


class AudacityAdapter(SoftwareAdapter):
    adapter_id = "audacity"
    name = "Audacity"
    category = "audio_daw"

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["audacity"],
            [Path(r"C:\Program Files\Audacity\Audacity.exe")],
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if exe else "project_export",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="export_lof_project",
                    description="Export Audacity .lof multi-track list-of-files session manifests",
                    supported_formats=["lof", "txt"],
                    native_execution=bool(exe),
                )
            ],
            notes="Binary detected." if exe else "Binary not installed; exports Audacity .lof multi-track manifests.",
        )

    def export_lof(self, output_lof: Path | str, audio_tracks: List[Dict[str, Any]]) -> Path:
        out = Path(output_lof)
        out.parent.mkdir(parents=True, exist_ok=True)
        lines = ["window"]
        for tr in audio_tracks:
            p = Path(tr["path"]).resolve()
            offset = float(tr.get("start_sec", 0.0))
            lines.append(f'file "{p}" offset {offset:.3f}')
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out


class OllamaAdapter(SoftwareAdapter):
    adapter_id = "ollama"
    name = "Ollama Local LLM"
    category = "local_llm"

    def __init__(self, base_url: str = "http://localhost:11434") -> None:
        self.base_url = base_url.rstrip("/")

    def probe(self) -> AdapterStatus:
        exe = _probe_binary(
            ["ollama"],
            [Path.home() / "AppData/Local/Programs/Ollama/ollama.exe"],
        )
        models: List[str] = []
        server_up = False
        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                    server_up = True
        except Exception:
            server_up = False

        available = bool(exe or server_up)
        mode = "native" if server_up else ("fallback" if exe else "unavailable")
        note = (
            f"Ollama daemon active ({len(models)} models)."
            if server_up
            else ("Ollama CLI installed; daemon offline." if exe else "Ollama not found.")
        )
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=available,
            execution_mode=mode,
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="local_llm_generate",
                    description="Query local Ollama daemon at http://localhost:11434",
                    supported_formats=["json", "text"],
                    native_execution=server_up,
                )
            ],
            notes=note,
        )

    def list_models(self) -> List[str]:
        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        except Exception:
            return []

    def generate(self, model: str, prompt: str, timeout_sec: float = 30.0) -> str:
        payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return str(data.get("response", ""))
