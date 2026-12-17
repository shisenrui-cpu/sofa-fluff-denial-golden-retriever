#!/usr/bin/env python3
"""Sofa Fluff Denial: an original editorial cartoon drawn in pure Python.

Close-up variant: a golden retriever sits enthroned on a mountain of
exploded cushion stuffing, eyes closed in serene smugness, paws
crossed, insisting "THE SOFA STARTED IT."  Standard library only:
shapes are rasterised on a 2x supersampled canvas and encoded as a
1024x1024 PNG.
"""

import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
OUT = 1024

INK = (54, 36, 28)
WALL = (244, 197, 120)
RAY = (250, 219, 158)
FLOOR = (146, 94, 60)
SOFA = (199, 91, 57)
SOFA_LIGHT = (219, 120, 78)
SOFA_DARK = (158, 66, 40)
CUSHION = (226, 138, 88)
GOLD = (235, 172, 78)
GOLD_DARK = (202, 130, 46)
GOLD_LIGHT = (248, 203, 124)
CREAM = (253, 242, 218)
FLUFF = (255, 253, 247)
FLUFF_SHADE = (216, 224, 230)
WHITE = (255, 255, 255)
TEAL = (31, 122, 120)

canvas = bytearray(W * W * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    canvas[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, color)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - half) * SS, (cx + half) * SS, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def poly(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i], nodes[i + 1], color)


def bezier(p0, p1, p2, p3, steps=28):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def shape(segments, color):
    pts = []
    for seg in segments:
        pts.extend(bezier(seg[0], seg[1], seg[2], seg[3])[:-1])
    poly(pts, color)
    return pts


def line(points, width, color):
    r = width / 2
    for i in range(len(points) - 1):
        (x0, y0), (x1, y1) = points[i], points[i + 1]
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for s in range(steps + 1):
            t = s / steps
            circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def puff(cx, cy, r):
    for dx, dy, rr in ((-0.55, 0.25, 0.62), (0.55, 0.28, 0.6), (0, 0.45, 0.7)):
        circle(cx + dx * r, cy + dy * r + 4, rr * r, FLUFF_SHADE)
    for dx, dy, rr in ((-0.6, 0.1, 0.62), (0.6, 0.12, 0.6), (0, -0.25, 0.78), (0, 0.3, 0.72)):
        circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, s, scale, color):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale - 1, cy + (row + 1) * scale - 1, color)
        x += 6 * scale


def backdrop():
    rect(0, 0, 1024, 1024, WALL)
    # explosion sunburst radiating from behind the throne
    cx, cy = 580, 520
    for i in range(24):
        a0 = i * math.pi / 12
        a1 = a0 + math.pi / 24
        if i % 2 == 0:
            poly([(cx, cy),
                  (cx + 900 * math.cos(a0), cy + 900 * math.sin(a0)),
                  (cx + 900 * math.cos(a1), cy + 900 * math.sin(a1))], RAY)
    rect(0, 880, 1024, 1024, FLOOR)
    for y in (928, 976):
        rect(0, y, 1024, y + 5, (122, 76, 46))


def sofa():
    # tall rust backrest filling the lower frame
    rounded_rect(56, 470, 968, 880, 80, INK)
    rounded_rect(70, 484, 954, 868, 72, SOFA)
    for x in (300, 580, 820):
        line([(x, 520), (x, 800)], 6, SOFA_DARK)
    for cx in (186, 440, 700, 884):                     # button tufts
        for cy in (580, 700):
            circle(cx, cy, 10, SOFA_DARK)
    # arms, cropped by the frame edges for a close-up feel
    for x0 in (-40, 884):
        rounded_rect(x0, 606, x0 + 190, 920, 64, INK)
        rounded_rect(x0 + 14, 620, x0 + 176, 906, 56, SOFA_LIGHT)
    # one cushion survived, far left, looking nervous
    rounded_rect(120, 716, 372, 852, 38, INK)
    rounded_rect(134, 730, 358, 838, 32, CUSHION)
    line([(160, 762), (332, 762)], 5, SOFA_DARK)
    # the victim: torn cushion shell leaning at the right
    poly([(756, 852), (788, 668), (846, 736), (890, 656), (936, 760),
          (930, 868), (830, 884)], INK)
    poly([(772, 838), (798, 696), (844, 756), (886, 690), (918, 762),
          (914, 850), (834, 864)], CUSHION)
    poly([(806, 812), (840, 750), (874, 806), (896, 762), (902, 828),
          (848, 844)], (96, 38, 22))
    # escaped spring, still wobbling
    spring = [(866 + 24 * math.cos(t), 640 - t * 15) for t in
              [i * 0.55 for i in range(15)]]
    line(spring, 9, INK)
    line(spring, 5, (160, 168, 178))


