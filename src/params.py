"""Mochi's dimensions, in mm unless stated. Frame: X forward, Y left, Z up, origin on the floor under the
middle of the robot (the axle). Bought-part sizes are catalogue values: measure the real parts before printing.

Body: concept B "Dango" (concepts/README.md). A round base holds the motors, battery and buck regulator;
a round head holds the Pi 4 + Crickit standing up, the eyes, the camera, the speaker and the tilt servo.
The head tilts on two neck arms about an axis through its centre of mass, driven by the servo through a
short link to a pin on the neck.
"""

# ------------------------------------------------------------------ shells (superellipsoids)
# |x/a|^E + |y/b|^E combined with |z/c|^E; c is ctop above the centre and cbot below it.
# 2026-12-29: the owner put the first robot together and there was no room to work in it. The shells and the skins are now S times
# the first ones, about the origin; the bought parts are the same. "(first: ...)" gives the old value where it helps.
S = 1.2
E = 2.5
BASE = dict(cx=2.0 * S, cz=32.0 * S, a=55.4 * S, b=39.57 * S, ctop=31.66 * S, cbot=39.57 * S)
FLOOR_Z = 8.0 * S           # underside of the base's floor, where the skins end
KEEL_Z = 5.3            # the floor is thicker inside that outline, down to here: 10 mm deep caster pockets; ground clearance
WALL = 2.5              # base wall and floor
SPLIT_Z = 40.0 * S        # the base tub and dome part here; the battery goes in from above
LIP = 1.2               # registration lip of the tub into the dome

HEAD = dict(cx=0.0, cz=118.0 * S, a=41.04 * S, b=58.63 * S, ctop=46.91 * S, cbot=46.91 * S)
HEAD_WALL = 2.0
HEAD_SPLIT_X = 27.6     # face (front) and back of the head part here
# Skin detents: small bumps on the head shell and the dome; each skin piece has dimples that click over
# them. (x, z) on the shell surface, one per side. Head: mask (forward), hood / nape (back), ears cap (up,
# bat). Dome: body cover chest and back. Each sits a few mm inside its piece's seam, so a piece only
# rides over its own bumps for a few mm while it slides on.
DETENTS_HEAD = [(4.0, 104.0), (-10.0, 104.0), (-8.0, 129.0)]
DETENTS_DOME = [(6.0, 47.0), (-6.0, 47.0)]
DETENT_R, DETENT_H = 1.6, 0.6     # bump sphere radius; height over the shell (the skin gap is 0.3)
DIMPLE_CLEAR = 0.15               # dimples in the skins: same sphere, this much bigger

