"""Break-away supports modelled as geometry, and a 3MF for Bambu Studio that carries them with the slicer's own turned off.

    python3 src/supports.py OUT.3mf part.stl [part.stl:onpart ...]     (STLs already in print orientation)

Thin walls (0.5 mm, one line) every 6 mm under the overhangs, tied across, on a thin foot, ending one layer (0.2 mm)
below the part and 0.8 mm away from its sides (0.4 mm where a slope closes in). A wall follows the free edge of every overhang, so that the
span back to the part prints as a bridge, and a post holds each tip that starts in mid-air. In from the edge, flat undersides are held only in the
middle: the 2.5 mm next to the part's own walls, and spans up to 8 mm, print as bridges. Nothing starts on the part, so magnet pockets and screw holes stay clear;
`:onpart` allows it (head_face needs one, in the camera's window). Good for low overhangs (under ~20 mm). It leaves
places unsupported on tall parts such as head_back: use the slicer's tree supports there. Reports what is left bare.
"""
import sys, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np, trimesh, manifold3d as mf
from scipy import ndimage as nd
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
from shapely.affinity import translate
from shapely.geometry.polygon import orient
from PIL import Image,ImageDraw
LH=.2;PX=.2
def layers(m,bb=None,polys=None):
    m=m.copy(); bb=m.bounds.copy() if bb is None else bb; lo=bb[0].copy(); m.apply_translation(-lo); X,Y,Z=bb[1]-bb[0]
    pad=20; W,H=int(X/PX)+2*pad,int(Y/PX)+2*pad; n=int(round(Z/LH)); V=np.zeros((n,W,H),bool)
    zs=(np.arange(n)+.5)*LH
    for k,s in enumerate(m.section_multiplane([0,0,0],[0,0,1],zs)):
        if s is None: continue
        T=s.metadata['to_3D'] if 'to_3D' in s.metadata else np.eye(4)
        if polys is not None: polys[k]=translate(unary_union([q.buffer(0) for q in s.polygons_full]),T[0,3]+pad*PX,T[1,3]+pad*PX)
        im=Image.new('1',(H,W)); d=ImageDraw.Draw(im)
        for p in s.polygons_full:
            f=lambda c:[tuple((np.array([y+T[1,3],x+T[0,3]])/PX+pad)) for x,y in np.array(c.coords)]
            d.polygon(f(p.exterior),fill=1)
        for p in s.polygons_full:
            for i in p.interiors: d.polygon(f(i),fill=0)
            
        for p in s.polygons_full:      # islands inside holes
            for q in s.polygons_full:
                if q is not p and any(Polygon(i).contains(q) for i in p.interiors): d.polygon(f(q.exterior),fill=1); [d.polygon(f(i),fill=0) for i in q.interiors]
        V[k]=np.array(im)
    return V,lo,pad
def disk(r): r=int(round(r/PX)); y,x=np.ogrid[-r:r+1,-r:r+1]; return x*x+y*y<=r*r+.5
def bridge(o,below,L):
    """cells of o spanned in x or y between solid cells of the layer below, no more than L apart"""
    out=np.zeros_like(o)
    for ax in(0,1):
        b=np.moveaxis(below,ax,0); n=len(b); idx=np.arange(n)[:,None]
        last=np.maximum.accumulate(np.where(b,idx,-10**6),0); nxt=np.minimum.accumulate(np.where(b,idx,10**6)[::-1],0)[::-1]
        out|=np.moveaxis((nxt-last)*PX<=L,0,ax)
    return o&out
def flat_middle(o,below,edge):
    """Wide flat undersides: leave out the strip next to the part's walls, which hold it; narrow ones stay whole."""
    if not edge: return o
    mid=o&~nd.binary_dilation(below,disk(edge)); l,c=nd.label(o,np.ones((3,3)))
    for q in range(1,c+1):
        if (mid&(l==q)).sum()*PX*PX>1.: o=o&((l!=q)|mid)
    return o
def overhangs(V,angle=32,maxbridge=8,edge=2.5):
    """angle: steepest slope from the bed that still needs support"""
    k0=3; r=k0*LH/np.tan(np.radians(angle)); D=disk(r); O=np.zeros_like(V)
    for k in range(1,len(V)):
        b=V[max(0,k-k0)] if k>=k0 else V[0]
        o=V[k]&~nd.binary_dilation(V[k-1],disk(LH/np.tan(np.radians(angle))+.1)) if k<k0 else V[k]&~nd.binary_dilation(b,D)
        # only the underside: nothing solid right below
        o&=~V[k-1]
        o&=~bridge(o,V[k-1],maxbridge); O[k]=flat_middle(nd.binary_opening(o,disk(.2)),V[k-1],edge) if o.any() else o
    return O
