"""Skill discovery, parsing, and validation loader for DOS AI STORYCRAFT."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

import yaml


@dataclass
class SkillMetadata:
    name: str
    description: str
    path: Path
    tools: List[str] = field(default_factory=list)
    quality_standards: List[str] = field(default_factory=list)
    body: str = ""


class SkillLibrary:
    """Discovers and validates SKILL.md definitions across workspace skill roots."""

    def __init__(self, roots: List[Path] | None = None) -> None:
        self.roots = roots or []
        self._skills: Dict[str, SkillMetadata] = {}

    def discover(self) -> Dict[str, SkillMetadata]:
        self._skills.clear()
        for root in self.roots:
            if not root.exists():
                continue
            for skill_md in sorted(root.rglob("SKILL.md")):
                meta = self._parse_skill_md(skill_md)
                if meta:
                    self._skills[meta.name] = meta
        return dict(self._skills)

    def _parse_skill_md(self, path: Path) -> SkillMetadata | None:
        text = path.read_text(encoding="utf-8")
        name = path.parent.name
        desc = ""
        tools: List[str] = []
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                fm = yaml.safe_load(parts[1]) or {}
                name = str(fm.get("name", name))
                desc = str(fm.get("description", ""))
                tools = list(fm.get("tools", [])) if isinstance(fm.get("tools"), list) else []
                body = parts[2].strip()
            else:
                body = text
        else:
            body = text
        return SkillMetadata(name=name, description=desc, path=path, tools=tools, body=body)

    def get(self, name: str) -> SkillMetadata | None:
        if not self._skills:
            self.discover()
        return self._skills.get(name)

    def list_names(self) -> List[str]:
        if not self._skills:
            self.discover()
        return sorted(self._skills.keys())

    def validate_all(self) -> Dict[str, object]:
        if not self._skills:
            self.discover()
        required_sections = ["Workflow", "Input", "Quality", "Error"]
        incomplete: Dict[str, List[str]] = {}
        for name, meta in self._skills.items():
            missing = [sec for sec in required_sections if sec.lower() not in meta.body.lower()]
            if missing:
                incomplete[name] = missing
        return {
            "total": len(self._skills),
            "valid": len(incomplete) == 0,
            "incomplete": incomplete,
        }
