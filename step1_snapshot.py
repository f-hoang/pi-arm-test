"""
STEP 1 - Take one photo with the USB webcam and save it.

HOW TO RUN (on the Pi, with your virtual environment active):
    python3 step1_snapshot.py
Then copy the photo to your PC to look at it (run this ON YOUR PC):
    scp yourusername@raspberrypi.local:~/arm/snapshot.jpg .

WHAT YOU WILL LEARN
- "import"      : load a library (a toolbox of ready-made code)
- variables     : names that hold values, like camera = ...
- if statements : do something only when a condition is true
- OpenCV basics : open the camera, read a frame, save an image
"""

# "import cv2" loads OpenCV. After this line, anything that starts with
# "cv2." is a tool from OpenCV.
import cv2

# A variable is a name for a value. Here "camera" is our name for the
# webcam. The 0 means "the first camera". If you plug in two cameras,
# the second one would be 1.
camera = cv2.VideoCapture(0)

# isOpened() answers True or False. "not" flips it, so this reads:
# "if the camera is NOT open, do the indented lines below".
# Indentation (the spaces at the start of a line) is how Python knows
# which lines belong to the if. It is part of the language, not decoration.
if not camera.isOpened():
    print("Could not open the camera. Is it plugged in? Try: ls /dev/video*")
    raise SystemExit(1)  # stop the program (1 means "something went wrong")

# Webcams need a moment to adjust their brightness, so the first few
# pictures are often dark. We read 10 frames and throw them away.
# "for _ in range(10)" means "repeat the indented line 10 times".
# The _ is a name for a value we do not care about.
for _ in range(10):
    camera.read()

# camera.read() gives back TWO things at once:
#   ok    -> True if the picture was taken, False if it failed
#   frame -> the picture itself
ok, frame = camera.read()

# Always give the camera back when you are finished with it.
camera.release()

if not ok:
    print("The camera opened but gave no picture.")
    raise SystemExit(1)

# A frame is a grid of pixels. Python stores it as a NumPy array.
# .shape tells you its size: (height, width, 3).
# The 3 is the number of color channels. IMPORTANT: OpenCV orders them
# Blue, Green, Red (BGR), not Red, Green, Blue.
print("Picture size (height, width, channels):", frame.shape)

# Save the picture to a file in the current folder.
cv2.imwrite("snapshot.jpg", frame)
print("Saved snapshot.jpg")

# TRY IT YOURSELF
# 1. Change the number 10 above to 1 and run again. Is the picture darker?
# 2. Print the color of the middle pixel by adding this line at the end:
#        h, w = frame.shape[:2]
#        print("Middle pixel (B, G, R):", frame[h // 2, w // 2])
#    Point the camera at something red. Which of the three numbers is biggest?
