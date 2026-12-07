"""Intro video "Keys": a morning room, a desk, the panda Mochi by the monitor, the keys hidden behind a mug.
python keys.py -- OUT_DIR stills [SHOTS]   renders the start frame of each shot (1280x720 PNG)
(or blender -b --python video/blender/keys.py -- ...). Robot frame from the CAD: metres, +X forward,
Z up, head tilts about Y at (0, 0, 0.116). The desk top is z = 0; the room behind the desk is -X."""
import bpy, sys, math, pathlib, os
from mathutils import Vector, Matrix

ROOT = pathlib.Path(__file__).resolve().parents[2]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = pathlib.Path(args[0] if args else '/tmp/keys')
MODE = args[1] if len(args) > 1 else 'stills'
SHOTS = args[2].split(',') if len(args) > 2 else None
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


def box(name, loc, size, m, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.active_object
    o.name = name; o.scale = size; o.data.materials.append(m)
    if bevel:
        bpy.ops.object.transform_apply(scale=True)
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 4
    return o


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o


# --- robot ---------------------------------------------------------------------------------------
white, black, grey = mat('white', (0.85, 0.85, 0.83)), mat('tire', (0.02, 0.02, 0.02), 0.8), mat('grey', (0.3, 0.3, 0.32))


def stl(name, m, parent, mirror_y=False):
    bpy.ops.wm.stl_import(filepath=str(ROOT / 'stl' / f'{name}.stl'), global_scale=0.001)
    o = bpy.context.selected_objects[0]; o.data.materials.append(m)
    if mirror_y: o.scale.y *= -1
    o.parent = parent; bpy.ops.object.shade_auto_smooth(); return o


robot = empty('robot')
head = empty('head_pivot', (0, 0, 0.116), robot)
for n in ('base_tub', 'base_dome'): stl(n, white, robot)
for n in ('neck', 'link'): stl(n, grey, robot)
for side in (False, True):
    w = empty('wheel', (0, -0.037 if side else 0.037, 0.02), robot)
    for n, m in (('tire', black), ('wheel_rim', white)):
        o = stl(n, m, None, side); o.parent = w; o.location = (0, 0.037 if side else -0.037, -0.02)
for n in ('head_back', 'head_face'):
    o = stl(n, white, head); o.location = (0, 0, -0.116)

skins = {}
pieces = {}


def load_skin(theme):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'skins' / 'textured' / f'{theme}.glb'))
    objs = []
    for o in set(bpy.data.objects) - before:
        if o.type != 'MESH': continue
        zmin = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        if zmin > 0.066: o.parent = head; o.location = (0, 0, -0.116)
        else: o.parent = robot
        for s in o.data.materials:
            b = s.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = 0.55
        objs.append(o)
    skins[theme] = objs
    pieces[theme] = split_pieces(objs)


def split_pieces(objs):
    """Cuts a skin into its printed pieces at the real seams (head x = -3 mm, body x = 0): mask, hood,
    chest, back. The originals are kept for the stills; the pieces are hidden until a clip shows them."""
    import bmesh
    out = {}
    for o in objs:
        is_head = o.parent == head; cut = -0.003 if is_head else 0.0
        for side, keep_front in (('front', True), ('back', False)):
            c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c)
            bm = bmesh.new(); bm.from_mesh(c.data)
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(cut, 0, 0), plane_no=(1, 0, 0),
                                   clear_inner=keep_front, clear_outer=not keep_front)
            bm.to_mesh(c.data); bm.free()
            c.hide_render = c.hide_viewport = True
            out[('mask' if is_head else 'chest') if keep_front else ('hood' if is_head else 'back')] = c
    return out


def show_skin(theme):
    for t, objs in skins.items():
        for o in objs: o.hide_render = o.hide_viewport = (t != theme)


for t in ('panda', 'bat'): load_skin(t)


# screen eyes: GC9A01 round displays behind the eye windows (y +-22 mm, z 111 mm, face at x 29 mm)
def disk(name, r, m, parent, x, depth=0.0006):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=depth, rotation=(0, math.pi / 2, 0))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); o.parent = parent; o.location = (x, 0, 0); return o


screen = mat('screen', (0.003, 0.004, 0.01), 0.2)
iris = mat('iris', (0.25, 0.85, 1.0), emit=5.0)
glint = mat('glint', (1, 1, 1), emit=10.0)
pupils = []
for y in (0.022, -0.022):
    e = empty('eye', (0.0, y, 0.111 - 0.116), head)
    disk('screen', 0.019, screen, e, 0.0295)
    p = empty('pupil', (0, 0, 0), e)
    disk('iris', 0.0085, iris, p, 0.0302)
    g = disk('glint', 0.0024, glint, p, 0.0306); g.location = (0.0306, -0.003, 0.003)
    pupils.append(p)


def eyes(scale=(1, 1, 1), look=(0, 0)):
    """scale z < 0.1 is closed; look moves the pupils on the screen (y, z, metres)."""
    for p in pupils: p.scale = scale; p.location = (0, look[0], look[1])


# --- room ----------------------------------------------------------------------------------------
wood = bpy.data.materials.new('wood'); wood.use_nodes = True
nt = wood.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.5
wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.inputs['Scale'].default_value = 5
wave.inputs['Distortion'].default_value = 5; wave.bands_direction = 'X'
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.42, 0.26, 0.14, 1); ramp.color_ramp.elements[1].color = (0.6, 0.4, 0.22, 1)
nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

FLOOR = -0.75
box('desk', (0, 0, -0.02), (0.7, 1.5, 0.04), wood, 0.004)
for x in (-0.3, 0.3):
    for y in (-0.7, 0.7): box('leg', (x, y, (FLOOR - 0.04) / 2), (0.04, 0.04, -FLOOR - 0.04), mat('steel', (0.1, 0.1, 0.1), 0.4, metal=0.6))
box('floor', (-1.0, 0, FLOOR - 0.01), (7, 7, 0.02), mat('floorwood', (0.35, 0.24, 0.16), 0.6))
wall = mat('wall', (0.82, 0.78, 0.7), 0.9)
box('back_wall', (-2.6, 0, 0.6), (0.05, 6, 3.2), wall)
box('side_wall', (-0.8, 2.3, 0.6), (4, 0.05, 3.2), wall)
box('side_wall_r', (-0.8, -2.3, 0.6), (4, 0.05, 3.2), wall)
box('front_wall', (2.0, 0, 0.6), (0.05, 6, 3.2), wall)   # behind the chair: what Mochi's camera sweeps past
# door in the back wall, ajar slightly to the right of the desk as seen from the front
door_m = mat('door', (0.92, 0.9, 0.86), 0.45)
box('door_frame', (-2.57, 0.95, FLOOR + 1.02), (0.06, 0.98, 2.06), mat('frame', (0.95, 0.94, 0.9), 0.5))
door_pivot = empty('door_pivot', (-2.52, 0.53, FLOOR))
d = box('door', (0, 0.42, 1.0), (0.04, 0.84, 2.0), door_m, 0.004); d.parent = door_pivot
k = cyl('knob', (0.04, 0.76, 0.98), 0.025, 0.05, mat('brass', (0.8, 0.6, 0.25), 0.25, metal=1), rot=(0, math.pi / 2, 0)); k.parent = door_pivot
# coat hook with a jacket next to the door
cyl('hook', (-2.535, 1.75, FLOOR + 1.695), 0.007, 0.08, mat('steel2', (0.15, 0.15, 0.15), 0.3, metal=0.8), rot=(0, math.pi / 2, 0))
cyl('hook_plate', (-2.573, 1.75, FLOOR + 1.695), 0.022, 0.006, bpy.data.materials['steel2'], rot=(0, math.pi / 2, 0))
_before_jacket = set(bpy.data.objects)


