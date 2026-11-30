#!/usr/bin/env python3
"""Düello New Year Reels (December): 1080x1920, 30 fps, drawn with PIL in the app's New Year look
(blue background, falling snow, Santa hat on the "D", the four New Year characters).

  python3 reels_yilbasi.py preview            key frames -> /tmp/ny_preview/*.png
  python3 reels_yilbasi.py render NAME OUT    one finished reel (with sound)
  python3 reels_yilbasi.py all DIR            every reel into DIR
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

import make_post as mp
import reels as R

W, H, FPS = 1080, 1920, 30
GREEN, YELLOW, GREY, CORAL, SUN, CREAM = mp.GREEN, mp.YELLOW, mp.GREY, mp.CORAL, mp.SUN, mp.CREAM
NY1, NY2 = (0x0E, 0x2A, 0x5C), (0x1F, 0x55, 0x96)       # the app's New Year background
ICE = (0xBF, 0xDB, 0xFF)                                 # muted text on blue
EMPTY = (0x2C, 0x52, 0x92)
EMPTY_DARK = (0x16, 0x36, 0x6E)
EDGE = (0x9C, 0xC4, 0xF5)
RED = (0xE2, 0x3B, 0x3B)
F = mp.font
UP = mp.up
ease, back, seg, scaled_text, text = R.ease, R.back, R.seg, R.scaled_text, R.text
EMBLEM = R.EMBLEM

_bg = None


def background():
    global _bg
    if _bg is None:
        im = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=tuple(int(NY1[i] + (NY2[i] - NY1[i]) * k) for i in range(3)))
        _bg = im
    return _bg.copy()


# ---------------------------------------------------------------- snow, like ThemeOverlay in the app
_rnd = random.Random(7)
FLAKES = [(_rnd.random(), 0.5 + _rnd.random(), 0.6 + _rnd.random() * 0.8, _rnd.random(), _rnd.random() * 2 - 1) for _ in range(46)]


def snow(im, t, alpha=150):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x0, speed, size, phase, sway in FLAKES:
        y = ((phase + t / 16 * speed * 1.6) % 1.0) * (H + 60) - 30
        x = x0 * W + math.sin(t / 16 * 6.283 * 2 + phase * 6.283) * 26 * sway
        r = 7 * size
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, alpha))
    im.paste(lay, (0, 0), lay)


def rays(im, cx, cy, t, alpha=9):
    R.rays(im, cx, cy, t, alpha)


# ---------------------------------------------------------------- Santa hat (Theme.kt santaHat), drawn with polygons
def quad(p0, p1, p2, n=24):
    return [((1 - k) ** 2 * p0[0] + 2 * (1 - k) * k * p1[0] + k * k * p2[0], (1 - k) ** 2 * p0[1] + 2 * (1 - k) * k * p1[1] + k * k * p2[1])
            for k in (i / n for i in range(n + 1))]


def santa_hat(d, left, right, base):
    w = right - left
    tip = (right + w * 0.05, base - w * 0.45)
    pts = [(left + w * 0.04, base)] + quad((left + w * 0.04, base), (left + w * 0.35, base - w * 0.75), tip) + [(right - w * 0.04, base)]
    d.polygon(pts, fill=RED)
    d.rounded_rectangle([left, base - w * 0.09, right, base + w * 0.09], radius=int(w * 0.09), fill=(255, 255, 255))
    d.ellipse([tip[0] - w * 0.1, tip[1] - w * 0.1, tip[0] + w * 0.1, tip[1] + w * 0.1], fill=(255, 255, 255))


_emb = {}


def emblem_hat(size):
    """The shield logo with the app's New Year Santa hat on its top corner."""
    size = int(size)
    if size in _emb:
        return _emb[size]
    pad = int(size * 0.25)
    im = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    e = EMBLEM.resize((size, size), Image.LANCZOS)
    im.paste(e, (pad, pad), e)
    hat = Image.new("RGBA", im.size, (0, 0, 0, 0))
    santa_hat(ImageDraw.Draw(hat), pad + size * 0.58, pad + size * 0.86, pad + size * 0.2)
    hat = hat.rotate(-18, resample=Image.BICUBIC, center=(pad + size * 0.72, pad + size * 0.16))
    im.paste(hat, (0, 0), hat)
    _emb[size] = im
    return im


def emblem(im, cx, cy, size, rot=0.0, hat=True):
    if size < 8:
        return
    e = emblem_hat(size) if hat else EMBLEM.resize((int(size), int(size)), Image.LANCZOS)
    if rot:
        e = e.rotate(rot, resample=Image.BICUBIC)
    im.paste(e, (int(cx - e.width / 2), int(cy - e.height / 2)), e)


