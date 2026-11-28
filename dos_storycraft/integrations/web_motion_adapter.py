"""Web motion graphics adapter using Headless Chromium (Canvas/SVG/WebGL) with PIL fallback."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from PIL import Image, ImageDraw, ImageFont

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


def find_chromium_exe() -> Optional[Path]:
    """Locate Playwright Chromium / headless shell or system Edge/Chrome executable."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore

        with sync_playwright() as p:
            exe = Path(p.chromium.executable_path)
            if exe.exists():
                return exe
    except Exception:
        pass

    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        pw_root = Path(local_app) / "ms-playwright"
        if pw_root.exists():
            for pat in ("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe",
                        "chromium-*/chrome-win64/chrome.exe"):
                for cand in sorted(pw_root.glob(pat), reverse=True):
                    if cand.exists():
                        return cand

    for sys_path in (
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ):
        if sys_path.exists():
            return sys_path
    return None


def _build_motion_html(
    template: str,
    title: str,
    subtitle: str,
    width: int,
    height: int,
    palette: Sequence[str],
    metrics: Optional[List[Dict[str, Any]]] = None,
    transparent: bool = False,
) -> str:
    pal = list(palette) if palette else ["#0B1120", "#38BDF8", "#F59E0B", "#F8FAFC"]
    while len(pal) < 4:
        pal.append(pal[-1])
    bg_css = "transparent" if transparent else f"linear-gradient(135deg, {pal[0]} 0%, #050814 100%)"
    metrics_json = json.dumps(metrics or [
        {"label": "ENERGY", "value": 92},
        {"label": "PRECISION", "value": 88},
        {"label": "FLOW", "value": 95},
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  html, body {{
    margin: 0; padding: 0; width: {width}px; height: {height}px;
    overflow: hidden; background: {bg_css};
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  }}
  canvas, svg {{
    position: absolute; inset: 0; width: 100%; height: 100%;
  }}
</style>
</head>
<body>
<canvas id="stage" width="{width}" height="{height}"></canvas>
<script>
const W = {width}, H = {height};
const TEMPLATE = {json.dumps(template)};
const TITLE = {json.dumps(title)};
const SUBTITLE = {json.dumps(subtitle)};
const PAL = {json.dumps(pal)};
const METRICS = {metrics_json};
const TRANSPARENT = {json.dumps(transparent)};
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');

function easeOutCubic(x) {{ return 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3); }}

window.__renderAtTime = function(t, p) {{
  ctx.clearRect(0, 0, W, H);
  if (!TRANSPARENT) {{
    const grad = ctx.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, PAL[0]);
    grad.addColorStop(1, '#040711');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);
  }}

  // Subtle animated vector grid
  ctx.save();
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.12)';
  ctx.lineWidth = 1;
  const step = Math.round(W / 18);
  const shift = (p * step * 2) % step;
  for (let x = -step + shift; x < W + step; x += step) {{
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
  }}
  for (let y = 0; y < H; y += step) {{
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
  }}
  ctx.restore();

  if (TEMPLATE === 'threejs_webgl' || TEMPLATE === 'hud_overlay') {{
    // 3D wireframe polyhedron + orbiting orbital rings (deterministic projection)
    const cx = TEMPLATE === 'hud_overlay' ? W * 0.78 : W * 0.5;
    const cy = H * 0.5;
    const r = Math.min(W, H) * (TEMPLATE === 'hud_overlay' ? 0.18 : 0.25);
    const ay = p * Math.PI * 2.0;
    const ax = 0.45 + 0.25 * Math.sin(p * Math.PI * 2.0);
    const verts = [
      [-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
      [-1,-1, 1],[1,-1, 1],[1,1, 1],[-1,1, 1]
    ].map(([vx, vy, vz]) => {{
      const x1 = vx * Math.cos(ay) - vz * Math.sin(ay);
      const z1 = vx * Math.sin(ay) + vz * Math.cos(ay);
      const y2 = vy * Math.cos(ax) - z1 * Math.sin(ax);
      const z2 = vy * Math.sin(ax) + z1 * Math.cos(ax);
      const persp = 3.2 / (3.2 - z2 * 0.65);
      return [cx + x1 * r * persp, cy + y2 * r * persp];
    }});
    const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
    ctx.save();
    ctx.strokeStyle = PAL[1];
    ctx.lineWidth = 2.5;
    ctx.shadowColor = PAL[1];
    ctx.shadowBlur = 14;
    for (const [a, b] of edges) {{
      ctx.beginPath(); ctx.moveTo(verts[a][0], verts[a][1]); ctx.lineTo(verts[b][0], verts[b][1]); ctx.stroke();
    }}
    ctx.strokeStyle = PAL[2];
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(cx, cy, r * 1.55, r * 0.48, p * Math.PI, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }}

  if (TEMPLATE === 'svg_infographic' || TEMPLATE === 'hud_overlay') {{
    const barW = W * 0.34;
    const bx = W * 0.08;
    const by0 = H * 0.48;
    METRICS.forEach((m, idx) => {{
      const y = by0 + idx * (H * 0.11);
      const animVal = easeOutCubic(Math.min(1, p * 1.4 - idx * 0.12)) * (m.value / 100);
      ctx.fillStyle = 'rgba(255,255,255,0.12)';
      ctx.fillRect(bx, y, barW, H * 0.045);
      ctx.fillStyle = idx % 2 === 0 ? PAL[1] : PAL[2];
      ctx.fillRect(bx, y, barW * animVal, H * 0.045);
      ctx.fillStyle = PAL[3];
      ctx.font = `600 ${{Math.round(H * 0.028)}}px 'Segoe UI', sans-serif`;
      ctx.fillText(`${{m.label}}  ${{Math.round(animVal * 100)}}%`, bx, y - 8);
    }});
  }}

  // Kinetic Typography Hero Header
  const enter = easeOutCubic(Math.min(1, p * 2.2));
  ctx.save();
  ctx.globalAlpha = enter;
  const titleSize = Math.round(H * 0.072);
  ctx.font = `800 ${{titleSize}}px 'Segoe UI', sans-serif`;
  ctx.fillStyle = PAL[3];
  const tx = TEMPLATE === 'hud_overlay' || TEMPLATE === 'svg_infographic' ? W * 0.08 : W * 0.5;
  const ty = TEMPLATE === 'hud_overlay' || TEMPLATE === 'svg_infographic' ? H * 0.24 : H * 0.46 + (1 - enter) * 32;
  ctx.textAlign = TEMPLATE === 'hud_overlay' || TEMPLATE === 'svg_infographic' ? 'left' : 'center';
  ctx.fillText(TITLE, tx, ty);

  // Accent underline wipe
  ctx.fillStyle = PAL[2];
  const lineW = W * 0.26 * enter;
  const lx = ctx.textAlign === 'center' ? tx - lineW * 0.5 : tx;
  ctx.fillRect(lx, ty + 14, lineW, 5);

  ctx.font = `500 ${{Math.round(H * 0.036)}}px 'Segoe UI', sans-serif`;
  ctx.fillStyle = PAL[1];
  ctx.fillText(SUBTITLE, tx, ty + Math.round(H * 0.075));
  ctx.restore();
}};
window.__renderAtTime(0, 0);
</script>
</body>
</html>"""


def _pil_fallback_frames(
    output_dir: Path,
    template: str,
    title: str,
    subtitle: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    palette: Sequence[str],
    transparent: bool,
) -> List[Path]:
    pal = list(palette) if palette else ["#0B1120", "#38BDF8", "#F59E0B", "#F8FAFC"]
    while len(pal) < 4:
        pal.append(pal[-1])

    def _rgb(hx: str) -> tuple[int, int, int]:
        h = hx.lstrip("#")
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) == 6 else (56, 189, 248)

    bg = _rgb(pal[0])
    c1 = _rgb(pal[1])
    c2 = _rgb(pal[2])
    c3 = _rgb(pal[3])

    try:
        font_title = ImageFont.truetype("arialbd.ttf", max(20, int(height * 0.07)))
        font_sub = ImageFont.truetype("arial.ttf", max(14, int(height * 0.036)))
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    total_frames = max(1, int(round(duration_sec * fps)))
    paths: List[Path] = []
    for idx in range(total_frames):
        p = idx / max(1, total_frames - 1)
        enter = 1.0 - (1.0 - min(1.0, p * 2.2)) ** 3
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0) if transparent else bg + (255,))
        draw = ImageDraw.Draw(img, "RGBA")

        # Subtle kinetic ring
        cx, cy = width // 2, height // 2
        rad = int(min(width, height) * 0.28)
        ang_off = int(p * 360)
        draw.arc((cx - rad, cy - rad, cx + rad, cy + rad), start=ang_off, end=ang_off + 240, fill=c1 + (130,), width=4)
        draw.arc((cx - rad + 18, cy - rad + 18, cx + rad - 18, cy + rad - 18), start=-ang_off, end=-ang_off + 180, fill=c2 + (130,), width=3)

        tb = draw.textbbox((0, 0), title, font=font_title)
        tw = tb[2] - tb[0]
        ty = int(height * 0.42 + (1.0 - enter) * 28)
        draw.text(((width - tw) // 2, ty), title, font=font_title, fill=c3 + (int(255 * enter),))
        lw = int(width * 0.24 * enter)
        draw.rectangle(((width - lw) // 2, ty + int(height * 0.09), (width + lw) // 2, ty + int(height * 0.09) + 4), fill=c2 + (255,))

        sb = draw.textbbox((0, 0), subtitle, font=font_sub)
        sw = sb[2] - sb[0]
        draw.text(((width - sw) // 2, ty + int(height * 0.12)), subtitle, font=font_sub, fill=c1 + (int(255 * enter),))

        fpath = output_dir / f"frame_{idx + 1:05d}.png"
        (img if transparent else img.convert("RGB")).save(fpath, format="PNG")
        paths.append(fpath)
    return paths


class WebMotionAdapter(SoftwareAdapter):
    """Renders kinetic typography, SVG motion graphics, HUDs, and 3D WebGL via Playwright Chromium."""

    adapter_id = "web_motion"
    name = "Chromium Web Motion & SVG/Canvas"
    category = "motion_graphics_webgl"

    def probe(self) -> AdapterStatus:
        exe = find_chromium_exe()
        pw_ok = False
        try:
            import playwright.sync_api  # type: ignore  # noqa: F401

            pw_ok = True
        except Exception:
            pw_ok = False

        native = bool(exe and pw_ok)
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if native else "fallback",
            executable_path=str(exe) if exe else None,
            capabilities=[
                AdapterCapability(
                    name="render_motion_graphics",
                    description="Deterministic Canvas/SVG/WebGL kinetic typography & HUD frame capture",
                    supported_formats=["png", "html"],
                    native_execution=native,
                )
            ],
            notes="Headless Chromium + Playwright ready." if native else "Using PIL kinetic graphics fallback.",
        )

    def render_motion_frames(
        self,
        output_dir: Path | str,
        template: str = "kinetic_typography",
        title: str = "DOS AI STORYCRAFT",
        subtitle: str = "Multi-Agent Production Pipeline",
        width: int = 1280,
        height: int = 720,
        fps: int = 24,
        duration_sec: float = 2.0,
        palette: Optional[Sequence[str]] = None,
        metrics: Optional[List[Dict[str, Any]]] = None,
        transparent: bool = False,
    ) -> Dict[str, Any]:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        pal = list(palette) if palette else ["#0B1120", "#38BDF8", "#F59E0B", "#F8FAFC"]
        html_path = out_dir / "motion_scene.html"
        html_body = _build_motion_html(
            template=template,
            title=title,
            subtitle=subtitle,
            width=width,
            height=height,
            palette=pal,
            metrics=metrics,
            transparent=transparent,
        )
        html_path.write_text(html_body, encoding="utf-8")

        total_frames = max(1, int(round(duration_sec * fps)))
        frames: List[Path] = []
        mode = "chromium_playwright"

        try:
            import base64
            from playwright.sync_api import sync_playwright  # type: ignore

            with sync_playwright() as pw:
                launch_kwargs: Dict[str, Any] = {"headless": True}
                exe = find_chromium_exe()
                if exe is not None and exe.exists():
                    launch_kwargs["executable_path"] = str(exe)
                browser = pw.chromium.launch(**launch_kwargs)
                try:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.goto(html_path.resolve().as_uri(), wait_until="load")
                    for idx in range(total_frames):
                        t_sec = idx / max(1, fps)
                        progress = idx / max(1, total_frames - 1)
                        data_url = page.evaluate(
                            f"""() => {{
                                window.__renderAtTime({t_sec:.6f}, {progress:.6f});
                                const c = document.getElementById('stage');
                                return c ? c.toDataURL('image/png') : null;
                            }}"""
                        )
                        fpath = out_dir / f"frame_{idx + 1:05d}.png"
                        if isinstance(data_url, str) and data_url.startswith("data:image/png;base64,"):
                            fpath.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
                        else:
                            page.screenshot(path=str(fpath), omit_background=transparent)
                        frames.append(fpath)
                finally:
                    browser.close()
        except Exception as exc:
            mode = f"pil_fallback ({type(exc).__name__})"
            frames = _pil_fallback_frames(
                output_dir=out_dir,
                template=template,
                title=title,
                subtitle=subtitle,
                width=width,
                height=height,
                fps=fps,
                duration_sec=duration_sec,
                palette=pal,
                transparent=transparent,
            )

        return {
            "mode": mode,
            "html_path": str(html_path),
            "frames": [str(f) for f in frames],
            "frame_count": len(frames),
        }
