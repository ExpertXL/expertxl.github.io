#!/usr/bin/env python3
"""Düello New Year ad reel in Turkish and English (1080x1920, 30 fps, ~15 s), for posting and paid ads.

  python3 reels_ad.py preview            key frames -> /tmp/ad_preview/*.png
  python3 reels_ad.py render tr|en OUT   one finished reel with sound
"""
import math
import os
import random
import subprocess
import sys
import wave

from PIL import ImageDraw

import reels_yilbasi as ny
import reels as R

W, H, FPS = ny.W, ny.H, ny.FPS
seg, back, ease, scaled_text, text, F = ny.seg, ny.back, ny.ease, ny.scaled_text, ny.text, ny.F

LANGS = {
    "tr": dict(
        up=lambda s: s.replace("i", "İ").replace("ı", "I").upper(),
        hook1="KELİME", hook2="DÜELLOSU", hook3="Rakibinden önce bulabilir misin?",
        head="YILBAŞI DÜELLOSU", me="Sen", opp="Rakip", dbl="x2 KATLADI!", won="KAZANDIN! +1.200 altın",
        pot=lambda n: f"{n:,}".replace(",", "."),
        name="DÜELLO", line="Rakibinden önce bul, potu kap!", store="App Store · Google Play", search="Ücretsiz! Ara: \"Düello\"",
        feats=["Her gün yeni kelime", "Aylık lig ve ödüller", "Yılbaşı karakterleri"],
        ans="yıldız", rows=[("sen", "kartal"), ("rakip", "yağmur"), ("sen", "yalnız"), ("rakip", "yıllık"), ("sen", "yıldız")],
    ),
    "en": dict(
        up=str.upper,
        hook1="WORD", hook2="DUEL", hook3="Can you find it before your rival?",
        head="NEW YEAR DUEL", me="You", opp="Rival", dbl="x2 DOUBLED!", won="YOU WON! +1,200 gold",
        pot=lambda n: f"{n:,}",
        name="DUELLO", line="Beat your rival, take the pot!", store="App Store · Google Play", search="Free! Search: \"Duello Word Duel\"",
        feats=["A new word every day", "Monthly leagues and prizes", "New Year characters"],
        ans="cheer", rows=[("sen", "plant"), ("rakip", "house"), ("sen", "there"), ("rakip", "chest"), ("sen", "cheer")],
    ),
}
L = LANGS["tr"]

HOOK, DUEL_END, LENGTH = 2.6, 12.0, 15.5


def end_card(im, t):
    ny.rays(im, W / 2, 620, t, 12)
    s = back(seg(t, 0, 0.5))
    ny.emblem(im, W / 2, 620, 460 * s, rot=(1 - s) * -20)
    scaled_text(im, (W / 2, 950), L["name"], 150, ny.CREAM, back(seg(t, 0.2, 0.7)))
    scaled_text(im, (W / 2, 1075), L["line"], 56, ny.SUN, 1, "nunito_extrabold.ttf", seg(t, 0.4, 0.8))
    for i, f in enumerate(L["feats"]):
        scaled_text(im, (W / 2, 1190 + i * 70), "• " + f, 46, ny.ICE, 1, "nunito_extrabold.ttf",
                    seg(t, 0.7 + i * 0.25, 1.1 + i * 0.25))
    ny.pill(im, 1500, L["store"], fill=ny.GREEN, size=64, scale=back(seg(t, 1.4, 1.9)))
    scaled_text(im, (W / 2, 1650), L["search"], 50, ny.CREAM, 1, "nunito_extrabold.ttf", seg(t, 1.7, 2.1))


def hook(im, d, t):
    ny.rays(im, W / 2, 820, t, 10)
    s = back(seg(t, 0, 0.5))
    ny.emblem(im, W / 2, 820, 520 * s, rot=(1 - s) * -15)
    scaled_text(im, (W / 2, 300), L["hook1"], 120, ny.CREAM, back(seg(t, 0.15, 0.6)))
    scaled_text(im, (W / 2, 430), L["hook2"], 130, ny.SUN, back(seg(t, 0.35, 0.8)))
    scaled_text(im, (W / 2, 1270), L["hook3"], 56, ny.CREAM, 1, "nunito_extrabold.ttf", seg(t, 0.8, 1.2))
    for i in range(4):
        q = back(seg(t, 1.0 + i * 0.12, 1.5 + i * 0.12))
        ny.put_char(im, i, 190 + i * 233, 1560, 180 * q)


