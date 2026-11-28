# CHANGELOG

## [0.3.0] - 2026-11-28
### Added
- Single-pass multi-act Blender 5.1 EEVEE batch pre-renderer in `CentralProductionDirector` amortizing shader compilation on CPU/iGPU hardware.
- Executed and QA-verified all 3 mandatory 30-second real-world demonstrations:
  - `demos/demo_a_2d_cartoon/` (30.00s 2D Cartoon, QA 100.0/100)
  - `demos/demo_b_3d_vfx/` (30.00s Blender 5.1 EEVEE 3D + VFX + `.blend`, QA 96.32/100)
  - `demos/demo_c_hybrid_reality/` (30.00s DOS Hybrid Reality Animation, QA 99.56/100)
  - `demos/hybrid_experiments/` (4-preset Hybrid Reality quantitative benchmark report)
- Added `projects/` and `tmp_bench*/` to `.gitignore` and removed temporary benchmark files.

## [0.2.0] - 2026-11-28
### Added
- Core contracts, state store, hardware-aware `ResourceManager`, and `AssetContinuityManager`.
- 32 specialist AI agents, 28 reusable skills, 13 software adapters, 20 workflow DAGs, Central Production Director, Hybrid Reality engine, Automated QA Inspector, Research engine, DOS Studio OS dashboard, CLI, and 12-test `pytest` suite.

## [0.1.0] - 2026-11-28
### Added
- Initialized `Dikshu143644/DOS-AI-STORYCRAFT` repository, compatibility report, and technology evaluation matrix.
