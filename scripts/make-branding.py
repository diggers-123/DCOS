#!/usr/bin/env python3
"""Draws every DCOS brand asset from code, so the look can be tweaked and rebuilt.

Style rules (from Diggers): dark, flat, solid shapes with a hint of Windows 10.
Mostly straight lines with angled cuts, a few small curves, and every corner
very slightly rounded so nothing ends in a sharp point. No gradients or glass. Needs Pillow:  pip install pillow
Run:  python3 scripts/make-branding.py   (writes into branding/)
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "branding"

# Palette (from Diggers' reference; the light peach #FDA481 is deliberately left out)
NIGHT = "#181A2F"     # background
NAVY = "#242E49"      # panels
SLATE = "#37415C"     # borders, muted shapes
CRIMSON = "#B4182D"   # accent
WINE = "#54162B"      # deep accent
TEXT = "#E6E8F0"      # off-white for text on dark

TAN = 0.41421356      # tan(22.5deg): how much a 45deg chamfer shrinks when inset

FILLET = 0.10         # tiny rounding on every corner (letter units)
SOFT = 0.30           # bigger rounding on the angled cuts, so they read as small curves


def fillet(poly, default=FILLET, steps=8):
    """Round every corner. A point may be (x, y) or (x, y, radius)."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else default) for p in poly]
    out = []
    n = len(pts)
    for i in range(n):
        ax, ay, _ = pts[i - 1]
        px, py, r = pts[i]
        bx, by, _ = pts[(i + 1) % n]
        la = ((ax - px) ** 2 + (ay - py) ** 2) ** 0.5
        lb = ((bx - px) ** 2 + (by - py) ** 2) ** 0.5
        d = min(r, la / 2, lb / 2)
        if d <= 0:
            out.append((px, py))
            continue
        p1 = (px + (ax - px) / la * d, py + (ay - py) / la * d)
        p2 = (px + (bx - px) / lb * d, py + (by - py) / lb * d)
        for k in range(steps + 1):
            t = k / steps
            out.append(((1 - t) ** 2 * p1[0] + 2 * (1 - t) * t * px + t * t * p2[0],
                        (1 - t) ** 2 * p1[1] + 2 * (1 - t) * t * py + t * t * p2[1]))
    return out

# ---------------------------------------------------------------- letter shapes
# Units: each letter is W wide, H tall, strokes T thick, corners cut by C.
W, H, T, C, GAP = 5.0, 7.0, 1.25, 1.5, 1.15


def octagon(x0, y0, x1, y1, c, corners="tl tr br bl", soft=SOFT):
    """Rectangle with chosen corners cut at 45 degrees (cuts softly rounded)."""
    k = corners.split()
    pts = []
    pts += [(x0, y0 + c, soft), (x0 + c, y0, soft)] if "tl" in k else [(x0, y0)]
    pts += [(x1 - c, y0, soft), (x1, y0 + c, soft)] if "tr" in k else [(x1, y0)]
    pts += [(x1, y1 - c, soft), (x1 - c, y1, soft)] if "br" in k else [(x1, y1)]
    pts += [(x0 + c, y1, soft), (x0, y1 - c, soft)] if "bl" in k else [(x0, y1)]
    return pts


def ring(corners):
    """Outer shape plus the hole inside it (same corners, inset by T)."""
    ci = C - T * TAN
    return [("+", octagon(0, 0, W, H, C, corners)),
            ("-", octagon(T, T, W - T, H - T, ci, corners, soft=SOFT * 0.45))]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


m0, m1 = (H - T) / 2, (H + T) / 2   # middle bar of S
ci = C - T * TAN                     # inner cut size
si = SOFT * 0.45                     # inner cut rounding
g0, g1 = m0 - 0.15, m1 + 0.15         # opening of the C

LETTERS = {
    "D": ring("tr br"),
    "O": ring("tl tr br bl"),
    "C": [("+", [
        (W, g0), (W, C, SOFT), (W - C, 0, SOFT), (C, 0, SOFT), (0, C, SOFT),
        (0, H - C, SOFT), (C, H, SOFT), (W - C, H, SOFT), (W, H - C, SOFT), (W, g1),
        (W - T, g1), (W - T, H - T - ci, si), (W - T - ci, H - T, si),
        (T + ci, H - T, si), (T, H - T - ci, si), (T, T + ci, si), (T + ci, T, si),
        (W - T - ci, T, si), (W - T, T + ci, si), (W - T, g0),
    ])],
    "S": [("+", [
        (C, 0, SOFT), (W, 0), (W, T), (T, T), (T, m0), (W, m0, SOFT * 0.6),
        (W, H - C, SOFT), (W - C, H, SOFT), (0, H), (0, H - T), (W - T, H - T),
        (W - T, m1), (0, m1, SOFT * 0.6), (0, C, SOFT),
    ])],
}


def word_ops(word, x=0.0, y=0.0, s=1.0):
    ops = []
    for ch in word:
        for mode, poly in LETTERS[ch]:
            ops.append((mode, [(x + px * s, y + py * s) for px, py in fillet(poly)]))
        x += (W + GAP) * s
    return ops


def word_width(word, s=1.0):
    return (len(word) * W + (len(word) - 1) * GAP) * s


def tile_ops(x, y, size):
    """The DCOS tile: a solid crimson square with a cut corner and a wine wedge."""
    c = size * 0.28
    u = size / H  # one letter unit, so corner rounding matches the letters
    tile = [(px, py, r * u) for px, py, *rest in octagon(x, y, x + size, y + size, c, "tr")
            for r in [rest[0] if rest else FILLET]]
    return [("+", fillet(tile)),
            ("w", [(x - 1, y + size + 1), (x + size + 1, y + size * 0.52), (x + size + 1, y + size + 1)])]