# Skin magnets (2026-12-22; before them, screws in the same places, and before those, detents that never clicked):
# neodymium discs, 7.8 x 2.8 mm in the skeleton and under the head in the skins, 4.8 x 1.5 mm in the skins' tabs under
# the floor. Every magnet sits behind a thin layer of plastic on the side it pulls to, so it cannot be pulled out; a
# drop of glue keeps it from falling back. All of them are underneath, out of sight. Mark the poles before glueing:
# every skeleton magnet with the same face outwards, every skin magnet with the opposite one.
# Head: (x, y) on the underside, both sides; the neck sweeps through everything nearer the middle.
# 15 = mask (front of the seam at x = -3), -32.5 = nape / hood (further forward its pad hits the neck near +35 deg).
# Base: (x, y) on the floor's underside, where the skin's tab sits in a recess; 46.5 = chest piece, -41.5 = back.
SKIN_MAGNETS_HEAD = [(18.0, 50.4), (-39.0, 33.6)]
SKIN_MAGNETS_BASE = [(55.8, 8.4), (-49.8, 14.4)]   # further out the pockets would break through the wall
MAG_L_D, MAG_L_T = 7.8, 2.8       # measured by the owner (diameter, thickness)
MAG_S_D, MAG_S_T = 4.8, 1.5
MAG_FIT_T = 0.2                   # pocket depth over the magnet's thickness
MAG_FIT_D = 0.2                   # pocket diameter over the magnet's, before HOLE_COMP: 0.6 drawn, as the validated pins
MAG_HEAD_FIT_D = 0.4              # the same for the mask's magnets in the head, whose pockets print lying down
MAG_ROOF = 0.5                    #   and the height of the roof over them
MAG_BOSS_D = 11.6                 # 1.6 mm of wall around the pocket
# Plastic a magnet pulls against, at least 1.0 mm (5 layers, or 2 lines where it prints standing up): the first test, at
# 0.4 to 0.8 mm, printed as one or two layers and looked too weak for these magnets.
MAG_SKIN_COVER = 1.0              # in the skins
MAG_HEAD_COVER = (1.9, 1.55)      # in the head, at the magnet's centre, mask / nape: the wall curves away, 1.0 at the edge
MAG_BASE_COVER = 1.0              # in the tub's floor, over the tab's recess
SCREW_TAP_M25 = 2.2               # M2.5 threaded into plastic, drawn before HOLE_COMP, as the Pi posts (validated)
SKIN_BASE_TAB_T = 2.7             # skin tab under the floor: cover, small magnet, 0.2; its recess is 0.2 deeper, and
KEEL_TAB_GAP = 0.6                # the keel stays this far off the skins' tabs
SKIN_BASE_ROOF_T = 1.2            #   the floor (2.5) rises over the recess so this much stays above it
SKIN_BASE_TAB_W, SKIN_BASE_TAB_IN = 10.0, 5.0   # tab width; how far it reaches past the magnet, inwards
# Ears-cap tongues: the cap has no edge underneath, so it has four tongues that hang down at the sides into
# vertical slots in the head wall, under the mask's and the nape's edge (the cap seam is at z 121 there). The cap
# goes on first, then mask and nape cover the tongues and their magnets hold everything. (x centre, z bottom);
# the cap seam is at z 121 behind x = 0 and climbs to 129 at x = 15.
CAP_TONGUES = [(14.4, 136.8), (-18.0, 134.4)]   # clear of the pivot boss (x 0 +- 6)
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
CAP_BANDS = [(-2.4, 26.4), (-43.2, -2.4)]
CAP_TONGUE_Y_OUT = 0.5            # tongue's outer face this far inside the head's widest section (at cz)

# Small round holes print about this much under their drawn diameter on the P1P (PLA): a 3.5 mm pin that was
# drawn into a 3.7 mm hole only fitted, snug, in one drawn 4.1 mm (stl/test/pin_holes, 2026-12-09).
# parts.hole(d) adds it to every screw, pin and shaft hole; windows and grilles keep their size.
HOLE_COMP = 0.4

# ------------------------------------------------------------------ wheels and drive
WHEEL_D = 48.0          # outside of the TPU tire
TIRE_T = 3.0
WHEEL_W = 8.5
AXLE_X, AXLE_Z = 0.0, WHEEL_D / 2
WHEEL_Y = 44.5          # wheel centre: 1 mm off the well wall inside, 1.4 mm off the skins' fenders outside
WELL_X = 28.8           # half length of a wheel well
WELL_Y = 36.6           # inner face of a well wall

# N20 gear motor (12 x 10 mm, 3 mm D shaft)
N20_W, N20_H = 12.0, 10.0
N20_GEAR_L = 9.0
N20_LEN = 26.0
N20_SHAFT_D, N20_SHAFT_L, N20_SHAFT_FLAT = 3.0, 10.0, 2.5
MOTOR_Y1 = WELL_Y           # gearbox face, against the well wall
CLAMP_T = 2.0               # motor clamp strap over the gearbox
# the motor's real back (Pololu's drawing of the same size): the body ends 24 to 24.4 mm behind the gearbox face, short of
# N20_LEN, which includes the terminals; a 5 mm bearing boss stands 0.8 to 1.2 mm out of it and the two terminals 1.8 mm
N20_BODY_L, N20_BOSS_D, N20_BOSS_L = 24.2, 5.0, 1.2
N20_TERM_X, N20_TERM_L = 3.45, 1.8
# Behind each motor the tub has a step, so that pushing a wheel on cannot push its motor in (2026-12-29; before, a loose block between
# the two motors, in six widths). It ends below the bearing boss and the terminals, so the motor still drops in from above.
MOTOR_STOP_L = 24.9         # gearbox face to the step: number 2 of the four lengths the owner tried (src/motor_test.py, 2026-12-29)
SHAFT_SLOT_W = 5.5          # slot over the shaft's hole, up to the tub's edge: the motor drops in with its shaft already through the wall
MOTOR_STOP_T, MOTOR_STOP_UNDER = 4.0, 1.0    # its thickness; air under the boss, for the wires too