def leather_mat():
    m = bpy.data.materials.new('leather'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def noise(scale, detail=4.0):
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
    tone = noise(6); ramp = nt.nodes.new('ShaderNodeValToRGB')        # worn, uneven brown
    ramp.color_ramp.elements[0].color = (0.004, 0.0025, 0.002, 1); ramp.color_ramp.elements[1].color = (0.022, 0.012, 0.007, 1)
    nt.links.new(tone.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    rough = nt.nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = 0.32; rough.inputs['To Max'].default_value = 0.6
    nt.links.new(noise(14).outputs['Fac'], rough.inputs['Value']); nt.links.new(rough.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 0.0; b.inputs['Specular IOR Level'].default_value = 0.3
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25; bump.inputs['Distance'].default_value = 0.0004
    nt.links.new(noise(900, 2).outputs['Fac'], bump.inputs['Height'])  # pebbled grain
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def hanging_jacket(origin):
    """A leather jacket hung by its collar loop on the hook: the collar peaks at the hook, the shoulders
    slope down, the body falls flat against the wall with folds that radiate from the hook and straighten
    lower down, the sleeves hang in front of the sides, bunched at the elbow."""
    import bmesh
    lm = leather_mat(); zipm = mat('zip', (0.22, 0.2, 0.17), 0.35, metal=1)
    L, NT, NS = 0.66, 44, 64

    def ztop(t): return -0.19 * abs(t) ** 1.35

    def front_x(t, s):
        """Distance of the front panel from the wall."""
        sm = min(1.0, s / 0.25); sm = sm * sm * (3 - 2 * sm)
        xb = 0.045 * (1 - s) ** 1.5 + 0.01
        d = (0.008 + 0.045 * sm) * math.sqrt(max(0.0, 1 - t * t))
        d -= 0.006 * math.exp(-(t / 0.035) ** 2) * sm                              # the zipped front
        d -= 0.0025 * math.exp(-((s - 0.27) / 0.012) ** 2) * sm                     # yoke seam
        d += 0.004 * math.exp(-((s - 0.95) / 0.04) ** 2) - 0.003 * math.exp(-((s - 0.9) / 0.008) ** 2)   # waistband
        y = t * (0.2 + 0.03 * s); z = ztop(t) * (1 - s) - L * s
        phi = math.atan2(y, -(z - 0.02))                                            # folds radiate from the hook
        fold = 0.009 * math.sin(phi * 9 + 0.8) * (1 - s) ** 1.2 + \
               (0.006 * math.sin(y * 31 + 2 * math.sin(z * 5)) + 0.004 * math.sin(y * 67 + z * 9)) * s
        return xb + max(0.0, d + fold * math.sqrt(max(0.0, 1 - t * t)) * sm)

    def body_pt(t, s, front):
        y = t * (0.2 + 0.03 * s)
        z = ztop(t) * (1 - s) - L * s + 0.01 * math.sin(t * 6 + 1) * s ** 4
        return (front_x(t, s) if front else 0.045 * (1 - s) ** 1.5 + 0.01, y, z)

    def mesh_obj(name, verts, faces, m, thick=0.003, sub=2):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.location = origin
        o.data.materials.append(m)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        for f in me.polygons: f.use_smooth = True
        if sub: sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = sd.render_levels = sub
        if thick: so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = thick
        return o

    def grid(fn, nu, nv, closed_u=False):
        verts = [fn(i, j) for j in range(nv + 1) for i in range(nu + (0 if closed_u else 1))]
        w = nu if closed_u else nu + 1; faces = []
        for j in range(nv):
            for i in range(nu):
                i2 = (i + 1) % w if closed_u else i + 1
                faces.append([j * w + i, j * w + i2, (j + 1) * w + i2, (j + 1) * w + i])
        return verts, faces

    vf, ff = grid(lambda i, j: body_pt(-1 + 2 * i / NT, j / NS, True), NT, NS)
    vb, fb = grid(lambda i, j: body_pt(-1 + 2 * i / NT, j / NS, False), NT, NS)
    mesh_obj('jacket_body', vf + vb, ff + [[v + len(vf) for v in f[::-1]] for f in fb], lm)

    # collar: a strip folded down over the shoulders, opening into a V at the front
    def collar(i, j):
        t = -0.7 + 1.4 * i / 30; k = j / 4
        w = 0.045 + 0.03 * math.exp(-(t / 0.12) ** 2)
        s_ = min(0.24, (w * k) / L * 1.6)
        p = body_pt(t, s_, True)
        return (p[0] + 0.006 + 0.004 * math.sin(math.pi * k), p[1] + 0.01 * k * math.copysign(1, t) * math.exp(-(t / 0.12) ** 2), p[2] + 0.006 - 0.0 * k)
    v, f = grid(collar, 30, 4); mesh_obj('jacket_collar', v, f, lm, thick=0.004)

    # sleeves: tucked under the shoulder, hanging forward of the sides, irregular bunching
    for sg in (-1, 1):
        R, N = 20, 40
        def sleeve(i, j):
            s_ = j / N; a = 2 * math.pi * i / R
            cy = sg * (0.185 - 0.025 * s_); cz = -0.2 - 0.47 * s_
            cx = 0.035 + 0.04 * math.sin(math.pi * 0.8 * s_) + 0.012 * s_
            r = (0.041 - 0.01 * s_ + 0.0045 * math.sin(s_ * 23 + sg) * math.exp(-((s_ - 0.5) / 0.2) ** 2)
                 + 0.003 * math.sin(s_ * 51 + 2 * sg) * s_ + 0.002 * math.exp(-((s_ - 0.96) / 0.025) ** 2))
            r *= 0.6 + 0.4 * min(1.0, s_ / 0.08)                                    # closes up under the shoulder
            return (cx + 0.6 * r * math.cos(a), cy + r * math.sin(a), cz + 0.004 * math.sin(a * 2 + s_ * 11))
        v, f = grid(sleeve, R, N, closed_u=True)
        mesh_obj(f'jacket_sleeve{sg}', v, f, lm)

    # zip down the front, two slanted pocket zips, the pull, and the hanging loop over the hook
    def strip(name, pts, w):
        verts, faces = [], []
        for k, (x, y, z) in enumerate(pts):
            verts += [(x, y - w, z), (x, y + w, z)] if name != 'pz' else [(x, y, z - w), (x, y, z + w)]
            if k: faces.append([2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k])
        return mesh_obj('jacket_zip', verts, faces, zipm, thick=0.0025, sub=0)
    strip('fz', [(front_x(0, s_) + 0.0015, 0.0, ztop(0) * (1 - s_) - L * s_) for s_ in [0.07 + 0.86 * k / 60 for k in range(61)]], 0.003)
    for sg in (-1, 1):
        pts = []
        for k in range(13):
            t = sg * (0.42 + 0.14 * k / 12); s_ = 0.66 - 0.1 * k / 12
            x, y, z = body_pt(t, s_, True); pts.append((x + 0.0015, y, z))
        strip('pz', pts, 0.002)
    box('zip_pull', (origin[0] + front_x(0, 0.12) + 0.004, origin[1] + 0.004, origin[2] - L * 0.12 - 0.012), (0.003, 0.009, 0.026), zipm)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.011, minor_radius=0.002, location=(origin[0] + 0.04, origin[1], origin[2] + 0.006),
                                     rotation=(0, math.pi / 2, 0))
    bpy.context.active_object.data.materials.append(lm)


def jacket_model(path, top, height=0.66, rot_deg=90.0):
    """Hangs a ready-made jacket model (GLB/OBJ/FBX) on the hook: scaled to its length, turned so its front
    faces the room (+X), its top at the hook, its back against the wall."""
    before = set(bpy.data.objects); ext = path.suffix.lower()
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == '.obj': bpy.ops.wm.obj_import(filepath=str(path))
    elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=str(path))
    else: bpy.ops.wm.stl_import(filepath=str(path))
    objs = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
    root = empty('jacket_model')
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o != root:
            mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    root.rotation_euler = (0, 0, math.radians(rot_deg)); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    k = height / (hi.z - lo.z); root.scale = (k, k, k); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    root.location += Vector((top[0] + 0.004 - lo.x, top[1] - (lo.y + hi.y) / 2, top[2] - hi.z))
    for o in objs:
        for m in o.data.materials:
            b = m.node_tree.nodes.get('Principled BSDF') if m and m.node_tree else None
            if b: b.inputs['Metallic'].default_value = 0
    if os.environ.get('JACKET_DROP'): drop_sleeves(objs, top, height)
    return objs


def drop_sleeves(objs, top, height):
    """A model made worn (T or A pose) hung on a hook: its sleeves swing down to the sides from the shoulder
    seams and rest a little in front of the body, and the shoulders sag. Works in world space on baked meshes."""
    bpy.context.view_layer.update()
    for o in objs:                                   # bake the placement into the meshes
        o.data = o.data.copy(); mw = o.matrix_world.copy(); o.parent = None
        o.data.transform(mw); o.matrix_world = Matrix()
    vs = [v for o in objs for v in o.data.vertices]
    zs = [v.co.z for v in vs]; zlo, zhi = min(zs), max(zs); H = zhi - zlo
    y0 = top[1]
    hem = [abs(v.co.y - y0) for v in vs if v.co.z < zlo + 0.08 * H]
    ys = max(hem) * 0.92                              # the shoulder seam sits about over the hem's side
    zsh = zhi - 0.17 * H
    for side in (-1, 1):
        arm = [v.co for v in vs if (v.co.y - y0) * side > ys + 0.02]
        if not arm: continue
        tip = max(arm, key=lambda c: (c.y - y0) * side)
        dy, dz = (tip.y - (y0 + side * ys)), tip.z - zsh
        cur = math.atan2(dz, dy * side)               # angle of the arm below the horizontal (negative = down)
        want = -math.radians(84)                      # hanging almost straight down
        rot = want - cur
        for o in objs:
            for v in o.data.vertices:
                u = (v.co.y - y0) * side - ys
                if u <= 0: continue
                w = min(1.0, u / 0.05); w = w * w * (3 - 2 * w)
                a = rot * w * side
                py, pz = v.co.y - (y0 + side * ys), v.co.z - zsh
                ca, sa = math.cos(a), math.sin(a)
                v.co.y = y0 + side * ys + ca * py - sa * pz
                v.co.z = zsh + sa * py + ca * pz
                v.co.x += 0.03 * w                      # in front of the body, not through it
    for o in objs:                                   # shoulders sag away from the hook
        for v in o.data.vertices:
            d = abs(v.co.y - y0)
            if v.co.z > zsh - 0.05 * H: v.co.z -= 0.25 * max(0.0, d - 0.03) * min(1.0, (v.co.z - (zsh - 0.05 * H)) / (0.2 * H))
    # empty, it hangs flat against the wall; then back to its length, top at the hook
    xs = [v.co.x for v in vs]; xw = min(xs)
    zs = [v.co.z for v in vs]; k = height / (max(zs) - min(zs)); zt = max(zs)
    for v in vs:
        v.co.x = xw + (v.co.x - xw) * 0.55 * k
        v.co.y = y0 + (v.co.y - y0) * k
        v.co.z = top[2] + (v.co.z - zt) * k
    for o in objs:
        o.data.update()
        for m in o.data.materials:                   # worn leather, not lacquer
            b = m.node_tree.nodes.get('Principled BSDF') if m and m.node_tree else None
            if b and not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = max(0.3, b.inputs['Roughness'].default_value)
            elif b:
                mr = m.node_tree.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.3
                src = b.inputs['Roughness'].links[0].from_socket
                m.node_tree.links.new(src, mr.inputs['Value']); m.node_tree.links.new(mr.outputs['Result'], b.inputs['Roughness'])
            if b and os.environ.get('JACKET_TINT'):          # e.g. JACKET_TINT=0.32,0.19,0.11 for brown leather
                nt = m.node_tree; mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0
                mix.inputs[7].default_value = (*[float(c) for c in os.environ['JACKET_TINT'].split(',')], 1)
                if b.inputs['Base Color'].is_linked:
                    nt.links.new(b.inputs['Base Color'].links[0].from_socket, mix.inputs[6])
                else: mix.inputs[6].default_value = b.inputs['Base Color'].default_value
                nt.links.new(mix.outputs[2], b.inputs['Base Color'])


_jk = os.environ.get('JACKET', '')          # e.g. JACKET=video/blender/props/jacket_meshy.glb; empty: drawn jacket
if _jk:
    jacket_model(ROOT / _jk, (-2.575, 1.75, FLOOR + 1.69), float(os.environ.get('JACKET_H', '0.66')),
                 float(os.environ.get('JACKET_ROT', '90')))
else:
    hanging_jacket((-2.575, 1.75, FLOOR + 1.683))
jacket = list(set(bpy.data.objects) - _before_jacket)
# sofa with cushions on the right of the room
sofa = mat('sofa', (0.55, 0.6, 0.52), 0.9)
box('sofa_seat', (-1.9, -1.3, FLOOR + 0.22), (0.85, 1.7, 0.44), sofa, 0.05)
box('sofa_back', (-2.3, -1.3, FLOOR + 0.55), (0.25, 1.7, 0.8), sofa, 0.05)
box('sofa_arm', (-1.9, -2.1, FLOOR + 0.4), (0.85, 0.2, 0.6), sofa, 0.05)
box('cushion1', (-2.05, -1.0, FLOOR + 0.62), (0.18, 0.42, 0.4), mat('cush1', (0.85, 0.55, 0.25), 0.9), 0.06, rot=(0.2, -0.25, 0))
box('cushion2', (-2.05, -1.65, FLOOR + 0.62), (0.18, 0.42, 0.4), mat('cush2', (0.3, 0.45, 0.6), 0.9), 0.06, rot=(-0.15, -0.25, 0.1))
# bookshelf and a plant at the back
box('shelf', (-2.4, -0.3, FLOOR + 0.9), (0.3, 0.6, 1.8), mat('shelf', (0.5, 0.36, 0.22), 0.6), 0.01)
for i, c in enumerate([(0.7, 0.2, 0.2), (0.2, 0.4, 0.6), (0.85, 0.75, 0.3), (0.3, 0.55, 0.35)]):
    box(f'book{i}', (-2.33, -0.52 + i * 0.13, FLOOR + 1.35), (0.22, 0.1, 0.28), mat(f'book{i}', c, 0.7))
cyl('pot', (-2.3, 0.2, FLOOR + 0.18), 0.15, 0.36, mat('pot', (0.75, 0.45, 0.3), 0.7))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.32, location=(-2.3, 0.2, FLOOR + 0.62))
bpy.context.active_object.data.materials.append(mat('leaves', (0.15, 0.4, 0.15), 0.7))
# window on the left wall, the morning sun comes through it
glow = mat('window', (1.0, 0.95, 0.85), emit=0.7)
box('window', (-1.0, 2.27, 0.75), (1.2, 0.02, 1.1), glow)

