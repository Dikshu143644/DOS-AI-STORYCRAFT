"""Preproduction specialist agents for DOS AI STORYCRAFT (6 agents)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw, ImageFont

from dos_storycraft.agents._shared import (
    build_result,
    detect_workflow,
    ensure_characters_populated,
    ensure_output_dirs,
    ensure_scenes_populated,
    get_quality_preset,
    infer_characters_from_brief,
    iter_shots,
    register_existing_artifact,
    write_json_artifact,
    write_text_artifact,
)
from dos_storycraft.assets.manager import AssetContinuityManager
from dos_storycraft.core.contracts import AgentDefinition, BaseAgent, ExecutionContext
from dos_storycraft.core.models import (
    AgentResult,
    CharacterBible,
    ProductionPlan,
    SceneSpec,
    ShotSpec,
    WorkflowType,
)


class CreativeDirectorAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="creative_director",
        name="DOS Creative Director",
        department="preproduction",
        description="Central creative orchestrator that classifies workflow intent, visual style, complexity score, and per-project agent/skill DAG.",
        skills=["creative-direction", "workflow-routing", "story-structuring"],
        integrations=["project-state", "event-bus"],
        inputs=["ProductionRequest"],
        outputs=["ProductionPlan", "production_plan.json"],
        memory_strategy="global_project_plan",
        quality_gates=["workflow_classified", "agents_selected", "stages_ordered"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        req = ctx.state.request
        wf = detect_workflow(ctx)
        text = f"{req.title} {req.brief} {req.visual_style or ''}".lower()

        style_map = {
            WorkflowType.ANIME: "cel-shaded anime sakuga",
            WorkflowType.CARTOON_2D: "vibrant 2D vector cartoon",
            WorkflowType.STORY_3D: "stylized 3D PBR Eevee",
            WorkflowType.HYBRID_REALITY: "live-action hybrid CG composite",
            WorkflowType.SCIFI: "neon cinematic sci-fi",
            WorkflowType.FANTASY: "painterly atmospheric fantasy",
            WorkflowType.TECH_EXPLAINER: "clean isometric vector explainer",
            WorkflowType.SCIENTIFIC_EXPLAINER: "precision scientific visualization",
            WorkflowType.EDUCATIONAL: "friendly editorial motion explainer",
            WorkflowType.MUSIC_SYNC: "beat-reactive kinetic visual",
        }
        visual_style = req.visual_style or style_map.get(wf, "cinematic stylized animation")

        complexity = 3
        if req.target_duration_sec >= 30:
            complexity += 2
        if any(k in text for k in ("3d", "vfx", "particle", "volumetric", "hybrid", "crowd", "water", "fire")):
            complexity += 3
        if any(k in text for k in ("dialogue", "lip", "character", "voice")):
            complexity += 1
        complexity = min(10, complexity)

        selected_agents: List[str] = [
            "creative_director",
            "storytelling",
            "character_design",
            "character_consistency",
            "environment_design",
            "storyboard",
            "cinematography",
        ]
        if wf == WorkflowType.ANIME:
            selected_agents.extend(["anime", "animation_2d"])
        elif wf in {WorkflowType.STORY_3D, WorkflowType.GAME_CINEMATIC, WorkflowType.SCIFI}:
            selected_agents.extend(["animation_3d", "vfx", "volumetric_simulation"])
        elif wf == WorkflowType.HYBRID_REALITY:
            selected_agents.extend(["hybrid_reality", "motion_capture", "vfx", "compositing"])
        elif wf in {WorkflowType.EDUCATIONAL, WorkflowType.TECH_EXPLAINER, WorkflowType.SCIENTIFIC_EXPLAINER}:
            selected_agents.extend(["explainer_video", "motion_graphics", "procedural_graphics"])
        else:
            selected_agents.extend(["cartoon", "animation_2d"])

        if any(k in text for k in ("particle", "spark", "rain", "fire", "magic", "smoke")):
            selected_agents.append("particle_effects")
        if wf == WorkflowType.MUSIC_SYNC or "music" in text:
            selected_agents.append("music_scoring")

        selected_agents.extend([
            "sound_design",
            "voice_dialogue",
            "lip_sync",
            "video_editing",
            "compositing",
            "color_grading",
            "rendering",
            "resource_management",
            "quality_control",
            "publishing_export",
        ])
        # Deduplicate while preserving execution order
        ordered_agents = list(dict.fromkeys(selected_agents))

        stages = [
            {"stage": "preproduction", "agents": [a for a in ordered_agents if a in {"creative_director", "storytelling", "character_design", "character_consistency", "environment_design", "storyboard"}]},
            {"stage": "animation", "agents": [a for a in ordered_agents if a in {"cartoon", "anime", "animation_2d", "animation_3d", "motion_capture", "explainer_video", "hybrid_reality"}]},
            {"stage": "vfx_camera", "agents": [a for a in ordered_agents if a in {"cinematography", "motion_graphics", "vfx", "particle_effects", "volumetric_simulation", "procedural_graphics"}]},
            {"stage": "post_audio", "agents": [a for a in ordered_agents if a in {"sound_design", "voice_dialogue", "lip_sync", "music_scoring", "video_editing", "compositing", "color_grading", "rendering"}]},
            {"stage": "studio_ops", "agents": [a for a in ordered_agents if a in {"resource_management", "quality_control", "publishing_export"}]},
        ]

        integrations = ["ffmpeg", "pillow", "svg"]
        if any(a in ordered_agents for a in ("animation_3d", "volumetric_simulation")):
            integrations.append("blender_eevee")
        if "voice_dialogue" in ordered_agents:
            integrations.append("edge_tts")
        if any(a in ordered_agents for a in ("motion_capture", "hybrid_reality")):
            integrations.append("opencv_mediapipe")

        plan = ProductionPlan(
            project_id=req.project_id,
            title=req.title,
            detected_workflow=wf,
            visual_style=visual_style,
            complexity_score=complexity,
            selected_agents=ordered_agents,
            selected_skills=["story-structuring", "character-turnaround", "visual-storyboard", "ffmpeg-mastering"],
            selected_integrations=integrations,
            stages=[s for s in stages if s["agents"]],
        )
        ctx.state.plan = plan
        ctx.state.status = "planned"

        out_path = write_json_artifact(
            ctx,
            asset_id="production_plan",
            name="Production Plan",
            asset_type="project",
            rel_path="production_plan.json",
            payload=plan.model_dump(),
            tags=["preproduction", "plan", wf.value],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Planned {wf.value} production ({visual_style}) with {len(ordered_agents)} agents and complexity {complexity}/10.",
            outputs={"plan": plan.model_dump(), "plan_path": str(out_path)},
            produced_assets=[str(out_path)],
            stage_key="creative_direction",
        )


class StorytellingAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="storytelling",
        name="DOS Storytelling Agent",
        department="preproduction",
        description="Transforms a creative brief into a timed multi-act script, SceneSpec breakdown, ShotSpec beat sheet, and dialogue cues.",
        skills=["story-structuring", "screenwriting", "beat-pacing"],
        integrations=["project-state"],
        inputs=["ProductionRequest", "ProductionPlan"],
        outputs=["ProjectState.script", "ProjectState.scenes", "script.json", "script.md"],
        memory_strategy="narrative_timeline",
        quality_gates=["duration_matches_target", "every_scene_has_shots", "dialogue_assigned_to_speakers"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        req = ctx.state.request
        wf = ctx.state.plan.detected_workflow if ctx.state.plan else detect_workflow(ctx)
        total_dur = max(1.0, float(req.target_duration_sec))
        sentences = [s.strip() for s in re.split(r"[.!?\n]+", req.brief) if s.strip()]
        if not sentences:
            sentences = [req.title, "The hero discovers a new spark of wonder", "Everything harmonizes in a memorable finale"]

        char_names = infer_characters_from_brief(req.brief)
        lead_id = re.sub(r"[^a-z0-9_]+", "_", char_names[0].lower()).strip("_") or "nova"
        comp_id = re.sub(r"[^a-z0-9_]+", "_", char_names[1].lower()).strip("_") or "pip"

        act_templates = [
            ("scene_1", "Act I — Hook & World Setup", "luminous_workshop", "curious", 0.30, "push_in", "cinematic_rim"),
            ("scene_2", "Act II — Turning Point & Action", "kinetic_sky_corridor", "energetic", 0.40, "orbit", "neon_noir" if wf == WorkflowType.SCIFI else "soft_key_fill"),
            ("scene_3", "Act III — Climax & Resolution", "golden_horizon_overlook", "uplifting", 0.30, "crane_up", "golden_hour"),
        ]
        engine = "blender_eevee" if wf in {WorkflowType.STORY_3D, WorkflowType.SCIFI, WorkflowType.GAME_CINEMATIC} else "anim2d"

        text_low = f"{req.title} {req.brief}".lower()
        if "fox" in text_low or "clockwork" in text_low:
            act_scripts = [
                (
                    "In a quiet lantern-lit workshop, Pip traces the blueprints of a slumbering sky.",
                    "Every golden gear holds a memory waiting to turn again.",
                    ["ambience_room", "clockwork_gear"],
                    ["magic_chime", "wind_breeze"],
                ),
                (
                    "Across the mossy bridge, the giant bronze moon awakens under starlight.",
                    "Step by step, ancient brass gears align across the midnight horizon.",
                    ["clockwork_gear", "whoosh_riser"],
                    ["magic_chime", "wind_breeze"],
                ),
                (
                    "Dawn breaks in molten amber, and the whole valley sings in golden harmony.",
                    "A gentle spark is all it takes to set a universe in motion.",
                    ["magic_chime", "whoosh_riser"],
                    ["magic_chime", "boom_impact"],
                ),
            ]
        elif "gate" in text_low or "stone" in text_low or "orb" in text_low or "storycraft" in text_low:
            act_scripts = [
                (
                    "Long after midnight, a floating starlight orb awakens above open pages.",
                    "Its warm glow whispers of a hidden sanctuary beyond the forest.",
                    ["ambience_room", "magic_chime"],
                    ["magic_chime", "whoosh_riser"],
                ),
                (
                    "Before the ancient mossy stone gate, golden runes flare to life.",
                    "Stone grinds against stone as sunlit wonder pours into the clearing.",
                    ["stone_gate_rumble", "whoosh_riser"],
                    ["boom_impact", "magic_chime"],
                ),
                (
                    "Three luminous glass worlds converge into a single creative horizon.",
                    "Welcome to DOS AI StoryCraft, where every vision comes alive.",
                    ["whoosh_riser", "magic_chime"],
                    ["boom_impact", "magic_chime"],
                ),
            ]
        else:
            clean_brief = re.sub(r"^(create|make|build|generate)\s+(a|an)\s+\d*-?second?\s*", "", req.brief.strip(), flags=re.IGNORECASE)
            clean_brief = clean_brief[:115].strip(" .") or req.title
            act_scripts = [
                (
                    f"Chapter one begins: {clean_brief}.",
                    "Light gathers across the scene as our journey unfolds.",
                    ["ambience_room", "whoosh_riser"],
                    ["magic_chime", "wind_breeze"],
                ),
                (
                    f"At the turning point of {req.title}, every detail shifts into motion.",
                    "Sound, atmosphere, and energy lock seamlessly together.",
                    ["whoosh_riser", "stone_gate_rumble"],
                    ["magic_chime", "whoosh_riser"],
                ),
                (
                    f"Everything converges in the golden finale of {req.title}.",
                    "Crafted frame by frame by the autonomous DOS studio.",
                    ["magic_chime", "whoosh_riser"],
                    ["boom_impact", "magic_chime"],
                ),
            ]

        scenes: List[SceneSpec] = []
        shot_counter = 1
        allocated = 0.0
        for idx, (sid, stitle, env, mood, weight, cam, light) in enumerate(act_templates):
            sdur = round(total_dur - allocated, 2) if idx == len(act_templates) - 1 else round(total_dur * weight, 2)
            allocated += sdur
            beat_text = sentences[idx % len(sentences)]
            shot_1_dur = round(sdur * 0.52, 2)
            shot_2_dur = round(sdur - shot_1_dur, 2)
            vo_line_1, vo_line_2, sfx_1, sfx_2 = act_scripts[idx]

            shots = [
                ShotSpec(
                    shot_id=f"{sid}_shot_1",
                    scene_id=sid,
                    index=shot_counter,
                    duration_sec=shot_1_dur,
                    description=f"[{stitle}] Wide/medium action: {beat_text}",
                    camera_move=cam,
                    lighting_preset=light,
                    characters=[lead_id],
                    dialogue=vo_line_1,
                    speaker_id=lead_id,
                    sfx_cues=sfx_1,
                    vfx_cues=["atmospheric_particles"] if idx < 2 else ["bloom_flare"],
                    render_engine=engine,
                ),
                ShotSpec(
                    shot_id=f"{sid}_shot_2",
                    scene_id=sid,
                    index=shot_counter + 1,
                    duration_sec=shot_2_dur,
                    description=f"[{stitle}] Reaction & payoff beat with {char_names[0]} and {char_names[1]}",
                    camera_move="pan" if idx < 2 else "push_in",
                    lighting_preset=light,
                    characters=[lead_id, comp_id] if comp_id != lead_id else [lead_id],
                    dialogue=vo_line_2,
                    speaker_id=comp_id if idx == 1 else lead_id,
                    sfx_cues=sfx_2,
                    vfx_cues=["rim_highlight"],
                    render_engine=engine,
                ),
            ]
            shot_counter += 2
            scenes.append(SceneSpec(scene_id=sid, title=stitle, environment=env, mood=mood, duration_sec=sdur, shots=shots))

        ctx.state.scenes = scenes
        script_payload = {
            "project_id": req.project_id,
            "title": req.title,
            "workflow": wf.value,
            "target_duration_sec": total_dur,
            "actual_duration_sec": round(sum(s.duration_sec for s in scenes), 2),
            "characters_referenced": char_names,
            "scenes": [s.model_dump() for s in scenes],
        }
        ctx.state.script = script_payload

        md_lines = [
            f"# {req.title}",
            f"- **Workflow:** `{wf.value}`",
            f"- **Target Duration:** {total_dur:.2f}s",
            f"- **Brief:** {req.brief}",
            "",
        ]
        for sc in scenes:
            md_lines.append(f"## {sc.title} (`{sc.scene_id}`, {sc.duration_sec:.2f}s, mood: {sc.mood})")
            md_lines.append(f"**Environment:** {sc.environment}\n")
            for sh in sc.shots:
                md_lines.append(f"- **{sh.shot_id}** ({sh.duration_sec:.2f}s | {sh.camera_move} | {sh.lighting_preset}): {sh.description}")
                if sh.dialogue:
                    md_lines.append(f"  - *Dialogue ({sh.speaker_id}):* \"{sh.dialogue}\"")
            md_lines.append("")

        json_path = write_json_artifact(
            ctx,
            asset_id="script_json",
            name="Production Script JSON",
            asset_type="script",
            rel_path="script.json",
            payload=script_payload,
            tags=["preproduction", "script"],
        )
        md_path = write_text_artifact(
            ctx,
            asset_id="script_md",
            name="Production Script Markdown",
            asset_type="script",
            rel_path="script.md",
            content="\n".join(md_lines),
            fmt="md",
            tags=["preproduction", "script"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Authored {len(scenes)} scenes and {shot_counter - 1} shots totaling {script_payload['actual_duration_sec']}s.",
            outputs={"scene_count": len(scenes), "shot_count": shot_counter - 1, "script_json": str(json_path)},
            produced_assets=[str(json_path), str(md_path)],
        )


class CharacterDesignAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="character_design",
        name="DOS Character Design Agent",
        department="preproduction",
        description="Creates CharacterBible profiles with locked color palettes, proportions, traits, voice profiles, and SVG character turnaround sheets.",
        skills=["character-design", "turnaround-svg", "palette-curation"],
        integrations=["svg", "asset-continuity"],
        inputs=["ProductionRequest", "ProjectState.scenes"],
        outputs=["ProjectState.characters", "assets/*_turnaround.svg", "character_bibles.json"],
        memory_strategy="character_bible_registry",
        quality_gates=["palette_defined", "proportions_defined", "turnaround_svg_generated"],
    )

    def _build_turnaround_svg(self, bible: CharacterBible) -> str:
        c0 = bible.palette_hex[0] if len(bible.palette_hex) > 0 else "#2B59C3"
        c1 = bible.palette_hex[1] if len(bible.palette_hex) > 1 else "#F4A261"
        c2 = bible.palette_hex[2] if len(bible.palette_hex) > 2 else "#E9C46A"
        c3 = bible.palette_hex[3] if len(bible.palette_hex) > 3 else "#1D2D44"
        swatches = "".join(
            f'<rect x="{40 + i * 70}" y="355" width="56" height="28" rx="4" fill="{hx}" stroke="#111"/>'
            f'<text x="{40 + i * 70}" y="398" font-size="11" font-family="monospace" fill="#E5E7EB">{hx}</text>'
            for i, hx in enumerate(bible.palette_hex[:5])
        )
        traits_txt = ", ".join(bible.signature_traits[:3]) or "Signature silhouette"
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="440" viewBox="0 0 900 440">
  <rect width="900" height="440" fill="#111827"/>
  <rect x="20" y="20" width="860" height="400" rx="12" fill="#1F2937" stroke="#374151" stroke-width="2"/>
  <text x="40" y="56" font-size="22" font-family="sans-serif" font-weight="bold" fill="#F9FAFB">{bible.name} — Turnaround Sheet ({bible.role.upper()})</text>
  <text x="40" y="78" font-size="13" font-family="sans-serif" fill="#9CA3AF">ID: {bible.character_id} | Archetype: {bible.species_or_archetype} | Hash: {bible.consistency_hash}</text>
  <!-- Front View -->
  <g transform="translate(150,195)">
    <text x="-35" y="-95" font-size="12" fill="#D1D5DB" font-family="sans-serif">FRONT</text>
    <circle cx="0" cy="-50" r="32" fill="{c1}" stroke="{c3}" stroke-width="3"/>
    <circle cx="-10" cy="-54" r="4" fill="{c3}"/><circle cx="10" cy="-54" r="4" fill="{c3}"/>
    <rect x="-26" y="-16" width="52" height="72" rx="16" fill="{c0}" stroke="{c3}" stroke-width="3"/>
    <path d="M-28,-12 L28,-12 L18,6 L-18,6 Z" fill="{c2}"/>
    <rect x="-20" y="56" width="14" height="48" rx="6" fill="{c3}"/>
    <rect x="6" y="56" width="14" height="48" rx="6" fill="{c3}"/>
  </g>
  <!-- 3/4 View -->
  <g transform="translate(420,195)">
    <text x="-30" y="-95" font-size="12" fill="#D1D5DB" font-family="sans-serif">3/4 VIEW</text>
    <ellipse cx="4" cy="-50" rx="30" ry="32" fill="{c1}" stroke="{c3}" stroke-width="3"/>
    <circle cx="12" cy="-54" r="4" fill="{c3}"/>
    <rect x="-22" y="-16" width="46" height="72" rx="15" fill="{c0}" stroke="{c3}" stroke-width="3"/>
    <path d="M-22,-12 L24,-12 L16,6 L-16,6 Z" fill="{c2}"/>
    <rect x="-14" y="56" width="13" height="48" rx="6" fill="{c3}"/>
    <rect x="6" y="56" width="13" height="48" rx="6" fill="{c3}"/>
  </g>
  <!-- Profile View -->
  <g transform="translate(680,195)">
    <text x="-30" y="-95" font-size="12" fill="#D1D5DB" font-family="sans-serif">PROFILE</text>
    <ellipse cx="0" cy="-50" rx="25" ry="32" fill="{c1}" stroke="{c3}" stroke-width="3"/>
    <polygon points="22,-54 34,-48 22,-42" fill="{c1}" stroke="{c3}" stroke-width="2"/>
    <rect x="-16" y="-16" width="34" height="72" rx="14" fill="{c0}" stroke="{c3}" stroke-width="3"/>
    <rect x="-8" y="56" width="14" height="48" rx="6" fill="{c3}"/>
  </g>
  <text x="40" y="335" font-size="13" font-family="sans-serif" fill="#E5E7EB">Traits: {traits_txt} | Voice: {bible.voice_profile}</text>
  {swatches}
</svg>
"""

    def run(self, ctx: ExecutionContext) -> AgentResult:
        out, _ = ensure_output_dirs(ctx)
        ensure_scenes_populated(ctx)
        mgr = AssetContinuityManager(ctx.state, out)
        wf = ctx.state.plan.detected_workflow if ctx.state.plan else detect_workflow(ctx)

        # Collect referenced speaker/character IDs from scenes, or infer from brief.
        char_ids: List[str] = []
        for sc in ctx.state.scenes:
            for sh in sc.shots:
                for cid in sh.characters:
                    if cid not in char_ids:
                        char_ids.append(cid)
        if not char_ids:
            names = infer_characters_from_brief(ctx.state.request.brief)
            char_ids = [re.sub(r"[^a-z0-9_]+", "_", n.lower()).strip("_") or f"char_{i}" for i, n in enumerate(names)]

        style_palettes = [
            ["#2563EB", "#F59E0B", "#10B981", "#1E293B", "#F8FAFC"],
            ["#EC4899", "#8B5CF6", "#06B6D4", "#0F172A", "#F1F5F9"],
            ["#EA580C", "#14B8A6", "#EAB308", "#1C1917", "#FAFAF9"],
        ]
        produced: List[str] = []
        bibles_dump: Dict[str, Any] = {}
        for idx, cid in enumerate(char_ids):
            existing = ctx.state.characters.get(cid)
            display_name = existing.name if existing else cid.replace("_", " ").title()
            bible = existing or CharacterBible(
                character_id=cid,
                name=display_name,
                role="protagonist" if idx == 0 else "supporting",
                species_or_archetype=f"{wf.value}_character",
                palette_hex=style_palettes[idx % len(style_palettes)],
                proportions={
                    "head_to_body": 0.25 if wf == WorkflowType.CARTOON_2D else 0.18,
                    "shoulder_width": 0.34,
                    "eye_scale": 1.25 if wf in {WorkflowType.ANIME, WorkflowType.CARTOON_2D} else 1.0,
                },
                signature_traits=[
                    "distinctive silhouette",
                    "locked accent collar" if idx == 0 else "utility satchel",
                    "clean rim edge",
                ],
                voice_profile="en-US-AriaNeural" if idx % 2 == 0 else "en-US-GuyNeural",
            )
            mgr.register_character(bible)
            svg_path = write_text_artifact(
                ctx,
                asset_id=f"turnaround_{cid}",
                name=f"{bible.name} Turnaround SVG",
                asset_type="character",
                rel_path=f"assets/{cid}_turnaround.svg",
                content=self._build_turnaround_svg(bible),
                fmt="svg",
                tags=["character", "turnaround", cid],
            )
            if str(svg_path) not in bible.reference_asset_ids:
                bible.reference_asset_ids.append(str(svg_path))
            produced.append(str(svg_path))
            bibles_dump[cid] = bible.model_dump()

        bibles_json = write_json_artifact(
            ctx,
            asset_id="character_bibles",
            name="Character Bibles",
            asset_type="character",
            rel_path="character_bibles.json",
            payload=bibles_dump,
            tags=["preproduction", "character"],
        )
        produced.append(str(bibles_json))
        return build_result(
            self.agent_id,
            ctx,
            f"Designed {len(bibles_dump)} character bibles with SVG turnaround sheets.",
            outputs={"characters": list(bibles_dump.keys()), "character_bibles_path": str(bibles_json)},
            produced_assets=produced,
        )


class CharacterConsistencyAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="character_consistency",
        name="DOS Character Consistency Agent",
        department="preproduction",
        description="Enforces character identity locks, palette hex normalization, proportion tolerances, and shot-character reference integrity.",
        skills=["continuity-verification", "palette-lock", "identity-hashing"],
        integrations=["asset-continuity"],
        inputs=["ProjectState.characters", "ProjectState.scenes"],
        outputs=["continuity_lock.json"],
        memory_strategy="identity_lock_ledger",
        quality_gates=["all_hashes_valid", "all_shot_characters_registered", "palettes_locked"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        out, _ = ensure_output_dirs(ctx)
        ensure_characters_populated(ctx)
        shots = iter_shots(ctx)
        mgr = AssetContinuityManager(ctx.state, out)

        repaired: List[str] = []
        locks: Dict[str, Any] = {}
        for cid, bible in ctx.state.characters.items():
            normalized = [hx.upper() if hx.startswith("#") else f"#{hx.upper()}" for hx in bible.palette_hex]
            if normalized != bible.palette_hex or not bible.consistency_hash:
                bible.palette_hex = normalized
                mgr.register_character(bible)
                repaired.append(cid)
            locks[cid] = {
                "name": bible.name,
                "consistency_hash": bible.consistency_hash,
                "locked_palette_hex": bible.palette_hex,
                "proportions": bible.proportions,
                "proportion_tolerance_pct": 5.0,
                "max_palette_delta_e": 3.0,
            }

        unmapped_refs: List[str] = []
        for sh in shots:
            for cid in sh.characters:
                if cid not in ctx.state.characters:
                    unmapped_refs.append(f"{sh.shot_id}:{cid}")

        validation = mgr.validate_character_continuity()
        payload = {
            "project_id": ctx.state.project_id,
            "validation": validation,
            "repaired_characters": repaired,
            "unmapped_shot_references": unmapped_refs,
            "locks": locks,
        }
        lock_path = write_json_artifact(
            ctx,
            asset_id="continuity_lock",
            name="Character Continuity Lock",
            asset_type="character",
            rel_path="continuity_lock.json",
            payload=payload,
            tags=["continuity", "character_lock"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Locked identity hashes for {len(locks)} characters (valid={validation['valid']}, unmapped={len(unmapped_refs)}).",
            outputs=payload,
            produced_assets=[str(lock_path)],
        )


class EnvironmentDesignAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="environment_design",
        name="DOS Environment Design Agent",
        department="preproduction",
        description="Designs scene environments, lighting keys, atmospheric depth fog, parallax layers, and SVG environment layout blueprints.",
        skills=["environment-concept", "color-script", "parallax-layout"],
        integrations=["svg"],
        inputs=["ProjectState.scenes", "ProductionPlan"],
        outputs=["environment_specs.json", "assets/environment_layout.svg"],
        memory_strategy="world_bible",
        quality_gates=["every_scene_environment_specd", "parallax_layers_defined"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        scenes = ensure_scenes_populated(ctx)
        specs: Dict[str, Any] = {}
        mood_palettes = {
            "curious": ("#1E293B", "#3B82F6", "#93C5FD", 0.18),
            "energetic": ("#311042", "#EC4899", "#22D3EE", 0.25),
            "uplifting": ("#1E3A5F", "#F59E0B", "#FDE68A", 0.12),
        }
        for sc in scenes:
            sky, mid, acc, fog = mood_palettes.get(sc.mood, ("#0F172A", "#6366F1", "#E2E8F0", 0.15))
            specs[sc.environment] = {
                "scene_id": sc.scene_id,
                "mood": sc.mood,
                "sky_hex": sky,
                "midground_hex": mid,
                "accent_hex": acc,
                "fog_density": fog,
                "horizon_ratio": 0.42,
                "parallax_layers": ["sky_dome", "distant_silhouette", "midground_architecture", "foreground_framing"],
            }

        first_env = next(iter(specs.values()))
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{first_env['sky_hex']}"/>
      <stop offset="100%" stop-color="{first_env['mid_hex'] if 'mid_hex' in first_env else first_env['midground_hex']}"/>
    </linearGradient>
  </defs>
  <rect width="960" height="540" fill="url(#sky)"/>
  <circle cx="720" cy="140" r="68" fill="{first_env['accent_hex']}" opacity="0.85"/>
  <path d="M0,340 Q180,260 360,330 T720,310 T960,340 L960,540 L0,540 Z" fill="#111827" opacity="0.65"/>
  <path d="M0,410 Q240,360 480,405 T960,395 L960,540 L0,540 Z" fill="#0B1120"/>
  <rect x="24" y="24" width="420" height="64" rx="8" fill="#000000" opacity="0.55"/>
  <text x="40" y="52" font-size="18" font-family="sans-serif" font-weight="bold" fill="#F9FAFB">Environment Blueprint ({len(specs)} Worlds)</text>
  <text x="40" y="74" font-size="12" font-family="sans-serif" fill="#D1D5DB">Primary: {next(iter(specs.keys()))} | Fog: {first_env['fog_density']} | Parallax: 4 Layers</text>
</svg>
"""
        json_path = write_json_artifact(
            ctx,
            asset_id="environment_specs",
            name="Environment Specifications",
            asset_type="environment",
            rel_path="environment_specs.json",
            payload=specs,
            tags=["preproduction", "environment"],
        )
        svg_path = write_text_artifact(
            ctx,
            asset_id="environment_layout_svg",
            name="Environment Layout SVG",
            asset_type="environment",
            rel_path="assets/environment_layout.svg",
            content=svg,
            fmt="svg",
            tags=["preproduction", "environment", "concept"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Designed {len(specs)} environment color scripts and parallax layout SVG.",
            outputs={"environments": list(specs.keys()), "spec_path": str(json_path)},
            produced_assets=[str(json_path), str(svg_path)],
        )


class StoryboardAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="storyboard",
        name="DOS Storyboard Agent",
        department="preproduction",
        description="Generates a multi-panel visual storyboard PNG using Pillow and structured storyboard.json with camera blocking notes.",
        skills=["visual-storyboard", "shot-blocking", "pil-rendering"],
        integrations=["pillow"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["assets/storyboard.png", "storyboard.json"],
        memory_strategy="visual_beat_board",
        quality_gates=["storyboard_png_exists", "all_shots_paneled"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        _, assets_dir = ensure_output_dirs(ctx)
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)

        cols = 3
        rows = max(1, (len(shots) + cols - 1) // cols)
        panel_w, panel_h = 384, 216
        pad = 24
        header_h = 64
        footer_h = 46
        canvas_w = cols * panel_w + (cols + 1) * pad
        canvas_h = header_h + rows * (panel_h + footer_h + pad) + pad

        img = Image.new("RGB", (canvas_w, canvas_h), (17, 24, 39))
        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default()

        draw.text((pad, 18), f"DOS STORYBOARD — {ctx.state.request.title} ({preset.width}x{preset.height}@{preset.fps}fps)", fill=(248, 250, 252), font=font)
        draw.text((pad, 38), f"Project: {ctx.state.project_id} | Panels: {len(shots)}", fill=(148, 163, 184), font=font)

        panels_meta: List[Dict[str, Any]] = []
        bg_colors = [(30, 41, 59), (49, 27, 66), (22, 52, 68)]
        for idx, sh in enumerate(shots):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (panel_w + pad)
            y0 = header_h + r * (panel_h + footer_h + pad)
            x1, y1 = x0 + panel_w, y0 + panel_h

            draw.rectangle([x0, y0, x1, y1], fill=bg_colors[idx % len(bg_colors)], outline=(100, 116, 139), width=2)
            # Rule of thirds grid
            for t in (1, 2):
                gx = x0 + (panel_w * t) // 3
                gy = y0 + (panel_h * t) // 3
                draw.line([(gx, y0), (gx, y1)], fill=(71, 85, 105), width=1)
                draw.line([(x0, gy), (x1, gy)], fill=(71, 85, 105), width=1)
            # Stylized subject blocking silhouette
            cx, cy = x0 + panel_w // 2, y0 + panel_h // 2 + 12
            draw.ellipse([cx - 18, cy - 42, cx + 18, cy - 6], fill=(244, 162, 97))
            draw.rounded_rectangle([cx - 24, cy - 4, cx + 24, cy + 54], radius=10, fill=(59, 130, 246))
            # Camera move vector arrow
            draw.line([(x0 + 24, y0 + 28), (x0 + 82, y0 + 28)], fill=(52, 211, 153), width=3)
            draw.text((x0 + 12, y0 + 10), f"{sh.shot_id} | {sh.camera_move} | {sh.duration_sec:.1f}s", fill=(226, 232, 240), font=font)

            caption = (sh.dialogue or sh.description)[:58]
            draw.text((x0 + 4, y1 + 8), f"#{sh.index} [{sh.lighting_preset}]", fill=(250, 204, 21), font=font)
            draw.text((x0 + 4, y1 + 24), caption, fill=(203, 213, 225), font=font)

            panels_meta.append(
                {
                    "shot_id": sh.shot_id,
                    "panel_index": idx + 1,
                    "bbox": [x0, y0, x1, y1],
                    "camera_move": sh.camera_move,
                    "duration_sec": sh.duration_sec,
                    "caption": caption,
                }
            )

        png_path = assets_dir / "storyboard.png"
        img.save(png_path, format="PNG")
        register_existing_artifact(
            ctx,
            asset_id="storyboard_png",
            name="Visual Storyboard PNG",
            asset_type="background",
            path=png_path,
            fmt="png",
            tags=["preproduction", "storyboard"],
        )
        json_path = write_json_artifact(
            ctx,
            asset_id="storyboard_json",
            name="Storyboard Metadata",
            asset_type="project",
            rel_path="storyboard.json",
            payload={"width": canvas_w, "height": canvas_h, "panels": panels_meta},
            tags=["preproduction", "storyboard"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Rendered {len(panels_meta)}-panel storyboard PNG ({canvas_w}x{canvas_h}).",
            outputs={"storyboard_png": str(png_path), "storyboard_json": str(json_path), "panel_count": len(panels_meta)},
            produced_assets=[str(png_path), str(json_path)],
        )
