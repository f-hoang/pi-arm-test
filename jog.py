"""jog.py - move ONE servo channel to angles you type, slowly.

Usage:  python3 jog.py 3
Then type an angle (e.g. 100) and press Enter. Type q to quit.

Assumes the arm is sitting at the 90-degree pose when you start,
because the servo jumps to 90 the moment the script begins.
Angles are limited to 45..135 to protect the arm.
"""
import sys
import time
from adafruit_servokit import ServoKit

MIN_DEG, MAX_DEG = 45, 135
STEP_DEG = 0.5
STEP_DELAY_S = 0.02

if len(sys.argv) != 2 or not sys.argv[1].isdigit():
    sys.exit("Usage: python3 jog.py <channel 0-3>")
ch = int(sys.argv[1])

kit = ServoKit(channels=16)
servo = kit.servo[ch]
servo.actuation_range = 180
servo.set_pulse_width_range(500, 2500)

current = 90.0
servo.angle = current
print(f"Channel {ch} at {current:.0f} deg. Type an angle {MIN_DEG}-{MAX_DEG}, or q.")

while True:
    text = input("angle> ").strip().lower()
    if text in ("q", "quit", "exit"):
        break
    try:
        target = float(text)
    except ValueError:
        print("  Type a number or q.")
        continue
    target = max(MIN_DEG, min(MAX_DEG, target))
    step = STEP_DEG if target > current else -STEP_DEG
    while abs(target - current) > STEP_DEG:
        current += step
        servo.angle = current
        time.sleep(STEP_DELAY_S)
    current = target
    servo.angle = current
    print(f"  now at {current:.0f} deg")

servo.angle = None  # stop sending pulses so the servo relaxes
print("Done.")
