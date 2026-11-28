# Blender Integration (`integrations/blender`)

Wraps headless Blender (`BLENDER_EEVEE`) via `dos_storycraft.integrations.BlenderAdapter`.

## Capabilities
- `render_3d_scene`: Generates a `.blend` project, `render_scene.py` script, and PNG frame sequence.
- `render_hybrid_backdrop`: Renders transparent/volumetric 3D backdrops for 2D/3D hybrid compositing.
- `render_custom_script`: Executes an arbitrary `bpy` scene script headlessly.

## Fallback Behavior
If the Blender executable is absent, `execution_mode="partial_project_export"` writes `render_scene.py` without failing.
