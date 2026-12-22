"""Mochi's dimensions, in mm unless stated. Frame: X forward, Y left, Z up, origin on the floor under the
middle of the robot (the axle). Bought-part sizes are catalogue values: measure the real parts before printing.

Body: concept B "Dango" (concepts/README.md). A round base holds the motors, battery and buck regulator;
a round head holds the Pi 4 + Crickit standing up, the eyes, the camera, the speaker and the tilt servo.
The head tilts on two neck arms about an axis through its centre of mass, driven by the servo through a
short link to a pin on the neck.
"""

# ------------------------------------------------------------------ shells (superellipsoids)
# |x/a|^E + |y/b|^E combined with |z/c|^E; c is ctop above the centre and cbot below it.
E = 2.5
BASE = dict(cx=2.0, cz=32.0, a=55.4, b=39.57, ctop=31.66, cbot=39.57)
FLOOR_Z = 8.0           # flat underside of the base: ground clearance
WALL = 2.5              # base wall and floor
SPLIT_Z = 40.0          # the base tub and dome part here; the battery goes in from above
LIP = 1.2               # registration lip of the tub into the dome

HEAD = dict(cx=0.0, cz=118.0, a=41.04, b=58.63, ctop=46.91, cbot=46.91)
HEAD_WALL = 2.0
HEAD_SPLIT_X = 23.0     # face (front) and back of the head part here
# Skin detents: small bumps on the head shell and the dome; each skin piece has dimples that click over
# them. (x, z) on the shell surface, one per side. Head: mask (forward), hood / nape (back), ears cap (up,
# bat). Dome: body cover chest and back. Each sits a few mm inside its piece's seam, so a piece only
# rides over its own bumps for a few mm while it slides on.
DETENTS_HEAD = [(4.0, 104.0), (-10.0, 104.0), (-8.0, 129.0)]
DETENTS_DOME = [(6.0, 47.0), (-6.0, 47.0)]
DETENT_R, DETENT_H = 1.6, 0.6     # bump sphere radius; height over the shell (the skin gap is 0.3)
DIMPLE_CLEAR = 0.15               # dimples in the skins: same sphere, this much bigger

# Skin screws (2026-12-16; the detents never clicked: a whole skin is far too stiff to spread over a bump, FEA):
# M2.5 countersunk (ISO 10642) x 6 mm, threaded straight into the plastic like the Pi posts. Each skin piece has a
# tab or pad with a countersunk hole, the skeleton a boss. All of them are underneath, out of sight.
# Head: (x, y) on the underside, both sides; the neck sweeps through everything nearer the middle.
# 15 = mask (front of the seam at x = -3), -24 = nape / hood (at x -9, y 42 its pad hit the neck arms from +2 deg up). Base: (x, y) on the floor's underside, the pad sits
# in a recess so the screw head is flush with the floor; 49 = chest piece (between the TCRT windows), -44 = back.
SKIN_SCREWS_HEAD = [(15.0, 42.0), (-24.0, 27.0)]
SKIN_SCREWS_BASE = [(49.0, 7.0), (-44.0, 12.0)]
SKIN_SCREW_TAP = 2.2              # drawn before HOLE_COMP, as the Pi posts (validated)
SKIN_SCREW_BOSS_D, SKIN_SCREW_BOSS_L = 6.5, 5.0
SKIN_TAB_T = 2.0                  # skin pad under the head, under the countersunk head (head height 1.5)
SKIN_BASE_TAB_T = 1.8             # skin tab under the floor, in a recess 0.2 deeper (the floor is 2.5)
SKIN_BASE_TAB_W, SKIN_BASE_TAB_IN = 10.0, 5.0   # tab width; how far it reaches past the screw, inwards
# Ears-cap tongues: the cap has no edge underneath, so it has four tongues that hang down at the sides into
# vertical slots in the head wall, under the mask's and the nape's edge (the cap seam is at z 121 there). The cap
# goes on first, then mask and nape cover the tongues and their screws hold everything. (x centre, z bottom);
# the cap seam is at z 121 behind x = 0 and climbs to 129 at x = 15.
CAP_TONGUES = [(12.0, 114.0), (-15.0, 112.0)]   # clear of the pivot boss (x 0 +- 6)
CAP_TONGUE_W, CAP_TONGUE_T = 8.0, 1.0
CAP_SLOT_SIDE, CAP_SLOT_IN = 0.3, 0.2   # slot clearance: each side along x; behind the tongue (towards the inside)
# A lip at each tongue's foot reaches out under the mask / nape, into a groove in its inner face that runs from
# the piece's edge (x = -3) past the tongue, so the piece slides on over the lip; then the cap cannot lift.
# The skins are only 1.3 to 1.8 mm thick there, too thin for the groove, so along the groove's path the skeleton
# has a CAP_RECESS deep recess and the mask / nape a rib of the same thickness on their inside (0.3 gap kept).
CAP_RECESS = 0.5
CAP_LIP_H, CAP_LIP_DEPTH = 2.0, 0.5     # lip height; how far it reaches into the skin's rib
# Groove over the lip: 0.5 above and below (0.2 was tight on the P1P, 0.6 loose, 0.5 right), 0.4 past the tip.
# It reaches 0.3 - 0.5 + 0.5 + 0.4 = 0.7 mm off the shell: at least 0.6 mm of skin stays over it.
CAP_GROOVE_BELOW, CAP_GROOVE_ABOVE, CAP_GROOVE_TIP = 0.5, 0.5, 0.4
# Recess / rib bands: x range of each band (rear tongue: nape, front tongue: mask), clear of the face split.
CAP_BANDS = [(-2.0, 22.0), (-36.0, -2.0)]
CAP_TONGUE_Y_OUT = 0.5            # tongue's outer face this far inside the head's widest section (at cz)