# ---------------------------------------------------------------- the four New Year characters (Avatars.kt), on a 48 grid
INK = (0x2A, 0x1A, 0x55)
ORANGE = (0xFF, 0x9F, 0x43)
GOLD = (0xFF, 0xD6, 0x5C)
PINK = (0xF2, 0x5C, 0x7A)
CHARS = [  # name, kind, background, fur, extra
    ("Noel Ayı", "bear", (0x2F, 0x6F, 0xD0), (0xC8, 0x86, 0x3F), "santa"),
    ("Atkılı Penguen", "penguin", (0x5A, 0xA9, 0xFF), (0x2A, 0x1A, 0x55), "scarf"),
    ("Ren Tilki", "fox", (0x2F, 0x9E, 0x5A), (0xE0, 0x70, 0x3A), "antlers"),
    ("Elf Kedi", "cat", (0xE2, 0x3B, 0x3B), (0xFF, 0xFF, 0xFF), "elf"),
]
_chars = {}


def character(i, size):
    """Character i as an RGBA tile of `size` px (drawn 4x larger, then shrunk for smooth edges)."""
    key = (i, int(size))
    if key in _chars:
        return _chars[key]
    name, kind, bg, fur, extra = CHARS[i]
    S = int(size) * 4
    u = S / 48
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.28), fill=bg)

    def o(x, y):
        return (x * u, y * u)

    def c(col, x, y, r):
        d.ellipse([(x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u], fill=col)

    def oval(col, x, y, w, h):
        d.ellipse([x * u, y * u, (x + w) * u, (y + h) * u], fill=col)

    def tri(col, a, b, e):
        d.polygon([o(*a), o(*b), o(*e)], fill=col)

    def eyes(y=25, dx=5):
        c(INK, 24 - dx, y, 2.3)
        c(INK, 24 + dx, y, 2.3)

    if kind == "bear":
        c(fur, 13, 15, 6.5); c(fur, 35, 15, 6.5); c(fur, 24, 27, 14.5)
        oval((255, 255, 255, 217), 17, 28, 14, 10); c(INK, 24, 30, 2.2); eyes(24)
    elif kind == "cat":
        tri(fur, (10, 22), (13, 6), (22, 15)); tri(fur, (38, 22), (35, 6), (26, 15))
        c(fur, 24, 27, 14.5); eyes(25); c(PINK, 24, 30, 1.8)
        d.line([o(8, 30), o(16, 31)], fill=(0x95, 0x8D, 0xAA), width=max(1, int(1.1 * u)))
        d.line([o(40, 30), o(32, 31)], fill=(0x95, 0x8D, 0xAA), width=max(1, int(1.1 * u)))
    elif kind == "fox":
        tri(fur, (10, 20), (8, 6), (20, 14)); tri(fur, (38, 20), (40, 6), (28, 14))
        c(fur, 24, 27, 14.5); oval((255, 255, 255), 16.5, 27, 15, 11); eyes(23); c(INK, 24, 29, 2)
    else:  # penguin
        c(fur, 24, 26, 15.5); oval((255, 255, 255), 13, 17, 22, 22); eyes(25); tri(ORANGE, (21, 29), (27, 29), (24, 33))

    if extra == "santa":
        pts = [o(10, 15)] + [(x * u, y * u) for x, y in quad((10, 15), (22, -4), (39, 5))] + [o(38, 15)]
        d.polygon(pts, fill=RED)
        d.rounded_rectangle([9 * u, 12 * u, 39 * u, 17.5 * u], radius=int(2.5 * u), fill=(255, 255, 255)); c((255, 255, 255), 39, 5, 3.2)
    elif extra == "scarf":
        d.rounded_rectangle([11 * u, 36 * u, 37 * u, 41 * u], radius=int(2.5 * u), fill=RED)
        d.rounded_rectangle([29 * u, 38 * u, 34 * u, 47 * u], radius=int(2 * u), fill=RED)
        d.line([o(13, 38.5), o(35, 38.5)], fill=(255, 255, 255), width=max(1, int(1.2 * u)))
    elif extra == "antlers":
        br = (0x8D, 0x5A, 0x2B)
        for a, b, wd in [((16, 14), (11, 2), 2.4), ((13, 7), (7, 5), 2.2), ((32, 14), (37, 2), 2.4), ((35, 7), (41, 5), 2.2)]:
            d.line([o(*a), o(*b)], fill=br, width=int(wd * u))
            for p in (a, b):
                c(br, p[0], p[1], wd / 2)
        c(RED, 24, 30, 2.6)
    elif extra == "elf":
        tri((0x2F, 0x9E, 0x5A), (11, 15), (37, 15), (30, -1))
        d.rounded_rectangle([10 * u, 12.5 * u, 38 * u, 17 * u], radius=int(2 * u), fill=GOLD); c(GOLD, 30, 0.5, 2.5)
    out = im.resize((int(size), int(size)), Image.LANCZOS)
    _chars[key] = out
    return out


def put_char(im, i, cx, cy, size, rot=0.0):
    if size < 6:
        return
    c = character(i, size)
    if rot:
        c = c.rotate(rot, resample=Image.BICUBIC, expand=True)
    im.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)


# ---------------------------------------------------------------- board in the blue look
def tile(d, x, y, size, color, letter=None, flip=1.0, f=None):
    h = size * abs(math.cos(math.pi * (1 - flip))) if flip < 1 else size
    h = max(2, h)
    top = y + (size - h) / 2
    d.rounded_rectangle([x, top, x + size, top + h], radius=int(size * 0.17), fill=color)
    if letter and h > size * 0.4:
        text(d, (x + size / 2, top + h / 2 + size * 0.03), UP(letter), f, CREAM)


