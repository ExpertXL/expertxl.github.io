#!/usr/bin/env python3
"""Düello 3-month reel series (Turkish and English): word riddles and 1v1 duel replays, from series.json.

Theme "winter" (until 6 January) is the app's New Year look: blue, snow, Santa hat on the D.
Theme "classic" is the app's normal purple look.

  python3 reels_series.py preview KEY...      key frames -> /tmp/series_preview/*.png
  python3 reels_series.py render KEY OUT      one finished reel (with sound)
  python3 reels_series.py all DIR [KEY...]    every missing reel into DIR
"""
import json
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
import reels_yilbasi as ny

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = ny.W, ny.H, ny.FPS
seg, back, ease, scaled_text, text, F = ny.seg, ny.back, ny.ease, ny.scaled_text, ny.text, ny.F
GREEN, YELLOW, CORAL, SUN, CREAM = mp.GREEN, mp.YELLOW, mp.CORAL, mp.SUN, mp.CREAM

THEMES = {
    "winter": dict(bg1=ny.NY1, bg2=ny.NY2, empty=ny.EMPTY, dark=ny.EMPTY_DARK, edge=ny.EDGE, grey=(0x45, 0x5E, 0x8C), muted=ny.ICE,
                   snow=True, hat=True),
    "classic": dict(bg1=mp.BG, bg2=mp.BG2, empty=(0x4A, 0x2D, 0x85), dark=(0x2E, 0x18, 0x5E), edge=(0xB9, 0x9C, 0xF5), grey=mp.GREY,
                    muted=(0xC9, 0xB8, 0xF0), snow=False, hat=False),
}
TXT = {
    "tr": dict(up=mp.up, top="BU KELİMEYİ", sub="BULABİLİR MİSİN?", hint="İpucu: ", comment="Yorumlara yaz!", got="Bildin mi?",
               head_w="YILBAŞI DÜELLOSU", head_c="KELİME DÜELLOSU", me="Sen", opp="Rakip", dbl="x2 KATLADI!",
               won="KAZANDIN! +{p} altın", pot=lambda n: f"{n:,}".replace(",", "."), name="DÜELLO",
               store="App Store · Google Play", search="Ücretsiz! Ara: \"Düello\""),
    "en": dict(up=str.upper, top="CAN YOU GUESS", sub="THIS WORD?", hint="Hint: ", comment="Comment your guess!", got="Did you get it?",
               head_w="NEW YEAR DUEL", head_c="WORD DUEL", me="You", opp="Rival", dbl="x2 DOUBLED!",
               won="YOU WON! +{p} gold", pot=lambda n: f"{n:,}", name="DUELLO",
               store="App Store · Google Play", search="Free! Search: \"Duello Word Duel\""),
}
T, L = THEMES["winter"], TXT["tr"]
_bg = {}


def use(lang, theme):
    global T, L
    T, L = THEMES[theme], TXT[lang]
    ny.UP = L["up"]


def background():
    key = (T["bg1"], T["bg2"])
    if key not in _bg:
        im = Image.new("RGB", (W, H))
        d = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=tuple(int(T["bg1"][i] + (T["bg2"][i] - T["bg1"][i]) * k) for i in range(3)))
        _bg[key] = im
    return _bg[key].copy()


def board(d, rows, answer, n_rows, y0, size, gap, t_rows):
    n = len(answer)
    x0 = (W - (n * size + (n - 1) * gap)) / 2
    f = F("baloo2_extrabold.ttf", int(size * 0.6))
    for r in range(n_rows):
        for i in range(n):
            x, y = x0 + i * (size + gap), y0 + r * (size + gap)
            if r < len(rows):
                word = rows[r]
                marks = mp.score(word, answer)
                st = min(0.12, 0.6 / max(1, n - 1))
                q = seg(t_rows[r], i * st, i * st + 0.4)
                if q <= 0:
                    ny.tile(d, x, y, size, T["empty"], word[i], f=f)
                    d.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.17), outline=T["edge"], width=4)
                else:
                    col = GREEN if marks[i] == "g" else YELLOW if marks[i] == "y" else T["grey"]
                    ny.tile(d, x, y, size, col if q > 0.5 else T["empty"], word[i], flip=q, f=f)
            else:
                d.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.17), fill=T["dark"])
    return x0


def end_card(im, t, line):
    ny.rays(im, W / 2, 700, t, 12)
    s = back(seg(t, 0, 0.5))
    ny.emblem(im, W / 2, 700, 500 * s, rot=(1 - s) * -20, hat=T["hat"])
    scaled_text(im, (W / 2, 1060), L["name"], 150, CREAM, back(seg(t, 0.2, 0.7)))
    scaled_text(im, (W / 2, 1190), line, 56, SUN, 1, "nunito_extrabold.ttf", seg(t, 0.4, 0.8))
    ny.pill(im, 1400, L["store"], fill=GREEN, scale=back(seg(t, 0.6, 1.1)))
    scaled_text(im, (W / 2, 1560), L["search"], 50, T["muted"], 1, "nunito_extrabold.ttf", seg(t, 0.9, 1.3))


