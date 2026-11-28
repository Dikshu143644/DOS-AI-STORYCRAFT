"""Execute the 3 mandatory 30-second real-world demonstrations for DOS AI STORYCRAFT.

DEMO A: 30s 2D Animated Cartoon ('Pip the Paper Fox & the Clockwork Moon')
DEMO B: 30s Cinematic 3D Animation with VFX ('Embers of the Astral Forge' via Blender 5.1 EEVEE)
DEMO C: 30s DOS Hybrid Reality Animation ('Lanterns Across Two Worlds' via Blender 3D + 2D Cel + WebMotion + Volumetric FX)
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import List

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from dos_storycraft.core import ProductionRequest, ProjectStateStore, QualityTier, WorkflowType
from dos_storycraft.director import CentralProductionDirector
from dos_storycraft.hybrid_reality import HybridExperimentRunner


def _copy_if_exists(src: Path, dst: Path) -> None:
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def _export_demo_deliverables(project_dir: Path, demo_dir: Path, final_name: str, state_json: dict) -> None:
    demo_dir.mkdir(parents=True, exist_ok=True)
    for fname in (
        "script.json",
        "script.md",
        "storyboard.json",
        "character_bibles.json",
        "environment_specs.json",
        "qa_report.json",
        "PRODUCTION_REPORT.md",
        "project_state.json",
    ):
        _copy_if_exists(project_dir / fname, demo_dir / fname)

    # Copy assets (turnaround SVGs, storyboard.png, .usda, .gltf, .cube, .srt, etc.)
    assets_src = project_dir / "assets"
    if assets_src.exists():
        assets_dst = demo_dir / "assets"
        assets_dst.mkdir(parents=True, exist_ok=True)
        for item in assets_src.iterdir():
            if item.is_file():
                _copy_if_exists(item, assets_dst / item.name)

    # Copy .blend project files if produced (in shots/ or blender_batch/)
    pf_dst = demo_dir / "project_files"
    pf_dst.mkdir(parents=True, exist_ok=True)
    for sub_name in ("shots", "blender_batch"):
        sub_dir = project_dir / sub_name
        if sub_dir.exists():
            for blend in sub_dir.rglob("*.blend"):
                _copy_if_exists(blend, pf_dst / blend.name)
            for pyf in sub_dir.rglob("render_scene.py"):
                _copy_if_exists(pyf, pf_dst / f"{pyf.parent.parent.name}_render_scene.py")

    # Copy audio stems & final video
    _copy_if_exists(project_dir / "audio" / "master_audio.wav", demo_dir / "master_audio.wav")
    final_src = Path(state_json["final_video_path"])
    _copy_if_exists(final_src, demo_dir / final_name)


def run_all_demos(
    workspace_dir: Path | str = ".",
    include_3d: bool = True,
    only_demos: list[str] | None = None,
) -> List[dict]:
    ws = Path(workspace_dir).resolve()
    director = CentralProductionDirector(ws)
    director.store = ProjectStateStore(ws / "projects")
    demos_root = ws / "demos"
    summaries: List[dict] = []

    specs = [
        {
            "demo_folder": "demo_a_2d_cartoon",
            "final_name": "demo_a_2d_cartoon_30s.mp4",
            "request": ProductionRequest(
                project_id="demo_a_2d_cartoon",
                title="Pip the Paper Fox & the Clockwork Moon",
                brief=(
                    "Create a 30-second 2D cartoon story about Pip, a cheerful origami fox who discovers "
                    "a glowing clockwork moon in a twilight forest and helps wind its golden gears back to life."
                ),
                workflow=WorkflowType.CARTOON_2D,
                target_duration_sec=30.0,
                quality_tier=QualityTier.PREVIEW,
                visual_style="bold_2d_cel_cartoon",
            ),
        },
    ]

    if include_3d:
        specs.extend(
            [
                {
                    "demo_folder": "demo_b_3d_vfx",
                    "final_name": "demo_b_3d_vfx_30s.mp4",
                    "request": ProductionRequest(
                        project_id="demo_b_3d_vfx",
                        title="DOS AI StoryCraft",
                        brief=(
                            "Create a 30-second cinematic 3D animated film: a boy in his lamp-lit study gazes at a glowing star orb, "
                            "journeys with his crystal star sprite to awaken an ancient mossy stone gate with golden runes, "
                            "and enters a radiant studio finale where iridescent glass cards and liquid gold ribbons converge into the 3D DOS AI StoryCraft emblem."
                        ),
                        workflow=WorkflowType.CINEMATIC_FILM,
                        target_duration_sec=30.0,
                        quality_tier=QualityTier.STANDARD,  # 1280x720 @ 24fps Three.js PBR + Bloom
                        visual_style="threejs_pbr_cinematic_vfx",
                    ),
                },
                {
                    "demo_folder": "demo_c_hybrid_reality",
                    "final_name": "demo_c_hybrid_reality_30s.mp4",
                    "request": ProductionRequest(
                        project_id="demo_c_hybrid_reality",
                        title="Lanterns Across Two Worlds",
                        brief=(
                            "Create a 30-second DOS Hybrid Reality Animation combining a 2D anime character "
                            "inside a 3D ancient stone temple and luminous studio world with holographic HUD runes, god rays, and firefly particles."
                        ),
                        workflow=WorkflowType.HYBRID_REALITY,
                        target_duration_sec=30.0,
                        quality_tier=QualityTier.PREVIEW,
                        visual_style="cel_in_3d_volumetric",
                    ),
                },
            ]
        )

    for item in specs:
        if only_demos and item["demo_folder"] not in only_demos:
            continue
        req: ProductionRequest = item["request"]
        print(f"=== Running {item['demo_folder']}: {req.title} ===")
        state = director.produce(req, render_media=True)
        proj_dir = director.store.project_dir(req.project_id)
        demo_dir = demos_root / item["demo_folder"]
        _export_demo_deliverables(proj_dir, demo_dir, item["final_name"], state.model_dump())

        qa = state.qa_reports[-1] if state.qa_reports else None
        summary = {
            "demo": item["demo_folder"],
            "title": req.title,
            "workflow": state.plan.detected_workflow.value if state.plan else None,
            "video": str(demo_dir / item["final_name"]),
            "duration_sec": qa.media_probe.get("duration") if qa else None,
            "qa_passed": qa.passed if qa else None,
            "qa_score": qa.overall_score if qa else None,
            "agents_used": sorted({r.agent_id for r in state.agent_results}),
            "integrations_used": state.plan.selected_integrations if state.plan else [],
            "render_engines_used": sorted({sh.render_engine for sc in state.scenes for sh in sc.shots}),
        }
        (demo_dir / "DEMO_SUMMARY.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        summaries.append(summary)
        print(json.dumps(summary, indent=2))

    # Also run Hybrid Reality experiment benchmark
    runner = HybridExperimentRunner()
    bench = runner.benchmark_matrix(
        output_dir=demos_root / "hybrid_experiments",
        combinations=[
            {"style_preset": "cel_in_3d_volumetric"},
            {"style_preset": "storybook_diorama"},
            {"style_preset": "cyber_anime_hud"},
            {"style_preset": "painterly_noir_embers"},
        ],
        width=640,
        height=360,
        frames_per_combo=8,
    )
    print(f"Hybrid benchmark completed: {len(bench['experiments'])} presets")
    (demos_root / "ALL_DEMOS_SUMMARY.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    return summaries


if __name__ == "__main__":
    run_all_demos(".", include_3d=True)
