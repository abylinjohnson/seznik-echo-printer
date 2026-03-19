# todo_print.py
import asyncio
from datetime import date
from PIL import Image, ImageDraw, ImageFont
from printer import SeznikPrinter


# ─────────────────────────────────────────────
# FONTS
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


# ─────────────────────────────────────────────
# GET TODOS FROM USER
# ─────────────────────────────────────────────
def get_todos():
    print("\n┌─────────────────────────────┐")
    print("│       TO-DO LIST PRINTER    │")
    print("└─────────────────────────────┘")
    print("Enter your tasks one by one.")
    print("Press ENTER on empty line when done.\n")

    todos = []
    while True:
        task = input(f"  Task {len(todos) + 1}: ").strip()
        if not task:
            if not todos:
                print("  ⚠ Please enter at least one task.")
                continue
            break
        todos.append(task)

    # Optional: ask for a title
    print()
    title = input("  List title (press ENTER to skip): ").strip()
    if not title:
        title = "TO-DO LIST"

    return title.upper(), todos


# ─────────────────────────────────────────────
# RENDER IMAGE
# ─────────────────────────────────────────────
def wrap_text(text, font, draw, max_width):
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

def render_todo_image(title, todos):
    SCALE    = 2
    W        = 384 * SCALE
    PAD      = 24 * SCALE
    BOX_SIZE = 28 * SCALE
    BOX_PAD  = 16 * SCALE

    # Fonts
    f_title  = find_font(26 * SCALE, bold=True)
    f_date   = find_font(16 * SCALE, bold=False)
    f_task   = find_font(22 * SCALE, bold=False)
    f_count  = find_font(15 * SCALE, bold=False)

    # Heights
    title_h  = 38 * SCALE
    date_h   = 26 * SCALE
    div_h    = 20 * SCALE
    task_lh  = 32 * SCALE
    task_gap = 20 * SCALE
    bottom_h = 36 * SCALE

    dummy = ImageDraw.Draw(Image.new("L", (W, 10)))

    # Pre-wrap — correctly subtract checkbox + pad + prefix from max width
    wrapped_tasks = []
    for i, todo in enumerate(todos):
        prefix   = f""
        prefix_w = dummy.textbbox((0, 0), prefix, font=f_task)[2]
        # Available width = total - left pad - checkbox - gap between box and text - prefix
        max_w    = W - PAD - BOX_SIZE - BOX_PAD - prefix_w - PAD
        lines    = wrap_text(todo, f_task, dummy, max_w)
        wrapped_tasks.append((prefix, prefix_w, lines))

    # Calculate total height
    tasks_h = sum(
        max(len(lines) * task_lh, BOX_SIZE) + task_gap
        for _, _, lines in wrapped_tasks
    )

    total_h = PAD + title_h + date_h + div_h + tasks_h + div_h + bottom_h + PAD

    img  = Image.new("L", (W, total_h), 255)
    draw = ImageDraw.Draw(img)
    y    = PAD

    # ── Title ───────────────────────────────────
    tw = draw.textbbox((0, 0), title, font=f_title)[2]
    draw.text(((W - tw) // 2, y), title, font=f_title, fill=0)
    y += title_h

    # ── Date ────────────────────────────────────
    today = date.today().strftime("%A, %B %d %Y")
    dw = draw.textbbox((0, 0), today, font=f_date)[2]
    draw.text(((W - dw) // 2, y), today, font=f_date, fill=0)
    y += date_h

    # ── Divider ─────────────────────────────────
    draw.line([(PAD, y), (W - PAD, y)], fill=0, width=2 * SCALE)
    y += div_h

    # ── Tasks ────────────────────────────────────
    for prefix, prefix_w, lines in wrapped_tasks:
        task_h = max(len(lines) * task_lh, BOX_SIZE)

        # Checkbox vertically centered
        box_y = y + (task_h - BOX_SIZE) // 2
        draw.rectangle(
            [(PAD, box_y), (PAD + BOX_SIZE, box_y + BOX_SIZE)],
            outline=0,
            width=2 * SCALE
        )

        text_x     = PAD + BOX_SIZE + BOX_PAD
        continue_x = text_x + prefix_w  # continuation lines align under text

        for j, line in enumerate(lines):
            if j == 0:
                # First line: draw number prefix + text
                draw.text((text_x, y + j * task_lh), prefix + line, font=f_task, fill=0)
            else:
                # Continuation lines: indent to align under first line's text
                draw.text((continue_x, y + j * task_lh), line, font=f_task, fill=0)

        y += task_h + task_gap

    # ── Divider ─────────────────────────────────
    draw.line([(PAD, y), (W - PAD, y)], fill=0, width=2 * SCALE)
    y += div_h

    # ── Footer ──────────────────────────────────
    footer = f"{len(todos)} task{'s' if len(todos) > 1 else ''}  |  0 completed"
    fw = draw.textbbox((0, 0), footer, font=f_count)[2]
    draw.text(((W - fw) // 2, y), footer, font=f_count, fill=0)

    # ── Finalize ────────────────────────────────
    final_h = total_h // SCALE
    img = img.resize((384, final_h), Image.LANCZOS)
    img = img.point(lambda p: 0 if p < 220 else 255).convert("1")

    return img
# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
async def main():
    # Get tasks from user
    title, todos = get_todos()

    print(f"\n  ✓ {len(todos)} tasks collected")
    print("  Rendering image...")

    img = render_todo_image(title, todos)

    print("  Connecting to printer...")
    printer = SeznikPrinter(energy=0xFF)
    await printer.print(img, dither=False, threshold=220)
    print("\n  ✓ Printed successfully!")


asyncio.run(main())