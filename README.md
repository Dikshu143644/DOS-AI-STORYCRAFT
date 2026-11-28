# DOS AI STORYCRAFT

**Autonomous Multi-Agent AI Animation, VFX, Hybrid Reality & Cinematic Video Production Ecosystem**

[![CI](https://github.com/Dikshu143644/DOS-AI-STORYCRAFT/actions/workflows/ci.yml/badge.svg)](https://github.com/Dikshu143644/DOS-AI-STORYCRAFT/actions/workflows/ci.yml)

**DOS AI STORYCRAFT** is a complete autonomous animation studio powered by **32 specialist AI agents**, **28 reusable production skills**, **20 dedicated video workflows**, **13 software integration adapters** (Blender 5.1.2 EEVEE, FFmpeg 9.0.2, Headless Chromium/Three.js/SVG, OpenCV/Pillow/MediaPipe 2D, Edge-TTS/NumPy Audio + Preston Blair Visemes, plus OpenToonz/Synfig/Krita/Natron/Godot/Manim/Audacity/Ollama), an original **DOS Hybrid Reality Animation** compositor, an **Automated Quality Control** closed-loop repair engine, and the **DOS Studio OS** web dashboard.

---

## Key Capabilities

- **Central Autonomous Production Director (`dos_storycraft/director/`)**: Classifies natural-language briefs, dynamically selects relevant agents/skills/integrations, executes stage DAGs in parallel, drives real audio/video rendering, and auto-revises outputs that fail QA.
- **32 Specialist AI Agents (`dos_storycraft/agents/` & `.codex/`)**: Creative Director, Storytelling, Cartoon, Anime, 2D Animation, 3D Animation, Character Design, Character Consistency, Environment Design, Storyboard, Cinematography, Motion Graphics, VFX, Particle Effects, Volumetric Simulation, Motion Capture, Procedural Graphics, Explainer Video, Sound Design, Voice & Dialogue, Lip Sync, Video Editing, Compositing, Color Grading, Rendering, Quality Control, Research & Innovation, Software Integration, Resource Management, Publishing & Export, plus Hybrid Reality & Music Scoring specialists.
- **28 Reusable Skills (`skills/*/SKILL.md`)**: Validated studio playbooks covering 2D/3D animation, anime, cartoon, consistency, lighting, camera, Blender automation, OpenToonz, mocap, particles, volumetrics, compositing, SVG, audio, lip-sync, editing, grading, rendering, and hybrid animation.
- **DOS Hybrid Reality Animation (`dos_storycraft/hybrid_reality/`)**: Original methodology blending 2D cel characters, 3D Blender atmospheric backdrops, volumetric mist/god-rays, rim lighting, particle systems, and HUD overlays with quantitative benchmarking.
- **20 Production Workflows (`dos_storycraft/workflows/`)**: Tailored pipelines for 2D Cartoon, Anime, 3D Story, Cinematic Film, Animal Story, Children's, Emotional, Comedy, Fantasy, Sci-Fi, Educational, Scientific Explainer, Tech Explainer, Product Commercial, Motion Graphics, Documentary, Game Cinematic, Music-Sync, Hybrid Reality, and Custom formats.
- **Hardware-Aware Execution (`dos_storycraft/resources/`)**: Tailored for CPU/iGPU systems (tested on Windows 11, Intel Core i5-1035G1, 8 GB RAM, Intel UHD Graphics) with 5 quality tiers (`draft`, `preview`, `standard`, `high`, `cinematic`).
- **DOS Studio OS Web App (`dos_storycraft/dashboard/`)**: FastAPI + Apple iOS / visionOS-inspired Spatial Glassmorphism Bento Grid SaaS web interface featuring bespoke studio artwork, Apple-style pill buttons and segmented controls, live hardware telemetry, one-click production launch, showcase demo players, and full inspector modals.

---

## Quick Start

```powershell
# 1. Install dependencies (on Windows systems blocking pip.exe, use python -m pip)
python -m pip install -r requirements.txt

# 2. Check environment, adapters, agents, skills, and workflows
python -m dos_storycraft.cli status
python -m dos_storycraft.cli agents
python -m dos_storycraft.cli skills
python -m dos_storycraft.cli workflows

# 3. Produce a video from a creative brief
python -m dos_storycraft.cli produce `
  --title "Kitten in the Moonlight" `
  --brief "Create a 30-second emotional animated story about a kitten that loses its mother and finds a new family." `
  --duration 30 `
  --quality preview

# 4. Run the 3 mandatory 30-second demonstration productions
python demos/run_demos.py

# 5. Launch DOS Studio OS Dashboard
python -m dos_storycraft.cli dashboard --port 8765

# 6. Run automated test suite
pytest -v
```

---

## Documentation
- [System Architecture](ARCHITECTURE.md)
- [Environment Compatibility Report](docs/ENVIRONMENT_COMPATIBILITY_REPORT.md)
- [Technology Research Matrix](docs/TECHNOLOGY_RESEARCH.md)
- [User & Developer Guide](docs/USER_GUIDE.md)
- [Roadmap](ROADMAP.md) | [Project State](PROJECT_STATE.md) | [Execution Log](EXECUTION_LOG.md) | [Changelog](CHANGELOG.md)
