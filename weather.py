# weather.py
import asyncio
import requests
from datetime import date
from PIL import Image, ImageDraw, ImageFont
from printer import SeznikPrinter

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
# Bangalore
LATITUDE  = 12.9716
LONGITUDE = 77.5946
CITY_NAME = "Bangalore"

# ─────────────────────────────────────────────
# FETCH WEATHER
# ─────────────────────────────────────────────
def get_weather():
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={LATITUDE}&longitude={LONGITUDE}"
        f"&current=temperature_2m,apparent_temperature,relative_humidity_2m,"
        f"wind_speed_10m,weather_code,precipitation"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,"
        f"sunrise,sunset,uv_index_max"
        f"&timezone=Asia/Kolkata"
        f"&forecast_days=1"
    )

    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        current = data["current"]
        daily   = data["daily"]

        return {
            "temp":       round(current["temperature_2m"]),
            "feels_like": round(current["apparent_temperature"]),
            "humidity":   current["relative_humidity_2m"],
            "wind":       round(current["wind_speed_10m"]),
            "condition":  weather_code_to_text(current["weather_code"]),
            "icon":       weather_code_to_icon(current["weather_code"]),
            "temp_max":   round(daily["temperature_2m_max"][0]),
            "temp_min":   round(daily["temperature_2m_min"][0]),
            "rain":       daily["precipitation_sum"][0],
            "sunrise":    daily["sunrise"][0].split("T")[1],
            "sunset":     daily["sunset"][0].split("T")[1],
            "uv_index":   daily["uv_index_max"][0],
        }
    except Exception as e:
        print(f"Weather API error: {e}")
        return None

def weather_code_to_text(code):
    codes = {
        0:  "Clear Sky",
        1:  "Mainly Clear",  2:  "Partly Cloudy",  3:  "Overcast",
        45: "Foggy",         48: "Icy Fog",
        51: "Light Drizzle", 53: "Drizzle",         55: "Heavy Drizzle",
        61: "Light Rain",    63: "Rain",             65: "Heavy Rain",
        71: "Light Snow",    73: "Snow",             75: "Heavy Snow",
        80: "Rain Showers",  81: "Showers",          82: "Heavy Showers",
        95: "Thunderstorm",  96: "Thunderstorm",     99: "Thunderstorm",
    }
    return codes.get(code, "Unknown")

def weather_code_to_icon(code):
    if code == 0:                                    return "[SUN]"
    elif code in [1, 2]:                             return "[CLOUD]"
    elif code == 3:                                  return "[OVERCAST]"
    elif code in [45, 48]:                           return "[FOG]"
    elif code in [51,53,55,61,63,65,80,81,82]:       return "[RAIN]"
    elif code in [71, 73, 75]:                       return "[SNOW]"
    elif code in [95, 96, 99]:                       return "[STORM]"
    else:                                            return "[?]"


