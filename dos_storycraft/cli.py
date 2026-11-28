"""Unified CLI entrypoint for DOS AI STORYCRAFT."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dos_storycraft.agents import AgentRegistry
from dos_storycraft.core import ProductionRequest, QualityTier, WorkflowType
from dos_storycraft.director import CentralProductionDirector
from dos_storycraft.integrations import create_default_registry
from dos_storycraft.resources import ResourceManager
from dos_storycraft.skills import SkillLibrary
from dos_storycraft.workflows import list_workflows


def main() -> int:
    parser = argparse.ArgumentParser(prog="dos-storycraft", description="DOS AI STORYCRAFT Studio CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="Inspect hardware resources and software adapters")
    sub.add_parser("agents", help="List all registered specialist agents")
    sub.add_parser("skills", help="Validate and list studio skills")
    sub.add_parser("workflows", help="List all 20 video production workflows")

    p_prod = sub.add_parser("produce", help="Produce a video autonomously from a creative brief")
    p_prod.add_argument("--id", default=None, help="Project ID")
    p_prod.add_argument("--title", required=True, help="Production title")
    p_prod.add_argument("--brief", required=True, help="Creative brief")
    p_prod.add_argument("--workflow", default=None, help="Explicit workflow type")
    p_prod.add_argument("--duration", type=float, default=12.0, help="Target duration in seconds")
    p_prod.add_argument("--quality", default="preview", choices=[t.value for t in QualityTier])
    p_prod.add_argument("--plan-only", action="store_true", help="Run preproduction without rendering MP4")

    p_dash = sub.add_parser("dashboard", help="Launch DOS Studio OS web dashboard")
    p_dash.add_argument("--host", default="127.0.0.1")
    p_dash.add_argument("--port", type=int, default=8765)

    args = parser.parse_args()

    if args.command == "status":
        rm = ResourceManager(".")
        reg = create_default_registry()
        print(json.dumps({"resources": rm.snapshot(), "integrations": reg.summary()}, indent=2))
        return 0

    if args.command == "agents":
        reg = AgentRegistry()
        for d in reg.list_definitions():
            print(f"- {d.agent_id:24s} [{d.department}] {d.name}")
        print(f"Total: {len(reg.list_definitions())} agents")
        return 0

    if args.command == "skills":
        sl = SkillLibrary([Path("skills")])
        res = sl.validate_all()
        for name in sl.list_names():
            print(f"- {name}")
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1

    if args.command == "workflows":
        for w in list_workflows():
            print(f"- {w.workflow_type.value:22s} | {w.name} ({len(w.required_agents)} agents)")
        return 0

    if args.command == "produce":
        import time

        pid = args.id or f"proj_{int(time.time())}"
        wf = WorkflowType(args.workflow) if args.workflow else None
        req = ProductionRequest(
            project_id=pid,
            title=args.title,
            brief=args.brief,
            workflow=wf,
            target_duration_sec=args.duration,
            quality_tier=QualityTier(args.quality),
        )
        director = CentralProductionDirector(".")
        state = director.produce(req, render_media=not args.plan_only)
        print(
            json.dumps(
                {
                    "project_id": state.project_id,
                    "status": state.status,
                    "workflow": state.plan.detected_workflow.value if state.plan else None,
                    "final_video_path": state.final_video_path,
                    "qa_score": state.qa_reports[-1].overall_score if state.qa_reports else None,
                    "qa_passed": state.qa_reports[-1].passed if state.qa_reports else None,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "dashboard":
        from dos_storycraft.dashboard import run_dashboard

        run_dashboard(host=args.host, port=args.port, workspace_dir=".")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
