import requests
import time
import config

_cache = {}
_last_fetch = 0

def get_weather():
    global _cache, _last_fetch

    if time.time() - _last_fetch < 300 and _cache:
        return _cache

    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?q={config.WEATHER_CITY}"
            f"&appid={config.WEATHER_API_KEY}"
            f"&units=metric"
        )
        r    = requests.get(url, timeout=5)
        data = r.json()

        _cache = {
            "temp":      f"{data['main']['temp']:.1f} C",
            "humidity":  f"{data['main']['humidity']}%",
            "wind":      f"{data['wind']['speed']} m/s",
            "condition": data['weather'][0]['main'],
            "city":      data['name'],
            "risk":      assess_risk(data),
        }
        _last_fetch = time.time()

    except Exception as e:
        print(f"[WEATHER ERROR] {e}")
        _cache = {
            "temp":      "N/A",
            "humidity":  "N/A",
            "wind":      "N/A",
            "condition": "Unavailable",
            "city":      config.WEATHER_CITY,
            "risk":      "UNKNOWN",
        }
    return _cache

def assess_risk(data):
    condition = data['weather'][0]['main'].lower()
    wind      = data['wind']['speed']
    humidity  = data['main']['humidity']

    if condition in ['thunderstorm', 'tornado']:
        return "CRITICAL"
    elif condition in ['rain', 'drizzle'] and wind > 10:
        return "HIGH"
    elif condition in ['rain', 'drizzle'] or wind > 8:
        return "MEDIUM"
    elif humidity > 85:
        return "LOW"
    else:
        return "NORMAL"