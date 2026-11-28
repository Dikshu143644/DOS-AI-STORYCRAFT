"""Post-production and audio specialist agents for DOS AI STORYCRAFT (8 agents)."""

from __future__ import annotations

from typing import Any, Dict, List

from PIL import Image, ImageDraw, ImageFont

from dos_storycraft.agents._shared import (
    build_result,
    detect_workflow,
    ensure_characters_populated,
    ensure_output_dirs,
    get_quality_preset,
    iter_shots,
    register_existing_artifact,
    write_json_artifact,
    write_text_artifact,
)
from dos_storycraft.core.contracts import AgentDefinition, BaseAgent, ExecutionContext
from dos_storycraft.core.models import AgentResult, WorkflowType
from dos_storycraft.resources.manager import ResourceManager


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hrs, rem = divmod(ms, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, millis = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def _fmt_edl_tc(sec: float, fps: int) -> str:
    total_frames = int(round(max(0.0, sec) * fps))
    ff = total_frames % fps
    total_s = total_frames // fps
    ss = total_s % 60
    mm = (total_s // 60) % 60
    hh = total_s // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


class SoundDesignAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="sound_design",
        name="DOS Sound Design Agent",
        department="post_audio",
        description="Builds timecoded foley, ambience, and SFX mix sheets mastered to -14.0 LUFS / -1.0 dBTP.",
        skills=["foley-spotting", "loudness-mastering", "sfx-layering"],
        integrations=["ffmpeg", "audio"],
        inputs=["ProjectState.scenes"],
        outputs=["sound_mix_sheet.json"],
        memory_strategy="audio_cue_timeline",
        quality_gates=["target_lufs_minus_14", "true_peak_safe"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        cues: List[Dict[str, Any]] = []
        cursor = 0.0
        for sh in shots:
            sfx_list = sh.sfx_cues or ["room_tone"]
            for j, cue_name in enumerate(sfx_list):
                cues.append(
                    {
                        "shot_id": sh.shot_id,
                        "cue": cue_name,
                        "start_sec": round(cursor + j * 0.25, 2),
                        "duration_sec": round(min(sh.duration_sec, 1.8 if "whoosh" in cue_name or "chime" in cue_name else sh.duration_sec), 2),
                        "gain_db": -16.0 if "ambience" in cue_name or "bed" in cue_name else -9.0,
                        "pan": 0.0 if j == 0 else (-0.25 if j % 2 else 0.25),
                    }
                )
            cursor += sh.duration_sec
        payload = {
            "target_lufs": -14.0,
            "true_peak_dbtp": -1.0,
            "total_duration_sec": round(cursor, 2),
            "cues": cues,
        }
        out_path = write_json_artifact(
            ctx,
            asset_id="sound_mix_sheet",
            name="Sound Design Mix Sheet",
            asset_type="sfx",
            rel_path="sound_mix_sheet.json",
            payload=payload,
            tags=["post_audio", "sound_design"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Spotted {len(cues)} SFX/foley cues across {payload['total_duration_sec']}s (-14 LUFS target).",
            outputs={"cue_count": len(cues), "mix_sheet_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class VoiceDialogueAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="voice_dialogue",
        name="DOS Voice and Dialogue Agent",
        department="post_audio",
        description="Maps shot dialogue lines to CharacterBible Edge-TTS voice profiles and exports timed dialogue scripts and .srt subtitles.",
        skills=["dialogue-directing", "edge-tts-mapping", "subtitle-timing"],
        integrations=["edge_tts", "ffmpeg"],
        inputs=["ProjectState.scenes", "ProjectState.characters"],
        outputs=["dialogue_script.json", "assets/subtitles.srt"],
        memory_strategy="dialogue_cue_ledger",
        quality_gates=["every_dialogue_has_voice", "srt_timecodes_monotonic"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        chars = ensure_characters_populated(ctx)
        default_voice = next(iter(chars.values())).voice_profile
        entries: List[Dict[str, Any]] = []
        srt_blocks: List[str] = []
        cursor = 0.0
        sub_idx = 1
        for sh in shots:
            if sh.dialogue:
                speaker = chars.get(sh.speaker_id or "")
                voice = speaker.voice_profile if speaker else default_voice
                word_count = max(1, len(sh.dialogue.split()))
                est_dur = round(min(sh.duration_sec - 0.1, max(0.8, word_count * 0.42)), 2)
                start_s = round(cursor + 0.05, 2)
                end_s = round(start_s + est_dur, 2)
                entries.append(
                    {
                        "shot_id": sh.shot_id,
                        "speaker_id": sh.speaker_id or next(iter(chars.keys())),
                        "voice_profile": voice,
                        "text": sh.dialogue,
                        "start_sec": start_s,
                        "end_sec": end_s,
                        "rate": "+0%",
                        "pitch": "+0Hz",
                    }
                )
                srt_blocks.append(f"{sub_idx}\n{_fmt_srt_time(start_s)} --> {_fmt_srt_time(end_s)}\n{sh.dialogue}\n")
                sub_idx += 1
            cursor += sh.duration_sec

        json_path = write_json_artifact(
            ctx,
            asset_id="dialogue_script",
            name="Voice & Dialogue Script",
            asset_type="sfx",
            rel_path="dialogue_script.json",
            payload={"lines": entries},
            tags=["post_audio", "dialogue"],
        )
        srt_path = write_text_artifact(
            ctx,
            asset_id="subtitles_srt",
            name="Timed Subtitles SRT",
            asset_type="script",
            rel_path="assets/subtitles.srt",
            content="\n".join(srt_blocks) if srt_blocks else "1\n00:00:00,000 --> 00:00:02,000\n...\n",
            fmt="srt",
            tags=["post_audio", "subtitles"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Prepared {len(entries)} Edge-TTS dialogue lines and exported timed SRT subtitles.",
            outputs={"line_count": len(entries), "srt_path": str(srt_path)},
            produced_assets=[str(json_path), str(srt_path)],
        )


class LipSyncAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="lip_sync",
        name="DOS Lip Sync Agent",
        department="post_audio",
        description="Converts dialogue text into frame-accurate Preston Blair phoneme/viseme cue timelines aligned to project FPS.",
        skills=["viseme-mapping", "phoneme-timing"],
        integrations=["edge_tts", "animation"],
        inputs=["ProjectState.scenes"],
        outputs=["viseme_cues.json"],
        memory_strategy="viseme_timeline",
        quality_gates=["visemes_within_shot_bounds"],
    )

    _CHAR_TO_VISEME = {
        "a": "A", "i": "A", "e": "E", "o": "O", "u": "U",
        "b": "B", "m": "B", "p": "B", "f": "F", "v": "F",
        "l": "L", "t": "D", "d": "D", "s": "C", "z": "C",
    }

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        tracks: List[Dict[str, Any]] = []
        for sh in shots:
            if not sh.dialogue:
                continue
            letters = [ch for ch in sh.dialogue.lower() if ch.isalpha()]
            total_frames = max(4, int(round(sh.duration_sec * preset.fps)))
            step = max(1, total_frames // max(1, min(len(letters), total_frames)))
            cues = []
            for idx, frame in enumerate(range(0, total_frames, step)):
                ch = letters[idx % len(letters)] if letters else "x"
                cues.append({"frame": frame, "viseme": self._CHAR_TO_VISEME.get(ch, "C")})
            cues.append({"frame": total_frames - 1, "viseme": "X"})
            sh.layer_outputs["viseme_track"] = f"{len(cues)}_cues"
            tracks.append({"shot_id": sh.shot_id, "fps": preset.fps, "cues": cues})

        out_path = write_json_artifact(
            ctx,
            asset_id="viseme_cues",
            name="Lip Sync Viseme Cues",
            asset_type="pose",
            rel_path="viseme_cues.json",
            payload={"fps": preset.fps, "tracks": tracks},
            tags=["post_audio", "lip_sync"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Generated Preston Blair viseme cue sheets for {len(tracks)} speaking shots at {preset.fps} fps.",
            outputs={"speaking_shot_count": len(tracks), "viseme_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class MusicScoringAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="music_scoring",
        name="DOS Music Scoring Agent",
        department="post_audio",
        description="Creates an adaptive musical score plan (key, BPM, act energy curve, stem layers, and dialogue auto-ducking keyframes).",
        skills=["adaptive-scoring", "beat-mapping", "audio-ducking"],
        integrations=["ffmpeg", "audio"],
        inputs=["ProjectState.scenes", "ProductionRequest"],
        outputs=["music_score_plan.json"],
        memory_strategy="musical_cue_sheet",
        quality_gates=["bpm_matches_workflow", "ducking_under_dialogue"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        wf = ctx.state.plan.detected_workflow if ctx.state.plan else detect_workflow(ctx)
        bpm = 128 if wf in {WorkflowType.MUSIC_SYNC, WorkflowType.ANIME, WorkflowType.SCIFI} else 96
        cursor = 0.0
        sections: List[Dict[str, Any]] = []
        duck_windows: List[Dict[str, Any]] = []
        for idx, sh in enumerate(shots):
            sections.append(
                {
                    "shot_id": sh.shot_id,
                    "start_sec": round(cursor, 2),
                    "duration_sec": sh.duration_sec,
                    "energy": round(min(1.0, 0.45 + idx * 0.1), 2),
                    "active_stems": ["warm_pad", "pulse_bass", "percussion"] if idx > 0 else ["warm_pad"],
                }
            )
            if sh.dialogue:
                duck_windows.append({"start_sec": round(cursor, 2), "end_sec": round(cursor + sh.duration_sec, 2), "duck_db": -8.0})
            cursor += sh.duration_sec

        payload = {
            "key_signature": "D_minor" if wf == WorkflowType.SCIFI else "C_major",
            "bpm": bpm,
            "base_gain_db": -18.0,
            "sections": sections,
            "dialogue_ducking_windows": duck_windows,
        }
        out_path = write_json_artifact(
            ctx,
            asset_id="music_score_plan",
            name="Music Score Plan",
            asset_type="music",
            rel_path="music_score_plan.json",
            payload=payload,
            tags=["post_audio", "music"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Composed adaptive {bpm} BPM score map with {len(duck_windows)} dialogue ducking windows.",
            outputs={"bpm": bpm, "duck_count": len(duck_windows), "score_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class VideoEditingAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="video_editing",
        name="DOS Video Editing Agent",
        department="post_audio",
        description="Assembles frame-accurate timeline EDLs (JSON + CMX 3600 .edl) with transitions and J/L-cut audio overlaps.",
        skills=["non-linear-editing", "edl-assembly", "pacing-cuts"],
        integrations=["ffmpeg"],
        inputs=["ProjectState.scenes"],
        outputs=["timeline_edl.json", "assets/timeline.edl"],
        memory_strategy="timeline_edit_state",
        quality_gates=["timeline_contiguous", "edl_cmx3600_valid"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        cuts: List[Dict[str, Any]] = []
        edl_lines = [f"TITLE: {ctx.state.request.title}", "FCM: NON-DROP FRAME", ""]
        cursor = 0.0
        for idx, sh in enumerate(shots):
            out_sec = round(cursor + sh.duration_sec, 3)
            trans = "D" if idx > 0 and idx % 2 == 0 else "C"
            cuts.append(
                {
                    "event": idx + 1,
                    "shot_id": sh.shot_id,
                    "in_sec": round(cursor, 3),
                    "out_sec": out_sec,
                    "transition": "cross_dissolve_8f" if trans == "D" else "cut",
                    "audio_j_cut_sec": 0.15 if idx > 0 else 0.0,
                }
            )
            edl_lines.append(
                f"{idx + 1:03d}  AX       V     {trans}        00:00:00:00 {_fmt_edl_tc(sh.duration_sec, preset.fps)} {_fmt_edl_tc(cursor, preset.fps)} {_fmt_edl_tc(out_sec, preset.fps)}"
            )
            edl_lines.append(f"* FROM CLIP NAME: {sh.shot_id}.mp4")
            cursor = out_sec

        json_path = write_json_artifact(
            ctx,
            asset_id="timeline_edl",
            name="Timeline EDL JSON",
            asset_type="project",
            rel_path="timeline_edl.json",
            payload={"fps": preset.fps, "total_duration_sec": round(cursor, 2), "cuts": cuts},
            tags=["post_audio", "editing"],
        )
        edl_path = write_text_artifact(
            ctx,
            asset_id="timeline_edl_cmx",
            name="CMX 3600 Timeline EDL",
            asset_type="project",
            rel_path="assets/timeline.edl",
            content="\n".join(edl_lines) + "\n",
            fmt="edl",
            tags=["post_audio", "editing", "edl"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Edited {len(cuts)}-cut timeline ({round(cursor, 2)}s @ {preset.fps}fps) with CMX 3600 EDL.",
            outputs={"cut_count": len(cuts), "total_duration_sec": round(cursor, 2), "edl_path": str(edl_path)},
            produced_assets=[str(json_path), str(edl_path)],
        )


class CompositingAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="compositing",
        name="DOS Compositing Agent",
        department="post_audio",
        description="Builds multi-layer node compositing DAGs and FFmpeg filtergraph strings combining plates, characters, VFX, and overlays.",
        skills=["node-compositing", "ffmpeg-filtergraph", "alpha-blending"],
        integrations=["ffmpeg", "natron"],
        inputs=["ProjectState.scenes"],
        outputs=["compositing_graph.json"],
        memory_strategy="composite_dag",
        quality_gates=["layer_order_valid", "filtergraph_compiled"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        shots = iter_shots(ctx)
        graphs: List[Dict[str, Any]] = []
        for sh in shots:
            layers = [
                {"order": 1, "layer": "background_plate", "blend": "normal", "opacity": 1.0},
                {"order": 2, "layer": "volumetric_mist", "blend": "screen", "opacity": 0.35},
                {"order": 3, "layer": "character_pass", "blend": "over", "opacity": 1.0},
                {"order": 4, "layer": "vfx_particles", "blend": "add", "opacity": 0.85},
                {"order": 5, "layer": "motion_graphics_hud", "blend": "over", "opacity": 1.0},
            ]
            sh.layer_outputs["composite_graph"] = "5_layer_over_add"
            graphs.append(
                {
                    "shot_id": sh.shot_id,
                    "layers": layers,
                    "ffmpeg_filter": "overlay=0:0:shortest=1,vignette=PI/5",
                }
            )
        out_path = write_json_artifact(
            ctx,
            asset_id="compositing_graph",
            name="Compositing Node Graph",
            asset_type="project",
            rel_path="compositing_graph.json",
            payload={"shots": graphs},
            tags=["post_audio", "compositing"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Compiled 5-layer compositing graphs across {len(graphs)} shots.",
            outputs={"shot_count": len(graphs), "graph_path": str(out_path)},
            produced_assets=[str(out_path)],
        )


class ColorGradingAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="color_grading",
        name="DOS Color Grading Agent",
        department="post_audio",
        description="Derives color grading lift/gamma/gain curves and exports a valid .cube 3D LUT file matching the project visual style.",
        skills=["color-grading", "3d-lut-generation", "filmic-tone-map"],
        integrations=["ffmpeg", "opencv"],
        inputs=["ProductionRequest", "ProjectState.scenes"],
        outputs=["color_grade_spec.json", "assets/studio_look.cube"],
        memory_strategy="look_lut_spec",
        quality_gates=["cube_lut_valid", "rec709_safe"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        wf = ctx.state.plan.detected_workflow if ctx.state.plan else detect_workflow(ctx)
        is_cool = wf in {WorkflowType.SCIFI, WorkflowType.TECH_EXPLAINER, WorkflowType.HYBRID_REALITY}
        spec = {
            "color_space": "Rec.709",
            "look_name": "neon_cyan_amber" if is_cool else "warm_filmic_vibrance",
            "lift_rgb": [0.98, 0.99, 1.02] if is_cool else [1.01, 1.00, 0.98],
            "gamma_rgb": [1.0, 1.0, 1.0],
            "gain_rgb": [0.99, 1.01, 1.04] if is_cool else [1.04, 1.01, 0.96],
            "contrast": 1.08,
            "saturation": 1.12 if wf in {WorkflowType.CARTOON_2D, WorkflowType.ANIME} else 1.04,
        }
        # Valid minimal 2x2x2 3D LUT (.cube)
        cube_lines = [
            f'TITLE "{spec["look_name"]}"',
            "LUT_3D_SIZE 2",
            "DOMAIN_MIN 0.0 0.0 0.0",
            "DOMAIN_MAX 1.0 1.0 1.0",
        ]
        gain = spec["gain_rgb"]
        for b in (0.0, 1.0):
            for g in (0.0, 1.0):
                for r in (0.0, 1.0):
                    rr = min(1.0, round(r * gain[0], 4))
                    gg = min(1.0, round(g * gain[1], 4))
                    bb = min(1.0, round(b * gain[2], 4))
                    cube_lines.append(f"{rr:.4f} {gg:.4f} {bb:.4f}")

        json_path = write_json_artifact(
            ctx,
            asset_id="color_grade_spec",
            name="Color Grading Spec",
            asset_type="lighting",
            rel_path="color_grade_spec.json",
            payload=spec,
            tags=["post_audio", "color_grading"],
        )
        cube_path = write_text_artifact(
            ctx,
            asset_id="studio_look_cube",
            name="Studio Look 3D LUT",
            asset_type="lighting",
            rel_path="assets/studio_look.cube",
            content="\n".join(cube_lines) + "\n",
            fmt="cube",
            tags=["post_audio", "color_grading", "lut"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Generated {spec['look_name']} Rec.709 color grade and 3D .cube LUT.",
            outputs={"look_name": spec["look_name"], "cube_path": str(cube_path)},
            produced_assets=[str(json_path), str(cube_path)],
        )


class RenderingAgent(BaseAgent):
    definition = AgentDefinition(
        agent_id="rendering",
        name="DOS Rendering Agent",
        department="post_audio",
        description="Generates hardware-throttled render manifests (FFmpeg H.264/CRF + Blender Eevee caps) and renders a preview slate PNG.",
        skills=["ffmpeg-encoding", "blender-render-queue", "hardware-throttling"],
        integrations=["ffmpeg", "blender", "pillow", "resource-manager"],
        inputs=["ProjectState.scenes", "ProductionRequest"],
        outputs=["render_manifest.json", "assets/render_preview_frame.png"],
        memory_strategy="render_job_queue",
        quality_gates=["crf_within_preset", "concurrency_within_ram_cap", "preview_frame_rendered"],
    )

    def run(self, ctx: ExecutionContext) -> AgentResult:
        _, assets_dir = ensure_output_dirs(ctx)
        shots = iter_shots(ctx)
        preset = get_quality_preset(ctx)
        rm = ResourceManager(ctx.workspace_dir)
        concurrency = rm.effective_concurrency(preset.tier)

        jobs = []
        for sh in shots:
            rm.enqueue(sh.shot_id, f"Render {sh.shot_id}")
            rm.update_job(sh.shot_id, "planned", 1.0, f"{preset.width}x{preset.height}@{preset.fps}fps")
            jobs.append(
                {
                    "shot_id": sh.shot_id,
                    "engine": sh.render_engine,
                    "width": preset.width,
                    "height": preset.height,
                    "fps": preset.fps,
                    "blender_samples": preset.blender_samples,
                    "ffmpeg_args": [
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", str(preset.crf), "-preset", "veryfast",
                    ],
                }
            )

        # Render deterministic preview frame PNG at a light thumbnail scale
        pw, ph = min(preset.width, 640), min(preset.height, 360)
        img = Image.new("RGB", (pw, ph), (15, 23, 42))
        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default()
        draw.rectangle([16, 16, pw - 16, ph - 16], outline=(56, 189, 248), width=2)
        draw.text((32, 36), f"DOS RENDER PREVIEW — {ctx.state.request.title}", fill=(248, 250, 252), font=font)
        draw.text((32, 60), f"Tier: {preset.tier.value} | {preset.width}x{preset.height} @ {preset.fps}fps | CRF {preset.crf}", fill=(148, 163, 184), font=font)
        draw.text((32, 84), f"Shots: {len(jobs)} | Max Concurrent Workers: {concurrency}", fill=(52, 211, 153), font=font)
        preview_path = assets_dir / "render_preview_frame.png"
        img.save(preview_path, format="PNG")
        register_existing_artifact(
            ctx,
            asset_id="render_preview_frame",
            name="Render Preview Frame PNG",
            asset_type="video",
            path=preview_path,
            fmt="png",
            tags=["post_audio", "render", "preview"],
        )

        manifest_path = write_json_artifact(
            ctx,
            asset_id="render_manifest",
            name="Render Queue Manifest",
            asset_type="project",
            rel_path="render_manifest.json",
            payload={
                "quality_tier": preset.tier.value,
                "effective_concurrency": concurrency,
                "jobs": jobs,
            },
            tags=["post_audio", "render"],
        )
        return build_result(
            self.agent_id,
            ctx,
            f"Prepared {len(jobs)} throttled render jobs (concurrency={concurrency}, tier={preset.tier.value}) and preview PNG.",
            outputs={"job_count": len(jobs), "concurrency": concurrency, "preview_png": str(preview_path)},
            produced_assets=[str(manifest_path), str(preview_path)],
        )
