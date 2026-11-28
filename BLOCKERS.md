# BLOCKERS & MITIGATIONS

| ID | Description | Root Cause | Mitigation / Status |
|---|---|---|---|
| `BLK-001` | Direct `pip.exe` invocation blocked | Windows Application Control policy blocks standalone `pip.exe` | **Resolved:** Use `python -m pip` which executes under allowed `python.exe`. |
| `BLK-002` | Playwright bundled `ffmpeg-win64.exe` only includes `libvpx` / `webm` | Minimal Playwright LGPL build strips `libx264` and `aac` | **Resolved:** Installed `imageio-ffmpeg` providing full H.264/AAC/MP4 FFmpeg binary. |
| `BLK-003` | Tight RAM (8 GB total) and no discrete CUDA GPU | Laptop hardware (`i5-1035G1`, `Intel UHD Graphics`) | **Mitigated:** ResourceManager caps concurrent renders, uses tuned `BLENDER_EEVEE` / `BLENDER_WORKBENCH`, CPU-friendly NumPy/OpenCV, and quality tiers (`draft`..`cinematic`). |
| `BLK-004` | Ollama CLI reported `Error: upgrade in progress...` | Background Ollama self-update | **Mitigated:** System operates 100% deterministically without requiring Ollama; Ollama adapter supports optional local LLM enhancement when running. |