# Two ball casters, front and back: the robot rocks a little between them.
# N20 / 3PI type, bought: 12 mm ball in a 16 mm housing with two ears, from the seller's drawing. The drawing says the holes
# are 15 apart and shows 16.2, so they are slots. It goes in from below; its two screws go in from inside the base.
CASTER_BALL_D = 12.0
CASTER_X = (31.0, -36.0)          # the back one just clears the skins' magnets
CASTER_D, CASTER_L, CASTER_H = 15.8, 22.0, 15.0     # housing, over the ears (along Y), table to mounting face
CASTER_HOUSING_H, CASTER_EAR_W, CASTER_EAR_H = 11.6, 5.5, 8.5     # D, L and this height measured by the owner; ears on photos
CASTER_HOLES = (15.0, 16.2)
# the pocket as drawn: the first one (16.6 x 22.6, ears 5.6) printed 0.5 smaller and did not take the caster
CASTER_POCKET_D, CASTER_POCKET_L, CASTER_POCKET_EAR = 17.0, 23.6, 7.0
# The caster clicks in and keeps its own screws, which only hold its cap on (they are too short to reach through the floor):
# behind each ear a finger bends in the plane of the layers and its nub goes under the ear. The balls push on the roof, not on them.
CASTER_HEAD_W = 5.0                                   # opening in the roof for the heads of the caster's own screws
CLICK_L, CLICK_T, CLICK_BITE = 16.0, 1.6, 1.0         # finger root from the caster's centre, thickness, nub under the ear
CLICK_SLIT, CLICK_ROOM = 0.7, 1.7                     # slits in front of the finger and behind it (it bends into this one)
# the nub's point and the top of the finger. The test (14 long, 0.8 bite, point at 6.1) clicked and held, a little loose: these
# hold the ear 0.4 higher with the same strain and push
CLICK_TIP_Z, CLICK_TOP = 6.3, 12.0
CASTER_LIFT = 0.3                                     # the balls hang this far off the ground: the wheels carry
CASTER_WALL, CASTER_ROOF, CASTER_SLOT_W = 1.6, 2.0, 2.4