# desk props: monitor, keyboard, mug, keys behind the mug, a notebook and a pencil
mon_m = mat('monitor', (0.04, 0.04, 0.045), 0.35)
box('monitor', (-0.22, -0.35, 0.27), (0.03, 0.62, 0.36), mon_m, 0.006)
box('monitor_screen', (-0.204, -0.35, 0.275), (0.002, 0.58, 0.32), mat('monscreen', (0.25, 0.35, 0.5), 0.2, emit=0.6))
box('monitor_neck', (-0.25, -0.35, 0.06), (0.03, 0.05, 0.12), mon_m)
box('monitor_foot', (-0.22, -0.35, 0.004), (0.16, 0.22, 0.008), mon_m, 0.003)
box('keyboard', (0.12, -0.35, 0.008), (0.14, 0.42, 0.016), mat('kbd', (0.85, 0.85, 0.82), 0.5), 0.004)
MUG = (0.16, 0.06)
cyl('mug', (*MUG, 0.0475), 0.04, 0.095, mat('mug', (0.85, 0.55, 0.12), 0.3))
# the handle: an upright loop standing out from the side (its plane holds the mug's axis), cut at the wall
bpy.ops.mesh.primitive_torus_add(major_radius=0.024, minor_radius=0.0058, major_segments=48, minor_segments=16,
                                 location=(MUG[0], MUG[1] - 0.042, 0.05), rotation=(0, math.pi / 2, 0))
