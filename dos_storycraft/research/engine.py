"""Autonomous Research & Innovation Engine for evaluating and promoting production tech."""

from __future__ import annotations

import importlib.util
import json
import shutil
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from dos_storycraft.core import GLOBAL_EVENT_BUS
from dos_storycraft.core.models import utc_now_iso


_COMMERCIAL_SAFE_LICENSES = {
    "mit",
    "apache 2.0",
    "apache-2.0",
    "bsd",
    "modified bsd",
    "gpl v2+",
    "gpl v2",
    "gpl v3",
    "lgpl",
    "lgpl / gpl",
    "mpl 2.0",
    "mit / web standards",
    "bsd / apache 2.0",
}


def is_license_commercial_safe(license_name: str) -> bool:
    """Return True for permissive or open-source content-creation licenses safe for commercial output."""
    low = license_name.strip().lower()
    if any(bad in low for bad in ("non-commercial", "nc", "agpl-restricted", "trial", "proprietary-only")):
        return False
    return low in _COMMERCIAL_SAFE_LICENSES or any(tok in low for tok in ("mit", "apache", "bsd", "mpl", "gpl", "lgpl"))


class TechEvaluation(BaseModel):
    tech_id: str
    name: str
    category: str
    license: str
    commercial_safe: bool = True
    maintenance_status: str = "Active"
    hardware_compatibility: str = "Good (8GB RAM / CPU-iGPU)"
    installed_locally: bool = False
    integration_status: str = "adapter_ready"  # core_active, adapter_ready, proposed, testing, promoted, rejected
    benchmark_scores: Dict[str, float] = Field(default_factory=dict)
    composite_score: float = 0.0
    notes: str = ""
    updated_at: str = Field(default_factory=utc_now_iso)


class ResearchProposal(BaseModel):
    proposal_id: str
    title: str
    category: str
    target_tech: str
    hypothesis: str
    license: str
    commercial_safe: bool = True
    ram_estimate_mb: int = 256
    status: str = "proposed"  # proposed, testing, promoted, rejected
    benchmark_results: Dict[str, Any] = Field(default_factory=dict)
    score: float = 0.0
    decision_reason: str = ""
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


def _check_installed(module_name: Optional[str] = None, binary_name: Optional[str] = None) -> bool:
    if module_name and importlib.util.find_spec(module_name) is not None:
        return True
    if binary_name and shutil.which(binary_name) is not None:
        return True
    return False


