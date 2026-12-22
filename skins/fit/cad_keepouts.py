"""Export the CAD keep-out volumes a skin is cut by (robot frame, head level, mm)."""
import sys, math, numpy as np, build123d as bd
sys.path.insert(0, '/home/user/mochi/src')
import params as p, parts as P
OUT = sys.argv[1]
def ex(part, name): bd.export_stl(part, f'{OUT}/{name}.stl', tolerance=0.05, angular_tolerance=0.1); print(name, round(part.volume, 1))
ONLY = sys.argv[2:]            # e.g. 'head_cuts' to rebuild just that
WANT = lambda n: not ONLY or n in ONLY
if WANT('head_out_03'): ex(P.HEAD_OUT(0.3), 'head_out_03')
if WANT('head_out_5'): ex(P.HEAD_OUT(5.0), 'head_out_5')
if WANT('head_slots'): ex(P.neck_sweep_in_head(1.2) + P.link_sweep_in_head() + P.horn_sweep(), 'head_slots')
cuts = bd.Part()
for s in (1, -1):
    cuts += P.xcyl(0, 90, s * p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D)                 # eye windows
    cuts += P.ycyl(p.PIVOT_X, *sorted((s * 57, s * 64)), p.PIVOT_Z, 9)            # tilt screw heads
cuts += P.xcyl(0, 90, 0, p.CAM_Z, 9)                                              # camera hole
# camera field of view: 66 x 41 deg (a Camera Module 3) plus 3 deg, from its lens front; it also clears the narrower
# 54 x 41 deg of the v1 camera Mochi carries, whose lens stands 2.3 mm further back
LENS_X, fx = 37.7, 60.0
cone = bd.loft([bd.Plane.YZ.offset(LENS_X) * bd.Pos(0, p.CAM_Z) * bd.Ellipse(4.5, 4.5),
                bd.Plane.YZ.offset(LENS_X + fx) * bd.Pos(0, p.CAM_Z) * bd.Ellipse(4.5 + fx * math.tan(math.radians(36)), 4.5 + fx * math.tan(math.radians(23.5)))])
cuts += cone
cuts += P.xcyl(-90, -20, 0, p.SPEAKER_Z, 30)                                       # speaker grille
cuts += P.head_cable_hole(0.5)                                                    # cables from the neck
cuts += P.ycyl(p.PI_BOARD_X - 8, 40, 80, p.PI_Z0 + p.PI_W - 9, 10)                # mic
if WANT('head_cuts'): ex(cuts, 'head_cuts')
if WANT('base_out_03'): ex(P.BASE_OUT(0.3), 'base_out_03')
if WANT('base_out_5'): ex(P.BASE_OUT(5.0), 'base_out_5')
if WANT('wells'): ex(P.wells(1.0), 'wells')
# opening over the neck saddle, up through the link and horn space
if WANT('body_neck'): ex(bd.Pos(8, 0, 40) * bd.extrude(bd.Ellipse(29.5, 35.5), amount=100) + P.neck(1.0), 'body_neck')
print('eye', p.EYE_Y, p.EYE_Z, p.EYE_WINDOW_D, 'cam', p.CAM_Z, 'pivot', p.PIVOT_X, p.PIVOT_Z, 'tilt', p.TILT_DOWN, p.TILT_UP)
