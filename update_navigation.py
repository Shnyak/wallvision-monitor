from pathlib import Path

p = Path.home() / "regmon02/main.py"
s = p.read_text()

start = s.index("def draw_navigation(draw):")
end = s.index("\ndef draw_header(draw, title):", start)

new = '''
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

        if PAGE == name:
            fill = (35,75,108)
            outline = ACCENT
        else:
            fill = PANEL
            outline = (48,62,78)

        draw.rounded_rectangle(
            (x+4,y1,WIDTH-4,y2),
            radius=9, fill=fill, outline=outline, width=2
        )

        draw_icon(draw, name, x+24, y1+36,
                  WHITE if PAGE == name else MUTED)
'''

s = s[:start] + new + s[end:]

# Удаляем нижнюю подсказку
s = s.replace(
    '    text(draw, (9, 297), "Нажмите кнопку справа для перехода",\n         SMALL, MUTED)\n',
    ''
)

# Полностью заменяем обработчик нажатий
start = s.index("def handle_touch(x, y):")
end = s.index("\ndef main():", start)

handler = '''
def handle_touch(x, y):
    global PAGE
    sx, sy = map_touch(x, y)
    print(f"Touch: raw=({x},{y}) screen=({sx},{sy})", flush=True)

    if sx >= CONTENT_WIDTH:
        index = min(3, max(0, sy // 79))
        PAGE = ["home","viewpie","ha","system"][index]
        render()
        print("Page:", PAGE, flush=True)
'''

s = s[:start] + handler + s[end:]

p.write_text(s)
print("Файл обновлён:", p)
