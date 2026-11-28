# Environment Compatibility Report

**Inspected At:** 2026-11-28  
**Workspace:** `c:\Users\omkar\Downloads\DOS AI STORYCRAFT`  
**Target Repository:** `https://github.com/Dikshu143644/DOS-AI-STORYCRAFT`

---

## 1. Hardware Profile

| Component | Specification | Studio Constraint & Design Strategy |
|---|---|---|
| **Operating System** | Microsoft Windows 11 Pro 64-bit | PowerShell shell; Windows path normalization required |
| **CPU** | Intel(R) Core(TM) i5-1035G1 @ 1.00GHz (4 cores / 8 threads) | Throttle heavy parallel renders to max 2 concurrent render processes |
| **GPU** | Intel(R) UHD Graphics (1 GB AdapterRAM, Driver `27.20.100.9664`) | No discrete CUDA GPU; prefer Blender `BLENDER_EEVEE` / `BLENDER_WORKBENCH`, Chromium WebGL, and CPU NumPy/OpenCV |
| **RAM** | 8 GB total (~780 MB–1.5 GB free under IDE load) | Stream frames directly to FFmpeg pipes or clean intermediate PNG batches; avoid multi-GB local diffusion models |
| **Storage** | `C:` 16.33 GB free / `D:` 10.81 GB free | Avoid bloated multi-GB installs; use lightweight Python/Node/Blender/Playwright tooling |

---

## 2. Installed Runtimes & Creative Software

| Tool / Runtime | Status | Version / Path | Notes |
|---|---|---|---|
| **Python** | Installed & Verified | `3.12.10` (`C:\Users\omkar\AppData\Local\Programs\Python\Python312\python.exe`) | Note: `pip.exe` is blocked by Windows App Control policy; invoke via `python -m pip` |
| **Node.js / npm** | Installed & Verified | Node `v24.16.0`, npm `11.13.0` | Ready for Three.js, SVG, Theatre.js, and dashboard tooling |
| **Blender** | Installed & Verified | `5.1.2` (`C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`) | Headless `bpy` tested; `BLENDER_EEVEE` verified |
| **Chromium Headless** | Installed & Verified | `chromium_headless_shell-1228` (`ms-playwright`) | Drives WebGL / Three.js / SVG / HTML5 Canvas frame capture |
| **FFmpeg** | Installed & Verified | `imageio-ffmpeg` (full `libx264`/`aac`/`mp4`) + Playwright `ffmpeg-win64.exe` (VP8/WebM) | Full MP4/H.264/AAC encoding + `ffprobe`/inspection available |
| **Git & GitHub CLI** | Installed & Verified | Git `2.55.0.windows.5`, `gh` `2.94.0` | Authenticated as `Dikshu143644` |
| **Ollama** | Installed (upgrade pending) | `0.40.18` | Optional local LLM backend (`http://localhost:11434`) |
| **Python Media Stack** | Installed | `cv2 5.0.0.93`, `PIL 12.3.0`, `numpy 2.5.1`, `mediapipe 0.10.35`, `matplotlib 3.11.1`, `pydantic 2.13.4`, `google-genai 2.8.0`, `uvicorn 0.49.0` | Core vision, mocap, procedural synthesis, and API runtime |

---

## 3. External Tools Not Locally Installed (Graceful Adapter Strategy)

The following tools are **not** pre-installed on this machine and are **not** force-installed due to the 16.33 GB free disk budget and 8 GB RAM constraint:
- OpenToonz, Synfig Studio, Pencil2D, Krita, Natron, Audacity, Godot, Rive, Friction, Effekseer, FreeMoCap, Manim.

**Architectural Solution:**
- All core rendering executes natively via **Blender 5.1.2**, **FFmpeg**, **Headless Chromium (Three.js + SVG + Canvas)**, **OpenCV + Pillow + MediaPipe**, and **Edge-TTS + NumPy/SciPy Procedural Audio**.
- Dedicated **interoperable adapters** for OpenToonz (`.tnz` scene manifests), Synfig (`.sif` XML generator), Krita (`.kra` / layer spec), Natron (`.ntp` Python node script), Godot (`.tscn` scene exporter), and Audacity (`mod-script-pipe` / `.lof` macro) automatically detect local binaries if installed later and generate valid project files today.
