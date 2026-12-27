#!/usr/bin/env python3
"""Düello landscape video in Turkish (1920x1080, 30 fps, 20 s) for YouTube: the Google Play page and Play events.

  python3 reels_wide.py preview      key frames -> /tmp/wide/*.png
  python3 reels_wide.py render OUT   the finished video with sound
"""
import math
import os
import random
import subprocess
import sys
import wave
from multiprocessing import Pool

from PIL import ImageDraw

import reels as R

R.W, R.H = W, H = 1920, 1080
FPS = 30
seg, back, ease, F = R.seg, R.back, R.ease, R.F
NUN = "nunito_extrabold.ttf"
BLUE, DARK, INK = (0x5A, 0xA9, 0xFF), (0x26, 0x11, 0x4D), (0x2A, 0x13, 0x52)
ANS = "yıldız"
ROWS = [("sen", "kartal"), ("rakip", "yağmur"), ("sen", "yalnız"), ("rakip", "yıllık"), ("sen", "yıldız")]
PER, START = 1.6, 0.7
WIN = START + 4 * PER + 1.4                      # inside the duel scene
SCENES = [("hook", 2.8), ("duel", WIN + 1.9), ("clock", 3.8), ("end", 3.6)]
AT = {}
_t = 0.0
for _n, _l in SCENES:
    AT[_n] = _t
    _t += _l
LENGTH = _t


def left_text(im, x, y, s, size, fill, p, font="baloo2_extrabold.ttf"):
    """Slides in from the left while fading in."""
    if p > 0.01:
        w = ImageDraw.Draw(im).textlength(s, font=F(font, size))
        R.scaled_text(im, (x + w / 2 - 60 * (1 - ease(p)), y), s, size, fill, 1, font, ease(p))


def hook(im, d, t):
    R.rays(im, 560, 540, t, 12)
    s = back(seg(t, 0, 0.5))
    R.emblem(im, 560, 540, 700 * s, rot=(1 - s) * -20)
    left_text(im, 960, 420, "KELİMEYİ", 150, R.CREAM, seg(t, 0.25, 0.65))
    left_text(im, 960, 570, "RAKİBİNDEN", 150, R.SUN, seg(t, 0.45, 0.85))
    left_text(im, 960, 720, "ÖNCE BUL!", 150, R.CREAM, seg(t, 0.65, 1.05))


def duel(im, d, t):
    R.rays(im, W / 2, 100, t, 6)
    turn = int(max(0, t - START) // PER) % 2
    playing = t < START + 4 * PER + 0.5
    for side, (cx, letter, name, col) in enumerate([(270, "S", "Sen", R.CORAL), (W - 270, "R", "Rakip", BLUE)]):
        R.avatar(d, cx, 520, 230, letter, col, playing and turn == side)
        R.text(d, (cx, 690), name, F(NUN, 58), R.CREAM)
    dbl = seg(t, 4.0, 4.6)
    d.rounded_rectangle([W / 2 - 165, 45, W / 2 + 165, 155], radius=55, fill=DARK)
    R.coin(d, W / 2 - 92, 100, 34)
    R.scaled_text(im, (W / 2 + 38, 104), "1.200" if dbl >= 0.5 else "600", 64, R.SUN, 1 + 0.3 * math.sin(math.pi * dbl))
    if 4.0 <= t < 5.7:
        R.pill(im, 218, "x2 KATLADI!", fill=R.SUN, fg=INK, size=42, scale=back(seg(t, 4.0, 4.4)) * (1 - seg(t, 5.4, 5.7)))
    size, gap, y0 = 114, 14, 280
    x0 = (W - (6 * size + 5 * gap)) / 2
    done, prog = [], []
    for r, (_, w) in enumerate(ROWS):
        a = START + r * PER
        if t >= a + 0.5:
            done.append(w)
            prog.append(seg(t, a + 0.5, a + 1.2))
    R.board(d, done, ANS, 5, x0, y0, size, gap, prog)
    for r, (who, _) in enumerate(ROWS[: len(done)]):
        y = y0 + r * (size + gap) + size / 2
        d.rounded_rectangle([x0 - 44, y - 28, x0 - 18, y + 28], radius=11, fill=R.CORAL if who == "sen" else BLUE)
    if playing:
        tl = 1 - ((t - START) % PER) / PER if t > START else 1
        d.rounded_rectangle([x0, 965, W - x0, 991], radius=13, fill=(0x33, 0x1A, 0x63))
        d.rounded_rectangle([x0, 965, x0 + max(26, (W - 2 * x0) * tl), 991], radius=13, fill=R.GREEN if tl > 0.35 else R.CORAL)
    win = seg(t, WIN, WIN + 0.5)
    if win > 0:
        R.pill(im, 985, "KAZANDIN!", fill=R.GREEN, size=62, scale=back(win))
        rnd = random.Random(3)
        for k in range(14):
            q = seg(t, WIN + 0.2 + k * 0.05, WIN + 1.0 + k * 0.05)
            if 0 < q < 1:
                sx = W / 2 + rnd.uniform(-100, 100)
                R.coin(d, sx + (270 - sx) * ease(q), 100 + (520 - 100) * q - 90 * math.sin(math.pi * q), 28)


def clock(im, d, t):
    """The daily meeting time: the hands turn to 20:30."""
    cx, cy, r = 560, 540, 290 * back(seg(t, 0, 0.45))
    R.rays(im, cx, cy, t, 10)
    if r > 20:
        d.ellipse([cx - r, cy - r + 14, cx + r, cy + r + 14], fill=(0xD9, 0x9A, 0x12))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=R.SUN)
        d.ellipse([cx - r * .83, cy - r * .83, cx + r * .83, cy + r * .83], fill=(0xFF, 0xF6, 0xE4))
        for k in range(12):
            a, q = k * math.pi / 6, 0.7 if k % 3 else 0.64
            d.line([cx + r * q * math.sin(a), cy - r * q * math.cos(a), cx + r * .77 * math.sin(a), cy - r * .77 * math.cos(a)], fill=INK, width=8 if k % 3 else 16)
        mins = 18 * 60 + 150 * ease(seg(t, 0.3, 1.5))
        for a, ln, wd, col in ((mins / 720 * 2 * math.pi, .42, 28, INK), (mins / 60 * 2 * math.pi, .6, 18, R.CORAL)):
            x, y = cx + r * ln * math.sin(a), cy - r * ln * math.cos(a)
            d.line([cx, cy, x, y], fill=col, width=wd)
            d.ellipse([x - wd / 2, y - wd / 2, x + wd / 2, y + wd / 2], fill=col)
        d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=INK)
    left_text(im, 960, 370, "HER AKŞAM 20:30", 104, R.SUN, seg(t, 0.5, 0.9))
    left_text(im, 960, 500, "DÜELLO SAATİ", 124, R.CREAM, seg(t, 0.7, 1.1))
    left_text(im, 960, 640, "Rakiplerinle aynı saatte buluş", 50, R.CREAM, seg(t, 1.2, 1.6), NUN)
    left_text(im, 960, 720, "Her ay yeni lig, herkes sıfırdan başlar", 50, R.CREAM, seg(t, 1.5, 1.9), NUN)


