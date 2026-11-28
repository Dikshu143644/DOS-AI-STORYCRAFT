# CHANGELOG

## [0.5.0] - 2026-11-28
### Added — Apple iOS / visionOS Spatial Glassmorphism SaaS Web App
- **Spatial Glassmorphism Bento SaaS UI (`dos_storycraft/dashboard/static/`):** Redesigned DOS Studio OS in Apple iOS / visionOS style with floating translucent navigation dock (`backdrop-filter: blur(32px) saturate(190%)`), 12-column Bento Grid layout, Apple-style pill buttons, segmented Quality Tier selector, interactive duration slider, searchable 32-agent/28-skill/20-workflow/13-adapter views, Demo Showcase cards with generated poster art, and Project Inspector modal.
- **Custom Studio Artwork (`dos_storycraft/dashboard/static/assets/`):** Generated bespoke 3D spatial glassmorphism hero (`hero_spatial_studio.jpg`) and showcase cards (`bento_2d_animation.jpg`, `bento_3d_cinema.jpg`, `bento_hybrid_reality.jpg`).
- **Dashboard API & Test Verification (`dos_storycraft/dashboard/server.py`):** Added `/api/produce` media URL hydration, `/api/demos` `summary` compatibility, headless Chromium visual verification, and `pytest -v` (`12/12 passed`).

## [0.4.0] - 2026-11-28
### Upgraded Visual & Narrative Production Quality
- **Three.js PBR + UnrealBloomPass Cinema Engine (`dos_storycraft/integrations/web_motion_adapter.py`):** Replaced primitive 2D canvas shapes with real `three@0.170.0` WebGL PBR rendering (`RoomEnvironment` IBL, `ACESFilmicToneMapping`, `UnrealBloomPass`, `Reflector` marble reflections, `TextGeometry` beveled 3D typography, custom GLSL volumetric light-shaft cones) served via an ephemeral HTTP runtime server into Headless Chromium.
- **3 Continuous Multi-Act 3D Worlds:** Implemented `study_orb_story`, `ancient_gate_story`, and `studio_logo_convergence` ("DOS AI STORYCRAFT" converging iridescent cards & liquid gold/magenta ribbons).
- **Multi-Act 2D Animation Props (`dos_storycraft/integrations/anim2d_adapter.py`):** Added distinct per-scene architectural & prop rendering (timber lantern workshop, rotating clockwork bridge gears, sunrise ray fan) eliminating repetitive frames.
- **Continuous Chapter Orchestration (`dos_storycraft/director/orchestrator.py`):** Eliminated repetitive 3–4s cut loops by rendering continuous 10s evolving chapters per act for 3D Cinema and Hybrid Reality.
- **Re-rendered & QA-Verified All 3 Demos:**
  - Demo A: `30.00s` `854x480@15fps` (`2.77 MB`), QA **100.0/100**
  - Demo B: `30.00s` `1280x720@24fps` (`10.51 MB`), QA **98.75/100**
  - Demo C: `30.00s` `854x480@15fps` (`6.12 MB`), QA **98.07/100**

## [0.3.0] - 2026-11-28
### Added
- Single-pass Blender 5.1 EEVEE batch pre-renderer, initial 30s demos, and hybrid reality benchmark suite.

## [0.2.0] - 2026-11-28
### Added
- Core contracts, 32 specialist agents, 28 skills, 20 workflows, 13 software adapters, Central Production Director, QA Inspector, Research engine, DOS Studio OS dashboard, CLI, and 12-test `pytest` suite.

## [0.1.0] - 2026-11-28
### Added
- Initialized `Dikshu143644/DOS-AI-STORYCRAFT` repository, compatibility report, and technology evaluation matrix.
