"""vision.py - camera capture, color/shape detection, pixel <-> mm conversion."""
import threading
import time

import cv2
import numpy as np


class Camera:
    """Reads the webcam in a background thread; latest() returns the newest frame."""

    def __init__(self, index=0, width=640, height=480):
        self.cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.frame = None
        self.lock = threading.Lock()
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while self.running:
            ok, f = self.cap.read()
            if ok:
                with self.lock:
                    self.frame = f
            else:
                time.sleep(0.1)

    def latest(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def close(self):
        self.running = False
        self.cap.release()


def classify_shape(contour):
    peri = cv2.arcLength(contour, True)
    if peri == 0:
        return "other"
    n = len(cv2.approxPolyDP(contour, 0.04 * peri, True))
    circ = 4 * np.pi * cv2.contourArea(contour) / (peri * peri)
    if n == 3:
        return "triangle"
    if n == 4:
        return "square"
    if circ > 0.82:
        return "circle"
    return "other"


class Vision:
    def __init__(self, cfg):
        self.cfg = cfg
        self.H = None
        self.H_inv = None
        self.set_calibration(cfg["calibration"]["px"], cfg["calibration"]["mm"])

    # --------------------------------------------------------- calibration
    def set_calibration(self, px, mm):
        src = np.float32(px)
        dst = np.float32(mm)
        self.H = cv2.getPerspectiveTransform(src, dst)
        self.H_inv = np.linalg.inv(self.H)

    def px_to_mm(self, u, v):
        p = cv2.perspectiveTransform(np.float32([[[u, v]]]), self.H)[0][0]
        return float(p[0]), float(p[1])

    def mm_to_px(self, x, y):
        p = cv2.perspectiveTransform(np.float32([[[x, y]]]), self.H_inv)[0][0]
        return float(p[0]), float(p[1])

    # ------------------------------------------------------------ detection
    def detect(self, frame):
        """Return a list of {color, shape, px:(u,v), mm:(x,y), area, bbox}."""
        v = self.cfg["vision"]
        hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (5, 5), 0), cv2.COLOR_BGR2HSV)
        kernel = np.ones((5, 5), np.uint8)
        found = []
        for color, ranges in v["colors"].items():
            mask = np.zeros(hsv.shape[:2], np.uint8)
            for lo, hi in ranges:
                mask |= cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in contours:
                area = cv2.contourArea(c)
                if area < v["min_area"] or area > v["max_area"]:
                    continue
                m = cv2.moments(c)
                if m["m00"] == 0:
                    continue
                u, w = m["m10"] / m["m00"], m["m01"] / m["m00"]
                x, y = self.px_to_mm(u, w)
                found.append({"color": color, "shape": classify_shape(c),
                              "px": (u, w), "mm": (x, y), "area": area,
                              "bbox": cv2.boundingRect(c)})
        return found

    # ------------------------------------------------------------- drawing
    def annotate(self, frame, objects):
        out = frame.copy()
        for i, p in enumerate(self.cfg["calibration"]["px"]):
            cv2.circle(out, (int(p[0]), int(p[1])), 6, (255, 255, 255), 2)
            cv2.putText(out, str(i + 1), (int(p[0]) + 8, int(p[1]) - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        for o in objects:
            x, y, w, h = o["bbox"]
            cv2.rectangle(out, (x, y), (x + w, y + h), (255, 255, 255), 2)
            label = f"{o['color']} {o['shape']} ({o['mm'][0]:.0f},{o['mm'][1]:.0f})"
            cv2.putText(out, label, (x, max(12, y - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        return out