def board(d, rows, answer, n_rows, y0, size, gap, t_rows, typing=None):
    n = len(answer)
    x0 = (W - (n * size + (n - 1) * gap)) / 2
    f = F("baloo2_extrabold.ttf", int(size * 0.6))
    for r in range(n_rows):
        for i in range(n):
            x = x0 + i * (size + gap)
            y = y0 + r * (size + gap)
            if r < len(rows):
                word = rows[r]
                marks = mp.score(word, answer)
                st = min(0.12, 0.6 / max(1, n - 1))
                q = seg(t_rows[r], i * st, i * st + 0.4)
                if q <= 0:
                    tile(d, x, y, size, EMPTY, word[i], f=f)
                    d.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.17), outline=EDGE, width=4)
                else:
                    col = GREEN if marks[i] == "g" else YELLOW if marks[i] == "y" else (0x45, 0x5E, 0x8C)
                    tile(d, x, y, size, col if q > 0.5 else EMPTY, word[i], flip=q, f=f)
            elif r == len(rows) and typing is not None:
                tile(d, x, y, size, EMPTY, typing[i] if i < len(typing) else None, f=f)
                if i < len(typing):
                    d.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.17), outline=EDGE, width=4)
            else:
                d.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.17), fill=EMPTY_DARK)
    return x0


def typed_rows(t, words, start, per, n):
    """Rows typed one after another: (finished rows, their flip progress, letters of the row being typed)."""
    done, prog, typing = [], [], None
    for r, w in enumerate(words):
        a = start + r * per
        if t < a:
            break
        ty = seg(t, a, a + 0.8)
        if ty < 1:
            typing = w[: int(ty * n + 0.001)]
            break
        done.append(w)
        prog.append(seg(t, a + 0.85, a + 1.6))
    return done, prog, typing


def pill(im, cy, s, fill=CORAL, fg=CREAM, size=58, scale=1.0):
    R.pill(im, cy, s, fill, fg, size, scale)


def end_card(im, t, line):
    rays(im, W / 2, 700, t, 12)
    s = back(seg(t, 0, 0.5))
    emblem(im, W / 2, 700, 500 * s, rot=(1 - s) * -20)
    scaled_text(im, (W / 2, 1060), "DÜELLO", 150, CREAM, back(seg(t, 0.2, 0.7)))
    scaled_text(im, (W / 2, 1190), line, 56, SUN, 1, "nunito_extrabold.ttf", seg(t, 0.4, 0.8))
    pill(im, 1400, "Google Play'de ücretsiz", fill=GREEN, scale=back(seg(t, 0.6, 1.1)))
    scaled_text(im, (W / 2, 1560), "Ara: \"Düello\"", 50, ICE, 1, "nunito_extrabold.ttf", seg(t, 0.9, 1.3))


def title(im, t, a, b, y=230, colb=SUN, size=(96, 110)):
    scaled_text(im, (W / 2, y), a, size[0], CREAM, back(seg(t, 0, 0.5)))
    if b:
        scaled_text(im, (W / 2, y + 112), b, size[1], colb, back(seg(t, 0.25, 0.75)))


def frame(fn):
    """Every reel: blue background under, snow over."""
    def run(t):
        im = background()
        fn(im, ImageDraw.Draw(im), t)
        snow(im, t)
        return im
    return run


# ================================================================= the reels
# 1 · the New Year look arrives
def r_geldi(im, d, t):
    if t < 9.0:
        # purple app turns blue, the D gets its hat, snow starts
        k = seg(t, 1.2, 2.6)
        if k < 1:
            purple = R.background()
            im.paste(Image.blend(purple, background(), ease(k)))
            d = ImageDraw.Draw(im)
        rays(im, W / 2, 760, t, 10)
        s = back(seg(t, 0, 0.6))
        emblem(im, W / 2, 760, 560 * s, hat=t > 2.2)
        if 2.2 <= t < 2.9:
            scaled_text(im, (W / 2, 470), "*", 160, CREAM, back(seg(t, 2.2, 2.5)) * (1 - seg(t, 2.6, 2.9)))
        scaled_text(im, (W / 2, 220), "DÜELLO'YA", 104, CREAM, back(seg(t, 2.6, 3.1)))
        scaled_text(im, (W / 2, 340), "YILBAŞI GELDİ!", 116, SUN, back(seg(t, 2.9, 3.4)))
        lines = ["Kar yağıyor, D şapkasını taktı", "Yılbaşı karakterleri geldi", "6 Ocak'a kadar"]
        for i, ln in enumerate(lines):
            scaled_text(im, (W / 2, 1150 + i * 84), ln, 54, CREAM if i < 2 else ICE, 1, "nunito_extrabold.ttf", seg(t, 3.8 + i * 0.6, 4.3 + i * 0.6))
        for i in range(4):
            q = back(seg(t, 5.6 + i * 0.25, 6.1 + i * 0.25))
            put_char(im, i, 190 + i * 233, 1550, 190 * q)
    else:
        end_card(im, t - 9.0, "Yılbaşı teması açıldı!")