_h = bpy.context.active_object; _h.name = 'mug_handle'; _h.scale = (1, 1, 1.2)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
import bmesh
_bm = bmesh.new(); _bm.from_mesh(_h.data)
bmesh.ops.bisect_plane(_bm, geom=_bm.verts[:] + _bm.edges[:] + _bm.faces[:], plane_co=(0, 0.042 - 0.037, 0),
                       plane_no=(0, 1, 0), clear_outer=True)   # drop the half inside the cup (local y > -0.037 from the axis)
_bm.to_mesh(_h.data); _bm.free()
_h.data.materials.append(bpy.data.materials['mug']); bpy.ops.object.shade_smooth()
cyl('coffee', (*MUG, 0.088), 0.036, 0.004, mat('coffee', (0.12, 0.06, 0.03), 0.15))
book_m = mat('notebook', (0.2, 0.3, 0.45), 0.7)
box('notebook', (0.12, 0.48, 0.006), (0.15, 0.21, 0.012), book_m, 0.002, rot=(0, 0, 0.25))
cyl('pencil', (0.2, 0.42, 0.016), 0.0045, 0.17, mat('pencil', (0.9, 0.6, 0.05), 0.5), rot=(math.pi / 2, 0, 0.9), verts=6)
# keys on a ring, on the desk just behind the mug as seen from the chair
KEYS = (MUG[0] - 0.075, MUG[1] - 0.005)
keys = empty('keys', (*KEYS, 0.0035))
metal = mat('keymetal', (0.75, 0.72, 0.65), 0.25, metal=1)
bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0013, location=(0, 0, 0))
ring = bpy.context.active_object; ring.data.materials.append(metal); ring.parent = keys
for i, ang in enumerate((0.3, 1.1)):
    k = empty(f'key{i}', (0, 0, 0.0015 * i), keys); k.rotation_euler = (0, 0, ang)
    h = cyl('keyhead', (0.022, 0, 0), 0.009, 0.002, metal if i else mat('keyred', (0.7, 0.1, 0.1), 0.4)); h.parent = k
    bl = box('blade', (0.048, 0, 0), (0.036, 0.007, 0.002), metal); bl.parent = k
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.009, 0.0, 0)); fob = bpy.context.active_object
fob.scale = (0.012, 0.008, 0.003); fob.data.materials.append(mat('fob', (0.1, 0.1, 0.12), 0.5)); fob.parent = keys; fob.rotation_euler = (0, 0, 2.6)
fob.location = (-0.016, 0.006, 0)

# --- light: morning sun through the window, soft sky fill ----------------------------------------
wd = bpy.data.worlds.new('day'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.7, 1)
wd.node_tree.nodes['Background'].inputs[1].default_value = 0.6


def light(kind, loc, rot, energy, rgb, size=0.2):
    dl = bpy.data.lights.new(kind, kind); dl.energy = energy; dl.color = rgb
    if kind == 'AREA': dl.size = size
    if kind == 'SUN': dl.angle = math.radians(2)
    o = bpy.data.objects.new(kind, dl); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o


light('SUN', (0, 3, 2), (math.radians(-55), 0, math.radians(15)), 3.5, (1.0, 0.88, 0.72))
light('AREA', (-1.0, 2.0, 0.75), (math.radians(90), 0, 0), 250, (1.0, 0.92, 0.8), 1.2)
light('AREA', (1.4, -0.5, 1.2), (0, math.radians(55), math.radians(-10)), 120, (0.85, 0.9, 1.0), 1.5)   # fill from the chair side

# --- cameras -------------------------------------------------------------------------------------
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
tgt = empty('cam_target')
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam.data.dof.use_dof = True


def frame(loc, look, lens, fstop, focus):
    cam.location = loc; tgt.location = look; cam.data.lens = lens
    cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (Vector(loc) - Vector(focus)).length


MOCHI = (0.0, 0.34)       # robot spot, at the right of the monitor as seen from the chair


def place(x=MOCHI[0], y=MOCHI[1], yaw=0.0, tilt=0.0):
    robot.location = (x, y, 0); robot.rotation_euler = (0, 0, math.radians(yaw))
    head.rotation_euler = (0, math.radians(tilt), 0)


def head_pos():
    return robot.matrix_world @ Vector((0.0, 0, 0.11))