# ---------------------------------------------------------------- riddle: guess rows, hint, 5-second countdown, reveal
RIDDLE_END, RIDDLE_LEN = 9.8, 12.8


def riddle(im, d, t, ep):
    if t >= RIDDLE_END:
        end_card(im, t - RIDDLE_END, ep["line"])
        return
    ans, rows = ep["answer"], ep["rows"]
    ny.rays(im, W / 2, 300, t, 7)
    scaled_text(im, (W / 2, 220), L["top"], 100, CREAM, back(seg(t, 0, 0.5)))
    scaled_text(im, (W / 2, 332), L["sub"], 100, SUN, back(seg(t, 0.25, 0.75)))
    n = len(ans)
    size = 150 if n <= 5 else 136 if n == 6 else 118
    prog = [seg(t, 0.8 + i * 0.4, 1.6 + i * 0.4) for i in range(len(rows))]
    reveal = seg(t, 7.0, 7.8)
    shown = list(rows) + ([ans] if reveal > 0 else [])
    if reveal > 0:
        prog.append(reveal)
    board(d, shown, ans, len(rows) + 1, 500, size, 16, prog)
    yb = 500 + (len(rows) + 1) * (size + 16) + 40
    if t < 7.0:
        scaled_text(im, (W / 2, yb + 10), L["hint"] + ep["hint"], 54, T["muted"], 1, "nunito_extrabold.ttf", seg(t, 2.0, 2.5))
        if 2.0 <= t < 7.0:
            left = 5 - int(t - 2.0)
            ph = (t - 2.0) % 1.0
            scaled_text(im, (W / 2, yb + 300), str(left), 300, CORAL if left <= 2 else SUN, 1.25 - 0.25 * ease(ph * 2), alpha=1 - seg(ph, 0.75, 1.0))
            scaled_text(im, (W / 2, 1700), L["comment"], 60, CREAM, 1, "nunito_extrabold.ttf")
    else:
        scaled_text(im, (W / 2, yb + 40), L["up"](ans), 130, GREEN, back(seg(t, 7.6, 8.1)))
        lines = mp.wrap(d, ep["meaning"], F("nunito_extrabold.ttf", 50), W - 220)
        for i, ln in enumerate(lines[:3]):
            scaled_text(im, (W / 2, yb + 180 + i * 66), ln, 50, CREAM, 1, "nunito_extrabold.ttf", seg(t, 8.0, 8.5))
        ny.pill(im, 1720, L["got"], fill=CORAL, scale=back(seg(t, 8.4, 8.9)))


# ---------------------------------------------------------------- duel: two players, the pot doubles, the last row wins
DUEL_END, DUEL_LEN = 11.8, 14.8


def player(im, d, i, cx, cy, active, name, col):
    if T["hat"]:
        if active:
            d.rounded_rectangle([cx - 87, cy - 87, cx + 87, cy + 87], radius=48, outline=SUN, width=8)
        ny.put_char(im, i, cx, cy, 150)
    else:
        R.avatar(d, cx, cy, 150, name[0].upper(), col, active)


