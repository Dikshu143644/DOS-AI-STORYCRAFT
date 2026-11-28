"""Shared deterministic helpers for DOS AI STORYCRAFT specialist agents."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dos_storycraft.assets.manager import AssetContinuityManager
from dos_storycraft.core.contracts import ExecutionContext
from dos_storycraft.core.events import GLOBAL_EVENT_BUS
from dos_storycraft.core.models import (
    QUALITY_PRESETS,
    AgentResult,
    CharacterBible,
    QualityPresetConfig,
    SceneSpec,
    ShotSpec,
    WorkflowType,
)


def make_task_id(agent_id: str, ctx: ExecutionContext) -> str:
    """Create a deterministic task ID scoped to project and agent."""
    seed = f"{ctx.state.project_id}:{agent_id}:{ctx.state.request.title}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
    return f"{agent_id}_{digest}"


def ensure_output_dirs(ctx: ExecutionContext) -> Tuple[Path, Path]:
    """Ensure output directory and assets subdirectory exist."""
    out = Path(ctx.output_dir)
    assets = out / "assets"
    out.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)
    return out, assets


def write_json_artifact(
    ctx: ExecutionContext,
    asset_id: str,
    name: str,
    asset_type: str,
    rel_path: str,
    payload: Any,
    tags: Optional[List[str]] = None,
    dependencies: Optional[List[str]] = None,
) -> Path:
    """Serialize payload as formatted JSON and register it in AssetContinuityManager."""
    out, _ = ensure_output_dirs(ctx)
    target = out / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    mgr = AssetContinuityManager(ctx.state, out)
    mgr.register_asset(
        asset_id=asset_id,
        name=name,
        asset_type=asset_type,
        path=target,
        fmt="json",
        dependencies=dependencies,
        tags=tags,
    )
    return target


def write_text_artifact(
    ctx: ExecutionContext,
    asset_id: str,
    name: str,
    asset_type: str,
    rel_path: str,
    content: str,
    fmt: Optional[str] = None,
    tags: Optional[List[str]] = None,
    dependencies: Optional[List[str]] = None,
) -> Path:
    """Write text content (SVG, Markdown, EDL, SRT, CUBE, BVH) and register it."""
    out, _ = ensure_output_dirs(ctx)
    target = out / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    mgr = AssetContinuityManager(ctx.state, out)
    mgr.register_asset(
        asset_id=asset_id,
        name=name,
        asset_type=asset_type,
        path=target,
        fmt=fmt,
        dependencies=dependencies,
        tags=tags,
    )
    return target


def register_existing_artifact(
    ctx: ExecutionContext,
    asset_id: str,
    name: str,
    asset_type: str,
    path: Path,
    fmt: Optional[str] = None,
    tags: Optional[List[str]] = None,
    dependencies: Optional[List[str]] = None,
) -> Path:
    """Register an already-written binary/media artifact (PNG, WAV, MP4, USDA, glTF)."""
    out, _ = ensure_output_dirs(ctx)
    mgr = AssetContinuityManager(ctx.state, out)
    mgr.register_asset(
        asset_id=asset_id,
        name=name,
        asset_type=asset_type,
        path=path,
        fmt=fmt,
        dependencies=dependencies,
        tags=tags,
    )
    return path


def get_quality_preset(ctx: ExecutionContext) -> QualityPresetConfig:
    """Resolve the active QualityPresetConfig from ProjectState."""
    return QUALITY_PRESETS[ctx.state.request.quality_tier]


def detect_workflow(ctx: ExecutionContext) -> WorkflowType:
    """Determine WorkflowType from request or brief keywords."""
    req = ctx.state.request
    if req.workflow is not None:
        return req.workflow
    text = f"{req.title} {req.brief} {req.visual_style or ''}".lower()
    keyword_map: List[Tuple[Tuple[str, ...], WorkflowType]] = [
        (("hybrid", "live-action", "live action", "ar ", "mixed reality", "camera track"), WorkflowType.HYBRID_REALITY),
        (("anime", "sakuga", "shonen", "manga", "cel-shaded anime"), WorkflowType.ANIME),
        (("cartoon", "toon", "squash and stretch", "slapstick"), WorkflowType.CARTOON_2D),
        (("3d", "blender", "cgi", "pbr", "pixar"), WorkflowType.STORY_3D),
        (("scientific", "molecule", "physics", "biology", "quantum"), WorkflowType.SCIENTIFIC_EXPLAINER),
        (("tech", "software", "architecture", "cloud", "api", "algorithm"), WorkflowType.TECH_EXPLAINER),
        (("explainer", "tutorial", "educational", "lesson", "teach"), WorkflowType.EDUCATIONAL),
        (("commercial", "product", "brand", "ad ", "launch"), WorkflowType.PRODUCT_COMMERCIAL),
        (("motion graphics", "infographic", "kinetic typography"), WorkflowType.MOTION_GRAPHICS),
        (("music", "beat", "rhythm", "bpm", "lyric"), WorkflowType.MUSIC_SYNC),
        (("animal", "fox", "wolf", "cat", "dog", "wildlife", "forest creature"), WorkflowType.ANIMAL_STORY),
        (("children", "kids", "bedtime", "storybook"), WorkflowType.CHILDRENS_ANIMATION),
        (("sci-fi", "scifi", "space", "cyberpunk", "robot", "mech"), WorkflowType.SCIFI),
        (("fantasy", "magic", "dragon", "wizard", "kingdom"), WorkflowType.FANTASY),
        (("comedy", "funny", "parody", "gag"), WorkflowType.COMEDY),
        (("documentary", "history", "biography"), WorkflowType.DOCUMENTARY),
        (("game", "boss", "unreal", "trailer"), WorkflowType.GAME_CINEMATIC),
        (("emotional", "heartfelt", "memory", "grief", "hope"), WorkflowType.EMOTIONAL_STORY),
        (("cinematic", "film", "noir", "drama"), WorkflowType.CINEMATIC_FILM),
    ]
    for keywords, wf in keyword_map:
        if any(k in text for k in keywords):
            return wf
    return WorkflowType.CARTOON_2D


def infer_characters_from_brief(brief: str) -> List[str]:
    """Extract plausible character names or archetypes deterministically from a brief."""
    # Look for capitalized proper nouns not at the absolute start of common stopwords.
    stopwords = {
        "The", "A", "An", "In", "On", "At", "To", "For", "And", "But", "With",
        "From", "Into", "This", "That", "Create", "Make", "Build", "Show", "Scene",
        "Camera", "Act", "Story", "Video", "Animation", "Style", "Shot", "Cut",
    }
    candidates = re.findall(r"\b([A-Z][a-z]{2,15})\b", brief)
    unique: List[str] = []
    for cand in candidates:
        if cand not in stopwords and cand not in unique:
            unique.append(cand)
        if len(unique) >= 3:
            break
    if not unique:
        return ["Nova", "Pip"]
    if len(unique) == 1:
        unique.append("Narrator")
    return unique


def ensure_characters_populated(ctx: ExecutionContext) -> Dict[str, CharacterBible]:
    """Guarantee at least one CharacterBible exists when downstream agents run standalone."""
    if ctx.state.characters:
        return ctx.state.characters
    out, _ = ensure_output_dirs(ctx)
    mgr = AssetContinuityManager(ctx.state, out)
    names = infer_characters_from_brief(ctx.state.request.brief)
    palettes = [
        ["#2B59C3", "#F4A261", "#E9C46A", "#1D2D44", "#F8F9FA"],
        ["#E76F51", "#2A9D8F", "#264653", "#E9C46A", "#F4F1DE"],
        ["#7209B7", "#3A0CA3", "#4CC9F0", "#F72585", "#EDF2F4"],
    ]
    for idx, name in enumerate(names):
        cid = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or f"char_{idx + 1}"
        role = "protagonist" if idx == 0 else "companion"
        bible = CharacterBible(
            character_id=cid,
            name=name,
            role=role,
            species_or_archetype="stylized_hero" if idx == 0 else "supporting_guide",
            palette_hex=palettes[idx % len(palettes)],
            proportions={"head_to_body": 0.22, "shoulder_width": 0.34, "eye_scale": 1.15},
            signature_traits=["expressive silhouette", "locked accent scarf" if idx == 0 else "glowing emblem"],
            voice_profile="en-US-AriaNeural" if idx % 2 == 0 else "en-US-GuyNeural",
        )
        mgr.register_character(bible)
    return ctx.state.characters


def ensure_scenes_populated(ctx: ExecutionContext) -> List[SceneSpec]:
    """Ensure ctx.state.scenes contains scenes/shots, synthesizing baseline acts if empty."""
    if ctx.state.scenes:
        return ctx.state.scenes
    chars = ensure_characters_populated(ctx)
    char_ids = list(chars.keys())
    lead = char_ids[0]
    sidekick = char_ids[1] if len(char_ids) > 1 else lead
    total_dur = max(1.0, float(ctx.state.request.target_duration_sec))
    brief = ctx.state.request.brief.strip() or ctx.state.request.title
    wf = detect_workflow(ctx)
    engine = "blender_eevee" if wf in {WorkflowType.STORY_3D, WorkflowType.GAME_CINEMATIC, WorkflowType.SCIFI} else "anim2d"

    act_defs = [
        ("scene_1", "Opening Hook", "luminous_workshop", "curious", 0.30),
        ("scene_2", "Rising Discovery", "neon_skyline_bridge", "energetic", 0.40),
        ("scene_3", "Climax & Resolution", "sunrise_horizon", "uplifting", 0.30),
    ]
    scenes: List[SceneSpec] = []
    for s_idx, (sid, stitle, env, mood, ratio) in enumerate(act_defs, start=1):
        sdur = round(total_dur * ratio, 2)
        shot_a_dur = round(sdur * 0.5, 2)
        shot_b_dur = round(sdur - shot_a_dur, 2)
        shots = [
            ShotSpec(
                shot_id=f"{sid}_shot_1",
                scene_id=sid,
                index=(s_idx - 1) * 2 + 1,
                duration_sec=shot_a_dur,
                description=f"{stitle} establishing beat for: {brief[:120]}",
                camera_move="push_in" if s_idx == 1 else ("orbit" if s_idx == 2 else "crane_up"),
                lighting_preset="cinematic_rim" if s_idx != 3 else "golden_hour",
                characters=[lead],
                dialogue=f"Act {s_idx}: moving forward into {stitle.lower()}." if s_idx == 1 else None,
                speaker_id=lead if s_idx == 1 else None,
                sfx_cues=["ambient_bed", "whoosh_soft"],
                vfx_cues=["atmospheric_dust"] if s_idx < 3 else ["sunbeam_bloom"],
                render_engine=engine,
            ),
            ShotSpec(
                shot_id=f"{sid}_shot_2",
                scene_id=sid,
                index=(s_idx - 1) * 2 + 2,
                duration_sec=shot_b_dur,
                description=f"{stitle} character reaction and forward momentum",
                camera_move="pan" if s_idx < 3 else "push_in",
                lighting_preset="soft_key_fill",
                characters=[lead, sidekick] if sidekick != lead else [lead],
                dialogue=f"Look at how the {env.replace('_', ' ')} comes alive!",
                speaker_id=sidekick,
                sfx_cues=["footsteps", "ui_chime"],
                vfx_cues=["rim_glow"],
                render_engine=engine,
            ),
        ]
        scenes.append(
            SceneSpec(
                scene_id=sid,
                title=stitle,
                environment=env,
                mood=mood,
                duration_sec=sdur,
                shots=shots,
            )
        )
    ctx.state.scenes = scenes
    return scenes


def iter_shots(ctx: ExecutionContext) -> List[ShotSpec]:
    """Return a flat ordered list of all ShotSpec objects, ensuring scenes exist."""
    scenes = ensure_scenes_populated(ctx)
    return [shot for scene in scenes for shot in scene.shots]


def build_result(
    agent_id: str,
    ctx: ExecutionContext,
    summary: str,
    outputs: Dict[str, Any],
    produced_assets: Optional[List[str]] = None,
    status: str = "success",
    stage_key: Optional[str] = None,
) -> AgentResult:
    """Update stage status, emit StudioEvent, and return an AgentResult."""
    key = stage_key or agent_id
    ctx.state.stage_status[key] = "completed" if status == "success" else status
    assets = produced_assets or []
    GLOBAL_EVENT_BUS.emit(
        event_type="agent_completed" if status == "success" else "agent_attention",
        source=agent_id,
        message=summary,
        payload={"project_id": ctx.state.project_id, "assets_count": len(assets)},
    )
    return AgentResult(
        agent_id=agent_id,
        task_id=make_task_id(agent_id, ctx),
        status=status,
        summary=summary,
        outputs=outputs,
        produced_assets=assets,
    )
