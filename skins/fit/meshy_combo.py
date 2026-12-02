"""Put Meshy's normalized retexture output back in the robot frame (m, Z up) and keep the head from one
result and the body from another. Usage: blender -b --python combo.py -- SRC.glb HEAD.glb BODY.glb OUT.glb"""
import bpy, bmesh, sys, mathutils
SRC, HEAD, BODY, OUT = sys.argv[sys.argv.index('--')+1:][:4]
ZS = 0.0665  # head skin starts at z 69 mm, body skin ends at 64 mm
bpy.ops.wm.read_factory_settings(use_empty=True)
def bounds(objs):
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    return [mathutils.Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max)]
def imp(path, tag):
    before = set(bpy.data.objects); bi = set(bpy.data.images); bm_ = set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=path)
    for d in (set(bpy.data.images) - bi) | (set(bpy.data.materials) - bm_): d.name = tag + '_' + d.name
    return [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
src = imp(SRC, 'src'); lo, hi = bounds(src); c, ext = (lo + hi) / 2, max(hi - lo)
for o in src: bpy.data.objects.remove(o)
def load(path, keep_head, name):
    for o in imp(path, name):
        o.name = name
        l, h = bounds([o]); s = ext / max(h - l)   # Meshy centres the model and scales it to 2 units
        o.data.transform(o.matrix_world); o.matrix_world = mathutils.Matrix.Identity(4)
        o.data.transform(mathutils.Matrix.Translation(c) @ mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-(l + h) / 2))
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().z > ZS) != keep_head], context='FACES')
        bm.to_mesh(o.data); bm.free()
load(HEAD, True, 'panda_head'); load(BODY, False, 'panda_body')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
