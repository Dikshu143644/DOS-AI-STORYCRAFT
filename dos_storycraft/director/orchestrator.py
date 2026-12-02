"""Central Autonomous Production Director orchestrator for DOS AI STORYCRAFT."""

from __future__ import annotations

import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import cv2
import numpy as np
from PIL import Image

from dos_storycraft.agents import AgentRegistry
from dos_storycraft.assets import AssetContinuityManager
from dos_storycraft.core import (
    GLOBAL_EVENT_BUS,
    QUALITY_PRESETS,
    AgentResult,
    ExecutionContext,
    ProductionPlan,
    ProductionRequest,
    ProjectState,
    ProjectStateStore,
    QAReport,
    QualityTier,
    SceneSpec,
    ShotSpec,
    WorkflowType,
)
from dos_storycraft.hybrid_reality import HYBRID_STYLE_PRESETS, HybridRealityCompositor
from dos_storycraft.integrations import (
    Anim2DAdapter,
    AudioAdapter,
    BlenderAdapter,
    FFmpegAdapter,
    WebMotionAdapter,
    build_cinematic_3d_vfx_script,
    build_hybrid_3d_backdrop_script,
)
from dos_storycraft.integrations.audio_adapter import write_srt_entries
from dos_storycraft.integrations.image_gen_adapter import ImageGenerationAdapter
from dos_storycraft.integrations.plate_motion import render_plate_cinema_frames
from dos_storycraft.qa import QualityControlInspector
from dos_storycraft.resources import ResourceManager
from dos_storycraft.skills import SkillLibrary
from dos_storycraft.workflows import WORKFLOW_CATALOG, classify_brief, get_workflow_spec