def door(open_deg):
    door_pivot.rotation_euler = (0, 0, math.radians(-open_deg))


def keys_visible(on):
    keys.hide_render = keys.hide_viewport = not on


# Each shot: the start frame that PixVerse or the Blender animation starts from.
def shot(name):
    show_skin('panda'); keys_visible(True); door(0); eyes(); place()
    if name == '1':      # close on Mochi asleep, the room behind it out of focus (the person moves there)
        place(yaw=8); eyes((1, 1, 0.06))
        bpy.context.view_layer.update(); hp = head_pos()
        frame((0.66, 0.24, 0.12), (hp.x - 0.3, hp.y + 0.06, hp.z - 0.04), 45, 2.0, hp)
    elif name == '2':    # what Mochi's camera sees: the desk from its forehead, the keys behind the mug
        place(yaw=-60, tilt=22)
        bpy.context.view_layer.update()
        p = robot.matrix_world @ Vector((0.035, 0, 0.128))
        frame(tuple(p), (KEYS[0], KEYS[1], 0.0), 26, 8.0, (KEYS[0], KEYS[1], 0))
    elif name == '3':    # Mochi has turned to the mug; room for a hand to come in from the front
        place(x=0.02, y=0.3, yaw=-75, tilt=14)
        bpy.context.view_layer.update()
        frame((0.30, -0.28, 0.14), (0.06, 0.12, 0.04), 32, 4.0, (0.09, 0.06, 0.03))
    elif name == '4':    # wide: Mochi in front, the door and the jacket at the back
        place(yaw=-12); keys_visible(False)
        bpy.context.view_layer.update(); hp = head_pos()
        frame((0.75, -0.12, 0.17), (-1.2, 0.55, 0.15), 30, 4.0, hp)
    elif name == '5a':   # medium close for the skin swap, panda
        place(yaw=25); keys_visible(False)
        bpy.context.view_layer.update(); hp = head_pos()
        frame((0.48, 0.48, 0.15), (hp.x, hp.y, hp.z - 0.03), 45, 2.8, hp)
    elif name == '5b':   # the same framing, bat
        place(yaw=25); keys_visible(False); show_skin('bat'); eyes((1, 1.2, 0.5), (0, -0.002))
        bpy.context.view_layer.update(); hp = head_pos()
        frame((0.48, 0.48, 0.15), (hp.x, hp.y, hp.z - 0.03), 45, 2.8, hp)
    elif name == '6':    # door shut, bat Mochi turns back to the desk
        place(yaw=-12); keys_visible(False); show_skin('bat')
        bpy.context.view_layer.update(); hp = head_pos()
        frame((0.75, -0.12, 0.17), (-1.2, 0.55, 0.15), 30, 4.0, hp)


sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.eevee.use_raytracing = True; sc.eevee.taa_render_samples = 48
sc.render.image_settings.file_format = 'PNG'
OUT.mkdir(parents=True, exist_ok=True)

if MODE == 'stills':
    for s in SHOTS or ['1', '2', '3', '4', '5a', '5b', '6']:
        shot(s); sc.render.filepath = str(OUT / f'start_{s}.png'); bpy.ops.render.render(write_still=True)


# --- animation: the moments where only Mochi acts (PixVerse adds the person in the others) --------
# python keys.py -- OUT anim CLIP[,CLIP] [SAMPLES]  renders OUT/CLIP/####.png at 24 fps
# clips: wake, pov, turn, swap, wings, watch. Encode: ffmpeg -framerate 24 -i OUT/CLIP/%04d.png -pix_fmt yuv420p CLIP.mp4
FPS = 24


OFF = 0                          # added to every key: lets the film reuse a clip later in its timeline


def k(o, path, f, v):
    setattr(o, path, v); o.keyframe_insert(path, frame=f + OFF)


def k_eyes(f, scale=(1, 1, 1), look=(0, 0)):
    for p in pupils:
        k(p, 'scale', f, scale); k(p, 'location', f, (0, look[0], look[1]))


def k_pose(f, x, y, yaw, tilt):
    k(robot, 'location', f, (x, y, 0)); k(robot, 'rotation_euler', f, (0, 0, math.radians(yaw)))
    k(head, 'rotation_euler', f, (0, math.radians(tilt), 0))


CLOSED, OPEN, WIDE = (1, 1, 0.06), (1, 1, 1), (1, 1.35, 1.35)
HAPPY = (1, 1.15, 0.42)          # squashed upward: reads as a smiling arc on the round screen


def blink(f):
    k_eyes(f, OPEN); k_eyes(f + 2, CLOSED); k_eyes(f + 4, OPEN)