def starts(V,O,settle=5):
    """Tips that begin in mid-air and hang on their own for more than `settle` layers: they need a post from their very
    first layer, however small. Marked in O; returns [(layer, centre)]."""
    out=[]; n=len(V)
    for k in range(1,n):
        l,c=nd.label(V[k]&~nd.binary_dilation(V[k-1],disk(.21)),np.ones((3,3)))
        for q in range(1,c+1):
            e=l==q
            if (nd.binary_propagation(e,mask=V[k])&V[k-1]).any(): continue
            hi=nd.binary_propagation(e&V[min(n-1,k+settle)],mask=V[min(n-1,k+settle)])
            if not hi.any() or (hi&V[k-1]).any(): continue
            O[k]|=nd.binary_dilation(e,disk(.6)); out.append((k,nd.center_of_mass(e)))
    return out
def free_edges(V,O0,reach=1.2):
    """Per layer, the outline cells of a cantilever's far end: more than `reach` out from what holds the layer, and
    where the part does not go on outwards in the next layers (a slope does)."""
    F=np.zeros_like(V); n=len(V); D1=disk(.3)
    for k in range(1,n):
        if not O0[k].any(): continue
        far=O0[k]&~nd.binary_dilation(V[k-1],disk(reach))
        if not far.any(): continue
        out_k=~V[k]&nd.binary_dilation(V[k],disk(.3))          # just outside this layer
        up=nd.binary_erosion(V[min(n-1,k+2)],disk(.6))|nd.binary_erosion(V[min(n-1,k+4)],disk(1.2))
        rim=far&nd.binary_dilation(out_k,D1)&~nd.binary_dilation(V[k-1],disk(.6))&~up
        F[k]=rim
    return F
def cells(M):
    """Boolean cells to a shapely polygon."""
    bs=[]
    for i in np.flatnonzero(M.any(1)):
        d=np.flatnonzero(np.diff(np.r_[0,M[i].astype(int),0]))
        bs+=[box(i*PX-PX/2-.005,a*PX-PX/2-.005,i*PX+PX/2+.005,b*PX-PX/2+.005) for a,b in zip(d[::2],d[1::2])]
    return unary_union(bs)
