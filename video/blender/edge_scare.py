"""Test shot for the video: the panda Mochi drives to the desk edge, stops dead, eyes go huge, backs off, blinks.
blender -b --python video/blender/edge_scare.py -- OUT_DIR [FRAMES]   (renders OUT_DIR/edge_scare.mp4 with Eevee)
Robot frame from the CAD: metres, +X forward, Z up, head tilts about Y at (0, 0, 0.116)."""
import bpy, sys, math, pathlib
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = pathlib.Path(args[0] if args else '/tmp'); FRAMES = int(args[1]) if len(args) > 1 else 0
FPS, END = 24, 168
EDGE_X = 0.50            # desk edge; the robot's nose is 0.057 ahead of its origin
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, rgb, rough=0.45, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def stl(name, m, parent, mirror_y=False):
    bpy.ops.wm.stl_import(filepath=str(ROOT / 'stl' / f'{name}.stl'), global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.data.materials.append(m)
    if mirror_y: o.scale.y *= -1   # the STL import puts its 0.001 scale on the object
    o.parent = parent; bpy.ops.object.shade_auto_smooth(); return o

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; return e

white, black, grey = mat('white', (0.85, 0.85, 0.83)), mat('tire', (0.02, 0.02, 0.02), 0.8), mat('grey', (0.3, 0.3, 0.32))
robot = empty('robot')
head = empty('head_pivot', (0, 0, 0.116), robot)
for n in ('base_tub', 'base_dome'): stl(n, white, robot)
for n in ('neck', 'link'): stl(n, grey, robot)
wheels = []
for side in (False, True):
    w = empty('wheel', (0, -0.037 if side else 0.037, 0.02), robot)
    for n, m in (('tire', black), ('wheel_rim', white)):
        o = stl(n, m, None, side); o.parent = w; o.location = (0, 0.037 if side else -0.037, -0.02)
    wheels.append(w)
for n in ('head_back', 'head_face'):
    o = stl(n, white, head); o.location = (0, 0, -0.116)

# Meshy-textured panda skin: the head part tilts with the head
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'skins' / 'textured' / 'panda.glb'))
for o in set(bpy.data.objects) - before:
    if o.type != 'MESH': continue
    zmin = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
    if zmin > 0.066: o.parent = head; o.location = (0, 0, -0.116)
    else: o.parent = robot
    for s in o.data.materials:   # Meshy's maps read a little shiny under a lamp
        b = s.node_tree.nodes.get('Principled BSDF')
        if b: b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = 0.5

# screen eyes: GC9A01 round displays behind the eye windows (y +-22 mm, z 111 mm, face at x 29 mm)
def disk(name, r, m, parent, x, depth=0.0006):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=depth, rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); o.parent = parent; o.location = (x, 0, 0); return o
screen = mat('screen', (0.003, 0.004, 0.01), 0.2)
iris = mat('iris', (0.25, 0.85, 1.0), emit=6.0)
glint = mat('glint', (1, 1, 1), emit=12.0)
eyes = []
for y in (0.022, -0.022):
    e = empty('eye', (0.0, y, 0.111 - 0.116), head)
    disk('screen', 0.019, screen, e, 0.0295)
    pupil = empty('pupil', (0.0, 0, 0), e)
    disk('iris', 0.0085, iris, pupil, 0.0302)
    g = disk('glint', 0.0024, glint, pupil, 0.0306); g.location = (0.0306, -0.003, 0.003)
    eyes.append(pupil)

# desk, edge and the room beyond it
wood = bpy.data.materials.new('wood'); wood.use_nodes = True
nt = wood.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55
wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.inputs['Scale'].default_value = 6
wave.inputs['Distortion'].default_value = 6; wave.bands_direction = 'X'
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.16, 0.08, 0.035, 1); ramp.color_ramp.elements[1].color = (0.32, 0.17, 0.08, 1)
nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
bpy.ops.mesh.primitive_cube_add(size=1, location=(EDGE_X - 0.6, 0, -0.02)); desk = bpy.context.active_object
desk.scale = (1.2, 1.6, 0.04); desk.data.materials.append(wood)
bpy.ops.object.modifier_add(type='BEVEL'); desk.modifiers[0].width = 0.004; desk.modifiers[0].segments = 3
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -0.75)); bpy.context.active_object.data.materials.append(mat('floor', (0.05, 0.04, 0.035), 0.9))
# props on the desk: a pencil and a mug, in frame behind the robot
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0045, depth=0.17, location=(0.12, 0.16, 0.0045), rotation=(math.pi / 2, 0, 0.5))
bpy.context.active_object.data.materials.append(mat('pencil', (0.9, 0.6, 0.05), 0.5))
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.04, depth=0.095, location=(-0.08, 0.26, 0.0475))
bpy.context.active_object.data.materials.append(mat('mug', (0.55, 0.12, 0.1), 0.3))

