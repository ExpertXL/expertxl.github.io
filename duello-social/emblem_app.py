"""The Düello emblem exactly as the app draws it (Emblem.kt + Theme.kt emblemAccessory), rendered with PIL.

Big gold-rimmed shield with the gold "D", two crossed swords behind it (only the hilts show),
and, for the New Year look, the Santa hat on the shield's top-right corner.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SS = 4  # supersampling


def _quad(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(1, n + 1))]


def _cub(p0, p1, p2, p3, n=32):
    return [tuple((1 - t) ** 3 * p0[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i] + t ** 3 * p3[i] for i in (0, 1))
            for t in (j / n for j in range(1, n + 1))]


def _shield(top, half, shoulder, bottom):
    pts = [(0, -top)]
    pts += _quad((0, -top), (half / 2, -shoulder - (top - shoulder) * 0.22), (half, -shoulder))
    pts += [(half, -4)]
    pts += _cub((half, -4), (half, bottom * 36 / 78 if half == 72 else 30), (half * 40 / 72, bottom * 62 / 78 if half == 72 else 53), (0, bottom))
    pts += _cub((0, bottom), (-half * 40 / 72, bottom * 62 / 78 if half == 72 else 53), (-half, bottom * 36 / 78 if half == 72 else 30), (-half, -4))
    pts += [(-half, -shoulder)]
    pts += _quad((-half, -shoulder), (-half / 2, -shoulder - (top - shoulder) * 0.22), (0, -top))
    return pts


# Emblem.kt paths: SHIELD (0,-78) q(36,-64)->(72,-60) ... ; SHIELD_IN (0,-68) q(31,-56)->(63,-52) ...
SHIELD = [(0, -78)] + _quad((0, -78), (36, -64), (72, -60)) + [(72, -4)] + _cub((72, -4), (72, 36), (40, 62), (0, 78)) \
    + _cub((0, 78), (-40, 62), (-72, 36), (-72, -4)) + [(-72, -60)] + _quad((-72, -60), (-36, -64), (0, -78))
SHIELD_IN = [(0, -68)] + _quad((0, -68), (31, -56), (63, -52)) + [(63, -4)] + _cub((63, -4), (63, 30), (35, 53), (0, 67)) \
    + _cub((0, 67), (-35, 53), (-63, 30), (-63, -4)) + [(-63, -52)] + _quad((-63, -52), (-31, -56), (0, -68))
BLADE = [(-11, -190), (0, -212), (11, -190), (11, 0), (-11, 0)]
GOLD = (0xF2, 0xB5, 0x35)


def _grad(size, stops, p0, p1):
    """Linear gradient image along p0 -> p1 (pixel coords)."""
    w, h = size
    import numpy as np
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t = ((xs - p0[0]) * dx + (ys - p0[1]) * dy) / max(1e-6, dx * dx + dy * dy)
    t = np.clip(t, 0, 1)
    out = np.zeros((h, w, 3), np.float32)
    n = len(stops) - 1
    for i in range(n):
        a, b = np.array(stops[i], np.float32), np.array(stops[i + 1], np.float32)
        lo, hi = i / n, (i + 1) / n
        m = (t >= lo) & (t <= hi)
        k = ((t - lo) / (hi - lo))[..., None]
        out[m] = (a + (b - a) * k)[m]
    return Image.fromarray(out.astype("uint8"), "RGB")


def _fill(im, pts, fill):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    if isinstance(fill, Image.Image):
        im.paste(fill, (0, 0), mask)
    else:
        im.paste(fill, (0, 0), mask)


def santa_hat(d, left, right, base):
    """Theme.kt santaHat."""
    w = right - left
    tip = (right + w * 0.05, base - w * 0.45)
    pts = [(left + w * 0.04, base)] + _quad((left + w * 0.04, base), (left + w * 0.35, base - w * 0.75), tip) + [(right - w * 0.04, base)]
    d.polygon(pts, fill=(0xE2, 0x3B, 0x3B))
    d.rounded_rectangle([left, base - w * 0.09, right, base + w * 0.09], radius=int(w * 0.09), fill=(255, 255, 255))
    d.ellipse([tip[0] - w * 0.1, tip[1] - w * 0.1, tip[0] + w * 0.1, tip[1] + w * 0.1], fill=(255, 255, 255))


def render(size, hat=True):
    """RGBA emblem of size x size px, laid out like Emblem(width = size)."""
    S = size * SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    k = S / 320
    ox, oy = S / 2, S * 150 / 320

    # swords: translate(o) scale(k) translate(0,4) rotate(deg) translate(0,100)
    for deg, grip in ((-44, (0x3F, 0xB2, 0x6A)), (44, (0xF2, 0x5C, 0x7A))):
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)

        def P(x, y):
            y += 100
            x, y = x * c - y * s, x * s + y * c
            return (ox + x * k, oy + (y + 4) * k)

        blade = [P(*p) for p in BLADE]
        g = _grad(im.size, [(0xC9, 0xD4, 0xE6), (255, 255, 255), (0x9A, 0xA7, 0xBE)], P(-11, -100), P(11, -100))
        _fill(im, blade, g)
        d = ImageDraw.Draw(im)
        # guard and grip with round ends, as on the app icon
        for x0, y0, x1, y1, w, col in ((0, 24, 0, 58, 17, grip), (-29, 9, 29, 9, 18, GOLD)):
            d.line([P(x0, y0), P(x1, y1)], fill=col, width=int(w * k))
            for e in (P(x0, y0), P(x1, y1)):
                q = w * k / 2
                d.ellipse([e[0] - q, e[1] - q, e[0] + q, e[1] + q], fill=col)
        cx, cy = P(0, 72)
        rr = 13 * k
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=GOLD)

    # shield at 1.54x
    sk = 1.54 * k
    T = lambda pts, dy=0: [(ox + x * sk, oy + (y + dy) * sk) for x, y in pts]
    _fill(im, T(SHIELD, 7), (0x1A, 0x0A, 0x35))
    _fill(im, T(SHIELD), _grad(im.size, [(0xFF, 0xE4, 0x8A), (0xC6, 0x8E, 0x1C)], (ox, oy - 78 * sk), (ox, oy + 78 * sk)))
    _fill(im, T(SHIELD_IN), _grad(im.size, [(0x6A, 0x3F, 0xC4), (0x3A, 0x1C, 0x6E)], (ox - 63 * sk, oy - 68 * sk), (ox + 20 * sk, oy + 60 * sk)))

    # the D: Baloo 2 ExtraBold, cap height 72 units, centred 4 units above the shield centre
    font = ImageFont.truetype(os.path.join(HERE, "baloo2_extrabold.ttf"), 400)
    l, t, r_, b = font.getbbox("D")
    glyph = Image.new("L", (r_ - l, b - t), 0)
    ImageDraw.Draw(glyph).text((-l, -t), "D", font=font, fill=255)
    gh = 72 * sk
    glyph = glyph.resize((max(1, int(glyph.width * gh / glyph.height)), int(gh)), Image.LANCZOS)
    gx, gy = int(ox - glyph.width / 2), int(oy - 4 * sk - gh / 2)
    shadow = Image.new("RGB", glyph.size, (0x8A, 0x5A, 0x00))
    im.paste(shadow, (gx, gy + int(4 * sk)), glyph)
    face = _grad(glyph.size, [(0xFF, 0xF6, 0xC8), (0xF7, 0xC9, 0x48), (0xC6, 0x8E, 0x1C)], (0, 0), (0, glyph.height))
    im.paste(face, (gx, gy), glyph)

    if hat:  # emblemAccessory: rotate(18, (0.72w, 0.16h)) { santaHat(0.58w, 0.86w, 0.2h) }
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        santa_hat(ImageDraw.Draw(lay), S * 0.58, S * 0.86, S * 0.2)
        lay = lay.rotate(-18, resample=Image.BICUBIC, center=(S * 0.72, S * 0.16))
        im.alpha_composite(lay)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    render(600).save("/tmp/emblem_app.png")