def fluff_throne():
    """A mountain of stuffing the dog reigns from."""
    for cx, cy, r in ((330, 640, 74), (452, 580, 82), (580, 556, 88),
                      (712, 584, 80), (812, 656, 70), (252, 742, 66),
                      (884, 756, 62), (420, 700, 78), (740, 706, 76)):
        puff(cx, cy, r)
    # airborne debris
    for cx, cy, r in ((150, 470, 36), (920, 420, 40), (842, 262, 32),
                      (236, 330, 30), (960, 580, 30), (96, 640, 32)):
        puff(cx, cy, r)
    for (x0, y0, x1, y1) in ((186, 516, 218, 550), (884, 466, 852, 502),
                             (810, 306, 788, 342), (268, 372, 292, 406)):
        line([(x0, y0), (x1, y1)], 7, INK)


def dog():
    cx = 580
    # tail curled around the throne, tip wagging
    line(bezier((742, 820), (872, 852), (936, 782), (908, 700)), 58, INK)
    line(bezier((742, 820), (872, 852), (936, 782), (908, 700)), 44, GOLD)
    line(bezier((908, 700), (898, 662), (868, 640), (836, 646)), 36, GOLD_LIGHT)
    # haunches buried in fluff, hind paws poking out
    ellipse(cx - 168, 800, 118, 100, INK)
    ellipse(cx - 168, 794, 108, 92, GOLD)
    ellipse(cx + 168, 800, 118, 100, INK)
    ellipse(cx + 168, 794, 108, 92, GOLD)
    for px in (cx - 238, cx + 238):
        ellipse(px, 884, 82, 38, INK)
        ellipse(px, 878, 74, 32, GOLD_LIGHT)
        for dx in (-30, 0, 30):
            line([(px + dx, 860), (px + dx, 882)], 7, INK)
    # proud upright body
    shape([((cx - 118, 560), (cx - 128, 730), (cx - 104, 856), (cx, 874)),
           ((cx, 874), (cx + 104, 856), (cx + 128, 730), (cx + 118, 560)),
           ((cx + 118, 560), (cx + 64, 496), (cx - 64, 496), (cx - 118, 560))], INK)
    shape([((cx - 104, 568), (cx - 114, 726), (cx - 92, 842), (cx, 858)),
           ((cx, 858), (cx + 92, 842), (cx + 114, 726), (cx + 104, 568)),
           ((cx + 104, 568), (cx + 56, 512), (cx - 56, 512), (cx - 104, 568))], GOLD)
    shape([((cx - 54, 584), (cx - 62, 716), (cx - 40, 826), (cx, 840)),
           ((cx, 840), (cx + 40, 826), (cx + 62, 716), (cx + 54, 584)),
           ((cx + 54, 584), (cx + 28, 548), (cx - 28, 548), (cx - 54, 584))], CREAM)
    # front paws crossed over the chest: case closed
    line(bezier((cx - 96, 640), (cx - 30, 716), (cx + 44, 742), (cx + 96, 724)), 66, INK)
    line(bezier((cx - 96, 640), (cx - 30, 716), (cx + 44, 742), (cx + 96, 724)), 52, GOLD)
    line(bezier((cx + 96, 640), (cx + 30, 700), (cx - 44, 726), (cx - 96, 708)), 66, INK)
    line(bezier((cx + 96, 640), (cx + 30, 700), (cx - 44, 726), (cx - 96, 708)), 52, GOLD_LIGHT)
    for px, py in ((cx + 104, 720), (cx - 104, 704)):
        ellipse(px, py, 40, 30, INK)
        ellipse(px, py - 3, 33, 24, GOLD_LIGHT)
        for dx in (-14, 8):
            line([(px + dx, py - 16), (px + dx, py + 2)], 6, INK)
    # ears, long and unbothered
    shape([((cx - 128, 330), (cx - 214, 368), (cx - 220, 560), (cx - 140, 612)),
           ((cx - 140, 612), (cx - 94, 576), (cx - 96, 430), (cx - 128, 330))], INK)
    shape([((cx - 122, 350), (cx - 192, 384), (cx - 198, 544), (cx - 142, 588)),
           ((cx - 142, 588), (cx - 110, 552), (cx - 112, 434), (cx - 122, 350))], GOLD_DARK)
    shape([((cx + 128, 330), (cx + 214, 368), (cx + 220, 560), (cx + 140, 612)),
           ((cx + 140, 612), (cx + 94, 576), (cx + 96, 430), (cx + 128, 330))], INK)
    shape([((cx + 122, 350), (cx + 192, 384), (cx + 198, 544), (cx + 142, 588)),
           ((cx + 142, 588), (cx + 110, 552), (cx + 112, 434), (cx + 122, 350))], GOLD_DARK)
    # big serene head, chin up
    ellipse(cx, 416, 168, 156, INK)
    ellipse(cx, 412, 158, 147, GOLD)
    ellipse(cx, 338, 108, 68, GOLD_LIGHT)
    # muzzle with a smug one-sided smile
    ellipse(cx, 492, 94, 66, INK)
    ellipse(cx, 488, 86, 59, CREAM)
    ellipse(cx, 458, 40, 28, INK)
    ellipse(cx - 14, 447, 13, 8, (124, 102, 92))
    line([(cx, 484), (cx, 508)], 8, INK)
    line(bezier((cx - 44, 522), (cx - 6, 540), (cx + 44, 536), (cx + 66, 512)), 9, INK)
    circle(cx + 70, 508, 7, INK)                        # smirk dimple
    # eyes closed in blissful denial, brows high
    line(bezier((cx - 108, 408), (cx - 82, 432), (cx - 48, 432), (cx - 28, 408)), 11, INK)
    line(bezier((cx + 28, 408), (cx + 48, 432), (cx + 82, 432), (cx + 108, 408)), 11, INK)
    line(bezier((cx - 112, 356), (cx - 76, 338), (cx - 40, 340), (cx - 24, 354)), 10, INK)
    line(bezier((cx + 24, 354), (cx + 40, 340), (cx + 76, 338), (cx + 112, 356)), 10, INK)
    ellipse(cx - 122, 472, 30, 17, (240, 160, 130))
    ellipse(cx + 122, 472, 30, 17, (240, 160, 130))
    # crown of fluff, worn like royalty; a fluff beard for gravitas
    puff(cx, 252, 66)
    puff(cx - 88, 282, 44)
    puff(cx + 90, 280, 46)
    puff(cx, 210, 46)
    puff(cx - 128, 540, 36)
    puff(cx + 130, 542, 38)


