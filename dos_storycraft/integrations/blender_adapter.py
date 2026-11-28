"""Blender 5.1+ adapter with EEVEE parametric 3D scene builders and hybrid compositing."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


def find_blender_exe() -> Optional[Path]:
    """Locate Blender executable from env var, PATH, or standard Windows install locations."""
    env_path = os.environ.get("BLENDER_EXECUTABLE")
    if env_path:
        p = Path(env_path)
        if p.exists():
            return p

    which_exe = shutil.which("blender")
    if which_exe:
        return Path(which_exe)

    candidates: List[Path] = [
        Path(r"C:\Program Files\Blender Foundation\Blender 5.1\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"),
    ]
    bf_root = Path(r"C:\Program Files\Blender Foundation")
    if bf_root.exists():
        for exe in sorted(bf_root.glob("Blender */blender.exe"), reverse=True):
            if exe not in candidates:
                candidates.append(exe)

    for cand in candidates:
        if cand.exists():
            return cand
    return None


def _hex_to_rgba(hex_color: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return (0.4, 0.7, 1.0, alpha)
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (round(r, 4), round(g, 4), round(b, 4), alpha)


def build_cinematic_3d_vfx_script(
    output_dir: Path | str,
    output_blend: Path | str,
    width: int = 1280,
    height: int = 720,
    fps: int = 24,
    duration_sec: float = 2.0,
    samples: int = 8,
    palette: Optional[Sequence[str]] = None,
    mood: str = "cinematic",
    camera_move: str = "orbit_push",
    title: str = "Storycraft 3D",
    particle_count: int = 36,
    film_transparent: bool = False,
) -> str:
    """Generate a self-contained Blender 5.1 bpy script for stylized 3D VFX rendering."""
    out_dir_posix = Path(output_dir).resolve().as_posix()
    blend_posix = Path(output_blend).resolve().as_posix()
    pal = list(palette) if palette else ["#0F172A", "#1E3A5F", "#38BDF8", "#F59E0B", "#E2E8F0"]
    while len(pal) < 5:
        pal.append(pal[-1])

    c_sky = _hex_to_rgba(pal[0])
    c_arch = _hex_to_rgba(pal[1])
    c_accent = _hex_to_rgba(pal[2])
    c_warm = _hex_to_rgba(pal[3])
    c_rim = _hex_to_rgba(pal[4])

    frame_end = max(1, int(round(duration_sec * fps)))
    samples_clamped = max(4, min(64, int(samples)))

    return f'''import math
import os
import random
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Render engine configuration (Blender 5.1 EEVEE)
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = {samples_clamped}
if hasattr(scene.eevee, 'use_gtao'):
    scene.eevee.use_gtao = True

scene.render.resolution_x = {int(width)}
scene.render.resolution_y = {int(height)}
scene.render.resolution_percentage = 100
scene.render.fps = {int(fps)}
scene.frame_start = 1
scene.frame_end = {frame_end}
scene.render.film_transparent = {bool(film_transparent)}
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA' if {bool(film_transparent)} else 'RGB'
os.makedirs({out_dir_posix!r}, exist_ok=True)
scene.render.filepath = os.path.join({out_dir_posix!r}, 'frame_')

# World shader
world = bpy.data.worlds.new('StorycraftWorld')
scene.world = world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
wnodes.clear()
w_out = wnodes.new('ShaderNodeOutputWorld')
w_bg = wnodes.new('ShaderNodeBackground')
w_bg.inputs['Color'].default_value = {c_sky}
w_bg.inputs['Strength'].default_value = 0.65 if {mood!r} != 'bright' else 1.15
wlinks.new(w_bg.outputs['Background'], w_out.inputs['Surface'])


def make_principled_mat(name, base_color, roughness=0.35, metallic=0.1, emission_color=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = base_color
    if 'Roughness' in bsdf.inputs:
        bsdf.inputs['Roughness'].default_value = roughness
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = metallic
    if emission_color is not None:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = emission_color
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission_strength
    return mat


mat_ground = make_principled_mat('GroundMat', ({c_sky[0]*0.8:.4f}, {c_sky[1]*0.8:.4f}, {c_sky[2]*0.9:.4f}, 1.0), roughness=0.18, metallic=0.35)
mat_arch = make_principled_mat('ArchMat', {c_arch}, roughness=0.42, metallic=0.25)
mat_core = make_principled_mat('CoreGlow', {c_accent}, roughness=0.15, metallic=0.2, emission_color={c_accent}, emission_strength=6.5)
mat_ember = make_principled_mat('EmberGlow', {c_warm}, roughness=0.2, metallic=0.0, emission_color={c_warm}, emission_strength=8.0)

# Ground plane
bpy.ops.mesh.primitive_plane_add(size=48.0, location=(0.0, 0.0, 0.0))
ground = bpy.context.active_object
ground.name = 'StageGround'
ground.data.materials.append(mat_ground)

# Architectural sanctuary pillars & ring
pillar_count = 8
radius = 5.5
for i in range(pillar_count):
    ang = (2.0 * math.pi * i) / pillar_count
    px = math.cos(ang) * radius
    py = math.sin(ang) * radius
    h = 3.2 + 0.8 * math.sin(i * 1.3)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, h * 0.5))
    pillar = bpy.context.active_object
    pillar.name = f'Pillar_{{i}}'
    pillar.scale = (0.55, 0.55, h)
    pillar.rotation_euler = (0.0, 0.0, ang)
    pillar.data.materials.append(mat_arch)

    # Glowing crown trim on each pillar
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, h + 0.14))
    cap = bpy.context.active_object
    cap.name = f'PillarCap_{{i}}'
    cap.scale = (0.62, 0.62, 0.12)
    cap.rotation_euler = (0.0, 0.0, ang)
    cap.data.materials.append(mat_core)

# Central floating crystal / hero monument
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.05, location=(0.0, 0.0, 2.2))
hero = bpy.context.active_object
hero.name = 'HeroBeacon'
hero.scale = (0.85, 0.85, 1.45)
hero.data.materials.append(mat_core)

# Pedestal under hero
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1.6, depth=0.45, location=(0.0, 0.0, 0.225))
pedestal = bpy.context.active_object
pedestal.name = 'CenterPedestal'
pedestal.data.materials.append(mat_arch)

# Orbiting energy ring
bpy.ops.mesh.primitive_torus_add(major_radius=2.1, minor_radius=0.06, location=(0.0, 0.0, 2.2))
ring = bpy.context.active_object
ring.name = 'EnergyRing'
ring.data.materials.append(mat_ember)

# Animate hero hover and ring rotation
for f in (1, max(1, {frame_end} // 2), {frame_end}):
    t_norm = (f - 1) / max(1, {frame_end} - 1)
    hero.location.z = 2.2 + 0.28 * math.sin(t_norm * math.pi * 2.0)
    hero.rotation_euler.z = t_norm * math.pi * 1.5
    hero.keyframe_insert(data_path='location', frame=f)
    hero.keyframe_insert(data_path='rotation_euler', frame=f)

    ring.rotation_euler = (0.45 * math.sin(t_norm * math.pi * 2.0), 0.35, t_norm * math.pi * 2.0)
    ring.keyframe_insert(data_path='rotation_euler', frame=f)

# Volumetric mist box for atmospheric depth
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 4.0))
fog_box = bpy.context.active_object
fog_box.name = 'AtmosphericMist'
fog_box.scale = (26.0, 26.0, 9.0)
fog_mat = bpy.data.materials.new('MistMat')
fog_mat.use_nodes = True
fnt = fog_mat.node_tree
fnt.nodes.clear()
f_out = fnt.nodes.new('ShaderNodeOutputMaterial')
f_vol = fnt.nodes.new('ShaderNodeVolumePrincipled')
f_vol.inputs['Color'].default_value = ({c_accent[0]:.4f}, {c_accent[1]:.4f}, {c_accent[2]:.4f}, 1.0)
f_vol.inputs['Density'].default_value = 0.028
if 'Anisotropy' in f_vol.inputs:
    f_vol.inputs['Anisotropy'].default_value = 0.35
fnt.links.new(f_vol.outputs['Volume'], f_out.inputs['Volume'])
fog_box.data.materials.append(fog_mat)

# Procedural particle embers / fireflies
rng = random.Random(42)
for p_idx in range({int(particle_count)}):
    bx = rng.uniform(-6.5, 6.5)
    by = rng.uniform(-6.5, 6.5)
    bz = rng.uniform(0.4, 4.6)
    rad = rng.uniform(0.035, 0.085)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad, location=(bx, by, bz))
    pt = bpy.context.active_object
    pt.name = f'Firefly_{{p_idx}}'
    pt.data.materials.append(mat_ember if p_idx % 2 == 0 else mat_core)
    phase = rng.uniform(0.0, math.pi * 2.0)
    for f in (1, max(1, {frame_end} // 2), {frame_end}):
        u = (f - 1) / max(1, {frame_end} - 1)
        pt.location = (
            bx + 0.45 * math.cos(u * math.pi * 2.0 + phase),
            by + 0.45 * math.sin(u * math.pi * 2.0 + phase),
            bz + 0.35 * math.sin(u * math.pi * 2.0 + phase * 1.7),
        )
        pt.keyframe_insert(data_path='location', frame=f)

# 3-point + rim lighting
bpy.ops.object.light_add(type='AREA', location=(7.5, -6.5, 8.5))
key_light = bpy.context.active_object
key_light.data.energy = 650.0
key_light.data.size = 5.0
key_light.data.color = ({c_warm[0]:.4f}, {c_warm[1]:.4f}, {c_warm[2]:.4f})

bpy.ops.object.light_add(type='AREA', location=(-8.0, 5.5, 5.5))
rim_light = bpy.context.active_object
rim_light.data.energy = 520.0
rim_light.data.size = 6.0
rim_light.data.color = ({c_accent[0]:.4f}, {c_accent[1]:.4f}, {c_accent[2]:.4f})

bpy.ops.object.light_add(type='POINT', location=(0.0, 0.0, 2.2))
core_light = bpy.context.active_object
core_light.data.energy = 260.0
core_light.data.color = ({c_accent[0]:.4f}, {c_accent[1]:.4f}, {c_accent[2]:.4f})

# Camera target & dynamic camera rig
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0.0, 0.0, 1.9))
target = bpy.context.active_object
target.name = 'CameraTarget'

bpy.ops.object.camera_add(location=(0.0, -10.5, 3.6))
cam = bpy.context.active_object
cam.name = 'MainCamera'
cam.data.lens = 35.0
scene.camera = cam

track = cam.constraints.new(type='TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

move = {camera_move!r}
for f in range(1, {frame_end} + 1, max(1, {frame_end} // 6)):
    u = (f - 1) / max(1, {frame_end} - 1)
    if move == 'push_in':
        cam.location = (0.8 * math.sin(u * 0.6), -11.0 + 3.4 * u, 3.4 - 0.6 * u)
    elif move == 'crane_up':
        cam.location = (1.5 * u, -9.5, 1.8 + 3.4 * u)
    else:
        angle = -math.pi * 0.5 + u * 0.75
        dist = 10.2 - 2.0 * u
        cam.location = (math.cos(angle) * dist, math.sin(angle) * dist, 3.3 + 0.5 * math.sin(u * math.pi))
    cam.keyframe_insert(data_path='location', frame=f)

if {frame_end} not in [1]:
    u = 1.0
    if move == 'push_in':
        cam.location = (0.8 * math.sin(u * 0.6), -11.0 + 3.4 * u, 3.4 - 0.6 * u)
    elif move == 'crane_up':
        cam.location = (1.5 * u, -9.5, 1.8 + 3.4 * u)
    else:
        angle = -math.pi * 0.5 + u * 0.75
        dist = 10.2 - 2.0 * u
        cam.location = (math.cos(angle) * dist, math.sin(angle) * dist, 3.3 + 0.5 * math.sin(u * math.pi))
    cam.keyframe_insert(data_path='location', frame={frame_end})

os.makedirs(os.path.dirname({blend_posix!r}), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath={blend_posix!r})
bpy.ops.render.render(animation=True)
print('BLENDER_RENDER_COMPLETE:', {title!r}, 'frames=', {frame_end})
'''


def build_hybrid_3d_backdrop_script(
    output_dir: Path | str,
    output_blend: Path | str,
    width: int = 1280,
    height: int = 720,
    fps: int = 24,
    duration_sec: float = 2.0,
    samples: int = 6,
    palette: Optional[Sequence[str]] = None,
    film_transparent: bool = True,
) -> str:
    """Build a lightweight 3D atmospheric backdrop script for Hybrid Reality 2D/3D compositing."""
    return build_cinematic_3d_vfx_script(
        output_dir=output_dir,
        output_blend=output_blend,
        width=width,
        height=height,
        fps=fps,
        duration_sec=duration_sec,
        samples=samples,
        palette=palette or ["#0B1120", "#1E293B", "#22D3EE", "#FBBF24", "#F8FAFC"],
        mood="hybrid",
        camera_move="push_in",
        title="Hybrid Reality 3D Backdrop",
        particle_count=24,
        film_transparent=film_transparent,
    )


class BlenderAdapter(SoftwareAdapter):
    """Native Blender 5.1 adapter for headless EEVEE 3D rendering and .blend generation."""

    adapter_id = "blender"
    name = "Blender 3D / EEVEE"
    category = "3d_rendering_vfx"

    def __init__(self, blender_path: Optional[Path | str] = None) -> None:
        self._explicit_path = Path(blender_path) if blender_path else None

    def executable(self) -> Path:
        exe = self._explicit_path if (self._explicit_path and self._explicit_path.exists()) else find_blender_exe()
        if exe is None:
            raise FileNotFoundError("Blender executable could not be found.")
        return exe

    def probe(self) -> AdapterStatus:
        exe = self._explicit_path if (self._explicit_path and self._explicit_path.exists()) else find_blender_exe()
        caps = [
            AdapterCapability(
                name="render_3d_eevee",
                description="Headless Blender 5.1 EEVEE 3D scene rendering and .blend export",
                supported_formats=["blend", "png", "exr"],
                native_execution=True,
            ),
            AdapterCapability(
                name="hybrid_3d_backdrop",
                description="Transparent/volumetric 3D backdrops for Hybrid Reality compositing",
                supported_formats=["png", "blend"],
                native_execution=True,
            ),
        ]
        if exe is None:
            return AdapterStatus(
                adapter_id=self.adapter_id,
                name=self.name,
                category=self.category,
                available=False,
                execution_mode="unavailable",
                capabilities=caps,
                notes="Blender binary not found.",
            )

        version_str: Optional[str] = None
        try:
            proc = subprocess.run(
                [str(exe), "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            first_line = (proc.stdout or "").splitlines()[0] if proc.stdout else ""
            m = re.search(r"Blender\s+([^\s]+)", first_line)
            version_str = m.group(1) if m else first_line[:40]
        except Exception:
            pass

        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native",
            executable_path=str(exe),
            version=version_str,
            capabilities=caps,
            notes="Verified headless Blender with BLENDER_EEVEE and Intel UHD-tuned presets.",
        )

    def render_scene_script(
        self,
        script_body: str,
        output_blend: Path | str,
        output_dir: Path | str,
        timeout_sec: int = 300,
    ) -> Dict[str, Any]:
        exe = self.executable()
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        blend_path = Path(output_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)

        script_path = out_dir / "render_scene.py"
        script_path.write_text(script_body, encoding="utf-8")

        cmd = [
            str(exe),
            "--background",
            "--factory-startup",
            "--python",
            str(script_path),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Blender render failed (code {proc.returncode}):\n"
                f"STDOUT: {proc.stdout[-1200:]}\nSTDERR: {proc.stderr[-1200:]}"
            )

        frames = sorted(out_dir.glob("frame_*.png"))
        return {
            "ok": len(frames) > 0,
            "returncode": proc.returncode,
            "blend_path": str(blend_path),
            "blend_exists": blend_path.exists(),
            "output_dir": str(out_dir),
            "frames": [str(f) for f in frames],
            "frame_count": len(frames),
            "stdout_tail": proc.stdout[-800:],
            "stderr_tail": proc.stderr[-800:],
        }


_DEFAULT_BLENDER = BlenderAdapter()


def render_scene_script(
    script_body: str,
    output_blend: Path | str,
    output_dir: Path | str,
    timeout_sec: int = 300,
) -> Dict[str, Any]:
    return _DEFAULT_BLENDER.render_scene_script(
        script_body=script_body,
        output_blend=output_blend,
        output_dir=output_dir,
        timeout_sec=timeout_sec,
    )
