from flask import Flask, render_template, Response, jsonify
import cv2
import time
import numpy as np
from datetime import datetime
from detector import SurvivorDetector
from twin_map import draw_twin_map
from telegram_alert import send_alert
from weather import get_weather
import config
import threading

app = Flask(__name__)

# ──────────────────────────────────────────
# CAMERA SETUP
# ──────────────────────────────────────────

print("[INFO] Connecting camera...")

cap = cv2.VideoCapture(config.CAMERA_INDEX)

time.sleep(2)

if not cap.isOpened():
    print("[WARNING] ESP32-CAM failed")
    print("[INFO] Switching to webcam")
    cap = cv2.VideoCapture(0)
    time.sleep(2)

if not cap.isOpened():
    print("[ERROR] No camera available")
else:
    print("[SUCCESS] Camera connected")

cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# ──────────────────────────────────────────
# GLOBALS
# ──────────────────────────────────────────

detector = SurvivorDetector()

last_alert = 0
alert_count = 0
survivor_count = 0

weather_data = {}
weather_timer = 0

system_logs = []
current_dets = []

is_confirmed = False
is_fire = False

# ✅ FIX: shared frame (IMPORTANT)
latest_frame = None
frame_lock = threading.Lock()

lock = threading.Lock()

# ──────────────────────────────────────────
# LOG SYSTEM
# ──────────────────────────────────────────

def add_log(msg):
    ts = datetime.now().strftime("%H:%M:%S")

    with lock:
        system_logs.append(f"[{ts}] {msg}")
        if len(system_logs) > 30:
            system_logs.pop(0)

# ──────────────────────────────────────────
# LIVE HUD
# ──────────────────────────────────────────

def draw_live(frame, detections, confirmed):

    FONT = cv2.FONT_HERSHEY_SIMPLEX
    FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX

    C_GREEN = (0, 210, 100)
    C_ACCENT = (0, 180, 255)
    C_WHITE = (240, 240, 240)

    for det in detections:
        x1, y1, x2, y2 = det["box"]

        cv2.rectangle(frame, (x1, y1), (x2, y2), C_GREEN, 2)

        label = f"SURVIVOR {det['conf']:.0%}"

        lw, lh = cv2.getTextSize(label, FONT, 0.5, 1)[0]

        cv2.rectangle(frame, (x1, y1 - lh - 10), (x1 + lw + 4, y1), C_GREEN, -1)

        cv2.putText(frame, label, (x1 + 2, y1 - 4), FONT, 0.5, (0, 0, 0), 1)

    if confirmed:
        h, w = frame.shape[:2]
        overlay = frame.copy()

        cv2.rectangle(overlay, (0, h//2 - 28), (w, h//2 + 28), (0, 0, 180), -1)

        cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

        cv2.putText(frame, "!! SURVIVOR CONFIRMED !!",
                    (w//2 - 170, h//2 + 10),
                    FONT_BOLD, 0.7, C_WHITE, 2)

    status = "SURVIVOR CONFIRMED!" if confirmed else "SCANNING..."
    color = (0, 0, 255) if confirmed else (0, 255, 255)

    cv2.putText(frame, status, (10, 28), FONT, 0.75, color, 2)

    ts = datetime.now().strftime("%H:%M:%S")
    h, w = frame.shape[:2]

    cv2.putText(frame, ts, (10, h - 10),
                FONT, 0.45, (180, 180, 180), 1)

    return frame

# ──────────────────────────────────────────
# LIVE STREAM (ONLY CAMERA READER)
# ──────────────────────────────────────────

def generate_live():

    global current_dets, is_confirmed, is_fire
    global latest_frame, last_alert, alert_count, survivor_count

    add_log("System initialized")
    add_log("SentinelTwin AI ONLINE")

    while True:

        ret, raw = cap.read()
        if not ret:
            continue

        cap.grab()
        cap.grab()

        frame = cv2.resize(raw, (480, 320))

        detections, confirmed, fire = detector.detect(frame)

        if fire:
            add_log("FIRE DETECTED!")

        with lock:
            current_dets = detections
            is_confirmed = confirmed
            is_fire = fire
            survivor_count = len(detections)

        # ✅ SAVE FRAME ONLY ONCE (FIX)
        with frame_lock:
            latest_frame = frame.copy()

        # ALERT SYSTEM
        if confirmed and (time.time() - last_alert > config.ALERT_COOLDOWN):

            twin = draw_twin_map(frame, detections, fire)
            send_alert(frame.copy(), twin.copy())

            last_alert = time.time()
            alert_count += 1

            add_log("SURVIVOR CONFIRMED - ALERT SENT")

        live = draw_live(frame.copy(), detections, confirmed)

        _, buffer = cv2.imencode('.jpg', live)

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            buffer.tobytes() +
            b'\r\n'
        )

        time.sleep(0.02)

# ──────────────────────────────────────────
# TWIN STREAM (USES SHARED FRAME)
# ──────────────────────────────────────────

def generate_twin():

    global is_fire

    while True:

        with frame_lock:

            if latest_frame is None:
                continue

            frame = latest_frame.copy()

        with lock:
            dets = list(current_dets)
            fire = is_fire

        twin = draw_twin_map(frame, dets, fire)
        twin = cv2.resize(twin, (480, 320))

        _, buffer = cv2.imencode('.jpg', twin)

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            buffer.tobytes() +
            b'\r\n'
        )

        time.sleep(0.03)

# ──────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_live(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/twin_feed')
def twin_feed():
    return Response(generate_twin(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():

    global weather_data, weather_timer

    if time.time() - weather_timer > 300 or not weather_data:
        weather_data = get_weather()
        weather_timer = time.time()

    with lock:
        logs = list(system_logs)
        dets = len(current_dets)
        conf = is_confirmed

    return jsonify({
        "survivors": dets,
        "confirmed": conf,
        "alerts": alert_count,
        "weather": weather_data,
        "logs": logs[-10:],
        "time": datetime.now().strftime("%H:%M:%S"),
        "date": datetime.now().strftime("%d %b %Y"),
    })

# ──────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────

if __name__ == '__main__':
    add_log("Initializing SentinelTwin AI...")

    app.run(
        debug=False,
        threaded=True
    )