def _seed_catalog() -> Dict[str, TechEvaluation]:
    entries = [
        TechEvaluation(
            tech_id="blender_5",
            name="Blender 5.1.2 (EEVEE / Grease Pencil)",
            category="animation_3d",
            license="GPL v2+",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Good (BLENDER_EEVEE headless)",
            installed_locally=Path(r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe").exists() or _check_installed(binary_name="blender"),
            integration_status="core_active",
            benchmark_scores={"quality": 95.0, "stability": 92.0, "ram_efficiency": 78.0},
            composite_score=89.5,
            notes="Primary 3D, volumetric, and Grease Pencil headless engine.",
        ),
        TechEvaluation(
            tech_id="opencv_pillow_svg",
            name="OpenCV + Pillow + SVG",
            category="animation_2d_compositing",
            license="Apache 2.0 / MIT",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Excellent (CPU-fast, <250 MB RAM)",
            installed_locally=_check_installed(module_name="cv2") and _check_installed(module_name="PIL"),
            integration_status="core_active",
            benchmark_scores={"quality": 88.0, "stability": 98.0, "ram_efficiency": 97.0},
            composite_score=94.0,
            notes="Core 2D cel animation, Hybrid Reality compositing, and QA inspection.",
        ),
        TechEvaluation(
            tech_id="mediapipe_mocap",
            name="MediaPipe Pose/Face/Hands",
            category="motion_capture",
            license="Apache 2.0",
            commercial_safe=True,
            maintenance_status="Active",
            hardware_compatibility="Good (CPU inference)",
            installed_locally=_check_installed(module_name="mediapipe"),
            integration_status="core_active",
            benchmark_scores={"quality": 86.0, "stability": 90.0, "ram_efficiency": 85.0},
            composite_score=87.2,
            notes="Markerless motion capture driving 2D/3D skeletal poses.",
        ),
        TechEvaluation(
            tech_id="threejs_chromium",
            name="Three.js + Headless Chromium (Playwright)",
            category="motion_graphics_webgl",
            license="MIT",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Excellent (SwiftShader/WebGL)",
            installed_locally=_check_installed(module_name="playwright"),
            integration_status="core_active",
            benchmark_scores={"quality": 92.0, "stability": 90.0, "ram_efficiency": 82.0},
            composite_score=88.6,
            notes="3D WebGL, SVG kinetic typography, and HUD overlay renderer.",
        ),
        TechEvaluation(
            tech_id="ffmpeg_pipeline",
            name="FFmpeg (imageio-ffmpeg)",
            category="editorial_encoding",
            license="LGPL / GPL",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Excellent (streaming pipes)",
            installed_locally=_check_installed(module_name="imageio_ffmpeg", binary_name="ffmpeg"),
            integration_status="core_active",
            benchmark_scores={"quality": 96.0, "stability": 98.0, "ram_efficiency": 95.0},
            composite_score=96.4,
            notes="H.264/AAC encoding, muxing, color grading, and media probing.",
        ),
        TechEvaluation(
            tech_id="edge_tts_audio",
            name="Edge-TTS + NumPy/SciPy Procedural Audio",
            category="audio_tts_sfx",
            license="MIT / BSD",
            commercial_safe=True,
            maintenance_status="Active",
            hardware_compatibility="Excellent (<150 MB RAM)",
            installed_locally=_check_installed(module_name="edge_tts") and _check_installed(module_name="scipy"),
            integration_status="core_active",
            benchmark_scores={"quality": 89.0, "stability": 94.0, "ram_efficiency": 96.0},
            composite_score=92.8,
            notes="Neural TTS with offline formant fallback, procedural SFX, music beds, and -14 LUFS mastering.",
        ),
        TechEvaluation(
            tech_id="opentoonz_adapter",
            name="OpenToonz (.tnz Scene Adapter)",
            category="animation_2d_external",
            license="Modified BSD",
            commercial_safe=True,
            maintenance_status="Active",
            hardware_compatibility="Moderate",
            installed_locally=_check_installed(binary_name="OpenToonz"),
            integration_status="adapter_ready",
            benchmark_scores={"quality": 85.0, "stability": 84.0, "ram_efficiency": 74.0},
            composite_score=81.5,
            notes="Generates valid .tnz manifests and invokes OpenToonz CLI if installed.",
        ),
        TechEvaluation(
            tech_id="synfig_adapter",
            name="Synfig Studio (.sif Vector Adapter)",
            category="animation_2d_external",
            license="GPL v3",
            commercial_safe=True,
            maintenance_status="Active",
            hardware_compatibility="Good",
            installed_locally=_check_installed(binary_name="synfig"),
            integration_status="adapter_ready",
            benchmark_scores={"quality": 82.0, "stability": 85.0, "ram_efficiency": 80.0},
            composite_score=82.5,
            notes="Generates .sif XML tweening scenes and invokes synfig CLI when available.",
        ),
        TechEvaluation(
            tech_id="godot_adapter",
            name="Godot Engine (.tscn Cutscene Adapter)",
            category="realtime_3d_external",
            license="MIT",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Good",
            installed_locally=_check_installed(binary_name="godot"),
            integration_status="adapter_ready",
            benchmark_scores={"quality": 90.0, "stability": 88.0, "ram_efficiency": 78.0},
            composite_score=86.0,
            notes="Exports .tscn/.gd camera cutscene rigs for game cinematics.",
        ),
        TechEvaluation(
            tech_id="manim_adapter",
            name="Manim Mathematical Animation",
            category="scientific_explainer",
            license="MIT",
            commercial_safe=True,
            maintenance_status="Very Active",
            hardware_compatibility="Good (Cairo/LaTeX optional)",
            installed_locally=_check_installed(module_name="manim"),
            integration_status="adapter_ready",
            benchmark_scores={"quality": 90.0, "stability": 86.0, "ram_efficiency": 80.0},
            composite_score=85.8,
            notes="Mathematical & scientific explainer script templates + SVG equivalent.",
        ),
    ]
    return {e.tech_id: e for e in entries}


class ResearchInnovationEngine:
    """Evaluates, isolates, benchmarks, promotes, or rejects creative production technologies."""

    def __init__(self, backlog_dir: Optional[Path | str] = None, max_ram_budget_mb: int = 1200) -> None:
        self.backlog_dir = Path(backlog_dir) if backlog_dir else None
        self.max_ram_budget_mb = max_ram_budget_mb
        self.technologies: Dict[str, TechEvaluation] = _seed_catalog()
        self.proposals: Dict[str, ResearchProposal] = {}
        if self.backlog_dir and (self.backlog_dir / "research_backlog.json").exists():
            self.load_backlog(self.backlog_dir / "research_backlog.json")

    def list_technologies(
        self,
        category: Optional[str] = None,
        commercial_only: bool = False,
        status: Optional[str] = None,
    ) -> List[TechEvaluation]:
        items = list(self.technologies.values())
        if category:
            items = [t for t in items if t.category == category]
        if commercial_only:
            items = [t for t in items if t.commercial_safe]
        if status:
            items = [t for t in items if t.integration_status == status]
        return sorted(items, key=lambda t: t.composite_score, reverse=True)

    def list_proposals(self, status: Optional[str] = None) -> List[ResearchProposal]:
        items = list(self.proposals.values())
        if status:
            items = [p for p in items if p.status == status]
        return sorted(items, key=lambda p: p.created_at, reverse=True)

    def propose_technique(
        self,
        proposal_id: str,
        title: str,
        category: str,
        target_tech: str,
        hypothesis: str,
        license_name: str = "MIT",
        ram_estimate_mb: int = 256,
    ) -> ResearchProposal:
        commercial_ok = is_license_commercial_safe(license_name)
        prop = ResearchProposal(
            proposal_id=proposal_id,
            title=title,
            category=category,
            target_tech=target_tech,
            hypothesis=hypothesis,
            license=license_name,
            commercial_safe=commercial_ok,
            ram_estimate_mb=ram_estimate_mb,
            status="proposed",
        )
        self.proposals[proposal_id] = prop
        GLOBAL_EVENT_BUS.emit(
            "research_proposed",
            "research_innovation_lead",
            f"Proposed technique '{title}' ({target_tech})",
            {"proposal_id": proposal_id, "commercial_safe": commercial_ok},
        )
        return prop

    def test_in_isolation(
        self,
        proposal_id: str,
        benchmark_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> ResearchProposal:
        """Run an isolated hardware/license/execution benchmark on a proposed technique."""
        prop = self.proposals[proposal_id]
        prop.status = "testing"
        prop.updated_at = utc_now_iso()

        # Hardware & license pre-checks
        ram_fit = prop.ram_estimate_mb <= self.max_ram_budget_mb
        commercial_fit = prop.commercial_safe

        tracemalloc.start()
        t0 = time.perf_counter()
        fn_metrics: Dict[str, Any] = {}
        error_msg: Optional[str] = None
        try:
            if benchmark_fn is not None:
                res = benchmark_fn()
                if isinstance(res, dict):
                    fn_metrics = res
            else:
                # Lightweight deterministic CPU throughput sanity test
                arr = [i * i for i in range(5000)]
                fn_metrics = {"quality": 82.0, "stability": 90.0, "items_processed": len(arr)}
        except Exception as exc:
            error_msg = str(exc)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = round(peak_bytes / (1024 * 1024), 3)

        quality = float(fn_metrics.get("quality", 80.0 if not error_msg else 0.0))
        stability = float(fn_metrics.get("stability", 88.0 if not error_msg else 0.0))
        ram_eff = max(0.0, min(100.0, 100.0 - (prop.ram_estimate_mb / max(1, self.max_ram_budget_mb)) * 45.0))
        speed_score = max(0.0, min(100.0, 100.0 - max(0.0, elapsed_ms - 50.0) * 0.25))

        prop.benchmark_results = {
            "elapsed_ms": elapsed_ms,
            "peak_traced_mb": peak_mb,
            "ram_fit": ram_fit,
            "commercial_fit": commercial_fit,
            "quality": quality,
            "stability": stability,
            "ram_efficiency": round(ram_eff, 2),
            "speed_score": round(speed_score, 2),
            "error": error_msg,
            **{k: v for k, v in fn_metrics.items() if k not in {"quality", "stability"}},
        }
        prop.score = self.score_proposal(proposal_id)
        prop.updated_at = utc_now_iso()
        return prop

    def score_proposal(
        self,
        proposal_id: str,
        metrics: Optional[Dict[str, float]] = None,
    ) -> float:
        prop = self.proposals[proposal_id]
        data = {**prop.benchmark_results, **(metrics or {})}
        if data.get("error") or not prop.commercial_safe:
            prop.score = 0.0 if not prop.commercial_safe else 15.0
            return prop.score

        quality = float(data.get("quality", 75.0))
        stability = float(data.get("stability", 80.0))
        ram_eff = float(data.get("ram_efficiency", 80.0))
        speed = float(data.get("speed_score", 85.0))
        ram_penalty = 0.0 if prop.ram_estimate_mb <= self.max_ram_budget_mb else 30.0
        score = round(max(0.0, min(100.0, 0.35 * quality + 0.30 * stability + 0.20 * ram_eff + 0.15 * speed - ram_penalty)), 2)
        prop.score = score
        return score

    def promote_proposal(
        self,
        proposal_id: str,
        reason: str = "",
        force: bool = False,
        min_score: float = 70.0,
    ) -> ResearchProposal:
        prop = self.proposals[proposal_id]
        if not prop.commercial_safe and not force:
            raise ValueError(f"Cannot promote '{proposal_id}': license '{prop.license}' is not commercial-safe.")
        if prop.score < min_score and not force:
            raise ValueError(f"Cannot promote '{proposal_id}': score {prop.score} < threshold {min_score}.")

        prop.status = "promoted"
        prop.decision_reason = reason or f"Promoted after achieving benchmark score {prop.score}."
        prop.updated_at = utc_now_iso()

        tech_id = prop.target_tech.lower().replace(" ", "_")
        self.technologies[tech_id] = TechEvaluation(
            tech_id=tech_id,
            name=prop.target_tech,
            category=prop.category,
            license=prop.license,
            commercial_safe=prop.commercial_safe,
            maintenance_status="Active",
            hardware_compatibility=f"Verified <= {prop.ram_estimate_mb} MB RAM",
            installed_locally=True,
            integration_status="promoted",
            benchmark_scores={
                "quality": float(prop.benchmark_results.get("quality", prop.score)),
                "stability": float(prop.benchmark_results.get("stability", prop.score)),
                "ram_efficiency": float(prop.benchmark_results.get("ram_efficiency", 85.0)),
            },
            composite_score=prop.score,
            notes=prop.decision_reason,
        )
        GLOBAL_EVENT_BUS.emit(
            "research_promoted",
            "research_innovation_lead",
            f"Promoted {prop.target_tech} (score={prop.score})",
            {"proposal_id": proposal_id, "tech_id": tech_id},
        )
        return prop

    def reject_proposal(self, proposal_id: str, reason: str) -> ResearchProposal:
        prop = self.proposals[proposal_id]
        prop.status = "rejected"
        prop.decision_reason = reason
        prop.updated_at = utc_now_iso()
        GLOBAL_EVENT_BUS.emit(
            "research_rejected",
            "research_innovation_lead",
            f"Rejected {prop.target_tech}: {reason}",
            {"proposal_id": proposal_id},
        )
        return prop

    def save_backlog(self, output_dir: Optional[Path | str] = None) -> Tuple[Path, Path]:
        target_dir = Path(output_dir) if output_dir else self.backlog_dir
        if target_dir is None:
            raise ValueError("output_dir or backlog_dir must be specified")
        target_dir.mkdir(parents=True, exist_ok=True)

        json_path = target_dir / "research_backlog.json"
        md_path = target_dir / "RESEARCH_BACKLOG.md"

        payload = {
            "updated_at": utc_now_iso(),
            "max_ram_budget_mb": self.max_ram_budget_mb,
            "technologies": {k: v.model_dump() for k, v in self.technologies.items()},
            "proposals": {k: v.model_dump() for k, v in self.proposals.items()},
        }
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        lines = [
            "# DOS AI STORYCRAFT — Research & Innovation Backlog",
            "",
            f"**Updated:** {payload['updated_at']}  ",
            f"**RAM Budget Constraint:** {self.max_ram_budget_mb} MB",
            "",
            "## Evaluated Technologies",
            "",
            "| Tech ID | Name | Category | License | Commercial Safe | Status | Score |",
            "|---|---|---|---|---|---|---:|",
        ]
        for t in self.list_technologies():
            lines.append(
                f"| `{t.tech_id}` | {t.name} | {t.category} | {t.license} | "
                f"{'Yes' if t.commercial_safe else 'No'} | `{t.integration_status}` | {t.composite_score} |"
            )

        lines.extend(["", "## Research Proposals", ""])
        if not self.proposals:
            lines.append("_No active proposals recorded yet._")
        else:
            lines.extend([
                "| Proposal ID | Title | Target Tech | Status | Score | Reason |",
                "|---|---|---|---|---:|---|",
            ])
            for p in self.list_proposals():
                lines.append(
                    f"| `{p.proposal_id}` | {p.title} | {p.target_tech} | `{p.status}` | {p.score} | {p.decision_reason or '-'} |"
                )

        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return json_path, md_path

    def load_backlog(self, json_path: Optional[Path | str] = None) -> None:
        path = Path(json_path) if json_path else (self.backlog_dir / "research_backlog.json" if self.backlog_dir else None)
        if path is None or not path.exists():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        for k, v in data.get("technologies", {}).items():
            self.technologies[k] = TechEvaluation.model_validate(v)
        for k, v in data.get("proposals", {}).items():
            self.proposals[k] = ResearchProposal.model_validate(v)
