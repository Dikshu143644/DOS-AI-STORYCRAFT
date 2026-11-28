"""Persistent project state store and checkpoint manager."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from dos_storycraft.core.models import ProductionRequest, ProjectState, utc_now_iso


class ProjectStateStore:
    """Persists ProjectState to disk so interrupted pipelines resume cleanly."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: str) -> Path:
        p = self.base_dir / project_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def state_path(self, project_id: str) -> Path:
        return self.project_dir(project_id) / "project_state.json"

    def create_or_load(self, request: ProductionRequest) -> ProjectState:
        sp = self.state_path(request.project_id)
        if sp.exists():
            return self.load(request.project_id)
        state = ProjectState(project_id=request.project_id, request=request)
        self.save(state)
        return state

    def save(self, state: ProjectState) -> Path:
        state.updated_at = utc_now_iso()
        sp = self.state_path(state.project_id)
        sp.write_text(state.model_dump_json(indent=2), encoding="utf-8")
        return sp

    def load(self, project_id: str) -> ProjectState:
        sp = self.state_path(project_id)
        data = json.loads(sp.read_text(encoding="utf-8"))
        return ProjectState.model_validate(data)

    def list_projects(self) -> list[str]:
        if not self.base_dir.exists():
            return []
        return sorted(
            d.name for d in self.base_dir.iterdir() if d.is_dir() and (d / "project_state.json").exists()
        )
