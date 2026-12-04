#!/usr/bin/env python3
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FB = "/dev/fb1"
W, H = 480, 320

BG = (20, 27, 38)
PANEL = (31, 42, 57)
ACCENT = (50, 155, 220)
WHITE = (235, 241, 247)
MUTED = (150, 165, 180)

font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
font = ImageFont.truetype(font_path, 17)
small = ImageFont.truetype(font_path, 12)
title = ImageFont.truetype(font_path, 25)

def draw_screen(step):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle((24, 35, 456, 285), radius=16, fill=PANEL)
    d.text((48, 65), "REGMON02", font=title, fill=WHITE)
    d.text((49, 112), "СИСТЕМА ЗАПУСКАЕТСЯ", font=font, fill=ACCENT)

    labels = [
        "Инициализация системы",
        "Подготовка дисплея",
        "Запуск интерфейса",
    ]

    for i, label in enumerate(labels):
        y = 158 + i * 31
        color = WHITE if i <= step else MUTED
        mark = "●" if i <= step else "○"
        d.text((53, y), mark, font=small, fill=ACCENT if i <= step else MUTED)
        d.text((75, y), label, font=small, fill=color)

    d.rounded_rectangle((48, 254, 432, 262), radius=4, fill=BG)
    progress = [0.25, 0.60, 1.00][step]
    d.rounded_rectangle(
        (48, 254, 48 + int(384 * progress), 262),
        radius=4, fill=ACCENT
    )

    rgb = np.asarray(img, dtype=np.uint8)
    r = rgb[:, :, 0].astype(np.uint16)
    g = rgb[:, :, 1].astype(np.uint16)
    b = rgb[:, :, 2].astype(np.uint16)
    pixels = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

    with open(FB, "wb") as f:
        f.write(pixels.astype("<u2", copy=False).tobytes())

if __name__ == "__main__":
    for step in range(3):
        draw_screen(step)
        time.sleep(1.5)
