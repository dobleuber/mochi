"""Screw test coupons (stl/test/tornillo_*): patches of the real skeleton and the real panda pieces around one head
screw (mask, x 15) and one floor screw (chest, x 49), cut out after skins/fit/screws.py.

    python3 skins/fit/screws.py <imprimir> /tmp/sk/out panda   # panda pieces with the screw features
    # skeleton parts from src (head_back, base_tub) exported to /tmp/sk/, then:
    python3 skins/fit/screw_test.py
"""
import json, sys, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0,'/home/user/mochi/skins/fit'); sys.path.insert(0,'/home/user/mochi/src')
from screws import rigid, to_mf, from_mf
import params as p, parts as P
place=json.load(open('/home/user/mochi/skins/fit/print_placement.json'))
def piece(n):
    m=trimesh.load(f'/tmp/sk/out/skin_panda/panda_{n}.stl'); m.apply_transform(rigid(place['panda/'+n])); return to_mf(m)
def rot_to_z(v):   # rotation taking unit v to +z
    v=v/np.linalg.norm(v); z=np.array([0,0,1.0]); c=np.cross(v,z); s=np.linalg.norm(c); d=v@z
    if s<1e-9: return np.eye(3)
    k=c/s; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+K*s+K@K*(1-d)
out={}
# head: patch around the mask screw at (15, 42)
q,n=P.underside_point(p.HEAD,15.0,42.0)
R=rot_to_z(-n)            # screw axis (inwards) -> +z: boss up, skin under it
T=np.eye(4); T[:3,:3]=R; T[:3,3]=-R@q
ball=mf.Manifold.sphere(14,96).translate(list(q))
head=to_mf(trimesh.load('/tmp/sk/head_back.stl'))^ball
mask=piece('mascara')^mf.Manifold.sphere(14,96).translate(list(q))
for name,M in (('tornillo_cabeza_esqueleto',head),('tornillo_cabeza_mascara',mask)):
    m=from_mf(M); m.apply_transform(T)
    comps=[c for c in m.split(only_watertight=False)]; m=max(comps,key=lambda c:c.volume)
    out[name]=m
# floor: patch around the chest screw at (49, 7)
box=mf.Manifold.cube([24,16,12]).translate([38,-1,7.5])
tub=to_mf(trimesh.load('/tmp/sk/base_tub.stl'))^mf.Manifold.cube([24,16,12]).translate([38,-1,6])
chest=piece('pecho')^box
for name,M in (('tornillo_piso_esqueleto',tub),('tornillo_piso_pecho',chest)):
    m=from_mf(M); comps=m.split(only_watertight=False); m=max(comps,key=lambda c:c.volume); out[name]=m
for k,m in out.items():
    m.apply_translation([-m.bounds[0][0],-m.bounds[0][1],-m.bounds[0][2]])
    m.export(f'/home/user/mochi/stl/test/{k}.stl'); print(k, m.is_watertight, m.body_count, m.extents.round(1), round(m.volume/1000,2))
