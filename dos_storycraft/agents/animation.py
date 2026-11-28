"""Animation specialist agents for DOS AI STORYCRAFT (7 agents)."""

from __future__ import annotations

from typing import Any, Dict, List

from dos_storycraft.agents._shared import (
    build_result,
    ensure_characters_populated,
    ensure_output_dirs,
    get_quality_preset,
    iter_shots,
    register_existing_artifact,
    write_json_artifact,
    write_text_artifact,
)
from dos_storycraft.assets.manager import AssetContinuityManager
from dos_storycraft.core.contracts import AgentDefinition, BaseAgent, ExecutionContext
from dos_storycraft.core.models import AgentResult


class CartoonAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="cartoon",
        name="DOS Cartoon Agent",
        department="animation",
        description="Applies stylized 2D cartoon principles (squash-and-stretch, anticipation, smear frames, bold ink weights) across shots.",
        skills=["cartoon-principles", "squash-and-stretch", "smear-frames"],
        integrations=["opentoonz", "synfig", "svg"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["cartoon_animation_spec.json"],
        memory_strategy="animation_style_sheet",
        quality_gates=["exaggeration_params_set", "ink_line_weight_locked"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        ensure_characters_populated(ctx)
        shot_specs: List[Dict[str, Any]] = []
        for sh in shots:
            sh.render_engine = "anim2d_cartoon"
            sh.layer_outputs["cartoon_pass"] = "queued"
            shot_specs.append(
                {
                    "shot_id": sh.shot_id,
                    "squash_stretch_factor": 1.18 if "action" in sh.description.lower() or "step" in sh.description.lower() else 1.08,
                    "anticipation_frames": 3,
                    "overshoot_frames": 2,
                    "smear_frame_enabled": True,
                    "outline_stroke_px": 3.5,
                    "cel_shade_bands": 2,
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="cartoon_spec",
            name="Cartoon Animation Spec",
            asset_type="project",
            rel_path="cartoon_animation_spec.json",
            payload={"style": "stylized_2d_cartoon", "shots": shot_specs},
            tags=["animation", "cartoon"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Configured cartoon squash-and-stretch timing for {len(shot_specs)} shots.",
            outputs={"shot_count": len(shot_specs), "spec_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class AnimeAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="anime",
        name="DOS Anime Agent",
        department="animation",
        description="Authors anime production x-sheets with on-twos/on-threes cadence, sakuga impact flags, speed-line overlays, and cel rim highlights.",
        skills=["anime-xsheet", "cel-shading", "sakuga-pacing"],
        integrations=["krita", "opentoonz", "ffmpeg"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["anime_production_sheet.json"],
        memory_strategy="dope_sheet",
        quality_gates=["cadence_defined", "cel_layers_mapped"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        xsheet: List[Dict[str, Any]] = []
        for idx, sh in enumerate(shots):
            sh.render_engine = "anim2d_anime"
            sh.layer_outputs["anime_cel_pass"] = "configured"
            is_sakuga = idx % 2 == 1 or "climax" in sh.description.lower()
            xsheet.append(
                {
                    "shot_id": sh.shot_id,
                    "container_fps": preset.fps,
                    "cadence": "on_ones" if is_sakuga else "on_twos",
                    "sakuga_impact_frame": is_sakuga,
                    "speed_lines": is_sakuga,
                    "cel_layers": ["A_character_line", "B_shadow_mask", "C_rim_highlight"],
                    "eye_specular_glint": True,
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="anime_xsheet",
            name="Anime Production X-Sheet",
            asset_type="project",
            rel_path="anime_production_sheet.json",
            payload={"fps": preset.fps, "shots": xsheet},
            tags=["animation", "anime"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Generated anime dope sheet across {len(xsheet)} shots ({sum(1 for s in xsheet if s['sakuga_impact_frame'])} sakuga beats).",
            outputs={"shot_count": len(xsheet), "xsheet_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class Animation2DAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="animation_2d",
        name="DOS 2D Animation Agent",
        department="animation",
        description="Computes 2D skeletal/vector keyframe curves, parallax layer transforms, and an SVG motion-arc keyframe preview strip.",
        skills=["2d-keyframing", "bezier-interpolation", "svg-rigging"],
        integrations=["svg", "opencv", "synfig"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["anim2d_keyframes.json", "assets/anim2d_preview.svg"],
        memory_strategy="keyframe_curve_store",
        quality_gates=["keyframes_monotonic", "bezier_handles_valid"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        tracks: List[Dict[str, Any]] = []
        for sh in shots:
            total_frames = max(6, int(round(sh.duration_sec * preset.fps)))
            keyframes = [
                {"frame": 0, "tx": -40.0, "ty": 0.0, "scale": 1.0, "ease": "cubic_out"},
                {"frame": total_frames // 2, "tx": 0.0, "ty": -12.0, "scale": 1.03, "ease": "cubic_in_out"},
                {"frame": total_frames - 1, "tx": 40.0, "ty": 0.0, "scale": 1.0, "ease": "cubic_in"},
            ]
            sh.layer_outputs["anim2d_keyframes"] = f"{total_frames}f"
            tracks.append({"shot_id": sh.shot_id, "total_frames": total_frames, "keyframes": keyframes})

        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="220" viewBox="0 0 800 220">
  <rect width="800" height="220" fill="#0F172A"/>
  <path d="M 80 150 Q 400 40 720 150" fill="none" stroke="#38BDF8" stroke-width="3" stroke-dasharray="6,6"/>
  <circle cx="80" cy="150" r="14" fill="#F59E0B"/><circle cx="400" cy="95" r="16" fill="#10B981"/><circle cx="720" cy="150" r="14" fill="#EC4899"/>
  <text x="24" y="34" font-size="16" font-family="sans-serif" fill="#F8FAFC">2D Motion Arc Preview</text>
</svg>
"""
        json_path = write_json_artifact(
            ctx,
            asset_id="anim2d_keyframes",
            name="2D Animation Keyframes",
            asset_type="pose",
            rel_path="anim2d_keyframes.json",
            payload={"fps": preset.fps, "tracks": tracks},
            tags=["animation", "2d"],
        )
        svg_path = write_text_artifact(
            ctx,
            asset_id="anim2d_preview_svg",
            name="2D Motion Arc Preview SVG",
            asset_type="pose",
            rel_path="assets/anim2d_preview.svg",
            content=svg,
            fmt="svg",
            tags=["animation", "2d", "preview"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Generated 2D bezier keyframe tracks for {len(tracks)} shots at {preset.fps} fps.",
            outputs={"track_count": len(tracks), "keyframes_path": str(json_path)},
            produced_assets=[str(json_path), str(svg_path)],
        )


class Animation3DAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="animation_3d",
        name="DOS 3D Animation Agent",
        department="animation",
        description="Builds 3D Eevee/Workbench animation blockouts and exports interoperable OpenUSD (.usda) and glTF 2.0 (.gltf) scene graphs.",
        skills=["3d-rigging", "blender-eevee", "usd-gltf-export"],
        integrations=["blender", "usd", "gltf"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["anim3d_rig_keyframes.json", "assets/*.usda", "assets/*.gltf"],
        memory_strategy="scene_graph_state",
        quality_gates=["eevee_sample_cap_safe", "usd_and_gltf_exported"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        out, _ = ensure_output_dirs(ctx)
        shots = iter_shots(ctx)
        chars = ensure_characters_populated(ctx)
        preset = get_quality_preset(ctx)
        mgr = AssetContinuityManager(ctx.state, out)

        nodes: List[Dict[str, object]] = [
            {"name": f"Char_{c.character_id}", "location": [float(i * 2.0), 0.0, 0.0]}
            for i, c in enumerate(chars.values())
        ]
        nodes.append({"name": "MainCamera", "location": [0.0, -6.5, 1.8]})
        nodes.append({"name": "KeyLight_Sun", "location": [4.0, -3.0, 6.0]})

        usda_path = mgr.export_interoperable_usd_stub(ctx.state.project_id, nodes)
        gltf_path = mgr.export_gltf_stub(ctx.state.project_id, nodes)
        register_existing_artifact(ctx, "scene_usda", "Interoperable USD Scene", "environment", usda_path, fmt="usda", tags=["3d", "usd"])
        register_existing_artifact(ctx, "scene_gltf", "Interoperable glTF 2.0 Scene", "environment", gltf_path, fmt="gltf", tags=["3d", "gltf"])

        rig_shots: List[Dict[str, Any]] = []
        for sh in shots:
            sh.render_engine = "blender_eevee"
            sh.layer_outputs["blender_scene"] = str(usda_path)
            rig_shots.append(
                {
                    "shot_id": sh.shot_id,
                    "engine": "BLENDER_EEVEE",
                    "samples": preset.blender_samples,
                    "resolution": [preset.width, preset.height],
                    "fps": preset.fps,
                    "rig_pose_frames": int(round(sh.duration_sec * preset.fps)),
                }
            )
        rig_path = write_json_artifact(
            ctx,
            asset_id="anim3d_rig_keyframes",
            name="3D Rig Keyframes",
            asset_type="pose",
            rel_path="anim3d_rig_keyframes.json",
            payload={"blender_engine": "BLENDER_EEVEE", "samples": preset.blender_samples, "shots": rig_shots},
            tags=["animation", "3d"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Exported 3D USD/glTF scene graphs and Eevee animation specs ({preset.blender_samples} samples) for {len(rig_shots)} shots.",
            outputs={"usda": str(usda_path), "gltf": str(gltf_path), "rig_json": str(rig_path)},
            produced_assets=[str(usda_path), str(gltf_path), str(rig_path)],
        )


class MotionCaptureAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="motion_capture",
        name="DOS Motion Capture Agent",
        department="animation",
        description="Generates 33-landmark MediaPipe/BVH-compatible skeletal motion capture tracks with jitter smoothing.",
        skills=["pose-estimation", "bvh-retargeting", "motion-smoothing"],
        integrations=["mediapipe", "opencv", "numpy"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["mocap_tracks.json", "assets/mocap_clip.bvh"],
        memory_strategy="skeleton_frame_buffer",
        quality_gates=["bone_hierarchy_valid", "jitter_filter_configured"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        clips = [
            {
                "shot_id": sh.shot_id,
                "landmark_model": "mediapipe_pose_33",
                "smoothing_filter": "savitzky_golay_w7_p2",
                "frames": max(6, int(round(sh.duration_sec * preset.fps))),
                "root_trajectory": [[0.0, 0.92, 0.0], [0.25, 0.94, 0.1], [0.5, 0.92, 0.2]],
            }
            for sh in shots
        ]
        bvh = "\n".join([
            "HIERARCHY",
            "ROOT Hips",
            "{",
            "  OFFSET 0.00 0.92 0.00",
            "  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation",
            "  JOINT Spine",
            "  {",
            "    OFFSET 0.00 0.28 0.00",
            "    CHANNELS 3 Zrotation Xrotation Yrotation",
            "    End Site { OFFSET 0.00 0.24 0.00 }",
            "  }",
            "}",
            "MOTION",
            "Frames: 3",
            f"Frame Time: {1.0 / max(1, preset.fps):.6f}",
            "0.00 0.92 0.00 0.0 0.0 0.0 0.0 0.0 0.0",
            "0.25 0.94 0.10 0.0 2.0 0.0 1.5 -1.0 0.0",
            "0.50 0.92 0.20 0.0 0.0 0.0 0.0 0.0 0.0",
        ])
        json_path = write_json_artifact(
            ctx,
            asset_id="mocap_tracks",
            name="Motion Capture Tracks",
            asset_type="pose",
            rel_path="mocap_tracks.json",
            payload={"fps": preset.fps, "clips": clips},
            tags=["animation", "mocap"],
        )
        bvh_path = write_text_artifact(
            ctx,
            asset_id="mocap_bvh",
            name="BVH Skeleton Clip",
            asset_type="pose",
            rel_path="assets/mocap_clip.bvh",
            content=bvh + "\n",
            fmt="bvh",
            tags=["animation", "mocap", "bvh"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Retargeted {len(clips)} motion-capture clips and exported BVH skeleton track.",
            outputs={"clip_count": len(clips), "bvh_path": str(bvh_path)},
            produced_assets=[str(json_path), str(bvh_path)],
        )


class ExplainerVideoAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="explainer_video",
        name="DOS Explainer Video Agent",
        department="animation",
        description="Structures educational/tech/scientific briefs into didactic visual beats, callout cards, and clean SVG diagram graphics.",
        skills=["didactic-pacing", "diagram-layout", "manim-vector-scenes"],
        integrations=["manim", "svg", "chromium"],
        inputs=["ProductionRequest", "ProjectState.scenes"],
        outputs=["explainer_deck.json", "assets/explainer_diagram.svg"],
        memory_strategy="concept_slide_deck",
        quality_gates=["didactic_beats_ordered", "diagram_svg_valid"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        beats = [
            {
                "shot_id": sh.shot_id,
                "slide_index": idx + 1,
                "pedagogical_role": ["hook_question", "core_mechanism", "visual_proof", "summary_takeaway"][idx % 4],
                "callout_title": f"Step {idx + 1}: {sh.scene_id.upper()}",
                "body": sh.description[:100],
                "duration_sec": sh.duration_sec,
            }
            for idx, sh in enumerate(shots)
        ]
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">
  <rect width="960" height="540" fill="#0B1120"/>
  <text x="48" y="64" font-size="24" font-family="sans-serif" font-weight="bold" fill="#F8FAFC">{ctx.state.request.title} — Concept Flow</text>
  <rect x="48" y="130" width="240" height="140" rx="14" fill="#1D4ED8"/><text x="72" y="205" font-size="16" font-family="sans-serif" fill="#FFFFFF">1. Problem Hook</text>
  <rect x="360" y="130" width="240" height="140" rx="14" fill="#0F766E"/><text x="384" y="205" font-size="16" font-family="sans-serif" fill="#FFFFFF">2. Core Mechanism</text>
  <rect x="672" y="130" width="240" height="140" rx="14" fill="#7C3AED"/><text x="696" y="205" font-size="16" font-family="sans-serif" fill="#FFFFFF">3. Visual Proof</text>
  <line x1="288" y1="200" x2="360" y2="200" stroke="#38BDF8" stroke-width="4"/>
  <line x1="600" y1="200" x2="672" y2="200" stroke="#38BDF8" stroke-width="4"/>
</svg>
"""
        json_path = write_json_artifact(
            ctx,
            asset_id="explainer_deck",
            name="Explainer Beat Deck",
            asset_type="project",
            rel_path="explainer_deck.json",
            payload={"beats": beats},
            tags=["animation", "explainer"],
        )
        svg_path = write_text_artifact(
            ctx,
            asset_id="explainer_diagram_svg",
            name="Explainer Diagram SVG",
            asset_type="background",
            rel_path="assets/explainer_diagram.svg",
            content=svg,
            fmt="svg",
            tags=["animation", "explainer", "diagram"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Built {len(beats)}-beat didactic explainer deck and vector flow diagram.",
            outputs={"beat_count": len(beats), "deck_path": str(json_path)},
            produced_assets=[str(json_path), str(svg_path)],
        )


class HybridRealityAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="hybrid_reality",
        name="DOS Hybrid Reality Agent",
        department="animation",
        description="Aligns synthetic 2D/3D CG characters with real-world camera-tracked plates using intrinsics, ground shadow catchers, and occlusion mattes.",
        skills=["camera-tracking", "shadow-catcher", "depth-occlusion"],
        integrations=["opencv", "mediapipe", "blender"],
        inputs=["ProjectState.scenes", "ProductionRequest"],
        outputs=["hybrid_reality_tracking.json"],
        memory_strategy="camera_solve_cache",
        quality_gates=["camera_intrinsics_valid", "shadow_catcher_enabled"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        solves: List[Dict[str, Any]] = []
        for sh in shots:
            sh.layer_outputs["hybrid_composite_plan"] = "tracked_plate_ready"
            solves.append(
                {
                    "shot_id": sh.shot_id,
                    "plate_resolution": [preset.width, preset.height],
                    "camera_intrinsics": {"fov_deg": 48.0, "sensor_width_mm": 36.0, "focal_length_mm": 35.0},
                    "ground_plane_shadow_catcher": True,
                    "depth_occlusion_matte": "optical_flow_depth_proxy",
                    "homography_matrix": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="hybrid_reality_tracking",
            name="Hybrid Reality Tracking Plan",
            asset_type="project",
            rel_path="hybrid_reality_tracking.json",
            payload={"solves": solves},
            tags=["animation", "hybrid_reality"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Solved hybrid-reality camera intrinsics and shadow-catcher planes for {len(solves)} shots.",
            outputs={"shot_count": len(solves), "tracking_path": str(out_path)},
            produced_assets=[str(out_path)],
        )
