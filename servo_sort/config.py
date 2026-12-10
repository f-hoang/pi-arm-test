"""config.py - one place for every setting. Edit config.json, not the code.

config.json only needs the values you want to CHANGE; anything missing falls
back to DEFAULTS below.
"""
import copy
import json
import os

PATH = os.environ.get(
    "SERVO_SORT_CONFIG",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"))

DEFAULTS = {
    "arm": {
        # measured (mm)
        "l1": 80.0,                 # shoulder pivot -> elbow pivot
        "l2": 120.0,                # elbow pivot -> gripper tip
        "shoulder_table_h": 100.0,  # shoulder pivot height above the table
        "work_raise": 50.0,         # board thickness the objects sit on
        "base_offset": 0.0,         # base axis -> shoulder pivot, horizontal
        # measured servo angles (degrees)
        "base_forward": 135,        # base servo angle when the arm faces straight ahead
        "shoulder_vertical": 45,    # shoulder angle when the upper arm points straight up
        "elbow_level": 90,          # elbow angle when the forearm is level
        "elbow_sign": 1,            # +1: higher elbow angle raises the forearm
        "grip_open": 90,            # gripper fully open
        "grip_closed": 62,          # TODO tune: fully closed is 56; with a block it
        #                             should be a few degrees BELOW where the jaws touch it
        "speed_deg_s": 30.0,
        # channel, lowest/highest allowed angle, home angle.
        # Home pose: facing forward, upper arm up, forearm level, gripper open.
        "joints": {
            "base":     {"ch": 0, "lo": 20, "hi": 175, "home": 135},
            "gripper":  {"ch": 1, "lo": 50, "hi": 95, "home": 90},
            "shoulder": {"ch": 2, "lo": 40, "hi": 150, "home": 45},
            "elbow":    {"ch": 3, "lo": 20, "hi": 160, "home": 90},
        },
    },
    "motion": {
        "safe_z": 70.0,    # tip height while travelling (mm above the board)
        "pick_z": 12.0,    # tip height when grabbing
        "drop_z": 50.0,    # tip height when releasing over a bin
        "settle_s": 0.7,   # wait after parking before the camera looks
    },
    # bin positions in mm: x forward, y left of the base axis. TODO measure.
    # The base only turns about 40 degrees to the LEFT of forward but 115 to the
    # right, so the bins are on the right. Run `python3 servo_arm.py check`.
    "bins": {
        "red": [70.0, -100.0],
        "blue": [120.0, -105.0],
        "green": [45.0, -105.0],
        "yellow": [95.0, -140.0],
    },
    "park": None,  # joint angles for a pose that stays out of the camera's view
    "vision": {
        "camera_index": 0,
        "width": 640,
        "height": 480,
        "min_area": 400,
        "max_area": 20000,
        # OpenCV HSV: H 0-179, S 0-255, V 0-255. Red wraps, so two ranges.
        "colors": {
            "red":    [[[0, 120, 70], [10, 255, 255]], [[170, 120, 70], [179, 255, 255]]],
            "green":  [[[40, 80, 50], [85, 255, 255]]],
            "blue":   [[[95, 120, 50], [130, 255, 255]]],
            "yellow": [[[20, 100, 100], [35, 255, 255]]],
        },
    },
    # Four points: where they are in the camera image (px) and on the table
    # (mm from the base axis). Set from the web page, "Calibrate" panel.
    "calibration": {
        "calibrated": False,
        "px": [[120, 300], [520, 300], [520, 100], [120, 100]],
        "mm": [[90, 60], [90, -60], [150, -60], [150, 60]],
    },
    "sorting": {
        "max_retries": 2,      # extra tries per object after a failed grasp
        "bin_ignore_mm": 35.0, # ignore objects this close to a bin
        "match_mm": 15.0,      # same object if it is within this distance
    },
}


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path=None):
    path = path or PATH
    try:
        with open(path) as f:
            return _merge(DEFAULTS, json.load(f))
    except FileNotFoundError:
        return copy.deepcopy(DEFAULTS)


def save(cfg, path=None):
    path = path or PATH
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f, indent=2)
    os.replace(tmp, path)


def shoulder_h(cfg):
    return cfg["arm"]["shoulder_table_h"] - cfg["arm"]["work_raise"]
