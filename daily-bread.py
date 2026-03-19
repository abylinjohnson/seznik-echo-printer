# bible_verse.py
import asyncio
import requests
from datetime import date
from PIL import Image, ImageDraw, ImageFont
from printer import SeznikPrinter

# ─────────────────────────────────────────────
# FETCH VERSE
# ─────────────────────────────────────────────
def get_daily_verse():
    """
    Fetches a true daily verse from bible-api.com.
    No API key needed, completely free.
    Falls back to labs.bible.org if first API fails.
    """

    # ── Option 1: bible-api.com ──────────────────
    # try:
    #     url = "https://bible-api.com/?random=verse"
    #     r = requests.get(url, timeout=10)
    #     data = r.json()
    #     text      = data["text"].strip().replace("\n", " ")
    #     reference = data["reference"]
    #     print(f"Source: bible-api.com")
    #     return text, reference
    # except Exception as e:
    #     print(f"bible-api.com failed: {e}, trying fallback...")

    # ── Option 2: labs.bible.org (fallback) ──────
    try:
        url = "https://labs.bible.org/api/?passage=random&type=json&formatting=plain"
        r = requests.get(url, timeout=10)
        data = r.json()[0]
        text      = data["text"].strip()
        reference = f"{data['bookname']} {data['chapter']}:{data['verse']}"
        print(f"Source: labs.bible.org")
        return text, reference
    except Exception as e:
        print(f"labs.bible.org failed: {e}, using hardcoded fallback...")

    # ── Hardcoded fallback (no internet needed) ───
    return (
        "For God so loved the world, that he gave his only begotten Son, "
        "that whosoever believeth in him should not perish, but have everlasting life.",
        "John 3:16"
    )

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

def wrap_text(text, font, draw, max_width):
    """Word wrap text to fit within max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines

def render_verse_image(verse_text, reference):
    """Render a beautifully formatted Bible verse as a printable image."""
    SCALE      = 2
    W          = 384 * SCALE
    PADDING    = 24 * SCALE
    MAX_WIDTH  = W - PADDING * 2

    # Fonts
    font_title   = find_font(22 * SCALE, bold=True)
    font_verse   = find_font(26 * SCALE, bold=False)
    font_ref     = find_font(28 * SCALE, bold=True)
    font_date    = find_font(18 * SCALE, bold=False)

    dummy_draw = ImageDraw.Draw(Image.new("L", (W, 10)))

    # Pre-wrap verse text
    verse_lines = wrap_text(verse_text, font_verse, dummy_draw, MAX_WIDTH)

    # Calculate total height
    title_h     = 30 * SCALE
    divider_h   = 20 * SCALE
    verse_lh    = 32 * SCALE
    ref_h       = 36 * SCALE
    date_h      = 24 * SCALE
    bottom_pad  = 24 * SCALE

    total_h = (
        PADDING + title_h + divider_h +
        len(verse_lines) * verse_lh + divider_h +
        ref_h + date_h + bottom_pad
    )

    img  = Image.new("L", (W, total_h), 255)
    draw = ImageDraw.Draw(img)

    y = PADDING

    # ── Title ──────────────────────────────────
    title = "*** DAILY BIBLE VERSE  ***"
    title_w = draw.textbbox((0, 0), title, font=font_title)[2]
    draw.text(((W - title_w) // 2, y), title, font=font_title, fill=0)
    y += title_h

    # ── Top divider ────────────────────────────
    draw.line([(PADDING, y + 6 * SCALE), (W - PADDING, y + 6 * SCALE)], fill=0, width=2 * SCALE)
    y += divider_h

    # ── Verse text ─────────────────────────────
    for line in verse_lines:
        draw.text((PADDING, y), line, font=font_verse, fill=0)
        y += verse_lh

    # ── Bottom divider ─────────────────────────
    draw.line([(PADDING, y + 4 * SCALE), (W - PADDING, y + 4 * SCALE)], fill=0, width=2 * SCALE)
    y += divider_h

    # ── Reference (right aligned) ──────────────
    ref_w = draw.textbbox((0, 0), f"— {reference}", font=font_ref)[2]
    draw.text((W - PADDING - ref_w, y), f"— {reference}", font=font_ref, fill=0)
    y += ref_h

    # ── Date (right aligned) ───────────────────
    today = date.today().strftime("%B %d, %Y")
    date_w = draw.textbbox((0, 0), today, font=font_date)[2]
    draw.text((W - PADDING - date_w, y), today, font=font_date, fill=0)

    # ── Downscale to printer width ─────────────
    final_h = total_h // SCALE
    img = img.resize((384, final_h), Image.LANCZOS)
    img = img.point(lambda p: 0 if p < 180 else 255).convert("1")

    return img


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
async def main():
    print("Fetching today's verse...")
    verse_text, reference = get_daily_verse()
    print(f"Verse: {reference}")
    print(f"Text: {verse_text[:60]}...")

    print("Rendering image...")
    img = render_verse_image(verse_text, reference)

    print("Printing...")
    printer = SeznikPrinter(energy=0xFF) 
    await printer.print(img, dither=False, threshold=180)
    print("Done!")


asyncio.run(main())