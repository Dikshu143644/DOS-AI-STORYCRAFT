"""Base contracts for DOS AI STORYCRAFT specialist agents."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from dos_storycraft.core.models import AgentResult, ProjectState


class AgentDefinition(BaseModel):
    agent_id: str
    name: str
    department: str
    description: str
    skills: List[str] = Field(default_factory=list)
    integrations: List[str] = Field(default_factory=list)
    inputs: List[str] = Field(default_factory=list)
    outputs: List[str] = Field(default_factory=list)
    memory_strategy: str = "project_state_slice"
    quality_gates: List[str] = Field(default_factory=list)


class ExecutionContext(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    workspace_dir: Path
    output_dir: Path
    state: ProjectState
    params: Dict[str, Any] = Field(default_factory=dict)


class BaseAgent(ABC):
    """Abstract base class implemented by all 30+ DOS specialist agents."""

    definition: AgentDefinition

    def __init__(self) -> None:
        if not hasattr(self, "definition"):
            raise ValueError(f"{self.__class__.__name__} must define `definition`")

    @property
    def agent_id(self) -> str:
        return self.definition.agent_id

    @abstractmethod
    def run(self, ctx: ExecutionContext) -> AgentResult:
        """Execute the agent's specialist task deterministically and return an AgentResult."""

    def execute(self, ctx: ExecutionContext, task_id: Optional[str] = None) -> AgentResult:
        start = time.perf_counter()
        tid = task_id or f"{self.agent_id}_{int(time.time() * 1000)}"
        try:
            res = self.run(ctx)
            res.duration_sec = round(time.perf_counter() - start, 4)
            return res
        except Exception as exc:
            return AgentResult(
                agent_id=self.agent_id,
                task_id=tid,
                status="failed",
                summary=f"{self.definition.name} failed: {exc}",
                errors=[str(exc)],
                duration_sec=round(time.perf_counter() - start, 4),
            )
