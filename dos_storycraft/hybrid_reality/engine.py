"""DOS Hybrid Reality Animation engine, presets, compositor, and experiment runner."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from dos_storycraft.core import GLOBAL_EVENT_BUS
from dos_storycraft.core.models import utc_now_iso


class HybridStylePreset(BaseModel):
    preset_id: str
    name: str
    description: str
    default_lighting: str
    default_camera_move: str
    default_transition: str
    default_composition: str
    parallax_ratio: float = 0.28
    rim_light_strength: float = 0.72
    mist_density: float = 0.22
    god_ray_strength: float = 0.25
    particle_mode: str = "dust"  # dust, embers, rain, fireflies, none
    particle_count: int = 36
    bloom_strength: float = 0.22
    grain_amount: float = 0.035
    vignette_strength: float = 0.25
    grade_tint_rgb: Tuple[int, int, int] = (255, 250, 245)


class CameraMovementPreset(BaseModel):
    move_id: str
    name: str
    zoom_start: float
    zoom_end: float
    pan_x_px: float
    pan_y_px: float
    tilt_deg_end: float = 0.0
    handheld_jitter_px: float = 0.0


class LightingSystem(BaseModel):
    lighting_id: str
    name: str
    key_angle_deg: float
    key_color_rgb: Tuple[int, int, int]
    rim_color_rgb: Tuple[int, int, int]
    ambient_rgb: Tuple[int, int, int]
    rim_intensity: float = 0.75
    shadow_opacity: float = 0.42
    god_ray_color_rgb: Tuple[int, int, int] = (255, 230, 185)


class TransitionTechnique(BaseModel):
    transition_id: str
    name: str
    description: str
    recommended_duration_sec: float = 0.45


class CompositionRule(BaseModel):
    rule_id: str
    name: str
    anchor_x: float
    anchor_y: float
    safe_margin: float = 0.08
    description: str = ""


HYBRID_STYLE_PRESETS: Dict[str, HybridStylePreset] = {
    "cel_in_3d_volumetric": HybridStylePreset(
        preset_id="cel_in_3d_volumetric",
        name="2D Cel in 3D Volumetric World",
        description="Crisp inked 2D characters integrated into atmospheric 3D Blender sets with rim lighting and volumetric rays.",
        default_lighting="cinematic_rim",
        default_camera_move="push_in",
        default_transition="cross_dissolve",
        default_composition="rule_of_thirds",
        parallax_ratio=0.30,
        rim_light_strength=0.78,
        mist_density=0.26,
        god_ray_strength=0.32,
        particle_mode="dust",
        particle_count=40,
        bloom_strength=0.25,
        grain_amount=0.03,
        vignette_strength=0.24,
        grade_tint_rgb=(252, 248, 240),
    ),
    "storybook_diorama": HybridStylePreset(
        preset_id="storybook_diorama",
        name="Storybook 3D Diorama",
        description="Handcrafted 2D cutout characters nested in warm tilt-shift miniature 3D sets with floating fireflies.",
        default_lighting="golden_hour_rays",
        default_camera_move="dolly_pan",
        default_transition="iris_ink_reveal",
        default_composition="golden_spiral",
        parallax_ratio=0.24,
        rim_light_strength=0.65,
        mist_density=0.18,
        god_ray_strength=0.38,
        particle_mode="fireflies",
        particle_count=28,
        bloom_strength=0.30,
        grain_amount=0.04,
        vignette_strength=0.22,
        grade_tint_rgb=(255, 244, 224),
    ),
    "cyber_anime_hud": HybridStylePreset(
        preset_id="cyber_anime_hud",
        name="Cyber Anime + Holographic HUD",
        description="High-contrast anime cel heroes in neon rain-soaked 3D scenes with SVG telemetry HUDs and chromatic bloom.",
        default_lighting="cyber_neon_dual",
        default_camera_move="orbital_parallax",
        default_transition="parallax_slice",
        default_composition="low_angle_hero",
        parallax_ratio=0.36,
        rim_light_strength=0.88,
        mist_density=0.20,
        god_ray_strength=0.18,
        particle_mode="rain",
        particle_count=64,
        bloom_strength=0.38,
        grain_amount=0.025,
        vignette_strength=0.28,
        grade_tint_rgb=(225, 244, 255),
    ),
    "painterly_noir_embers": HybridStylePreset(
        preset_id="painterly_noir_embers",
        name="Painterly Noir + Glowing Embers",
        description="Dramatic ink-contour 2D figures amidst chiaroscuro 3D fog, rising embers, and 35mm film grain.",
        default_lighting="noir_chiaroscuro",
        default_camera_move="crane_reveal",
        default_transition="light_leak_flash",
        default_composition="dutch_diagonal",
        parallax_ratio=0.26,
        rim_light_strength=0.82,
        mist_density=0.34,
        god_ray_strength=0.22,
        particle_mode="embers",
        particle_count=44,
        bloom_strength=0.34,
        grain_amount=0.05,
        vignette_strength=0.38,
        grade_tint_rgb=(255, 232, 215),
    ),
    "paper_parallax_3d": HybridStylePreset(
        preset_id="paper_parallax_3d",
        name="Multi-Plane Paper Parallax 3D",
        description="Layered 2D vector art with strong foreground/background parallax separation and clean studio lighting.",
        default_lighting="studio_three_point",
        default_camera_move="dolly_pan",
        default_transition="whip_wipe",
        default_composition="center_symmetrical",
        parallax_ratio=0.42,
        rim_light_strength=0.55,
        mist_density=0.12,
        god_ray_strength=0.14,
        particle_mode="dust",
        particle_count=20,
        bloom_strength=0.14,
        grain_amount=0.02,
        vignette_strength=0.14,
        grade_tint_rgb=(255, 255, 255),
    ),
}

CAMERA_MOVEMENT_PRESETS: Dict[str, CameraMovementPreset] = {
    "push_in": CameraMovementPreset(
        move_id="push_in", name="Slow Cinematic Push-In", zoom_start=1.0, zoom_end=1.10, pan_x_px=0.0, pan_y_px=-6.0
    ),
    "dolly_pan": CameraMovementPreset(
        move_id="dolly_pan", name="Lateral Dolly Pan", zoom_start=1.04, zoom_end=1.06, pan_x_px=38.0, pan_y_px=0.0
    ),
    "orbital_parallax": CameraMovementPreset(
        move_id="orbital_parallax", name="Orbital Parallax Arc", zoom_start=1.03, zoom_end=1.11, pan_x_px=-32.0, pan_y_px=-10.0, tilt_deg_end=1.2
    ),
    "handheld_micro": CameraMovementPreset(
        move_id="handheld_micro", name="Organic Handheld Drift", zoom_start=1.05, zoom_end=1.07, pan_x_px=12.0, pan_y_px=6.0, handheld_jitter_px=2.5
    ),
    "crane_reveal": CameraMovementPreset(
        move_id="crane_reveal", name="Vertical Crane Reveal", zoom_start=1.12, zoom_end=1.01, pan_x_px=0.0, pan_y_px=28.0
    ),
    "whip_pan_snap": CameraMovementPreset(
        move_id="whip_pan_snap", name="Whip Pan Snap", zoom_start=1.06, zoom_end=1.02, pan_x_px=70.0, pan_y_px=0.0
    ),
    "dutch_tension": CameraMovementPreset(
        move_id="dutch_tension", name="Dutch Angle Tension", zoom_start=1.05, zoom_end=1.12, pan_x_px=-14.0, pan_y_px=-6.0, tilt_deg_end=3.5
    ),
}

LIGHTING_SYSTEMS: Dict[str, LightingSystem] = {
    "cinematic_rim": LightingSystem(
        lighting_id="cinematic_rim",
        name="Warm Key / Cool Rim Contrast",
        key_angle_deg=35.0,
        key_color_rgb=(255, 225, 185),
        rim_color_rgb=(110, 195, 255),
        ambient_rgb=(28, 36, 54),
        rim_intensity=0.78,
        shadow_opacity=0.45,
        god_ray_color_rgb=(255, 228, 175),
    ),
    "golden_hour_rays": LightingSystem(
        lighting_id="golden_hour_rays",
        name="Golden Hour Volumetric Rays",
        key_angle_deg=22.0,
        key_color_rgb=(255, 210, 135),
        rim_color_rgb=(255, 185, 95),
        ambient_rgb=(45, 34, 24),
        rim_intensity=0.72,
        shadow_opacity=0.38,
        god_ray_color_rgb=(255, 215, 140),
    ),
    "cyber_neon_dual": LightingSystem(
        lighting_id="cyber_neon_dual",
        name="Dual Cyan / Magenta Neon",
        key_angle_deg=145.0,
        key_color_rgb=(70, 235, 255),
        rim_color_rgb=(255, 65, 185),
        ambient_rgb=(18, 22, 42),
        rim_intensity=0.90,
        shadow_opacity=0.50,
        god_ray_color_rgb=(120, 235, 255),
    ),
    "noir_chiaroscuro": LightingSystem(
        lighting_id="noir_chiaroscuro",
        name="Noir Chiaroscuro Rim",
        key_angle_deg=55.0,
        key_color_rgb=(245, 235, 220),
        rim_color_rgb=(255, 150, 75),
        ambient_rgb=(14, 16, 22),
        rim_intensity=0.85,
        shadow_opacity=0.60,
        god_ray_color_rgb=(255, 180, 110),
    ),
    "studio_three_point": LightingSystem(
        lighting_id="studio_three_point",
        name="Clean Studio Three-Point",
        key_angle_deg=40.0,
        key_color_rgb=(255, 252, 248),
        rim_color_rgb=(210, 230, 255),
        ambient_rgb=(42, 46, 52),
        rim_intensity=0.55,
        shadow_opacity=0.30,
        god_ray_color_rgb=(245, 248, 255),
    ),
    "bioluminescent_ambient": LightingSystem(
        lighting_id="bioluminescent_ambient",
        name="Bioluminescent Forest Glow",
        key_angle_deg=120.0,
        key_color_rgb=(120, 255, 200),
        rim_color_rgb=(105, 220, 255),
        ambient_rgb=(16, 34, 38),
        rim_intensity=0.82,
        shadow_opacity=0.45,
        god_ray_color_rgb=(135, 255, 215),
    ),
}

TRANSITION_TECHNIQUES: Dict[str, TransitionTechnique] = {
    "cross_dissolve": TransitionTechnique(
        transition_id="cross_dissolve", name="Filmic Cross Dissolve", description="Smooth cubic-eased optical blend.", recommended_duration_sec=0.5
    ),
    "whip_wipe": TransitionTechnique(
        transition_id="whip_wipe", name="Directional Whip Wipe", description="High-energy feathered lateral wipe.", recommended_duration_sec=0.35
    ),
    "iris_ink_reveal": TransitionTechnique(
        transition_id="iris_ink_reveal", name="Storybook Iris Reveal", description="Soft circular iris mask transition.", recommended_duration_sec=0.55
    ),
    "light_leak_flash": TransitionTechnique(
        transition_id="light_leak_flash", name="Warm Light-Leak Flash", description="Anamorphic flare peak dissolve between shots.", recommended_duration_sec=0.45
    ),
    "parallax_slice": TransitionTechnique(
        transition_id="parallax_slice", name="Cyber Parallax Slice", description="Multi-band horizontal offset wipe.", recommended_duration_sec=0.35
    ),
    "match_cut_zoom": TransitionTechnique(
        transition_id="match_cut_zoom", name="Match-Cut Punch Zoom", description="Accelerating center zoom into next shot.", recommended_duration_sec=0.40
    ),
}

COMPOSITION_RULES: Dict[str, CompositionRule] = {
    "rule_of_thirds": CompositionRule(
        rule_id="rule_of_thirds", name="Rule of Thirds", anchor_x=0.333, anchor_y=0.333, description="Places primary subject on left/right power intersections."
    ),
    "golden_spiral": CompositionRule(
        rule_id="golden_spiral", name="Golden Ratio Framing", anchor_x=0.382, anchor_y=0.382, description="Aligns focal eye-line to phi intersection."
    ),
    "center_symmetrical": CompositionRule(
        rule_id="center_symmetrical", name="Symmetrical Hero Center", anchor_x=0.5, anchor_y=0.48, description="Balanced architectural symmetry for reveals and explainers."
    ),
    "low_angle_hero": CompositionRule(
        rule_id="low_angle_hero", name="Low-Angle Hero Dominance", anchor_x=0.5, anchor_y=0.60, description="Grounds subject lower in frame against towering sky/architecture."
    ),
    "over_the_shoulder": CompositionRule(
        rule_id="over_the_shoulder", name="Over-the-Shoulder Depth", anchor_x=0.64, anchor_y=0.42, description="Foreground silhouette framing distant focal subject."
    ),
    "dutch_diagonal": CompositionRule(
        rule_id="dutch_diagonal", name="Dynamic Dutch Diagonal", anchor_x=0.36, anchor_y=0.52, description="Tilted horizon energy for suspense or action beats."
    ),
}


def _ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


class HybridRealityCompositor:
    """Composites 2D cel layers, 3D renders, volumetric atmosphere, rim lights, particles, and HUD overlays."""

    def __init__(
        self,
        preset: str | HybridStylePreset = "cel_in_3d_volumetric",
        seed: int = 42,
    ) -> None:
        if isinstance(preset, str):
            if preset not in HYBRID_STYLE_PRESETS:
                raise KeyError(f"Unknown hybrid preset '{preset}'. Available: {sorted(HYBRID_STYLE_PRESETS)}")
            self.preset = HYBRID_STYLE_PRESETS[preset]
        else:
            self.preset = preset
        self.seed = seed

    def _resolve_lighting(self, lighting: str | LightingSystem | None) -> LightingSystem:
        if lighting is None:
            return LIGHTING_SYSTEMS[self.preset.default_lighting]
        if isinstance(lighting, str):
            return LIGHTING_SYSTEMS.get(lighting, LIGHTING_SYSTEMS["cinematic_rim"])
        return lighting

    def _resolve_camera(self, camera_move: str | CameraMovementPreset | None) -> CameraMovementPreset:
        if camera_move is None:
            return CAMERA_MOVEMENT_PRESETS[self.preset.default_camera_move]
        if isinstance(camera_move, str):
            return CAMERA_MOVEMENT_PRESETS.get(camera_move, CAMERA_MOVEMENT_PRESETS["push_in"])
        return camera_move

    @staticmethod
    def _ensure_rgb(arr: np.ndarray, width: int, height: int) -> np.ndarray:
        if arr.ndim == 2:
            arr = np.stack([arr, arr, arr], axis=-1)
        elif arr.shape[2] == 4:
            arr = arr[:, :, :3]
        if arr.shape[1] != width or arr.shape[0] != height:
            arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_LINEAR)
        return arr.astype(np.uint8, copy=False)

    @staticmethod
    def _ensure_rgba(arr: np.ndarray, width: int, height: int) -> np.ndarray:
        if arr.ndim == 2:
            alpha = np.full_like(arr, 255)
            arr = np.stack([arr, arr, arr, alpha], axis=-1)
        elif arr.shape[2] == 3:
            alpha = np.full((arr.shape[0], arr.shape[1], 1), 255, dtype=np.uint8)
            arr = np.concatenate([arr, alpha], axis=-1)
        if arr.shape[1] != width or arr.shape[0] != height:
            arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_LINEAR)
        return arr.astype(np.uint8, copy=False)

    def _apply_camera_transform(
        self,
        image: np.ndarray,
        t: float,
        move: CameraMovementPreset,
        parallax_scale: float,
        frame_idx: int,
    ) -> np.ndarray:
        h, w = image.shape[:2]
        eased = _ease_in_out(t)
        zoom = move.zoom_start + (move.zoom_end - move.zoom_start) * eased
        zoom = 1.0 + (zoom - 1.0) * parallax_scale

        dx = move.pan_x_px * eased * parallax_scale
        dy = move.pan_y_px * eased * parallax_scale
        if move.handheld_jitter_px > 0:
            dx += math.sin(frame_idx * 1.37 + self.seed) * move.handheld_jitter_px * parallax_scale
            dy += math.cos(frame_idx * 1.91 + self.seed) * move.handheld_jitter_px * parallax_scale

        angle = move.tilt_deg_end * eased * parallax_scale
        mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), angle, zoom)
        mat[0, 2] += dx
        mat[1, 2] += dy
        return cv2.warpAffine(image, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    def _render_volumetric_atmosphere(
        self,
        canvas_f32: np.ndarray,
        t: float,
        light: LightingSystem,
        intensity: float,
    ) -> np.ndarray:
        h, w = canvas_f32.shape[:2]
        mist_strength = self.preset.mist_density * intensity
        ray_strength = self.preset.god_ray_strength * intensity

        if mist_strength > 0.01:
            y_grad = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            x_wave = 0.5 + 0.5 * np.sin(np.linspace(0.0, math.pi * 2.5, w, dtype=np.float32) + t * math.pi * 2.0)[None, :]
            mist_mask = np.clip((y_grad ** 1.35) * (0.65 + 0.35 * x_wave) * mist_strength, 0.0, 0.75)
            amb = np.array(light.ambient_rgb, dtype=np.float32) * 1.85 + 28.0
            canvas_f32 = canvas_f32 * (1.0 - mist_mask[:, :, None]) + amb[None, None, :] * mist_mask[:, :, None]

        if ray_strength > 0.01:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            nx = xx / max(1, w)
            ny = yy / max(1, h)
            rad = math.radians(light.key_angle_deg)
            proj = nx * math.cos(rad) + ny * math.sin(rad)
            beams = np.clip(
                0.5 + 0.5 * np.sin(proj * 18.0 + t * 2.2) * np.cos(proj * 7.0 - t * 1.4),
                0.0,
                1.0,
            )
            falloff = np.clip(1.0 - ny * 0.75, 0.1, 1.0)
            ray_mask = (beams ** 2.2) * falloff * ray_strength
            ray_col = np.array(light.god_ray_color_rgb, dtype=np.float32)
            canvas_f32 = np.clip(canvas_f32 + ray_col[None, None, :] * ray_mask[:, :, None], 0.0, 255.0)

        return canvas_f32

    def _composite_character_with_rim_and_shadow(
        self,
        canvas_f32: np.ndarray,
        char_rgba: np.ndarray,
        light: LightingSystem,
        intensity: float,
    ) -> np.ndarray:
        h, w = canvas_f32.shape[:2]
        alpha_f = (char_rgba[:, :, 3].astype(np.float32) / 255.0)
        if float(alpha_f.max()) <= 0.005:
            return canvas_f32

        # 1. Soft directional ground/drop shadow beneath character alpha
        rad = math.radians(light.key_angle_deg)
        sh_dx = int(round(-math.cos(rad) * max(4, w * 0.012)))
        sh_dy = int(round(max(4, h * 0.016)))
        shift_mat = np.float32([[1, 0, sh_dx], [0, 1, sh_dy]])
        shadow_alpha = cv2.warpAffine(alpha_f, shift_mat, (w, h), flags=cv2.INTER_LINEAR, borderValue=0.0)
        shadow_alpha = cv2.GaussianBlur(shadow_alpha, (0, 0), sigmaX=max(3.0, w * 0.008))
        shadow_mask = shadow_alpha * (light.shadow_opacity * intensity) * (1.0 - alpha_f * 0.85)
        canvas_f32 = canvas_f32 * (1.0 - shadow_mask[:, :, None])

        # 2. Composite character RGB + atmospheric ambient wrap
        char_rgb = char_rgba[:, :, :3].astype(np.float32)
        amb_tint = np.array(light.ambient_rgb, dtype=np.float32)
        char_rgb = char_rgb * 0.94 + amb_tint[None, None, :] * 0.12

        # 3. Dynamic rim lighting along character silhouette edge facing key/rim vector
        ksize = max(3, int(round(min(w, h) * 0.006)) | 1)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
        eroded = cv2.erode(alpha_f, kernel)
        inner_edge = np.clip(alpha_f - eroded, 0.0, 1.0)
        gx = cv2.Sobel(alpha_f, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(alpha_f, cv2.CV_32F, 0, 1, ksize=3)
        directional = np.clip(gx * math.cos(rad) + gy * math.sin(rad), -1.0, 1.0)
        rim_weight = inner_edge * (0.45 + 0.55 * np.abs(directional))
        rim_weight = cv2.GaussianBlur(rim_weight, (0, 0), sigmaX=1.2)
        rim_strength = min(1.0, self.preset.rim_light_strength * light.rim_intensity * intensity)
        rim_col = np.array(light.rim_color_rgb, dtype=np.float32)
        char_lit = np.clip(char_rgb + rim_col[None, None, :] * (rim_weight[:, :, None] * rim_strength * 1.15), 0.0, 255.0)

        a3 = alpha_f[:, :, None]
        return canvas_f32 * (1.0 - a3) + char_lit * a3

    def _render_particles(
        self,
        canvas_f32: np.ndarray,
        frame_idx: int,
        total_frames: int,
        light: LightingSystem,
        intensity: float,
    ) -> np.ndarray:
        mode = self.preset.particle_mode
        count = self.preset.particle_count
        if mode == "none" or count <= 0:
            return canvas_f32

        h, w = canvas_f32.shape[:2]
        rng = np.random.default_rng(self.seed + 101)
        base_x = rng.uniform(0.0, w, count)
        base_y = rng.uniform(0.0, h, count)
        speeds = rng.uniform(0.6, 1.8, count)
        sizes = rng.integers(1, max(2, int(min(w, h) * 0.006) + 2), count)
        t = frame_idx / max(1, total_frames)

        layer = np.zeros_like(canvas_f32)
        if mode == "rain":
            col = tuple(float(c) for c in light.key_color_rgb)
            for i in range(count):
                x0 = int((base_x[i] - t * w * 0.35 * speeds[i]) % w)
                y0 = int((base_y[i] + t * h * 2.2 * speeds[i]) % h)
                x1 = int(x0 - 4)
                y1 = int(y0 + 14 + sizes[i] * 2)
                cv2.line(layer, (x0, y0), (x1, y1), col, 1, lineType=cv2.LINE_AA)
            alpha_scale = 0.45 * intensity
        elif mode == "embers":
            for i in range(count):
                x = int((base_x[i] + math.sin(t * 6.28 + i) * 18.0) % w)
                y = int((base_y[i] - t * h * 0.75 * speeds[i]) % h)
                cv2.circle(layer, (x, y), int(sizes[i]), (255.0, 145.0, 50.0), -1, lineType=cv2.LINE_AA)
            layer = cv2.GaussianBlur(layer, (0, 0), sigmaX=1.4)
            alpha_scale = 0.85 * intensity
        elif mode == "fireflies":
            for i in range(count):
                x = int((base_x[i] + math.sin(t * 6.28 + i * 0.7) * 24.0) % w)
                y = int((base_y[i] + math.cos(t * 6.28 + i * 1.1) * 16.0) % h)
                pulse = 0.5 + 0.5 * math.sin(t * 12.56 + i)
                c = (190.0 * pulse, 255.0 * pulse, 145.0 * pulse)
                cv2.circle(layer, (x, y), int(sizes[i]) + 1, c, -1, lineType=cv2.LINE_AA)
            layer = cv2.GaussianBlur(layer, (0, 0), sigmaX=2.2)
            alpha_scale = 0.75 * intensity
        else:  # dust
            col = tuple(float(min(255, c + 30)) for c in light.god_ray_color_rgb)
            for i in range(count):
                x = int((base_x[i] + t * w * 0.12 * speeds[i]) % w)
                y = int((base_y[i] + math.sin(t * 6.28 + i) * 10.0) % h)
                cv2.circle(layer, (x, y), max(1, int(sizes[i]) - 1), col, -1, lineType=cv2.LINE_AA)
            layer = cv2.GaussianBlur(layer, (0, 0), sigmaX=0.9)
            alpha_scale = 0.42 * intensity

        return np.clip(canvas_f32 + layer * alpha_scale, 0.0, 255.0)

    def _apply_bloom_grade_and_grain(
        self,
        canvas_f32: np.ndarray,
        frame_idx: int,
        intensity: float,
    ) -> np.ndarray:
        h, w = canvas_f32.shape[:2]

        # Thresholded soft bloom
        bloom_k = self.preset.bloom_strength * intensity
        if bloom_k > 0.01:
            luma = 0.299 * canvas_f32[:, :, 0] + 0.587 * canvas_f32[:, :, 1] + 0.114 * canvas_f32[:, :, 2]
            hi_mask = np.clip((luma - 175.0) / 80.0, 0.0, 1.0)[:, :, None]
            bright = canvas_f32 * hi_mask
            glow = cv2.GaussianBlur(bright, (0, 0), sigmaX=max(4.0, w * 0.015))
            canvas_f32 = np.clip(canvas_f32 + glow * bloom_k, 0.0, 255.0)

        # Color grade tint
        tint = np.array(self.preset.grade_tint_rgb, dtype=np.float32) / 255.0
        canvas_f32 = canvas_f32 * tint[None, None, :]

        # Subtle vignette
        vig = self.preset.vignette_strength * intensity
        if vig > 0.01:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            nx = (xx - w * 0.5) / max(1.0, w * 0.5)
            ny = (yy - h * 0.5) / max(1.0, h * 0.5)
            dist2 = np.clip(nx * nx + ny * ny, 0.0, 2.0)
            vig_mask = np.clip(1.0 - dist2 * (vig * 0.48), 0.35, 1.0)
            canvas_f32 = canvas_f32 * vig_mask[:, :, None]

        # Organic film grain
        grain = self.preset.grain_amount * intensity
        if grain > 0.002:
            rng = np.random.default_rng(self.seed * 31 + frame_idx)
            noise = rng.normal(0.0, grain * 255.0, (h, w, 1)).astype(np.float32)
            canvas_f32 = np.clip(canvas_f32 + noise, 0.0, 255.0)

        return np.clip(canvas_f32, 0.0, 255.0).astype(np.uint8)

    def composite_frame(
        self,
        background_rgb: np.ndarray,
        character_rgba: Optional[np.ndarray] = None,
        overlay_rgba: Optional[np.ndarray] = None,
        frame_idx: int = 0,
        total_frames: int = 24,
        lighting: str | LightingSystem | None = None,
        camera_move: str | CameraMovementPreset | None = None,
        intensity: float = 1.0,
    ) -> np.ndarray:
        """Composite a single Hybrid Reality frame in RGB uint8."""
        h, w = background_rgb.shape[:2]
        t = frame_idx / max(1, total_frames - 1) if total_frames > 1 else 0.0
        light = self._resolve_lighting(lighting)
        cam = self._resolve_camera(camera_move)

        bg = self._ensure_rgb(background_rgb, w, h)
        # Background moves at base camera rate; foreground character has parallax boost
        bg_moved = self._apply_camera_transform(bg, t, cam, parallax_scale=1.0, frame_idx=frame_idx)
        canvas = bg_moved.astype(np.float32)

        # Volumetric atmosphere behind character
        canvas = self._render_volumetric_atmosphere(canvas, t, light, intensity=intensity)

        # 2D cel character layer with parallax & rim lighting match
        if character_rgba is not None:
            char = self._ensure_rgba(character_rgba, w, h)
            char_moved = self._apply_camera_transform(
                char, t, cam, parallax_scale=1.0 + self.preset.parallax_ratio, frame_idx=frame_idx
            )
            canvas = self._composite_character_with_rim_and_shadow(canvas, char_moved, light, intensity=intensity)

        # Atmospheric particles in front of character
        canvas = self._render_particles(canvas, frame_idx, total_frames, light, intensity=intensity)

        # SVG/HUD motion graphics overlay
        if overlay_rgba is not None:
            ov = self._ensure_rgba(overlay_rgba, w, h)
            ov_alpha = (ov[:, :, 3:4].astype(np.float32)) / 255.0
            canvas = canvas * (1.0 - ov_alpha) + ov[:, :, :3].astype(np.float32) * ov_alpha

        return self._apply_bloom_grade_and_grain(canvas, frame_idx, intensity=intensity)

    @staticmethod
    def apply_transition(
        frame_a: np.ndarray,
        frame_b: np.ndarray,
        progress: float,
        technique: str = "cross_dissolve",
    ) -> np.ndarray:
        """Blend two RGB frames using one of TRANSITION_TECHNIQUES."""
        p = _ease_in_out(progress)
        h, w = frame_a.shape[:2]
        b_resized = cv2.resize(frame_b, (w, h), interpolation=cv2.INTER_LINEAR) if frame_b.shape[:2] != (h, w) else frame_b
        a_f = frame_a.astype(np.float32)
        b_f = b_resized.astype(np.float32)

        if technique == "whip_wipe":
            edge = int(p * w)
            feather = max(8, int(w * 0.04))
            xs = np.arange(w, dtype=np.float32)[None, :]
            mask = np.clip((edge - xs) / feather + 0.5, 0.0, 1.0)[:, :, None]
            out = a_f * (1.0 - mask) + b_f * mask
        elif technique == "iris_ink_reveal":
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            dist = np.sqrt((xx - w * 0.5) ** 2 + (yy - h * 0.5) ** 2)
            max_r = math.hypot(w * 0.5, h * 0.5)
            radius = p * max_r
            mask = np.clip((radius - dist) / max(10.0, max_r * 0.05) + 0.5, 0.0, 1.0)[:, :, None]
            out = a_f * (1.0 - mask) + b_f * mask
        elif technique == "light_leak_flash":
            flash = math.sin(p * math.pi) ** 2
            blend = a_f * (1.0 - p) + b_f * p
            flare = np.array([255.0, 215.0, 155.0], dtype=np.float32) * (flash * 0.72)
            out = blend + flare[None, None, :]
        elif technique == "parallax_slice":
            bands = 6
            band_h = max(1, h // bands)
            out = a_f.copy()
            for idx in range(bands):
                y0 = idx * band_h
                y1 = h if idx == bands - 1 else (idx + 1) * band_h
                local_p = _ease_in_out(min(1.0, max(0.0, p * 1.4 - idx * 0.07)))
                split = int(local_p * w)
                if split > 0:
                    out[y0:y1, :split] = b_f[y0:y1, :split]
        elif technique == "match_cut_zoom":
            zoom = 1.0 + 0.35 * (p if p < 0.5 else (1.0 - p))
            src = frame_a if p < 0.5 else b_resized
            mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, zoom)
            zoomed = cv2.warpAffine(src, mat, (w, h), borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
            out = zoomed * (1.0 - abs(p - 0.5) * 0.3) + (a_f * (1.0 - p) + b_f * p) * (abs(p - 0.5) * 0.3)
        else:  # cross_dissolve
            out = a_f * (1.0 - p) + b_f * p

        return np.clip(out, 0.0, 255.0).astype(np.uint8)

    @staticmethod
    def render_hud_overlay(
        width: int,
        height: int,
        title: str,
        subtitle: str = "",
        tags: Optional[List[str]] = None,
        accent_rgb: Tuple[int, int, int] = (75, 225, 255),
    ) -> np.ndarray:
        """Render a clean vector-style RGBA motion graphics HUD overlay using Pillow."""
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default()
        r, g, b = accent_rgb

        margin = max(14, int(min(width, height) * 0.04))
        corner = max(16, int(min(width, height) * 0.05))
        # Corner reticles
        draw.line([(margin, margin + corner), (margin, margin), (margin + corner, margin)], fill=(r, g, b, 210), width=2)
        draw.line(
            [(width - margin - corner, margin), (width - margin, margin), (width - margin, margin + corner)],
            fill=(r, g, b, 210),
            width=2,
        )

        # Lower-third glass badge
        box_h = max(44, int(height * 0.14))
        box_w = min(width - margin * 2, max(240, int(width * 0.44)))
        y0 = height - margin - box_h
        draw.rounded_rectangle([margin, y0, margin + box_w, height - margin], radius=8, fill=(10, 16, 28, 175), outline=(r, g, b, 200), width=2)
        draw.rectangle([margin + 8, y0 + 10, margin + 12, height - margin - 10], fill=(r, g, b, 255))
        draw.text((margin + 22, y0 + 10), title[:48], fill=(245, 250, 255, 245), font=font)
        if subtitle:
            draw.text((margin + 22, y0 + 26), subtitle[:56], fill=(175, 215, 235, 220), font=font)
        if tags:
            tag_line = "  |  ".join(tags[:4])
            draw.text((width - margin - min(220, len(tag_line) * 7), margin + 8), tag_line, fill=(r, g, b, 220), font=font)

        return np.array(img, dtype=np.uint8)

    @staticmethod
    def render_composition_guides(frame_rgb: np.ndarray, rule: str = "rule_of_thirds") -> np.ndarray:
        """Draw translucent composition guides onto a copy of an RGB frame."""
        out = frame_rgb.copy()
        h, w = out.shape[:2]
        spec = COMPOSITION_RULES.get(rule, COMPOSITION_RULES["rule_of_thirds"])
        ax, ay = int(spec.anchor_x * w), int(spec.anchor_y * h)
        if rule == "rule_of_thirds":
            for frac in (1 / 3, 2 / 3):
                cv2.line(out, (int(w * frac), 0), (int(w * frac), h), (255, 220, 80), 1)
                cv2.line(out, (0, int(h * frac)), (w, int(h * frac)), (255, 220, 80), 1)
        cv2.circle(out, (ax, ay), max(6, int(min(w, h) * 0.015)), (80, 235, 255), 2)
        return out


class HybridExperimentRunner:
    """Benchmarks Hybrid Reality technique combinations and logs JSON + Markdown reports."""

    @staticmethod
    def _synthetic_test_layers(width: int, height: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Generate deterministic synthetic 3D-like backdrop, 2D cel character, and HUD overlay."""
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        bg = np.zeros((height, width, 3), dtype=np.uint8)
        bg[:, :, 0] = np.clip(22 + 45 * (1.0 - yy / height) + 20 * np.sin(xx * 0.02), 0, 255).astype(np.uint8)
        bg[:, :, 1] = np.clip(30 + 60 * (1.0 - yy / height) + 15 * np.cos(yy * 0.03), 0, 255).astype(np.uint8)
        bg[:, :, 2] = np.clip(58 + 90 * (1.0 - yy / height), 0, 255).astype(np.uint8)
        # Floor perspective grid
        horizon = int(height * 0.62)
        for gx in range(0, width, max(24, width // 12)):
            cv2.line(bg, (width // 2, horizon), (gx, height), (75, 110, 155), 1)
        cv2.line(bg, (0, horizon), (width, horizon), (120, 175, 220), 2)

        # 2D cel character silhouette in RGBA
        char = np.zeros((height, width, 4), dtype=np.uint8)
        cx, cy = int(width * 0.45), int(height * 0.56)
        r_body = max(24, int(min(width, height) * 0.14))
        cv2.ellipse(char, (cx, cy + r_body), (int(r_body * 0.72), int(r_body * 1.05)), 0, 0, 360, (235, 115, 70, 255), -1)
        cv2.ellipse(char, (cx, cy + r_body), (int(r_body * 0.72), int(r_body * 1.05)), 0, 0, 360, (25, 20, 30, 255), 3)
        cv2.circle(char, (cx, cy - int(r_body * 0.3)), int(r_body * 0.55), (255, 218, 185, 255), -1)
        cv2.circle(char, (cx, cy - int(r_body * 0.3)), int(r_body * 0.55), (25, 20, 30, 255), 3)

        overlay = HybridRealityCompositor.render_hud_overlay(
            width, height, "DOS HYBRID REALITY BENCHMARK", "2D Cel + 3D Depth + Volumetric Rim", ["PASS: RIM", "PASS: HUD"]
        )
        return bg, char, overlay

    def benchmark_matrix(
        self,
        output_dir: Path | str,
        combinations: Optional[List[Dict[str, str]]] = None,
        width: int = 640,
        height: int = 360,
        frames_per_combo: int = 6,
    ) -> Dict[str, Any]:
        """Run rendering benchmarks across combinations and persist JSON + Markdown logs."""
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        combos = combinations or [
            {"style_preset": pid, "lighting": spec.default_lighting, "camera_move": spec.default_camera_move, "transition": spec.default_transition}
            for pid, spec in HYBRID_STYLE_PRESETS.items()
        ]

        bg, char, overlay = self._synthetic_test_layers(width, height)
        results: List[Dict[str, Any]] = []

        for combo in combos:
            pid = combo.get("style_preset", "cel_in_3d_volumetric")
            lighting = combo.get("lighting", HYBRID_STYLE_PRESETS[pid].default_lighting)
            cam = combo.get("camera_move", HYBRID_STYLE_PRESETS[pid].default_camera_move)
            trans = combo.get("transition", HYBRID_STYLE_PRESETS[pid].default_transition)

            comp = HybridRealityCompositor(preset=pid)
            rendered: List[np.ndarray] = []
            t0 = time.perf_counter()
            for i in range(max(2, frames_per_combo)):
                frame = comp.composite_frame(
                    background_rgb=bg,
                    character_rgba=char,
                    overlay_rgba=overlay,
                    frame_idx=i,
                    total_frames=frames_per_combo,
                    lighting=lighting,
                    camera_move=cam,
                )
                rendered.append(frame)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            per_frame_ms = round(elapsed_ms / len(rendered), 2)

            # Evaluate quality metrics across rendered sequence
            contrasts: List[float] = []
            sharpnesses: List[float] = []
            clip_ratios: List[float] = []
            deltas: List[float] = []
            for idx, fr in enumerate(rendered):
                gray = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
                contrasts.append(float(np.std(gray)))
                sharpnesses.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
                clip_ratios.append(float(np.mean((gray <= 2) | (gray >= 253))))
                if idx > 0:
                    deltas.append(float(np.mean(np.abs(fr.astype(np.float32) - rendered[idx - 1].astype(np.float32)))))

            contrast_rms = round(float(np.mean(contrasts)), 2)
            sharpness_lap = round(float(np.mean(sharpnesses)), 2)
            mean_delta = float(np.mean(deltas)) if deltas else 0.0
            # Continuity favors smooth gentle motion (1.0 - 12.0 mean pixel delta), penalizes frozen (0) or strobe (>35)
            continuity_score = round(max(0.0, min(100.0, 100.0 - abs(mean_delta - 4.5) * 3.0)) if mean_delta > 0.05 else 35.0, 2)
            color_harmony = round(max(0.0, min(100.0, 100.0 - float(np.mean(clip_ratios)) * 220.0)), 2)
            speed_score = max(0.0, min(100.0, 100.0 - max(0.0, per_frame_ms - 40.0) * 0.35))
            composite_score = round(
                0.28 * min(100.0, contrast_rms * 2.1)
                + 0.24 * min(100.0, sharpness_lap * 0.35)
                + 0.24 * continuity_score
                + 0.14 * color_harmony
                + 0.10 * speed_score,
                2,
            )

            results.append(
                {
                    "style_preset": pid,
                    "lighting": lighting,
                    "camera_move": cam,
                    "transition": trans,
                    "resolution": f"{width}x{height}",
                    "frames_tested": len(rendered),
                    "render_time_ms_per_frame": per_frame_ms,
                    "contrast_rms": contrast_rms,
                    "sharpness_laplacian": sharpness_lap,
                    "mean_frame_delta": round(mean_delta, 3),
                    "continuity_score": continuity_score,
                    "color_harmony_score": color_harmony,
                    "composite_score": composite_score,
                }
            )

        results.sort(key=lambda r: r["composite_score"], reverse=True)
        payload = {
            "generated_at": utc_now_iso(),
            "resolution": f"{width}x{height}",
            "best_combination": results[0] if results else None,
            "experiments": results,
        }

        json_path = out_dir / "hybrid_experiments.json"
        md_path = out_dir / "HYBRID_EXPERIMENT_REPORT.md"
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        md_lines = [
            "# DOS Hybrid Reality Experiment Benchmark Report",
            "",
            f"**Generated:** {payload['generated_at']}  ",
            f"**Resolution:** {width}x{height}  ",
            f"**Best Preset:** `{results[0]['style_preset']}` (Score: **{results[0]['composite_score']}**)" if results else "",
            "",
            "| Style Preset | Lighting | Camera Move | ms/frame | Contrast | Sharpness | Continuity | Score |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
        for r in results:
            md_lines.append(
                f"| `{r['style_preset']}` | `{r['lighting']}` | `{r['camera_move']}` | "
                f"{r['render_time_ms_per_frame']} | {r['contrast_rms']} | {r['sharpness_laplacian']} | "
                f"{r['continuity_score']} | **{r['composite_score']}** |"
            )
        md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

        GLOBAL_EVENT_BUS.emit(
            "hybrid_benchmark_complete",
            "hybrid_reality_engine",
            f"Completed {len(results)} Hybrid Reality benchmark runs",
            {"best": results[0]["style_preset"] if results else None, "json_path": str(json_path)},
        )
        return {**payload, "json_path": str(json_path), "markdown_path": str(md_path)}
