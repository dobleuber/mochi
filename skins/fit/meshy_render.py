"""Three Cycles renders of a textured skin GLB: OUT_0..2.png.  blender -b --python meshy_render.py -- SKIN.glb OUT"""
import bpy, sys, math, mathutils
GLB, OUT = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
pts=[o.matrix_world@mathutils.Vector(c) for o in objs for c in o.bound_box]
lo=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c=(lo+hi)/2; r=(hi-lo).length
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.device='CPU'
sc.render.resolution_x=sc.render.resolution_y=900
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.85,0.87,0.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
for i,(az,el) in enumerate([(35,20),(-60,25),(160,15)]):
    a,e=math.radians(az),math.radians(el)
    # Blender: glTF import gives Z-up; robot front is +X
    pos=c+mathutils.Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))*r*1.3
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.location=pos
    cam.rotation_euler=(c-pos).to_track_quat('-Z','Y').to_euler(); cam.data.lens=50; sc.camera=cam
    sun=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sun.data.energy=3; sc.collection.objects.link(sun); sun.rotation_euler=cam.rotation_euler
    sc.render.filepath=f'{OUT}_{i}.png'; bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(sun)
