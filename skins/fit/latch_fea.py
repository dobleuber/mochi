"""FEA of one latch_wall tongue (src/coupons.py, LATCH): the force to press its tooth in by d, and the peak strain.

    python3 skins/fit/latch_fea.py YC D      e.g. 23.3 0.6 for the middle tongue (pip: tetgen scikit-fem pyamg manifold3d)

P2 tets, PLA E = 3500 MPa, nu = 0.36; the wall is held past the tongue root and beside the slits, 1 N is spread over
the tooth top and the result scaled to d. Results (16 Dec): 8.4 / 13.2 / 18.4 N, peak strain 1.0 / 1.2 / 1.7 %.
"""
import pathlib, sys, numpy as np, trimesh, tetgen, manifold3d as mf
from skfem import *
from skfem.models.elasticity import linear_elasticity, lame_parameters
import pyamg
yc=float(sys.argv[1]); d=float(sys.argv[2])
w=trimesh.load('str(pathlib.Path(__file__).resolve().parents[2] / 'stl' / 'test' / 'latch_wall.stl')')
W=mf.Manifold(mf.Mesh(w.vertices.astype(np.float32),w.faces.astype(np.uint32)))
W=W^mf.Manifold.cube([30,14,4]).translate([0,yc-7,0])
o=W.to_mesh(); t=trimesh.Trimesh(o.vert_properties[:,:3],o.tri_verts)
nodes,el=tetgen.TetGen(t.vertices,t.faces).tetrahedralize(switches='pq1.5a0.3Q')[:2]
m=MeshTet(nodes.T.astype(float),el.T.astype(np.int64)); print('tets',m.t.shape[1])
ib=Basis(m,ElementVector(ElementTetP2()))
K=asm(linear_elasticity(*lame_parameters(3500.0,0.36)),ib)
X=ib.doflocs; comp=np.arange(K.shape[0])%3
fixed=np.where((X[0]>23)|(np.abs(X[1]-yc)>5.0))[0]
top=2.3+d
P=np.where((X[2]>top-0.02)&(np.abs(X[1]-yc)<3.1))[0]
Pz=P[comp[P]==2]
rhs=np.zeros(K.shape[0]); rhs[Pz]=-1.0/len(Pz)          # 1 N total, spread over the tooth top
D=np.unique(fixed); I=np.setdiff1d(np.arange(K.shape[0]),D)
A=K[I][:,I].tocsr(); u=np.zeros(K.shape[0]); u[I]=pyamg.smoothed_aggregation_solver(A).solve(rhs[I],tol=1e-10,accel='cg',maxiter=800)
dz=-u[Pz].mean(); F=d/dz; u*=F
print('tooth top z %.2f: %.4f mm per N -> push %.2f mm takes %.1f N'%(top,dz,d,F))
uh=ib.interpolate(u); g=uh.grad; eps=0.5*(g+np.transpose(g,(1,0,2,3)))
ev=np.linalg.eigvalsh(np.transpose(eps,(2,3,0,1))).max(-1)
print('strain max %.2f %%, 99.5th pct %.2f %%'%(100*ev.max(),100*np.percentile(ev,99.5)))
