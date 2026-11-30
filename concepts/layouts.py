"""Where the bought parts go in each body concept (boxes x0, x1, y0, y1, z0, z1 in mm; X forward, Z up,
ground at z = 0). Catalogue sizes, as in src/params.py."""

FLOOR = 8.0                     # underside of the body: ground clearance
IN_FLOOR = FLOOR + 2.5

# Shared bits
MOTORS_REAR = [(-46, -34, 4, 30, 14, 26), (-46, -34, -30, -4, 14, 26)]
MOTORS_MID = [(-6, 6, 4, 30, 14, 26), (-6, 6, -30, -4, 14, 26)]

# A. Pebble: today's insides (Pi flat on a deck over the battery), rear axle, softer shell.
A = {
    "body": {
        "motors": MOTORS_REAR,
        "battery": [(-32, 45, -20.5, 20.5, IN_FLOOR, IN_FLOOR + 21)],
        "buck": [(45.5, 61, -26, 26, IN_FLOOR, IN_FLOOR + 27)],
        "pi + crickit": [(-44, 44, -28, 28, 37, 69)],
    },
}

# B. Dango: the Pi stands up inside the head; the base keeps only motors, battery and buck.
PIVOT_Z = 64.0                  # tilt axis: the servo shaft, in the bottom of the head
P = PIVOT_Z
B = {
    "body": {
        "motors": MOTORS_MID,
        "buck": [(9, 36, -26, 26, IN_FLOOR, IN_FLOOR + 15)],
        "battery": [(-38.5, 38.5, -20.5, 20.5, 28, 49)],
        "neck post": [(-6, 6, -6, 6, 49, P - 6)],
    },
    "head": {
        "servo": [(-16, 16, -11.5, 11.5, P - 6, P + 6)],
        "pi + crickit": [(-17, 13, -44, 44, P + 8, P + 64)],
        "eyes": [(14, 22, -41, 41, P + 10, P + 48)],
        "camera": [(14, 26, -12.5, 12.5, P + 48, P + 72)],
        "speaker": [(-25, -19, -20, 20, P + 16, P + 56)],
    },
}

# Variant: the Pi Zero 2 W under the same Crickit HAT (65 x 56 mm, about 22 mm thick with the header).
B_ZERO = {"body": B["body"], "head": {**B["head"], "pi + crickit": [(-13, 9, -33, 33, P + 8, P + 64)]}}
