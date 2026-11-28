---
name: blender-automation
description: Headless Blender 5.1.2 bpy scripting, deterministic scene assembly, Geometry Nodes/Shader builders, asset linking, and memory-safe batch rendering for 8 GB RAM Windows hosts.
tools:
  - blender
  - python
  - ffmpeg
version: "1.0.0"
---

## Overview

`blender-automation` is the deterministic execution backbone for all 3D, Grease Pencil, VFX, and volumetric shots in Blender 5.1.2. It standardizes headless CLI invocation (`blender -b --factory-startup -P script.py -- args`), safe scene purging, procedural Geometry Nodes & Principled BSDF graphs, `BLENDER_EEVEE` / `BLENDER_WORKBENCH` memory management, and chunked rendering so an 8 GB RAM laptop never hits OOM crashes.

## Tools & Dependencies

- **Blender 5.1.2**: Located via `BLENDER_PATH` or standard Windows install (`C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`).
- **Python (`bpy`, `bmesh`, `mathutils`)**: Executed inside Blender's embedded Python interpreter.
- **DOS `ResourceManager`**: Controls `max_concurrent_renders` (typically `1` on `<= 8 GB` RAM) and sample counts from `QUALITY_PRESETS`.

## Workflow

1. **Resolve Blender Binary & Parse CLI Payload**:
   - Pass structured JSON config path after `--` (`blender -b --factory-startup -P driver.py -- --config shot_job.json`) so script arguments never collide with Blender flags.
2. **Initialize Clean Deterministic Scene**:
   - Call `bpy.ops.wm.read_factory_settings(use_empty=True)` (or open template `.blend`), set `scene.unit_settings.system = 'METRIC'`, `fps`, `resolution_x/y`, and `render.engine = 'BLENDER_EEVEE'`.
3. **Link/Build Assets & Collections**:
   - Organize hierarchy into `Collections`: `01_Environment`, `02_Characters`, `03_Props`, `04_Lights`, `05_Camera`, `06_VFX`.
   - Enable `bpy.data.orphans_purge(do_recursive=True)` after destructive ops to prevent memory leaks.
4. **Configure Hardware-Safe EEVEE & Output Settings**:
   - Set `scene.eevee.taa_render_samples` (`4`–`64`), `scene.render.image_settings.file_format = 'PNG'`, `color_mode = 'RGBA'` (when alpha compositing), and `scene.render.use_persistent_data = False` on `<= 8 GB` hosts.
   - Set `scene.render.threads_mode = 'FIXED'` and `threads = max(1, cpu_count - 2)` to keep OS/orchestrator responsive.
5. **Chunked Render Execution with Heartbeat**:
   - Render in frame windows (`-s <start> -e <end> -a`) of `24`–`48` frames per process invocation if total frames `> 96` so heap fragmentation resets cleanly between chunks.
6. **Verify Output & Clean Exit**:
   - Confirm all expected PNGs exist and are non-zero bytes; exit `0` only on full sequence completion.

## Examples

### Example 1: Headless Blender 5.1 Driver Skeleton (`--` Argument Parsing + Safe Purge)
```python
import json
import sys
import bpy

def parse_args() -> dict:
    argv = sys.argv
    if "--" not in argv:
        return {}
    idx = argv.index("--") + 1
    cfg_path = argv[idx]
    with open(cfg_path, "r", encoding="utf-8") as f:
        return json.load(f)

def setup_scene(cfg: dict) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = cfg.get("engine", "BLENDER_EEVEE")
    scene.render.resolution_x = int(cfg.get("width", 1280))
    scene.render.resolution_y = int(cfg.get("height", 720))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(cfg.get("fps", 24))
    if scene.render.engine == "BLENDER_EEVEE":
        scene.eevee.taa_render_samples = int(cfg.get("samples", 16))
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = cfg["output_pattern"]
    return scene
```

### Example 2: Chunked Subprocess Invocation from Python
```bash
blender -b --factory-startup -P render_shot.py -- shot_config.json -s 1 -e 48 -a
```

## Input / Output Formats

- **Inputs**: `shot_config.json` (resolution, fps, samples, engine, asset paths, frame range), optional base `.blend`.
- **Outputs**: PNG/EXR frame sequence (`frame_####.png`), saved diagnostic `.blend`, JSON execution telemetry (`render_stats.json`).

## Quality Standards

- **Reproducibility**: `--factory-startup` guarantees user addons/preferences never contaminate automated renders.
- **Memory Ceiling**: Peak RSS stays under `4.5 GB` per Blender process on `8 GB` systems.
- **Zero Missing Frames**: Every frame index in `[frame_start, frame_end]` maps to a valid, decodable PNG.
- **No Uncaught `bpy` Context Errors**: Use `bpy.data` API directly instead of brittle `bpy.ops` selection loops wherever possible.

## Error Handling

- **Context Poll Failure (`RuntimeError: Operator ... poll() failed`)**: Replace `bpy.ops.*` calls with direct data-block creation (`bpy.data.objects.new`, `collection.objects.link`) or `with bpy.context.temp_override(...)`.
- **Subprocess Crash / OOM**: Automatically retry failed chunk at `resolution_percentage = 75` or halve `taa_render_samples` and log fallback in `AgentResult.summary`.
- **Blender Executable Not Found**: Probe `BLENDER_PATH`, `PATH`, and `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`; fail fast with clear setup instruction if absent.

## Reference Documentation

- `ARCHITECTURE.md` (Hardware-Aware Autonomy, Blender 5.1.2)
- `dos_storycraft/resources/manager.py`
- `skills/rendering/SKILL.md`
