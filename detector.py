from ultralytics import YOLO
import cv2
import numpy as np
import config

class SurvivorDetector:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
        self.confirm_count = 0

    def detect(self, frame):
        results = self.model(frame, verbose=False)[0]
        detections = []

        for box in results.boxes:
            cls   = int(box.cls[0])
            conf  = float(box.conf[0])
            label = self.model.names[cls]

            if label == "person" and conf >= config.CONFIDENCE_THRESHOLD:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append({
                    "label": "person",
                    "conf":  conf,
                    "box":   (x1, y1, x2, y2)
                })

        if detections:
            self.confirm_count += 1
        else:
            self.confirm_count = 0

        confirmed = self.confirm_count >= config.FRAMES_TO_CONFIRM
        fire      = detect_fire(frame)
        return detections, confirmed, fire

def detect_fire(frame):
    """Detect fire using color analysis — no extra model needed."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Fire color range in HSV
    lower1 = np.array([0,   120, 120])
    upper1 = np.array([15,  255, 255])
    lower2 = np.array([160, 120, 120])
    upper2 = np.array([180, 255, 255])

    mask1 = cv2.inRange(hsv, lower1, upper1)
    mask2 = cv2.inRange(hsv, lower2, upper2)
    mask  = cv2.bitwise_or(mask1, mask2)

    fire_pixels = cv2.countNonZero(mask)
    total       = frame.shape[0] * frame.shape[1]

    # Fire if more than 2% of frame is fire-colored
    return fire_pixels > (total * 0.02)