def duel(im, d, t):
    ans, rows = L["ans"], L["rows"]
    me_char, opp_char = 0, 2
    ny.rays(im, W / 2, 230, t, 6)
    scaled_text(im, (W / 2, 140), L["head"], 80, ny.SUN, back(seg(t, 0, 0.5)))
    per, start = 1.5, 0.8
    turn = int(max(0, t - start) // per) % 2
    end_at = DUEL_END - HOOK
    for side, (cx, ci, name) in enumerate([(230, me_char, L["me"]), (W - 230, opp_char, L["opp"])]):
        if turn == side and t < end_at - 1.6:
            d.rounded_rectangle([cx - 87, 243, cx + 87, 417], radius=48, outline=ny.SUN, width=8)
        ny.put_char(im, ci, cx, 330, 150)
        text(d, (cx, 460), name, F("nunito_extrabold.ttf", 44), ny.CREAM)
    dbl = seg(t, 4.4, 5.0)
    pot = 600 if dbl < 0.5 else 1200
    s = 1 + 0.35 * math.sin(math.pi * dbl)
    d.rounded_rectangle([W / 2 - 150, 280, W / 2 + 150, 380], radius=50, fill=ny.EMPTY_DARK)
    R.coin(d, W / 2 - 85, 330, 30)
    scaled_text(im, (W / 2 + 38, 334), L["pot"](pot), 54, ny.SUN, s)
    if 4.4 <= t < 6.0:
        ny.pill(im, 540, L["dbl"], fill=ny.SUN, fg=ny.NY1, scale=back(seg(t, 4.4, 4.8)) * (1 - seg(t, 5.7, 6.0)))
    size, gap = (130, 16) if len(ans) <= 6 else (112, 14)
    if len(ans) == 5:
        size = 150
    y0 = 620
    done, prog = [], []
    for r, (who, w) in enumerate(rows):
        a = start + r * per
        if t >= a + 0.5:
            done.append(w)
            prog.append(seg(t, a + 0.5, a + 1.2))
    x0 = ny.board(d, done, ans, 6, y0, size, gap, prog)
    for r, (who, w) in enumerate(rows[: len(done)]):
        y = y0 + r * (size + gap) + size / 2
        col = ny.CHARS[me_char][2] if who == "sen" else ny.CHARS[opp_char][2]
        d.rounded_rectangle([x0 - 46, y - 30, x0 - 18, y + 30], radius=12, fill=col)
    win_at = start + (len(rows) - 1) * per + 1.3
    win = seg(t, win_at, win_at + 0.5)
    if win > 0:
        ny.pill(im, 1760, L["won"], fill=ny.GREEN, scale=back(win))
        rnd = random.Random(3)
        for k in range(14):
            q = seg(t, win_at + 0.2 + k * 0.05, win_at + 1.0 + k * 0.05)
            if 0 < q < 1:
                sx = W / 2 + rnd.uniform(-120, 120)
                cx = sx + (230 - sx) * ease(q)
                cy = 330 - 160 * math.sin(math.pi * q)
                R.coin(d, cx, cy, 26)


def draw(im, d, t):
    if t < HOOK:
        hook(im, d, t)
    elif t < DUEL_END:
        duel(im, d, t - HOOK)
    else:
        end_card(im, t - DUEL_END)


FRAME = ny.frame(draw)


def use(lang):
    global L
    L = LANGS[lang]
    ny.UP = L["up"]


def sounds():
    buf = ny.np.zeros(int(ny.SR * LENGTH), ny.np.float32)
    ny.sleigh(buf, LENGTH)
    melody = [784, 659, 698, 784, 1047]
    flip = ny.tone(660, 0.09, 0.14, 35)
    for i, f in enumerate(melody):
        ny.add(buf, 0.3 + i * 0.12, ny.bell(f, 1.0, 0.16))
    for r in range(5):
        for i in range(len(L["ans"])):
            ny.add(buf, HOOK + 0.8 + r * 1.5 + 0.5 + i * 0.1, flip)
    ny.add(buf, HOOK + 4.4, ny.tone(220, 0.4, 0.28, 4, "sq"))
    win = HOOK + 0.8 + 4 * 1.5 + 1.3
    for i, f in enumerate(melody):
        ny.add(buf, win + i * 0.12, ny.bell(f, 1.0, 0.18))
    ny.add(buf, DUEL_END, ny.bell(1047, 1.5, 0.25))
    ny.add(buf, DUEL_END + 0.15, ny.bell(1319, 1.5, 0.2))
    n = int(ny.SR * 0.8)
    buf[-n:] *= ny.np.linspace(1, 0, n)
    peak = ny.np.max(ny.np.abs(buf)) or 1
    return (buf / peak * 0.8 * 32767).astype(ny.np.int16)


def render(lang, out):
    use(lang)
    tmp_v, tmp_a, part = out + ".v.mp4", out + ".wav", out + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp_v],
                         stdin=subprocess.PIPE)
    for k in range(int(LENGTH * FPS)):
        p.stdin.write(FRAME(k / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("video encode failed")
    with wave.open(tmp_a, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ny.SR)
        w.writeframes(sounds().tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", tmp_a, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", part], check=True)
    os.replace(part, out)
    os.remove(tmp_v)
    os.remove(tmp_a)


if __name__ == "__main__":
    if sys.argv[1] == "preview":
        out = "/tmp/ad_preview"
        os.makedirs(out, exist_ok=True)
        for lang in LANGS:
            use(lang)
            for t in (1.8, 6.0, 10.9, 14.5):
                FRAME(t).save(f"{out}/{lang}-{t:05.2f}.png")
    else:
        render(sys.argv[2], sys.argv[3])
