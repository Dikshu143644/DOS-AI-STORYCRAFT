"""Procedural 2D Cartoon & Anime renderer (PIL + OpenCV + NumPy) and MediaPipe pose helper."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


def _hex_to_rgb(hex_color: str, default: Tuple[int, int, int] = (230, 130, 75)) -> Tuple[int, int, int]:
    h = str(hex_color).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return default
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return default


def _shade_rgb(rgb: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    return (
        max(0, min(255, int(rgb[0] * factor))),
        max(0, min(255, int(rgb[1] * factor))),
        max(0, min(255, int(rgb[2] * factor))),
    )


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for fname in ("seguisb.ttf", "arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(fname, size)
        except Exception:
            continue
    return ImageFont.load_default()


_SKY_PALETTES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]] = {
    "twilight_forest": ((16, 24, 54), (66, 48, 108), (28, 42, 68), (22, 46, 42)),
    "sunset": ((38, 22, 68), (235, 118, 82), (82, 42, 74), (42, 34, 48)),
    "night": ((8, 12, 28), (26, 42, 78), (18, 28, 52), (16, 26, 36)),
    "neon_scifi": ((10, 14, 34), (24, 72, 116), (18, 32, 68), (14, 22, 42)),
    "day": ((56, 134, 218), (168, 218, 250), (74, 132, 112), (54, 118, 66)),
    "pastel_storybook": ((118, 152, 228), (246, 198, 216), (112, 148, 138), (94, 148, 96)),
}


def _env_key(environment: str, mood: str) -> str:
    txt = f"{environment} {mood}".lower()
    if "scifi" in txt or "cyber" in txt or "lab" in txt or "tech" in txt:
        return "neon_scifi"
    if "sunset" in txt or "golden" in txt or "warm" in txt:
        return "sunset"
    if "night" in txt or "moon" in txt or "mystery" in txt:
        return "night"
    if "child" in txt or "storybook" in txt or "pastel" in txt:
        return "pastel_storybook"
    if "day" in txt or "bright" in txt or "sunny" in txt:
        return "day"
    return "twilight_forest"


def _render_parallax_background(
    width: int,
    height: int,
    progress: float,
    environment: str,
    mood: str,
    style: str,
    cam_pan_x: float = 0.0,
) -> Image.Image:
    key = _env_key(environment, mood)
    sky_top, sky_bot, hill_far, hill_near = _SKY_PALETTES[key]

    # Fast vertical sky gradient via NumPy
    y_grad = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top_arr = np.array(sky_top, dtype=np.float32)[None, None, :]
    bot_arr = np.array(sky_bot, dtype=np.float32)[None, None, :]
    sky_rgb = np.clip(top_arr * (1.0 - y_grad) + bot_arr * y_grad, 0, 255).astype(np.uint8)
    sky_rgb = np.broadcast_to(sky_rgb, (height, width, 3)).copy()
    img = Image.fromarray(sky_rgb, mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    # Stars & Moon / Sun
    if key in ("twilight_forest", "night", "neon_scifi", "sunset"):
        rng = random.Random(101)
        for i in range(42):
            sx = int((rng.uniform(0, width) - cam_pan_x * 0.1) % width)
            sy = int(rng.uniform(height * 0.04, height * 0.45))
            twinkle = 140 + int(105 * math.sin(progress * math.pi * 4.0 + i))
            r = 2 if i % 5 == 0 else 1
            draw.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 250, 230, twinkle))

    celestial_x = int(width * 0.76 - cam_pan_x * 0.12)
    celestial_y = int(height * 0.22)
    celestial_r = max(20, int(height * 0.075))
    glow_col = (255, 236, 175, 42) if key != "neon_scifi" else (70, 235, 255, 46)
    for mult, alp in ((2.4, 24), (1.7, 42), (1.25, 70)):
        rr = int(celestial_r * mult)
        draw.ellipse(
            (celestial_x - rr, celestial_y - rr, celestial_x + rr, celestial_y + rr),
            fill=(glow_col[0], glow_col[1], glow_col[2], alp),
        )
    draw.ellipse(
        (celestial_x - celestial_r, celestial_y - celestial_r, celestial_x + celestial_r, celestial_y + celestial_r),
        fill=(255, 248, 222, 240) if key != "neon_scifi" else (180, 250, 255, 235),
    )

    # Drifting soft clouds (parallax layer 1)
    for c_idx in range(4):
        cx = int(((c_idx * width * 0.34) + progress * width * 0.08 - cam_pan_x * 0.22) % (width + 240)) - 120
        cy = int(height * (0.16 + (c_idx % 2) * 0.10))
        cw = int(width * 0.18)
        ch = int(height * 0.06)
        c_col = (255, 240, 245, 58) if key in ("sunset", "pastel_storybook", "day") else (160, 185, 230, 38)
        draw.ellipse((cx, cy, cx + cw, cy + ch), fill=c_col)
        draw.ellipse((cx + cw // 4, cy - ch // 2, cx + cw * 3 // 4, cy + ch // 2), fill=c_col)

    # Far mountains / skyline silhouette (parallax layer 2)
    horizon_y = int(height * 0.68)
    far_pts: List[Tuple[float, float]] = [(-40, height)]
    steps = 12
    for i in range(steps + 1):
        px = -40 + (width + 80) * (i / steps)
        world_x = (px + cam_pan_x * 0.35) / max(1, width)
        if key == "neon_scifi":
            # Sci-fi city skyline blocks
            bh = height * (0.14 + 0.12 * ((i * 7) % 5) / 4.0)
            far_pts.append((px, horizon_y - bh))
            if i < steps:
                far_pts.append((px + (width + 80) / steps * 0.92, horizon_y - bh))
        else:
            mh = height * (0.12 + 0.10 * math.sin(world_x * 5.2 + 0.8) + 0.04 * math.cos(world_x * 11.0))
            far_pts.append((px, horizon_y - mh))
    far_pts.append((width + 40, height))
    draw.polygon(far_pts, fill=(hill_far[0], hill_far[1], hill_far[2], 235))

    # Atmospheric mist band between far and near layers
    mist_band = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    mdraw = ImageDraw.Draw(mist_band, "RGBA")
    mdraw.rectangle((0, int(horizon_y - height * 0.09), width, int(horizon_y + height * 0.07)), fill=(sky_bot[0], sky_bot[1], sky_bot[2], 70))
    mist_band = mist_band.filter(ImageFilter.GaussianBlur(radius=max(4, height // 36)))
    img = Image.alpha_composite(img, mist_band)
    draw = ImageDraw.Draw(img, "RGBA")

    # Midground rolling hills & trees / structures (parallax layer 3)
    near_pts: List[Tuple[float, float]] = [(-40, height)]
    for i in range(17):
        px = -40 + (width + 80) * (i / 16.0)
        wx = (px + cam_pan_x * 0.65) / max(1, width)
        ny = horizon_y + height * 0.03 - height * 0.035 * math.sin(wx * 4.2)
        near_pts.append((px, ny))
    near_pts.append((width + 40, height))
    draw.polygon(near_pts, fill=(hill_near[0], hill_near[1], hill_near[2], 255))

    # Stylized trees or sci-fi beacons in midground
    tree_col = _shade_rgb(hill_near, 0.72)
    for t_idx in range(6):
        tx = int(((t_idx * width * 0.21 + 40) - cam_pan_x * 0.72) % (width + 120)) - 60
        ty = int(horizon_y + height * 0.02)
        if key == "neon_scifi":
            bh = int(height * (0.14 + (t_idx % 3) * 0.04))
            draw.rectangle((tx - 10, ty - bh, tx + 10, ty + 10), fill=(26, 40, 72, 235))
            draw.rectangle((tx - 3, ty - bh + 8, tx + 3, ty - 6), fill=(64, 224, 255, 190))
        else:
            th = int(height * (0.16 + (t_idx % 3) * 0.045))
            draw.rectangle((tx - 5, ty - th // 3, tx + 5, ty + 14), fill=(52, 36, 28, 240))
            draw.polygon([(tx, ty - th), (tx - th // 3, ty - th // 4), (tx + th // 3, ty - th // 4)], fill=(tree_col[0], tree_col[1], tree_col[2], 245))

    # Foreground ground plane with grass tufts
    ground_top = int(height * 0.74)
    g_col = _shade_rgb(hill_near, 0.78)
    draw.rectangle((0, ground_top, width, height), fill=(g_col[0], g_col[1], g_col[2], 255))
    draw.line((0, ground_top, width, ground_top), fill=_shade_rgb(hill_near, 1.18) + (180,), width=3)

    # Distinct Act Props so every scene environment looks visually unique
    env_low = environment.lower()
    if "workshop" in env_low or "studio" in env_low:
        # Cozy timber arches & hanging glowing paper lanterns
        beam_col = (58, 38, 28, 240)
        draw.rectangle((0, 0, int(width * 0.06), height), fill=beam_col)
        draw.rectangle((int(width * 0.94), 0, width, height), fill=beam_col)
        draw.rectangle((0, 0, width, int(height * 0.07)), fill=beam_col)
        for l_idx in range(3):
            lx = int(width * (0.22 + l_idx * 0.28) + math.sin(progress * math.pi * 2 + l_idx) * 8)
            ly = int(height * (0.20 + (l_idx % 2) * 0.07))
            draw.line((lx, 0, lx, ly - 18), fill=(210, 170, 120, 210), width=2)
            draw.ellipse((lx - 32, ly - 24, lx + 32, ly + 24), fill=(255, 196, 86, 55))
            draw.rounded_rectangle((lx - 14, ly - 16, lx + 14, ly + 18), radius=6, fill=(255, 205, 105, 235), outline=(140, 62, 24, 255), width=2)
    elif "corridor" in env_low or "bridge" in env_low or "clockwork" in env_low or "tower" in env_low:
        # Giant turning golden clockwork gears & stone bridge balustrade
        for g_idx, (gx, gy, gr, teeth) in enumerate([
            (int(width * 0.18), int(height * 0.34), int(height * 0.17), 12),
            (int(width * 0.82), int(height * 0.38), int(height * 0.21), 14),
        ]):
            rot = progress * math.pi * (2.0 if g_idx == 0 else -1.5)
            draw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), outline=(218, 165, 68, 165), width=max(4, int(height * 0.018)))
            draw.ellipse((gx - gr // 2, gy - gr // 2, gx + gr // 2, gy + gr // 2), outline=(245, 200, 105, 145), width=3)
            for t_i in range(teeth):
                ang = rot + (2.0 * math.pi * t_i / teeth)
                x0, y0 = gx + math.cos(ang) * (gr - 4), gy + math.sin(ang) * (gr - 4)
                x1, y1 = gx + math.cos(ang) * (gr + 16), gy + math.sin(ang) * (gr + 16)
                draw.line((x0, y0, x1, y1), fill=(245, 195, 92, 190), width=max(4, int(height * 0.015)))
        # Bridge rail
        rail_y = int(ground_top - height * 0.06)
        draw.line((0, rail_y, width, rail_y), fill=(120, 140, 175, 190), width=4)
        for px in range(0, width, max(40, width // 10)):
            draw.rectangle((px - 4, rail_y, px + 4, ground_top), fill=(90, 108, 142, 210))
    elif "horizon" in env_low or "overlook" in env_low or "sunrise" in env_low:
        # Radiant golden sunbeam fan & celebratory floating lanterns
        sun_x, sun_y = int(width * 0.5), int(height * 0.36)
        for r_idx in range(7):
            a = -2.4 + r_idx * 0.35 + math.sin(progress * math.pi * 2) * 0.05
            draw.polygon(
                [(sun_x, sun_y), (sun_x + math.cos(a - 0.08) * width, sun_y + math.sin(a - 0.08) * width), (sun_x + math.cos(a + 0.08) * width, sun_y + math.sin(a + 0.08) * width)],
                fill=(255, 224, 145, 26),
            )

    if key != "neon_scifi":
        tuft_col = _shade_rgb(hill_near, 1.25)
        for g_idx in range(28):
            gx = int(((g_idx * width / 27.0) - cam_pan_x) % width)
            gy = ground_top + int((g_idx % 4) * height * 0.04 + 8)
            sway = int(4 * math.sin(progress * math.pi * 4.0 + g_idx))
            draw.line((gx, gy, gx - 5 + sway, gy - 14), fill=tuft_col + (210,), width=2)
            draw.line((gx, gy, gx + 4 + sway, gy - 12), fill=tuft_col + (210,), width=2)

    return img


def _draw_mouth_viseme(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float,
    viseme: str,
    ink: Tuple[int, int, int, int],
    mood: str,
) -> None:
    v = viseme.upper()
    mw = 13.0 * scale
    if v in ("X", "A"):
        if "happy" in mood or "smile" in mood:
            draw.arc((cx - mw, cy - 6 * scale, cx + mw, cy + 8 * scale), start=15, end=165, fill=ink, width=max(2, int(2.5 * scale)))
        else:
            draw.line((cx - mw * 0.85, cy, cx + mw * 0.85, cy), fill=ink, width=max(2, int(2.4 * scale)))
    elif v in ("B", "F"):
        draw.rounded_rectangle(
            (cx - mw * 0.9, cy - 4 * scale, cx + mw * 0.9, cy + 5 * scale),
            radius=int(3 * scale),
            fill=(245, 245, 250, 255),
            outline=ink,
            width=max(2, int(2 * scale)),
        )
    elif v in ("C", "H"):
        draw.ellipse(
            (cx - mw * 0.85, cy - 6 * scale, cx + mw * 0.85, cy + 7 * scale),
            fill=(155, 42, 58, 255),
            outline=ink,
            width=max(2, int(2 * scale)),
        )
        draw.chord(
            (cx - mw * 0.65, cy + 1 * scale, cx + mw * 0.65, cy + 7 * scale),
            start=0,
            end=180,
            fill=(235, 118, 128, 255),
        )
    elif v == "D":
        draw.ellipse(
            (cx - mw, cy - 8 * scale, cx + mw, cy + 11 * scale),
            fill=(140, 32, 48, 255),
            outline=ink,
            width=max(2, int(2.2 * scale)),
        )
        draw.chord(
            (cx - mw * 0.6, cy + 2 * scale, cx + mw * 0.6, cy + 11 * scale),
            start=0,
            end=180,
            fill=(235, 116, 126, 255),
        )
    else:  # E / G rounded
        draw.ellipse(
            (cx - mw * 0.6, cy - 6 * scale, cx + mw * 0.6, cy + 8 * scale),
            fill=(150, 38, 54, 255),
            outline=ink,
            width=max(2, int(2 * scale)),
        )


def _draw_character(
    canvas: Image.Image,
    cx: float,
    ground_y: float,
    scale: float,
    progress: float,
    frame_idx: int,
    char_spec: Dict[str, Any],
    viseme: str = "X",
    style: str = "anime",
    facing: int = 1,
) -> None:
    draw = ImageDraw.Draw(canvas, "RGBA")
    palette = char_spec.get("palette_hex") or ["#F97316", "#FFF7ED", "#1E293B", "#38BDF8"]
    primary = _hex_to_rgb(palette[0], (242, 125, 58))
    secondary = _hex_to_rgb(palette[1] if len(palette) > 1 else "#FFF4E6", (255, 244, 230))
    accent = _hex_to_rgb(palette[2] if len(palette) > 2 else "#1E293B", (34, 44, 68))
    eye_rgb = _hex_to_rgb(palette[3] if len(palette) > 3 else "#38BDF8", (56, 189, 248))

    archetype = str(char_spec.get("species_or_archetype", "hero")).lower()
    mood = str(char_spec.get("expression", "happy")).lower()
    action = str(char_spec.get("action", "walk_talk")).lower()

    ink = (18, 20, 30, 255)
    outline_w = max(2, int(round((3.4 if style == "cartoon" else 2.6) * scale)))

    # Squash-and-stretch + bounce kinematics
    cycle = progress * math.pi * 4.0
    bob = abs(math.sin(cycle)) * 10.0 * scale if "walk" in action or "run" in action else math.sin(cycle * 0.5) * 4.0 * scale
    squash_y = 1.0 - 0.04 * math.sin(cycle * 2.0)
    squash_x = 1.0 + 0.03 * math.sin(cycle * 2.0)

    s = scale
    hip_y = ground_y - 54.0 * s * squash_y - bob
    torso_h = 66.0 * s * squash_y
    torso_w = 46.0 * s * squash_x
    shoulder_y = hip_y - torso_h
    head_r = 36.0 * s
    head_cx = cx + facing * 3.0 * s
    head_cy = shoulder_y - head_r * 0.85

    # Ground contact shadow
    sh_rx = int(38 * s * (1.0 - bob / (60 * s + 1)))
    draw.ellipse(
        (cx - sh_rx, ground_y - 7 * s, cx + sh_rx, ground_y + 7 * s),
        fill=(10, 12, 22, 95),
    )

    # Tail / Cape behind body
    tail_swing = math.sin(cycle * 0.8) * 18.0 * s
    if any(k in archetype for k in ("fox", "cat", "animal", "wolf", "dog")):
        tail_pts = [
            (cx - facing * 12 * s, hip_y - 10 * s),
            (cx - facing * 58 * s, hip_y - 34 * s + tail_swing),
            (cx - facing * 74 * s, hip_y - 52 * s + tail_swing * 1.2),
            (cx - facing * 42 * s, hip_y - 8 * s + tail_swing * 0.5),
        ]
        draw.polygon(tail_pts, fill=primary + (255,), outline=ink, width=outline_w)
        # Tail tip
        draw.ellipse(
            (cx - facing * 78 * s - 9 * s, hip_y - 55 * s + tail_swing * 1.2 - 9 * s,
             cx - facing * 78 * s + 9 * s, hip_y - 55 * s + tail_swing * 1.2 + 9 * s),
            fill=secondary + (255,),
            outline=ink,
            width=outline_w,
        )
    elif "hero" in archetype or "fantasy" in archetype:
        cape_pts = [
            (cx - facing * 10 * s, shoulder_y + 8 * s),
            (cx - facing * 52 * s, hip_y + 18 * s + tail_swing * 0.6),
            (cx - facing * 16 * s, hip_y + 24 * s),
        ]
        draw.polygon(cape_pts, fill=accent + (245,), outline=ink, width=outline_w)

    # Legs (articulated swing)
    leg_swing = math.sin(cycle) * 18.0 * s if ("walk" in action or "run" in action) else 4.0 * s
    for side, sw in ((-1, leg_swing), (1, -leg_swing)):
        lx0 = cx + side * 11 * s
        ly0 = hip_y - 4 * s
        lx1 = lx0 + sw
        ly1 = ground_y - 4 * s - max(0.0, -sw * 0.25)
        draw.line((lx0, ly0, lx1, ly1), fill=ink, width=max(5, int(13 * s)))
        draw.line((lx0, ly0, lx1, ly1), fill=accent + (255,), width=max(3, int(9 * s)))
        # Boot / paw
        draw.ellipse((lx1 - 9 * s, ly1 - 5 * s, lx1 + 11 * s, ly1 + 6 * s), fill=secondary + (255,), outline=ink, width=outline_w)

    # Back arm
    arm_swing = math.sin(cycle) * 20.0 * s
    draw.line(
        (cx - facing * torso_w * 0.42, shoulder_y + 12 * s, cx - facing * (torso_w * 0.55) - arm_swing * 0.6, hip_y - 4 * s),
        fill=ink,
        width=max(4, int(11 * s)),
    )
    draw.line(
        (cx - facing * torso_w * 0.42, shoulder_y + 12 * s, cx - facing * (torso_w * 0.55) - arm_swing * 0.6, hip_y - 4 * s),
        fill=primary + (255,),
        width=max(2, int(7 * s)),
    )

    # Torso with cel-shading + rim highlight
    draw.rounded_rectangle(
        (cx - torso_w * 0.5, shoulder_y, cx + torso_w * 0.5, hip_y),
        radius=int(16 * s),
        fill=primary + (255,),
        outline=ink,
        width=outline_w,
    )
    # Chest / belly patch
    draw.ellipse(
        (cx - torso_w * 0.28, shoulder_y + 10 * s, cx + torso_w * 0.28, hip_y - 8 * s),
        fill=secondary + (255,),
    )
    # Cel rim highlight on facing side
    rim_x = cx + facing * torso_w * 0.44
    draw.line((rim_x, shoulder_y + 12 * s, rim_x, hip_y - 12 * s), fill=(255, 255, 255, 130), width=max(2, int(3 * s)))

    # Front arm (gesturing when speaking)
    gesture = math.sin(cycle * 1.3) * 10.0 * s if viseme != "X" else 0.0
    hand_x = cx + facing * (torso_w * 0.65) + arm_swing * 0.7
    hand_y = hip_y - 10 * s - abs(gesture)
    draw.line((cx + facing * torso_w * 0.40, shoulder_y + 12 * s, hand_x, hand_y), fill=ink, width=max(4, int(11 * s)))
    draw.line((cx + facing * torso_w * 0.40, shoulder_y + 12 * s, hand_x, hand_y), fill=primary + (255,), width=max(2, int(7 * s)))
    draw.ellipse((hand_x - 6 * s, hand_y - 6 * s, hand_x + 6 * s, hand_y + 6 * s), fill=secondary + (255,), outline=ink, width=max(2, int(2 * s)))

    # Ears / Hair / Antenna
    if any(k in archetype for k in ("fox", "cat", "animal", "wolf")):
        ear_twitch = math.sin(progress * math.pi * 6.0) * 3.0 * s
        for side in (-1, 1):
            ex = head_cx + side * head_r * 0.58
            ey = head_cy - head_r * 0.55
            ear_pts = [
                (ex - 11 * s, ey + 8 * s),
                (ex + side * 6 * s, ey - 28 * s + ear_twitch),
                (ex + 11 * s, ey + 10 * s),
            ]
            draw.polygon(ear_pts, fill=primary + (255,), outline=ink, width=outline_w)
            inner_pts = [
                (ex - 5 * s, ey + 5 * s),
                (ex + side * 4 * s, ey - 17 * s + ear_twitch),
                (ex + 5 * s, ey + 6 * s),
            ]
            draw.polygon(inner_pts, fill=secondary + (255,))
    elif "rabbit" in archetype or "bunny" in archetype:
        for side in (-1, 1):
            ex = head_cx + side * head_r * 0.42
            draw.ellipse((ex - 9 * s, head_cy - head_r * 1.9, ex + 9 * s, head_cy - head_r * 0.55), fill=primary + (255,), outline=ink, width=outline_w)
    elif "robot" in archetype:
        draw.line((head_cx, head_cy - head_r, head_cx, head_cy - head_r - 18 * s), fill=ink, width=max(2, int(3 * s)))
        draw.ellipse((head_cx - 6 * s, head_cy - head_r - 24 * s, head_cx + 6 * s, head_cy - head_r - 12 * s), fill=eye_rgb + (255,), outline=ink, width=2)

    # Head shape
    head_fill = primary if any(k in archetype for k in ("fox", "cat", "rabbit", "animal", "robot")) else secondary
    draw.ellipse(
        (head_cx - head_r, head_cy - head_r * 0.92, head_cx + head_r, head_cy + head_r * 0.92),
        fill=head_fill + (255,),
        outline=ink,
        width=outline_w,
    )
    # Anime hair fringe for human / hero characters
    if not any(k in archetype for k in ("fox", "cat", "rabbit", "animal", "robot")):
        hair_pts = [
            (head_cx - head_r * 1.02, head_cy - head_r * 0.1),
            (head_cx - head_r * 0.78, head_cy - head_r * 0.98),
            (head_cx, head_cy - head_r * 1.08),
            (head_cx + head_r * 0.85, head_cy - head_r * 0.92),
            (head_cx + head_r * 1.02, head_cy - head_r * 0.1),
            (head_cx + head_r * 0.55, head_cy - head_r * 0.42),
            (head_cx + head_r * 0.15, head_cy - head_r * 0.22),
            (head_cx - head_r * 0.28, head_cy - head_r * 0.45),
        ]
        draw.polygon(hair_pts, fill=accent + (255,), outline=ink, width=outline_w)

    # Cheek / muzzle highlight
    if any(k in archetype for k in ("fox", "cat", "animal", "wolf")):
        draw.chord(
            (head_cx - head_r * 0.72, head_cy + 2 * s, head_cx + head_r * 0.72, head_cy + head_r * 0.9),
            start=0,
            end=180,
            fill=secondary + (255,),
        )

    # Expressive Eyes with automatic blinking every ~45 frames
    is_blink = (frame_idx % 48) in (45, 46)
    eye_y = head_cy - 3 * s
    eye_offset = 13.5 * s
    for side in (-1, 1):
        ex = head_cx + side * eye_offset + facing * 3.0 * s
        if is_blink:
            draw.arc((ex - 8 * s, eye_y - 3 * s, ex + 8 * s, eye_y + 5 * s), start=190, end=350, fill=ink, width=max(2, int(2.6 * s)))
        else:
            erx = 7.5 * s
            ery = 9.5 * s if style == "anime" else 8.0 * s
            draw.ellipse((ex - erx, eye_y - ery, ex + erx, eye_y + ery), fill=(252, 253, 255, 255), outline=ink, width=max(2, int(2 * s)))
            # Iris + pupil
            irx = 4.8 * s
            iry = 6.5 * s
            ix = ex + facing * 1.5 * s
            draw.ellipse((ix - irx, eye_y - iry, ix + irx, eye_y + iry), fill=eye_rgb + (255,))
            draw.ellipse((ix - irx * 0.55, eye_y - iry * 0.55, ix + irx * 0.55, eye_y + iry * 0.55), fill=(15, 18, 28, 255))
            # Anime specular catchlight
            draw.ellipse((ix - 3.2 * s, eye_y - 4.5 * s, ix - 0.5 * s, eye_y - 1.5 * s), fill=(255, 255, 255, 250))

        # Eyebrow
        brow_y = eye_y - 13 * s
        tilt = 3.0 * s if "determined" in mood else (-3.0 * s if "sad" in mood else 0.0)
        draw.line((ex - 7 * s, brow_y - side * tilt, ex + 7 * s, brow_y + side * tilt), fill=ink, width=max(2, int(2.4 * s)))

    # Cute nose for animal characters
    if any(k in archetype for k in ("fox", "cat", "rabbit", "animal", "wolf")):
        ny = head_cy + 8 * s
        nx = head_cx + facing * 4.0 * s
        draw.ellipse((nx - 3.5 * s, ny - 2.5 * s, nx + 3.5 * s, ny + 2.5 * s), fill=ink)

    # Lip-synced Mouth
    _draw_mouth_viseme(
        draw=draw,
        cx=head_cx + facing * 3.5 * s,
        cy=head_cy + 18.5 * s,
        scale=s,
        viseme=viseme,
        ink=ink,
        mood=mood,
    )


def _apply_vfx_and_post(
    img: Image.Image,
    progress: float,
    vfx_cues: Sequence[str],
    style: str,
    subtitle_text: Optional[str] = None,
) -> Image.Image:
    width, height = img.size
    cues_txt = " ".join(vfx_cues).lower()
    out = img

    # Bloom / Soft Anime Glow
    if "bloom" in cues_txt or "glow" in cues_txt or style == "anime":
        blur = out.convert("RGB").filter(ImageFilter.GaussianBlur(radius=max(4, height // 65)))
        base_rgb = out.convert("RGB")
        blended = ImageChops.screen(base_rgb, Image.blend(Image.new("RGB", out.size, (0, 0, 0)), blur, 0.24))
        out = blended.convert("RGBA")

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    # Anime radial speedlines
    if "speedline" in cues_txt or "action" in cues_txt:
        cx, cy = width // 2, height // 2
        max_r = math.hypot(width, height) * 0.65
        for i in range(36):
            ang = (2.0 * math.pi * i / 36.0) + progress * 0.3
            r0 = max_r * (0.48 + 0.14 * math.sin(progress * 18.0 + i))
            x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
            x1, y1 = cx + math.cos(ang) * max_r, cy + math.sin(ang) * max_r
            draw.line((x0, y0, x1, y1), fill=(255, 255, 255, 95), width=2)

    # Rain streaks
    if "rain" in cues_txt:
        rng = random.Random(77)
        for i in range(65):
            rx = int((rng.uniform(0, width) - progress * width * 0.4) % width)
            ry = int((rng.uniform(0, height) + progress * height * 2.5) % height)
            draw.line((rx, ry, rx - 8, ry + 24), fill=(195, 225, 255, 130), width=2)

    # Floating sparkles / fireflies / leaves
    if any(k in cues_txt for k in ("sparkle", "magic", "firefl", "ember", "leaf", "leaves", "petal")) or not cues_txt:
        rng = random.Random(303)
        is_leaf = "leaf" in cues_txt or "leaves" in cues_txt or "petal" in cues_txt
        for i in range(22):
            px = int((rng.uniform(0, width) + math.sin(progress * 6.0 + i) * 32) % width)
            py = int((rng.uniform(0, height) + (progress * height * 0.35 if is_leaf else -progress * height * 0.25)) % height)
            alpha = int(110 + 110 * abs(math.sin(progress * 8.0 + i)))
            col = (255, 185, 205, alpha) if is_leaf else (255, 228, 130, alpha)
            r = 4 if is_leaf else 3
            draw.ellipse((px - r, py - r, px + r, py + r), fill=col)

    # Subtle cinematic vignette via OpenCV radial mask
    out = Image.alpha_composite(out, overlay)
    arr = np.array(out.convert("RGB"), dtype=np.float32)
    yy, xx = np.ogrid[:height, :width]
    nx = (xx - width * 0.5) / (width * 0.5)
    ny = (yy - height * 0.5) / (height * 0.5)
    vig = np.clip(1.0 - 0.22 * (nx * nx + ny * ny), 0.72, 1.0)[:, :, None]
    arr = np.clip(arr * vig, 0, 255).astype(np.uint8)
    final_img = Image.fromarray(arr, mode="RGB")

    # Optional clean subtitle bar
    if subtitle_text:
        fdraw = ImageDraw.Draw(final_img, "RGBA")
        font = _load_font(max(16, int(height * 0.036)))
        bbox = fdraw.textbbox((0, 0), subtitle_text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_x, pad_y = 18, 8
        bx0 = max(16, (width - tw) // 2 - pad_x)
        by0 = height - th - pad_y * 2 - int(height * 0.04)
        bx1 = min(width - 16, bx0 + tw + pad_x * 2)
        by1 = by0 + th + pad_y * 2
        fdraw.rounded_rectangle((bx0, by0, bx1, by1), radius=10, fill=(10, 14, 24, 185))
        fdraw.text((bx0 + pad_x, by0 + pad_y - 2), subtitle_text, font=font, fill=(248, 250, 252, 255))

    return final_img


def extract_pose_landmarks(image_or_video: Path | str, max_frames: int = 30) -> Dict[str, Any]:
    """Extract normalized 2D pose landmarks via MediaPipe (with graceful OpenCV contour fallback)."""
    p = Path(image_or_video)
    if not p.exists():
        raise FileNotFoundError(f"Media not found: {p}")

    frames_bgr: List[np.ndarray] = []
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        img = cv2.imread(str(p))
        if img is not None:
            frames_bgr.append(img)
    else:
        cap = cv2.VideoCapture(str(p))
        try:
            while len(frames_bgr) < max_frames:
                ok, frm = cap.read()
                if not ok:
                    break
                frames_bgr.append(frm)
        finally:
            cap.release()

    if not frames_bgr:
        return {"source": str(p), "method": "empty", "frame_count": 0, "frames": []}

    method = "opencv_contour_kinematic"
    mp_pose = None
    try:
        import mediapipe as mp  # type: ignore

        if hasattr(mp, "solutions") and hasattr(mp.solutions, "pose"):
            mp_pose = mp.solutions.pose.Pose(static_image_mode=len(frames_bgr) == 1)
            method = "mediapipe_solutions_pose"
    except Exception:
        mp_pose = None

    results: List[Dict[str, Any]] = []
    try:
        for idx, bgr in enumerate(frames_bgr):
            h, w = bgr.shape[:2]
            if mp_pose is not None:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                res = mp_pose.process(rgb)
                if res.pose_landmarks:
                    lm = res.pose_landmarks.landmark
                    keypoints = {
                        "nose": [round(lm[0].x, 4), round(lm[0].y, 4)],
                        "left_shoulder": [round(lm[11].x, 4), round(lm[11].y, 4)],
                        "right_shoulder": [round(lm[12].x, 4), round(lm[12].y, 4)],
                        "left_hip": [round(lm[23].x, 4), round(lm[23].y, 4)],
                        "right_hip": [round(lm[24].x, 4), round(lm[24].y, 4)],
                        "left_hand": [round(lm[15].x, 4), round(lm[15].y, 4)],
                        "right_hand": [round(lm[16].x, 4), round(lm[16].y, 4)],
                        "left_foot": [round(lm[27].x, 4), round(lm[27].y, 4)],
                        "right_foot": [round(lm[28].x, 4), round(lm[28].y, 4)],
                    }
                    results.append({"frame": idx, "keypoints": keypoints})
                    continue

            # Deterministic OpenCV foreground-silhouette bounding-box skeleton approximation
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            ys, xs = np.where(edges > 0)
            if len(xs) > 10:
                x0, x1 = float(np.percentile(xs, 15)) / w, float(np.percentile(xs, 85)) / w
                y0, y1 = float(np.percentile(ys, 10)) / h, float(np.percentile(ys, 90)) / h
            else:
                x0, x1, y0, y1 = 0.35, 0.65, 0.25, 0.85
            cx = (x0 + x1) * 0.5
            bw = max(0.08, x1 - x0)
            bh = max(0.15, y1 - y0)
            keypoints = {
                "nose": [round(cx, 4), round(y0 + bh * 0.12, 4)],
                "left_shoulder": [round(cx - bw * 0.22, 4), round(y0 + bh * 0.32, 4)],
                "right_shoulder": [round(cx + bw * 0.22, 4), round(y0 + bh * 0.32, 4)],
                "left_hip": [round(cx - bw * 0.14, 4), round(y0 + bh * 0.58, 4)],
                "right_hip": [round(cx + bw * 0.14, 4), round(y0 + bh * 0.58, 4)],
                "left_hand": [round(cx - bw * 0.34, 4), round(y0 + bh * 0.52, 4)],
                "right_hand": [round(cx + bw * 0.34, 4), round(y0 + bh * 0.52, 4)],
                "left_foot": [round(cx - bw * 0.16, 4), round(y0 + bh * 0.94, 4)],
                "right_foot": [round(cx + bw * 0.16, 4), round(y0 + bh * 0.94, 4)],
            }
            results.append({"frame": idx, "keypoints": keypoints})
    finally:
        if mp_pose is not None:
            mp_pose.close()

    return {
        "source": str(p),
        "method": method,
        "frame_count": len(results),
        "frames": results,
    }


class Anim2DAdapter(SoftwareAdapter):
    """Native procedural 2D Cartoon & Anime rendering adapter using PIL, OpenCV, NumPy, and MediaPipe."""

    adapter_id = "anim2d"
    name = "Procedural 2D Cartoon & Anime"
    category = "2d_animation"

    def probe(self) -> AdapterStatus:
        mp_ver: Optional[str] = None
        try:
            import mediapipe as mp  # type: ignore

            mp_ver = getattr(mp, "__version__", "installed")
        except Exception:
            mp_ver = None

        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native",
            version=f"PIL-{Image.__version__}/cv2-{cv2.__version__}",
            capabilities=[
                AdapterCapability(
                    name="render_2d_shot",
                    description="Render multi-layer parallax 2D cartoon/anime shots with articulated characters and lip-sync",
                    supported_formats=["png"],
                    native_execution=True,
                ),
                AdapterCapability(
                    name="extract_pose_landmarks",
                    description="Extract 2D pose keypoints from reference media via MediaPipe or OpenCV fallback",
                    supported_formats=["json"],
                    native_execution=True,
                ),
            ],
            notes=f"PIL + OpenCV + NumPy active; MediaPipe={mp_ver or 'unavailable'}.",
        )

    def render_shot_frames(
        self,
        output_dir: Path | str,
        width: int = 1280,
        height: int = 720,
        fps: int = 24,
        duration_sec: float = 2.0,
        style: str = "anime",
        mood: str = "cinematic",
        environment: str = "twilight_forest",
        camera_move: str = "push_in",
        characters: Optional[Sequence[Dict[str, Any]]] = None,
        viseme_timeline: Optional[Sequence[Dict[str, Any]]] = None,
        vfx_cues: Optional[Sequence[str]] = None,
        subtitle_text: Optional[str] = None,
    ) -> List[Path]:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        total_frames = max(1, int(round(duration_sec * fps)))
        char_list = list(characters) if characters else [
            {
                "name": "Hero",
                "species_or_archetype": "fox",
                "palette_hex": ["#F97316", "#FFF7ED", "#1E293B", "#38BDF8"],
                "expression": "happy",
                "action": "walk_talk",
            }
        ]
        vfx = list(vfx_cues or [])

        saved: List[Path] = []
        base_scale = max(0.55, height / 520.0)
        ground_y = height * 0.80

        for idx in range(total_frames):
            progress = idx / max(1, total_frames - 1)
            pan_x = (progress - 0.5) * width * 0.14 if "pan" in camera_move else progress * width * 0.06
            frame_rgba = _render_parallax_background(
                width=width,
                height=height,
                progress=progress,
                environment=environment,
                mood=mood,
                style=style,
                cam_pan_x=pan_x,
            )

            # Determine active viseme
            viseme = "X"
            if viseme_timeline:
                v_entry = viseme_timeline[min(idx, len(viseme_timeline) - 1)]
                viseme = str(v_entry.get("viseme", "X"))

            # Position characters cleanly across stage
            n_chars = len(char_list)
            for c_idx, c_spec in enumerate(char_list):
                slot_x = width * ((c_idx + 1) / (n_chars + 1))
                walk_drift = (progress - 0.5) * width * 0.08 * (1 if c_idx % 2 == 0 else -1)
                facing = 1 if c_idx % 2 == 0 else -1
                c_viseme = viseme if c_idx == 0 else "X"
                _draw_character(
                    canvas=frame_rgba,
                    cx=slot_x + walk_drift,
                    ground_y=ground_y,
                    scale=base_scale,
                    progress=progress,
                    frame_idx=idx,
                    char_spec=c_spec,
                    viseme=c_viseme,
                    style=style,
                    facing=facing,
                )

            # Subtle digital push-in camera zoom
            if "push" in camera_move or "zoom" in camera_move:
                zoom = 1.0 + 0.07 * progress
                zw, zh = int(width / zoom), int(height / zoom)
                zx0 = max(0, (width - zw) // 2)
                zy0 = max(0, (height - zh) // 2)
                cropped = frame_rgba.crop((zx0, zy0, zx0 + zw, zy0 + zh))
                frame_rgba = cropped.resize((width, height), Image.Resampling.BILINEAR)

            final_rgb = _apply_vfx_and_post(
                img=frame_rgba,
                progress=progress,
                vfx_cues=vfx,
                style=style,
                subtitle_text=subtitle_text,
            )
            fpath = out_dir / f"frame_{idx + 1:05d}.png"
            final_rgb.save(fpath, format="PNG")
            saved.append(fpath)

        return saved

    def extract_pose_landmarks(self, image_or_video: Path | str, max_frames: int = 30) -> Dict[str, Any]:
        return extract_pose_landmarks(image_or_video=image_or_video, max_frames=max_frames)
