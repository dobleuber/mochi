import bpy, sys
W, OUT, RATIO = sys.argv[1], sys.argv[2], float(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ['mascara','gorro','nuca','pecho','espalda']:
    bpy.ops.wm.stl_import(filepath=f'{W}/{n}.stl')
    o = bpy.context.selected_objects[0]; o.name = n
    m = o.modifiers.new('d','DECIMATE'); m.ratio = RATIO
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.shade_smooth()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.join()
o = bpy.context.active_object; o.name = 'panda_skin'; o.scale = (0.001,)*3
bpy.ops.object.transform_apply(scale=True)
print('FACES', sum(len(p.vertices)-2 for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True)