# ------------------------------------------------------------------ inside the base
# 2 x 18650 holder for circuit boards, measured by the owner: 77.4 x 40 x 15 mm (the cells stand higher), solder tabs flat with its
# underside that stand 5 mm out of the ends, 6.4 mm wide and 12.5 mm apart, and two 2.3 mm holes on the centre line, their near
# edge 9 mm from the ends: centres at 10.15 mm. A photo gives 9.3 to 10.6, MYOUNG's drawing of a very similar one 11
BATT_L, BATT_W, BATT_H = 77.4, 40.0, 20.5
BATT_RIM_H, BATT_TAB_L, BATT_TAB_W, BATT_TAB_GAP = 15.0, 5.0, 6.4, 12.5
BATT_HOLE = (8.5, 12.0)                        # range of the centres that the shelf takes
BATT_Z = 42.5                                  # underside of the holder, on ledges of the shelf
SHELF_Z = 36.0                                 # top of the battery shelf, a separate part: the motors go in first
BATT_NUT = (7.5, 5.3, 4.5)                     # printed nut for an M2 screw that slides under each hole
BATT_X = 2.4                                   # centred under the dome
SHELF_T = 2.5
SHELF_POSTS = [(36.0, 34.5), (-36.0, 34.5)]    # M2.5 x 6 countersunk down into posts on the base wall, both sides
# 5 V regulator (Mini560, 29 x 18 x 5.5; its panel strip snapped off), over the front caster with air under it.
BUCK_L, BUCK_W, BUCK_T = 30.0, 18.0, 5.5       # along Y, along X, height
# Two of them: the front one feeds the Crickit, the back one the Pi through its USB-C, so that the motors' peaks do not reach the Pi and
# the Pi's current does not go through the Crickit's 1 A diode.
BUCK_XS = (31.0, -36.0)                        # centres, over the casters
BUCK_Z = 25.0                                  # underside of the boards: 3 mm under the shelf, less than the stops' 3.5, so they stay in
VENTS = [(22.0, 22.0), (27.0, 22.0), (32.0, 22.0), (-27.0, 22.0), (-32.0, 22.0)]     # x, |y| of slots in the floor beside them
# Bare TCRT5000 edge sensors, ahead of the front caster (Vishay: 10.2 x 5.8 x 7 mm, works 0.2 to 15 mm from the surface, best at 2.5).
# The owner has none yet: each place is closed underneath by two layers, to be cut out when a sensor goes in from above.
TCRT_X, TCRT_Y = 51.0, 20.0
TCRT_L, TCRT_W, TCRT_H = 10.2, 5.8, 7.0
TCRT_FIT, TCRT_LEDGE, TCRT_LEDGE_T = 0.4, 0.6, 1.0      # clearance over the size; ledge under its rim, thickness
KNOCKOUT_T = 0.4                                        # skin over the two windows, 2 layers
# VL53L0X distance sensor: black VL53LXX-V2 board with two ears (mactronica SE216). 25 x 10.5 mm is the shop's; the rest is measured on
# the owner's photo with the 2.54 mm pin holes as the scale (+-0.5 mm). Pins up, chip forward, on two bosses with M2.5 x 6 screws.
VL53_L, VL53_H, VL53_T = 25.0, 10.5, 1.6
VL53_HOLES, VL53_HOLE_UP = 19.5, 1.8                    # between the ears' holes; holes above the chip's centre
VL53_X, VL53_Z = 61.5, 43.2                             # front face of the board; height of the chip
VL53_WIN = (11.0, 8.0)                                  # window: the chip sees 25 deg, 7 mm behind the outside
SWITCH_D, SWITCH_SKIN = 12.0, 0.8                       # place for a round switch at the back: closed by this skin, to be drilled out
# Dome to tub: four M3 x 6 countersunk screws from under the base, up bores in the tub's posts: nothing shows on the dome.
DOME_POSTS = [(sx * 17.0, sy * 33.5) for sx in (1, -1) for sy in (1, -1)]
DOME_SEAT = 3.0                 # plastic between the head of the screw and the split
DOME_BORE = 7.0
M3_HEAD_D, M3_CLEAR, M3_TAP = 6.4, 3.4, 2.6
# Neck to dome: four M3 x 6 countersunk screws from inside the dome, up into the saddle.
NECK_SCREWS = [(28.8, 24.0), (28.8, -24.0), (-13.2, 26.4), (-13.2, -26.4)]
NECK_SCREW_GRIP = 2.8           # dome plastic under the neck screws' heads (measured at the outside surface)
CABLE_X, CABLE_Y, CABLE_D = -6.0, -10.8, 17.0   # cable hole through dome and saddle
HEAD_CABLE_BACK = 3.5                          # how far the head's cable hole reaches behind its centre
HEAD_CABLE_X, HEAD_CABLE_Y = -13.2, -26.4      # and into the head, beside the servo (nape side: masks stay as they are)

# ------------------------------------------------------------------ head insides (world frame, head level)
PIVOT_X, PIVOT_Z = 0.0, 139.2     # tilt axis along Y: the head's centre of mass
TILT_UP, TILT_DOWN = 35.0, 8.0    # degrees
ARM_Y0, ARM_Y1 = 57.3, 61.6       # neck arms run inside the head in this slab of |y|
ARM_W = 12.0                      # arm width along X
NECK_TOP = 79.8                   # top of the neck saddle on the base dome
PIVOT_BOSS_D = 12.0
# Collar of the saddle: it flares out at 45 deg and rises around the cables, so that they do not show between neck and head. Its rim
# stays COLLAR_GAP under the head over the whole tilt: room for a skin of up to 2 mm.
COLLAR_OUT, COLLAR_T, COLLAR_TOP, COLLAR_GAP = 11.5, 2.4, 96.0, 2.5