def end(im, d, t):
    R.rays(im, 560, 540, t, 14)
    s = back(seg(t, 0, 0.5))
    R.emblem(im, 560, 540, 680 * s, rot=(1 - s) * -20)
    left_text(im, 960, 440, "DÜELLO", 210, R.CREAM, seg(t, 0.2, 0.6))
    left_text(im, 960, 600, "Online kelime düellosu", 74, R.SUN, seg(t, 0.45, 0.85), NUN)
    left_text(im, 960, 700, "Ücretsiz oyna", 60, R.CREAM, seg(t, 0.7, 1.1), NUN)


FN = dict(hook=hook, duel=duel, clock=clock, end=end)


def frame(name, t):
    im = R.background()
    FN[name](im, ImageDraw.Draw(im), t)
    return im


def sounds():
    buf = R.np.zeros(int(R.SR * LENGTH), R.np.float32)
    R.beat(buf, LENGTH)
    flip = R.tone(660, 0.09, 0.16, 35)
    chime = sum(R.tone(f, 0.9, 0.18, 3.5) for f in (523, 659, 784, 1047))
    ding = R.tone(880, 0.5, 0.25, 5) + R.tone(1320, 0.5, 0.15, 6)
    R.add(buf, 0.3, ding)
    for r in range(5):
        for i in range(6):
            R.add(buf, AT["duel"] + START + r * PER + 0.5 + 0.7 * (i * 0.12 + 0.2), flip)
    R.add(buf, AT["duel"] + 4.0, R.tone(220, 0.4, 0.3, 4, "sq"))
    R.add(buf, AT["duel"] + WIN, chime)
    for k in range(12):
        R.add(buf, AT["clock"] + 0.3 + k * 0.1, R.tone(1400, 0.04, 0.12, 90))
    R.add(buf, AT["clock"] + 1.5, ding)
    R.add(buf, AT["end"], chime)
    n = int(R.SR * 0.8)
    buf[-n:] *= R.np.linspace(1, 0, n)
    peak = R.np.max(R.np.abs(buf)) or 1
    return (buf / peak * 0.8 * 32767).astype(R.np.int16)


def scene(job):
    name, a, n, path = job
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "1", path + ".tmp.mp4"], stdin=subprocess.PIPE)
    for k in range(a, a + n):
        p.stdin.write(frame(name, k / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("video encode failed: " + name)
    os.replace(path + ".tmp.mp4", path)
    return path


def render(out):
    jobs = []
    for name, ln in SCENES:
        n, a = round(ln * FPS), 0
        while a < n:                              # the long scene is cut in two so both cores have work
            m = min(n - a, 160)
            jobs.append((name, a, m, f"{out}.{len(jobs):02d}.mp4"))
            a += m
    with Pool(2) as pool:
        parts = pool.map(scene, jobs, chunksize=1)
    with open(out + ".txt", "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    with wave.open(out + ".wav", "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(R.SR)
        w.writeframes(sounds().tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", out + ".txt", "-i", out + ".wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    for p in parts + [out + ".txt", out + ".wav"]:
        os.remove(p)


if __name__ == "__main__":
    if sys.argv[1] == "preview":
        os.makedirs("/tmp/wide", exist_ok=True)
        for name, t in (("hook", 1.8), ("duel", 4.8), ("duel", WIN + 0.9), ("clock", 2.6), ("end", 2.0)):
            frame(name, t).save(f"/tmp/wide/{name}-{t:05.2f}.png")
    else:
        render(sys.argv[2])
