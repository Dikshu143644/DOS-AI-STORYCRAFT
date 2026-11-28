---
name: motion-graphics
description: Broadcast-grade kinetic typography, data visualizations, lower-thirds, isometric tech explainers, and UI callouts using HTML/Canvas/Three.js, Manim adapters, and FFmpeg overlays.
tools:
  - python
  - chromium
  - ffmpeg
  - manim_adapter
version: "1.0.0"
---

## Overview

`motion-graphics` produces crisp kinetic typography, animated charts, product callouts, lower-thirds, and scientific/tech explainers (`tech_explainer`, `scientific_explainer`, `product_commercial`, `motion_graphics`). It enforces editorial typography hierarchy, staggered micro-timings (`60 ms`–`120 ms` cascade offsets), overshoot/settle spring curves, and seamless transparent overlay delivery for compositing or standalone rendering.

## Tools & Dependencies

- **Chromium Headless + HTML5 Canvas / SVG / Three.js**: Driven by deterministic `window.__seekFrame(t)` timeline scripts.
- **Python 3.11+**: `Pillow`, `matplotlib`/`numpy` (data chart geometry export), `manim` adapter (for mathematical equations/LaTeX transforms when installed).
- **FFmpeg**: Crisp `libx264` RGB/alpha ProRes rendering, `drawtext` fallback for lightweight title cards.

## Workflow

1. **Structure Information Hierarchy & Grid**:
   - Define safe title grid (`10%` outer margin for broadcast/social safe zones) and maximum `<= 7` words per kinetic title beat so viewers read comfortably within shot duration.
   - Lock 2-font pairing (display sans + monospace/body) and 3-tier color hierarchy (`bg_surface`, `primary_ink`, `accent_highlight`).
2. **Choreograph Staggered Entrance & Exit Beats**:
   - Stagger sibling cards/list items by `3`–`5` frames (`~125 ms` at `24 fps`) using `cubic-bezier(0.16, 1, 0.3, 1)` ease-out for entrances and snappy `cubic-bezier(0.7, 0, 0.84, 0)` ease-in for exits.
   - Avoid static dead air: keep subtle ambient drift (`2`–`4 px` parallax or subtle progress bar sweep) during reading holds.
3. **Animate Data & Diagrams Progressively**:
   - Count numeric KPIs smoothly from `0 -> target` (`Intl.NumberFormat`), reveal line charts left-to-right via clip-rect/dashoffset, and highlight active nodes synced to voiceover timestamps (`word_timestamps.json`).
4. **Render Deterministic Frames**:
   - Capture RGBA PNGs via headless Chromium (or Manim CLI / Pillow fallback) at exact preset resolution and `fps`.
5. **Sync to Narration / Beat Markers**:
   - Align kinetic word/card impacts within `+/- 2` frames (`83 ms`) of voiceover emphasis or music downbeats.

## Examples

### Example 1: Word-Timestamp-Synced Kinetic Typography Timeline (Python -> JSON Cue Sheet)
```python
def build_kinetic_cues(words: list[dict], max_words_per_card: int = 4) -> list[dict]:
    """Group ASR/TTS word timestamps into readable kinetic typography cards."""
    cards = []
    for i in range(0, len(words), max_words_per_card):
        chunk = words[i : i + max_words_per_card]
        cards.append({
            "text": " ".join(w["word"] for w in chunk),
            "start_sec": chunk[0]["start"],
            "end_sec": chunk[-1]["end"] + 0.35,
            "stagger_step_sec": 0.08,
        })
    return cards
```

## Input / Output Formats

- **Inputs**: Explainer script / KPI data JSON, `word_timestamps.json` or beat markers, brand palette (`hex`), `ShotSpec`.
- **Outputs**: Interactive/renderable HTML/SVG bundle, RGBA overlay frames (`mograph_%04d.png`), or finished `.mp4`.

## Quality Standards

- **Legibility Contrast**: Text-to-backdrop contrast ratio `>= 4.5:1` (use subtle dark scrim `rgba(10,12,18,0.65)` behind floating text over busy plates).
- **Reading Hold Budget**: Every on-screen phrase remains readable for `>= max(1.2s, word_count * 0.32s)`.
- **Zero Text Clipping / Overlap**: Bounding boxes verified non-overlapping at peak scale.
- **Smooth Sub-Pixel Motion**: Anti-aliased font/vector rendering with zero jagged nearest-neighbor scaling.

## Error Handling

- **Text Overflowing Card Bounds**: Dynamically clamp font size or wrap to 2 lines with `line-height: 1.15` before frame capture.
- **Manim / LaTeX Not Installed**: Automatically render math symbols via SVG MathJax/KaTeX in Chromium or high-DPI `matplotlib.mathtext` PNG fallback.
- **Audio Narration Longer Than Card Hold**: Extend `end_sec` of final card to `audio_end + 0.4s` before encoding.

## Reference Documentation

- `skills/svg-animation/SKILL.md`
- `skills/music-synchronization/SKILL.md`
- `skills/node-compositing/SKILL.md`
