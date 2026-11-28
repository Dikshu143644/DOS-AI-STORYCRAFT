"""Asset & Continuity Management System for DOS AI STORYCRAFT."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional

from dos_storycraft.core.models import AssetRecord, CharacterBible, ProjectState


def file_checksum(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


class AssetContinuityManager:
    """Manages versioned assets, dependency tracking, and character identity locks."""

    def __init__(self, state: ProjectState, project_dir: Path) -> None:
        self.state = state
        self.project_dir = Path(project_dir)
        self.assets_dir = self.project_dir / "assets"
        self.assets_dir.mkdir(parents=True, exist_ok=True)

    def register_character(self, bible: CharacterBible) -> CharacterBible:
        sig = json.dumps(
            {
                "name": bible.name,
                "palette": bible.palette_hex,
                "proportions": bible.proportions,
                "traits": bible.signature_traits,
            },
            sort_keys=True,
        )
        bible.consistency_hash = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:12]
        self.state.characters[bible.character_id] = bible
        return bible

    def get_cached_approved(self, asset_id: str) -> Optional[AssetRecord]:
        rec = self.state.assets.get(asset_id)
        if rec and rec.approved and Path(rec.path).exists():
            return rec
        return None

    def register_asset(
        self,
        asset_id: str,
        name: str,
        asset_type: str,
        path: Path | str,
        fmt: str | None = None,
        dependencies: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        approved: bool = True,
    ) -> AssetRecord:
        p = Path(path)
        ext = fmt or p.suffix.lstrip(".").lower() or "bin"
        csum = file_checksum(p)
        existing = self.state.assets.get(asset_id)
        version = 1
        if existing:
            if existing.checksum == csum and existing.approved and p.exists():
                return existing
            version = existing.version + 1

        rec = AssetRecord(
            asset_id=asset_id,
            name=name,
            asset_type=asset_type,
            format=ext,
            path=str(p),
            version=version,
            checksum=csum,
            dependencies=dependencies or [],
            tags=tags or [],
            approved=approved,
        )
        self.state.assets[asset_id] = rec
        return rec

    def export_interoperable_usd_stub(self, scene_name: str, objects: List[Dict[str, object]]) -> Path:
        """Write an ASCII Universal Scene Description (.usda) manifest for 3D interoperability."""
        out = self.assets_dir / f"{scene_name}.usda"
        lines = [
            "#usda 1.0",
            "(",
            f'    doc = "DOS AI STORYCRAFT Interoperable Scene: {scene_name}"',
            '    upAxis = "Z"',
            ")",
            "",
            'def Xform "World" {',
        ]
        for idx, obj in enumerate(objects):
            oname = str(obj.get("name", f"Object_{idx}")).replace(" ", "_")
            loc = obj.get("location", [0.0, 0.0, 0.0])
            lines.append(f'    def Xform "{oname}" {{')
            lines.append(f"        double3 xformOp:translate = ({loc[0]}, {loc[1]}, {loc[2]})")
            lines.append('        uniform token[] xformOpOrder = ["xformOp:translate"]')
            lines.append("    }")
        lines.append("}")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out

    def export_gltf_stub(self, scene_name: str, nodes: List[Dict[str, object]]) -> Path:
        """Write a valid minimal glTF 2.0 scene graph JSON for external interchange."""
        out = self.assets_dir / f"{scene_name}.gltf"
        gltf = {
            "asset": {"version": "2.0", "generator": "DOS AI STORYCRAFT AssetContinuityManager"},
            "scene": 0,
            "scenes": [{"name": scene_name, "nodes": list(range(len(nodes)))}],
            "nodes": [
                {
                    "name": str(n.get("name", f"Node_{i}")),
                    "translation": list(n.get("location", [0.0, 0.0, 0.0])),
                }
                for i, n in enumerate(nodes)
            ],
        }
        out.write_text(json.dumps(gltf, indent=2), encoding="utf-8")
        return out

    def dependency_graph(self) -> Dict[str, List[str]]:
        return {aid: list(rec.dependencies) for aid, rec in self.state.assets.items()}

    def validate_character_continuity(self) -> Dict[str, object]:
        issues: List[str] = []
        for cid, bible in self.state.characters.items():
            if not bible.palette_hex:
                issues.append(f"Character {cid} missing locked color palette")
            if not bible.consistency_hash:
                issues.append(f"Character {cid} missing consistency hash")
        return {"valid": len(issues) == 0, "character_count": len(self.state.characters), "issues": issues}
