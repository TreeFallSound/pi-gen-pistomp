#!/usr/bin/env python3
"""Draw the lcd-splash icons and write them as 8-bit alpha masks in a C header.

usage: gen-icons.py <logo.png> > icons.h
       gen-icons.py <logo.png> --sheet sheet.png     (contact sheet for review)

Each icon is a list of vector shapes in a 40x40 design grid. The rasteriser
supersamples 4x4 per pixel, so one definition renders at any size. lcd-splash
tints each mask at run time (active colour, white, dim, amber, red), so a mask
has one colour only.

The pi-Stomp logo is the only raster asset: it is cut from the designer's
splash-start.png (rows 27..68, columns 92..233). Stdlib only.
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(__file__))
from png2rgb565 import read_png  # noqa: E402

GRID = 40.0
SS = 4

LOGO_BOX = (92, 27, 234, 69)  # x0, y0, x1, y1 (exclusive) in splash-start.png


# ── shapes: each returns inside(x, y) in grid units ─────────────

def seg(x0, y0, x1, y1, w):
    dx, dy = x1 - x0, y1 - y0
    ll = dx * dx + dy * dy or 1e-9
    r = w / 2

    def f(x, y):
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / ll))
        px, py = x0 + t * dx - x, y0 + t * dy - y
        return px * px + py * py <= r * r
    return f


def poly_stroke(pts, w):
    segs = [seg(*pts[i], *pts[i + 1], w) for i in range(len(pts) - 1)]
    return lambda x, y: any(s(x, y) for s in segs)


def disk(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def ring(cx, cy, r, w):
    def f(x, y):
        d = math.hypot(x - cx, y - cy)
        return abs(d - r) <= w / 2
    return f


def arc(cx, cy, r, w, a0, a1):
    """Stroke from angle a0 to a1 (degrees, clockwise on screen, 0 = +x), round caps."""
    a0r, a1r = math.radians(a0), math.radians(a1)
    span = (a1r - a0r) % (2 * math.pi)
    caps = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (a0r, a1r)]

    def f(x, y):
        a = (math.atan2(y - cy, x - cx) - a0r) % (2 * math.pi)
        if a <= span:
            return abs(math.hypot(x - cx, y - cy) - r) <= w / 2
        return any((x - px) ** 2 + (y - py) ** 2 <= (w / 2) ** 2 for px, py in caps)
    return f


def rect(x0, y0, x1, y1, r=0.0):
    def f(x, y):
        qx = max(x0 + r - x, 0.0, x - (x1 - r))
        qy = max(y0 + r - y, 0.0, y - (y1 - r))
        return qx * qx + qy * qy <= r * r if r else (x0 <= x <= x1 and y0 <= y <= y1)
    return f


def rect_stroke(x0, y0, x1, y1, r, w):
    h = w / 2
    outer = rect(x0 - h, y0 - h, x1 + h, y1 + h, r + h)
    inner = rect(x0 + h, y0 + h, x1 - h, y1 - h, max(r - h, 0.0))
    return lambda x, y: outer(x, y) and not inner(x, y)


def ellipse_ring(cx, cy, a, b, w):
    def f(x, y):
        d = math.hypot((x - cx) / a, (y - cy) / b) - 1.0
        return abs(d) * min(a, b) <= w / 2
    return f


def ellipse_arc_lower(cx, cy, a, b, w):
    e = ellipse_ring(cx, cy, a, b, w)
    return lambda x, y: y >= cy and e(x, y)


def polygon(pts):
    def f(x, y):
        inside = False
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                inside = not inside
            j = i
        return inside
    return f


def rotated(shape, cx, cy, deg):
    c, s = math.cos(math.radians(-deg)), math.sin(math.radians(-deg))

    def f(x, y):
        dx, dy = x - cx, y - cy
        return shape(cx + dx * c - dy * s, cy + dx * s + dy * c)
    return f


ADD, CUT = 1, 0
W = 2.4  # standard stroke at 40 px, close to the designer's icon line weight


# ── icon definitions ─────────────────────────────────────────

def icon_card():
    # A HAT seen from above: board outline, GPIO header, codec chip, two jacks.
    ops = [(ADD, rect_stroke(3, 8, 37, 33, 2.5, W))]
    for i in range(8):
        x = 7.5 + i * 3.6
        ops.append((ADD, rect(x - 0.9, 11.2, x + 0.9, 13.0)))
    ops += [
        (ADD, rect_stroke(8.5, 18, 18.5, 28, 1.0, 2.0)),
        (ADD, ring(29, 21.5, 3.6, 2.0)),
        (ADD, disk(29, 21.5, 1.2)),
        (ADD, rect(33, 19.6, 39.5, 23.4)),
    ]
    return ops


def icon_engine():
    heights = [5, 11, 18, 28, 21, 33, 16, 24, 10, 6]
    ops = []
    for i, h in enumerate(heights):
        x = 4.7 + i * 3.4
        ops.append((ADD, seg(x, 20 - h / 2, x, 20 + h / 2, 2.0)))
    return ops


def icon_plugins():
    return [
        (ADD, rect_stroke(10.5, 4, 29.5, 36, 3.0, W)),
        (ADD, disk(15.5, 10.5, 2.3)),
        (ADD, disk(24.5, 10.5, 2.3)),
        (ADD, disk(20, 15.5, 2.3)),
        (ADD, seg(11, 21, 29, 21, 1.6)),
        (ADD, disk(20, 28.5, 3.6)),
    ]


def icon_webui():
    return [
        (ADD, rect_stroke(3, 6, 37, 34, 2.0, W)),
        (ADD, seg(3, 12, 37, 12, 1.8)),
        (ADD, disk(7, 9, 1.1)),
        (ADD, disk(10.4, 9, 1.1)),
        (ADD, disk(13.8, 9, 1.1)),
        (ADD, rect(7.5, 16, 32.5, 20.5)),
        (ADD, rect(7.5, 24, 19, 30)),
        (ADD, seg(23, 25, 32.5, 25, 1.6)),
        (ADD, seg(23, 29, 29, 29, 1.6)),
    ]


def icon_app():
    ops = [(ADD, seg(2.5, 35, 37.5, 35, W))]
    for x0 in (4.5, 21.5):
        x1 = x0 + 14
        cx = (x0 + x1) / 2
        ops += [
            (ADD, rect_stroke(x0, 6, x1, 30, 2.2, 2.2)),
            (ADD, disk(cx - 3, 11.5, 1.8)),
            (ADD, disk(cx + 3, 11.5, 1.8)),
            (ADD, disk(cx, 23.5, 3.0)),
        ]
    return ops


def icon_fs():
    ops = [(ADD, ellipse_ring(20, 8.5, 14, 4.5, W))]
    for cy in (17, 24, 31):
        ops.append((ADD, ellipse_arc_lower(20, cy, 14, 4.5, W)))
    ops += [
        (ADD, seg(6, 8.5, 6, 31, W)),
        (ADD, seg(34, 8.5, 34, 31, W)),
        (ADD, disk(29, 25, 1.2)),
        (ADD, disk(29, 32, 1.2)),
    ]
    return ops


def icon_setup():
    ops = [(ADD, disk(20, 20, 12))]
    for k in range(8):
        tooth = rect(17, 3.5, 23, 10, 1.0)
        ops.append((ADD, rotated(tooth, 20, 20, k * 45 + 22.5)))
    ops += [(CUT, disk(20, 20, 9.2)), (ADD, ring(20, 20, 4.6, W))]
    return ops


def icon_wifi():
    return [
        (ADD, arc(20, 32, 7.5, 3.0, 225, 315)),
        (ADD, arc(20, 32, 15, 3.0, 225, 315)),
        (ADD, arc(20, 32, 22.5, 3.0, 225, 315)),
        (ADD, disk(20, 32, 2.8)),
    ]


def icon_reboot():
    head = polygon([(30.5, 4.5), (35.5, 14.5), (25.0, 14.0)])
    return [
        (ADD, arc(20, 21, 13, 3.0, -50, 250)),
        (ADD, head),
    ]


def icon_power():
    return [
        (ADD, arc(20, 21.5, 13.5, 3.4, -55, 235)),
        (ADD, seg(20, 4, 20, 20, 3.4)),
    ]


def icon_check():
    return [
        (ADD, disk(20, 20, 17)),
        (CUT, poly_stroke([(11.5, 20.5), (17.5, 26.5), (29, 14)], 4.4)),
    ]


def icon_warning():
    outer = polygon([(20, 3), (38, 35), (2, 35)])
    inner = polygon([(20, 10.5), (32.5, 31.5), (7.5, 31.5)])
    return [
        (ADD, outer), (CUT, inner),
        (ADD, seg(20, 16.5, 20, 23.5, 3.4)),
        (ADD, disk(20, 28, 1.9)),
    ]


def icon_chevron():
    return [(ADD, poly_stroke([(14, 9), (25, 20), (14, 31)], 6.0))]


def icon_no_audio():
    """A speaker with a slash: the interface named on the screen is absent.

    The slash is cut wide and redrawn narrow, so a gap separates it from the
    speaker; a stroke in the same colour would vanish inside the filled cone.
    """
    speaker = polygon([(4, 13), (14, 13), (27, 6), (27, 34), (14, 27), (4, 27)])
    return [
        (ADD, speaker),
        (CUT, seg(5, 5, 35, 35, 9.0)),
        (ADD, seg(5, 5, 35, 35, 3.2)),
    ]


def icon_plaque():
    """Rounded frame for a large status icon, the desktop's large-icon box."""
    return [(ADD, rect_stroke(1, 1, 39, 39, 10, 2.2))]


