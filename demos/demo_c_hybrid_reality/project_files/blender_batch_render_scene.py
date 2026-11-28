import math
import os
import random
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Render engine configuration (Blender 5.1 EEVEE)
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = 4
if hasattr(scene.eevee, 'use_gtao'):
    scene.eevee.use_gtao = True

scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.fps = 4
scene.frame_start = 1
scene.frame_end = 120
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA' if False else 'RGB'
os.makedirs('C:/Users/omkar/Downloads/DOS AI STORYCRAFT/projects/demo_c_hybrid_reality/blender_batch/raw_frames', exist_ok=True)
scene.render.filepath = os.path.join('C:/Users/omkar/Downloads/DOS AI STORYCRAFT/projects/demo_c_hybrid_reality/blender_batch/raw_frames', 'frame_')

# World shader
world = bpy.data.worlds.new('StorycraftWorld')
scene.world = world
world.use_nodes = True
wnodes = world.node_tree.nodes
wlinks = world.node_tree.links
wnodes.clear()
w_out = wnodes.new('ShaderNodeOutputWorld')
w_bg = wnodes.new('ShaderNodeBackground')
w_bg.inputs['Color'].default_value = (0.1451, 0.3882, 0.9216, 1.0)
w_bg.inputs['Strength'].default_value = 0.65 if 'hybrid' != 'bright' else 1.15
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


mat_ground = make_principled_mat('GroundMat', (0.1161, 0.3106, 0.8294, 1.0), roughness=0.18, metallic=0.35)
mat_arch = make_principled_mat('ArchMat', (0.9608, 0.6196, 0.0431, 1.0), roughness=0.42, metallic=0.25)
mat_core = make_principled_mat('CoreGlow', (0.0627, 0.7255, 0.5059, 1.0), roughness=0.15, metallic=0.2, emission_color=(0.0627, 0.7255, 0.5059, 1.0), emission_strength=6.5)
mat_ember = make_principled_mat('EmberGlow', (0.1176, 0.1608, 0.2314, 1.0), roughness=0.2, metallic=0.0, emission_color=(0.1176, 0.1608, 0.2314, 1.0), emission_strength=8.0)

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
    pillar.name = f'Pillar_{i}'
    pillar.scale = (0.55, 0.55, h)
    pillar.rotation_euler = (0.0, 0.0, ang)
    pillar.data.materials.append(mat_arch)

    # Glowing crown trim on each pillar
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, h + 0.14))
    cap = bpy.context.active_object
    cap.name = f'PillarCap_{i}'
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
for f in (1, max(1, 120 // 2), 120):
    t_norm = (f - 1) / max(1, 120 - 1)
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
f_vol.inputs['Color'].default_value = (0.0627, 0.7255, 0.5059, 1.0)
f_vol.inputs['Density'].default_value = 0.028
if 'Anisotropy' in f_vol.inputs:
    f_vol.inputs['Anisotropy'].default_value = 0.35
fnt.links.new(f_vol.outputs['Volume'], f_out.inputs['Volume'])
fog_box.data.materials.append(fog_mat)

# Procedural particle embers / fireflies
rng = random.Random(42)
for p_idx in range(24):
    bx = rng.uniform(-6.5, 6.5)
    by = rng.uniform(-6.5, 6.5)
    bz = rng.uniform(0.4, 4.6)
    rad = rng.uniform(0.035, 0.085)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rad, location=(bx, by, bz))
    pt = bpy.context.active_object
    pt.name = f'Firefly_{p_idx}'
    pt.data.materials.append(mat_ember if p_idx % 2 == 0 else mat_core)
    phase = rng.uniform(0.0, math.pi * 2.0)
    for f in (1, max(1, 120 // 2), 120):
        u = (f - 1) / max(1, 120 - 1)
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
key_light.data.color = (0.1176, 0.1608, 0.2314)

bpy.ops.object.light_add(type='AREA', location=(-8.0, 5.5, 5.5))
rim_light = bpy.context.active_object
rim_light.data.energy = 520.0
rim_light.data.size = 6.0
rim_light.data.color = (0.0627, 0.7255, 0.5059)

bpy.ops.object.light_add(type='POINT', location=(0.0, 0.0, 2.2))
core_light = bpy.context.active_object
core_light.data.energy = 260.0
core_light.data.color = (0.0627, 0.7255, 0.5059)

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

move = 'push_in'
for f in range(1, 120 + 1, max(1, 120 // 6)):
    u = (f - 1) / max(1, 120 - 1)
    if move == 'push_in':
        cam.location = (0.8 * math.sin(u * 0.6), -11.0 + 3.4 * u, 3.4 - 0.6 * u)
    elif move == 'crane_up':
        cam.location = (1.5 * u, -9.5, 1.8 + 3.4 * u)
    else:
        angle = -math.pi * 0.5 + u * 0.75
        dist = 10.2 - 2.0 * u
        cam.location = (math.cos(angle) * dist, math.sin(angle) * dist, 3.3 + 0.5 * math.sin(u * math.pi))
    cam.keyframe_insert(data_path='location', frame=f)

if 120 not in [1]:
    u = 1.0
    if move == 'push_in':
        cam.location = (0.8 * math.sin(u * 0.6), -11.0 + 3.4 * u, 3.4 - 0.6 * u)
    elif move == 'crane_up':
        cam.location = (1.5 * u, -9.5, 1.8 + 3.4 * u)
    else:
        angle = -math.pi * 0.5 + u * 0.75
        dist = 10.2 - 2.0 * u
        cam.location = (math.cos(angle) * dist, math.sin(angle) * dist, 3.3 + 0.5 * math.sin(u * math.pi))
    cam.keyframe_insert(data_path='location', frame=120)

os.makedirs(os.path.dirname('C:/Users/omkar/Downloads/DOS AI STORYCRAFT/projects/demo_c_hybrid_reality/blender_batch/demo_c_hybrid_reality_master.blend'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath='C:/Users/omkar/Downloads/DOS AI STORYCRAFT/projects/demo_c_hybrid_reality/blender_batch/demo_c_hybrid_reality_master.blend')
bpy.ops.render.render(animation=True)
print('BLENDER_RENDER_COMPLETE:', 'Hybrid Reality 3D Backdrop', 'frames=', 120)
