#!/usr/bin/env python3
"""Generate the brand icon set (SVG, PNG, ICO, ICNS). Run: .venv/bin/python scripts/gen_icon.py"""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS, STUDIO = ROOT / "assets", ROOT / "studio"

CANVAS, MARGIN = 1024, 100
BODY = CANVAS - 2 * MARGIN
STOPS = [(0.0, "#38BDF8"), (0.5, "#2563EB"), (1.0, "#1E3A8A")]
PHONE_FILL = "#2563EB"
SW = 30  # white stroke width in canvas units

# Symbol geometry (1024 canvas): back desktop window, front phone, nodes, check.
DESKTOP = (232, 288, 662, 624)
TITLEBAR_Y = 372
PHONE = (572, 404, 780, 744)
NODES = [(318, 520), (410, 450), (500, 530)]
CHECK = [(622, 576), (664, 618), (730, 532)]


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def squircle_points(x0, y0, size, n=5.0, steps=360):
    c, r = x0 + size / 2, size / 2
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ct, st = math.cos(t), math.sin(t)
        pts.append((c + r * math.copysign(abs(ct) ** (2 / n), ct),
                    c + r * math.copysign(abs(st) ** (2 / n), st)))
    return pts


def gradient(size):
    """Diagonal (top-left -> bottom-right) 3-stop gradient."""
    cols = [(p, hex_rgb(c)) for p, c in STOPS]
    diag = Image.linear_gradient("L").resize((size, size))  # vertical 0..255
    horiz = diag.transpose(Image.TRANSPOSE)
    t = ImageChops.add(diag, horiz, scale=2)  # (x+y)/2
    lut = []
    for ch in range(3):
        for v in range(256):
            p = v / 255
            for (p0, c0), (p1, c1) in zip(cols, cols[1:]):
                if p <= p1:
                    f = (p - p0) / (p1 - p0)
                    lut.append(round(c0[ch] + (c1[ch] - c0[ch]) * f))
                    break
    r, g, b = (t.point(lut[i * 256:(i + 1) * 256]) for i in range(3))
    return Image.merge("RGB", (r, g, b))


def draw_symbol(d, k, ox, oy):
    """Draw the white symbol; k scales canvas units, (ox, oy) offsets."""
    def P(x, y):
        return ((x - ox) * k, (y - oy) * k)

    def R(b):
        return [*P(b[0], b[1]), *P(b[2], b[3])]

    w = max(1, round(SW * k))
    d.rounded_rectangle(R(DESKTOP), radius=44 * k, outline="white", width=w)
    d.line([P(DESKTOP[0], TITLEBAR_Y), P(DESKTOP[2], TITLEBAR_Y)], fill="white", width=w)
    nodes = [P(*n) for n in NODES]
    d.line(nodes, fill="white", width=max(1, round(18 * k)), joint="curve")
    nr = 24 * k
    for x, y in nodes:
        d.ellipse([x - nr, y - nr, x + nr, y + nr], fill="white")
    d.rounded_rectangle(R(PHONE), radius=48 * k, fill=PHONE_FILL, outline="white", width=w)
    pts = [P(*p) for p in CHECK]
    d.line(pts, fill="white", width=w, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill="white")


def render(out_px, margin, shadow):
    """margin: transparent border in canvas units around the squircle."""
    ss = 4 if out_px <= 256 else 2
    S = out_px * ss
    span = BODY + 2 * margin
    k = S / span
    origin = MARGIN - margin
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon([((x - origin) * k, (y - origin) * k)
                                  for x, y in squircle_points(MARGIN, MARGIN, BODY)], fill=255)
    body = gradient(S).convert("RGBA")
    d = ImageDraw.Draw(body)
    draw_symbol(d, k, origin, origin)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sh.paste((10, 24, 70, 110), (0, round(14 * k)), mask)
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18 * k)))
    canvas.paste(body, (0, 0), mask)
    return canvas.resize((out_px, out_px), Image.LANCZOS)


def svg(margin, shadow):
    origin = MARGIN - margin
    span = BODY + 2 * margin
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in squircle_points(MARGIN, MARGIN, BODY))
    stops = "".join(f'<stop offset="{p}" stop-color="{c}"/>' for p, c in STOPS)
    flt = ('<filter id="s" x="-20%" y="-20%" width="140%" height="150%">'
           '<feDropShadow dx="0" dy="14" stdDeviation="18" flood-color="#0a1846" flood-opacity="0.43"/>'
           '</filter>') if shadow else ""
    fattr = ' filter="url(#s)"' if shadow else ""
    nodes = " ".join(f"{x},{y}" for x, y in NODES)
    chk = " ".join(f"{x},{y}" for x, y in CHECK)
    dx0, dy0, dx1, dy1 = DESKTOP
    px0, py0, px1, py1 = PHONE
    circles = "".join(f'<circle cx="{x}" cy="{y}" r="24"/>' for x, y in NODES)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{origin} {origin} {span} {span}" '
            f'width="{CANVAS}" height="{CANVAS}">'
            f'<defs><linearGradient id="g" x1="{MARGIN}" y1="{MARGIN}" x2="{MARGIN + BODY}" '
            f'y2="{MARGIN + BODY}" gradientUnits="userSpaceOnUse">{stops}</linearGradient>{flt}</defs>'
            f'<polygon points="{pts}" fill="url(#g)"{fattr}/>'
            f'<g fill="none" stroke="#FFFFFF" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round">'
            f'<rect x="{dx0}" y="{dy0}" width="{dx1 - dx0}" height="{dy1 - dy0}" rx="44"/>'
            f'<line x1="{dx0}" y1="{TITLEBAR_Y}" x2="{dx1}" y2="{TITLEBAR_Y}" stroke-linecap="butt"/>'
            f'<polyline points="{nodes}" stroke-width="18"/>'
            f'<rect x="{px0}" y="{py0}" width="{px1 - px0}" height="{py1 - py0}" rx="48" fill="{PHONE_FILL}"/>'
            f'<polyline points="{chk}"/></g>'
            f'<g fill="#FFFFFF">{circles}</g></svg>\n')


def main():
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "icon.svg").write_text(svg(MARGIN, True))
    (STUDIO / "favicon.svg").write_text(svg(0, False))

    render(1024, MARGIN, True).save(ASSETS / "icon.png")
    _apple()
    ico = render(256, 0, False)
    ico.save(STUDIO / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])

    if sys.platform == "darwin" and shutil.which("sips") and shutil.which("iconutil"):
        build_icns()
    print("icons generated")


def _apple():
    # iOS applies its own mask: opaque full-bleed square, not a squircle.
    sq = Image.new("RGBA", (720, 720))
    sq.paste(gradient(720), (0, 0))
    d = ImageDraw.Draw(sq)
    # symbol scaled to fill: same transform as body (margin 0 -> body spans full canvas)
    draw_symbol(d, 720 / BODY, MARGIN, MARGIN)
    sq.convert("RGB").resize((180, 180), Image.LANCZOS).save(STUDIO / "apple-touch-icon.png")


def build_icns():
    src = ASSETS / "icon.png"
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "icon.iconset"
        iconset.mkdir()
        for base in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                px = base * scale
                name = f"icon_{base}x{base}{'@2x' if scale == 2 else ''}.png"
                subprocess.run(["sips", "-z", str(px), str(px), str(src), "--out", str(iconset / name)],
                               check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(ASSETS / "icon.icns")], check=True)


if __name__ == "__main__":
    main()
