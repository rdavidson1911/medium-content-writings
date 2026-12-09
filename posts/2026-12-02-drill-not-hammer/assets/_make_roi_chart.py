"""ROI chart for Drill Medium post — Pillow only; numbers from ../roi_assumptions.yaml."""
from __future__ import annotations

from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
POST = HERE.parent
ASSUMPTIONS = POST / "roi_assumptions.yaml"
OUT = HERE / "cursor-roi-both-tools.png"

W, H = 1200, 560
BG = (247, 244, 239)
INK = (40, 40, 40)
MUTED = (80, 80, 80)
GREEN = (47, 93, 80)
TEAL = (91, 138, 122)
TERRA = (196, 92, 38)


def load_chart_inputs() -> tuple[list[str], list[float], list[str], list[float]]:
    data = yaml.safe_load(ASSUMPTIONS.read_text(encoding="utf-8"))
    chart = data["chart"]
    return (
        list(chart["left_labels"]),
        [float(v) for v in chart["left_values"]],
        list(chart["right_labels"]),
        [float(v) for v in chart["right_values"]],
    )


def main() -> None:
    left_labels, left_values, right_labels, right_values = load_chart_inputs()

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    try:
        font_title = ImageFont.truetype("segoeui.ttf", 28)
        font_h = ImageFont.truetype("segoeui.ttf", 20)
        font = ImageFont.truetype("segoeui.ttf", 16)
        font_sm = ImageFont.truetype("segoeui.ttf", 14)
    except OSError:
        font_title = font_h = font = font_sm = ImageFont.load_default()

    d.text(
        (40, 24),
        "Both tools, side by side — investment, not expense",
        fill=INK,
        font=font_title,
    )

    left = (40, 80, 580, 460)
    right = (620, 80, 1160, 460)
    d.rectangle(left, outline=(210, 205, 195), width=1)
    d.rectangle(right, outline=(210, 205, 195), width=1)

    d.text((60, 95), "Cursor at $60/mo", fill=INK, font=font_h)
    d.text((640, 95), "Bone-conduction headset ($129 / 2 yrs)", fill=INK, font=font_h)
    d.text((60, 125), "Hours saved / month to break even", fill=MUTED, font=font_sm)
    d.text((640, 125), "Cost per shift (20 shifts/mo model)", fill=MUTED, font=font_sm)

    def bars(panel_x, labels, values, colors, ymax, fmt):
        base_y = 420
        top_y = 160
        usable = base_y - top_y
        n = len(labels)
        gap = 40
        bar_w = 90
        total = n * bar_w + (n - 1) * gap
        start = panel_x + (520 - total) // 2
        d.line(
            (panel_x + 30, base_y, panel_x + 490, base_y),
            fill=(180, 175, 165),
            width=2,
        )
        for i, (lab, val, col) in enumerate(zip(labels, values, colors)):
            x0 = start + i * (bar_w + gap)
            h = int((val / ymax) * usable)
            y0 = base_y - h
            d.rectangle((x0, y0, x0 + bar_w, base_y), fill=col)
            label = fmt(val)
            tw = d.textlength(label, font=font)
            d.text((x0 + (bar_w - tw) / 2, y0 - 28), label, fill=INK, font=font)
            lw = d.textlength(lab, font=font_sm)
            d.text(
                (x0 + (bar_w - lw) / 2, base_y + 10),
                lab,
                fill=MUTED,
                font=font_sm,
            )

    bars(
        40,
        left_labels,
        left_values,
        [GREEN, TERRA],
        5.5,
        lambda v: f"{int(v)} hrs",
    )
    bars(
        620,
        right_labels,
        right_values,
        [GREEN, TEAL, TERRA],
        8.0,
        lambda v: f"${v:.2f}",
    )

    footer = (
        "Neither number is the point. What matters is what each tool lets you "
        "build, learn, and do every day."
    )
    fw = d.textlength(footer, font=font_sm)
    d.text(((W - fw) / 2, 500), footer, fill=MUTED, font=font_sm)

    img.save(OUT, "PNG")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
