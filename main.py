#!/usr/bin/env python3
import os
import struct
import time
import subprocess
import threading
import glob
import numpy as np
from array import array
from PIL import Image, ImageDraw, ImageFont
from modules.system_stats import get_stats, get_network_info, get_wifi_networks

WIDTH = 480
HEIGHT = 320
NAV_WIDTH = 48
CONTENT_WIDTH = WIDTH - NAV_WIDTH
FB = "/dev/fb1"
TOUCH = None

def resolve_touch_device():
    override = os.environ.get("WALLVISION_MONITOR_TOUCH_DEVICE")
    if override:
        if not os.path.exists(override):
            raise RuntimeError(f"Configured touchscreen device does not exist: {override}")
        return override

    sysfs_root = os.environ.get("WALLVISION_MONITOR_SYSFS_ROOT", "/sys/class/input")
    device_root = os.environ.get("WALLVISION_MONITOR_DEV_ROOT", "/dev/input")
    matches = []
    markers = ("ads7846", "touchscreen", "ft5", "goodix", "stmpe", "ili")
    for name_path in glob.glob(os.path.join(sysfs_root, "event*", "device", "name")):
        try:
            with open(name_path, "r", encoding="utf-8", errors="replace") as source:
                name = source.read().strip()
        except OSError:
            continue
        lowered = name.lower()
        if "touchpad" in lowered or not any(marker in lowered for marker in markers):
            continue
        event_name = name_path.split(os.sep)[-3]
        device_path = os.path.join(device_root, event_name)
        if not os.path.exists(device_path):
            continue
        priority = 0 if "ads7846" in lowered else (1 if "touchscreen" in lowered else 2)
        matches.append((priority, event_name, device_path))
    if not matches:
        raise RuntimeError(
            "Touchscreen not found. Set WALLVISION_MONITOR_TOUCH_DEVICE to a stable /dev/input/by-path device."
        )
    matches.sort()
    return matches[0][2]

# Измеренные границы сенсора после калибровки
X_MIN, X_MAX = 191, 3675
Y_MIN, Y_MAX = 240, 3833

PAGE = "home"
SYSTEM_STATS = get_stats()
NETWORK_INFO = get_network_info()
WIFI_NETWORKS = []
WIFI_SCAN_RESULT = None
WIFI_SCAN_RUNNING = False
WIFI_SCAN_RESULT_PENDING = False


def start_wifi_scan():
    global WIFI_SCAN_RESULT, WIFI_SCAN_RUNNING, WIFI_SCAN_RESULT_PENDING

    if WIFI_SCAN_RUNNING:
        return

    WIFI_SCAN_RUNNING = True
    WIFI_SCAN_RESULT_PENDING = False
    WIFI_SCAN_RESULT = None

    def worker():
        global WIFI_SCAN_RESULT, WIFI_SCAN_RUNNING, WIFI_SCAN_RESULT_PENDING
        try:
            WIFI_SCAN_RESULT = get_wifi_networks()
        except Exception as error:
            WIFI_SCAN_RESULT = {"error": str(error), "networks": []}
        WIFI_SCAN_RUNNING = False
        WIFI_SCAN_RESULT_PENDING = True

    threading.Thread(target=worker, daemon=True).start()
WIFI_SCROLL = 0
WIFI_PASSWORD = ""
WIFI_STATUS = ""
WIFI_KEYBOARD_MODE = "abc"
WIFI_SHIFT = False
WIFI_SHOW_PASSWORD = False
PRESSED_TOUCH = None

BG = (20, 27, 38)
PANEL = (31, 42, 57)
NAV_BG = (13, 19, 29)
ACCENT = (50, 155, 220)
WHITE = (235, 241, 247)
MUTED = (150, 165, 180)

try:
    FONT = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15
    )
    SMALL = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11
    )
    TITLE = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20
    )
except OSError:
    FONT = SMALL = TITLE = ImageFont.load_default()


def text(draw, xy, value, font=FONT, fill=WHITE):
    draw.text(xy, str(value), font=font, fill=fill)


