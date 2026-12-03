"""
TODO Create Docstring
"""

# External Imports
import math
import time

# Internal Imports


# ---------------------------------------------------------------------------
# Landmark indices
# ---------------------------------------------------------------------------
WRIST = 0
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_TIP = 8
MIDDLE_MCP = 9
FINGER_TIPS = [8, 12, 16, 20]   # index, middle, ring, pinky

# ---------------------------------------------------------------------------
# TUNABLE THRESHOLDS (curl = fingertip-to-wrist distance / hand size)
# ---------------------------------------------------------------------------
EXTENDED = 1.6          # curl above this -> finger counts as straight
CURLED = 1.3            # curl below this -> finger counts as folded
FIST_MAX = 1.0
OK_PINCH_MAX = 0.3      # thumb tip to index tip gap / hand size; tune with debug text
MIDDLE_TIP = 12
PEACE_SPREAD_MIN = 0.25 

C_CURL_RANGE = (1.1, 1.6)
C_GAP_RANGE = (0.4, 1.2)

DIRECTION_TOLERANCE = 35   # degrees either side of up/down/left/right

HOLD_FRAMES = 8            # frames a gesture must persist before firing
COOLDOWN_SECONDS = 1.0     # one-shot gestures: minimum time between firings
REPEAT_SECONDS = 0.2       # repeating gestures: time between firings


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def hand_metrics(points):
    hand_size = dist(points[WRIST], points[MIDDLE_MCP])
    curls = [dist(points[t], points[WRIST]) / hand_size for t in FINGER_TIPS]
    pinch_gap = dist(points[THUMB_TIP], points[INDEX_TIP]) / hand_size
    return curls, pinch_gap


def pointing_angle(points):
    """Angle of the index finger in degrees on screen:
    0 = right, 90 = up, 180 = left, 270 = down."""
    dx = points[INDEX_TIP][0] - points[INDEX_MCP][0]
    dy = points[INDEX_TIP][1] - points[INDEX_MCP][1]
    return math.degrees(math.atan2(-dy, dx)) % 360   # -dy: image y points down


def angle_diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def is_pointing(points):
    """Index straight, middle/ring/pinky folded (thumb ignored)."""
    curls, _ = hand_metrics(points)
    return curls[0] > EXTENDED and all(c < CURLED for c in curls[1:])


def points_toward(points, target_angle):
    return (
        is_pointing(points)
        and angle_diff(pointing_angle(points), target_angle) < DIRECTION_TOLERANCE
    )


def debug_text(points):
    """Live values to display while tuning."""
    curls, gap = hand_metrics(points)
    return [
        "curls: " + " ".join(f"{c:.2f}" for c in curls),
        f"gap: {gap:.2f}  angle: {pointing_angle(points):.0f}",
    ]


def v_angle(points):
    """Angle of the V on screen (same convention as pointing_angle: 90 = up).
    Uses the midpoint of the two knuckles to the midpoint of the two tips."""
    base_x = (points[INDEX_MCP][0] + points[MIDDLE_MCP][0]) / 2
    base_y = (points[INDEX_MCP][1] + points[MIDDLE_MCP][1]) / 2
    tip_x = (points[INDEX_TIP][0] + points[MIDDLE_TIP][0]) / 2
    tip_y = (points[INDEX_TIP][1] + points[MIDDLE_TIP][1]) / 2
    return math.degrees(math.atan2(-(tip_y - base_y), tip_x - base_x)) % 360


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
GESTURES = {}


def gesture(name, command=None, hold=None, repeat=False):
    """Register a detector. `repeat=True` keeps firing while the gesture is held."""
    def decorator(detect_fn):
        GESTURES[name] = {
            "detect": detect_fn,
            "command": command,
            "hold": hold or HOLD_FRAMES,
            "repeat": repeat,
        }
        return detect_fn
    return decorator


# ---------------------------------------------------------------------------
# Commands (replace the prints with real actions)
# ---------------------------------------------------------------------------

def cmd_forward(ctrl):  ctrl.next()
def cmd_backward(ctrl): ctrl.prev()
def cmd_stop(ctrl):     ctrl.toggle_pause()
def cmd_left(ctrl):     print("LEFT")
def cmd_right(ctrl):    print("RIGHT")
def cmd_c(ctrl):        print("C gesture")
def cmd_fist(ctrl):     print("FIST")
def cmd_ok(ctrl):       print("OK")
def cmd_peace(ctrl):    ctrl.quit()


# ---------------------------------------------------------------------------
# Gesture definitions (first match wins)
# ---------------------------------------------------------------------------
@gesture("FORWARD", command=cmd_forward, repeat=True)
def is_forward(points):
    return points_toward(points, 90)


@gesture("BACKWARD", command=cmd_backward, repeat=True)
def is_backward(points):
    return points_toward(points, 270)


@gesture("LEFT", command=cmd_left, repeat=True)
def is_left(points):
    return points_toward(points, 180)


@gesture("RIGHT", command=cmd_right, repeat=True)
def is_right(points):
    return points_toward(points, 0)


@gesture("STOP", command=cmd_stop, hold=4)       # shorter hold = faster reaction
def is_stop(points):
    curls, _ = hand_metrics(points)
    return all(c > EXTENDED for c in curls)


@gesture("C", command=cmd_c)
def is_c_shape(points):
    curls, gap = hand_metrics(points)
    return (
        all(C_CURL_RANGE[0] < c < C_CURL_RANGE[1] for c in curls)
        and C_GAP_RANGE[0] < gap < C_GAP_RANGE[1]
    )


@gesture("FIST", command=cmd_fist)
def is_fist(points):
    curls, _ = hand_metrics(points)
    return all(c < FIST_MAX for c in curls)


@gesture("OK", command=cmd_ok, hold=20)     # Hold for 20 frames
def is_ok(points):
    curls, gap = hand_metrics(points)
    return (
        gap < OK_PINCH_MAX                      # thumb and index tips touching
        and curls[0] < EXTENDED                 # index is bent into the loop, not straight
        and all(c > EXTENDED for c in curls[1:])  # middle, ring, pinky straight
    )



@gesture("PEACE", command=cmd_peace)
def is_peace(points):
    curls, _ = hand_metrics(points)
    hand_size = dist(points[WRIST], points[MIDDLE_MCP])
    spread = dist(points[INDEX_TIP], points[MIDDLE_TIP]) / hand_size

    return (
        curls[0] > EXTENDED and curls[1] > EXTENDED          # index + middle straight
        and curls[2] < CURLED and curls[3] < CURLED          # ring + pinky folded
        and spread > PEACE_SPREAD_MIN                        # fingers apart, a real V
        and angle_diff(v_angle(points), 90) < DIRECTION_TOLERANCE   # pointing up
    )


# ---------------------------------------------------------------------------
# Classification + debounced triggering
# ---------------------------------------------------------------------------
def classify(points):
    for name, entry in GESTURES.items():
        if entry["detect"](points):
            return name
    return None


class GestureTrigger:
    def __init__(self):
        self.current = None
        self.count = 0
        self.last_fired = 0.0

    def update(self, name, ctrl=None):
        if name == self.current:
            self.count += 1
        else:
            self.current = name
            self.count = 1

        entry = GESTURES.get(name)
        if not entry or not entry["command"]:
            return

        now = time.time()
        if entry["repeat"]:
            ready = (self.count >= entry["hold"]
                     and now - self.last_fired > REPEAT_SECONDS)
        else:
            ready = (self.count == entry["hold"]
                     and now - self.last_fired > COOLDOWN_SECONDS)

        if ready:
            entry["command"](ctrl)
            self.last_fired = now