def clip(name, fresh=True):
    """Keys the clip and returns its length in frames. fresh=False keys it into the film (no reset, no camera)."""
    if fresh:
        for o in (robot, head, *pupils, cam, tgt): o.animation_data_clear()
        for ps in pieces.values():
            for o in ps.values(): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
    if name == 'wake':       # shot 1: eyes open at a voice off screen, head lifts, it turns to the room
        fresh and shot('1'); x, y = MOCHI
        k_pose(0, x, y, 8, 0); k_eyes(0, CLOSED); k_eyes(22, CLOSED); k_eyes(28, OPEN)
        k_pose(30, x, y, 8, 0); k_pose(44, x, y, 8, -8)
        blink(52); k_eyes(60, OPEN, (0.004, 0.001)); k_pose(62, x, y, 8, -8); k_pose(82, x, y, 30, -12)
        k_eyes(96, OPEN, (0.004, 0.001)); return 100
    if name == 'pov':        # shot 2: what its camera sees: a slow sweep across the desk that stops on the keys
        fresh and shot('2'); x, y = MOCHI
        n = 120
        for f in range(0, n + 1, 2):
            t = min(f / 96, 1); t = t * t * (3 - 2 * t)
            yaw = 25 + (-60 - 25) * t; tilt = 14 + 8 * t
            place(x, y, yaw, tilt); bpy.context.view_layer.update()
            p = robot.matrix_world @ Vector((0.035, 0, 0.128))
            aim = robot.matrix_world @ (Vector((0.035, 0, 0.128)) + Vector((math.cos(math.radians(tilt)), 0, -math.sin(math.radians(tilt)))))
            k(cam, 'location', f, tuple(p)); k(tgt, 'location', f, tuple(aim))
        return n
    if name == 'turn':       # shot 3: it rolls a little toward the mug, stops, tilts its head at it, glances
        fresh and shot('3'); place(); x, y = MOCHI
        k_pose(0, x, y, -10, 0); k_eyes(0, OPEN)
        k_pose(18, x, y, -75, 0)
        k_pose(26, x, y, -75, 0); k_pose(46, 0.02, 0.26, -75, 0)
        k_pose(54, 0.02, 0.26, -75, 14); k_eyes(54, OPEN); k_eyes(60, WIDE, (0.0, -0.003))
        blink(72); k_eyes(80, OPEN, (0.003, -0.003)); k_eyes(90, OPEN, (0.003, -0.003)); return 96
    if name == 'swap':       # shot 5: the panda skin comes off piece by piece, the bare core, the bat goes on
        fresh and shot('5a'); x, y = MOCHI
        for o in skins['panda'] + skins['bat']: o.hide_render = o.hide_viewport = True
        # each piece leaves along the direction it slides off the printed robot: front pieces forward, back pieces back
        away = {'mask': (0.16, 0, 0.05), 'hood': (-0.18, 0, 0.06), 'chest': (0.16, 0, -0.01), 'back': (-0.18, 0, 0.0)}
        base = {}
        for t in ('panda', 'bat'):
            for n, o in pieces[t].items(): base[o.name] = tuple(o.location)
        def move(o, f0, f1, out_first):
            b0 = Vector(base[o.name]); d = Vector(away[n_of[o.name]])
            a, z = (b0, b0 + d) if out_first else (b0 + d, b0)
            k(o, 'location', f0, tuple(a)); k(o, 'location', f1, tuple(z))
        n_of = {o.name: n for t in ('panda', 'bat') for n, o in pieces[t].items()}
        def vis(o, f_on, f_off):   # shown from f_on, hidden again from f_off (None: stays)
            keys_ = [(0, f_on > 0), (f_on, False)] + ([(f_off, True)] if f_off is not None else [])
            for f, h in keys_:
                o.hide_render = h; o.keyframe_insert('hide_render', frame=f + OFF)
        k_pose(0, x, y, 25, 0); k_eyes(0, OPEN); blink(6)
        # panda off: mask, hood, then the body pieces; the head dips a little at each pull
        order = (('mask', 18), ('hood', 30), ('chest', 42), ('back', 50))
        for n, f in order:
            o = pieces['panda'][n]; vis(o, 0, f + 12); move(o, f, f + 12, True)
        for f in (18, 30): k_pose(f, x, y, 25, 0); k_pose(f + 4, x, y, 25, 5); k_pose(f + 10, x, y, 25, 0)
        # bare core: it looks down at itself, then up, eyes narrow, a little shy
        k_eyes(62, OPEN); k_eyes(70, OPEN, (0, -0.005)); k_pose(64, x, y, 25, 0); k_pose(74, x, y, 25, 14)
        k_eyes(84, (1, 1, 0.5), (0, -0.004)); k_pose(90, x, y, 25, 14); k_pose(100, x, y, 25, 0); k_eyes(100, (1, 1, 0.5))
        # bat on, in the opposite order; a small bob as each piece clicks home
        for n, f in (('back', 100), ('chest', 110), ('hood', 122), ('mask', 134)):
            o = pieces['bat'][n]; vis(o, f, None); move(o, f, f + 10, False)
            k_pose(f + 10, x, y, 25, 0); k_pose(f + 12, x, y, 25, 3); k_pose(f + 15, x, y, 25, 0)
        k_eyes(146, (1, 1, 0.5)); k_eyes(150, OPEN); blink(156); k_eyes(166, OPEN); return 168
    if name == 'wings':      # shot 5: bat skin on; it looks down at its wings, back up, happy, wiggles
        fresh and shot('5b'); x, y = MOCHI
        k_pose(0, x, y, 25, 0); k_eyes(0, OPEN); blink(6)
        k_pose(16, x, y, 25, 0); k_pose(30, x, y, 25, 22); k_eyes(30, OPEN, (-0.004, -0.005))
        k_eyes(40, OPEN, (0.004, -0.005)); k_pose(48, x, y, 25, 22); k_pose(60, x, y, 25, -6)
        k_eyes(60, OPEN); k_eyes(66, HAPPY, (0, 0.002))
        for i, yaw in enumerate((33, 17, 31, 19, 25)): k_pose(68 + 6 * i, x, y, yaw, -6)
        k_eyes(100, HAPPY, (0, 0.002)); return 104
    if name == 'watch':      # shot 6: door shut; it turns back to the desk, then a slow watchful blink
        fresh and shot('6'); x, y = MOCHI
        k_pose(0, x, y, -12, -6); k_eyes(0, OPEN); k_pose(14, x, y, -12, -6); k_pose(40, x, y, 15, 0)
        k_eyes(56, OPEN); k_eyes(66, (1, 1, 0.45)); k_eyes(80, (1, 1, 0.45)); k_eyes(88, OPEN)
        k_eyes(100, OPEN); return 104
    raise ValueError(name)


# --- the film: the whole script in one take, seen through the person's eyes ------------------------
# The camera is the person: it searches the room, follows Mochi to the mug, puts on the jacket, comes
# back for the skin swap and leaves, switching the light off. Mochi's own camera view (clip 'pov') is cut in at INSERT_POV.
EYE = FLOOR + 1.62                # standing eye height
INSERT_POV = 150                  # film frame after which the edit cuts to Mochi's camera
LINES = {                         # film frame each line starts at (the edit places the audio here)
    'person_keys': 14, 'mochi_behind_the_mug': 196, 'person_thanks': 286, 'person_back_late': 340,
    'mochi_forecast': 404, 'person_good_call': 494, 'mochi_wait_up': 580, 'person_night_shift': 676,
    'mochi_keep_watch': 1050}
S = 110                           # shot D grew by this many frames (Mochi's forecast line): later shots shift


def k_cam(f, loc, look, lens=30):
    k(cam, 'location', f, loc); k(tgt, 'location', f, look); k(cam.data, 'lens', f, lens)


def k_hide(objs, f, hidden):
    for o in objs:
        o.hide_render = hidden; o.keyframe_insert('hide_render', frame=f + OFF)