# Small round holes print about this much under their drawn diameter on the P1P (PLA): a 3.5 mm pin that was
# drawn into a 3.7 mm hole only fitted, snug, in one drawn 4.1 mm (stl/test/pin_holes, 2026-12-09).
# parts.hole(d) adds it to every screw, pin and shaft hole; windows and grilles keep their size.
HOLE_COMP = 0.4

# ------------------------------------------------------------------ wheels and drive
WHEEL_D = 40.0          # outside of the TPU tire
TIRE_T = 3.0
WHEEL_W = 8.0
AXLE_X, AXLE_Z = 0.0, WHEEL_D / 2
WHEEL_Y = 38.0          # wheel centre: 1 mm off the well wall inside, 1.4 mm off the skins' fenders outside
WELL_X = 24.0           # half length of a wheel well
WELL_Y = 30.5           # inner face of a well wall

# N20 gear motor (12 x 10 mm, 3 mm D shaft)
N20_W, N20_H = 12.0, 10.0
N20_GEAR_L = 9.0
N20_LEN = 26.0
N20_SHAFT_D, N20_SHAFT_L, N20_SHAFT_FLAT = 3.0, 10.0, 2.5
MOTOR_Y1 = WELL_Y           # gearbox face, against the well wall
CLAMP_T = 2.0               # motor clamp strap over the gearbox

# Two ball casters, front and back: the robot rocks a little between them.
CASTER_BALL_D = 9.5
CASTER_X = (26.0, -42.0)

# ------------------------------------------------------------------ inside the base
BATT_L, BATT_W, BATT_H = 77.0, 41.0, 21.0      # 2 x 18650 holder, on a shelf over the motors
SHELF_Z = 28.0                                 # top of the battery shelf, a separate part: the motors go in first
BATT_X = 2.0                                   # centred under the dome
SHELF_T = 2.0
SHELF_POSTS = [(30.0, 29.0), (-30.0, 29.0)]    # M2.5 x 6 countersunk down into posts on the base wall, both sides
BUCK_L, BUCK_W, BUCK_T = 52.0, 27.0, 15.0      # 5 V 5 A buck, flat on the floor ahead of the axle
BUCK_X0 = 11.4
TCRT_X = 44.0           # TCRT5000 windows in the floor, ahead of the front caster
TCRT_Y = 16.0
VL53_W, VL53_H = 13.0, 18.0
VL53_Z = 36.0           # VL53L0X window in the front of the base
TCRT_L, TCRT_W = 10.8, 6.4      # window for a 10.2 x 5.8 mm TCRT5000
# Dome to tub: four M3 x 6 countersunk screws dropped down bores from the top, seated just above the split.
DOME_POSTS = [(sx * 14.0, sy * 29.2) for sx in (1, -1) for sy in (1, -1)]
DOME_SEAT = 3.0                 # plastic between the split and the top of the screw head
M3_HEAD_D, M3_CLEAR, M3_TAP = 6.4, 3.4, 2.6
# Neck to dome: four M3 x 6 countersunk screws from inside the dome, up into the saddle.
NECK_SCREWS = [(24.0, 20.0), (24.0, -20.0), (-11.0, 22.0), (-11.0, -22.0)]
NECK_SCREW_GRIP = 2.8           # dome plastic under the neck screws' heads (measured at the outside surface)
CABLE_X, CABLE_Y, CABLE_D = -5.0, -9.0, 12.0   # cable hole through dome and saddle
HEAD_CABLE_X, HEAD_CABLE_Y = -11.0, -22.0      # and into the head, beside the servo (nape side: masks stay as they are)