def speech():
    # bubble top-left, tail pointing at the accused
    poly([(330, 300), (452, 440), (392, 312)], INK)
    poly([(338, 302), (442, 422), (394, 308)], WHITE)
    rounded_rect(56, 48, 468, 326, 56, INK)
    rounded_rect(70, 62, 454, 312, 46, WHITE)
    text(262, 86, "THE SOFA", 8, INK)
    text(262, 162, "STARTED", 8, INK)
    text(262, 238, "IT.", 8, INK)


def foreground():
    # fluff drifts swallowing the bottom of the frame
    for cx, cy, r in ((140, 946, 72), (330, 972, 80), (540, 958, 76),
                      (742, 974, 82), (930, 948, 70), (240, 896, 52),
                      (856, 900, 54), (580, 912, 56)):
        puff(cx, cy, r)
    # a teal throw pillow, the only witness, saying nothing
    poly([(96, 812), (196, 776), (224, 868), (124, 902)], INK)
    poly([(108, 814), (190, 784), (212, 858), (130, 888)], TEAL)
    circle(160, 838, 9, (20, 82, 79))
    for px, py in ((96, 812), (196, 776), (224, 868), (124, 902)):
        circle(px, py, 10, (222, 170, 60))              # tassels
    # scraps of rust fabric torn from the cushion, caught in the drifts
    for pts in ([(420, 902), (478, 884), (462, 926)],
                [(664, 896), (720, 880), (706, 920)],
                [(262, 842), (312, 828), (298, 864)]):
        poly(pts, SOFA)
        line([pts[0], pts[1]], 5, INK)


def draw():
    backdrop()
    sofa()
    fluff_throne()
    dog()
    speech()
    foreground()


def encode_png():
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        for x in range(OUT):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    assert len(png) <= 1048576, f"entry.png over 1 MiB: {len(png)}"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(png)
    print(f"wrote entry.png (1024x1024, {len(png)} bytes)")


if __name__ == "__main__":
    main()