PI_L, PI_W, PI_T = 85.0, 56.0, 1.5
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
PI_Y0 = 2.5                      # the stack sits off centre so both neck arms clear it by 2 mm
PI_BOARD_X = 8.0                  # front of the room for the Pi and Crickit, less 4 (85 mm along Y, 56 along Z)
PI_Z0 = 119.0                      # bottom edge of the board
STACK_BACK = 26.0                 # from there back to the posts, where the Pi's underside sits

# Head tray: a plate that carries the Pi with the Crickit, and the Pico on its carrier, all wired on the table. It goes in from the
# front, onto four bosses of head_back, with M2.5 x 6 screws outside the boards.
TRAY_X, TRAY_T = -26.0, 2.8        # its back; thickness
TRAY_Z = (109.0, 185.0)
TRAY_SCREWS = [(45.5, 114.0), (-45.5, 114.0), (40.0, 178.4), (-40.0, 178.4)]

# Eyes: GC9A01 1.28" round displays on a red 50 x 36 board with a microSD socket (Didacticas Electronicas
# TFT-CIRC-1.28-GC9A01-SD). The board's size is the shop's; the rest is measured on photos of the real ones, corrected
# for perspective (about +-0.5 mm). The board stands upright behind the face, its pins at the top (the picture is
# turned 90 deg on it: set that in software).
EYE_WINDOW_D = 33.0               # the lit circle is 32.4
EYE_Y = 26.4
EYE_Z = 133.2
EYE_BOARD_X = 31.6                # front face of the board: its lower corners come within the wall, 2 mm there
EYE_BOARD_L, EYE_BOARD_W, EYE_BOARD_T, EYE_BOARD_R = 50.0, 36.0, 1.6, 6.0
EYE_GLASS_D, EYE_GLASS_T = 37.0, 2.2                        # round glass: catalogue 35.6, 37 on the photo; height over the board
EYE_CENTRE_L = 25.4               # from the board's edge by the pins to the centre of the glass
EYE_TAB_W, EYE_TAB_L = 15.0, 20.9 # the glass's flex tab, downwards: width, reach from the centre
EYE_SD = (17.4, 32.7, 21.0, 2.0)  # microSD socket on the back: from / to along the board, across it, thickness
EYE_PIN_L, EYE_PIN_X = 2.3, 4.5   # pin row from the board's edge; how far the pins stand out behind once cut to length
EYE_HOLES = [(6.8, 12.2, 1), (43.2, 12.2, 1), (43.2, 12.2, -1)]   # along the board, across, side (1 = outwards):
#                                   M3 x 6 from behind. The fourth hole, by the pins and inwards, is behind the camera: unused.
EYE_BOSS_D = 7.0
# Raspberry Pi camera v1 ("Rev 1.3", OV5647, 5 MP): 25 x 24 board, the lens 9.5 above the connector's edge, 8.5
# square sensor module. The board sits ahead of the displays, connector down. The holes and the board's outline are
# also those of the Camera Module 2 and 3, but their lens modules are bigger: change the housing for those.
CAM_W, CAM_BELOW, CAM_ABOVE = 25.0, 9.5, 14.5
CAM_Z = 163.2                     # lens height, a forehead eye
CAM_FACE_X = 38.0                 # front face of the board
CAM_PCB_T, CAM_CONN_T, CAM_CONN_H = 1.0, 2.8, 5.6
CAM_HOUSING, CAM_HOUSING_L, CAM_LENS_L = 8.5, 4.0, 5.2      # module side and depth, lens front ahead of the board
CAM_LENS_D = 7.5
CAM_PARTS_T = 1.5                 # room ahead of the board for the sensor's flex plug, the LED and the resistors
CAM_PAD = 5.4                     # side of the square pads left around the screw holes
CAM_HOLES = [(10.5, 0.0), (10.5, 12.5)]                     # |y|, z from the lens: M2 screws from behind
# 8 ohm 0.5 W speaker (BJDS), measured by the owner: the frame, then the magnet behind it. Two were bought; the
# Crickit's amplifier is mono, one goes in.
SPEAKER_D, SPEAKER_RIM_T = 28.4, 3.8
SPEAKER_BACK_D, SPEAKER_T = 20.8, 8.6       # magnet; thickness over all
SPEAKER_CUP = 6.0                 # depth of its cup: 2.2 over the frame for a bead of silicone
SPEAKER_NOTCH = 19.0              # width of the cup's low side, downwards: the solder pads take 18 of the edge
SPEAKER_Z = 141.6
# Face to back: M2.5 x 6 countersunk from the front, under the mask: (y, z), head seat at JOIN_SEAT_X.
JOINTS = [(0, 189.6), (0, 100.8), (60, 144), (-60, 144)]   # the low one between the two eye boards
JOIN_SEAT_X = 29.8

