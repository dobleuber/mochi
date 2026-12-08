"""Submission cover: eight Mochis in their textured skins on a desk, one Cycles render, no text.
blender -b --python media/cover/cover.py -- OUT.png [WIDTH HEIGHT SAMPLES]   (default 3840 2160 256)
The title goes on afterwards with media/cover/title.py. Robot frame as in video/blender/keys.py: metres,
+X forward, Z up, head tilts about Y at (0, 0, 0.116); negative tilt looks up."""
import bpy, sys, math, pathlib
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/cover.png'
W, H, SAMPLES = (int(x) for x in (A[1:4] if len(A) >= 4 else (3840, 2160, 256)))
SHOW = A[4] if len(A) > 4 else 'cover'   # 'cover', a skin name (one Mochi), or 'exploded:SKIN' (its printed pieces apart)
TEX = ROOT / 'video' / 'blender' / 'textures'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, rough=0.5, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.parent = parent; return e


white, black, grey = mat('white', (0.85, 0.85, 0.83)), mat('tire', (0.02, 0.02, 0.02), 0.8), mat('neck', (0.8, 0.8, 0.78))   # neck in white PLA: no grey tabs
screen = mat('screen', (0.003, 0.004, 0.01), 0.2)
iris = mat('iris', (0.25, 0.85, 1.0), emit=5.0)
glint = mat('glint', (1, 1, 1), emit=10.0)


def stl(name, m, parent, mirror_y=False):
    bpy.ops.wm.stl_import(filepath=str(ROOT / 'stl' / f'{name}.stl'), global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.data.materials.append(m)
    if mirror_y: o.scale.y *= -1
    o.parent = parent; bpy.ops.object.shade_auto_smooth(); return o


def disk(name, r, m, parent, x, depth=0.0006):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=depth, rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); o.parent = parent; o.location = (x, 0, 0); return o


def mochi(theme, x, y, yaw, tilt=0.0, look=(0.0, 0.0)):
    """One robot: CAD core, the textured skin from skins/textured/, and the two screen eyes."""
    robot = empty(f'{theme}_robot', (x, y, 0)); robot.rotation_euler = (0, 0, math.radians(yaw))
    head = empty(f'{theme}_head', (0, 0, 0.116), robot); head.rotation_euler = (0, math.radians(tilt), 0)
    for n in ('base_tub', 'base_dome'): stl(n, white, robot)
    for n in ('neck', 'link'): stl(n, grey, robot)
    for side in (False, True):
        w = empty('wheel', (0, -0.037 if side else 0.037, 0.02), robot)
        for n, m in (('tire', black), ('wheel_rim', white)):
            o = stl(n, m, w, side); o.location = (0, 0.037 if side else -0.037, -0.02)
    for n in ('head_back', 'head_face'):
        o = stl(n, white, head); o.location = (0, 0, -0.116)
    before = set(bpy.data.objects); skin_objs = []
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'skins' / 'textured' / f'{theme}.glb'))
    for o in set(bpy.data.objects) - before:
        if o.type != 'MESH': continue
        zmin = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        if zmin > 0.066: o.parent = head; o.location = (0, 0, -0.116)
        else: o.parent = robot
        skin_objs.append(o)
        for s in o.data.materials:
            b = s.node_tree.nodes.get('Principled BSDF') if s and s.node_tree else None
            if b: b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = 0.55
    for ey in (0.022, -0.022):
        e = empty('eye', (0.0, ey, 0.111 - 0.116), head)
        disk('screen', 0.019, screen, e, 0.0295)
        p = empty('pupil', (0, look[0], look[1]), e)
        disk('iris', 0.0085, iris, p, 0.0302)
        g = disk('glint', 0.0024, glint, p, 0.0306); g.location = (0.0306, -0.003, 0.003)
    return robot, head, skin_objs


def explode(objs, head, gap):
    """Cuts the skin at its printed seams (head x = -3 mm: mask / hood, body x = 0: chest / back) and pulls the
    front pieces forward and the back pieces backward by gap."""
    import bmesh
    for o in objs:
        is_head = o.parent == head; cut = -0.003 if is_head else 0.0
        for keep_front in (True, False):
            c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c)
            bm = bmesh.new(); bm.from_mesh(c.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(cut, 0, 0),
                                   plane_no=(1, 0, 0), clear_inner=keep_front, clear_outer=not keep_front)
            bm.to_mesh(c.data); bm.free()
            c.location.x += gap if keep_front else -gap
            if is_head: c.location.z += 0.02
        o.hide_render = True


if SHOW == 'cover':
    # --- like the first cover: two Mochis up front chatting, the other six in an arc behind them, all faces visible
    FRONT = [('panda', 0.13, -0.12, 48, -4, (0.006, 0.0)), ('cat', 0.13, 0.12, -48, -4, (-0.006, 0.0))]
    BACK = [('daifuku', 14, -6), ('pumpkin', 10, -6), ('bat', 4, -8), ('dog', -4, -8), ('astronaut', -10, -6), ('snowman', -14, -6)]
    for skin, x, y, yaw, tilt, look in FRONT:
        mochi(skin, x, y, yaw, tilt, look)
    for i, (skin, yaw, tilt) in enumerate(BACK):
        y = -0.36 + 0.144 * i
        mochi(skin, -0.20 + 0.22 * abs(y) / 0.36, y, yaw - 35 * y, tilt, (0.0, 0.002))

    # a blue notebook lying on the desk by the back left robot, as in the first cover
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.26, -0.30, 0.011), rotation=(0, 0, 0.35))
    book = bpy.context.active_object; book.scale = (0.21, 0.15, 0.022); bpy.ops.object.transform_apply(scale=True)
    bk = book.modifiers.new('bevel', 'BEVEL'); bk.width = 0.002; bk.segments = 3
    book.data.materials.append(mat('book', (0.05, 0.2, 0.55), 0.6))
