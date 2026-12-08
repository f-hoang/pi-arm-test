#!/usr/bin/env python3
"""
Minimal, safe servo control for the Waveshare "Robot Arm for Pi"
(Servo Driver HAT = PCA9685 over I2C, default address 0x40).

UNTESTED ON HARDWARE. The channel numbers, angle limits and home pose below
are PLACEHOLDERS. Run `probe` on each channel first and fix JOINTS.

Setup on the Pi:
    sudo raspi-config        # Interface Options -> I2C -> enable
    pip install adafruit-circuitpython-servokit
    i2cdetect -y 1           # should show 0x40 (and 0x70)

Usage:
    python3 arm.py probe 0   # wiggle channel 0 by +/-10 deg around 90
    python3 arm.py home      # slowly move all joints to HOME
    python3 arm.py demo      # small pose sequence (after you set limits)
"""
import sys
import time

from adafruit_servokit import ServoKit

# name: (pca9685 channel, min_deg, max_deg, home_deg)
# Fill in after probing. Keep limits tight at first.
JOINTS = {
    "base":     (0, 20, 160, 90),
    "shoulder": (1, 40, 140, 90),
    "elbow":    (2, 40, 140, 90),
    "gripper":  (3, 60, 120, 90),   # which angle = open/closed: find out
}

PULSE_MIN_US = 500     # MG996R / MG90S are usually fine 500-2500; tighten if it buzzes at ends
PULSE_MAX_US = 2500
STEP_DEG = 0.5         # smoothing step size
STEP_DELAY_S = 0.02    # time between steps -> ~50 deg/s


class Arm:
    def __init__(self):
        self.kit = ServoKit(channels=16)
        self.pos = {}
        for name, (ch, lo, hi, home) in JOINTS.items():
            s = self.kit.servo[ch]
            s.actuation_range = 180
            s.set_pulse_width_range(PULSE_MIN_US, PULSE_MAX_US)
            self.pos[name] = None  # unknown until first command

    def _clamp(self, name, deg):
        _, lo, hi, _ = JOINTS[name]
        return max(lo, min(hi, deg))

    def set_joint(self, name, deg):
        """Move one joint immediately (use move_to for smooth motion)."""
        deg = self._clamp(name, deg)
        self.kit.servo[JOINTS[name][0]].angle = deg
        self.pos[name] = deg

    def move_to(self, **targets):
        """Smoothly move several joints at once, e.g. move_to(base=100, elbow=70)."""
        targets = {n: self._clamp(n, d) for n, d in targets.items()}
        # First ever command for a joint can't be interpolated (position unknown).
        # Start the arm physically near HOME so this snap is small.
        for n in targets:
            if self.pos[n] is None:
                self.set_joint(n, JOINTS[n][3])
                time.sleep(0.3)
        steps = max(int(abs(targets[n] - self.pos[n]) / STEP_DEG) for n in targets)
        start = dict(self.pos)
        for i in range(1, steps + 1):
            f = i / steps
            for n, t in targets.items():
                self.set_joint(n, start[n] + (t - start[n]) * f)
            time.sleep(STEP_DELAY_S)

    def home(self):
        self.move_to(**{n: v[3] for n, v in JOINTS.items()})

    def release(self):
        """Stop sending pulses (servos go limp). Beware: arm may drop."""
        for ch, *_ in JOINTS.values():
            self.kit.servo[ch].angle = None


def probe(channel, center=90, span=10):
    kit = ServoKit(channels=16)
    s = kit.servo[channel]
    s.actuation_range = 180
    s.set_pulse_width_range(PULSE_MIN_US, PULSE_MAX_US)
    print(f"Channel {channel}: watch which joint moves, and which direction is +.")
    for target in (center, center + span, center - span, center):
        print(f"  -> {target} deg")
        s.angle = target
        time.sleep(1.0)
    s.angle = None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "probe":
        probe(int(sys.argv[2]))
    elif cmd == "home":
        Arm().home()
    elif cmd == "demo":
        a = Arm()
        a.home()
        a.move_to(base=110)
        a.move_to(shoulder=110, elbow=70)
        a.move_to(gripper=70)
        a.move_to(gripper=110)
        a.home()
    else:
        print(__doc__)
