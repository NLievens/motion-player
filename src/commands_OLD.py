"""
TODO Create Dosctring
"""

# External Imports
import math
import time

# ---------------------------------------------------------------------------
# Landmark indices
# ---------------------------------------------------------------------------

WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_TIP = 20
MIDDLE_MCP = 9
FINGER_TIPS = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]


# ---------------------------------------------------------------------------
# Define Helper Functions
# ---------------------------------------------------------------------------

def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def hand_metrics(points):
    """Scale-invariant features: (curls per finger, thumb-index gap)."""
    hand_size = dist(points[WRIST], points[MIDDLE_MCP])
    curls = [dist(points[t], points[WRIST]) / hand_size for t in FINGER_TIPS]
    pinch_gap = dist(points[THUMB_TIP], points[INDEX_TIP]) / hand_size
    return curls, pinch_gap


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

GESTURES = {}   # name -> {"detect": fn, "command": fn or None}

def gesture(name, command=None):
    """Register a detector. Optionally attach a command to run when it fires."""
    def decorator(detect_fn):
        GESTURES[name] = {"detect": detect_fn, "command": command}
        return detect_fn
    return decorator


# ---------------------------------------------------------------------------
# Commands (what happens when a gesture is recognised)
# ---------------------------------------------------------------------------

def cmd_c():
    print("C gesture -> do something here")

def cmd_fist():
    print("Fist gesture")

def cmd_palm():
    print("Open palm")


# ---------------------------------------------------------------------------
# Gesture definitions (how each gesture is recognised)
# Order matters: the first match wins.
# ---------------------------------------------------------------------------

@gesture("C", command=cmd_c)
def is_c_shape(points):
    curls, gap = hand_metrics(points)
    return all(1.1 < c < 1.8 for c in curls) and 0.4 < gap < 1.2


@gesture("FIST", command=cmd_fist)
def is_fist(points):
    curls, _ = hand_metrics(points)
    return all(c < 1.0 for c in curls)


@gesture("PALM", command=cmd_palm)
def is_open_palm(points):
    curls, _ = hand_metrics(points)
    return all(c > 1.8 for c in curls)


# ---------------------------------------------------------------------------
# Classification + debounced triggering
# ---------------------------------------------------------------------------

def classify(points):
    for name, entry in GESTURES.items():
        if entry["detect"](points):
            return name
    return None


HOLD_FRAMES = 8
COOLDOWN_SECONDS = 1.0


class GestureTrigger:
    """Fires a gesture's command once it has been held for HOLD_FRAMES."""

    def __init__(self):
        self.current = None
        self.count = 0
        self.last_fired = 0.0

    def update(self, name):
        if name == self.current:
            self.count += 1
        else:
            self.current = name
            self.count = 1

        entry = GESTURES.get(name)
        if (
            entry
            and entry["command"]
            and self.count == HOLD_FRAMES
            and time.time() - self.last_fired > COOLDOWN_SECONDS
        ):
            entry["command"]()
            self.last_fired = time.time()