def talk(f, dur, base=OPEN):
    """Mochi speaks: its eyes pulse with the syllables, then a small nod."""
    n = int(dur * FPS)
    for i in range(0, n, 4):
        g = 1.12 if (i // 4) % 2 == 0 else 1.0
        k_eyes(f + i, (base[0], base[1] * g, base[2] * g))
    k_eyes(f + n, base)


def film():
    global OFF
    for o in (robot, head, *pupils, cam, tgt, door_pivot, keys, *jacket): o.animation_data_clear()
    for ps in pieces.values():
        for o in ps.values(): o.animation_data_clear(); o.hide_render = True
    for o in skins['bat']: o.hide_render = True
    k_hide(skins['panda'], 0, False); k_hide(skins['panda'], 570 + S, True)      # the pieces take over at the swap
    k_hide([*keys.children_recursive], 0, False); k_hide([*keys.children_recursive], 262, True)
    k_hide(jacket, 0, False); k_hide(jacket, 510, True)
    cam.data.dof.aperture_fstop = 2.8
    cam.data.dof.focus_object = head
    x, y = MOCHI; H = Vector((x, y, 0.11))

    # A: searching the room, muttering; Mochi wakes and turns to the voice
    k_cam(0, (-1.3, -0.7, EYE), (-2.1, -1.25, FLOOR + 0.55))           # the sofa cushions
    k_cam(34, (-1.25, -0.75, EYE - 0.15), (-2.05, -1.55, FLOOR + 0.5))
    k_cam(60, (-1.1, -0.85, EYE - 0.05), (-0.3, -0.4, 0.1))             # turns to the desk
    k_cam(96, (-0.1, -0.95, EYE - 0.25), (0.0, 0.2, 0.05))
    k_cam(130, (0.72, -0.25, 0.42), (x, y, 0.09), 35)                  # in front of the desk, facing Mochi
    k_pose(0, x, y, 0, 0); k_eyes(0, CLOSED); k_eyes(40, CLOSED); k_eyes(46, OPEN)
    k_pose(48, x, y, 0, 0); k_pose(62, x, y, 0, -10); blink(70)
    k_pose(100, x, y, -20, -10); k_pose(132, x, y, -20, -4)            # follows the person round the desk
    k_eyes(126, OPEN); k_eyes(132, OPEN, (0.003, 0)); blink(136)
    # B: it scans the desk (Mochi's camera view is cut in here)
    k_pose(150, x, y, -20, -4); k_pose(162, x, y, 25, 14); k_pose(180, x, y, -60, 20)
    k_eyes(150, OPEN, (0, 0)); k_eyes(178, WIDE, (-0.003, -0.003))
    # C: it rolls toward the mug and says where the keys are; the person looks, picks them up
    k_pose(186, x, y, -60, 20); k_pose(194, x, y, -60, 8)
    talk(196, 1.1, WIDE)
    k_pose(208, 0.03, 0.27, -60, 12); k_pose(230, 0.03, 0.27, -60, 18)
    k_cam(196, (0.72, -0.25, 0.42), (x, y, 0.09), 35)
    k_cam(222, (0.62, -0.18, 0.40), (0.13, 0.06, 0.03), 35)            # looks at the mug
    k_cam(250, (0.25, -0.12, 0.22), (KEYS[0], KEYS[1], 0.0), 30)       # leans over it: the keys
    k_cam(262, (0.22, -0.1, 0.12), (KEYS[0], KEYS[1], 0.0), 30)        # reaches down
    k_cam(280, (0.6, -0.15, 0.45), (x + 0.03, y - 0.07, 0.1), 35)      # straightens up, back to Mochi
    k_eyes(262, WIDE); k_eyes(276, HAPPY, (0, 0.002)); k_pose(276, 0.03, 0.27, -60, 18)
    k_pose(292, 0.03, 0.27, -50, -6)
    k_eyes(300, HAPPY, (0, 0.002)); k_eyes(308, OPEN)
    # D: straight to the door, past the jacket, a word over the shoulder; Mochi checks the forecast and
    # says to take the jacket; the person goes back for it; Mochi droops, answers
    k_cam(300, (0.6, -0.15, EYE - 0.4), (0.0, 0.6, 0.2))
    k_cam(330, (0.5, 1.0, EYE), (-1.5, 1.2, EYE - 0.15))
    k_cam(366, (-1.6, 1.2, EYE), (-2.48, 1.29, FLOOR + 1.05))            # heads for the door knob, the jacket at the edge
    k_cam(390, (-2.0, 1.2, EYE - 0.05), (-2.48, 1.29, FLOOR + 1.0))      # at the door
    k_cam(404, (-2.0, 1.2, EYE - 0.05), (-2.48, 1.29, FLOOR + 1.0))
    k_cam(424, (-2.0, 1.2, EYE), (x, y, 0.1), 45)                      # turns at Mochi's voice
    k_cam(478, (-2.0, 1.2, EYE), (x, y, 0.1), 50)
    k_cam(494, (-1.9, 1.45, EYE), (-2.5, 1.75, FLOOR + 1.35))           # back to the jacket on the hook
    k_cam(510, (-1.9, 1.5, EYE - 0.08), (-2.5, 1.75, FLOOR + 1.2))
    k_cam(522, (-1.85, 1.45, EYE), (-2.5, 1.2, EYE - 0.1))
    k_cam(546, (-1.95, 1.25, EYE), (x, y, 0.1), 45)                    # turns back to the desk
    k_cam(590, (-1.95, 1.25, EYE), (x, y, 0.1), 70)                    # a slow push in, as eyes focus
    k_pose(330, 0.03, 0.27, -50, -6); k_pose(380, x, y, -194, -14)       # turns to watch the person go
    k_eyes(380, OPEN); k_eyes(398, OPEN); talk(404, 3.1)                 # the forecast, eyes on the person
    k_eyes(500, HAPPY, (0, 0.002)); k_eyes(530, OPEN)                    # "Good call"
    k_eyes(546, OPEN); k_eyes(556, (1, 0.95, 0.55), (0, -0.004))        # eyes droop
    talk(580, 1.0, (1, 0.95, 0.55))
    k_eyes(610, (1, 0.95, 0.55), (0, -0.004))
    # E: the person comes back to the desk, grinning: the bat skin
    k_cam(500 + S, (-1.95, 1.25, EYE), (x, y, 0.1), 45)
    k_cam(530 + S, (-0.6, 1.2, EYE - 0.3), (x, y, 0.1), 35)
    k_cam(566 + S, (0.42, 0.62, 0.36), (x, y, 0.08), 38)               # close, looking down at Mochi
    k_pose(520 + S, x, y, -194, -14); k_pose(560 + S, x, y, 25, -16); k_eyes(540 + S, OPEN); k_eyes(556 + S, WIDE)
    # F, G: the swap and the wings, as in their clips, from the person's eyes
    OFF = 570 + S; n = clip('swap', fresh=False); OFF = 570 + S + n + 2; m = clip('wings', fresh=False); OFF = 0
    end = 570 + S + n + 2 + m
    k_cam(end, (0.42, 0.62, 0.36), (x, y, 0.08), 38)
    # H: out the door; at the doorway a last look; Mochi keeps watch; the door closes on it
    k_cam(end + 20, (0.3, 0.9, EYE - 0.3), (-1.0, 1.0, 0.3), 30)
    k_cam(end + 70, (-1.9, 0.95, EYE), (-2.6, 0.95, EYE - 0.1), 30)
    k_cam(end + 92, (-2.35, 0.95, EYE), (x, y, 0.1), 40)                # turns at the doorway
    k_pose(end, x, y, 25, -6); k_pose(end + 40, x, y, 166, -14); k_eyes(end + 40, OPEN)
    LINES['mochi_keep_watch'] = end + 100
    talk(end + 100, 1.0); k_eyes(end + 128, (1, 1, 0.45)); k_eyes(end + 142, (1, 1, 0.45)); k_eyes(end + 150, OPEN)
    # the person switches the light off on the way out: the room goes dark, only Mochi's eyes stay lit
    lamps = [o.data for o in bpy.data.objects if o.type == 'LIGHT']
    bg = sc.world.node_tree.nodes['Background'].inputs[1]
    win = bpy.data.materials['window'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f, g in ((end + 150, 1.0), (end + 154, 0.04)):
        for d in lamps: d.energy = d.energy if g == 1.0 else d.energy * g; d.keyframe_insert('energy', frame=f)
        bg.default_value = 0.6 * g; bg.keyframe_insert('default_value', frame=f)
        win.default_value = 0.7 * g; win.keyframe_insert('default_value', frame=f)
    k_eyes(end + 175, OPEN); k_eyes(end + 182, (1, 1, 0.45)); k_eyes(end + 190, OPEN)
    # a light hand-held drift on where the person looks
    for fc in tgt.animation_data.action.fcurves if hasattr(tgt.animation_data.action, 'fcurves') else []:
        md = fc.modifiers.new('NOISE'); md.scale = 40; md.strength = 0.012
    return end + 200


# --- "real" look: Cycles, photographed CC0 textures (Poly Haven) and an HDRI sky -------------------
# python keys.py -- OUT real FRAMES [SAMPLES]   renders film frames as stills, e.g. FRAMES 134,760
# Textures live in video/blender/textures/<slot>/{diff,rough,nor}.jpg (+ textures/sky.hdr); a missing
# slot keeps the plain material. Fetch them with video/blender/get_textures.py (Poly Haven, CC0).
TEX = ROOT / 'video' / 'blender' / 'textures'
REAL = {   # material name: (texture slot, metres covered by one texture tile, tint or None)
    'wood': ('desk', 1.2, None), 'floorwood': ('floor', 2.0, None), 'wall': ('wall', 1.0, (0.95, 0.9, 0.82)),
    'sofa': ('fabric', 0.6, (0.55, 0.62, 0.52)), 'cush1': ('fabric', 0.4, (0.9, 0.55, 0.25)),
    'cush2': ('fabric', 0.4, (0.3, 0.45, 0.65)), 'shelf': ('desk', 1.0, (0.7, 0.55, 0.4)),
    'notebook': ('fabric', 0.3, (0.35, 0.45, 0.65))}


def pbr(m, slot, tile, tint):
    d = TEX / slot
    if not (d / 'diff.jpg').exists(): return
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile,) * 3; nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(name, color):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(d / name))
        t.projection = 'BOX'; t.projection_blend = 0.2
        if not color: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    dif = img('diff.jpg', True)
    if tint:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(dif.outputs['Color'], bw.inputs['Color'])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = 1.6
        nt.links.new(bw.outputs['Val'], g.inputs[0]); nt.links.new(g.outputs[0], mix.inputs[6])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    else:
        nt.links.new(dif.outputs['Color'], b.inputs['Base Color'])
    for l in list(b.inputs['Base Color'].links):
        if l.from_node.type == 'VALTORGB': nt.links.remove(l)
    if (d / 'rough.jpg').exists(): nt.links.new(img('rough.jpg', False).outputs['Color'], b.inputs['Roughness'])
    if (d / 'nor.jpg').exists():
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
        nt.links.new(img('nor.jpg', False).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])


