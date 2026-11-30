"""Mochi's dimensions, in mm unless stated. Frame: X forward, Y left, Z up, origin on the floor under the
middle of the chassis. Bought-part sizes are catalogue values: measure the real parts before printing.
"""

# ------------------------------------------------------------------ wheels and drive
WHEEL_D = 40.0          # outside of the TPU tire
TIRE_T = 3.0            # radial thickness of the TPU tire
WHEEL_W = 10.0          # wheel width
AXLE_X = -40.0          # rear axle, caster in front
AXLE_Z = WHEEL_D / 2

# N20 gear motor (12 x 10 mm can, 3 mm D shaft)
N20_W, N20_H = 12.0, 10.0
N20_GEAR_L = 9.0        # gearbox length
N20_LEN = 26.0          # gearbox + motor + end cap
N20_SHAFT_D, N20_SHAFT_L, N20_SHAFT_FLAT = 3.0, 10.0, 2.5

# ------------------------------------------------------------------ chassis (the tray)
BODY_L, BODY_W = 126.0, 66.0
WALL = 2.5
FLOOR_Z = 8.0           # underside of the floor: ground clearance
FLOOR_T = 2.5
BODY_TOP = 72.5         # top of the lid
LID_T = 2.5
CORNER_R = 10.0

CASTER_X = 48.0         # 3/8" (9.5 mm) steel ball in a printed socket
CASTER_BALL_D = 9.5

BATT_L, BATT_W, BATT_H = 77.0, 41.0, 21.0      # 2 x 18650 holder
BATT_X0 = -32.0
BUCK_L, BUCK_W, BUCK_T = 52.0, 27.0, 15.0     # 5 V 5 A buck, stood on edge across the front
DECK_Z = 37.0           # underside of the Pi deck
DECK_T = 2.0

# Raspberry Pi 4 + Crickit HAT
PI_L, PI_W, PI_T = 85.0, 56.0, 1.5
PI_HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]   # from the board corner away from the USB end
PI_STANDOFF = 4.0
PI_X0 = -44.0           # board edge opposite the USB/Ethernet end; USB faces forward
HAT_GAP = 11.5          # 40-pin header stacking height
STACK_TOP_ABOVE_PI = 24.5

# Sensors on the chassis
VL53_W, VL53_H = 13.0, 18.0   # GY-530 VL53L0X breakout, faces forward
TCRT_D = 6.0                  # TCRT5000 pair window, looking down, one per front corner

# ------------------------------------------------------------------ head
HEAD_W, HEAD_D, HEAD_H = 90.0, 50.0, 66.0
HEAD_R = 14.0
HEAD_WALL = 2.0
PIVOT_X, PIVOT_Z = -6.0, 86.0     # tilt axis (along Y), the servo shaft
PIVOT_BELOW_HEAD = 10.0           # pivot sits this far above the head's underside
TILT_UP, TILT_DOWN = 35.0, 8.0    # degrees of travel

EYE_D = 38.0             # GC9A01 1.28" round module
EYE_WINDOW_D = 33.0
EYE_Y = 22.0
EYE_Z = -6.0             # eye centres, from the head's middle
CAM_W, CAM_H = 25.0, 24.0  # Camera Module 3 board
CAM_Z = 22.0               # camera lens, from the head's middle (a forehead eye)

# TS90A / SG90-class micro servo
SERVO_L, SERVO_W, SERVO_H = 22.5, 11.8, 22.7
SERVO_TAB_L, SERVO_TAB_T, SERVO_TAB_Z = 4.7, 2.5, 15.9
SERVO_SHAFT_X = 5.9      # shaft from the servo's end
SERVO_SPLINE = 4.0       # spline + horn above the case

# ------------------------------------------------------------------ masses, grams (catalogue or estimates)
MASS = {
    "pi4": 46, "crickit": 30, "battery": 2 * 47 + 15, "buck": 20, "n20": 2 * 10, "servo": 9,
    "eyes": 2 * 9, "camera": 4, "speaker": 12, "mic": 3, "wiring": 25,
}
PLA_DENSITY = 1.24e-3    # g/mm^3
TPU_DENSITY = 1.21e-3
INFILL = 0.6             # effective fill of printed parts (walls + 20% infill), estimate
