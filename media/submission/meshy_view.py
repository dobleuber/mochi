"""A Meshy output as it came out: the GLB alone on a plain grey backdrop, Meshy-viewer style, no robot.
blender -b --python media/submission/meshy_view.py -- MODEL.glb OUT.png [YAW_DEG]   (1920x1080, Cycles)"""
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = A[0], A[1]; YAW = math.radians(float(A[2]) if len(A) > 2 else 30)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
c = (lo + hi) / 2; r = (hi - lo).length / 2
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.63, 0.65, 1)
wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for loc, e in (((3, -2, 4), 4.0), ((-3, 3, 2), 1.5)):
    s = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); s.data.energy = e; sc.collection.objects.link(s)
    s.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50; d = r / math.tan(math.radians(11.5)) * 0.95   # fit the model's height in a 50 mm 16:9 frame
cam.location = c + Vector((math.cos(YAW) * d * 0.95, math.sin(YAW) * d * 0.95, d * 0.3))
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.look = 'AgX - Base Contrast'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
