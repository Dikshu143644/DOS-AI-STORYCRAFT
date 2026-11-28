# Technology Research & Integration Evaluation Matrix

This document evaluates open-source animation, motion graphics, VFX, audio, lip-sync, and AI technologies for **DOS AI STORYCRAFT**, tailored for commercial safety, CLI/API automation, and 8 GB RAM / Intel i5-1035G1 execution.

---

## 1. Animation Engines

| Technology | Category | License | Commercial Use | Maintenance | Hardware Fit (8GB/iGPU) | Integration Verdict |
|---|---|---|---|---|---|---|
| **Blender 5.1.2** | 3D / Grease Pencil 2D / VFX / Cycles & EEVEE | GPL v2+ | Yes (outputs fully owned) | Very Active | Good (`BLENDER_EEVEE`, `BLENDER_WORKBENCH`, `-b` headless) | **CORE ACTIVE ADAPTER** (Installed & verified) |
| **OpenCV + Pillow + Cairo/SVG** | Procedural 2D Cel, Vector & Compositing | Apache 2.0 / MIT | Yes | Very Active | Excellent (CPU-fast, low RAM) | **CORE ACTIVE ADAPTER** |
| **MediaPipe** | Markerless Motion Capture (Pose/Face/Hands) | Apache 2.0 | Yes | Active | Good (CPU inference) | **CORE ACTIVE ADAPTER** (Installed) |
| **OpenToonz** | Traditional 2D & Bone/Mesh Animation | Modified BSD | Yes | Active | Moderate | **Project-File + CLI Adapter** (`.tnz` manifest + binary auto-detect) |
| **Synfig Studio** | 2D Vector Tweening | GPL v3 | Yes | Active | Good | **Project-File + CLI Adapter** (`.sif` XML generator + `synfig` CLI) |
| **Pencil2D** | Lightweight Frame-by-Frame 2D | GPL v2 | Yes | Active | Excellent | **Spec & PNG-Sequence Interop** |
| **Godot** | Real-Time 2D/3D Engine & Cutscenes | MIT | Yes | Very Active | Good | **Scene Exporter Adapter** (`.tscn` / `.gd` camera rig generator) |
| **Rive** | Interactive Vector State-Machine Animation | Proprietary Editor / MIT Runtimes | Yes | Active | Excellent | **Runtime Web Embedding Adapter** (`@rive-app/canvas` compatible) |

## 2. Motion Graphics & WebGL Engines

| Technology | Category | License | Commercial Use | Maintenance | Hardware Fit | Integration Verdict |
|---|---|---|---|---|---|---|
| **Three.js + Headless Chromium** | Real-Time 3D WebGL & Shaders | MIT | Yes | Very Active | Excellent | **CORE ACTIVE ADAPTER** (Playwright Chromium verified) |
| **SVG / HTML5 Canvas + Playwright** | Kinetic Typography, HUDs, Vector Motion | MIT / Web Standards | Yes | Evergreen | Excellent | **CORE ACTIVE ADAPTER** |
| **Theatre.js** | Keyframe Timeline & Curve Choreography | Apache 2.0 (`@theatre/core`) | Yes | Active | Excellent | **Timeline Schema & Web Sequencer Integration** |
| **SVG.js** | Programmatic SVG Morphing & Vector FX | MIT | Yes | Active | Excellent | **Supported in Web Motion Adapter** |
| **Friction** | 2D Motion Graphics (Fork of Enve) | GPL v3 | Yes | Active | Good | **SVG/PNG Interchange + Spec Adapter** |
| **Manim** | Mathematical & Explainer Animation | MIT | Yes | Very Active | Good (requires LaTeX/Cairo for full) | **Script Template & Vector Motion Equivalent** |

## 3. Visual Effects & Simulation

| Technology | Category | License | Commercial Use | Maintenance | Hardware Fit | Integration Verdict |
|---|---|---|---|---|---|---|
| **Blender EEVEE Volumetrics + Particle Systems** | Smoke, Fire, Mist, Sparks, Physics | GPL v2+ | Yes | Very Active | Good at 720p/1080p tuned samples | **CORE ACTIVE ADAPTER** |
| **NumPy/OpenCV Procedural Particle & Glow Engine** | 2D/Hybrid Sparks, Embers, Rain, God-Rays, Bloom | BSD / Apache 2.0 | Yes | Very Active | Excellent | **CORE ACTIVE ADAPTER** |
| **OpenVDB** | Sparse Volumetric Grids (`.vdb`) | MPL 2.0 | Yes | Very Active | Moderate | **Blender `.vdb` / Procedural Density Field Adapter** |
| **Natron** | Node-Based VFX Compositing | GPL v2+ | Yes | Maintenance mode | Moderate | **`.ntp` Python Node-Graph Script Adapter** |
| **Effekseer** | Real-Time Particle VFX | MIT | Yes | Active | Excellent | **Sprite-Sheet / Particle Descriptor Adapter** |
| **FreeMoCap** | Multi-Camera Markerless Motion Capture | GPL v3 | Yes | Active | Moderate | **MediaPipe-Compatible Skeleton JSON Adapter** |

## 4. Audio, Voice, Lip-Sync & Post-Production

| Technology | Category | License | Commercial Use | Maintenance | Hardware Fit | Integration Verdict |
|---|---|---|---|---|---|---|
| **FFmpeg** | Encoding, Muxing, Grading, Transitions, `ffprobe` | LGPL / GPL | Yes | Very Active | Excellent | **CORE ACTIVE ADAPTER** |
| **Edge-TTS** | Neural Speech Synthesis | MIT | Yes | Active | Excellent (lightweight) | **CORE ACTIVE ADAPTER** (with offline formant fallback) |
| **NumPy / SciPy Procedural Audio Engine** | SFX, Foley, Ambient Beds, Music Scores, Mastering (-14 LUFS) | BSD | Yes | Very Active | Excellent | **CORE ACTIVE ADAPTER** |
| **Amplitude/Formant Viseme Aligner + Rhubarb-Compatible Schema** | Lip-Sync Timing (`A-H, X` Preston Blair visemes) | MIT | Yes | Evergreen | Excellent | **CORE ACTIVE ADAPTER** |
| **Kokoro-82M / Piper** | Offline Neural TTS | Apache 2.0 / GPL v3 | Yes | Very Active | Tight on 8GB RAM | **Optional Local TTS Plugin Hook** |
| **Krita / Audacity** | Digital Painting / Audio Editing | GPL v3 / GPL v2 | Yes | Very Active | Good | **Project-File & Pipe Macro Adapters** |
