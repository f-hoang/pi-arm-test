"""
STEP 3 - Find colored objects, draw boxes around them, and report where
they are. This is the first real "computer vision" step for the sorter.

HOW TO RUN (on the Pi, with your virtual environment active):
    python3 step3_find_color.py
Open http://raspberrypi.local:5000 on your PC.
The LEFT picture is the camera with boxes. The RIGHT picture is the
"mask": white where the program sees the color named in SHOW_MASK_FOR.
Use the mask to tune the numbers in COLORS.

WHAT YOU WILL LEARN
- lists and dictionaries : ways to store many values
- loops                  : repeat work for each item
- HSV color              : a better way to describe color than RGB
- contours               : the outlines of white blobs in a mask
- pixel coordinates      : the (x, y) position the arm will need later

IMPORTANT DESIGN IDEA
detect() only finds things. draw_boxes() only draws. Keeping them
separate means your teammate (or the arm code) can call detect() alone,
with no web page at all. detect() is the "eyes" of the whole project.
"""

import time

import cv2
import numpy as np
from flask import Flask, Response

# ---------------------------------------------------------------------------
# SETTINGS  (the numbers you will tune)
# ---------------------------------------------------------------------------

# A dictionary maps a name to a value:  "red" -> [ranges...]
# Each range is (lowest HSV, highest HSV).
#
# HSV = Hue, Saturation, Value.
#   Hue        = which color (OpenCV scale: 0 to 179, a color wheel)
#   Saturation = how strong the color is (0 = gray/white, 255 = vivid)
#   Value      = how bright it is (0 = black, 255 = bright)
#
# Red is special: it sits at BOTH ends of the hue wheel, so it needs
# two ranges. These starting numbers are guesses. Lighting changes
# everything, so expect to adjust them using the mask picture.
COLORS = {
    "red":    [((0, 120, 70), (10, 255, 255)), ((170, 120, 70), (179, 255, 255))],
    "green":  [((40, 80, 50), (85, 255, 255))],
    "blue":   [((95, 120, 50), (130, 255, 255))],
    "yellow": [((20, 100, 100), (35, 255, 255))],
}

# The color used for the box drawn around each object (B, G, R order!).
BOX_COLORS = {
    "red": (0, 0, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
    "yellow": (0, 255, 255),
}

# Ignore blobs smaller than this many pixels. This removes specks of noise.
MIN_AREA = 500

# Which color's mask to show on the right side of the picture.
SHOW_MASK_FOR = "blue"


# ---------------------------------------------------------------------------
# VISION FUNCTIONS
# ---------------------------------------------------------------------------

def color_mask(hsv_image, ranges):
    """Make a black-and-white picture: white where the color matches.

    ranges is a list of (lower, upper) pairs. We build one mask per pair
    and combine them with OR (white if ANY range matches).
    """
    mask = None
    for lower, upper in ranges:
        lower = np.array(lower, dtype=np.uint8)
        upper = np.array(upper, dtype=np.uint8)
        part = cv2.inRange(hsv_image, lower, upper)
        mask = part if mask is None else cv2.bitwise_or(mask, part)
    return mask


def detect(frame):
    """Find colored objects in one frame.

    Returns TWO things:
      found -> a list of objects. Each object is a dictionary like
               {"color": "red", "x": 320, "y": 240, "area": 1500,
                "box": (x, y, width, height)}
               x and y are the object's CENTER in pixels, measured from
               the top-left corner of the picture.
      masks -> a dictionary of the mask picture for each color
    """
    # Blur slightly so tiny noise does not create fake objects.
    blurred = cv2.GaussianBlur(frame, (11, 11), 0)
    # Convert from BGR to HSV so we can match by color instead of brightness.
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    found = []
    masks = {}

    # "for name, ranges in COLORS.items()" loops over every color in the
    # dictionary, giving us its name and its ranges one at a time.
    for name, ranges in COLORS.items():
        mask = color_mask(hsv, ranges)

        # erode shrinks white blobs (removes specks), dilate grows them
        # back. Together they clean up the mask.
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)
        masks[name] = mask

        # A contour is the outline of a white blob.
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            area = cv2.contourArea(contour)
            if area < MIN_AREA:
                continue  # too small, probably noise

            # The smallest upright rectangle around the blob.
            x, y, w, h = cv2.boundingRect(contour)
            found.append({
                "color": name,
                "x": x + w // 2,   # // is division that drops the remainder
                "y": y + h // 2,
                "area": int(area),
                "box": (x, y, w, h),
            })

    return found, masks


def draw_boxes(frame, found):
    """Draw a box, a dot, and a label on every detected object."""
    for obj in found:
        x, y, w, h = obj["box"]
        color = BOX_COLORS[obj["color"]]
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.circle(frame, (obj["x"], obj["y"]), 4, color, -1)  # -1 = filled
        label = f"{obj['color']} ({obj['x']},{obj['y']})"
        cv2.putText(frame, label, (x, max(y - 8, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
    return frame


# ---------------------------------------------------------------------------
# WEB PAGE (same idea as step 2)
# ---------------------------------------------------------------------------

app = Flask(__name__)
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)


def frame_stream():
    last_print = 0.0  # when we last printed to the terminal
    while True:
        ok, frame = camera.read()
        if not ok:
            break

        found, masks = detect(frame)

        # Print what we found at most once per second, otherwise the
        # terminal would scroll too fast to read.
        now = time.time()
        if found and now - last_print > 1.0:
            for obj in found:
                print(obj["color"], "at", (obj["x"], obj["y"]),
                      "area", obj["area"])
            last_print = now

        annotated = draw_boxes(frame.copy(), found)

        # Turn the one-channel mask into a 3-channel picture so it can sit
        # side by side with the color frame, then join them left to right.
        mask_picture = cv2.cvtColor(masks[SHOW_MASK_FOR], cv2.COLOR_GRAY2BGR)
        combined = np.hstack([annotated, mask_picture])

        ok, jpeg = cv2.imencode(".jpg", combined)
        if not ok:
            continue
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n")


@app.route("/")
def home():
    return (f"<h1>Color finder</h1>"
            f"<p>Left: camera with boxes. Right: mask for {SHOW_MASK_FOR}.</p>"
            f"<img src='/video' style='max-width:100%'>")


@app.route("/video")
def video():
    return Response(frame_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

# TRY IT YOURSELF
# 1. Hold a blue object in front of the camera. Does the right side show
#    a white blob? If not, widen the blue range in COLORS.
# 2. Change SHOW_MASK_FOR to "red" and restart. Check the red object.
# 3. Raise MIN_AREA to 2000. What small objects disappear?
# 4. Add a new color to COLORS and BOX_COLORS (for example "orange" with
#    a hue around 10 to 20) and see if it is found.
