"""Cinematography, VFX, particles, volumetric, and procedural graphics agents (6 agents)."""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List

from dos_storycraft.agents._shared import (
    build_result,
    detect_workflow,
    get_quality_preset,
    iter_shots,
    write_json_artifact,
    write_text_artifact,
)
from dos_storycraft.core.contracts import AgentDefinition, BaseAgent, ExecutionContext
from dos_storycraft.core.models import AgentResult, WorkflowType


class CinematographyAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="cinematography",
        name="DOS Cinematography Agent",
        department="visual_fx",
        description="Enriches every ShotSpec with focal length, camera move, lighting preset, aperture, and rule-of-thirds framing metadata.",
        skills=["camera-framing", "lens-selection", "lighting-keys"],
        integrations=["blender", "project-state"],
        inputs=["ProjectState.scenes"],
        outputs=["ProjectState.scenes", "cinematography_plan.json"],
        memory_strategy="camera_package",
        quality_gates=["every_shot_framed", "focal_length_assigned"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        wf = ctx.state.plan.detected_workflow if ctx.state.plan else detect_workflow(ctx)
        moves = ["push_in", "orbit", "pan", "crane_up"]
        lenses = [24, 35, 50, 85]
        lights = (
            ["neon_noir", "cinematic_rim", "dramatic_chiaroscuro"]
            if wf in {WorkflowType.SCIFI, WorkflowType.GAME_CINEMATIC}
            else ["cinematic_rim", "soft_key_fill", "golden_hour"]
        )
        plan: List[Dict[str, Any]] = []
        for idx, sh in enumerate(shots):
            sh.camera_move = sh.camera_move or moves[idx % len(moves)]
            sh.lighting_preset = lights[idx % len(lights)]
            focal = lenses[idx % len(lenses)]
            framing = {
                "shot_id": sh.shot_id,
                "focal_length_mm": focal,
                "aperture_f_stop": 2.0 if focal >= 50 else 2.8,
                "camera_move": sh.camera_move,
                "lighting_preset": sh.lighting_preset,
                "rule_of_thirds_anchor": [0.33 if idx % 2 == 0 else 0.67, 0.38],
                "headroom_ratio": 0.14,
            }
            sh.layer_outputs["camera_rig"] = f"{focal}mm_{sh.camera_move}"
            plan.append(framing)
        out_path = write_json_artifact(
            ctx,
            asset_id="cinematography_plan",
            name="Cinematography Plan",
            asset_type="lighting",
            rel_path="cinematography_plan.json",
            payload={"shots": plan},
            tags=["visual_fx", "cinematography"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Framed {len(plan)} shots with focal lengths, camera moves, and lighting presets.",
            outputs={"shot_count": len(plan), "plan_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class MotionGraphicsAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="motion_graphics",
        name="DOS Motion Graphics Agent",
        department="visual_fx",
        description="Creates kinetic typography templates, lower-thirds, transition wipes, and an SVG title-card asset.",
        skills=["kinetic-typography", "lower-thirds", "svg-motion"],
        integrations=["svg", "chromium", "ffmpeg"],
        inputs=["ProductionRequest", "ProjectState.scenes"],
        outputs=["motion_graphics_templates.json", "assets/title_card.svg"],
        memory_strategy="overlay_template_pack",
        quality_gates=["safe_margins_respected", "title_svg_valid"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        preset = get_quality_preset(ctx)
        shots = iter_shots(ctx)
        title = ctx.state.request.title
        templates = {
            "resolution": [preset.width, preset.height],
            "title_safe_margin_pct": 10.0,
            "title_card": {"text": title, "enter_sec": 0.0, "duration_sec": min(3.5, ctx.state.request.target_duration_sec)},
            "lower_thirds": [
                {"shot_id": sh.shot_id, "label": sh.scene_id.upper(), "wipe_type": "slide_ease_out"}
                for sh in shots[:3]
            ],
        }
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{preset.width}" height="{preset.height}" viewBox="0 0 {preset.width} {preset.height}">
  <rect width="100%" height="100%" fill="none"/>
  <rect x="64" y="{preset.height - 150}" width="540" height="86" rx="12" fill="#0F172A" opacity="0.88"/>
  <rect x="64" y="{preset.height - 150}" width="8" height="86" rx="4" fill="#38BDF8"/>
  <text x="92" y="{preset.height - 108}" font-size="26" font-family="sans-serif" font-weight="bold" fill="#F8FAFC">{title}</text>
  <text x="92" y="{preset.height - 80}" font-size="14" font-family="sans-serif" fill="#94A3B8">DOS AI STORYCRAFT • {ctx.state.request.aspect_ratio}</text>
</svg>
"""
        json_path = write_json_artifact(
            ctx,
            asset_id="motion_graphics_templates",
            name="Motion Graphics Templates",
            asset_type="prop",
            rel_path="motion_graphics_templates.json",
            payload=templates,
            tags=["visual_fx", "motion_graphics"],
        )
        svg_path = write_text_artifact(
            ctx,
            asset_id="title_card_svg",
            name="Title Card Overlay SVG",
            asset_type="prop",
            rel_path="assets/title_card.svg",
            content=svg,
            fmt="svg",
            tags=["visual_fx", "motion_graphics", "overlay"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Prepared motion-graphics overlay package and title card SVG ({preset.width}x{preset.height}).",
            outputs={"templates_path": str(json_path), "title_svg": str(svg_path)},
            produced_assets=[str(json_path), str(svg_path)],
        )


class VFXAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="vfx",
        name="DOS VFX Agent",
        department="visual_fx",
        description="Designs per-shot VFX shader/compositing passes including bloom, god rays, motion blur, and energy effects.",
        skills=["vfx-lookdev", "shader-passes", "optical-effects"],
        integrations=["blender", "natron", "ffmpeg"],
        inputs=["ProjectState.scenes"],
        outputs=["vfx_shot_sheet.json"],
        memory_strategy="vfx_pass_ledger",
        quality_gates=["every_shot_has_vfx_pass"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        sheet: List[Dict[str, Any]] = []
        for sh in shots:
            if not sh.vfx_cues:
                sh.vfx_cues = ["subtle_bloom", "atmospheric_dust"]
            sh.layer_outputs["vfx_pass"] = "+".join(sh.vfx_cues)
            sheet.append(
                {
                    "shot_id": sh.shot_id,
                    "vfx_cues": sh.vfx_cues,
                    "bloom_threshold": 0.85,
                    "chromatic_aberration": 0.004,
                    "motion_blur_shutter": 0.5,
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="vfx_shot_sheet",
            name="VFX Shot Sheet",
            asset_type="lighting",
            rel_path="vfx_shot_sheet.json",
            payload={"shots": sheet},
            tags=["visual_fx", "vfx"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Built VFX pass specs for {len(sheet)} shots.",
            outputs={"shot_count": len(sheet), "vfx_sheet_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class ParticleEffectsAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="particle_effects",
        name="DOS Particle Effects Agent",
        department="visual_fx",
        description="Configures memory-capped particle emitters (embers, dust motes, rain, magic sparks) tuned for 8 GB RAM systems.",
        skills=["particle-emitters", "physics-damping", "ram-safe-caps"],
        integrations=["blender", "numpy"],
        inputs=["ProjectState.scenes"],
        outputs=["particle_systems.json"],
        memory_strategy="emitter_registry",
        quality_gates=["particle_cap_under_5000"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        emitters: List[Dict[str, Any]] = []
        for idx, sh in enumerate(shots):
            ptype = "magic_sparks" if "rim_glow" in sh.vfx_cues else ("golden_dust" if idx >= len(shots) - 2 else "ambient_motes")
            emitters.append(
                {
                    "shot_id": sh.shot_id,
                    "emitter_id": f"emit_{sh.shot_id}",
                    "particle_type": ptype,
                    "max_particles": 1500,
                    "birth_rate_per_sec": 120,
                    "lifetime_sec": 2.4,
                    "gravity": -0.15 if ptype != "ambient_motes" else 0.02,
                    "drag": 0.08,
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="particle_systems",
            name="Particle Systems Config",
            asset_type="prop",
            rel_path="particle_systems.json",
            payload={"ram_safe_cap_per_emitter": 5000, "emitters": emitters},
            tags=["visual_fx", "particles"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Configured {len(emitters)} RAM-safe particle emitters.",
            outputs={"emitter_count": len(emitters), "particles_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class VolumetricSimulationAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="volumetric_simulation",
        name="DOS Volumetric Simulation Agent",
        department="visual_fx",
        description="Configures lightweight Eevee volumetric fog, god-ray scatter, and smoke domains within integrated-GPU tile budgets.",
        skills=["volumetric-scattering", "eevee-volume-budget"],
        integrations=["blender"],
        inputs=["ProjectState.scenes"],
        outputs=["volumetric_sim_config.json"],
        memory_strategy="volume_domain_spec",
        quality_gates=["eevee_tile_size_safe"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        scenes = ctx.state.scenes or []
        preset = get_quality_preset(ctx)
        domains = [
            {
                "scene_id": sc.scene_id,
                "environment": sc.environment,
                "volume_scatter_density": 0.025 if sc.mood != "energetic" else 0.04,
                "anisotropy": 0.62,
                "eevee_volumetric_tile_size_px": 8,
                "volumetric_samples": min(32, max(8, preset.blender_samples)),
                "god_rays_enabled": True,
            }
            for sc in scenes
        ]
        if not domains:
            domains = [{"scene_id": "default", "volume_scatter_density": 0.02, "eevee_volumetric_tile_size_px": 8, "volumetric_samples": 16, "god_rays_enabled": True}]
        out_path = write_json_artifact(
            ctx,
            asset_id="volumetric_sim_config",
            name="Volumetric Simulation Config",
            asset_type="lighting",
            rel_path="volumetric_sim_config.json",
            payload={"domains": domains},
            tags=["visual_fx", "volumetric"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Configured {len(domains)} Eevee-safe volumetric scatter domains.",
            outputs={"domain_count": len(domains), "config_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class ProceduralGraphicsAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="procedural_graphics",
        name="DOS Procedural Graphics Agent",
        department="visual_fx",
        description="Generates deterministic procedural noise seeds, scatter rules, and a tileable SVG procedural pattern texture.",
        skills=["procedural-shaders", "noise-synthesis", "svg-patterns"],
        integrations=["svg", "blender", "numpy"],
        inputs=["ProductionRequest", "ProjectState.scenes"],
        outputs=["procedural_materials.json", "assets/procedural_texture.svg"],
        memory_strategy="procedural_seed_table",
        quality_gates=["seeds_deterministic", "texture_svg_valid"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        seed = int(hashlib.sha256(ctx.state.project_id.encode("utf-8")).hexdigest()[:8], 16) % 100000
        materials = {
            "noise_seed": seed,
            "simplex_octaves": 4,
            "voronoi_scale": 6.5,
            "foliage_scatter_density": 0.35,
            "procedural_shaders": ["stylized_toon_ramp", "brushed_anisotropic_metal", "organic_moss_blend"],
        }
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <defs>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <rect width="32" height="32" fill="#0F172A"/>
      <circle cx="16" cy="16" r="6" fill="#1E293B" stroke="#38BDF8" stroke-width="1.5"/>
    </pattern>
  </defs>
  <rect width="256" height="256" fill="url(#grid)"/>
</svg>
"""
        json_path = write_json_artifact(
            ctx,
            asset_id="procedural_materials",
            name="Procedural Materials & Seeds",
            asset_type="texture",
            rel_path="procedural_materials.json",
            payload=materials,
            tags=["visual_fx", "procedural"],
        )
        svg_path = write_text_artifact(
            ctx,
            asset_id="procedural_texture_svg",
            name="Procedural Texture SVG",
            asset_type="texture",
            rel_path="assets/procedural_texture.svg",
            content=svg,
            fmt="svg",
            tags=["visual_fx", "procedural", "texture"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Generated procedural shader parameters (seed={seed}) and tileable texture SVG.",
            outputs={"seed": seed, "materials_path": str(json_path)},
            produced_assets=[str(json_path), str(svg_path)],
        )
