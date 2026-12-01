import bpy, sys
src, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False, use_scripts=False)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.stl_export(filepath=out, export_selected_objects=True, apply_modifiers=True, ascii_format=False)
