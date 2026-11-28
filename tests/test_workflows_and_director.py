"""Tests for all 20 workflows, brief classifier, and CentralProductionDirector."""

from pathlib import Path

from dos_storycraft.agents import AgentRegistry
from dos_storycraft.core import ProductionRequest, QualityTier, WorkflowType
from dos_storycraft.director import CentralProductionDirector
from dos_storycraft.skills import SkillLibrary
from dos_storycraft.workflows import WORKFLOW_CATALOG, classify_brief, validate_workflow_dag


def test_all_20_workflows_valid_and_aligned() -> None:
    assert len(WORKFLOW_CATALOG) == 20
    reg_ids = set(AgentRegistry().list_ids())
    skill_ids = set(SkillLibrary([Path("skills")]).list_names())

    for wf_type, spec in WORKFLOW_CATALOG.items():
        assert validate_workflow_dag(spec)["valid"] is True, f"Invalid DAG for {wf_type}"
        for aid in spec.required_agents + spec.optional_agents:
            assert aid in reg_ids, f"Workflow {wf_type} references unknown agent {aid}"
        for st in spec.stages:
            for aid in st["agents"]:
                assert aid in reg_ids, f"Stage {st['stage_id']} in {wf_type} references unknown agent {aid}"
        for sk in spec.required_skills:
            assert sk in skill_ids, f"Workflow {wf_type} references unknown skill {sk}"


def test_brief_classifier_routing() -> None:
    assert classify_brief("Create an anime sakuga battle scene with speedlines") == WorkflowType.ANIME
    assert classify_brief("Build a 2D cartoon about a clumsy robot") == WorkflowType.CARTOON_2D
    assert classify_brief("Explain quantum entanglement in a scientific explainer") == WorkflowType.SCIENTIFIC_EXPLAINER
    assert classify_brief("Combine 2D hand-drawn characters inside a 3D Blender world using hybrid reality") == WorkflowType.HYBRID_REALITY


def test_director_end_to_end_draft_production(tmp_path: Path) -> None:
    director = CentralProductionDirector(workspace_dir=Path("."))
    # Redirect project store into tmp_path for isolated test
    from dos_storycraft.core import ProjectStateStore

    director.store = ProjectStateStore(tmp_path / "projects")
    req = ProductionRequest(
        project_id="e2e_draft_smoke",
        title="Spark the Fox",
        brief="A 4-second 2D cartoon about a cheerful fox waving under the stars.",
        workflow=WorkflowType.CARTOON_2D,
        target_duration_sec=4.0,
        quality_tier=QualityTier.DRAFT,
    )
    state = director.produce(req, render_media=True)
    assert state.final_video_path is not None
    mp4 = Path(state.final_video_path)
    assert mp4.exists() and mp4.stat().st_size > 1000
    assert state.qa_reports and state.qa_reports[-1].passed is True
    assert (tmp_path / "projects" / "e2e_draft_smoke" / "PRODUCTION_REPORT.md").exists()
