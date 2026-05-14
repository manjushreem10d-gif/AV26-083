# ══════════════════════════════════════════
# ══════════════════════════════════════════
#   SENTINELTWIN AI — CONFIGURATION
# ══════════════════════════════════════════

# ── TELEGRAM ──────────────────────────────
TELEGRAM_BOT_TOKEN = "8834713039:AAEzMlAws2TqqPJDGuTKhGsJzEek8CaTJsk"
TELEGRAM_CHAT_ID   = "1765999780"

# ── CAMERA ────────────────────────────────

# ESP32-CAM Stream
CAMERA_INDEX = "http://10.31.41.27:81/stream"

# Example backup:
# CAMERA_INDEX = "http://192.168.1.105:81/stream"

# Laptop webcam:
# CAMERA_INDEX = 0

# ── DETECTION ─────────────────────────────
CONFIDENCE_THRESHOLD = 0.45
FRAMES_TO_CONFIRM    = 3

# ── GRID MAP ──────────────────────────────
GRID_ROWS = 2
GRID_COLS = 2

# ── ALERT ─────────────────────────────────
ALERT_COOLDOWN = 30

# ── WEATHER ───────────────────────────────
WEATHER_API_KEY = "aecedefaf58b967aaaeac18eb2b5b40e"
WEATHER_CITY    = "Bengaluru"