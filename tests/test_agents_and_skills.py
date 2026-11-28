"""Tests for all 32 specialist agents, .codex definitions, and 28 skills."""

from pathlib import Path

from dos_storycraft.agents import AgentRegistry
from dos_storycraft.core import ExecutionContext, ProductionRequest, ProjectState
from dos_storycraft.skills import SkillLibrary


def test_agent_registry_and_codex_definitions() -> None:
    reg = AgentRegistry()
    defs = reg.list_definitions()
    assert len(defs) >= 30

    required_ids = {
        "creative_director",
        "storytelling",
        "cartoon",
        "anime",
        "animation_2d",
        "animation_3d",
        "character_design",
        "character_consistency",
        "environment_design",
        "storyboard",
        "cinematography",
        "motion_graphics",
        "vfx",
        "particle_effects",
        "volumetric_simulation",
        "motion_capture",
        "procedural_graphics",
        "explainer_video",
        "sound_design",
        "voice_dialogue",
        "lip_sync",
        "video_editing",
        "compositing",
        "color_grading",
        "rendering",
        "quality_control",
        "research_innovation",
        "software_integration",
        "resource_management",
        "publishing_export",
    }
    assert required_ids.issubset(set(reg.list_ids()))

    codex_agents = Path(".codex/agents")
    codex_prompts = Path(".codex/system-prompts")
    for aid in reg.list_ids():
        assert (codex_agents / f"{aid}.json").exists(), f"Missing .codex/agents/{aid}.json"
        assert (codex_prompts / f"{aid}.md").exists(), f"Missing .codex/system-prompts/{aid}.md"


def test_execute_all_agents_end_to_end(tmp_path: Path) -> None:
    reg = AgentRegistry()
    req = ProductionRequest(
        project_id="agent_smoke",
        title="Moonlight Fox",
        brief="Create a 2D cartoon about a small fox exploring a lantern courtyard.",
        target_duration_sec=12.0,
    )
    state = ProjectState(project_id=req.project_id, request=req)
    for agent_id in reg.list_ids():
        ctx = ExecutionContext(workspace_dir=Path("."), output_dir=tmp_path, state=state)
        res = reg.get(agent_id).execute(ctx)
        assert res.status == "success", f"{agent_id} failed: {res.errors}"
        state.agent_results.append(res)


def test_skill_library_validation() -> None:
    lib = SkillLibrary([Path("skills")])
    res = lib.validate_all()
    assert res["total"] >= 28
    assert res["valid"] is True, f"Incomplete skills: {res['incomplete']}"