def prism(g,z0,z1,minarea=.15):
    out=[]
    for q in getattr(g,'geoms',[g]):
        if q.geom_type!='Polygon' or q.area<minarea: continue
        q=orient(q.simplify(.03)); out.append(mf.CrossSection([np.array(q.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in q.interiors]).extrude(z1-z0).translate([0,0,z0]))
    return out
def edge_walls(V,F,polys,near,gap,T):
    """A wall under each free edge, following it, down to the bed or the part."""
    out=[]; n=len(V)
    for k in range(1+gap,n):
        if not F[k].any() or polys[k] is None: continue
        l,c=nd.label(F[k],np.ones((3,3)))
        for q in range(1,c+1):
            e=l==q; box_=nd.find_objects(e.astype(int))[0]
            if max((b.stop-b.start) for b in box_)*PX<1.: continue
            if k+1<n and False: continue
            strip=polys[k].buffer(.1).difference(polys[k].buffer(.1-T)).intersection(cells(nd.binary_dilation(e,disk(.4))))
            if strip.area<.3: continue
            sel=nd.binary_dilation(e,disk(1.)); top=k-gap; j=top-1; run=None
            while j>=0:                                        # equal layers go into one prism
                ok=sel&~near[j]&~V[j]&(~V[j-1] if j else True)
                if not ok[e].any(): break
                sel&=ok
                if run is None or (sel!=run[0]).any():
                    if run is not None: out+=prism(strip.intersection(cells(run[0])),(j+1)*LH,run[1]*LH+.001)
                    run=(sel.copy(),j+1)
                j-=1
            if run is not None and run[1]-(j+1)>=2: out+=prism(strip.intersection(cells(run[0])),(j+1)*LH,run[1]*LH+.001)
    return out
def build(m,S=6.0,T=.5,tie=12.,gap=1,side=.8,slope=.4,grow=.8,foot_w=1.2,onpart=False,**kw):
    polys=[None]*int(round(np.ptp(m.bounds[:,2])/LH)); V,lo,pad=layers(m,polys=polys); O=overhangs(V,**kw); n,W,H=V.shape
    tips=starts(V,O)
    build.F=F=free_edges(V,overhangs(V,edge=0,**kw))
    # clear of the part's upright walls by `side`; under a slope, by `slope` (more would leave it unsupported)
    near=np.stack([nd.binary_dilation(V[k],disk(slope))|nd.binary_dilation(V[k]&V[max(0,k-4)],disk(side)) for k in range(n)])
    U=np.zeros_like(V); act=np.zeros((W,H),bool)
    for k in range(n-1,-1,-1):
        if k+1+gap<n and O[k+1+gap].any(): act|=nd.binary_dilation(O[k+1+gap],disk(grow))
        act&=~near[k]
        act&=~V[min(n-1,k+1)] ; act&=~V[max(0,k-1)] if k else True
        U[k]=act
    foot=U.any(0); lab,c=nd.label(nd.binary_dilation(foot,disk(.6))); walls=[]
    def wall(ax,pos,mask):
        i=int(round(pos/PX)); P=(U[:,i,:]&mask[i,:]) if ax==0 else (U[:,:,i]&mask[:,i]); bs=[]
        for j in range(P.shape[1]):
            col=np.flatnonzero(np.diff(np.r_[0,P[:,j].astype(int),0]))
            for a,b in zip(col[::2],col[1::2]):
                if b-a>=2: bs.append(box(j*PX-PX/2-.01,a*LH,j*PX+PX/2+.01,b*LH))
        if not bs: return
        g=unary_union(bs)
        for p in getattr(g,'geoms',[g]):
            if p.bounds[2]-p.bounds[0]<1.6: continue
            p=orient(p)
            cs=mf.CrossSection([np.array(p.exterior.coords)[:-1]]+[np.array(q.coords)[:-1] for q in p.interiors])
            e=cs.extrude(T).translate([0,0,-T/2])      # (s,z,t)
            M=np.array([[0,0,1,pos],[1,0,0,0],[0,1,0,0]]) if ax==0 else np.array([[1,0,0,0],[0,0,1,pos],[0,1,0,0]],float)
            e=e.transform(M.astype(float))
            walls.append(e)
    info=[]; isl=[]
    for k in range(1,n):
        l,c2=nd.label(V[k])
        for q in range(1,c2+1):
            if (l==q).sum()*PX*PX>=.8 and not (V[k-1]&(l==q)).any(): isl.append((k,nd.center_of_mass(l==q)))
    isl+=tips; build.tips=tips
    for q in range(1,c+1):
        mk=lab==q; ii,jj=np.nonzero(mk&foot); 
        if len(ii)*PX*PX<3.0 and not any(mk[int(ce[0]),int(ce[1])] for _,ce in tips): continue
        ex=[(ii.min()*PX,ii.max()*PX),(jj.min()*PX,jj.max()*PX)]
        ax=0 if ex[0][1]-ex[0][0]>=ex[1][1]-ex[1][0] else 1       # walls across the long side
        h=U[:,mk].any(1).sum()*LH
        for a,s,one in((ax,S,3.),(1-ax,tie,tie)):
            A,B=ex[a][0]+T/2,ex[a][1]-T/2
            for p in ([(A+B)/2] if B-A<=one else np.linspace(A,B,int(np.ceil((B-A)/s))+1)): wall(a,p,mk)
        for k,ce in isl:
            i,j=int(ce[0]),int(ce[1])
            if mk[max(0,i-3):i+4,max(0,j-3):j+4].any():
                loc=np.zeros_like(mk); q2=int(3/PX); loc[max(0,i-q2):i+q2+1,max(0,j-q2):j+q2+1]=True
                wall(0,ce[0]*PX,mk&loc); wall(1,ce[1]*PX,mk&loc)
        info.append((round(len(ii)*PX*PX,1),round(h,1)))
    walls+=edge_walls(V,F,polys,near,gap,T)
    # a thin foot, so the walls hold to the bed
    if walls and foot_w:
        W0=mf.Manifold.batch_boolean(walls,mf.OpType.Add); cs=W0.slice(.05).offset(foot_w,mf.JoinType.Round,2.,16)
        F=(U[0]|~nd.binary_dilation(V[:2].any(0),disk(side)))
        keep=[mf.CrossSection([[(i*PX-PX/2,a*PX-PX/2),(i*PX+PX/2,a*PX-PX/2),(i*PX+PX/2,b*PX-PX/2),(i*PX-PX/2,b*PX-PX/2)]]) for i in range(W) for d in [np.flatnonzero(np.diff(np.r_[0,F[i].astype(int),0]))] for a,b in zip(d[::2],d[1::2])]
        fo=(cs^mf.CrossSection.batch_boolean(keep,mf.OpType.Add)).extrude(LH); walls=[W0,fo]
    s=mf.Manifold.batch_boolean(walls,mf.OpType.Add) if walls else None
    build.isl=isl
    if s is not None:      # nothing that starts on the part: it would sit in pockets and holes
        ps=[]
        for c in s.decompose():
            z=c.bounding_box()[2]
            if z<.05: ps+=[c]*(c.volume()>.8)
            elif onpart and c.volume()>.8: ps+=[c,c.slice(z+.02).extrude(LH+.05).translate([0,0,z-LH-.02])]
        s=mf.Manifold.batch_boolean(ps,mf.OpType.Add)
        s=s.translate((lo-np.array([pad*PX,pad*PX,0])).tolist())
    return s,O,V,info,lo,pad

TYPES='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/><Default Extension="xml" ContentType="application/xml"/></Types>'
RELS='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="model" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
def make(out,items):      # items: (name, part mesh, support mesh)
    objs=[];build=[];cfg=[];i=1; ms=[]
    for nm,a,b in items:
        m,t=a,b; bb=[g.bounds for g in (a,b) if g is not None]; lo,hi=np.min([q[0] for q in bb],0),np.max([q[1] for q in bb],0); ms.append((nm,m,t,lo,hi))
    gap=14; w=[h[0]-l[0] for *_,l,h in ms]; cols=min(len(ms),3 if len(ms)>4 else 2)
    cw=max(w)+gap; ch=max(h[1]-l[1] for *_,l,h in ms)+gap; rows=-(-len(ms)//cols)
    for n,(nm,m,t,lo,hi) in enumerate(ms):
        ids=[]
        for q,g in ((nm,m),('Supports (break off)',t)):
            if g is None: continue
            v=g.vertices-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]
            objs.append(f'<object id="{i}" type="model" name="{escape(q)}"><mesh><vertices>'+''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>'%tuple(p) for p in v)+'</vertices><triangles>'+''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(f) for f in g.faces)+'</triangles></mesh></object>'); ids.append(i); i+=1
        objs.append(f'<object id="{i}" type="model" name="{escape(nm)}"><components>'+''.join(f'<component objectid="{k}"/>' for k in ids)+'</components></object>')
        x=128+(n%cols-(cols-1)/2)*cw; y=128+(n//cols-(rows-1)/2)*ch
        build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.3f} {y:.3f} 0" printable="1"/>')
        md=lambda d:''.join(f'<metadata key="{k}" value="{escape(str(v))}"/>' for k,v in d.items())
        cfg.append(f'<object id="{i}">'+md(dict(name=nm,extruder=1,enable_support=0,wall_loops=3,wall_generator='arachne',layer_height=0.2,brim_type='outer_only',brim_width=5))+
          f'<part id="{ids[0]}" subtype="normal_part">'+md(dict(name=nm))+'</part>'+(f'<part id="{ids[1]}" subtype="normal_part">'+md(dict(name='Supports (break off)',wall_loops=1,sparse_infill_density='0%',top_shell_layers=0,bottom_shell_layers=1))+'</part>' if len(ids)>1 else '')+'</object>'); i+=1
    model='<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'+''.join(objs)+'</resources><build>'+''.join(build)+'</build></model>'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',TYPES); z.writestr('_rels/.rels',RELS)
        z.writestr('3D/3dmodel.model',model); z.writestr('Metadata/model_settings.config','<?xml version="1.0" encoding="UTF-8"?><config>'+''.join(cfg)+'</config>')

def main():
    out, items = sys.argv[1], []
    for a in sys.argv[2:]:
        f, _, flag = a.partition(":"); name = Path(f).stem; m = trimesh.load(f)
        s, O, V, info, lo, pad = build(m, onpart=flag == "onpart")
        kept = []
        if s is not None:
            s -= mf.Manifold(mf.Mesh(np.array(m.vertices, np.float32), np.array(m.faces, np.uint32)))
            kept = [c for c in s.decompose() if c.volume() > .5]
        if not kept:
            items.append((name, m, None)); print(name, "no supports"); continue
        s = mf.Manifold.batch_boolean(kept, mf.OpType.Add)
        q = s.to_mesh(); t = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts); items.append((name, m, t))
        A = layers(trimesh.util.concatenate([m, t]), m.bounds)[0] & ~V
        bare = [(round(float((nd.distance_transform_edt(~(A[k-2] | V[k-1])) * PX)[O[k]].max()), 1), round(k * LH, 1)) for k in range(2, len(V)) if O[k].any()]
        for k in range(4, len(V)):
            miss = build.F[k] & (nd.distance_transform_edt(~A[k-2]) * PX > 1)
            if miss.sum() * PX * PX > .3:
                print(name, "free edge left bare at z", round(k * LH, 1), "mm2", round(miss.sum() * PX * PX, 1))
        print(name, "supports", round(s.volume() * 1.24e-3, 2), "g; farthest from a wall (mm, at z):", sorted(bare, reverse=True)[:3])
    make(out, items)


if __name__ == "__main__":
    main()