def centered(draw, box, value, font=FONT, fill=WHITE):
    x1, y1, x2, y2 = box
    bounds = draw.textbbox((0, 0), value, font=font)
    w = bounds[2] - bounds[0]
    h = bounds[3] - bounds[1]
    draw.text((x1 + (x2-x1-w)/2, y1 + (y2-y1-h)/2),
              value, font=font, fill=fill)


def card(draw, box, heading, value, detail=""):
    draw.rounded_rectangle(box, radius=9, fill=PANEL)
    x, y = box[0] + 12, box[1] + 10
    text(draw, (x, y), heading, SMALL, MUTED)
    text(draw, (x, y + 23), value, FONT, WHITE)
    if detail:
        text(draw, (x, y + 46), detail, SMALL, MUTED)



def highlight_pressed(draw, box):
    if PRESSED_TOUCH is not None:
        x, y = PRESSED_TOUCH
        if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
            draw.rounded_rectangle(box, radius=9, outline=WHITE, width=3)


def draw_icon(draw, name, cx, cy, color):
    import math

    if name == "home":
        draw.line([(cx-15,cy-2),(cx,cy-16),(cx+15,cy-2)],
                  fill=color, width=3)
        draw.line([(cx-10,cy-5),(cx-10,cy+13),
                   (cx+10,cy+13),(cx+10,cy-5)],
                  fill=color, width=3)
        draw.rectangle((cx-3,cy+4,cx+3,cy+13),
                       outline=color, width=2)

    elif name == "viewpie":
        draw.rounded_rectangle((cx-16,cy-10,cx+16,cy+11),
                               radius=4, outline=color, width=3)
        draw.ellipse((cx-6,cy-6,cx+6,cy+6),
                     outline=color, width=3)
        draw.rectangle((cx-10,cy-15,cx-3,cy-10), fill=color)

    elif name == "ha":
        draw.line([(cx-16,cy-1),(cx,cy-16),(cx+16,cy-1)],
                  fill=color, width=3)
        draw.line([(cx-11,cy-5),(cx-11,cy+13),
                   (cx+11,cy+13),(cx+11,cy-5)],
                  fill=color, width=3)
        draw.ellipse((cx-4,cy-3,cx+4,cy+5), fill=color)
        draw.line([(cx,cy+5),(cx,cy+11)], fill=color, width=2)

    elif name == "system":
        for angle in range(0,360,45):
            a = math.radians(angle)
            x1 = cx + int(10*math.cos(a))
            y1 = cy + int(10*math.sin(a))
            x2 = cx + int(15*math.cos(a))
            y2 = cy + int(15*math.sin(a))
            draw.line((x1,y1,x2,y2), fill=color, width=4)
        draw.ellipse((cx-10,cy-10,cx+10,cy+10),
                     outline=color, width=3)
        draw.ellipse((cx-3,cy-3,cx+3,cy+3), fill=color)


def draw_navigation(draw):
    x = CONTENT_WIDTH
    draw.rectangle((x,0,WIDTH,HEIGHT), fill=NAV_BG)

    buttons = ["home","viewpie","ha","system"]

    for i, name in enumerate(buttons):
        y1 = 4 + i*79
        y2 = y1 + 72

        if PAGE == name or (name == "system" and PAGE in ("settings", "wifi", "wifi_password")):
            fill = (35,75,108)
            outline = ACCENT
        else:
            fill = PANEL
            outline = (48,62,78)

        if (PRESSED_TOUCH is not None
                and x+4 <= PRESSED_TOUCH[0] <= WIDTH-4
                and y1 <= PRESSED_TOUCH[1] <= y2):
            fill = ACCENT
            outline = WHITE

        draw.rounded_rectangle(
            (x+4,y1,WIDTH-4,y2),
            radius=9, fill=fill, outline=outline, width=2
        )

        draw_icon(draw, name, x+24, y1+36,
                  WHITE if PAGE == name else MUTED)