def badge_ok():
    return [
        (ADD, disk(20, 20, 19)),
        (CUT, poly_stroke([(10, 21), (17, 28), (30, 13)], 6.5)),
    ]


def badge_alert():
    return [
        (ADD, disk(20, 20, 19)),
        (CUT, seg(20, 9, 20, 22, 6.0)),
        (CUT, disk(20, 30, 3.4)),
    ]


def badge_ring():
    return [(ADD, disk(20, 20, 20))]


# name, size in px, definition
ICONS = [
    ("card", 40, icon_card),
    ("engine", 40, icon_engine),
    ("plugins", 40, icon_plugins),
    ("webui", 40, icon_webui),
    ("app", 40, icon_app),
    ("fs", 40, icon_fs),
    ("setup", 40, icon_setup),
    ("wifi", 40, icon_wifi),
    ("reboot", 40, icon_reboot),
    ("big_power", 72, icon_power),
    ("big_check", 72, icon_check),
    ("big_warning", 72, icon_warning),
    ("big_reboot", 72, icon_reboot),
    ("no_audio", 30, icon_no_audio),
    ("plaque", 40, icon_plaque),
    ("chevron", 12, icon_chevron),
    ("badge_ok", 13, badge_ok),
    ("badge_alert", 13, badge_alert),
    ("badge_ring", 17, badge_ring),
]


