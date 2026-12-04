import numpy as np
from PIL import Image, ImageDraw
import main

W, H = main.WIDTH, main.HEIGHT
CW = main.CONTENT_WIDTH

img = Image.new("RGB", (W, H), main.BG)
d = ImageDraw.Draw(img)

# Переключение панелей: предыдущая / выбранная / следующая
panel_buttons = [
    (8, 8, 140, 58, "ВСЕ КАМЕРЫ", "left"),
    (147, 8, 285, 58, "ДОМ", "center"),
    (292, 8, 424, 58, "УЛИЦА", "right"),
]

for x1, y1, x2, y2, label, direction in panel_buttons:
    active = direction == "center"

    fill = (35, 75, 108) if active else main.PANEL
    outline = main.ACCENT if active else (48, 62, 78)

    d.rounded_rectangle(
        (x1, y1, x2, y2),
        radius=8,
        fill=fill,
        outline=outline,
        width=2 if active else 1
    )

    if direction == "left":
        cx, cy = x1 + 16, (y1 + y2) // 2
        d.line((cx+4, cy-7, cx-4, cy), fill=main.WHITE, width=3)
        d.line((cx-4, cy, cx+4, cy+7), fill=main.WHITE, width=3)
        text_box = (x1+27, y1, x2-3, y2)

    elif direction == "right":
        cx, cy = x2 - 16, (y1 + y2) // 2
        d.line((cx-4, cy-7, cx+4, cy), fill=main.WHITE, width=3)
        d.line((cx+4, cy, cx-4, cy+7), fill=main.WHITE, width=3)
        text_box = (x1+3, y1, x2-27, y2)

    else:
        text_box = (x1+3, y1, x2-3, y2)

    main.centered(
        d, text_box, label,
        main.SMALL, main.WHITE
    )

# Камеры — три столбца
cameras = [
    "ДВОР", "СТОЛ", "ВХОД",
    "ГАРАЖ", "ГРИША", "БАССЕЙН",
    "УЛИЦА ВНИЗ", "УЛИЦА ВВЕРХ", "ЗА ДОМОМ",
    "ЗАЛ",
]

col_width = 133
col_gap = 6
row_height = 50
row_gap = 8
start_x = 8
start_y = 72

for i, name in enumerate(cameras):
    col = i % 3
    row = i // 3

    x1 = start_x + col * (col_width + col_gap)
    y1 = start_y + row * (row_height + row_gap)
    x2 = x1 + col_width
    y2 = y1 + row_height

    active = name == "ДВОР"

    fill = (35, 75, 108) if active else main.PANEL
    outline = main.ACCENT if active else (48, 62, 78)

    d.rounded_rectangle(
        (x1, y1, x2, y2),
        radius=8,
        fill=fill,
        outline=outline,
        width=2 if active else 1
    )

    main.centered(
        d, (x1+3, y1, x2-3, y2),
        name,
        main.SMALL,
        main.WHITE if active else main.MUTED
    )

# Правая навигация
main.PAGE = "viewpie"
main.draw_navigation(d)

# Вывод RGB565 на Waveshare
rgb = np.asarray(img, dtype=np.uint8)
r = rgb[:, :, 0].astype(np.uint16)
g = rgb[:, :, 1].astype(np.uint16)
b = rgb[:, :, 2].astype(np.uint16)
pixels = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

with open(main.FB, "wb") as f:
    f.write(pixels.astype("<u2", copy=False).tobytes())

print("Обновлённый макет Viewpie выведен на дисплей.")