# ------------------------------------------------------------------ head insides (world frame, head level)
PIVOT_X, PIVOT_Z = 0.0, 116.0     # tilt axis along Y: the head's centre of mass
TILT_UP, TILT_DOWN = 35.0, 8.0    # degrees
ARM_Y0, ARM_Y1 = 46.0, 50.0       # neck arms run inside the head in this slab of |y|
ARM_W = 10.0                      # arm width along X
NECK_TOP = 66.5                   # top of the neck saddle on the base dome
PIVOT_BOSS_D = 12.0

PI_L, PI_W, PI_T = 85.0, 56.0, 1.5
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
PI_Y0 = -1.5                      # the stack sits off centre so both neck arms clear it by 2 mm
PI_BOARD_X = 9.0                  # the Pi stands across the head (85 mm along Y, 56 along Z); board plane
PI_Z0 = 90.0                      # bottom edge of the board
STACK_BACK = 26.0                 # Crickit and its parts reach this far behind the board

EYE_D = 38.0                      # GC9A01 1.28" round module
EYE_WINDOW_D = 33.0
EYE_Y = 22.0
EYE_Z = 111.0
EYE_FACE_X = 29.0                 # front of the display modules (they sit a few mm behind the curved face)
EYE_T = 8.0
# Raspberry Pi camera v1 ("Rev 1.3", OV5647, 5 MP): 25 x 24 board, the lens 9.5 above the connector's edge, 8.5
# square sensor module. The board sits ahead of the displays, connector down. The holes and the board's outline are
# also those of the Camera Module 2 and 3, but their lens modules are bigger: change the housing for those.
CAM_W, CAM_BELOW, CAM_ABOVE = 25.0, 9.5, 14.5
CAM_Z = 136.0                     # lens height, a forehead eye
CAM_FACE_X = 30.2                 # front face of the board
CAM_PCB_T, CAM_CONN_T, CAM_CONN_H = 1.0, 2.8, 5.6
CAM_HOUSING, CAM_HOUSING_L, CAM_LENS_L = 8.5, 4.0, 5.2      # module side and depth, lens front ahead of the board
CAM_LENS_D = 7.5
CAM_PARTS_T = 1.5                 # room ahead of the board for the sensor's flex plug, the LED and the resistors
CAM_PAD = 5.4                     # side of the square pads left around the screw holes
CAM_HOLES = [(10.5, 0.0), (10.5, 12.5)]                     # |y|, z from the lens: M2 screws from behind
SPEAKER_D, SPEAKER_T = 40.0, 6.0  # thin 40 mm speaker on the back wall
SPEAKER_Z = 118.0
# Face to back: M2.5 x 6 countersunk from the front, under the mask: (y, z), head seat at JOIN_SEAT_X.
JOINTS = [(0, 158), (30, 84), (-30, 84), (50, 120), (-50, 120)]
JOIN_SEAT_X = 25.2

# TS90A / SG90-class micro servo, in the bottom of the head, shaft along +Y
SERVO_L, SERVO_W, SERVO_H = 22.5, 11.8, 22.7
SERVO_TAB_L, SERVO_TAB_T, SERVO_TAB_Z = 4.7, 2.5, 15.9
SERVO_SHAFT_X = 5.9      # shaft from the servo's end
SERVO_BLOCK_EXTRA = 2.0  # the real servo's tabs stand this far past the modelled face (servo_cradle_20 test)
SERVO_SPLINE = 4.0
SERVO_SHAFT = (-12.0, 82.0)        # x, z of the servo shaft, head level
SERVO_BODY = 1                    # the case runs from the shaft towards +X (1) or -X (-1)
SERVO_Y0 = -14.0                  # servo case spans SERVO_Y0 .. SERVO_Y0 + SERVO_H; the shaft points to +Y
HORN_R = 12.0                     # link hole on the horn arm
HORN_ANGLE0 = -10.0               # horn angle (deg, from +X towards +Z) with the head level
NECK_PIN = (-8.0, 68.0)            # x, z of the pin on the neck the link pulls on
LINK_T = 3.0                      # printed link thickness

# ------------------------------------------------------------------ masses, grams (catalogue or estimates)
MASS = {
    "pi4": 46, "crickit": 30, "battery": 2 * 47 + 15, "buck": 20, "n20": 2 * 10, "servo": 9,
    "eyes": 2 * 9, "camera": 3, "speaker": 12, "mic": 3, "wiring": 25,
}
PLA_DENSITY = 1.24e-3    # g/mm^3
TPU_DENSITY = 1.21e-3
INFILL = 0.6             # effective fill of chunky printed parts; thin shells print solid