def go_real(samples):
    # textures are laid out in object space: apply the box scales so a tile is a real size
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in REAL \
                and o.data.users == 1 and not o.modifiers:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for name, (slot, tile, tint) in REAL.items():
        if name in bpy.data.materials: pbr(bpy.data.materials[name], slot, tile, tint)
    mug = bpy.data.materials['mug'].node_tree.nodes['Principled BSDF']
    mug.inputs['Roughness'].default_value = 0.12; mug.inputs['Coat Weight'].default_value = 0.6
    if (TEX / 'sky.hdr').exists():
        nt = sc.world.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(TEX / 'sky.hdr'))
        nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color'])
        nt.nodes['Background'].inputs[1].default_value = 0.8
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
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
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.render.use_motion_blur = False
    dress_real()


def dress_real():
    """Details that sell a real room: a hollow glazed mug, skirting boards, a framed print, a wall shade."""
    # the mug: an open, thick-walled ceramic cup in place of the solid cylinder (same spot, same handle)
    old = bpy.data.objects['mug']
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.04, depth=0.095, location=old.location, end_fill_type='NOTHING')
    cup = bpy.context.active_object; cup.name = 'mug_real'; cup.data.materials.append(old.data.materials[0])
    sol = cup.modifiers.new('wall', 'SOLIDIFY'); sol.thickness = 0.0045; sol.offset = -1
    bev = cup.modifiers.new('round', 'BEVEL'); bev.width = 0.0015; bev.segments = 3
    bpy.ops.object.shade_smooth()
    old.hide_render = True
    cyl('mug_base', (old.location.x, old.location.y, 0.003), 0.0385, 0.006, old.data.materials[0])
    glaze = bpy.data.materials['mug'].node_tree.nodes['Principled BSDF']
    glaze.inputs['Base Color'].default_value = (0.93, 0.9, 0.84, 1)        # off-white glazed ceramic
    glaze.inputs['Roughness'].default_value = 0.08; glaze.inputs['Coat Weight'].default_value = 1.0
    bpy.data.objects['coffee'].location.z = 0.082
    # skirting boards along the walls and a warm tint on the plaster
    trim = mat('skirting', (0.93, 0.92, 0.88), 0.4)
    box('skirt_back', (-2.565, 0, FLOOR + 0.05), (0.02, 6, 0.1), trim)
    box('skirt_l', (-0.8, 2.265, FLOOR + 0.05), (4, 0.02, 0.1), trim)
    box('skirt_r', (-0.8, -2.265, FLOOR + 0.05), (4, 0.02, 0.1), trim)
    # a framed print on the back wall above the sofa
    box('frame', (-2.565, -1.3, FLOOR + 1.55), (0.03, 0.62, 0.46), mat('frame_m', (0.08, 0.07, 0.06), 0.5), 0.004)
    box('print', (-2.548, -1.3, FLOOR + 1.55), (0.004, 0.52, 0.36), mat('print_m', (0.75, 0.62, 0.45), 0.8))


if MODE == 'anim':
    sc.eevee.taa_render_samples = int(args[3]) if len(args) > 3 else 12
    sc.eevee.use_raytracing = False; sc.eevee.use_shadows = True
    sc.render.fps = FPS
    for name in SHOTS:
        n = film() if name == 'film' else clip(name); sc.frame_start, sc.frame_end = 0, n
        for o in (robot, head, *pupils):
            if o.animation_data and o.animation_data.action and hasattr(o.animation_data.action, 'fcurves'):
                for fc in o.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
        sc.render.filepath = str(OUT / name / '####')
        sc.render.use_overwrite = False; sc.render.use_placeholder = True   # rerun to resume a stopped render
        bpy.ops.render.render(animation=True)


if MODE == 'realanim':   # the whole film with the real look: python keys.py -- OUT realanim film [SAMPLES]
    n = film(); go_real(int(args[3]) if len(args) > 3 else 128)
    sc.frame_start, sc.frame_end = 0, n; sc.render.fps = FPS
    redo = os.environ.get('REDO_FRAMES', '')   # e.g. 291-383,122-198: re-render only these frames, overwriting
    if redo:
        for part in redo.split(','):
            a, _, b = part.partition('-')
            for f in range(int(a), int(b or a) + 1):
                sc.frame_set(f); sc.render.filepath = str(OUT / 'film_real' / f'{f:04d}.png')
                bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = str(OUT / 'film_real' / '####')
        sc.render.use_overwrite = False; sc.render.use_placeholder = True   # rerun to resume a stopped render
        bpy.ops.render.render(animation=True)

if MODE == 'real':
    film(); go_real(int(args[3]) if len(args) > 3 else 256)
    for f in (int(x) for x in SHOTS):
        sc.frame_set(f); sc.render.filepath = str(OUT / f'real_{f:04d}.png'); bpy.ops.render.render(write_still=True)
