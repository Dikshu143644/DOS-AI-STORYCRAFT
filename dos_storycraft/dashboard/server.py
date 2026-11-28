"""DOS Studio OS Production Dashboard (FastAPI backend)."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from dos_storycraft.core import GLOBAL_EVENT_BUS, ProductionRequest, ProjectStateStore, QualityTier, WorkflowType
from dos_storycraft.resources import ResourceManager


class ProducePayload(BaseModel):
    project_id: str | None = None
    title: str
    brief: str
    workflow: str | None = None
    target_duration_sec: float = 12.0
    quality_tier: str = "preview"
    visual_style: str | None = None


def create_app(workspace_dir: Path | str = ".") -> FastAPI:
    ws = Path(workspace_dir).resolve()
    projects_dir = ws / "projects"
    demos_dir = ws / "demos"
    static_dir = Path(__file__).parent / "static"

    app = FastAPI(title="DOS AI STORYCRAFT — Studio OS", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    store = ProjectStateStore(projects_dir)
    resources = ResourceManager(ws)

    projects_dir.mkdir(parents=True, exist_ok=True)
    demos_dir.mkdir(parents=True, exist_ok=True)

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    app.mount("/demos-media", StaticFiles(directory=str(demos_dir)), name="demos-media")
    app.mount("/projects-media", StaticFiles(directory=str(projects_dir)), name="projects-media")

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        idx = static_dir / "index.html"
        if not idx.exists():
            return HTMLResponse("<h1>DOS Studio OS UI not found</h1>", status_code=404)
        return HTMLResponse(idx.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "studio": "DOS AI STORYCRAFT", "version": "0.1.0"}

    @app.get("/api/resources")
    def get_resources() -> Dict[str, Any]:
        return resources.snapshot()

    @app.get("/api/agents")
    def list_agents() -> Dict[str, Any]:
        from dos_storycraft.agents import AgentRegistry

        reg = AgentRegistry()
        defs = [d.model_dump() for d in reg.list_definitions()]
        return {"count": len(defs), "agents": defs}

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

    @app.get("/api/integrations")
    def list_integrations() -> Dict[str, Any]:
        from dos_storycraft.integrations import create_default_registry

        reg = create_default_registry()
        return {"integrations": {k: v.model_dump() for k, v in reg.probe_all().items()}}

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
            pdir = store.project_dir(pid)
            final_url = None
            if st.final_video_path and Path(st.final_video_path).exists():
                try:
                    rel = Path(st.final_video_path).resolve().relative_to(projects_dir.resolve()).as_posix()
                    final_url = f"/projects-media/{rel}"
                except Exception:
                    pass
            sb_file = pdir / "assets" / "storyboard.png"
            out.append(
                {
                    "project_id": st.project_id,
                    "title": st.request.title,
                    "status": st.status,
                    "workflow": st.plan.detected_workflow.value if st.plan else None,
                    "quality_tier": st.request.quality_tier.value,
                    "target_duration_sec": st.request.target_duration_sec,
                    "final_video_path": st.final_video_path,
                    "video_url": final_url,
                    "storyboard_url": f"/projects-media/{pid}/assets/storyboard.png" if sb_file.exists() else None,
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
            pdir = store.project_dir(project_id)
            if st.final_video_path and Path(st.final_video_path).exists():
                try:
                    rel = Path(st.final_video_path).resolve().relative_to(projects_dir.resolve()).as_posix()
                    data["video_url"] = f"/projects-media/{rel}"
                except Exception:
                    data["video_url"] = None
            sb_file = pdir / "assets" / "storyboard.png"
            data["storyboard_url"] = f"/projects-media/{project_id}/assets/storyboard.png" if sb_file.exists() else None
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
                        }
                    )
        return {"demos": demos}

    @app.post("/api/produce")
    async def produce(payload: ProducePayload) -> Dict[str, Any]:
        from dos_storycraft.director import CentralProductionDirector

        pid = payload.project_id or f"proj_{int(asyncio.get_event_loop().time() * 1000)}"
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
        )
        director = CentralProductionDirector(workspace_dir=ws)
        state = await asyncio.to_thread(director.produce, req)
        return state.model_dump()

    return app


def run_dashboard(host: str = "127.0.0.1", port: int = 8765, workspace_dir: str = ".") -> None:
    import uvicorn

    app = create_app(workspace_dir)
    uvicorn.run(app, host=host, port=port, log_level="info")