def render():
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(img)

    if PAGE == "home":
        card(d, (8, 8, 214, 143),
             "VIEWPIE",
             "Управление", "Панели и камеры")

        card(d, (8, 153, 214, 282),
             "КАМЕРЫ",
             "Viewpie", "Выбор камеры и панели")

        card(d, (222, 8, 424, 143),
             "HOME ASSISTANT",
             "Нет подключения", "Данные подключим отдельно")

        card(d, (222, 153, 424, 282),
             "ТЕМПЕРАТУРА",
             "— °C", "Комната · улица")

    elif PAGE == "viewpie":
        # Верхний ряд: предыдущая панель, выбранная панель, следующая панель
        y1, y2 = 9, 59

        # Левая кнопка переключения
        left_pressed = (
            PRESSED_TOUCH is not None
            and 8 <= PRESSED_TOUCH[0] <= 133
            and y1 <= PRESSED_TOUCH[1] <= y2
        )
        d.rounded_rectangle(
            (8, y1, 133, y2), radius=8,
            fill=ACCENT if left_pressed else PANEL,
            outline=WHITE if left_pressed else (48, 62, 78), width=1
        )
        cx, cy = 25, (y1 + y2) // 2
        d.line((cx+5, cy-8, cx-4, cy), fill=WHITE, width=3)
        d.line((cx-4, cy, cx+5, cy+8), fill=WHITE, width=3)
        centered(d, (35, y1, 130, y2),
                 "ВСЕ КАМЕРЫ", SMALL, WHITE)

        # Центральный блок выбранной панели
        d.rounded_rectangle(
            (140, y1, 292, y2), radius=8,
            fill=(35, 75, 108), outline=ACCENT, width=2
        )
        centered(d, (144, y1, 288, y2),
                 "ДОМ", TITLE, WHITE)

        # Правая кнопка переключения
        right_pressed = (
            PRESSED_TOUCH is not None
            and 299 <= PRESSED_TOUCH[0] <= 424
            and y1 <= PRESSED_TOUCH[1] <= y2
        )
        d.rounded_rectangle(
            (299, y1, 424, y2), radius=8,
            fill=ACCENT if right_pressed else PANEL,
            outline=WHITE if right_pressed else (48, 62, 78), width=1
        )
        cx, cy = 407, (y1 + y2) // 2
        d.line((cx-5, cy-8, cx+4, cy), fill=WHITE, width=3)
        d.line((cx+4, cy, cx-5, cy+8), fill=WHITE, width=3)
        centered(d, (302, y1, 398, y2),
                 "УЛИЦА", SMALL, WHITE)

        # Камеры: три столбца
        cameras = [
            "ДВОР", "СТОЛ", "ВХОД",
            "ГАРАЖ", "ГРИША", "БАССЕЙН",
            "УЛИЦА ВНИЗ", "УЛИЦА ВВЕРХ", "ЗА ДОМОМ",
            "ЗАЛ",
        ]

        gap_x = 6
        left = 8
        button_w = 134
        button_h = 47
        gap_y = 7
        top = 69

        for i, name in enumerate(cameras):
            col = i % 3
            row = i // 3

            x1 = left + col * (button_w + gap_x)
            y1 = top + row * (button_h + gap_y)
            x2 = x1 + button_w
            y2 = y1 + button_h

            # Временная подсветка ДВОР для демонстрации оформления.
            # После подключения API активная камера будет определяться реально.
            active = (name == "ДВОР")

            pressed = (
                PRESSED_TOUCH is not None
                and x1 <= PRESSED_TOUCH[0] <= x2
                and y1 <= PRESSED_TOUCH[1] <= y2
            )
            fill = ACCENT if pressed else ((35, 75, 108) if active else PANEL)
            outline = WHITE if pressed else (ACCENT if active else (48, 62, 78))
            color = WHITE if active or pressed else MUTED

            d.rounded_rectangle(
                (x1, y1, x2, y2),
                radius=7,
                fill=fill,
                outline=outline,
                width=2 if active else 1
            )

            centered(d, (x1+3, y1, x2-3, y2),
                     name, SMALL, color)

    elif PAGE == "ha":
        card(d, (12, 8, 210, 115),
             "ТЕМПЕРАТУРА КОМНАТЫ",
             "— °C", "Термостат подключим позже")
        card(d, (220, 8, 420, 115),
             "УЛИЦА",
             "— °C", "Наружный датчик")
        card(d, (12, 128, 420, 260),
             "HOME ASSISTANT",
             "Нет подключения", "Настроим адрес и доступ к HA")

    elif PAGE == "system":
        st = SYSTEM_STATS
        card(d, (8, 4, 207, 76),
             "ТЕМПЕРАТУРА CPU", f"{st['cpu_temp']:.1f} °C")
        card(d, (216, 4, 424, 76),
             "ЗАГРУЗКА CPU", f"{st['cpu_load']:.1f} %")
        card(d, (8, 82, 207, 154),
             "ОПЕРАТИВНАЯ ПАМЯТЬ",
             f"{st['ram_used']:.0f} / {st['ram_total']:.0f} MB")
        card(d, (216, 82, 424, 154),
             "SD КАРТА",
             f"{st['disk_used']:.1f} / {st['disk_total']:.1f} GB")
        card(d, (8, 160, 207, 232),
             "LOAD AVERAGE", " / ".join(st["load"]))
        card(d, (216, 160, 424, 232),
             "ВРЕМЯ РАБОТЫ", st["uptime"])
        card(d, (8, 238, 424, 310),
             f"Сеть: {NETWORK_INFO['active_network']}",
             NETWORK_INFO["current_ip"])
        highlight_pressed(d, (8, 238, 424, 310))

    elif PAGE == "settings":
        net = NETWORK_INFO
        card(d, (8, 4, 424, 76), "WI-FI / SSID", net["ssid"])
        card(d, (8, 82, 207, 154), "WI-FI IP", net["wifi_ip"])
        card(d, (216, 82, 424, 154), "LAN IP", net["lan_ip"])
        card(d, (8, 160, 424, 232), "ВЫБОР WI-FI", "Просмотр доступных сетей")
        card(d, (8, 238, 424, 310), "НАЗАД", "")
        highlight_pressed(d, (8, 160, 424, 232))
        highlight_pressed(d, (8, 238, 424, 310))

    elif PAGE == "wifi":
        visible = WIFI_NETWORKS[WIFI_SCROLL:WIFI_SCROLL + 7]

        for i, net in enumerate(visible):
            y1 = 7 + i * 35
            y2 = y1 + 31
            selected = net["ssid"] == WIFI_SELECTED
            connected = net["connected"]

            pressed = (
                PRESSED_TOUCH is not None
                and 8 <= PRESSED_TOUCH[0] <= 424
                and y1 <= PRESSED_TOUCH[1] <= y2
            )
            fill = ACCENT if pressed else ((35, 75, 108) if selected else PANEL)
            outline = WHITE if pressed else (ACCENT if selected else (48, 62, 78))
            d.rounded_rectangle(
                (8, y1, 424, y2), radius=6,
                fill=fill, outline=outline, width=2 if selected else 1
            )

            prefix = "★ " if connected else ""
            name = prefix + net["ssid"]
            d.text((17, y1 + 7), name, font=SMALL, fill=WHITE)
            signal = f'{net["signal"]}%  {net["security"]}'
            d.text((260, y1 + 7), signal, font=SMALL, fill=MUTED)

        if not WIFI_NETWORKS:
            message = "Поиск сетей..." if WIFI_SCAN_RUNNING else "Сети не найдены"
            centered(d, (8, 70, 424, 180), message, FONT, MUTED)

        buttons = [
            (8, 260, 142, 310, "↑ ВВЕРХ"),
            (150, 260, 284, 310, "↓ ВНИЗ"),
            (292, 260, 424, 310, "↻ ОБНОВИТЬ"),
        ]
        for x1, y1, x2, y2, label in buttons:
            pressed = (
                PRESSED_TOUCH is not None
                and x1 <= PRESSED_TOUCH[0] <= x2
                and y1 <= PRESSED_TOUCH[1] <= y2
            )
            d.rounded_rectangle(
                (x1, y1, x2, y2), radius=7,
                fill=ACCENT if pressed else PANEL,
                outline=WHITE if pressed else (48, 62, 78), width=1
            )
            centered(d, (x1, y1, x2, y2), label, SMALL, WHITE)

    elif True:
        header = WIFI_STATUS if WIFI_STATUS else "СЕТЬ: " + WIFI_SELECTED
        centered(d, (8, 5, 424, 32), header, SMALL, WHITE)

        shown = WIFI_PASSWORD if WIFI_SHOW_PASSWORD else "*" * len(WIFI_PASSWORD)
        card(d, (8, 38, 424, 78), "ПАРОЛЬ", shown)
        eye_fill = ACCENT if PRESSED_TOUCH and 366 <= PRESSED_TOUCH[0] <= 418 and 42 <= PRESSED_TOUCH[1] <= 74 else PANEL
        d.rounded_rectangle((366, 42, 418, 74), radius=4, fill=eye_fill)
        centered(d, (366, 42, 418, 74),
                 "СКР" if WIFI_SHOW_PASSWORD else "ВИД", SMALL, WHITE)

        keys = (
            ("1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm")
            if WIFI_KEYBOARD_MODE == "abc"
            else ("!@#$%^&*()", "-_=+[]{}", ";:'.,<>/?", "|`~")
        )
        for row, chars in enumerate(keys):
            y1 = 86 + row * 37
            count = len(chars)
            gap = 3
            key_width = (416 - gap * (count - 1)) / count
            for i, char in enumerate(chars):
                x1 = 8 + i * (key_width + gap)
                x2 = x1 + key_width
                label = char.upper() if WIFI_SHIFT else char
                active = (
                    PRESSED_TOUCH is not None
                    and x1 <= PRESSED_TOUCH[0] <= x2
                    and y1 <= PRESSED_TOUCH[1] <= y1 + 32
                )
                d.rounded_rectangle(
                    (int(x1), y1, int(x2), y1 + 32),
                    radius=4, fill=ACCENT if active else PANEL,
                    outline=(48, 62, 78)
                )
                centered(d, (int(x1), y1, int(x2), y1 + 32),
                         label, SMALL, WHITE)

        actions = [
            (8, 236, 88, 270, "SHIFT"),
            (94, 236, 174, 270, "?123" if WIFI_KEYBOARD_MODE == "abc" else "ABC"),
            (180, 236, 260, 270, "ПРОБЕЛ"),
            (266, 236, 346, 270, "⌫"),
            (352, 236, 424, 270, "ОЧИСТ."),
            (8, 276, 208, 310, "ОТМЕНА"),
            (216, 276, 424, 310, "ПОДКЛЮЧИТЬ"),
        ]
        for x1, y1, x2, y2, label in actions:
            active = (
                PRESSED_TOUCH is not None
                and x1 <= PRESSED_TOUCH[0] <= x2
                and y1 <= PRESSED_TOUCH[1] <= y2
            )
            d.rounded_rectangle(
                (x1, y1, x2, y2), radius=5,
                fill=ACCENT if active else PANEL,
                outline=(48, 62, 78)
            )
            centered(d, (x1, y1, x2, y2), label, SMALL, WHITE)

    draw_navigation(d)

    # Быстрое преобразование RGB в RGB565 через NumPy
    rgb = np.asarray(img, dtype=np.uint8)

    r = rgb[:, :, 0].astype(np.uint16)
    g = rgb[:, :, 1].astype(np.uint16)
    b = rgb[:, :, 2].astype(np.uint16)

    pixels = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)

    with open(FB, "wb") as f:
        f.write(pixels.astype("<u2", copy=False).tobytes())


