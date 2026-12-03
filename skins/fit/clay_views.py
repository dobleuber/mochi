"""Clay screenshots of an untextured skin GLB: front, right, back, left (robot front is +X)."""
import bpy, sys, math, mathutils
GLB, OUT = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
objs = [o for o in sc.objects if o.type == 'MESH']
m = bpy.data.materials.new('clay'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.7, 0.7, 0.7, 1)
m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
for o in objs: o.data.materials.clear(); o.data.materials.append(m)
bpy.context.view_layer.update()
pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2; r = (hi - lo).length
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.render.resolution_x = sc.render.resolution_y = 1024
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
for name, az in (('front', 0), ('right', -90), ('back', 180), ('left', 90)):
    a, e = math.radians(az), math.radians(10)
    pos = c + mathutils.Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * r * 1.25
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.location = pos
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = (hi - lo).length * 0.85
    cam.rotation_euler = (c - pos).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
    sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 4; sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(45), 0, a + math.radians(30) + math.pi / 2)
    sc.render.filepath = f'{OUT}_{name}.png'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(sun)