# 2 · the four characters
def r_karakter(im, d, t):
    if t < 11.0:
        rays(im, W / 2, 900, t, 8)
        title(im, t, "YILBAŞI", "KARAKTERLERİ", 200)
        scaled_text(im, (W / 2, 420), "Sadece yılbaşında, sınırlı süre", 50, ICE, 1, "nunito_extrabold.ttf", seg(t, 0.6, 1.1))
        slot = min(3, int(max(0.0, t - 1.4) // 1.9))
        a = 1.4 + slot * 1.9
        if t >= 1.4 and t < 9.0:
            q = back(seg(t, a, a + 0.5))
            out = seg(t, a + 1.6, a + 1.9) if slot < 3 else 0
            put_char(im, slot, W / 2, 900, 470 * q * (1 - out), rot=(1 - q) * 25)
            scaled_text(im, (W / 2, 1230), CHARS[slot][0], 92, CREAM, back(seg(t, a + 0.2, a + 0.6)) * (1 - out))
            scaled_text(im, (W / 2, 1330), f"{slot + 1} / 4", 48, ICE, 1, "nunito_extrabold.ttf", 1 - out)
        if t >= 9.0:
            for i in range(4):
                q = back(seg(t, 9.0 + i * 0.15, 9.5 + i * 0.15))
                put_char(im, i, 270 + (i % 2) * 540, 720 + (i // 2) * 470, 360 * q)
            pill(im, 1660, "Hangisi senin tarzın?", fill=CORAL, scale=back(seg(t, 9.7, 10.2)))
    else:
        end_card(im, t - 11.0, "Profilini yılbaşına hazırla")


# 3 · how many tries for HEDİYE
NY3 = ("hediye", ["kardeş", "herkes", "hediye"])


def r_hediye(im, d, t):
    ans, words = NY3
    if t < 10.4:
        rays(im, W / 2, 300, t, 7)
        title(im, t, "YILBAŞI KELİMESİ", "KAÇ DENEMEDE?", 210, size=(84, 104))
        scaled_text(im, (W / 2, 430), "6 harf · 6 hak", 48, ICE, 1, "nunito_extrabold.ttf", seg(t, 0.5, 1.0))
        done, prog, typing = typed_rows(t, words, 1.6, 2.1, 6)
        board(d, done, ans, 6, 540, 136, 16, prog, typing)
        n = len([p for p in prog if p > 0.9])
        if n:
            scaled_text(im, (W / 2, 1530), f"{n}. deneme", 64, CREAM, 1, "nunito_extrabold.ttf")
        win = seg(t, 1.6 + 2 * 2.1 + 1.7, 1.6 + 2 * 2.1 + 2.3)
        if win > 0:
            pill(im, 1680, "3'te buldum! Ya sen?", fill=CORAL, scale=back(win))
    else:
        end_card(im, t - 10.4, "Yılbaşı kelime düellosu")


# 4 · riddle with countdown: KAYAK
def riddle(im, d, t, ans, rows, hint, meaning, top="BU KELİMEYİ", sub="BULABİLİR MİSİN?"):
    rays(im, W / 2, 300, t, 7)
    title(im, t, top, sub, 220, size=(100, 100))
    n = len(ans)
    size = 150 if n <= 5 else 136 if n == 6 else 118
    prog = [seg(t, 0.8 + i * 0.4, 1.6 + i * 0.4) for i in range(len(rows))]
    reveal = seg(t, 7.0, 7.8)
    shown = list(rows) + ([ans] if reveal > 0 else [])
    if reveal > 0:
        prog.append(reveal)
    board(d, shown, ans, len(rows) + 1, 500, size, 16, prog)
    if t < 7.0:
        scaled_text(im, (W / 2, 1090), "İpucu: " + hint, 54, ICE, 1, "nunito_extrabold.ttf", seg(t, 2.0, 2.5))
        if 2.0 <= t < 7.0:
            left = 5 - int(t - 2.0)
            ph = (t - 2.0) % 1.0
            scaled_text(im, (W / 2, 1390), str(left), 300, CORAL if left <= 2 else SUN, 1.25 - 0.25 * ease(ph * 2), alpha=1 - seg(ph, 0.75, 1.0))
            scaled_text(im, (W / 2, 1640), "Yorumlara yaz!", 60, CREAM, 1, "nunito_extrabold.ttf")
    else:
        scaled_text(im, (W / 2, 1130), UP(ans), 130, GREEN, back(seg(t, 7.6, 8.1)))
        lines = mp.wrap(d, meaning, F("nunito_extrabold.ttf", 50), W - 220)
        for i, ln in enumerate(lines[:3]):
            scaled_text(im, (W / 2, 1270 + i * 66), ln, 50, CREAM, 1, "nunito_extrabold.ttf", seg(t, 8.0, 8.5))
        pill(im, 1560, "Bildin mi?", fill=CORAL, scale=back(seg(t, 8.4, 8.9)))


def r_kayak(im, d, t):
    if t < 9.8:
        riddle(im, d, t, "kayak", ["dağcı", "kalay"], "karda yapılır", "Kar üzerinde kaymak için ayağa takılan uzun, dar tahta")
    else:
        end_card(im, t - 9.8, "Her gün yeni bir kelime")


# 5 · 1v1 duel to YILDIZ
NY5 = ("yıldız", [("sen", "kartal"), ("rakip", "yağmur"), ("sen", "yalnız"), ("rakip", "yıllık"), ("sen", "yıldız")])


def duel(im, d, t, ans, rows, me_char=0, opp_char=2, end_at=11.8, line="Rakibinden önce bul, potu kap!"):
    if t >= end_at:
        end_card(im, t - end_at, line)
        return
    rays(im, W / 2, 230, t, 6)
    scaled_text(im, (W / 2, 140), "YILBAŞI DÜELLOSU", 80, SUN, back(seg(t, 0, 0.5)))
    per, start = 1.7, 1.4
    turn = int(max(0, t - start) // per) % 2
    for side, (cx, ci, name) in enumerate([(230, me_char, "Sen"), (W - 230, opp_char, "Rakip")]):
        if turn == side and t < end_at - 1.8:
            d.rounded_rectangle([cx - 87, 243, cx + 87, 417], radius=48, outline=SUN, width=8)
        put_char(im, ci, cx, 330, 150)
        text(d, (cx, 460), name, F("nunito_extrabold.ttf", 44), CREAM)
    dbl = seg(t, 6.0, 6.6)
    pot = 600 if dbl < 0.5 else 1200
    s = 1 + 0.35 * math.sin(math.pi * dbl)
    d.rounded_rectangle([W / 2 - 150, 280, W / 2 + 150, 380], radius=50, fill=EMPTY_DARK)
    R.coin(d, W / 2 - 85, 330, 30)
    scaled_text(im, (W / 2 + 30, 334), f"{pot:,}".replace(",", "."), 60, SUN, s)
    if 6.0 <= t < 7.6:
        pill(im, 540, "x2 KATLADI!", fill=SUN, fg=NY1, scale=back(seg(t, 6.0, 6.4)) * (1 - seg(t, 7.3, 7.6)))
    n = len(ans)
    size, gap = (130, 16) if n <= 6 else (112, 14)
    y0 = 620
    done, prog = [], []
    for r, (who, w) in enumerate(rows):
        a = start + r * per
        if t >= a + 0.6:
            done.append(w)
            prog.append(seg(t, a + 0.6, a + 1.3))
    x0 = board(d, done, ans, 7, y0, size, gap, prog)
    for r, (who, w) in enumerate(rows[: len(done)]):
        y = y0 + r * (size + gap) + size / 2
        col = CHARS[me_char][2] if who == "sen" else CHARS[opp_char][2]
        d.rounded_rectangle([x0 - 46, y - 30, x0 - 18, y + 30], radius=12, fill=col)
    win_at = start + (len(rows) - 1) * per + 1.4
    win = seg(t, win_at, win_at + 0.5)
    if win > 0:
        pill(im, 1760, "KAZANDIN! +1.200 altın", fill=GREEN, scale=back(win))
        rnd = random.Random(3)
        for k in range(14):
            q = seg(t, win_at + 0.2 + k * 0.05, win_at + 1.0 + k * 0.05)
            if 0 < q < 1:
                sx = W / 2 + rnd.uniform(-120, 120)
                cx = sx + (230 - sx) * ease(q)
                cy = 330 - 160 * math.sin(math.pi * q)
                R.coin(d, cx, cy, 26)


def r_yildiz(im, d, t):
    duel(im, d, t, *NY5, me_char=0, opp_char=2)


# 6 · New Year wish
def r_dilek(im, d, t):
    if t < 10.0:
        rays(im, W / 2, 800, t, 8)
        title(im, t, "YENİ YILDA", "DİLEĞİN NE?", 220)
        done, prog, typing = typed_rows(t, ["dilek"], 1.2, 2.0, 5)
        board(d, done, "dilek", 1, 560, 150, 18, prog, typing if typing is not None else ("" if t < 1.2 else None))
        words = ["sağlık", "huzur", "umut", "başarı", "aşk", "tatil"]
        for i, w in enumerate(words):
            q = back(seg(t, 3.6 + i * 0.45, 4.1 + i * 0.45))
            x = 250 + (i % 2) * 580
            y = 1000 + (i // 2) * 170
            if q > 0.02:
                f = F("baloo2_extrabold.ttf", int(70 * q))
                wdt = d.textlength(UP(w), font=f) + 90 * q
                col = [GREEN, YELLOW, CORAL, (0x5A, 0xA9, 0xFF), (0xB2, 0x8C, 0xFF), (0x40, 0xC4, 0xC4)][i]
                d.rounded_rectangle([x - wdt / 2, y - 60 * q, x + wdt / 2, y + 60 * q], radius=int(60 * q), fill=col)
                text(d, (x, y + 4 * q), UP(w), f, CREAM)
        pill(im, 1600, "Tek kelimeyle yorumlara yaz!", fill=CORAL, size=52, scale=back(seg(t, 6.8, 7.3)))
    else:
        end_card(im, t - 10.0, "Yeni yıla kelimelerle gir")


# 7 · 8 letters: KURABİYE
NY7 = ("kurabiye", ["karanfil", "kulaklar", "kurabiye"])


def r_kurabiye(im, d, t):
    ans, words = NY7
    if t < 10.4:
        rays(im, W / 2, 300, t, 7)
        title(im, t, "8 HARFLİ", "ZORLU DÜELLO", 210)
        scaled_text(im, (W / 2, 430), "Uzun kelime, büyük pot", 48, ICE, 1, "nunito_extrabold.ttf", seg(t, 0.5, 1.0))
        done, prog, typing = typed_rows(t, words, 1.6, 2.1, 8)
        board(d, done, ans, 6, 560, 104, 12, prog, typing)
        win = seg(t, 1.6 + 2 * 2.1 + 1.7, 1.6 + 2 * 2.1 + 2.3)
        if win > 0:
            scaled_text(im, (W / 2, 1420), "Sıcak çikolatanın yanına", 52, ICE, 1, "nunito_extrabold.ttf", win)
            pill(im, 1600, "3. hamlede KURABİYE!", fill=CORAL, scale=back(win))
    else:
        end_card(im, t - 10.4, "4'ten 10 harfe kadar düello")


# 8 · Word of the day, every day of December (advent calendar)
def r_takvim(im, d, t):
    if t < 10.0:
        rays(im, W / 2, 300, t, 7)
        title(im, t, "ARALIK BOYUNCA", "HER GÜN 1 KELİME", 200, size=(84, 96))
        size, gap = 132, 18
        x0 = (W - (6 * size + 5 * gap)) / 2
        y0 = 470
        f = F("baloo2_extrabold.ttf", 56)
        for k in range(31):
            r, c = divmod(k, 6)
            x = x0 + c * (size + gap)
            y = y0 + r * (size + gap)
            q = back(seg(t, 0.8 + k * 0.06, 1.2 + k * 0.06))
            if q < 0.02:
                continue
            opened = t > 3.4 + k * 0.08 and k < 24
            col = GREEN if opened else (RED if k == 30 else EMPTY)
            h = size * q
            d.rounded_rectangle([x + (size - h) / 2, y + (size - h) / 2, x + (size + h) / 2, y + (size + h) / 2], radius=int(h * 0.2), fill=col)
            if q > 0.5:
                text(d, (x + size / 2, y + size / 2 + 4), str(k + 1), f, CREAM)
        if t > 6.4:
            pill(im, 1610, "Seriyi bozma, altını topla!", fill=CORAL, size=54, scale=back(seg(t, 6.4, 6.9)))
            scaled_text(im, (W / 2, 1745), "Erken bulana daha çok altın", 46, ICE, 1, "nunito_extrabold.ttf", seg(t, 6.8, 7.3))
    else:
        end_card(im, t - 10.0, "Günün kelimesi her sabah yeni")


# 9 · riddle: ELDİVEN
def r_eldiven(im, d, t):
    if t < 9.8:
        riddle(im, d, t, "eldiven", ["eşofman", "elçiler"], "kışın elleri sıcak tutar", "Eli soğuktan korumak için giyilen giysi", "KIŞ BİLMECESİ", "5 SANİYEN VAR!")
    else:
        end_card(im, t - 9.8, "Her gün yeni bir kelime")


# 10 · lottery joke: PİYANGO
NY10 = ("piyango", ["pirzola", "pilates", "piyango"])


def r_piyango(im, d, t):
    ans, words = NY10
    if t < 10.4:
        rays(im, W / 2, 300, t, 7)
        title(im, t, "BU YILBAŞI", "BANA KELİME VURDU", 210, size=(90, 88))
        done, prog, typing = typed_rows(t, words, 1.4, 2.1, 7)
        board(d, done, ans, 6, 520, 118, 14, prog, typing)
        win = seg(t, 1.4 + 2 * 2.1 + 1.7, 1.4 + 2 * 2.1 + 2.3)
        if win > 0:
            rnd = random.Random(5)
            for k in range(22):
                q = seg(t, 6.0 + k * 0.04, 7.2 + k * 0.04)
                if 0 < q < 1:
                    R.coin(d, rnd.uniform(120, W - 120), 1350 - 520 * math.sin(math.pi * q) + rnd.uniform(-40, 40), 28)
            pill(im, 1620, "PİYANGO! +1.200 altın", fill=GREEN, scale=back(win))
            scaled_text(im, (W / 2, 1760), "Piyangodan değil, düellodan", 48, ICE, 1, "nunito_extrabold.ttf", seg(t, 7.0, 7.5))
    else:
        end_card(im, t - 10.4, "Şansına değil, kelimene güven")


# 11 · the last league of the year
def r_lig(im, d, t):
    if t < 10.0:
        rays(im, W / 2, 900, t, 10)
        title(im, t, "YILIN SON LİGİ", "ARALIK ŞAMPİYONU", 200, size=(92, 96))
        scaled_text(im, (W / 2, 420), "Gerçek rakiplerle kazandığın altınla yüksel", 42, ICE, 1, "nunito_extrabold.ttf", seg(t, 0.6, 1.1))
        # podium 2 · 1 · 3
        for place, (cx, hgt, ci, col) in {2: (250, 300, 1, (0xC0, 0xC8, 0xD8)), 1: (W / 2, 420, 0, SUN), 3: (W - 250, 230, 2, (0xD9, 0x8C, 0x4A))}.items():
            q = ease(seg(t, 1.2 + (3 - place) * 0.3, 2.0 + (3 - place) * 0.3))
            top = 1500 - hgt * q
            d.rounded_rectangle([cx - 150, top, cx + 150, 1500], radius=24, fill=col)
            if q > 0.6:
                text(d, (cx, top + 70), str(place), F("baloo2_extrabold.ttf", 96), NY1)
            cq = back(seg(t, 2.4 + (3 - place) * 0.3, 2.9 + (3 - place) * 0.3))
            put_char(im, ci, cx, top - 120, (200 if place == 1 else 170) * cq)
        q = back(seg(t, 4.0, 4.5))
        put_char(im, 3, W / 2, 1650, 0)  # keep cache warm
        if q > 0:
            pill(im, 1640, "Ayın şampiyonu sen ol!", fill=SUN, fg=NY1, scale=q)
            scaled_text(im, (W / 2, 1780), "Bilgisayara karşı maçlar lige sayılmaz", 42, ICE, 1, "nunito_extrabold.ttf", seg(t, 4.6, 5.1))
    else:
        end_card(im, t - 10.0, "Yılı zirvede kapat")


# 12 · countdown to the new year
def r_sayim(im, d, t):
    if t < 10.5:
        rays(im, W / 2, 900, t, 9)
        scaled_text(im, (W / 2, 260), "YENİ YILA", 110, CREAM, back(seg(t, 0, 0.5)))
        scaled_text(im, (W / 2, 380), "SON SANİYELER", 110, SUN, back(seg(t, 0.25, 0.75)))
        if 1.0 <= t < 6.0:
            left = 5 - int(t - 1.0)
            ph = (t - 1.0) % 1.0
            scaled_text(im, (W / 2, 900), str(left), 420, CORAL if left <= 2 else SUN, 1.3 - 0.3 * ease(ph * 2), alpha=1 - seg(ph, 0.8, 1.0))
        if t >= 6.0:
            done, prog, _ = typed_rows(t, ["2027"], 6.0, 1.0, 4)
            # the year as four green tiles
            size, gap = 190, 20
            x0 = (W - (4 * size + 3 * gap)) / 2
            f = F("baloo2_extrabold.ttf", 130)
            for i, ch in enumerate("2027"):
                q = seg(t, 6.0 + i * 0.15, 6.5 + i * 0.15)
                x = x0 + i * (size + gap)
                tile(d, x, 780, size, GREEN if q > 0.5 else EMPTY, ch, flip=max(q, 0.01), f=f)
            rnd = random.Random(11)
            for k in range(60):  # confetti
                q = seg(t, 6.6 + (k % 12) * 0.05, 9.6)
                if 0 < q < 1:
                    x = rnd.uniform(60, W - 60) + math.sin(q * 9 + k) * 30
                    y = -40 + (H + 80) * q * rnd.uniform(0.6, 1.0)
                    col = [GREEN, YELLOW, CORAL, SUN, (0x5A, 0xA9, 0xFF)][k % 5]
                    d.rounded_rectangle([x, y, x + 22, y + 34], radius=6, fill=col)
            pill(im, 1200, "Mutlu yıllar!", fill=CORAL, size=70, scale=back(seg(t, 7.0, 7.5)))
            for i in range(4):
                put_char(im, i, 190 + i * 233, 1520, 180 * back(seg(t, 7.4 + i * 0.15, 7.9 + i * 0.15)))
    else:
        end_card(im, t - 10.5, "Yeni yılda da düelloya devam!")


REELS = {  # name: (draw, length)
    "yilbasi-geldi": (frame(r_geldi), 12.0),
    "yilbasi-karakterleri": (frame(r_karakter), 14.0),
    "hediye": (frame(r_hediye), 13.4),
    "kayak": (frame(r_kayak), 12.8),
    "yildiz-duellosu": (frame(r_yildiz), 14.8),
    "dilek": (frame(r_dilek), 13.0),
    "kurabiye": (frame(r_kurabiye), 13.4),
    "aralik-takvimi": (frame(r_takvim), 13.0),
    "eldiven": (frame(r_eldiven), 12.8),
    "piyango": (frame(r_piyango), 13.4),
    "yilin-son-ligi": (frame(r_lig), 13.0),
    "yeni-yila-sayim": (frame(r_sayim), 13.5),
}
END_AT = {"yilbasi-geldi": 9.0, "yilbasi-karakterleri": 11.0, "hediye": 10.4, "kayak": 9.8, "yildiz-duellosu": 11.8, "dilek": 10.0,
          "kurabiye": 10.4, "aralik-takvimi": 10.0, "eldiven": 9.8, "piyango": 10.4, "yilin-son-ligi": 10.0, "yeni-yila-sayim": 10.5}


# ---------------------------------------------------------------- sound: soft bells and a pulse, all synthesized
SR = R.SR
tone, add = R.tone, R.add


def bell(f, dur=1.2, vol=0.22):
    return tone(f, dur, vol, 3.2) + tone(f * 2.76, dur, vol * 0.35, 6) + tone(f * 5.4, dur, vol * 0.12, 9)


def sleigh(buf, length, bpm=112):
    """A light sleigh-bell shake on every beat and a soft kick, under the whole reel."""
    step = 60 / bpm
    k = 0
    rs = np.random.RandomState(1)
    while k * step < length:
        at = k * step
        add(buf, at, tone(65, 0.22, 0.3, 18))
        n = int(SR * 0.09)
        jingle = rs.randn(n).astype(np.float32) * np.exp(-np.arange(n) / SR * 45).astype(np.float32)
        jingle = np.diff(np.concatenate([[0], jingle])).astype(np.float32) * 0.09
        add(buf, at + step / 2, jingle)
        k += 1


# C major bells for each reel's big moment
MOMENTS = {
    "yilbasi-geldi": [2.2, 5.6], "yilbasi-karakterleri": [1.4, 3.3, 5.2, 7.1, 9.0], "hediye": [7.5], "kayak": [7.0],
    "yildiz-duellosu": [10.2], "dilek": [3.6], "kurabiye": [7.5], "aralik-takvimi": [3.4], "eldiven": [7.0],
    "piyango": [6.0], "yilin-son-ligi": [2.4], "yeni-yila-sayim": [6.0],
}


def sounds(name, length):
    buf = np.zeros(int(SR * length), np.float32)
    sleigh(buf, length)
    flip = tone(660, 0.09, 0.14, 35)
    melody = [784, 659, 698, 784, 1047]
    for m in MOMENTS.get(name, []):
        for i, f in enumerate(melody):
            add(buf, m + i * 0.12, bell(f, 1.0, 0.16))
    if name in ("hediye", "kurabiye", "piyango"):
        for r in range(3):
            for i in range(8):
                add(buf, 1.6 + r * 2.1 + 0.85 + 0.75 * (i * 0.12 + 0.2), flip)
    if name in ("kayak", "eldiven"):
        for k in range(5):
            add(buf, 2.0 + k, tone(1000 if k < 3 else 1300, 0.12, 0.22, 25))
    if name == "yeni-yila-sayim":
        for k in range(5):
            add(buf, 1.0 + k, tone(900 if k < 4 else 1200, 0.18, 0.25, 18))
    if name == "yildiz-duellosu":
        add(buf, 6.0, tone(220, 0.4, 0.28, 4, "sq"))
    add(buf, END_AT[name], bell(1047, 1.5, 0.25))
    add(buf, END_AT[name] + 0.15, bell(1319, 1.5, 0.2))
    n = int(SR * 0.8)
    buf[-n:] *= np.linspace(1, 0, n)
    peak = np.max(np.abs(buf)) or 1
    return (buf / peak * 0.8 * 32767).astype(np.int16)


def render(name, out):
    fn, length = REELS[name]
    tmp_v, tmp_a, part = out + ".v.mp4", out + ".wav", out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp_v],
                         stdin=subprocess.PIPE)
    for k in range(int(length * FPS)):
        p.stdin.write(fn(k / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("video encode failed")
    with wave.open(tmp_a, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(sounds(name, length).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", tmp_a, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", part], check=True)
    os.replace(part, out)
    os.remove(tmp_v)
    os.remove(tmp_a)


PREVIEW = {
    "yilbasi-geldi": [1.8, 6.6, 10.5], "yilbasi-karakterleri": [2.4, 6.2, 10.4], "hediye": [3.0, 8.4], "kayak": [3.5, 8.9],
    "yildiz-duellosu": [6.3, 11.0], "dilek": [2.4, 7.6], "kurabiye": [8.6], "aralik-takvimi": [7.5], "eldiven": [3.5, 8.9],
    "piyango": [6.8], "yilin-son-ligi": [5.2], "yeni-yila-sayim": [2.4, 8.2], "end": [],
}

if __name__ == "__main__":
    if sys.argv[1] == "preview":
        out = "/tmp/ny_preview"
        os.makedirs(out, exist_ok=True)
        only = sys.argv[2:] or list(REELS)
        for name in only:
            for t in PREVIEW[name]:
                REELS[name][0](t).save(f"{out}/{name}-{t:05.2f}.png")
    elif sys.argv[1] == "all":
        os.makedirs(sys.argv[2], exist_ok=True)
        for name in REELS:
            render(name, os.path.join(sys.argv[2], f"duello-reel-{name}.mp4"))
            print("done", name)
    else:
        render(sys.argv[2], sys.argv[3])