def map_touch(x, y):
    sx = round((x - X_MIN) * (WIDTH - 1) / (X_MAX - X_MIN))
    sy = round((y - Y_MIN) * (HEIGHT - 1) / (Y_MAX - Y_MIN))
    return max(0, min(WIDTH - 1, sx)), max(0, min(HEIGHT - 1, sy))



def handle_touch(x, y):
    global PAGE, NETWORK_INFO, WIFI_NETWORKS, WIFI_SCROLL, WIFI_SELECTED
    global WIFI_PASSWORD, WIFI_STATUS, WIFI_KEYBOARD_MODE, WIFI_SHIFT, WIFI_SHOW_PASSWORD
    sx, sy = map_touch(x, y)
    print(f"Touch: raw=({x},{y}) screen=({sx},{sy})", flush=True)

    if sx >= CONTENT_WIDTH:
        index = min(3, max(0, sy // 79))
        PAGE = ["home", "viewpie", "ha", "system"][index]
        render()
        print("Page:", PAGE, flush=True)
        return

    if PAGE == "system" and sy >= 265:
        NETWORK_INFO = get_network_info()
        PAGE = "settings"
        render()
        return

    if PAGE == "settings":
        if 194 <= sy < 251:
            WIFI_NETWORKS = []
            WIFI_SCROLL = 0
            WIFI_SELECTED = ""
            PAGE = "wifi"
            start_wifi_scan()
            render()
        elif sy >= 265:
            PAGE = "system"
            render()
        return

    if PAGE == "wifi_password":
        if 86 <= sy < 234:
            row = (sy - 86) // 37
            if row < 4:
                chars = (
                    ("1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm")
                    if WIFI_KEYBOARD_MODE == "abc"
            else ("!@#$%^&*()", "-_=+[]{}", ";:'.,<>/?", "|`~")
                )[row]
                key_width = (416 - 3 * (len(chars) - 1)) / len(chars)
                index = int((sx - 8) / (key_width + 3))
                if 0 <= index < len(chars):
                    if sx <= 8 + index * (key_width + 3) + key_width:
                        char = chars[index]
                        if WIFI_SHIFT and WIFI_KEYBOARD_MODE == "abc":
                            char = char.upper()
                        WIFI_PASSWORD += char
                        WIFI_SHIFT = False
                        render()
            return

        if 38 <= sy <= 78 and sx >= 360:
            WIFI_SHOW_PASSWORD = not WIFI_SHOW_PASSWORD
            render()
            return

        if 236 <= sy <= 270:
            if sx < 88:
                WIFI_SHIFT = not WIFI_SHIFT
            elif sx < 174:
                WIFI_KEYBOARD_MODE = "123" if WIFI_KEYBOARD_MODE == "abc" else "abc"
            elif sx < 260:
                WIFI_PASSWORD += " "
            elif sx < 346:
                WIFI_PASSWORD = WIFI_PASSWORD[:-1]
            else:
                WIFI_PASSWORD = ""
            render()
            return

        if 276 <= sy <= 310:
            if sx < 208:
                WIFI_PASSWORD = ""
                WIFI_STATUS = ""
                PAGE = "wifi"
            else:
                WIFI_STATUS = "Подключение..."
                render()
                try:
                    security = next(
                        (n["security"] for n in WIFI_NETWORKS
                         if n["ssid"] == WIFI_SELECTED), ""
                    )
                    result = subprocess.run(
                        ["sudo", "/usr/local/sbin/regmon02-wifi-connect"],
                        input=f"{WIFI_SELECTED}\n{security}\n{WIFI_PASSWORD}\n",
                        capture_output=True, text=True, timeout=70
                    )
                    output = (result.stdout + result.stderr).strip()
                    if result.returncode == 0 and output == "OK":
                        WIFI_STATUS = "Подключено"
                        WIFI_PASSWORD = ""
                        NETWORK_INFO = get_network_info()
                        WIFI_NETWORKS = get_wifi_networks().get("networks", [])
                    else:
                        WIFI_STATUS = output.replace("ERROR: ", "")[:55] or "Ошибка подключения"
                except subprocess.TimeoutExpired:
                    WIFI_STATUS = "Тайм-аут подключения"
                except Exception as error:
                    WIFI_STATUS = str(error)[:55]
            render()
            return
        return

    if PAGE == "wifi":
        if 260 <= sy <= 310:
            if sx < 146:
                WIFI_SCROLL = max(0, WIFI_SCROLL - 1)
            elif sx < 288:
                WIFI_SCROLL = min(
                    max(0, len(WIFI_NETWORKS) - 7), WIFI_SCROLL + 1
                )
            else:
                result = get_wifi_networks()
                WIFI_NETWORKS = result.get("networks", [])
                WIFI_SCROLL = min(
                    WIFI_SCROLL, max(0, len(WIFI_NETWORKS) - 7)
                )
                if not any(n["ssid"] == WIFI_SELECTED for n in WIFI_NETWORKS):
                    WIFI_SELECTED = next(
                        (n["ssid"] for n in WIFI_NETWORKS if n["connected"]), ""
                    )
            render()
            return

        if 7 <= sy < 250:
            index = WIFI_SCROLL + (sy - 7) // 35
            if index < len(WIFI_NETWORKS):
                row_y = 7 + (index - WIFI_SCROLL) * 35
                if row_y <= sy <= row_y + 31:
                    selected_ssid = WIFI_NETWORKS[index]["ssid"]
                    if selected_ssid == WIFI_SELECTED:
                        WIFI_PASSWORD = ""
                        WIFI_STATUS = ""
                        WIFI_KEYBOARD_MODE = "abc"
                        WIFI_SHIFT = False
                        PAGE = "wifi_password"
                    else:
                        WIFI_SELECTED = selected_ssid
                    render()
            return

def main():
    global PAGE, PRESSED_TOUCH
    global WIFI_NETWORKS, WIFI_SELECTED, WIFI_SCAN_RESULT_PENDING
    print("RegMon02 UI starting", flush=True)
    render()

    touch_device = resolve_touch_device()
    print(f"Using touchscreen: {touch_device}", flush=True)
    fd = os.open(touch_device, os.O_RDONLY | os.O_NONBLOCK)
    event_format = "<llHHi"
    event_size = struct.calcsize(event_format)
    buffer = bytearray()
    last_x, last_y = 2000, 2000
    pressed = False

    print("Touch input ready", flush=True)
    last_stats_update = time.monotonic()

    try:
        while True:
            now = time.monotonic()

            if WIFI_SCAN_RESULT_PENDING:
                result = WIFI_SCAN_RESULT or {}
                WIFI_NETWORKS = result.get("networks", [])
                WIFI_SELECTED = next(
                    (n["ssid"] for n in WIFI_NETWORKS if n["connected"]), ""
                )
                WIFI_SCAN_RESULT_PENDING = False
                if PAGE == "wifi":
                    render()

            if now - last_stats_update >= 2:
                SYSTEM_STATS = get_stats()
                last_stats_update = now
                if PAGE == "system":
                    render()

            try:
                data = os.read(fd, 256)
                if not data:
                    time.sleep(0.01)
                    continue
                buffer.extend(data)
            except BlockingIOError:
                time.sleep(0.01)
                continue

            while len(buffer) >= event_size:
                event = struct.unpack(
                    event_format, buffer[:event_size]
                )
                del buffer[:event_size]

                _, _, ev_type, code, value = event

                # EV_ABS
                if ev_type == 3 and code == 0:
                    last_x = value
                elif ev_type == 3 and code == 1:
                    last_y = value
                    if pressed:
                        new_touch = map_touch(last_x, last_y)
                        if new_touch != PRESSED_TOUCH:
                            PRESSED_TOUCH = new_touch
                            render()

                # EV_KEY / BTN_TOUCH
                elif ev_type == 1 and code == 330:
                    if value == 1:
                        pressed = True
                    elif value == 0 and pressed:
                        pressed = False
                        PRESSED_TOUCH = None
                        handle_touch(last_x, last_y)
                        if True:
                            render()

    except KeyboardInterrupt:
        print("\nRegMon02 UI stopped")
    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