# ---------------------------------------------------------------- rendering
SS = 4  # supersampling for smooth edges


def paint(img, ops, color, accent=WINE):
    """Draw add/subtract polygon ops onto img in one colour (with 'w' = accent)."""
    big = (img.width * SS, img.height * SS)
    mask = Image.new("L", big, 0)
    acc = Image.new("L", big, 0)
    dm, da = ImageDraw.Draw(mask), ImageDraw.Draw(acc)
    for mode, poly in ops:
        p = [(px * SS, py * SS) for px, py in poly]
        if mode == "+":
            dm.polygon(p, fill=255)
        elif mode == "-":
            dm.polygon(p, fill=0)
        elif mode == "w":
            da.polygon(p, fill=255)
    mask = mask.resize(img.size, Image.LANCZOS)
    acc = acc.resize(img.size, Image.LANCZOS)
    from PIL import ImageChops
    acc = ImageChops.multiply(acc, mask)  # accent only shows inside the shape
    img.paste(Image.new(img.mode, img.size, color), (0, 0), mask)
    img.paste(Image.new(img.mode, img.size, accent), (0, 0), acc)


def svg(path, w, h, layers, bg=None):
    body = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}">']
    if bg:
        body.append(f'<rect width="{w:g}" height="{h:g}" fill="{bg}"/>')
    for ops, color in layers:
        d = ""
        for mode, poly in ops:
            if mode != "+" and mode != "-":
                continue
            d += "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in poly) + "Z "
        if d:
            body.append(f'<path fill-rule="evenodd" fill="{color}" d="{d.strip()}"/>')
        wedges = [poly for mode, poly in ops if mode == "w"]
        if wedges and d:
            cid = f"clip{len(body)}"
            body.append(f'<clipPath id="{cid}"><path d="{d.strip()}"/></clipPath>')
            for poly in wedges:
                pts = " ".join(f"{x:.3f},{y:.3f}" for x, y in poly)
                body.append(f'<polygon fill="{WINE}" clip-path="url(#{cid})" points="{pts}"/>')
    body.append("</svg>")
    path.write_text("\n".join(body) + "\n")


def lockup(img, cx, cy, height, color=TEXT):
    """Tile + DCOS wordmark centred on (cx, cy); height = letter height in px."""
    s = height / H
    tile = height
    gap = height * 0.55
    total = tile + gap + word_width("DCOS", s)
    x0 = cx - total / 2
    y0 = cy - height / 2
    paint(img, tile_ops(x0, y0, tile), CRIMSON)
    paint(img, word_ops("DCOS", x0 + tile + gap, y0, s), color)


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "logo").mkdir(exist_ok=True)
    (OUT / "wallpapers").mkdir(exist_ok=True)

    # Vector logo files.
    s = 20
    ww, hh = word_width("DCOS", s), H * s
    svg(OUT / "logo/dcos-wordmark.svg", ww, hh, [(word_ops("DCOS", 0, 0, s), TEXT)])
    svg(OUT / "logo/dcos-tile.svg", hh, hh, [(tile_ops(0, 0, hh), CRIMSON)])
    gap = hh * 0.55
    svg(OUT / "logo/dcos-lockup.svg", hh + gap + ww, hh,
        [(tile_ops(0, 0, hh), CRIMSON), (word_ops("DCOS", hh + gap, 0, s), TEXT)])

    # PNG logos (transparent background).
    img = Image.new("RGBA", (1200, 300), (0, 0, 0, 0))
    lockup(img, 600, 150, 180)
    img.save(OUT / "logo/dcos-lockup.png")
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    paint(img, tile_ops(56, 56, 400), CRIMSON)
    img.save(OUT / "logo/dcos-tile-512.png")
    img.resize((64, 64), Image.LANCZOS).save(OUT / "logo/dcos-tile-64.png")

    # Boot menu splash (syslinux needs exactly 640x480). Menu text is drawn
    # on top of the lower part, so the logo sits in the top band.
    img = Image.new("RGB", (640, 480), NIGHT)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 640, 6], fill=CRIMSON)
    d.rectangle([0, 474, 640, 480], fill=WINE)
    lockup(img, 320, 78, 54)
    d.rectangle([60, 128, 580, 129], fill=SLATE)
    img.save(OUT / "splash.png")

    # Wallpapers: flat angled bands, no gradients.
    for name, (w, h) in {"dcos-1080p": (1920, 1080), "dcos-4k": (3840, 2160)}.items():
        k = w / 1920
        img = Image.new("RGB", (w, h), NIGHT)
        bands = [
            (NAVY,    [(1180, 0), (1920, 0), (1920, 1080), (620, 1080)]),
            (SLATE,   [(1560, 0), (1920, 0), (1920, 1080), (1000, 1080)]),
            (WINE,    [(1720, 0), (1920, 0), (1920, 1080), (1160, 1080)]),
            (CRIMSON, [(1790, 0), (1838, 0), (1278, 1080), (1230, 1080)]),
        ]
        for color, poly in bands:
            paint(img, [("+", [(x * k, y * k) for x, y in poly])], color)
        lockup(img, 260 * k, 1000 * k, 34 * k)
        img.save(OUT / f"wallpapers/{name}.png", optimize=True)

    print("Brand assets written to", OUT)


if __name__ == "__main__":
    main()
