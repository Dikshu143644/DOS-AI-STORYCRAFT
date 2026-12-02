# CHANGELOG

## [0.7.0] - 2026-12-02
### Added & Fixed — Dynamic Prompt Actors, Zero-Noise SFX, Scroll Cinema & 3D Exploded Model
- **Dynamic Prompt-to-3D Scene & Actor Engine (`dos_storycraft/integrations/prompt_scene_engine.py`, `image_gen_adapter.py`, `web_motion_adapter.py`, `orchestrator.py`):** Replaced generic fallback gate templates with real prompt parsing (`actor`, `action`, `setting`, `mood`) so custom prompts like `"cat is walking"`, `"rocket in space"`, or `"robot in city"` generate articulated walking/flying Three.js 3D actors and matching environments in both Image Lab and Video Studio.
- **100% Noise-Free Audio & SFX (`audio_adapter.py`):** Removed white-noise static generators from all procedural SFX and room ambience, replacing them with phase-coherent harmonic synthesis, physical droplets/bells, smooth sub-bass glides, and `< 7.5 kHz` low-pass de-hissing (`hi_freq_hiss_ratio <= 0.000025`).
- **Pro Apple Web Interactions (`index.html`, `styles.css`, `app.js`, `exploded_3d.js`, `server.py`):**
  - **15 Rotating Wallpapers (`/api/wallpapers`):** Preserves `studio_wallpaper.jpg` while automatically rotating Hero & background across 15 curated backdrops on every page refresh.
  - **60-Frame Scroll-Scrub Cinema Stage (`scroll_frames/frame_001..060.jpg`):** Sticky scroll-driven HD `<canvas>` with 4 milestone chapters.
  - **Horizontal Scroll Walkthrough Rail:** Interactive horizontal snap-scrolling cards explaining every studio capability.
  - **Interactive 3D Model Opening Viewer (`/vendor/three/` + `exploded_3d.js`):** Real-time Three.js modular rig with **Fan-Out** (linear split + live callout pins), **See-Through** (clear glass housing), **Rebuild** (technician sequential reassembly), and **Power-Up** (ignition coils + beam projection).
  - **GitHub Profile Socials Footer (`/api/profile-socials`):** Verified links from `Dikshu143644` (GitHub, LinkedIn, Instagram, Pinterest, Email).

## [0.6.0] - 2026-12-02
### Upgraded — Editorial Atelier UI, Image Lab, Time-Locked Audio & Feature-Grade Plates
- **Apple Editorial Film Atelier UI (`dos_storycraft/dashboard/`):** Replaced neon dark aesthetic with a custom warm travertine architectural studio backdrop (`studio_wallpaper.jpg`), crisp ivory Apple Liquid Glass cards, tactile ink buttons, interactive **Image Lab** (`POST /api/generate-image` + `"Animate into Video →"`), non-blocking **Async Video Studio** (`POST /api/produce/start` + `/api/jobs/{id}` with live keyframe preview), interactive **32/32 Specialist Agent Runner** (`POST /api/agents/{id}/run`), interactive **Workflows**, live **Re-Probe Engines**, and live **Hybrid Reality Benchmark**.
- **Eliminated Blocky 3D Primitives:** Generated bespoke Ghibli/UE5 Act I–III story plates + `render_plate_cinema_frames` 2.5D sub-pixel camera parallax compositor (`plate_motion.py`) and atmospheric `ImageGenerationAdapter` (`image_gen_adapter.py`).
- **Time-Locked Per-Act Voice & SFX Sync (`orchestrator.py`, `audio_adapter.py`, `preproduction.py`):** Synthesizes per-scene Edge-TTS neural voice stems placed cleanly at each act's exact start timestamp with sentence-matched captions (`subtitles.srt`), beat-locked entrance/action/climax SFX (`clockwork`, `stone_gate_rumble`, `magic_chime`, `whoosh_riser`, `boom_impact`), and `-14 LUFS` sidechain music ducking.
- **Full 32/32 Agent Activation:** Added `activate_all_agents=True` studio-wide activation pass and interactive UI controls so every specialist agent contributes telemetry and artifacts.
- **Verified Demos & Tests:** Demo A (**99.25**), Demo B (**100.0**), Demo C (**100.0**), Playwright Chromium E2E (`0` errors), and `pytest -v` (**12/12 passed**).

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
