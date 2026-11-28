"""OpenVDB volumetric grid & Blender import integration adapter."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from integrations.base import (
    ToolAdapter,
    probe_binary,
    probe_python_package,
    python_package_version,
    read_cli_version,
)


class OpenVDBToolAdapter(ToolAdapter):
    """Adapter for OpenVDB sparse volumetric grids with Blender volume import script export."""

    tool_id = "openvdb"
    name = "OpenVDB"
    category = "3d_volumetrics_vfx"
    description = "Sparse 3D volumetric density/velocity grids (.vdb / JSON) and Blender Principled Volume importer."

    def _pkg(self) -> Optional[str]:
        for mod in ("pyopenvdb", "openvdb"):
            if probe_python_package(mod):
                return mod
        return None

    def _exe(self) -> Optional[Path]:
        return probe_binary(["vdb_print", "vdb_render", "vdb_view"])

    def detect(self) -> Dict[str, Any]:
        exe = self._exe()
        pkg = self._pkg()
        native = bool(exe or pkg)
        return {
            "tool_id": self.tool_id,
            "name": self.name,
            "category": self.category,
            "installed": native,
            "available": True,
            "execution_mode": "native" if native else "partial_project_export",
            "executable_path": str(exe) if exe else None,
            "python_package": pkg,
            "version": self.version(),
            "details": "OpenVDB native runtime detected." if native else "OpenVDB CLI/pyopenvdb not installed; exports structured volume JSON + .vdb manifest + Blender volume script.",
        }

    def version(self) -> Optional[str]:
        pkg = self._pkg()
        if pkg:
            v = python_package_version(pkg)
            if v:
                return v
        exe = self._exe()
        if exe:
            return read_cli_version(exe, args=("--version",))
        return None

    def check_dependencies(self) -> Dict[str, Any]:
        pkg = self._pkg()
        exe = self._exe()
        deps = {
            "pyopenvdb_or_openvdb": {"present": bool(pkg), "module": pkg},
            "vdb_cli": {"present": bool(exe), "path": str(exe) if exe else None},
        }
        return {"ok": True, "native_ready": bool(pkg or exe), "dependencies": deps, "missing": [] if (pkg or exe) else ["pyopenvdb"]}

    def validate_environment(self) -> Dict[str, Any]:
        det = self.detect()
        deps = self.check_dependencies()
        warnings = [] if det["installed"] else ["pyopenvdb/vdb_print not installed; operating in partial_project_export mode."]
        return {
            "tool_id": self.tool_id,
            "valid": True,
            "native_ready": det["installed"],
            "execution_mode": det["execution_mode"],
            "detected": det,
            "dependencies": deps,
            "warnings": warnings,
            "errors": [],
        }

    def operations(self) -> List[str]:
        return ["export_volume_grid", "generate_vdb_smoke_preset"]

    def execute(self, operation: str, payload: Dict[str, Any], output_dir: Path | str) -> Dict[str, Any]:
        invalid = self._validate_operation(operation)
        if invalid:
            return invalid
        try:
            out_dir = self._prepare_output_dir(output_dir)
            grid_name = str(payload.get("grid_name", "density"))
            dims = payload.get("dimensions", [16, 16, 16])
            nx, ny, nz = int(dims[0]), int(dims[1]), int(dims[2])
            voxel_size = float(payload.get("voxel_size", 0.1))
            preset = str(payload.get("preset", "nebula_plume"))

            # Build sparse active voxel samples
            active_voxels: List[Dict[str, Any]] = []
            cx, cy, cz = (nx - 1) * 0.5, (ny - 1) * 0.5, (nz - 1) * 0.5
            max_r = max(1.0, min(nx, ny, nz) * 0.45)
            for iz in range(nz):
                for iy in range(ny):
                    for ix in range(nx):
                        dx, dy, dz = ix - cx, iy - cy, iz - cz
                        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
                        if dist <= max_r:
                            density = round(max(0.0, 1.0 - (dist / max_r) ** 1.6), 4)
                            if density >= 0.15:
                                active_voxels.append({"ijk": [ix, iy, iz], "density": density})

            grid_doc = {
                "format": "dos_storycraft_openvdb_spec_v1",
                "preset": preset,
                "grid_name": grid_name,
                "value_type": "float",
                "voxel_size": voxel_size,
                "dimensions": [nx, ny, nz],
                "active_voxel_count": len(active_voxels),
                "bounding_box_world": {
                    "min": [-cx * voxel_size, -cy * voxel_size, -cz * voxel_size],
                    "max": [cx * voxel_size, cy * voxel_size, cz * voxel_size],
                },
                "active_voxels": active_voxels[:512],
            }

            json_path = out_dir / f"{grid_name}_volume.json"
            json_path.write_text(json.dumps(grid_doc, indent=2), encoding="utf-8")

            vdb_path = out_dir / f"{grid_name}.vdb"
            pkg = self._pkg()
            native_written = False
            if pkg:
                mod = __import__(pkg)
                grid = mod.FloatGrid()
                grid.name = grid_name
                grid.transform = mod.createLinearTransform(voxelSize=voxel_size)
                acc = grid.getAccessor()
                for v in active_voxels:
                    acc.setValueOn(tuple(v["ijk"]), float(v["density"]))
                mod.write(str(vdb_path), grids=[grid])
                native_written = True
            else:
                # Write companion OpenVDB metadata descriptor when pyopenvdb is absent
                vdb_path = out_dir / f"{grid_name}.vdb.json"
                vdb_path.write_text(json.dumps({"note": "Install pyopenvdb for binary .vdb serialization", **grid_doc}, indent=2), encoding="utf-8")

            blender_script = out_dir / "import_volume_blender.py"
            blender_script.write_text(
                f'''"""Blender volumetric domain builder generated by DOS AI STORYCRAFT OpenVDB adapter."""
import json
from pathlib import Path
import bpy

spec = json.loads(Path({json_path.name!r}).read_text(encoding="utf-8"))
dims = spec["dimensions"]
vs = spec["voxel_size"]

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
domain = bpy.context.active_object
domain.name = f"VDBDomain_{{spec['grid_name']}}"
domain.scale = (dims[0] * vs, dims[1] * vs, dims[2] * vs)

mat = bpy.data.materials.new(name="OpenVDBVolumeMat")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = 0.35
vol.inputs["Color"].default_value = (0.28, 0.72, 0.96, 1.0)
nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
domain.data.materials.append(mat)
print("OPENVDB_DOMAIN_CREATED:", domain.name, "voxels=", spec["active_voxel_count"])
''',
                encoding="utf-8",
            )

            mode = "native" if native_written else "partial_project_export"
            return self._succeed(
                operation=operation,
                execution_mode=mode,
                outputs={
                    "volume_json_path": str(json_path),
                    "vdb_path": str(vdb_path),
                    "blender_import_script": str(blender_script),
                    "active_voxel_count": len(active_voxels),
                },
                artifacts=[str(json_path), str(vdb_path), str(blender_script)],
            )
        except Exception as exc:
            return self._fail(operation, exc)