elif SHOW.startswith('exploded:'):
    r, h, objs = mochi(SHOW.split(':')[1], 0, 0, 0)
    explode(objs, h, 0.11)
    for m in (white, grey): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.33, 0.36, 1)   # grey core: skin pieces stand out
else:
    mochi(SHOW, 0, 0, 22, -4, (0.002, 0.002))

# --- desk --------------------------------------------------------------------------------------------
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.15, 0, -0.02)); desk = bpy.context.active_object
desk.scale = (1.6, 3.0, 0.04); bpy.ops.object.transform_apply(scale=True)
bv = desk.modifiers.new('bevel', 'BEVEL'); bv.width = 0.004; bv.segments = 4
wood = mat('wood', (0.75, 0.55, 0.36), 0.62); desk.data.materials.append(wood)
nt = wood.node_tree; b = nt.nodes['Principled BSDF']
if (TEX / 'desk' / 'diff.jpg').exists():
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / 0.9,) * 3; nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    for f, inp, color in (('diff.jpg', 'Base Color', True), ('rough.jpg', 'Roughness', False), ('nor.jpg', None, False)):
        if not (TEX / 'desk' / f).exists(): continue
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(TEX / 'desk' / f))
        t.projection = 'BOX'; t.projection_blend = 0.2
        if not color: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        if inp == 'Base Color':
            bw = nt.nodes.new('ShaderNodeRGBToBW'); rp = nt.nodes.new('ShaderNodeValToRGB')   # grain only, recoloured
            rp.color_ramp.elements[0].position = 0.004; rp.color_ramp.elements[1].position = 0.03     # the dark texture's own range
            rp.color_ramp.elements[0].color = (0.45, 0.2, 0.06, 1); rp.color_ramp.elements[1].color = (0.9, 0.52, 0.22, 1)
            nt.links.new(t.outputs['Color'], bw.inputs['Color']); nt.links.new(bw.outputs['Val'], rp.inputs['Fac'])
            nt.links.new(rp.outputs['Color'], b.inputs[inp])                 # light honey maple, like the first cover
        elif inp: continue                                               # matte: no glossy streaks from the rough map
        else:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6
            nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])

# --- world: a deep navy backdrop seen by the camera, a soft neutral light for everything else ---------
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
bg_cam = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.05; mr.inputs['From Max'].default_value = 0.35
nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.075, 0.085, 0.26, 1); ramp.color_ramp.elements[1].color = (0.012, 0.016, 0.07, 1)
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg_cam.inputs['Color'])
bg_light = nt.nodes.new('ShaderNodeBackground'); bg_light.inputs['Strength'].default_value = 0.5
if (TEX / 'sky.hdr').exists():
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(TEX / 'sky.hdr'))
    nt.links.new(env.outputs['Color'], bg_light.inputs['Color'])
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
nt.links.new(bg_light.outputs[0], mix.inputs[1]); nt.links.new(bg_cam.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])


def light(kind, loc, energy, rgb, size, aim=(0, 0, 0.08)):
    dl = bpy.data.lights.new(kind, kind); dl.energy = energy; dl.color = rgb; dl.size = size
    o = bpy.data.objects.new(kind, dl); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


light('AREA', (0.9, -0.6, 0.9), 90, (1.0, 0.93, 0.84), 0.8)     # warm key from the front left, above
light('AREA', (0.9, 0.8, 0.4), 30, (0.85, 0.9, 1.0), 1.0)      # cool fill from the right
light('AREA', (-0.7, 0.1, 0.6), 60, (0.7, 0.78, 1.0), 0.6)     # rim from behind: edges against the navy

# --- camera ------------------------------------------------------------------------------------------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
if SHOW == 'cover':
    cam.location = (0.80, 0.0, 0.42); look_at = Vector((-0.05, 0, 0.10)); cam.data.lens = 32; focus = Vector((0.02, 0, 0.10))
elif SHOW.startswith('exploded:'):   # three-quarter view from the side, so the pieces apart front to back all show
    cam.location = (0.24, -0.52, 0.22); look_at = Vector((0, 0, 0.10)); cam.data.lens = 34; focus = look_at
else:
    cam.location = (0.46, -0.08, 0.21); look_at = Vector((0, 0, 0.088)); cam.data.lens = 38; focus = Vector((0.03, 0, 0.1))
cam.rotation_euler = (look_at - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 11
cam.data.dof.focus_distance = (cam.location - focus).length

sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dev in ('OPTIX', 'CUDA', 'HIP'):
        try:
            prefs.compute_device_type = dev; prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices: d.use = d.type == dev
                sc.cycles.device = 'GPU'; break
        except TypeError: continue
except Exception: pass
sc.view_settings.look = 'AgX - Punchy'
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
