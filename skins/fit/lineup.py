"""All textured skins in a row, one Cycles render: blender -b --python lineup.py -- OUT.png NAME..."""
import bpy, sys, math, pathlib, mathutils
A = sys.argv[sys.argv.index('--') + 1:]; OUT, NAMES = A[0], A[1:]
ROOT = pathlib.Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
STEP = 0.16
for i, n in enumerate(NAMES):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'skins' / 'textured' / f'{n}.glb'))
    for o in set(bpy.data.objects) - before:
        if o.parent is None: o.location.y += (i - (len(NAMES) - 1) / 2) * STEP
c = mathutils.Vector((0, 0, 0.11)); w = STEP * len(NAMES)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = c + mathutils.Vector((w * 1.6, -w * 0.15, w * 0.35)); cam.data.lens = 50
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 3.5; sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(40), 0, math.radians(60))
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.93, 0.95, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.device = 'GPU'
sc.render.resolution_x, sc.render.resolution_y = 2400, 900; sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
