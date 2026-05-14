import requests
import cv2
import os
from datetime import datetime
import config

def send_alert(frame, twin_map):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    combined  = cv2.hconcat([frame, twin_map])

    # Save to a fixed filename instead of temp file
    filepath = "alert_snapshot.jpg"
    cv2.imwrite(filepath, combined)

    caption = (
        f"🚨 *SURVIVOR DETECTED*\n"
        f"━━━━━━━━━━━━━━━\n"
        f"🕐 Time: `{timestamp}`\n"
        f"⚠️ Danger Level: *HIGH*\n"
        f"📍 Zone: Check snapshot\n"
        f"━━━━━━━━━━━━━━━\n"
        f"✅ Awaiting human verification"
    )

    try:
        with open(filepath, "rb") as photo:
            response = requests.post(
                f"https://api.telegram.org/bot"
                f"{config.TELEGRAM_BOT_TOKEN}/sendPhoto",
                data={
                    "chat_id":    config.TELEGRAM_CHAT_ID,
                    "caption":    caption,
                    "parse_mode": "Markdown"
                },
                files={"photo": photo},
                timeout=10
            )
        if response.status_code == 200:
            print(f"[✅ ALERT SENT] {timestamp}")
        else:
            print(f"[❌ FAILED] {response.text}")
    except Exception as e:
        print(f"[❌ ERROR] {e}")