"""Cinematic 2.5D parallax plate animator with volumetric light shafts, particles, and captions."""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Optional, Sequence

import cv2
import numpy as np


def render_plate_cinema_frames(
    plate_path: Path | str,
    output_dir: Path | str,
    width: int = 1280,
    height: int = 720,
    fps: int = 24,
    duration_sec: float = 10.0,
    camera_move: str = "push_in",
    mood: str = "cinematic",
    subtitle_text: Optional[str] = None,
    overlay_frames: Optional[Sequence[Path]] = None,
    seed: int = 42,
) -> List[Path]:
    """Animate a rich 16:9 artwork/photo plate into fluid sub-pixel cinema frames.

    Applies sub-pixel affine camera motion (push_in, pull_out, pan_right, orbit_drift),
    breathing volumetric light beams, multi-depth luminous embers/fireflies, subtle
    atmospheric mist shimmer, optional transparent HUD overlay, and crisp glass caption bar.
    """
    src = Path(plate_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    img_bgr = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise FileNotFoundError(f"Plate image could not be loaded: {src}")

    # Upscale source with 16% bleed margin so smooth camera pan/zoom never clips edges
    src_h, src_w = img_bgr.shape[:2]
    target_ratio = width / max(1, height)
    src_ratio = src_w / max(1, src_h)
    pad_scale = 1.18
    canvas_w = int(round(width * pad_scale))
    canvas_h = int(round(height * pad_scale))
    if src_ratio >= target_ratio:
        scaled_h = canvas_h
        scaled_w = max(canvas_w, int(round(canvas_h * src_ratio)))
    else:
        scaled_w = canvas_w
        scaled_h = max(canvas_h, int(round(canvas_w / max(0.01, src_ratio))))
    base_hi = cv2.resize(img_bgr, (scaled_w, scaled_h), interpolation=cv2.INTER_LANCZOS4)
    # Center crop to pad_scale canvas
    cx0 = (scaled_w - canvas_w) // 2
    cy0 = (scaled_h - canvas_h) // 2
    base_hi = base_hi[cy0 : cy0 + canvas_h, cx0 : cx0 + canvas_w].copy()

    total_frames = max(1, int(round(duration_sec * fps)))
    rng = np.random.default_rng(seed)

    # Pre-generate parallax floating embers / pollen particles
    n_particles = 42
    p_x = rng.uniform(0.0, width, n_particles)
    p_y = rng.uniform(0.0, height, n_particles)
    p_vx = rng.uniform(-16.0, 22.0, n_particles)
    p_vy = rng.uniform(-24.0, -6.0, n_particles)
    p_rad = rng.uniform(1.6, 4.8, n_particles)
    p_phase = rng.uniform(0.0, math.tau, n_particles)

    mood_low = mood.lower()
    if "scifi" in mood_low or "cyber" in mood_low:
        glow_bgr = np.array([255, 200, 120], dtype=np.float32)  # cool cyan-amber
    elif "curious" in mood_low or "warm" in mood_low or "uplift" in mood_low:
        glow_bgr = np.array([120, 205, 255], dtype=np.float32)  # warm honey gold
    else:
        glow_bgr = np.array([145, 210, 250], dtype=np.float32)  # champagne gold

    # Precompute smooth radial light mask for volumetric breath
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = xx / max(1, width)
    ny = yy / max(1, height)

    # Subtle edge vignette
    vx = (nx - 0.5) * 2.0
    vy = (ny - 0.5) * 2.0
    vignette = np.clip(1.0 - 0.22 * (vx * vx + vy * vy), 0.70, 1.0)[..., None].astype(np.float32)

    frames: List[Path] = []
    move_low = camera_move.lower()

    for idx in range(total_frames):
        u = idx / max(1, total_frames - 1)
        ease = 0.5 - 0.5 * math.cos(math.pi * u)  # smooth S-curve easing
        t_sec = idx / max(1, fps)

        # Compute sub-pixel viewport crop from base_hi -> (width, height)
        if "pull" in move_low or "crane" in move_low:
            zoom = 1.13 - 0.11 * ease
            dx = (u - 0.5) * 0.04 * width
            dy = (0.5 - ease) * 0.03 * height
        elif "pan" in move_low or "orbit" in move_low:
            zoom = 1.08 + 0.04 * math.sin(math.pi * u)
            dx = (ease - 0.5) * 0.08 * width
            dy = math.sin(u * math.tau * 0.5) * 0.018 * height
        else:  # push_in default
            zoom = 1.02 + 0.12 * ease
            dx = (0.5 - ease) * 0.025 * width + math.sin(t_sec * 0.7) * 3.0
            dy = (0.5 - ease) * 0.018 * height + math.cos(t_sec * 0.5) * 2.0

        # Affine matrix mapping output (width, height) into base_hi
        scale = 1.0 / max(1.0, zoom) * pad_scale
        # Simpler direct warpAffine using center-scaled coordinates:
        M = np.array(
            [
                [1.0 / zoom * (width / canvas_w) * pad_scale, 0.0, 0.0],
                [0.0, 1.0 / zoom * (height / canvas_h) * pad_scale, 0.0],
            ],
            dtype=np.float32,
        )
        # Map center of base_hi -> center of output + sub-pixel pan
        src_cx = canvas_w * 0.5 + dx
        src_cy = canvas_h * 0.5 + dy
        inv_s = zoom / pad_scale
        M = np.array(
            [
                [inv_s, 0.0, width * 0.5 - src_cx * inv_s],
                [0.0, inv_s, height * 0.5 - src_cy * inv_s],
            ],
            dtype=np.float32,
        )
        frame = cv2.warpAffine(
            base_hi,
            M,
            (width, height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        ).astype(np.float32)

        # Whisper-subtle screen-blended volumetric god-ray shimmer (glow_bgr is already 0..255)
        ray_cx = 0.38 + 0.24 * u
        ray_dist = np.abs((nx - ray_cx) * 0.85 + (ny - 0.12) * 0.52)
        godray = np.exp(-ray_dist * ray_dist * 32.0) * (1.0 - ny * 0.72)
        pulse = 0.08 + 0.035 * math.sin(t_sec * 1.4)
        frame += godray[..., None] * glow_bgr * pulse * (1.0 - np.clip(frame / 255.0, 0.0, 1.0))

        # Floating luminous embers / dust motes
        overlay_glow = np.zeros((height, width, 3), dtype=np.float32)
        for j in range(n_particles):
            px = (p_x[j] + p_vx[j] * t_sec + 18.0 * math.sin(t_sec * 0.9 + p_phase[j])) % width
            py = (p_y[j] + p_vy[j] * t_sec) % height
            twinkle = 0.45 + 0.55 * math.sin(t_sec * 3.1 + p_phase[j])
            r_int = max(1, int(round(p_rad[j] * (0.7 + 0.35 * twinkle))))
            cv2.circle(
                overlay_glow,
                (int(px), int(py)),
                r_int * 2,
                (float(glow_bgr[0] * 0.22 * twinkle), float(glow_bgr[1] * 0.22 * twinkle), float(glow_bgr[2] * 0.22 * twinkle)),
                -1,
                lineType=cv2.LINE_AA,
            )
            cv2.circle(
                overlay_glow,
                (int(px), int(py)),
                max(1, r_int // 2),
                (170.0 * twinkle, 195.0 * twinkle, 220.0 * twinkle),
                -1,
                lineType=cv2.LINE_AA,
            )
        frame = frame + cv2.GaussianBlur(overlay_glow, (5, 5), 1.5) * (1.0 - np.clip(frame / 255.0, 0.0, 1.0))

        # Optional RGBA overlay (e.g., Hybrid Reality HUD runes)
        if overlay_frames:
            ov_path = overlay_frames[min(idx, len(overlay_frames) - 1)]
            if ov_path.exists():
                ov = cv2.imread(str(ov_path), cv2.IMREAD_UNCHANGED)
                if ov is not None and ov.shape[:2] != (height, width):
                    ov = cv2.resize(ov, (width, height), interpolation=cv2.INTER_LINEAR)
                if ov is not None and ov.ndim == 3 and ov.shape[2] == 4:
                    alpha = (ov[:, :, 3:4].astype(np.float32) / 255.0) * 0.92
                    frame = frame * (1.0 - alpha) + ov[:, :, :3].astype(np.float32) * alpha

        frame = np.clip(frame * vignette, 0, 255).astype(np.uint8)

        # Smooth fade in/out at chapter edges
        if u < 0.04:
            frame = (frame.astype(np.float32) * (0.45 + 0.55 * (u / 0.04))).astype(np.uint8)
        elif u > 0.96:
            frame = (frame.astype(np.float32) * (0.45 + 0.55 * ((1.0 - u) / 0.04))).astype(np.uint8)

        # Subtle frosted glass lower-third subtitle pill (timed per sentence without awkward cutoff)
        if subtitle_text and subtitle_text.strip() and 0.05 < u < 0.94:
            raw_txt = subtitle_text.strip()
            parts = [p.strip() for p in raw_txt.replace("! ", ". ").replace("? ", ". ").split(". ") if p.strip()]
            if len(parts) >= 2:
                txt = parts[0] + "." if u < 0.50 else parts[min(len(parts) - 1, 1)].rstrip(".") + "."
            else:
                txt = raw_txt
            if len(txt) > 96:
                txt = txt[:93].rsplit(" ", 1)[0] + "..."
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = max(0.46, width / 2200.0)
            thick = max(1, int(round(width / 800.0)))
            (tw, th), _ = cv2.getTextSize(txt, font, font_scale, thick)
            bx0 = max(24, (width - tw) // 2 - 22)
            bx1 = min(width - 24, (width + tw) // 2 + 22)
            by1 = height - 26
            by0 = by1 - th - 22
            roi = frame[by0:by1, bx0:bx1].astype(np.float32)
            blurred = cv2.GaussianBlur(roi, (15, 15), 0)
            frame[by0:by1, bx0:bx1] = np.clip(blurred * 0.58 + 18.0, 0, 255).astype(np.uint8)
            cv2.rectangle(frame, (bx0, by0), (bx1, by1), (210, 200, 185), 1, lineType=cv2.LINE_AA)
            cv2.putText(
                frame,
                txt,
                ((width - tw) // 2, by1 - 11),
                font,
                font_scale,
                (248, 244, 236),
                thick,
                lineType=cv2.LINE_AA,
            )

        out_f = out_dir / f"frame_{idx + 1:05d}.png"
        cv2.imwrite(str(out_f), frame, [int(cv2.IMWRITE_PNG_COMPRESSION), 1])
        frames.append(out_f)

    return frames