# night light: dark room, a warm desk lamp, the cool glow of a monitor off to the left
w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.006, 0.008, 0.016, 1)
def light(kind, loc, rot, energy, rgb, size=0.2):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = rgb
    if kind == 'AREA': d.size = size
    if kind == 'SPOT': d.spot_size = math.radians(70); d.spot_blend = 0.6
    o = bpy.data.objects.new(kind, d); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
light('SPOT', (0.2, -0.35, 0.55), (math.radians(40), 0, math.radians(-20)), 35, (1.0, 0.72, 0.45))
light('AREA', (0.1, 0.6, 0.25), (math.radians(-70), 0, 0), 25, (0.45, 0.6, 1.0), 0.5)
light('AREA', (-0.4, 0, 0.3), (0, math.radians(-60), 0), 6, (0.6, 0.7, 1.0), 0.3)   # rim from behind

# camera: low, out past the edge and to the side, so the drop is in frame
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.80, -0.30, 0.10); cam.data.lens = 40; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
tgt = empty('cam_target', (0.36, 0.02, 0.06)); cam.data.dof.focus_object = head
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

# --- animation ---------------------------------------------------------------------------------
def key(o, path, f, v, interp='BEZIER'):
    setattr(o, path, v) if not isinstance(v, tuple) else setattr(o, path, v)
    o.keyframe_insert(path, frame=f)
    for fc in o.animation_data.action.fcurves if hasattr(o.animation_data.action, 'fcurves') else []:
        for k in fc.keyframe_points:
            if k.co.x == f: k.interpolation = interp
X0, XSTOP, XBACK = -0.30, EDGE_X - 0.057 - 0.018, EDGE_X - 0.057 - 0.12
xs = {0: X0, 8: X0 + 0.01, 58: XSTOP, 84: XSTOP, 100: XBACK}
for f, x in xs.items(): key(robot, 'location', f, (x, 0, 0))
# whole-body pitch: nose dips on the hard stop, rocks back, settles
for f, a in {56: 0, 59: 5, 62: -2.5, 65: 1, 68: 0, 84: 0, 87: -4, 92: 0}.items(): key(robot, 'rotation_euler', f, (0, math.radians(a), 0))
# head: + about Y tips the face down. Peek over the edge, then flinch back
for f, a in {0: 0, 60: 0, 66: 8, 72: 8, 80: 8, 86: -20, 96: -14, 130: -14, 150: 0}.items(): key(head, 'rotation_euler', f, (0, math.radians(a), 0))
# eyes: calm, then huge, then two relieved blinks
for p in eyes:
    for f, s in {0: (1, 1, 1), 64: (1, 1, 1), 68: (1, 1.9, 1.9), 100: (1, 1.75, 1.75), 112: (1, 1, 1),
                 118: (1, 1, 1), 121: (1, 1, 0.08), 124: (1, 1, 1), 129: (1, 1, 1), 132: (1, 1, 0.08), 136: (1, 1, 1)}.items():
        key(p, 'scale', f, s)
    for f, z in {0: 0, 64: 0, 68: -0.004, 100: -0.002, 112: 0}.items(): key(p, 'location', f, (0, 0, z))
# wheels follow the body: angle = distance / radius
sc.frame_set(0)
def body_x(f): sc.frame_set(f); return robot.matrix_world.translation.x
for w_ in wheels:
    for f in range(0, END + 1, 2):
        w_.rotation_euler = (0, (body_x(f) - X0) / 0.02, 0); w_.keyframe_insert('rotation_euler', frame=f)

# --- render ------------------------------------------------------------------------------------
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = FRAMES or END
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 32
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
sc.render.image_settings.media_type = 'VIDEO'
sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'edge_scare.blend'))
sc.render.filepath = str(OUT / 'edge_scare.mp4')
if '--still' in args:
    sc.render.image_settings.media_type = 'IMAGE'; sc.render.image_settings.file_format = 'PNG'
    for f in (40, 70, 110):
        sc.frame_set(f); sc.render.filepath = str(OUT / f'still_{f}.png'); bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