# MAX9814 electret microphone board, read by a Raspberry Pi Pico that sends the sound on to the Pi (firmware/head_pico).
# The board (clone of Adafruit's 1713; sizes from photos and catalogues, on the safe side) stands on its edge inside
# the left wall, its capsule behind the hole the skins have there, the pins towards the back.
MIC_X, MIC_Z = 1.2, 164.4         # the 10 mm hole in the skins
MIC_CAP_Z, MIC_CAP_Y = 160.8, 65.0          # capsule: its height, its front face. As high as the wall's curve lets it
MIC_HOLE_D = 8.4                            # hole in the head, on the capsule's axis: a lip stops the capsule
MIC_CAP_D, MIC_CAP_L = 9.7, 7.0
MIC_L, MIC_W, MIC_IN = 27.0, 15.2, 6.5      # board; capsule centre from the board's end
MIC_BACK_T = 2.6                            # board and the parts behind it
# Raspberry Pi Pico (51 x 21, holes 47 x 11.4) under the top of the head, over the Pi, its parts downwards
PICO_L, PICO_W, PICO_T, PICO_PARTS = 51.0, 21.0, 1.0, 2.8
PICO_X, PICO_Z = -10.0, 186.0                # centre; underside of the board. Parts upwards, header pins downwards
PICO_USB_W, PICO_USB_OUT = 8.0, 1.3         # micro-USB shell: width, how far it stands past the board
PICO_ROW, PICO_SOLDER = 8.89, 1.6           # header rows at +-PICO_ROW from the middle; solder above the board
PICO_HEADER_T, PICO_PIN_L = 2.5, 8.5        # header plastic, and its pins' tips, below the board
# pico_carrier: the board slides under the lips at its USB end and clicks under the hook at the other; two M2.5 x 6
# from the front hold the carrier to two bosses of head_back
CARRIER_W, CARRIER_FLOOR = 14.4, 2.0        # it fits between the header rows
CARRIER_TAB_T = 3.0
CARRIER_SCREW = (32.0, 180.5)               # |y|, z

# TS90A / SG90-class micro servo, in the bottom of the head, shaft along +Y
SERVO_L, SERVO_W, SERVO_H = 22.5, 11.8, 22.7
SERVO_TAB_L, SERVO_TAB_T, SERVO_TAB_Z = 4.7, 2.5, 15.9
SERVO_SHAFT_X = 5.9      # shaft from the servo's end
SERVO_BLOCK_EXTRA = 2.0  # the real servo's tabs stand this far past the modelled face (servo_cradle_20 test)
SERVO_SPLINE = 4.0
SERVO_SHAFT = (-12.0, 105.2)        # x, z of the servo shaft, head level
SERVO_BODY = 1                    # the case runs from the shaft towards +X (1) or -X (-1)
SERVO_Y0 = -14.0                  # servo case spans SERVO_Y0 .. SERVO_Y0 + SERVO_H; the shaft points to +Y
HORN_R = 12.0                     # link hole on the horn arm
HORN_ANGLE0 = -10.0               # horn angle (deg, from +X towards +Z) with the head level
NECK_PIN = (-8.0, 91.2)            # x, z of the pin on the neck the link pulls on
LINK_T = 3.0                      # printed link thickness

# ------------------------------------------------------------------ masses, grams (catalogue or estimates)
MASS = {
    "pi4": 46, "crickit": 30, "battery": 2 * 47 + 15, "buck": 5, "n20": 2 * 10, "servo": 9,
    "eyes": 2 * 15, "camera": 3, "speaker": 8, "mic": 3, "pico": 3, "wiring": 35,
}
PLA_DENSITY = 1.24e-3    # g/mm^3
TPU_DENSITY = 1.21e-3
INFILL = 0.6             # effective fill of chunky printed parts; thin shells print solid
