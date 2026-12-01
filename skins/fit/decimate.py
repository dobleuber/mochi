import bpy, sys
src, out, ratio = sys.argv[1], sys.argv[2], float(sys.argv[3])
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False, use_scripts=False)
o = bpy.data.objects[0]
m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.stl_export(filepath=out, export_selected_objects=True, apply_modifiers=True)
