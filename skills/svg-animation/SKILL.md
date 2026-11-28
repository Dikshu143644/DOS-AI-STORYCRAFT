---
name: svg-animation
description: Deterministic, resolution-independent vector SVG animation using Python svgwrite/DOM templates, stroke-dasharray morphing, SMIL/JS timeline hooks, and headless Chromium/Cairo rasterization.
tools:
  - python
  - chromium
  - ffmpeg
version: "1.0.0"
---

## Overview

`svg-animation` builds razor-sharp vector animations for explainers, technical diagrams, UI/HUD callouts, logos, and clean 2D vector characters. Rather than relying on non-deterministic real-time browser timers (`requestAnimationFrame`), it drives every SVG attribute (`transform`, `stroke-dashoffset`, `d`, `opacity`, `viewBox`) from an explicit pure function of frame time `renderAtTime(t_sec)` evaluated deterministically in headless Chromium or Python `svgwrite` + `cairosvg`.

## Tools & Dependencies

- **Python 3.11+**: `svgwrite`, `lxml` / `xml.etree.ElementTree`, `cairosvg` (fast static/direct SVG->PNG rasterizer when CSS filters/fonts aren't complex).
- **Headless Chromium (Playwright / DevTools)**: Evaluates `window.__seekFrame(t_sec)` on HTML+SVG templates with full CSS filters, `<foreignObject>`, WebFonts, and `clipPath` support.
- **FFmpeg**: Compiles transparent PNG frames into ProRes 4444 or H.264 video.

## Workflow

1. **Author Clean Hierarchical SVG Template**:
   - Define explicit `viewBox="0 0 W H"`, `<defs>` (linear/radial gradients, reusable `<g>` symbols, `clipPath` masks), and semantic element IDs (`#node_api`, `#conn_line_1`).
   - Use `vector-effect="non-scaling-stroke"` where line weights must stay constant during zoom transitions.
2. **Bind Deterministic Timeline Controller (`window.__seekFrame(t)`)**:
   - Never use CSS `animation` wall-clock playback for frame capture; compute interpolated values analytically from `t` using cubic-bezier / spring equations.
   - Drive line-drawing reveals via `stroke-dasharray = L` and `stroke-dashoffset = L * (1 - progress)` where `L = path.getTotalLength()`.
3. **Rasterize Deterministically at Target Resolution**:
   - Step `frame = 0 .. N-1`, set `t = frame / fps`, call `window.__seekFrame(t)` (or generate per-frame SVG via Python), and capture transparent RGBA PNG (`omitBackground: true`).
4. **Verify Sharpness & Bounding Fit**:
   - Check that no SVG text or arrow overflows `viewBox` margins (`>= 4%` safe zone) and alpha transparency is preserved when used as an overlay.

## Examples

### Example 1: Deterministic Line-Reveal & Spring Scale SVG Controller (JS + Python)
```html
<svg id="stage" viewBox="0 0 1920 1080" width="1920" height="1080" xmlns="http://www.w3.org/2000/svg">
  <path id="wire" d="M 240 540 C 600 240, 1320 840, 1680 540"
        fill="none" stroke="#38BDF8" stroke-width="6" stroke-linecap="round"/>
</svg>
<script>
window.__seekFrame = function(t) {
  const path = document.getElementById("wire");
  const len = path.getTotalLength();
  const p = Math.min(1, Math.max(0, t / 1.5));
  const eased = 1 - Math.pow(1 - p, 3);
  path.setAttribute("stroke-dasharray", len.toFixed(2));
  path.setAttribute("stroke-dashoffset", (len * (1 - eased)).toFixed(2));
};
</script>
```

## Input / Output Formats

- **Inputs**: Diagram/scene vector specification JSON (`elements`, `keyframes`, `palette_hex`, `fps`, `duration_sec`).
- **Outputs**: Self-contained `.svg` / `.html` timeline bundle, RGBA frame sequence (`svg_%04d.png`), optional `.mp4`/`.mov`.

## Quality Standards

- **Zero Real-Time Drift**: Frame capture uses deterministic `t = frame / fps` seeking, guaranteeing repeatable outputs across runs.
- **Anti-Aliased Crispness**: Rendered directly at native target resolution (`1920x1080` or higher) without raster upscaling.
- **Safe Margins**: All labels and vector glyphs stay within `[0.04W, 0.96W] x [0.05H, 0.95H]`.
- **Valid Path Data**: Zero `NaN` or `Infinity` coordinates in `d` attributes or `transform` matrices.

## Error Handling

- **Chromium Font Fallback / Missing WebFont**: Embed local system/bundled `.woff2` via `@font-face` data URI or use deterministic SVG `<path>` glyph outlines.
- **`getTotalLength()` Returns `0` on Empty Path**: Guard `len = Math.max(1.0, path.getTotalLength())` before computing `stroke-dashoffset`.
- **Chromium Memory Growth Across Long Sequences**: Reuse single page instance and clear canvas/DOM caches every `120` frames, or route simple vector frames through Python `cairosvg`.

## Reference Documentation

- `skills/motion-graphics/SKILL.md`
- `skills/2d-character-animation/SKILL.md`
- `skills/node-compositing/SKILL.md`
