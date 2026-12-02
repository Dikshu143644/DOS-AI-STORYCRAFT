"""DOS Studio OS Production Dashboard (FastAPI backend)."""

from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from dos_storycraft.core import GLOBAL_EVENT_BUS, ProductionRequest, ProjectStateStore, QualityTier, WorkflowType
from dos_storycraft.integrations.image_gen_adapter import STYLE_PRESETS, ImageGenerationAdapter
from dos_storycraft.resources import ResourceManager


class ProducePayload(BaseModel):
    project_id: str | None = None
    title: str
    brief: str
    workflow: str | None = None
    target_duration_sec: float = 12.0
    quality_tier: str = "preview"
    visual_style: str | None = None
    activate_all_agents: bool = True
    source_image_path: str | None = None


class ImageGenPayload(BaseModel):
    prompt: str
    style: str = "cinematic_film"
    aspect_ratio: str = "16:9"
    seed: int | None = None


def create_app(workspace_dir: Path | str = ".") -> FastAPI:
    ws = Path(workspace_dir).resolve()
    projects_dir = ws / "projects"
    demos_dir = ws / "demos"
    generated_dir = projects_dir / "generated_images"
    static_dir = Path(__file__).parent / "static"

    app = FastAPI(title="DOS AI STORYCRAFT — Studio OS", version="0.5.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = ProjectStateStore(projects_dir)
    resources = ResourceManager(ws)
    image_gen = ImageGenerationAdapter(ws)
    jobs: Dict[str, Dict[str, Any]] = {}
    agent_state: Dict[str, Any] = {"all_active": True}

    projects_dir.mkdir(parents=True, exist_ok=True)
    demos_dir.mkdir(parents=True, exist_ok=True)
    generated_dir.mkdir(parents=True, exist_ok=True)

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    three_vendor = ws / "integrations" / "_web_runtime" / "node_modules" / "three"
    if three_vendor.exists():
        app.mount("/vendor/three", StaticFiles(directory=str(three_vendor)), name="vendor-three")
    app.mount("/demos-media", StaticFiles(directory=str(demos_dir)), name="demos-media")
    app.mount("/projects-media", StaticFiles(directory=str(projects_dir)), name="projects-media")
    app.mount("/generated-images", StaticFiles(directory=str(generated_dir)), name="generated-images")

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        idx = static_dir / "index.html"
        if not idx.exists():
            return HTMLResponse("<h1>DOS Studio OS UI not found</h1>", status_code=404)
        return HTMLResponse(idx.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "studio": "DOS AI STORYCRAFT", "version": "0.7.0"}

    @app.get("/api/wallpapers")
    def list_wallpapers() -> Dict[str, Any]:
        wp_dir = static_dir / "assets" / "wallpapers"
        items = [f"/static/assets/wallpapers/{p.name}" for p in sorted(wp_dir.glob("wp_*.jpg"))] if wp_dir.exists() else []
        if not items and (static_dir / "assets" / "studio_wallpaper.jpg").exists():
            items = ["/static/assets/studio_wallpaper.jpg"]
        return {"count": len(items), "wallpapers": items}

    @app.get("/api/profile-socials")
    def get_profile_socials() -> Dict[str, Any]:
        return {
            "name": "Omkar Supe",
            "handle": "Dikshu143644",
            "brand": "DOS — Designing Original Solutions",
            "avatar_url": "https://avatars.githubusercontent.com/u/134656717?v=4",
            "socials": [
                {"platform": "GitHub", "label": "@Dikshu143644", "url": "https://github.com/Dikshu143644"},
                {"platform": "LinkedIn", "label": "Omkar Supe", "url": "https://www.linkedin.com/in/omkar-supe-14u644/"},
                {"platform": "Instagram", "label": "@_omkar_d_supe_", "url": "https://www.instagram.com/_omkar_d_supe_/"},
                {"platform": "Pinterest", "label": "omkardsupe143644", "url": "https://in.pinterest.com/omkardsupe143644/"},
                {"platform": "Email", "label": "omkardsupe143644@gmail.com", "url": "mailto:omkardsupe143644@gmail.com"},
            ],
        }

    def _project_media_urls(project_id: str, final_video_path: Optional[str]) -> Dict[str, Optional[str]]:
        video_url: Optional[str] = None
        if final_video_path and Path(final_video_path).exists():
            try:
                rel = Path(final_video_path).resolve().relative_to(projects_dir.resolve()).as_posix()
                video_url = f"/projects-media/{rel}"
            except Exception:
                video_url = None
        sb_file = store.project_dir(project_id) / "assets" / "storyboard.png"
        return {
            "video_url": video_url,
            "storyboard_url": f"/projects-media/{project_id}/assets/storyboard.png" if sb_file.exists() else None,
        }

    @app.get("/api/resources")
    def get_resources() -> Dict[str, Any]:
        return resources.snapshot()

    @app.get("/api/agents")
    def list_agents() -> Dict[str, Any]:
        from dos_storycraft.agents import AgentRegistry

        reg = AgentRegistry()
        defs = [{**d.model_dump(), "active": bool(agent_state["all_active"])} for d in reg.list_definitions()]
        return {
            "count": len(defs),
            "active_count": len(defs) if agent_state["all_active"] else 0,
            "all_active": bool(agent_state["all_active"]),
            "agents": defs,
        }

    @app.post("/api/agents/activate-all")
    def activate_all_agents() -> Dict[str, Any]:
        from dos_storycraft.agents import AgentRegistry

        reg = AgentRegistry()
        ids = reg.list_ids()
        agent_state["all_active"] = True
        GLOBAL_EVENT_BUS.emit("agents_activated", "creative_director", f"All {len(ids)}/{len(ids)} specialist agents activated in studio.")
        return {"count": len(ids), "active_count": len(ids), "all_active": True, "agent_ids": ids}

    @app.post("/api/agents/{agent_id}/run")
    async def run_single_agent(agent_id: str) -> Dict[str, Any]:
        from dos_storycraft.agents import AgentRegistry
        from dos_storycraft.core import ExecutionContext

        reg = AgentRegistry()
        if not reg.has(agent_id):
            raise HTTPException(status_code=404, detail=f"Unknown agent: {agent_id}")

        def _exec() -> Dict[str, Any]:
            scratch_id = "_agent_sandbox"
            req = ProductionRequest(
                project_id=scratch_id,
                title="Live Studio Sandbox",
                brief="Interactive specialist verification run across 2D, 3D PBR, and Hybrid Reality studio pipelines.",
                target_duration_sec=8.0,
                quality_tier=QualityTier.DRAFT,
            )
            st = store.create_or_load(req)
            pdir = store.project_dir(scratch_id)
            ctx = ExecutionContext(workspace_dir=ws, output_dir=pdir, state=st)
            res = reg.get(agent_id).execute(ctx, task_id=f"ui_{agent_id}_{int(time.time())}")
            GLOBAL_EVENT_BUS.emit("agent_tested", agent_id, res.summary)
            return res.model_dump()

        return await asyncio.to_thread(_exec)

    @app.get("/api/skills")
    def list_skills() -> Dict[str, Any]:
        from dos_storycraft.skills import SkillLibrary

        lib = SkillLibrary([ws / "skills"])
        discovered = lib.discover()
        return {
            "count": len(discovered),
            "validation": lib.validate_all(),
            "skills": [
                {"name": m.name, "description": m.description, "tools": m.tools, "path": str(m.path)}
                for m in discovered.values()
            ],
        }

    @app.get("/api/workflows")
    def list_workflows() -> Dict[str, Any]:
        from dos_storycraft.workflows import WORKFLOW_CATALOG

        return {
            "count": len(WORKFLOW_CATALOG),
            "workflows": [w.model_dump() for w in WORKFLOW_CATALOG.values()],
        }

    integrations_cache: Dict[str, Any] = {"ts": 0.0, "data": None}

    @app.get("/api/integrations")
    def list_integrations() -> Dict[str, Any]:
        from dos_storycraft.integrations import create_default_registry

        now = time.time()
        if integrations_cache["data"] is not None and (now - integrations_cache["ts"]) < 60.0:
            return integrations_cache["data"]
        reg = create_default_registry()
        data = {"integrations": {k: v.model_dump() for k, v in reg.probe_all().items()}}
        integrations_cache["ts"] = now
        integrations_cache["data"] = data
        return data

    @app.post("/api/integrations/probe")
    async def refresh_integrations_probe() -> Dict[str, Any]:
        from dos_storycraft.integrations import create_default_registry

        def _probe() -> Dict[str, Any]:
            reg = create_default_registry()
            data = {"integrations": {k: v.model_dump() for k, v in reg.probe_all().items()}}
            integrations_cache["ts"] = time.time()
            integrations_cache["data"] = data
            GLOBAL_EVENT_BUS.emit("integrations_probed", "software_integration", f"Probed {len(data['integrations'])} creative adapters.")
            return data

        return await asyncio.to_thread(_probe)

    @app.post("/api/research/benchmark")
    async def run_hybrid_benchmark() -> Dict[str, Any]:
        from dos_storycraft.hybrid_reality import HybridExperimentRunner

        def _bench() -> Dict[str, Any]:
            bench_dir = projects_dir / "_live_benchmark"
            runner = HybridExperimentRunner()
            res = runner.benchmark_matrix(
                output_dir=bench_dir,
                combinations=[
                    {"style_preset": "cel_in_3d_volumetric"},
                    {"style_preset": "cyber_anime_hud"},
                    {"style_preset": "painterly_noir_embers"},
                ],
                width=480,
                height=270,
                frames_per_combo=4,
            )
            GLOBAL_EVENT_BUS.emit("hybrid_benchmark", "hybrid_reality", f"Completed {len(res['experiments'])}-preset Hybrid Reality benchmark.")
            return res

        return await asyncio.to_thread(_bench)

    @app.get("/api/research")
    def get_research() -> Dict[str, Any]:
        from dos_storycraft.research import ResearchInnovationEngine

        engine = ResearchInnovationEngine(ws / "research_store")
        return {
            "technologies": [t.model_dump() for t in engine.list_technologies()],
            "proposals": [p.model_dump() for p in engine.list_proposals()],
        }

    @app.get("/api/events")
    def get_events() -> Dict[str, Any]:
        return {"events": GLOBAL_EVENT_BUS.recent(80)}

    @app.get("/api/projects")
    def list_projects() -> Dict[str, Any]:
        out: List[Dict[str, Any]] = []
        for pid in store.list_projects():
            st = store.load(pid)
            urls = _project_media_urls(pid, st.final_video_path)
            out.append(
                {
                    "project_id": st.project_id,
                    "title": st.request.title,
                    "status": st.status,
                    "workflow": st.plan.detected_workflow.value if st.plan else None,
                    "quality_tier": st.request.quality_tier.value,
                    "target_duration_sec": st.request.target_duration_sec,
                    "final_video_path": st.final_video_path,
                    "video_url": urls["video_url"],
                    "storyboard_url": urls["storyboard_url"],
                    "qa_passed": st.qa_reports[-1].passed if st.qa_reports else None,
                    "qa_score": st.qa_reports[-1].overall_score if st.qa_reports else None,
                    "updated_at": st.updated_at,
                }
            )
        return {"projects": out}

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: str) -> Dict[str, Any]:
        try:
            st = store.load(project_id)
            data = st.model_dump()
            data.update(_project_media_urls(project_id, st.final_video_path))
            return data
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Project not found")

    @app.get("/api/demos")
    def list_demos() -> Dict[str, Any]:
        import json

        demos: List[Dict[str, Any]] = []
        if demos_dir.exists():
            for d in sorted(demos_dir.iterdir()):
                if d.is_dir() and d.name.startswith("demo_"):
                    mp4s = list(d.glob("*.mp4"))
                    qa_file = d / "qa_report.json"
                    summary_file = d / "DEMO_SUMMARY.json"
                    sb_file = d / "assets" / "storyboard.png"
                    summary: Dict[str, Any] = {}
                    if summary_file.exists():
                        try:
                            summary = json.loads(summary_file.read_text(encoding="utf-8"))
                        except Exception:
                            summary = {}
                    qa_data: Dict[str, Any] = {}
                    if qa_file.exists():
                        try:
                            qa_data = json.loads(qa_file.read_text(encoding="utf-8"))
                        except Exception:
                            qa_data = {}
                    demos.append(
                        {
                            "id": d.name,
                            "title": summary.get("title") or d.name.replace("_", " ").title(),
                            "workflow": summary.get("workflow"),
                            "duration_sec": summary.get("duration_sec") or qa_data.get("media_probe", {}).get("duration"),
                            "qa_passed": summary.get("qa_passed") if "qa_passed" in summary else qa_data.get("passed"),
                            "qa_score": summary.get("qa_score") if "qa_score" in summary else qa_data.get("overall_score"),
                            "agents_used": summary.get("agents_used", []),
                            "integrations_used": summary.get("integrations_used", []),
                            "render_engines_used": summary.get("render_engines_used", []),
                            "video_url": f"/demos-media/{d.name}/{mp4s[0].name}" if mp4s else None,
                            "storyboard_url": f"/demos-media/{d.name}/assets/storyboard.png" if sb_file.exists() else None,
                            "has_qa": qa_file.exists(),
                            "files": [f.name for f in sorted(d.iterdir()) if f.is_file()],
                            "summary": summary,
                        }
                    )
        return {"demos": demos}

    def _to_project_media_url(path_str: Optional[str]) -> Optional[str]:
        if not path_str or not Path(path_str).exists():
            return None
        try:
            rel = Path(path_str).resolve().relative_to(projects_dir.resolve()).as_posix()
            return f"/projects-media/{rel}"
        except Exception:
            return None

    @app.get("/api/images")
    def list_generated_images() -> Dict[str, Any]:
        return {
            "styles": {k: v["label"] for k, v in STYLE_PRESETS.items()},
            "images": image_gen.list_images(),
        }

    @app.post("/api/generate-image")
    async def generate_image(payload: ImageGenPayload) -> Dict[str, Any]:
        meta = await asyncio.to_thread(
            image_gen.generate,
            prompt=payload.prompt,
            style=payload.style,
            aspect_ratio=payload.aspect_ratio,
            seed=payload.seed,
        )
        GLOBAL_EVENT_BUS.emit("image_generated", "storyboard", f"Generated studio image ({meta['style']}, {meta['width']}x{meta['height']})")
        return meta

    @app.post("/api/produce/start")
    async def produce_start(payload: ProducePayload) -> Dict[str, Any]:
        from dos_storycraft.director import CentralProductionDirector

        pid = payload.project_id or f"proj_{int(time.time() * 1000) % 100000000}"
        wf = WorkflowType(payload.workflow) if payload.workflow else None
        tier = QualityTier(payload.quality_tier)
        req = ProductionRequest(
            project_id=pid,
            title=payload.title,
            brief=payload.brief,
            workflow=wf,
            target_duration_sec=payload.target_duration_sec,
            quality_tier=tier,
            visual_style=payload.visual_style,
            activate_all_agents=payload.activate_all_agents,
            source_image_path=payload.source_image_path,
        )
        jobs[pid] = {
            "job_id": pid,
            "project_id": pid,
            "title": req.title,
            "status": "queued",
            "percent": 2,
            "message": "Initializing Central Production Director...",
            "preview_image_url": _to_project_media_url(req.source_image_path) if req.source_image_path else None,
            "video_url": None,
            "storyboard_url": None,
            "qa": None,
            "agents_executed": 0,
            "error": None,
            "started_at": time.perf_counter(),
        }

        def _worker() -> None:
            def _on_progress(pct: float, msg: str, preview_path: Optional[str] = None) -> None:
                entry = jobs[pid]
                entry["status"] = "running"
                entry["percent"] = max(entry["percent"], int(round(pct * 100)))
                entry["message"] = msg
                if preview_path:
                    p_url = _to_project_media_url(preview_path)
                    if p_url:
                        entry["preview_image_url"] = p_url

            try:
                director = CentralProductionDirector(workspace_dir=ws)
                state = director.produce(req, progress_callback=_on_progress)
                urls = _project_media_urls(state.project_id, state.final_video_path)
                qa = state.qa_reports[-1].model_dump() if state.qa_reports else None
                jobs[pid].update(
                    {
                        "status": state.status,
                        "percent": 100,
                        "message": f"Completed ({len({r.agent_id for r in state.agent_results})}/32 agents active)",
                        "video_url": urls["video_url"],
                        "storyboard_url": urls["storyboard_url"],
                        "preview_image_url": jobs[pid]["preview_image_url"] or urls["storyboard_url"],
                        "qa": qa,
                        "agents_executed": len({r.agent_id for r in state.agent_results}),
                        "elapsed_sec": round(time.perf_counter() - jobs[pid]["started_at"], 2),
                    }
                )
            except Exception as exc:  # noqa: BLE001
                jobs[pid].update({"status": "failed", "message": f"Error: {exc}", "error": str(exc)})

        threading.Thread(target=_worker, daemon=True).start()
        return {"job_id": pid, "project_id": pid, "status": "queued"}

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> Dict[str, Any]:
        if job_id not in jobs:
            raise HTTPException(status_code=404, detail="Job not found")
        info = dict(jobs[job_id])
        if info["status"] in ("queued", "running") and "started_at" in info:
            info["elapsed_sec"] = round(time.perf_counter() - info["started_at"], 1)
        info.pop("started_at", None)
        return info

    @app.post("/api/produce")
    async def produce(payload: ProducePayload) -> Dict[str, Any]:
        from dos_storycraft.director import CentralProductionDirector

        pid = payload.project_id or f"proj_{int(time.time() * 1000) % 100000000}"
        wf = WorkflowType(payload.workflow) if payload.workflow else None
        tier = QualityTier(payload.quality_tier)
        req = ProductionRequest(
            project_id=pid,
            title=payload.title,
            brief=payload.brief,
            workflow=wf,
            target_duration_sec=payload.target_duration_sec,
            quality_tier=tier,
            visual_style=payload.visual_style,
            activate_all_agents=payload.activate_all_agents,
            source_image_path=payload.source_image_path,
        )
        director = CentralProductionDirector(workspace_dir=ws)
        state = await asyncio.to_thread(director.produce, req)
        data = state.model_dump()
        data.update(_project_media_urls(state.project_id, state.final_video_path))
        return data

    return app


def run_dashboard(host: str = "127.0.0.1", port: int = 8765, workspace_dir: str = ".") -> None:
    import uvicorn

    app = create_app(workspace_dir)
    uvicorn.run(app, host=host, port=port, log_level="info")
