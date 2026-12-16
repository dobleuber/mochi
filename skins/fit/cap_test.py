"""Ears-cap tongue test (stl/test/gorro_ranura_*): patches of head_back, the panda cap and nape around the rear
tongue (x -15), after skins/fit/screws.py has written the panda pieces to /tmp/sk/out. Checks that the cap drops
in, the nape slides on over the lip, and the cap is then locked."""
import json, sys, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0,'/home/user/mochi/skins/fit'); from screws import rigid, to_mf, from_mf
place=json.load(open('/home/user/mochi/skins/fit/print_placement.json'))
def piece(n):
    m=trimesh.load(f'/tmp/sk/out/skin_panda/panda_{n}.stl'); m.apply_transform(rigid(place['panda/'+n])); return to_mf(m)
B=mf.Manifold.cube([22,20,34]).translate([-26,44,104])
sk=to_mf(trimesh.load('/home/user/mochi/stl/head_back.stl'))^B
cap=piece('gorro')^B; nape=piece('nuca')^B
def big(M):
    m=from_mf(M); return to_mf(max(m.split(only_watertight=False),key=lambda c:c.volume))
sk,cap,nape=big(sk),big(cap),big(nape)
print('cap coming down (cap +z k vs skeleton):',[(k,round((cap.translate([0,0,k])^sk).volume(),2)) for k in (0,1,3,6,12,20,40)])
print('nape sliding on (nape -x k vs skel, vs cap):',[(k,round((nape.translate([-k,0,0])^sk).volume(),2),round((nape.translate([-k,0,0])^cap).volume(),2)) for k in (0,1,3,6,12,25)])
print('cap lift with nape on:',[(k,round((cap.translate([0,0,k])^nape).volume(),2)) for k in (0,0.3,0.6,1,2)])
print('seated cap vs nape (from the Meshy fit):',round((cap^nape).volume(),2))
out={'gorro_ranura_esqueleto':sk,'gorro_ranura_gorro':cap,'gorro_ranura_nuca':nape}
for k,M in out.items():
    m=from_mf(M); print(k,m.is_watertight,m.body_count,m.extents.round(1)); m.export(f'/home/user/mochi/stl/test/{k}.stl')
