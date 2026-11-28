# OpenVDB Integration (`integrations/openvdb`)

Generates sparse volumetric grids (`*_volume.json`, binary `.vdb` when `pyopenvdb` is available) and a Blender `ShaderNodeVolumePrincipled` domain import script (`import_volume_blender.py`).

## Fallback Behavior
When `pyopenvdb`/`vdb_print` is not installed, `execution_mode="partial_project_export"` exports the structured volume specification and Blender importer.
