import cv2
import time
import numpy as np
from datetime import datetime
from detector import SurvivorDetector
from twin_map import draw_twin_map
from telegram_alert import send_alert
import config

FONT      = cv2.FONT_HERSHEY_SIMPLEX
FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX
C_ACCENT  = (0,   180, 255)
C_WHITE   = (240, 240, 240)
C_DARK    = (15,  15,  20 )
C_GREEN   = (0,   210, 100)
C_RED     = (0,   40,  220)

def draw_header(canvas, W, alert_active):
    cv2.rectangle(canvas, (0,0), (W, 60), (18,18,26), -1)
    cv2.rectangle(canvas, (0,58), (W,60), C_ACCENT, -1)
    cv2.putText(canvas, "RESCUE AI",
                (18, 40), FONT_BOLD, 1.0, C_ACCENT, 2)
    cv2.putText(canvas, "  |  DISASTER RESPONSE SYSTEM",
                (155, 40), FONT, 0.55, (160,160,180), 1)
    ts = datetime.now().strftime("%H:%M:%S   %d %b %Y")
    cv2.putText(canvas, ts,
                (W//2 - 120, 40), FONT, 0.6, C_WHITE, 1)
    status = "!! ALERT ACTIVE" if alert_active else "  SCANNING"
    color  = (0,60,255) if alert_active else (40,120,40)
    tw     = cv2.getTextSize(status, FONT_BOLD, 0.55, 1)[0][0]
    px     = W - tw - 36
    cv2.rectangle(canvas, (px-8,14), (W-12,46), color, -1)
    cv2.putText(canvas, status, (px,37), FONT_BOLD, 0.55, C_WHITE, 1)

def draw_footer(canvas, W, H, detections, fps, alert_count):
    cv2.rectangle(canvas, (0, H-44), (W,H), (18,18,26), -1)
    cv2.rectangle(canvas, (0, H-44), (W, H-42), C_ACCENT, -1)
    info = [
        f"FPS: {fps:.0f}",
        f"SURVIVORS: {len(detections)}",
        f"ALERTS SENT: {alert_count}",
        f"MODEL: YOLOv8n",
        f"INPUT: WEBCAM",
    ]
    x = 18
    for item in info:
        cv2.putText(canvas, item, (x, H-14),
                    FONT, 0.47, (160,160,180), 1)
        x += 200

def draw_live_overlay(frame, detections, confirmed):
    h, w = frame.shape[:2]

    for det in detections:
        x1, y1, x2, y2 = det["box"]
        cv2.rectangle(frame, (x1-2,y1-2), (x2+2,y2+2), (0,80,0), 1)
        cv2.rectangle(frame, (x1,y1), (x2,y2), C_GREEN, 2)
        label = f" SURVIVOR {det['conf']:.0%} "
        lw, lh = cv2.getTextSize(label, FONT, 0.5, 1)[0]
        cv2.rectangle(frame, (x1, y1-lh-10),
                     (x1+lw+4, y1), C_GREEN, -1)
        cv2.putText(frame, label, (x1+2, y1-4),
                    FONT, 0.5, (0,0,0), 1)

    if confirmed:
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h//2-28),
                     (w, h//2+28), (0,0,180), -1)
        cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
        cv2.putText(frame, "!! SURVIVOR CONFIRMED — ALERT SENT !!",
                    (w//2-220, h//2+10),
                    FONT_BOLD, 0.7, C_WHITE, 2)

    status     = "SURVIVOR CONFIRMED!" if confirmed else "SCANNING..."
    status_col = (0,0,255) if confirmed else (0,255,255)
    cv2.putText(frame, status, (10,30),
                FONT, 0.8, status_col, 2)

    ts = datetime.now().strftime("%H:%M:%S")
    cv2.putText(frame, ts, (10, h-10),
                FONT, 0.5, (200,200,200), 1)

    blen = 22
    for (bx,by) in [(0,0),(w-blen,0),(0,h-blen),(w-blen,h-blen)]:
        cv2.line(frame, (bx,by), (bx+blen,by), C_ACCENT, 2)
        cv2.line(frame, (bx,by), (bx,by+blen), C_ACCENT, 2)

    return frame

# ── INIT ──────────────────────────────────
detector    = SurvivorDetector()
cap         = cv2.VideoCapture(config.CAMERA_INDEX)
last_alert  = 0
alert_count = 0
prev_time   = time.time()

FEED_W, FEED_H = 640, 400
PAD            = 10
HEADER_H       = 60
FOOTER_H       = 44
LABEL_H        = 28
TOTAL_W        = FEED_W * 2 + PAD * 3
TOTAL_H        = HEADER_H + LABEL_H + FEED_H + PAD + FOOTER_H

print("=" * 50)
print("  RESCUE AI — DISASTER RESPONSE SYSTEM")
print("  Press Q to quit")
print("=" * 50)

while True:
    ret, raw = cap.read()
    if not ret:
        print("[ERROR] Cannot read webcam.")
        break

    frame = cv2.resize(raw, (FEED_W, FEED_H))
    detections, confirmed = detector.detect(frame)
    fps = 1.0 / (time.time() - prev_time + 1e-6)
    prev_time = time.time()

    live = draw_live_overlay(frame.copy(), detections, confirmed)
    twin = draw_twin_map(frame, detections)
    twin = cv2.resize(twin, (FEED_W, FEED_H))

    alert_active = False
    if confirmed and (time.time() - last_alert > config.ALERT_COOLDOWN):
        send_alert(live.copy(), twin.copy())
        last_alert   = time.time()
        alert_count += 1
        alert_active = True

    if time.time() - last_alert < 3:
        alert_active = True

    canvas = np.full((TOTAL_H, TOTAL_W, 3), C_DARK, dtype=np.uint8)

    draw_header(canvas, TOTAL_W, alert_active)

    y_label = HEADER_H
    cv2.rectangle(canvas, (PAD, y_label),
                 (PAD+FEED_W, y_label+LABEL_H), (28,28,38), -1)
    cv2.putText(canvas, "LIVE FEED  / Real-time Camera Input",
                (PAD+10, y_label+18), FONT, 0.48, (160,160,180), 1)
    cv2.rectangle(canvas, (PAD*2+FEED_W, y_label),
                 (PAD*2+FEED_W*2, y_label+LABEL_H), (28,28,38), -1)
    cv2.putText(canvas, "DIGITAL TWIN  / Situational Awareness Map",
                (PAD*2+FEED_W+10, y_label+18), FONT, 0.48, (160,160,180), 1)

    y_feed = HEADER_H + LABEL_H
    canvas[y_feed:y_feed+FEED_H, PAD:PAD+FEED_W] = live
    canvas[y_feed:y_feed+FEED_H,
           PAD*2+FEED_W:PAD*2+FEED_W*2] = twin

    cv2.rectangle(canvas, (PAD,y_feed),
                 (PAD+FEED_W, y_feed+FEED_H), C_ACCENT, 1)
    cv2.rectangle(canvas, (PAD*2+FEED_W, y_feed),
                 (PAD*2+FEED_W*2, y_feed+FEED_H), C_ACCENT, 1)

    draw_footer(canvas, TOTAL_W, TOTAL_H,
                detections, fps, alert_count)

    cv2.imshow("RESCUE AI — Disaster Response System", canvas)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("System shut down.")