# ─────────────────────────────────────────────
# RENDER IMAGE
# ─────────────────────────────────────────────
def find_font(size, bold=False):
    candidates = [
        f"C:/Windows/Fonts/{'arialbd' if bold else 'arial'}.ttf",
        f"C:/Windows/Fonts/{'calibrib' if bold else 'calibri'}.ttf",
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf",
        f"/usr/share/fonts/truetype/liberation/LiberationSans{'-Bold' if bold else ''}.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except:
            continue
    return ImageFont.load_default()

def draw_divider(draw, y, padding, width, scale):
    draw.line(
        [(padding, y), (width - padding, y)],
        fill=0,
        width=2 * scale
    )
    return y + 16 * scale

def render_weather_image(w):
    SCALE  = 2
    W      = 384 * SCALE
    PAD    = 20 * SCALE
    ROW_GAP = 30 * SCALE   # ← gap between label and value rows

    # Fonts
    f_title = find_font(20 * SCALE, bold=True)
    f_city  = find_font(30 * SCALE, bold=True)
    f_temp  = find_font(52 * SCALE, bold=True)
    f_cond  = find_font(22 * SCALE, bold=False)
    f_label = find_font(18 * SCALE, bold=True)
    f_value = find_font(18 * SCALE, bold=False)

    # Section heights
    title_h = 32 * SCALE
    city_h  = 48 * SCALE
    temp_h  = 80 * SCALE
    cond_h  = 36 * SCALE
    div_h   = 20 * SCALE
    row_h   = 26 * SCALE   # label height
    val_h   = 26 * SCALE   # value height
    sec_gap = ROW_GAP      # gap between label+value and next row

    # 2 sections of 2 rows each, separated by a divider
    sections_h = (row_h + val_h + sec_gap) * 2

    total_h = (
        PAD +
        title_h + city_h + temp_h + cond_h +
        div_h + sections_h +
        div_h + sections_h +
        PAD
    )

    img  = Image.new("L", (W, total_h), 255)
    draw = ImageDraw.Draw(img)
    y    = PAD

    # ── Date ────────────────────────────────────
    today = date.today().strftime("%A, %B %d %Y")
    tw = draw.textbbox((0, 0), today, font=f_title)[2]
    draw.text(((W - tw) // 2, y), today, font=f_title, fill=0)
    y += title_h

    # ── City ────────────────────────────────────
    cw = draw.textbbox((0, 0), CITY_NAME, font=f_city)[2]
    draw.text(((W - cw) // 2, y), CITY_NAME, font=f_city, fill=0)
    y += city_h

    # ── Temperature ─────────────────────────────
    temp_str = f"{w['temp']}°C"
    tmw = draw.textbbox((0, 0), temp_str, font=f_temp)[2]
    draw.text(((W - tmw) // 2, y), temp_str, font=f_temp, fill=0)
    y += temp_h

    # ── Condition ───────────────────────────────
    cond_str = f"{w['icon']}  {w['condition']}"
    cnw = draw.textbbox((0, 0), cond_str, font=f_cond)[2]
    draw.text(((W - cnw) // 2, y), cond_str, font=f_cond, fill=0)
    y += cond_h

    # ── Divider ─────────────────────────────────
    y = draw_divider(draw, y, PAD, W, SCALE)

    # ── Feels Like | Humidity ───────────────────
    draw.text((PAD,     y), "Feels Like", font=f_label, fill=0)
    draw.text((W // 2,  y), "Humidity",   font=f_label, fill=0)
    y += row_h
    draw.text((PAD,     y), f"{w['feels_like']}°C", font=f_value, fill=0)
    draw.text((W // 2,  y), f"{w['humidity']}%",    font=f_value, fill=0)
    y += val_h + ROW_GAP

    # ── Wind | Rain ─────────────────────────────
    draw.text((PAD,     y), "Wind",  font=f_label, fill=0)
    draw.text((W // 2,  y), "Rain",  font=f_label, fill=0)
    y += row_h
    draw.text((PAD,     y), f"{w['wind']} km/h", font=f_value, fill=0)
    draw.text((W // 2,  y), f"{w['rain']} mm",   font=f_value, fill=0)
    y += val_h + ROW_GAP

    # ── Divider ─────────────────────────────────
    y = draw_divider(draw, y, PAD, W, SCALE)

    # ── High | Low ──────────────────────────────
    draw.text((PAD,     y), "High", font=f_label, fill=0)
    draw.text((W // 2,  y), "Low",  font=f_label, fill=0)
    y += row_h
    draw.text((PAD,     y), f"{w['temp_max']}°C", font=f_value, fill=0)
    draw.text((W // 2,  y), f"{w['temp_min']}°C", font=f_value, fill=0)
    y += val_h + ROW_GAP

    # ── Sunrise | Sunset ────────────────────────
    draw.text((PAD,     y), "Sunrise", font=f_label, fill=0)
    draw.text((W // 2,  y), "Sunset",  font=f_label, fill=0)
    y += row_h
    draw.text((PAD,     y), w['sunrise'], font=f_value, fill=0)
    draw.text((W // 2,  y), w['sunset'],  font=f_value, fill=0)
    y += val_h + ROW_GAP

    # ── Finalize ────────────────────────────────
    final_h = total_h // SCALE
    img = img.resize((384, final_h), Image.LANCZOS)
    img = img.point(lambda p: 0 if p < 220 else 255).convert("1")

    return img


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
async def main():
    print("Fetching weather...")
    weather = get_weather()

    if not weather:
        print("Failed to fetch weather. Aborting.")
        return

    print(f"{weather['temp']}°C — {weather['condition']}")

    print("Rendering image...")
    img = render_weather_image(weather)

    print("Printing...")
    printer = SeznikPrinter(energy=0xFF)
    await printer.print(img, dither=False, threshold=220)
    print("Done!")


asyncio.run(main())