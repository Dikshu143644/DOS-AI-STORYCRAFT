# DOS AI STORYCRAFT — System Architecture

## Overview
**DOS AI STORYCRAFT** is an autonomous, multi-agent AI animation, VFX, and hybrid-reality production studio designed to execute end-to-end cinematic pipelines from a single natural-language creative brief.

```
                         ┌─────────────────────────────────────┐
                         │   User Brief / DOS Studio OS UI     │
                         └──────────────────┬──────────────────┘
                                            ▼
                         ┌─────────────────────────────────────┐
                         │  DOS Creative Director Orchestrator │
                         │  - Intent & Style Classification    │
                         │  - Dynamic Agent & Skill Selection  │
                         │  - DAG Parallel Execution & State   │
                         │  - QA Revision Feedback Loop        │
                         └──────┬───────────┬───────────┬──────┘
                                │           │           │
            ┌───────────────────┘           │           └───────────────────┐
            ▼                               ▼                               ▼
┌───────────────────────┐     ┌──────────────────────────┐     ┌───────────────────────┐
│  30+ Specialist Agents│     │   28+ Reusable Skills    │     │  20 Video Workflows   │
│  - Preproduction (6)  │◄───►│  - SKILL.md Specs        │◄───►│  - 2D / Anime / 3D    │
│  - Animation (7)      │     │  - Input/Output Contracts│     │  - Explainers / Ads   │
│  - VFX & Camera (5)   │     │  - Quality Standards     │     │  - Hybrid Reality     │
│  - Post & Audio (7)   │     └──────────────────────────┘     └───────────────────────┘
│  - Studio Ops (5)     │
└───────────┬───────────┘
            │
            ▼
┌───────────────────────────────────────────────────────────────────────────────────┐
│                      Unified Software Integration Bus                             │
│  [Blender 5.1.2]  [FFmpeg]  [Chromium/Three.js/SVG]  [OpenCV/MediaPipe]  [Audio]  │
│  + Graceful Project-File Adapters: OpenToonz, Synfig, Krita, Natron, Godot, Manim │
└───────────────────────────────┬───────────────────────────────┬───────────────────┘
                                ▼                               ▼
                 ┌─────────────────────────────┐  ┌─────────────────────────────┐
                 │ Asset & Continuity Manager  │  │ Automated Quality Control   │
                 │ - Character Identity Locks  │  │ - ffprobe & Frame Integrity │
                 │ - Versioning & Caching      │  │ - Palette / Motion / LUFS   │
                 │ - PNG/SVG/WAV/MP4/glTF/USD  │  │ - Auto-Repair Loop          │
                 └─────────────────────────────┘  └─────────────────────────────┘
```

## Core Design Principles
1. **Hardware-Aware Autonomy:** Tuned for Windows 11 on Intel i5-1035G1 (8 GB RAM, integrated UHD GPU) using ResourceManager throttling, `BLENDER_EEVEE` / `BLENDER_WORKBENCH`, and streaming FFmpeg pipelines.
2. **Dynamic Orchestration:** The Central Director builds a per-project DAG based on the selected workflow—never invoking irrelevant agents.
3. **Interoperability & Continuity:** Every character, prop, environment, and audio stem is registered in the Asset & Continuity Manager with deterministic IDs, version hashes, and identity palettes.
4. **Closed-Loop Quality Control:** No render is marked complete merely because a file exists; the QA Inspector verifies duration, FPS, resolution, motion continuity, palette consistency, audio loudness, and A/V sync, returning failing stages to specialist agents for revision.