def raster(ops, size):
    out = bytearray(size * size)
    scale = GRID / size
    for py in range(size):
        for px in range(size):
            hits = 0
            for sy in range(SS):
                y = (py + (sy + 0.5) / SS) * scale
                for sx in range(SS):
                    x = (px + (sx + 0.5) / SS) * scale
                    v = False
                    for mode, shape in ops:
                        if mode == ADD:
                            v = v or shape(x, y)
                        elif v and shape(x, y):
                            v = False
                    hits += v
            out[py * size + px] = round(255 * hits / (SS * SS))
    return bytes(out)


def logo_mask(png):
    _, _, rows = read_png(png)
    x0, y0, x1, y1 = LOGO_BOX
    out = bytearray()
    for y in range(y0, y1):
        row = rows[y]
        for x in range(x0, x1):
            out.append(max(row[3 * x:3 * x + 3]))
    return x1 - x0, y1 - y0, bytes(out)


def c_array(name, data, width):
    lines = [f"static const unsigned char {name}[{len(data)}] = {{"]
    for i in range(0, len(data), width):
        lines.append("  " + ",".join(str(b) for b in data[i:i + width]) + ",")
    lines.append("};")
    return "\n".join(lines)


def write_png(path, width, height, rgb):
    raw = b"".join(b"\x00" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height))

    def chunk(ctype, body):
        c = ctype + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        f.write(chunk(b"IEND", b""))


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: gen-icons.py <logo.png> [--sheet out.png]")
    masks = [(name, size, raster(fn(), size)) for name, size, fn in ICONS]

    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
        cell, zoom = 80, 1
        w, h = cell * len(masks), cell
        rgb = bytearray(w * h * 3)
        for i, (_, size, m) in enumerate(masks):
            for y in range(size):
                for x in range(size):
                    v = m[y * size + x]
                    o = ((y + 4) * w + i * cell + 4 + x) * 3
                    rgb[o:o + 3] = bytes((v, v, v))
        write_png(out, w, h, bytes(rgb))
        return

    print("/* Generated by gen-icons.py. Do not edit. */")
    lw, lh, logo = logo_mask(sys.argv[1])
    print(f"#define LOGO_W {lw}\n#define LOGO_H {lh}")
    print(c_array("logo_mask", logo, lw))
    for name, size, m in masks:
        print(f"#define ICON_{name.upper()}_SIZE {size}")
        print(c_array(f"icon_{name}", m, size))


if __name__ == "__main__":
    main()