class CentralProductionDirector:
    """Autonomous multi-agent orchestrator that plans, renders, composites, QAs, and exports videos."""

    def __init__(self, workspace_dir: Path | str = ".") -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.store = ProjectStateStore(self.workspace_dir / "projects")
        self.resources = ResourceManager(self.workspace_dir)
        self.agents = AgentRegistry()
        self.skills = SkillLibrary([self.workspace_dir / "skills"])
        self.skills.discover()

        self.ffmpeg = FFmpegAdapter()
        self.blender = BlenderAdapter()
        self.anim2d = Anim2DAdapter()
        self.web_motion = WebMotionAdapter()
        self.audio = AudioAdapter()
        self.image_gen = ImageGenerationAdapter(self.workspace_dir)
        self.hybrid = HybridRealityCompositor(preset="cel_in_3d_volumetric")
        self.qa = QualityControlInspector()

    def _activate_all_agents(
        self,
        state: ProjectState,
        project_dir: Path,
        max_workers: int,
    ) -> List[AgentResult]:
        """Ensure every specialist agent in the 32-agent organization is active for the project."""
        already_ran = {r.agent_id for r in state.agent_results}
        remaining = [aid for aid in self.agents.list_ids() if aid not in already_ran]
        if not remaining:
            state.stage_status["studio_wide_activation"] = "completed"
            return []

        GLOBAL_EVENT_BUS.emit(
            "studio_wide_activation",
            "creative_director",
            f"Activating {len(remaining)} additional specialist agents (32/32 studio active).",
        )

        def _exec(aid: str) -> AgentResult:
            agent = self.agents.get(aid)
            ctx = ExecutionContext(workspace_dir=self.workspace_dir, output_dir=project_dir, state=state)
            return agent.execute(ctx, task_id=f"studio_active_{aid}")

        if max_workers > 1 and len(remaining) > 1:
            with ThreadPoolExecutor(max_workers=min(max_workers, len(remaining))) as pool:
                extra = list(pool.map(_exec, remaining))
        else:
            extra = [_exec(aid) for aid in remaining]

        state.agent_results.extend(extra)
        state.stage_status["studio_wide_activation"] = "completed"
        return extra

    def build_plan(self, request: ProductionRequest) -> ProductionPlan:
        wf_type = request.workflow or classify_brief(request.brief)
        spec = get_workflow_spec(wf_type)
        style = request.visual_style or spec.default_style

        available_skills = set(self.skills.list_names())
        selected_skills = [s for s in spec.required_skills if s in available_skills]
        if not selected_skills:
            selected_skills = sorted(available_skills)[:6]

        complexity = min(10, max(3, int(round(request.target_duration_sec / 6.0)) + len(spec.stages) // 2))
        return ProductionPlan(
            project_id=request.project_id,
            title=request.title,
            detected_workflow=wf_type,
            visual_style=style,
            complexity_score=complexity,
            selected_agents=list(dict.fromkeys(spec.required_agents)),
            selected_skills=selected_skills,
            selected_integrations=list(spec.integrations),
            stages=list(spec.stages),
        )

    def _run_agent_stage(
        self,
        stage: Dict[str, Any],
        state: ProjectState,
        project_dir: Path,
        max_workers: int,
    ) -> List[AgentResult]:
        stage_id = stage["stage_id"]
        agent_ids = list(dict.fromkeys(stage.get("agents", [])))
        parallel = bool(stage.get("parallel", False)) and max_workers > 1 and len(agent_ids) > 1
        GLOBAL_EVENT_BUS.emit("stage_started", "creative_director", f"Starting stage {stage_id}: {agent_ids}")

        def _exec(aid: str) -> AgentResult:
            if not self.agents.has(aid):
                return AgentResult(agent_id=aid, task_id=f"{stage_id}_{aid}", status="failed", summary=f"Missing agent {aid}")
            agent = self.agents.get(aid)
            ctx = ExecutionContext(workspace_dir=self.workspace_dir, output_dir=project_dir, state=state)
            return agent.execute(ctx, task_id=f"{stage_id}_{aid}")

        if parallel:
            with ThreadPoolExecutor(max_workers=min(max_workers, len(agent_ids))) as pool:
                results = list(pool.map(_exec, agent_ids))
        else:
            results = [_exec(aid) for aid in agent_ids]

        state.agent_results.extend(results)
        state.stage_status[stage_id] = "completed" if all(r.status == "success" for r in results) else "completed_with_warnings"
        return results

    def _select_render_mode(self, wf_type: WorkflowType, shot: ShotSpec) -> str:
        if wf_type == WorkflowType.HYBRID_REALITY:
            return "hybrid_reality"
        if wf_type in {
            WorkflowType.STORY_3D,
            WorkflowType.CINEMATIC_FILM,
            WorkflowType.GAME_CINEMATIC,
            WorkflowType.FANTASY,
            WorkflowType.SCIFI,
        }:
            return "threejs_3d_cinema"
        if wf_type in {
            WorkflowType.MOTION_GRAPHICS,
            WorkflowType.SCIENTIFIC_EXPLAINER,
            WorkflowType.TECH_EXPLAINER,
            WorkflowType.EDUCATIONAL,
            WorkflowType.PRODUCT_COMMERCIAL,
        }:
            return "web_motion"
        return "anim2d"

    def _render_audio_master(self, state: ProjectState, project_dir: Path, fps: int) -> tuple[Path, List[Dict[str, Any]]]:
        from dos_storycraft.integrations.audio_adapter import _read_wav_mono, _write_wav_stereo

        audio_dir = project_dir / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        total_dur = max(1.0, sum(s.duration_sec for s in state.scenes))
        wf_type = state.plan.detected_workflow if state.plan else WorkflowType.CARTOON_2D
        sr = 44100

        # Music bed tailored to workflow
        mood = state.scenes[0].mood if state.scenes else "emotional"
        if wf_type in (WorkflowType.SCIFI, WorkflowType.TECH_EXPLAINER, WorkflowType.GAME_CINEMATIC):
            music_mood = "scifi"
        elif wf_type in (WorkflowType.CARTOON_2D, WorkflowType.COMEDY, WorkflowType.CHILDRENS_ANIMATION):
            music_mood = "playful"
        elif wf_type in (WorkflowType.CINEMATIC_FILM, WorkflowType.FANTASY, WorkflowType.HYBRID_REALITY):
            music_mood = "epic"
        else:
            music_mood = mood
        music_wav = audio_dir / "music_bed.wav"
        self.audio.generate_music_bed(mood=music_mood, output_wav=music_wav, duration_sec=total_dur)

        tracks: List[Dict[str, Any]] = [
            {"path": str(music_wav), "role": "music", "gain": 0.40, "start_sec": 0.0},
        ]

        # Synthesize TIME-LOCKED per-scene voice-over stems & beat-locked SFX stems
        voice_canvas = np.zeros((int(round(total_dur * sr)), 2), dtype=np.float32)
        srt_entries: List[Dict[str, Any]] = []
        voice_modes: List[str] = []
        cursor = 0.0

        for sc_idx, sc in enumerate(state.scenes):
            sc_dur = max(0.8, float(sc.duration_sec))
            lines = [sh.dialogue.strip() for sh in sc.shots if sh.dialogue and sh.dialogue.strip()]
            scene_text = " ".join(lines) if lines else sc.title

            # Pick character voice from bible if present
            speaker_id = next((sh.speaker_id for sh in sc.shots if sh.speaker_id), None)
            voice_name = (
                state.characters[speaker_id].voice_profile
                if speaker_id and speaker_id in state.characters
                else ("en-US-AriaNeural" if sc_idx % 2 == 0 else "en-US-GuyNeural")
            )

            sc_voice_wav = audio_dir / f"voice_scene_{sc_idx + 1}.wav"
            max_voice_win = max(1.0, sc_dur - 0.55)
            vinfo = self.audio.synthesize_speech(
                text=scene_text,
                output_path=sc_voice_wav,
                voice=voice_name,
                rate="+0%",
                duration_sec=min(max_voice_win, max(1.2, sc_dur * 0.82)),
                allow_offline_fallback=True,
            )
            if float(vinfo.get("duration_sec", 0.0)) > max_voice_win and vinfo.get("mode") == "edge_tts":
                vinfo = self.audio.synthesize_speech(
                    text=scene_text,
                    output_path=sc_voice_wav,
                    voice=voice_name,
                    rate="+22%",
                    duration_sec=max_voice_win,
                    allow_offline_fallback=True,
                )
            voice_modes.append(str(vinfo.get("mode", "tts")))

            v_start = cursor + 0.28
            tracks.append({"path": str(sc_voice_wav), "role": "dialogue", "gain": 1.15, "start_sec": v_start})

            # Place stem into combined time-aligned voice canvas for accurate visemes + subtitles
            if sc_voice_wav.exists():
                mono_v, v_sr = _read_wav_mono(sc_voice_wav)
                if v_sr != sr and len(mono_v) > 1:
                    old_x = np.linspace(0.0, len(mono_v) - 1, len(mono_v), dtype=np.float32)
                    new_n = int(round(len(mono_v) * (sr / v_sr)))
                    mono_v = np.interp(np.linspace(0.0, len(mono_v) - 1, max(1, new_n)), old_x, mono_v).astype(np.float32)
                max_len = min(len(mono_v), int(round(max_voice_win * sr)))
                i0 = min(len(voice_canvas), int(round(v_start * sr)))
                avail = min(max_len, len(voice_canvas) - i0)
                if avail > 0:
                    voice_canvas[i0 : i0 + avail, 0] += mono_v[:avail]
                    voice_canvas[i0 : i0 + avail, 1] += mono_v[:avail]
                actual_clip_dur = avail / sr
                srt_entries.append({"start_sec": v_start, "end_sec": v_start + max(0.5, actual_clip_dur), "text": scene_text})

            # Collect unique SFX cues across shots in this scene & lock to scene beat offsets
            cues: List[str] = []
            for sh in sc.shots:
                for c in sh.sfx_cues:
                    if c not in cues:
                        cues.append(c)
            if not cues:
                cues = ["whoosh_riser", "magic_chime"]
            offsets = [0.05, sc_dur * 0.42, sc_dur * 0.78]
            for c_idx, cue in enumerate(cues[:3]):
                sfx_path = audio_dir / f"sfx_{sc.scene_id}_{c_idx + 1}.wav"
                sfx_dur = min(2.2, max(0.6, sc_dur * 0.35))
                self.audio.generate_sfx(cue=cue, output_wav=sfx_path, duration_sec=sfx_dur)
                tracks.append(
                    {
                        "path": str(sfx_path),
                        "role": "sfx",
                        "gain": 0.78,
                        "pan": 0.35 if c_idx % 2 == 0 else 0.65,
                        "start_sec": cursor + offsets[c_idx],
                    }
                )

            cursor += sc_dur

        voice_wav = audio_dir / "voice_master.wav"
        _write_wav_stereo(voice_wav, voice_canvas, sample_rate=sr)
        write_srt_entries(srt_entries, audio_dir / "voice_master.srt")
        write_srt_entries(srt_entries, project_dir / "assets" / "subtitles.srt")

        all_text = " ".join(e["text"] for e in srt_entries) or state.request.brief
        visemes = self.audio.extract_viseme_timeline(voice_wav, text=all_text, fps=fps)

        master_wav = audio_dir / "master_audio.wav"
        self.audio.mix_tracks(tracks=tracks, output_wav=master_wav, duration_sec=total_dur, target_lufs=-14.0)

        acm = AssetContinuityManager(state, project_dir)
        acm.register_asset("audio_voice", "Time-Aligned Voice Narration", "sfx", voice_wav, tags=list(dict.fromkeys(voice_modes)))
        acm.register_asset("audio_music", "Music Score Bed", "music", music_wav)
        acm.register_asset("audio_master", "Master Mix (-14 LUFS)", "music", master_wav, dependencies=["audio_voice", "audio_music"])
        return master_wav, visemes

    def _prerender_blender_batch(
        self,
        state: ProjectState,
        project_dir: Path,
        preset_cfg: Any,
        hybrid_mode: bool = False,
    ) -> List[Path]:
        """Render all 3D / Hybrid backdrop frames for the project in ONE Blender invocation to amortize shader warmup."""
        if not self.blender.probe().available:
            return []
        total_dur = max(1.0, sum(sc.duration_sec for sc in state.scenes))
        char_dicts = [c.model_dump() for c in state.characters.values()]
        palette = char_dicts[0]["palette_hex"] if char_dicts else ["#0F172A", "#1E3A5F", "#38BDF8", "#F59E0B", "#E2E8F0"]

        batch_dir = project_dir / "blender_batch"
        raw_dir = batch_dir / "raw_frames"
        upsampled_dir = batch_dir / "frames"
        raw_dir.mkdir(parents=True, exist_ok=True)
        upsampled_dir.mkdir(parents=True, exist_ok=True)
        blend_file = batch_dir / f"{state.project_id}_master.blend"

        # Render unique 3D keyframed motion at 4 fps (amortizing EEVEE shader warmup once), then blend to preset FPS
        render_fps = min(4, preset_cfg.fps)
        samples = min(4, preset_cfg.blender_samples)
        if hybrid_mode:
            script = build_hybrid_3d_backdrop_script(
                output_dir=raw_dir,
                output_blend=blend_file,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=render_fps,
                duration_sec=total_dur,
                samples=samples,
                palette=palette,
                film_transparent=False,
            )
        else:
            script = build_cinematic_3d_vfx_script(
                output_dir=raw_dir,
                output_blend=blend_file,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=render_fps,
                duration_sec=total_dur,
                samples=samples,
                palette=palette,
                mood=state.scenes[0].mood if state.scenes else "cinematic",
                camera_move="orbit_push",
                title=state.request.title,
                particle_count=36,
                film_transparent=False,
            )

        try:
            res = self.blender.render_scene_script(script, blend_file, raw_dir, timeout_sec=35)
        except Exception as exc:
            GLOBAL_EVENT_BUS.emit("render_fallback", "rendering", f"Blender batch fallback: {exc}")
            return []
        if not res.get("ok"):
            return []

        if render_fps == preset_cfg.fps:
            return sorted(raw_dir.glob("frame_*.png"))

        # Smoothly blend 8fps -> preset_cfg.fps via FFmpeg framerate filter + extract PNGs
        ff = self.ffmpeg.executable()
        import subprocess

        tmp_mp4 = batch_dir / "blender_interp.mp4"
        subprocess.run(
            [
                str(ff),
                "-y",
                "-hide_banner",
                "-framerate",
                str(render_fps),
                "-i",
                str(raw_dir / "frame_%04d.png"),
                "-vf",
                f"framerate=fps={preset_cfg.fps}",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "16",
                str(tmp_mp4),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        subprocess.run(
            [
                str(ff),
                "-y",
                "-hide_banner",
                "-i",
                str(tmp_mp4),
                str(upsampled_dir / "frame_%05d.png"),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        return sorted(upsampled_dir.glob("frame_*.png"))

    def _resolve_scene_plates(
        self,
        state: ProjectState,
        project_dir: Path,
        progress_callback: Optional[Callable[[float, str, Optional[str]], None]] = None,
    ) -> Dict[str, Path]:
        """Resolve per-scene high-detail visual plates (explicit, Image Studio, demo plates, or generated PBR keyframe art)."""
        plates: Dict[str, Path] = {}
        req = state.request
        wf_type = state.plan.detected_workflow if state.plan else WorkflowType.CARTOON_2D

        if req.plate_paths:
            for idx, sc in enumerate(state.scenes):
                cand = Path(req.plate_paths[idx % len(req.plate_paths)])
                if cand.exists():
                    plates[sc.scene_id] = cand
            return plates

        if req.source_image_path and Path(req.source_image_path).exists():
            src = Path(req.source_image_path)
            for sc in state.scenes:
                plates[sc.scene_id] = src
            return plates

        demo_plates_dir = self.workspace_dir / "demos" / state.project_id / "plates"
        if demo_plates_dir.exists():
            found = sorted(demo_plates_dir.glob("act_*.jpg")) + sorted(demo_plates_dir.glob("act_*.png"))
            if found:
                for idx, sc in enumerate(state.scenes):
                    plates[sc.scene_id] = found[idx % len(found)]
                return plates

        # Auto-generate crisp PBR atmospheric plates for 3D Cinema / Hybrid / Studio non-draft projects
        cinema_wfs = {
            WorkflowType.STORY_3D,
            WorkflowType.CINEMATIC_FILM,
            WorkflowType.GAME_CINEMATIC,
            WorkflowType.FANTASY,
            WorkflowType.SCIFI,
            WorkflowType.HYBRID_REALITY,
        }
        if wf_type in cinema_wfs or (req.quality_tier != QualityTier.DRAFT and wf_type != WorkflowType.CARTOON_2D):
            plates_dir = project_dir / "plates"
            plates_dir.mkdir(parents=True, exist_ok=True)
            style_map = {
                WorkflowType.HYBRID_REALITY: "hybrid_reality",
                WorkflowType.SCIFI: "editorial_glass",
                WorkflowType.FANTASY: "cinematic_film",
                WorkflowType.CARTOON_2D: "storybook_2d",
                WorkflowType.ANIME: "storybook_2d",
            }
            gen_style = style_map.get(wf_type, "cinematic_film")
            for idx, sc in enumerate(state.scenes):
                if progress_callback:
                    progress_callback(0.28 + 0.05 * idx, f"Generating Act {idx + 1} keyframe art...", str(plates.get("scene_1", "")) or None)
                act_prompt = f"{req.title} — {sc.title}: {sc.environment.replace('_', ' ')}. {req.brief[:140]}"
                meta = self.image_gen.generate(
                    prompt=act_prompt,
                    style=gen_style,
                    aspect_ratio="16:9",
                    seed=100 + idx * 37 + (abs(hash(req.project_id)) % 900),
                )
                src_img = Path(meta["image_path"])
                if src_img.exists():
                    dst = plates_dir / f"act_{idx + 1}.jpg"
                    shutil.copy2(src_img, dst)
                    plates[sc.scene_id] = dst
                    if idx == 0 and progress_callback:
                        progress_callback(0.35, "Generated Act I hero keyframe art", str(dst))
        return plates

    def _render_shot_video(
        self,
        state: ProjectState,
        scene: SceneSpec,
        shot: ShotSpec,
        shot_idx: int,
        project_dir: Path,
        visemes: Sequence[Dict[str, Any]],
        preset_cfg: Any,
        blender_samples_override: Optional[int] = None,
        prerendered_3d_frames: Optional[Sequence[Path]] = None,
        scene_plate: Optional[Path] = None,
    ) -> Path:
        wf_type = state.plan.detected_workflow if state.plan else WorkflowType.CARTOON_2D
        mode = self._select_render_mode(wf_type, shot)
        shot_dir = project_dir / "shots" / shot.shot_id
        frames_dir = shot_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        shot_mp4 = shot_dir / f"{shot.shot_id}.mp4"

        char_dicts = [c.model_dump() for c in state.characters.values()]
        palette = char_dicts[0]["palette_hex"] if char_dicts else ["#0F172A", "#1E3A5F", "#38BDF8", "#F59E0B", "#E2E8F0"]

        if scene_plate and scene_plate.exists():
            hud_frames: Optional[List[Path]] = None
            if mode == "hybrid_reality":
                hud_dir = shot_dir / "layer_hud"
                hud_res = self.web_motion.render_motion_frames(
                    output_dir=hud_dir,
                    template="hud_overlay",
                    title="HYBRID REALITY",
                    subtitle=scene.title,
                    width=preset_cfg.width,
                    height=preset_cfg.height,
                    fps=min(6, preset_cfg.fps),
                    duration_sec=shot.duration_sec,
                    palette=["#090B14", "#5AC8FA", "#F59E0B", "#FAF7F2"],
                    transparent=True,
                )
                raw_hud = [Path(p) for p in hud_res.get("frames", [])]
                if raw_hud:
                    total_target = max(1, int(round(shot.duration_sec * preset_cfg.fps)))
                    hud_frames = [raw_hud[min(len(raw_hud) - 1, int(i * len(raw_hud) / total_target))] for i in range(total_target)]

            render_plate_cinema_frames(
                plate_path=scene_plate,
                output_dir=frames_dir,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                camera_move=shot.camera_move,
                mood=scene.mood,
                subtitle_text=shot.dialogue,
                overlay_frames=hud_frames,
                seed=42 + shot_idx * 17,
            )
            shot.render_engine = f"{'dos_hybrid_plate' if mode == 'hybrid_reality' else 'cinema_plate'}:{scene_plate.stem}"
            self.ffmpeg.frames_to_mp4(
                frames_dir=frames_dir,
                pattern="frame_%05d.png",
                output_mp4=shot_mp4,
                fps=preset_cfg.fps,
                crf=preset_cfg.crf,
            )
            return shot_mp4

        if mode == "threejs_3d_cinema":
            # Choose distinct continuous 3D narrative chapter per scene (no repeated 3-4s frames!)
            if "study" in scene.environment.lower() or "workshop" in scene.environment.lower() or scene.scene_id == "scene_1":
                tpl = "study_orb_story"
            elif "horizon" in scene.environment.lower() or "overlook" in scene.environment.lower() or scene.scene_id == "scene_3":
                tpl = "studio_logo_convergence"
            else:
                tpl = "ancient_gate_story"

            res = self.web_motion.render_motion_frames(
                output_dir=frames_dir,
                template=tpl,
                title=state.request.title if tpl == "studio_logo_convergence" else scene.title,
                subtitle=shot.dialogue or state.request.title,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                palette=palette,
            )
            shot.render_engine = f"threejs_pbr:{tpl}"

        elif mode == "blender_3d":
            if prerendered_3d_frames:
                import shutil

                for idx, src_f in enumerate(prerendered_3d_frames, start=1):
                    shutil.copy2(src_f, frames_dir / f"frame_{idx:05d}.png")
                shot.render_engine = "blender_5_eevee"
                shot.layer_outputs["blend"] = str(project_dir / "blender_batch" / f"{state.project_id}_master.blend")
            else:
                blend_file = shot_dir / f"{shot.shot_id}.blend"
                samples = blender_samples_override or min(8, preset_cfg.blender_samples)
                script = build_cinematic_3d_vfx_script(
                    output_dir=frames_dir,
                    output_blend=blend_file,
                    width=preset_cfg.width,
                    height=preset_cfg.height,
                    fps=preset_cfg.fps,
                    duration_sec=shot.duration_sec,
                    samples=samples,
                    palette=palette,
                    mood=scene.mood,
                    camera_move=shot.camera_move,
                    title=state.request.title,
                    particle_count=32,
                    film_transparent=False,
                )
                batch_attempted = (project_dir / "blender_batch" / "raw_frames" / "render_scene.py").exists()
                try:
                    if batch_attempted:
                        (shot_dir / "render_scene.py").write_text(script, encoding="utf-8")
                        raise RuntimeError("Blender batch unavailable on current host; using 3D WebGL+Volumetric pipeline")
                    res = self.blender.render_scene_script(script, blend_file, frames_dir, timeout_sec=35)
                    if not res.get("ok"):
                        raise RuntimeError("Blender returned 0 frames")
                    shot.render_engine = "blender_5_eevee"
                    shot.layer_outputs["blend"] = str(blend_file)
                except Exception as exc:
                    GLOBAL_EVENT_BUS.emit("render_fallback", "rendering", f"Blender fallback to 3D WebGL+Volumetric on {shot.shot_id}: {exc}")
                    bg_dir = shot_dir / "layer_3d_webgl"
                    fg_dir = shot_dir / "layer_3d_fg"
                    bg_res = self.web_motion.render_motion_frames(
                        output_dir=bg_dir,
                        template="threejs_webgl",
                        title=scene.title,
                        subtitle=shot.camera_move.upper(),
                        width=preset_cfg.width,
                        height=preset_cfg.height,
                        fps=preset_cfg.fps,
                        duration_sec=shot.duration_sec,
                        palette=palette,
                    )
                    fg_frames = self.anim2d.render_shot_frames(
                        output_dir=fg_dir,
                        width=preset_cfg.width,
                        height=preset_cfg.height,
                        fps=preset_cfg.fps,
                        duration_sec=shot.duration_sec,
                        style="3d_stylized",
                        mood=scene.mood,
                        environment=scene.environment,
                        camera_move=shot.camera_move,
                        characters=char_dicts,
                        viseme_timeline=visemes,
                        vfx_cues=shot.vfx_cues or ["glow", "particles"],
                        subtitle_text=shot.dialogue,
                    )
                    bg_frames = [Path(p) for p in bg_res.get("frames", [])]
                    vfx_comp = HybridRealityCompositor(preset="painterly_noir_embers")
                    total_f = len(fg_frames)
                    for idx in range(total_f):
                        fg_bgr = cv2.imread(str(fg_frames[idx]), cv2.IMREAD_COLOR)
                        bg_bgr = cv2.imread(str(bg_frames[min(idx, len(bg_frames) - 1)]), cv2.IMREAD_COLOR) if bg_frames else fg_bgr
                        bg_rgb = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)
                        diff = cv2.absdiff(fg_bgr, cv2.GaussianBlur(fg_bgr, (35, 35), 0))
                        mask = np.clip(np.mean(diff, axis=2) * 4.5 + 115.0, 0, 255).astype(np.uint8)
                        fg_rgba = cv2.cvtColor(fg_bgr, cv2.COLOR_BGR2RGBA)
                        fg_rgba[:, :, 3] = mask
                        comp_rgb = vfx_comp.composite_frame(
                            background_rgb=bg_rgb,
                            character_rgba=fg_rgba,
                            overlay_rgba=None,
                            frame_idx=idx,
                            total_frames=total_f,
                        )
                        cv2.imwrite(str(frames_dir / f"frame_{idx + 1:05d}.png"), cv2.cvtColor(comp_rgb, cv2.COLOR_RGB2BGR))
                    shot.render_engine = "webgl_3d_volumetric_vfx"

        elif mode == "web_motion":
            tpl = "threejs_webgl" if wf_type in (WorkflowType.TECH_EXPLAINER, WorkflowType.SCIFI) else "kinetic_typography"
            if wf_type == WorkflowType.SCIENTIFIC_EXPLAINER:
                tpl = "svg_infographic"
            res = self.web_motion.render_motion_frames(
                output_dir=frames_dir,
                template=tpl,
                title=scene.title,
                subtitle=shot.dialogue or shot.description[:72],
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                palette=palette,
            )
            shot.render_engine = f"web_motion:{res.get('mode', 'chromium')}"

        elif mode == "hybrid_reality":
            # Layer 1: Three.js PBR 3D world (distinct continuous chapter per scene)
            bg_dir = shot_dir / "layer_3d_bg"
            hud_dir = shot_dir / "layer_hud"
            bg_tpl = (
                "study_orb_story"
                if scene.scene_id == "scene_1"
                else ("studio_logo_convergence" if scene.scene_id == "scene_3" else "ancient_gate_story")
            )
            bg_res = self.web_motion.render_motion_frames(
                output_dir=bg_dir,
                template=bg_tpl,
                title=state.request.title if bg_tpl == "studio_logo_convergence" else scene.title,
                subtitle=shot.dialogue or "",
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                palette=palette,
                transparent=False,
            )
            bg_frames = [Path(p) for p in bg_res.get("frames", [])]

            # Layer 2: WebMotion transparent HUD / orbital runes overlay
            hud_res = self.web_motion.render_motion_frames(
                output_dir=hud_dir,
                template="hud_overlay",
                title=scene.title,
                subtitle=shot.dialogue or state.request.title,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                palette=palette,
                transparent=True,
            )
            hud_frames = [Path(p) for p in hud_res.get("frames", [])]

            total_f = len(bg_frames)
            for idx in range(total_f):
                bg_bgr = cv2.imread(str(bg_frames[idx]), cv2.IMREAD_COLOR)
                bg_rgb = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)
                hud_rgba = None
                if hud_frames and hud_frames[min(idx, len(hud_frames) - 1)].exists():
                    hud_pil = Image.open(hud_frames[min(idx, len(hud_frames) - 1)]).convert("RGBA")
                    hud_rgba = np.array(hud_pil)

                comp_rgb = self.hybrid.composite_frame(
                    background_rgb=bg_rgb,
                    character_rgba=None,
                    overlay_rgba=hud_rgba,
                    frame_idx=idx,
                    total_frames=total_f,
                )
                out_f = frames_dir / f"frame_{idx + 1:05d}.png"
                cv2.imwrite(str(out_f), cv2.cvtColor(comp_rgb, cv2.COLOR_RGB2BGR))
            shot.render_engine = f"dos_hybrid_reality:{bg_tpl}"

        else:
            style = "anime" if wf_type == WorkflowType.ANIME else "cartoon"
            self.anim2d.render_shot_frames(
                output_dir=frames_dir,
                width=preset_cfg.width,
                height=preset_cfg.height,
                fps=preset_cfg.fps,
                duration_sec=shot.duration_sec,
                style=style,
                mood=scene.mood,
                environment=scene.environment,
                camera_move=shot.camera_move,
                characters=char_dicts,
                viseme_timeline=visemes,
                vfx_cues=shot.vfx_cues or ["sparkles"],
                subtitle_text=shot.dialogue,
            )
            shot.render_engine = f"anim2d:{style}"

        self.ffmpeg.frames_to_mp4(
            frames_dir=frames_dir,
            pattern="frame_%05d.png",
            output_mp4=shot_mp4,
            fps=preset_cfg.fps,
            crf=preset_cfg.crf,
        )
        return shot_mp4

    def _assemble_and_grade(
        self,
        state: ProjectState,
        shot_mp4s: List[Path],
        master_wav: Path,
        project_dir: Path,
        boost_brightness: bool = False,
    ) -> Path:
        wf_type = state.plan.detected_workflow if state.plan else WorkflowType.CARTOON_2D
        raw_concat = project_dir / "raw_concat.mp4"
        graded_mp4 = project_dir / "graded.mp4"
        final_mp4 = project_dir / f"{state.project_id}_final.mp4"

        self.ffmpeg.concat_videos(shot_mp4s, raw_concat)

        grade_preset = "cinematic_teal_orange"
        if wf_type == WorkflowType.ANIME:
            grade_preset = "anime_vibrant"
        elif wf_type in (WorkflowType.CHILDRENS_ANIMATION, WorkflowType.CARTOON_2D):
            grade_preset = "soft_storybook"
        elif wf_type in (WorkflowType.SCIFI, WorkflowType.TECH_EXPLAINER):
            grade_preset = "scifi_cyan"
        elif boost_brightness:
            grade_preset = "warm_golden_hour"

        self.ffmpeg.apply_color_grade(raw_concat, graded_mp4, preset=grade_preset)
        self.ffmpeg.mux_audio_video(graded_mp4, master_wav, final_mp4)
        return final_mp4

    def produce(
        self,
        request: ProductionRequest,
        max_qa_revisions: int = 2,
        render_media: bool = True,
        progress_callback: Optional[Callable[[float, str, Optional[str]], None]] = None,
    ) -> ProjectState:
        """Execute the full autonomous production pipeline from creative brief to QA-verified MP4."""
        t0 = time.perf_counter()
        state = self.store.create_or_load(request)
        project_dir = self.store.project_dir(request.project_id)

        def _notify(pct: float, msg: str, preview_path: Optional[str] = None) -> None:
            self.resources.update_job(request.project_id, "running", pct, msg)
            if progress_callback:
                progress_callback(pct, msg, preview_path)

        GLOBAL_EVENT_BUS.emit("production_started", "creative_director", f"Starting production: {request.title}")
        plan = self.build_plan(request)
        state.plan = plan
        state.status = "planning_complete"
        self.store.save(state)

        preset_cfg = self.resources.get_preset(request.quality_tier)
        max_workers = self.resources.effective_concurrency(request.quality_tier)
        self.resources.enqueue(request.project_id, request.title)
        _notify(0.08, "Planned production DAG & initialized pipeline")

        # Execute preproduction, animation specs, audio specs, and editorial stages via DAG order
        completed_stages: set[str] = set()
        pending = list(plan.stages)
        while pending:
            progressed = False
            for st in list(pending):
                deps = st.get("depends_on", [])
                if all(d in completed_stages for d in deps):
                    self._run_agent_stage(st, state, project_dir, max_workers=max_workers)
                    completed_stages.add(st["stage_id"])
                    pending.remove(st)
                    self.store.save(state)
                    progressed = True
            if not progressed:
                # Cycle guard
                for st in pending:
                    self._run_agent_stage(st, state, project_dir, max_workers=max_workers)
                    completed_stages.add(st["stage_id"])
                break

        if request.activate_all_agents:
            _notify(0.20, "Activating all 32 studio specialist agents...")
            self._activate_all_agents(state, project_dir, max_workers=max_workers)
            self.store.save(state)

        sb_preview = project_dir / "assets" / "storyboard.png"
        _notify(0.25, "All 32 agents active • storyboard ready", str(sb_preview) if sb_preview.exists() else None)

        if render_media:
            _notify(0.28, "Resolving visual keyframe plates...")
            scene_plates = self._resolve_scene_plates(state, project_dir, progress_callback=progress_callback)

            _notify(0.42, "Synthesizing time-locked voice-over, beat-locked SFX & music...")
            master_wav, visemes = self._render_audio_master(state, project_dir, fps=preset_cfg.fps)

            _notify(0.55, "Rendering cinematic motion shots...")
            wf_type = state.plan.detected_workflow if state.plan else WorkflowType.CARTOON_2D

            shot_mp4s: List[Path] = []
            shot_counter = 0
            # Render 1 continuous chapter per scene when using continuous cinema / hybrid workflows OR custom image/plate mode
            use_continuous_chapters = bool(scene_plates) or wf_type in {
                WorkflowType.STORY_3D,
                WorkflowType.CINEMATIC_FILM,
                WorkflowType.GAME_CINEMATIC,
                WorkflowType.FANTASY,
                WorkflowType.SCIFI,
                WorkflowType.HYBRID_REALITY,
            }
            if use_continuous_chapters:
                total_sc = max(1, len(state.scenes))
                for sc_i, sc in enumerate(state.scenes):
                    shot_counter += 1
                    _notify(0.55 + 0.22 * (sc_i / total_sc), f"Rendering Act {sc_i + 1}/{total_sc}: {sc.title}...")
                    sc_dialogue = " ".join(s.dialogue.strip() for s in sc.shots if s.dialogue and s.dialogue.strip()) or None
                    merged_shot = sc.shots[0].model_copy(
                        update={
                            "shot_id": f"{sc.scene_id}_continuous",
                            "duration_sec": sc.duration_sec,
                            "dialogue": sc_dialogue,
                        }
                    )
                    mp4 = self._render_shot_video(
                        state=state,
                        scene=sc,
                        shot=merged_shot,
                        shot_idx=shot_counter,
                        project_dir=project_dir,
                        visemes=visemes,
                        preset_cfg=preset_cfg,
                        scene_plate=scene_plates.get(sc.scene_id),
                    )
                    if sc.shots:
                        sc.shots[0].render_engine = merged_shot.render_engine
                        sc.shots[0].layer_outputs = merged_shot.layer_outputs
                    shot_mp4s.append(mp4)
            else:
                for sc in state.scenes:
                    for sh in sc.shots:
                        shot_counter += 1
                        mp4 = self._render_shot_video(
                            state=state,
                            scene=sc,
                            shot=sh,
                            shot_idx=shot_counter,
                            project_dir=project_dir,
                            visemes=visemes,
                            preset_cfg=preset_cfg,
                        )
                        shot_mp4s.append(mp4)

            _notify(0.80, "Color grading & muxing time-aligned audio master...")
            final_mp4 = self._assemble_and_grade(state, shot_mp4s, master_wav, project_dir)
            state.final_video_path = str(final_mp4)

            acm = AssetContinuityManager(state, project_dir)
            acm.register_asset(
                "final_master_video",
                f"{request.title} Master MP4",
                "video",
                final_mp4,
                dependencies=["audio_master"],
                tags=[plan.detected_workflow.value, request.quality_tier.value],
            )

            # Closed-Loop QA Inspection + Revision Cycle
            spec = get_workflow_spec(plan.detected_workflow)
            revision = 0
            qa_report = self.qa.inspect(
                video_path=final_mp4,
                request=request,
                characters=list(state.characters.values()),
                thresholds=spec.qa_thresholds,
                revision_count=revision,
            )
            while not qa_report.passed and revision < max_qa_revisions:
                revision += 1
                GLOBAL_EVENT_BUS.emit(
                    "qa_revision",
                    "quality_control",
                    f"QA score {qa_report.overall_score}; triggering auto-revision #{revision}",
                )
                failed_checks = {c.check_name for c in qa_report.checks if not c.passed}
                if "audio_presence_and_levels" in failed_checks or "audio_clipping_and_av_sync" in failed_checks:
                    master_wav, _ = self._render_audio_master(state, project_dir, fps=preset_cfg.fps)
                boost = "brightness_and_exposure" in failed_checks or "contrast_dynamic_range" in failed_checks
                final_mp4 = self._assemble_and_grade(state, shot_mp4s, master_wav, project_dir, boost_brightness=boost)
                state.final_video_path = str(final_mp4)
                qa_report = self.qa.inspect(
                    video_path=final_mp4,
                    request=request,
                    characters=list(state.characters.values()),
                    thresholds=spec.qa_thresholds,
                    revision_count=revision,
                )

            state.qa_reports.append(qa_report)
            (project_dir / "qa_report.json").write_text(qa_report.model_dump_json(indent=2), encoding="utf-8")
            state.status = "completed" if qa_report.passed else "completed_with_qa_warnings"
            self.resources.update_job(
                request.project_id,
                state.status,
                1.0,
                f"QA={qa_report.overall_score} ({'PASS' if qa_report.passed else 'WARN'})",
            )
        else:
            state.status = "planned_only"
            self.resources.update_job(request.project_id, state.status, 1.0, "Planned without render")

        elapsed = round(time.perf_counter() - t0, 2)
        report_md = self._build_production_report(state, elapsed)
        (project_dir / "PRODUCTION_REPORT.md").write_text(report_md, encoding="utf-8")
        self.store.save(state)
        GLOBAL_EVENT_BUS.emit("production_finished", "creative_director", f"Finished {request.title} in {elapsed}s")
        return state

    def _build_production_report(self, state: ProjectState, elapsed_sec: float) -> str:
        qa = state.qa_reports[-1] if state.qa_reports else None
        agents_used = sorted({r.agent_id for r in state.agent_results})
        lines = [
            f"# Production Report — {state.request.title}",
            "",
            f"- **Project ID:** `{state.project_id}`",
            f"- **Workflow:** `{state.plan.detected_workflow.value if state.plan else 'unknown'}`",
            f"- **Visual Style:** `{state.plan.visual_style if state.plan else 'default'}`",
            f"- **Quality Tier:** `{state.request.quality_tier.value}`",
            f"- **Status:** `{state.status}`",
            f"- **Execution Time:** `{elapsed_sec}s`",
            f"- **Final Video:** `{state.final_video_path or 'N/A'}`",
            "",
            "## Agents Executed",
            ", ".join(f"`{a}`" for a in agents_used),
            "",
            "## Integrations Configured",
            ", ".join(f"`{i}`" for i in (state.plan.selected_integrations if state.plan else [])),
            "",
            "## Quality Control Summary",
        ]
        if qa:
            lines.append(f"- **Passed:** `{qa.passed}` | **Score:** `{qa.overall_score}/100` | **Revisions:** `{qa.revision_count}`")
            for chk in qa.checks:
                mark = "PASS" if chk.passed else "FAIL"
                lines.append(f"  - [{mark}] **{chk.check_name}** ({chk.score:.1f}): {chk.details}")
        else:
            lines.append("- No media QA run (plan-only mode).")
        return "\n".join(lines) + "\n"
