import sys, numpy as np, trimesh, manifold3d as mf
SP = sys.argv[1]
def M(p):
    t = trimesh.load(p); return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
head = M(f'{SP}/bat/head_skin.stl'); body = M(f'{SP}/bat/body_skin.stl')
wings = M(f'{SP}/bat/wing_izq.stl') + M(f'{SP}/bat/wing_der.stl')
fixed = {'base': M(f'{SP}/skin/ko/base_out.stl'), 'neck': M(f'{SP}/skin/ko/neck.stl'), 'body skin': body, 'wings': wings}
piv = np.array([0, 0, 116.0])
for t in (-8, 0, 12, 24, 35):
    h = head.translate(-piv).rotate([0, -t, 0]).translate(piv)
    print('head', t, {k: round((h ^ v).volume(), 2) for k, v in fixed.items()})
print('body skin vs base', round((body ^ fixed['base']).volume(), 2), 'vs neck', round((body ^ fixed['neck']).volume(), 2))
print('wings vs base', round((wings ^ fixed['base']).volume(), 2), 'vs neck', round((wings ^ fixed['neck']).volume(), 2), 'vs body skin (pins in holes)', round((wings ^ body).volume(), 2))