def duel(im, d, t, ep):
    if t >= DUEL_END:
        end_card(im, t - DUEL_END, ep["line"])
        return
    ans, rows = ep["answer"], ep["rows"]
    ny.rays(im, W / 2, 230, t, 6)
    scaled_text(im, (W / 2, 140), L["head_w"] if T["hat"] else L["head_c"], 80, SUN, back(seg(t, 0, 0.5)))
    per, start = 1.7, 1.4
    turn = int(max(0, t - start) // per) % 2
    me_c, opp_c = ep.get("chars", [0, 2])
    cols = [(0x2F, 0x9E, 0x5A), CORAL]
    for side, (cx, ci, name) in enumerate([(230, me_c, L["me"]), (W - 230, opp_c, L["opp"])]):
        player(im, d, ci, cx, 330, turn == side and t < DUEL_END - 1.8, name, cols[side])
        text(d, (cx, 460), name, F("nunito_extrabold.ttf", 44), CREAM)
    base = ep.get("pot", 600)
    dbl = seg(t, 6.0, 6.6)
    pot = base if dbl < 0.5 else base * 2
    s = 1 + 0.35 * math.sin(math.pi * dbl)
    d.rounded_rectangle([W / 2 - 150, 280, W / 2 + 150, 380], radius=50, fill=T["dark"])
    R.coin(d, W / 2 - 85, 330, 30)
    scaled_text(im, (W / 2 + 38, 334), L["pot"](pot), 52, SUN, s)
    if 6.0 <= t < 7.6:
        ny.pill(im, 540, L["dbl"], fill=SUN, fg=T["dark"], scale=back(seg(t, 6.0, 6.4)) * (1 - seg(t, 7.3, 7.6)))
    n = len(ans)
    size, gap = (130, 16) if n <= 6 else (112, 14)
    y0 = 620
    done, prog = [], []
    for r, w in enumerate(rows):
        a = start + r * per
        if t >= a + 0.6:
            done.append(w)
            prog.append(seg(t, a + 0.6, a + 1.3))
    x0 = board(d, done, ans, 6, y0, size, gap, prog)
    for r in range(len(done)):
        y = y0 + r * (size + gap) + size / 2
        col = cols[0] if r % 2 == 0 else cols[1]
        if T["hat"]:
            col = ny.CHARS[me_c][2] if r % 2 == 0 else ny.CHARS[opp_c][2]
        d.rounded_rectangle([x0 - 46, y - 30, x0 - 18, y + 30], radius=12, fill=col)
    win_at = start + (len(rows) - 1) * per + 1.4
    win = seg(t, win_at, win_at + 0.5)
    if win > 0:
        ny.pill(im, 1760, L["won"].format(p=L["pot"](base * 2)), fill=GREEN, scale=back(win))
        rnd = random.Random(3)
        for k in range(14):
            q = seg(t, win_at + 0.2 + k * 0.05, win_at + 1.0 + k * 0.05)
            if 0 < q < 1:
                sx = W / 2 + rnd.uniform(-120, 120)
                cx = sx + (230 - sx) * ease(q)
                cy = 330 - 160 * math.sin(math.pi * q)
                R.coin(d, cx, cy, 26)


def draw(ep):
    use(ep["lang"], ep["theme"])
    fn = riddle if ep["format"] == "riddle" else duel

    def run(t):
        im = background()
        fn(im, ImageDraw.Draw(im), t, ep)
        if T["snow"]:
            ny.snow(im, t)
        return im
    return run


def length(ep):
    return RIDDLE_LEN if ep["format"] == "riddle" else DUEL_LEN


def end_at(ep):
    return RIDDLE_END if ep["format"] == "riddle" else DUEL_END


# ---------------------------------------------------------------- sound
def sounds(ep):
    n_len = length(ep)
    SR = ny.SR
    buf = np.zeros(int(SR * n_len), np.float32)
    if ep["theme"] == "winter":
        ny.sleigh(buf, n_len)
    else:
        R.beat(buf, n_len, 104)
    melody = [784, 659, 698, 784, 1047]
    flip = ny.tone(660, 0.09, 0.14, 35)
    n = len(ep["answer"])
    if ep["format"] == "riddle":
        for r in range(len(ep["rows"])):
            for i in range(n):
                ny.add(buf, 0.8 + r * 0.4 + 0.1 * i, flip)
        for k in range(5):
            ny.add(buf, 2.0 + k, ny.tone(1000 if k < 3 else 1300, 0.12, 0.22, 25))
        moment = 7.0
    else:
        for r in range(len(ep["rows"])):
            for i in range(n):
                ny.add(buf, 1.4 + r * 1.7 + 0.6 + 0.1 * i, flip)
        ny.add(buf, 6.0, ny.tone(220, 0.4, 0.28, 4, "sq"))
        moment = 1.4 + (len(ep["rows"]) - 1) * 1.7 + 1.4
    for i, f in enumerate(melody):
        ny.add(buf, moment + i * 0.12, ny.bell(f, 1.0, 0.16))
    e = end_at(ep)
    ny.add(buf, e, ny.bell(1047, 1.5, 0.25))
    ny.add(buf, e + 0.15, ny.bell(1319, 1.5, 0.2))
    k = int(SR * 0.8)
    buf[-k:] *= np.linspace(1, 0, k)
    peak = np.max(np.abs(buf)) or 1
    return (buf / peak * 0.8 * 32767).astype(np.int16)


def render(ep, out):
    fn, n_len = draw(ep), length(ep)
    tmp_v, tmp_a, part = out + ".v.mp4", out + ".wav", out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp_v],
                         stdin=subprocess.PIPE)
    for k in range(int(n_len * FPS)):
        p.stdin.write(fn(k / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("video encode failed")
    with wave.open(tmp_a, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ny.SR)
        w.writeframes(sounds(ep).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", tmp_a, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", part], check=True)
    os.replace(part, out)
    os.remove(tmp_v)
    os.remove(tmp_a)


def episodes():
    with open(os.path.join(HERE, "series.json"), encoding="utf-8") as f:
        return {e["key"]: e for e in json.load(f)}


if __name__ == "__main__":
    eps = episodes()
    cmd = sys.argv[1]
    if cmd == "preview":
        out = "/tmp/series_preview"
        os.makedirs(out, exist_ok=True)
        for key in sys.argv[2:]:
            ep = eps[key]
            fn = draw(ep)
            times = [1.0, 4.5, 8.6, 11.0] if ep["format"] == "riddle" else [3.0, 6.3, 10.6, 13.0]
            for t in times:
                fn(t).save(f"{out}/{key}-{t:05.2f}.png")
    elif cmd == "render":
        render(eps[sys.argv[2]], sys.argv[3])
    elif cmd == "all":
        os.makedirs(sys.argv[2], exist_ok=True)
        keys = sys.argv[3:] or list(eps)
        for key in keys:
            out = os.path.join(sys.argv[2], eps[key]["file"] + ".mp4")
            if os.path.exists(out):
                continue
            render(eps[key], out)
            print("done", key, flush=True)
