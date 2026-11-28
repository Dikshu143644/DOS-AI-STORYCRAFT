"""Tests for core contracts, state persistence, resources, and asset continuity."""

from pathlib import Path

from dos_storycraft.assets import AssetContinuityManager
from dos_storycraft.core import (
    CharacterBible,
    ProductionRequest,
    ProjectStateStore,
    QualityTier,
    WorkflowType,
)
from dos_storycraft.resources import ResourceManager


def test_state_store_roundtrip(tmp_path: Path) -> None:
    store = ProjectStateStore(tmp_path)
    req = ProductionRequest(
        project_id="test_proj",
        title="Test Story",
        brief="A short 2D cartoon about a fox.",
        workflow=WorkflowType.CARTOON_2D,
        target_duration_sec=10.0,
        quality_tier=QualityTier.DRAFT,
    )
    state = store.create_or_load(req)
    assert state.project_id == "test_proj"
    assert "test_proj" in store.list_projects()
    reloaded = store.load("test_proj")
    assert reloaded.request.title == "Test Story"


def test_resource_manager_snapshot(tmp_path: Path) -> None:
    rm = ResourceManager(tmp_path)
    snap = rm.snapshot()
    assert snap["cpu_cores"] >= 1
    assert snap["total_ram_mb"] > 0
    assert snap["max_render_workers"] >= 1
    rm.enqueue("job1", "Render Shot 1")
    rm.update_job("job1", "running", 0.5, "Halfway")
    assert rm.snapshot()["queue"][0]["status"] == "running"


def test_asset_continuity_and_interchange(tmp_path: Path) -> None:
    store = ProjectStateStore(tmp_path)
    req = ProductionRequest(project_id="asset_proj", title="Assets", brief="Test")
    state = store.create_or_load(req)
    acm = AssetContinuityManager(state, store.project_dir("asset_proj"))

    char = acm.register_character(
        CharacterBible(
            character_id="pip",
            name="Pip",
            role="Protagonist",
            species_or_archetype="fox",
            palette_hex=["#F97316", "#FFF7ED", "#1E293B"],
        )
    )
    assert char.consistency_hash
    cont = acm.validate_character_continuity()
    assert cont["valid"] is True

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("hello", encoding="utf-8")
    r1 = acm.register_asset("a1", "Sample", "script", sample_file)
    r2 = acm.register_asset("a1", "Sample", "script", sample_file)
    assert r1.version == 1 and r2.version == 1  # Cached without bumping version

    sample_file.write_text("updated", encoding="utf-8")
    r3 = acm.register_asset("a1", "Sample", "script", sample_file)
    assert r3.version == 2

    usda = acm.export_interoperable_usd_stub("temple", [{"name": "Lantern", "location": [1.0, 2.0, 3.0]}])
    gltf = acm.export_gltf_stub("temple", [{"name": "Lantern", "location": [1.0, 2.0, 3.0]}])
    assert usda.exists() and "#usda 1.0" in usda.read_text(encoding="utf-8")
    assert gltf.exists() and '"version": "2.0"' in gltf.read_text(encoding="utf-8")
