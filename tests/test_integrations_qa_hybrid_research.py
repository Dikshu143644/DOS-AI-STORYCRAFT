"""Tests for integrations, Hybrid Reality, QA Inspector, Research Engine, and Dashboard API."""

from pathlib import Path

from fastapi.testclient import TestClient

from dos_storycraft.core import ProductionRequest, QualityTier
from dos_storycraft.dashboard import create_app
from dos_storycraft.hybrid_reality import HYBRID_STYLE_PRESETS, HybridExperimentRunner
from dos_storycraft.integrations import Anim2DAdapter, AudioAdapter, FFmpegAdapter, create_default_registry
from dos_storycraft.qa import QualityControlInspector
from dos_storycraft.research import ResearchInnovationEngine


def test_integrations_probe_and_media_pipeline(tmp_path: Path) -> None:
    reg = create_default_registry()
    summary = reg.summary()
    assert summary["total"] >= 12
    assert "ffmpeg" in summary["native_adapters"]

    anim = Anim2DAdapter()
    frames_dir = tmp_path / "frames"
    frames = anim.render_shot_frames(
        output_dir=frames_dir,
        width=640,
        height=360,
        fps=12,
        duration_sec=1.5,
        style="cartoon",
        vfx_cues=["sparkles"],
    )
    assert len(frames) == 18

    audio = AudioAdapter()
    wav = tmp_path / "music.wav"
    audio.generate_music_bed("playful", wav, duration_sec=1.5)
    assert wav.exists()

    ff = FFmpegAdapter()
    raw_mp4 = tmp_path / "raw.mp4"
    final_mp4 = tmp_path / "final.mp4"
    ff.frames_to_mp4(frames_dir, "frame_%05d.png", raw_mp4, fps=12)
    ff.mux_audio_video(raw_mp4, wav, final_mp4)
    probe = ff.probe_media(final_mp4)
    assert probe["has_video"] is True and probe["has_audio"] is True

    qa = QualityControlInspector()
    req = ProductionRequest(
        project_id="qa_ok",
        title="QA OK",
        brief="Test",
        target_duration_sec=1.5,
        quality_tier=QualityTier.DRAFT,
    )
    report = qa.inspect(final_mp4, req)
    assert report.passed is True


def test_hybrid_experiment_runner_and_research_engine(tmp_path: Path) -> None:
    runner = HybridExperimentRunner()
    bench = runner.benchmark_matrix(
        output_dir=tmp_path / "hybrid",
        combinations=[
            {"style_preset": "cel_in_3d_volumetric"},
            {"style_preset": "storybook_diorama"},
        ],
        width=320,
        height=180,
        frames_per_combo=4,
    )
    assert len(bench["experiments"]) == 2
    assert (tmp_path / "hybrid" / "HYBRID_EXPERIMENT_REPORT.md").exists()

    engine = ResearchInnovationEngine(tmp_path / "research")
    prop = engine.propose_technique(
        proposal_id="opt_flow_1",
        title="Optical Flow Frame Interpolation",
        category="vfx",
        target_tech="Optical Flow",
        hypothesis="Improves motion smoothness under 150 MB RAM",
        license_name="MIT",
        ram_estimate_mb=120,
    )
    tested = engine.test_in_isolation(prop.proposal_id, lambda: {"quality": 90.0, "stability": 92.0, "fps_gain": 1.35})
    assert tested.score >= 70.0
    engine.promote_proposal(prop.proposal_id)
    assert engine.proposals[prop.proposal_id].status == "promoted"


def test_dashboard_api_endpoints() -> None:
    app = create_app(Path("."))
    client = TestClient(app)
    html_res = client.get("/")
    assert html_res.status_code == 200
    assert "DOS AI STORYCRAFT" in html_res.text
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/agents").json()["count"] >= 30
    assert client.get("/api/skills").json()["count"] >= 28
    assert client.get("/api/workflows").json()["count"] == 20
    assert "ffmpeg" in client.get("/api/integrations").json()["integrations"]
    demos_res = client.get("/api/demos")
    assert demos_res.status_code == 200
    assert "demos" in demos_res.json()
    proj_res = client.get("/api/projects")
    assert proj_res.status_code == 200
    assert "projects" in proj_res.json()
    act_res = client.post("/api/agents/activate-all")
    assert act_res.status_code == 200
    assert act_res.json()["active_count"] >= 32
    agent_run = client.post("/api/agents/creative_director/run")
    assert agent_run.status_code == 200
    assert agent_run.json()["status"] == "success"
    probe_res = client.post("/api/integrations/probe")
    assert probe_res.status_code == 200
    assert "ffmpeg" in probe_res.json()["integrations"]
    wp_res = client.get("/api/wallpapers")
    assert wp_res.status_code == 200 and wp_res.json()["count"] >= 10
    soc_res = client.get("/api/profile-socials")
    assert soc_res.status_code == 200 and len(soc_res.json()["socials"]) >= 4
    img_res = client.post(
        "/api/generate-image",
        json={"prompt": "Create a cinematic 3D animated video where cat is walking", "style": "cinematic_film", "aspect_ratio": "16:9"},
    )
    assert img_res.status_code == 200
    assert img_res.json()["actor"] == "cat"
    assert img_res.json()["image_url"].startswith("/generated-images/")
    assert Path(img_res.json()["image_path"]).exists()
