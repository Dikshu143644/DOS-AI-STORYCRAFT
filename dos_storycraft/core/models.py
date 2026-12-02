"""Core Pydantic data models and schemas for DOS AI STORYCRAFT."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class QualityTier(str, Enum):
    DRAFT = "draft"
    PREVIEW = "preview"
    STANDARD = "standard"
    HIGH = "high"
    CINEMATIC = "cinematic"


class WorkflowType(str, Enum):
    CARTOON_2D = "2d_cartoon"
    ANIME = "anime"
    STORY_3D = "3d_story"
    CINEMATIC_FILM = "cinematic_film"
    ANIMAL_STORY = "animal_story"
    CHILDRENS_ANIMATION = "childrens_animation"
    EMOTIONAL_STORY = "emotional_story"
    COMEDY = "comedy"
    FANTASY = "fantasy"
    SCIFI = "scifi"
    EDUCATIONAL = "educational"
    SCIENTIFIC_EXPLAINER = "scientific_explainer"
    TECH_EXPLAINER = "tech_explainer"
    PRODUCT_COMMERCIAL = "product_commercial"
    MOTION_GRAPHICS = "motion_graphics"
    DOCUMENTARY = "documentary"
    GAME_CINEMATIC = "game_cinematic"
    MUSIC_SYNC = "music_sync"
    HYBRID_REALITY = "hybrid_reality"
    CUSTOM = "custom"


class QualityPresetConfig(BaseModel):
    tier: QualityTier
    width: int
    height: int
    fps: int
    blender_samples: int
    crf: int
    max_concurrent_renders: int = 1


QUALITY_PRESETS: Dict[QualityTier, QualityPresetConfig] = {
    QualityTier.DRAFT: QualityPresetConfig(
        tier=QualityTier.DRAFT, width=640, height=360, fps=12, blender_samples=4, crf=28, max_concurrent_renders=2
    ),
    QualityTier.PREVIEW: QualityPresetConfig(
        tier=QualityTier.PREVIEW, width=854, height=480, fps=15, blender_samples=8, crf=24, max_concurrent_renders=2
    ),
    QualityTier.STANDARD: QualityPresetConfig(
        tier=QualityTier.STANDARD, width=1280, height=720, fps=24, blender_samples=16, crf=20, max_concurrent_renders=1
    ),
    QualityTier.HIGH: QualityPresetConfig(
        tier=QualityTier.HIGH, width=1920, height=1080, fps=24, blender_samples=32, crf=18, max_concurrent_renders=1
    ),
    QualityTier.CINEMATIC: QualityPresetConfig(
        tier=QualityTier.CINEMATIC, width=1920, height=1080, fps=30, blender_samples=64, crf=16, max_concurrent_renders=1
    ),
}


class ProductionRequest(BaseModel):
    project_id: str
    title: str
    brief: str
    workflow: Optional[WorkflowType] = None
    target_duration_sec: float = 30.0
    quality_tier: QualityTier = QualityTier.STANDARD
    visual_style: Optional[str] = None
    aspect_ratio: str = "16:9"
    export_formats: List[str] = Field(default_factory=lambda: ["mp4"])
    activate_all_agents: bool = True
    source_image_path: Optional[str] = None
    plate_paths: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CharacterBible(BaseModel):
    character_id: str
    name: str
    role: str
    species_or_archetype: str
    palette_hex: List[str]
    proportions: Dict[str, float] = Field(default_factory=dict)
    signature_traits: List[str] = Field(default_factory=list)
    expressions: List[str] = Field(default_factory=lambda: ["neutral", "happy", "sad", "surprised", "determined"])
    voice_profile: str = "en-US-AriaNeural"
    consistency_hash: str = ""
    reference_asset_ids: List[str] = Field(default_factory=list)


class ShotSpec(BaseModel):
    shot_id: str
    scene_id: str
    index: int
    duration_sec: float
    description: str
    camera_move: str = "push_in"
    lighting_preset: str = "cinematic_rim"
    characters: List[str] = Field(default_factory=list)
    dialogue: Optional[str] = None
    speaker_id: Optional[str] = None
    sfx_cues: List[str] = Field(default_factory=list)
    vfx_cues: List[str] = Field(default_factory=list)
    render_engine: str = "anim2d"
    layer_outputs: Dict[str, str] = Field(default_factory=dict)


class SceneSpec(BaseModel):
    scene_id: str
    title: str
    environment: str
    mood: str
    duration_sec: float
    shots: List[ShotSpec] = Field(default_factory=list)


class ProductionPlan(BaseModel):
    project_id: str
    title: str
    detected_workflow: WorkflowType
    visual_style: str
    complexity_score: int
    selected_agents: List[str]
    selected_skills: List[str]
    selected_integrations: List[str]
    stages: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


class AssetRecord(BaseModel):
    asset_id: str
    name: str
    asset_type: str  # character, pose, expression, prop, background, environment, texture, lighting, sfx, music, video, script, project
    format: str
    path: str
    version: int = 1
    checksum: str = ""
    dependencies: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    approved: bool = True
    created_at: str = Field(default_factory=utc_now_iso)


class AgentResult(BaseModel):
    agent_id: str
    task_id: str
    status: str  # success, failed, needs_revision
    summary: str
    outputs: Dict[str, Any] = Field(default_factory=dict)
    produced_assets: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    duration_sec: float = 0.0


class QACheckResult(BaseModel):
    check_name: str
    passed: bool
    score: float
    details: str
    remediation_agent: Optional[str] = None
    remediation_action: Optional[str] = None


class QAReport(BaseModel):
    project_id: str
    passed: bool
    overall_score: float
    checks: List[QACheckResult] = Field(default_factory=list)
    media_probe: Dict[str, Any] = Field(default_factory=dict)
    revision_count: int = 0
    created_at: str = Field(default_factory=utc_now_iso)


class ProjectState(BaseModel):
    project_id: str
    request: ProductionRequest
    plan: Optional[ProductionPlan] = None
    script: Dict[str, Any] = Field(default_factory=dict)
    characters: Dict[str, CharacterBible] = Field(default_factory=dict)
    scenes: List[SceneSpec] = Field(default_factory=list)
    assets: Dict[str, AssetRecord] = Field(default_factory=dict)
    stage_status: Dict[str, str] = Field(default_factory=dict)
    agent_results: List[AgentResult] = Field(default_factory=list)
    qa_reports: List[QAReport] = Field(default_factory=list)
    final_video_path: Optional[str] = None
    status: str = "initialized"
    updated_at: str = Field(default_factory=utc_now_iso)
