"""
STEP 2 - Watch the webcam live in a browser on your PC.

The Pi has no screen attached (headless), so instead of cv2.imshow() we
run a tiny web server on the Pi and send it the video.

HOW TO RUN (on the Pi, with your virtual environment active):
    python3 step2_live_view.py
Then open this in a browser on your PC (same network):
    http://raspberrypi.local:5000
Press Ctrl+C in the SSH window to stop it.

WHAT YOU WILL LEARN
- functions (def)  : a named block of code you can reuse
- generators       : a function that hands out one result at a time (yield)
- Flask            : a small library for making web pages
- JPEG encoding    : turning a frame into bytes a browser understands
"""

import cv2
from flask import Flask, Response

# Create the web app. __name__ is a built-in value Flask needs; just copy it.
app = Flask(__name__)

camera = cv2.VideoCapture(0)
# Smaller pictures are faster for the Pi. 640x480 is plenty for now.
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)


def frame_stream():
    """Keep taking pictures forever and hand each one to the browser.

    "def" creates a function. The text in triple quotes right under it is
    a docstring: a note that explains what the function does.

    "yield" is like "return", except the function pauses and can be
    resumed later. That is how we send an endless video one frame at a time.
    """
    while True:  # "while True" repeats forever, until the program is stopped
        ok, frame = camera.read()
        if not ok:
            break  # leave the loop if the camera stopped working

        # A browser cannot show raw pixels, so we compress the frame to JPEG.
        # imencode returns (success, data). We only need the data.
        ok, jpeg = cv2.imencode(".jpg", frame)
        if not ok:
            continue  # skip this frame and try the next one

        # This is the format for "motion JPEG": each picture is wrapped
        # with a header. b"..." means bytes instead of normal text.
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + jpeg.tobytes() + b"\r\n")


# "@app.route" is a decorator. It says: when a browser asks for the
# address "/", run the function right below.
@app.route("/")
def home():
    # Return a tiny web page. The <img> tag asks for /video, which is
    # the endless stream defined below.
    return "<h1>Live camera</h1><img src='/video'>"


@app.route("/video")
def video():
    return Response(frame_stream(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


# This block only runs when you start THIS file directly
# (python3 step2_live_view.py). Do not worry about why yet; it is a very
# common pattern you will see everywhere.
if __name__ == "__main__":
    # host="0.0.0.0" means "accept connections from other computers",
    # otherwise only the Pi itself could open the page.
    app.run(host="0.0.0.0", port=5000)

# TRY IT YOURSELF
# 1. Change the page title text in home() and refresh the browser.
# 2. Add a line inside the while loop, before imencode, to flip the picture:
#        frame = cv2.flip(frame, 1)
#    That mirrors the image. Restart the program to see the change.
