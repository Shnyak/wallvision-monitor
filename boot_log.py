#!/usr/bin/env python3
import subprocess
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def cmd(args):
    try:
        return subprocess.check_output(
            args, text=True, timeout=2
        ).strip()
    except Exception:
        return ""

def network():
    ssid = cmd(["iwgetid", "-r"]) or "Нет подключения"
    wlan = "Нет IP"
    lan = "Нет подключения"

    for line in cmd(["ip", "-4", "-o", "addr", "show"]).splitlines():
        p = line.split()
        if len(p) > 3 and p[2] == "inet":
            if p[1] == "wlan0":
                wlan = p[3].split("/")[0]
            elif p[1] == "eth0":
                lan = p[3].split("/")[0]

    return ssid, wlan, lan

deadline = time.time() + 15
ssid, wlan, lan = network()

while time.time() < deadline:
    if wlan != "Нет IP":
        break
    time.sleep(1)
    ssid, wlan, lan = network()

img = Image.new("RGB", (480, 320), (8, 15, 25))
d = ImageDraw.Draw(img)
font = ImageFont.truetype(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
small = ImageFont.truetype(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)

for y, label, value, color in [
    (45, "SSID", ssid, (230, 240, 250)),
    (135, "WI-FI IP", wlan, (80, 210, 155)),
    (225, "LAN IP", lan, (80, 170, 230))
]:
    d.text((24, y), label, font=small, fill=(100, 170, 205))
    while d.textbbox((0, 0), value, font=font)[2] > 432:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            max(15, font.size - 2))
    d.text((24, y + 27), value, font=font, fill=color)
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)

rgb = np.asarray(img, dtype=np.uint8)
p = ((rgb[:,:,0].astype(np.uint16)>>3)<<11) | \
    ((rgb[:,:,1].astype(np.uint16)>>2)<<5) | \
    (rgb[:,:,2].astype(np.uint16)>>3)

with open("/dev/fb1", "wb") as f:
    f.write(p.astype("<u2").tobytes())

time.sleep(3)
