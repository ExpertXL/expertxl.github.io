#!/usr/bin/env python3
"""Build series.json (the 3-month reel plan, Turkish + English) and merge it into reels/plan.json.

  python3 build_series.py            write series.json, add its reels to reels/plan.json (keeps existing entries)
"""
import datetime as dt
import json
import os
import random
import re

import make_post as mp

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get("DUELLO_ASSETS", "/home/claude/u1-sort/app/src/main/assets")


def words(name):
    with open(os.path.join(ASSETS, name), encoding="utf-8") as f:
        return [w.strip().lower() for w in f if w.strip()]


ANS = {"tr": words("answers_tr.txt"), "en": words("answers_en.txt")}
def front_coded(name):
    """guesses_*.txt: each line is <shared prefix length><rest>, like the app's Words loader."""
    out, prev = [], ""
    with open(os.path.join(ASSETS, name), encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            m = re.match(r"(\d+)(.*)", line)
            w = prev[: int(m.group(1))] + m.group(2) if m else line
            out.append(w)
            prev = w
    return out


GUESS = {k: sorted(set(front_coded(f"guesses_{k}.txt")) | set(ANS[k])) for k in ANS}
for k in ANS:
    ANS[k] = [w.replace("i̇", "i") for w in ANS[k]]

# ---------------------------------------------------------------- authored content
# riddles: (answer, hint, meaning)
RID = {
    "tr": [
        ("kızak", "karda kayar", "Kar üstünde kaymak için kullanılan, altı kayaklı araç"),
        ("atkı", "boynu ısıtır", "Soğuktan korunmak için boyna sarılan uzun örgü"),
        ("salep", "kışın sıcak içilir", "Salep otunun kökünden yapılan, tarçınla içilen sıcak içecek"),
        ("kestane", "közde pişer", "Kışın sokaklarda közlenip satılan kabuklu meyve"),
        ("çorba", "kaşıkla içilir", "Sebze, et ya da tahılla pişirilen sulu yemek"),
        ("soba", "evi ısıtır", "Odun ya da kömür yakarak ortamı ısıtan araç"),
        ("bulut", "gökyüzünde gezer", "Havada asılı duran su damlacıkları kümesi"),
        ("kitap", "sayfaları var", "Ciltlenmiş basılı sayfalardan oluşan eser"),
        ("kalem", "yazı yazar", "Yazı yazmaya ya da çizmeye yarayan araç"),
        ("bilet", "maça girerken lazım", "Giriş ya da yolculuk hakkı veren kâğıt"),
        ("sevgi", "14 Şubat'ın kelimesi", "Birine duyulan derin bağlılık ve şefkat"),
        ("deniz", "mavi ve tuzlu", "Yer yüzünün büyük kısmını kaplayan tuzlu su"),
        ("limon", "ekşi ve sarı", "Sarı kabuklu, ekşi sulu bir meyve"),
        ("demlik", "çay burada demlenir", "Çayın demlendiği küçük kap"),
        ("simit", "susamlı halka", "Susamlı, halka biçiminde fırın ürünü"),
        ("pusula", "yön gösterir", "İğnesi hep kuzeyi gösteren alet"),
    ],
    "en": [
        ("frost", "cold morning crystals", "Thin ice that forms on cold surfaces overnight"),
        ("scarf", "keeps your neck warm", "A long piece of fabric worn around the neck"),
        ("cocoa", "a hot winter drink", "A warm chocolate drink made from cacao"),
        ("candle", "it lights the table", "Wax with a wick that burns to give light"),
        ("cookie", "Santa's favorite snack", "A small, sweet baked treat"),
        ("sleigh", "Santa rides it", "A sledge pulled by reindeer over the snow"),
        ("piano", "it has 88 keys", "A large instrument you play with keys"),
        ("rocket", "it flies to space", "A vehicle that is launched into space"),
        ("honey", "bees make it", "A sweet, sticky food made by bees"),
        ("castle", "kings live here", "A large old building with towers and walls"),
        ("planet", "Earth is one", "A large round body that orbits a star"),
        ("heart", "the word of February 14", "The organ that pumps blood, and the symbol of love"),
        ("lemon", "sour and yellow", "A yellow fruit with sour juice"),
        ("tiger", "a big striped cat", "A large wild cat with orange and black stripes"),
        ("ocean", "huge, blue and salty", "A very large area of salt water"),
        ("clock", "it tells the time", "A device that shows the hours and minutes"),
        ("bread", "baked every morning", "A food made of flour, water and yeast"),
        ("storm", "wind, rain and thunder", "Very bad weather with strong wind and rain"),
        ("pizza", "sliced and shared", "A flat dough baked with tomato and cheese"),
        ("jungle", "a thick, wild forest", "A hot, wet forest full of trees and animals"),
        ("igloo", "a house made of snow", "A dome-shaped shelter built from blocks of snow"),
        ("rainbow", "it shows up after rain", "An arc of colors in the sky after the rain"),
        ("garden", "flowers grow here", "A piece of land where plants and flowers grow"),
        ("guitar", "it has six strings", "A musical instrument with strings you strum"),
    ],
}
# duel answers (seasonal first)
DUE = {
    "tr": ["mutlu", "umut", "bahar", "şeker", "güneş", "orman", "masal", "kahve", "zafer", "ateş", "yağmur", "kalp", "sabah",
           "rüya", "macera", "tatil", "oyun"],
    "en": ["merry", "jolly", "angel", "winter", "party", "dream", "smile", "magic", "light", "happy", "beach", "music",
           "sunny", "brave", "trophy", "flower", "champ", "quest", "spring", "puzzle", "dance", "glory", "secret", "rhythm"],
}
LINES = {
    "tr": ["Her gün yeni bir kelime", "Rakibinden önce bul, potu kap!", "Gerçek rakiplerle kelime düellosu", "Aylık lig, gerçek ödüller"],
    "en": ["A new word every day", "Beat your rival, take the pot!", "Real 1-on-1 word duels", "Monthly leagues, real prizes"],
}

# ---------------------------------------------------------------- captions (never give away the answer)
CAP = {
    "tr": {
        "riddle": [
            "Bu kelimeyi bulabilir misin? 🤔 İpucu: {hint}. 5 saniyen var, cevabını yorumlara yaz! ⏳",
            "Yeşil doğru yer, sarı yanlış yer 🟩🟨 İpucu: {hint}. Kaç denemede bulursun?",
            "Kelime avı başladı 🔎 İpucu: {hint}. Bilen yoruma yazsın, bakalım kaç kişi bulacak!",
        ],
        "duel": [
            "Son harfte kazandı 😮 Rakibinden önce bul, pot katlansın, altınlar senin olsun! 🏆",
            "1 kelime, 2 rakip, katlanan pot ⚔️ Sen olsan kaçıncı satırda bulurdun?",
            "Düello böyle kazanılır 💪 Gerçek rakiplerle her gün yeni bir kelime.",
        ],
        "tail": "\n\nHer gün yeni kelime, aylık lig ve ödüller 🏆\n📲 App Store ve Google Play'de ücretsiz: \"Düello\"\n\n",
        "tags": "#Düello #kelimeoyunu #bulmaca #wordle #türkçe #kelimebulmaca #zekaoyunu",
        "short": "{first} 📲 App Store ve Google Play'de ücretsiz: Düello #Düello #kelimeoyunu",
    },
    "en": {
        "riddle": [
            "Can you guess this word? 🤔 Hint: {hint}. You have 5 seconds, drop your answer in the comments! ⏳",
            "Green = right spot, yellow = wrong spot 🟩🟨 Hint: {hint}. How many tries do you need?",
            "Word hunt time 🔎 Hint: {hint}. Comment your guess and see who gets it first!",
        ],
        "duel": [
            "Won it on the last row 😮 Find the word before your rival, double the pot and take the gold! 🏆",
            "1 word, 2 players, a pot that doubles ⚔️ Which row would you have solved it on?",
            "This is how you win a word duel 💪 Real rivals, a new word every day.",
        ],
        "tail": "\n\nA new word every day, monthly leagues and prizes 🏆\n📲 Free on the App Store and Google Play: \"Duello Word Duel\"\n\n",
        "tags": "#wordgame #wordle #wordgames #puzzle #brainteaser #wordpuzzle #mobilegame",
        "short": "{first} 📲 Free on the App Store and Google Play: Duello Word Duel #wordgame #wordle",
    },
}

# ---------------------------------------------------------------- guess rows
BAD = {"arses", "sexy", "drunk", "naked", "kill", "dead", "death", "bomb", "gun", "nazi", "hell", "damn", "bitch", "slave",
       "ölüm", "ölü", "silah", "bomba", "kan", "savaş", "piç", "orospu", "penis", "psycho", "casino", "idiot", "zombie",
       "nelson", "victor", "colin", "nancy", "molly", "maria", "billy", "sally", "tommy", "jenny", "harry", "graham", "murphy",
       "mason", "penny", "brazil", "bloke", "parker", "widow", "enemy", "drunk", "stole", "guilt", "uşak", "mafya", "seks",
       "sexy", "beer", "wine", "vodka", "drug", "drugs", "cocaine", "pills", "blood", "knife", "sword", "kurşun", "bıçak",
       "esrar", "içki", "rakı", "bira", "şarap", "kumar", "intihar", "porno", "fuck", "shit", "damn", "hell"}
BAD |= {"romeo", "kelly", "perry", "carol", "sonic", "berlin", "gloria", "frank", "teddy", "sarge", "greek", "killer", "coward",
        "priest", "iblis", "mezar", "savcı", "tüfek", "vefat", "suçlu", "sinirli", "ripped", "screw", "grief", "guilty", "taxes",
        "joint", "stres", "nurse", "agent", "trial", "warden", "comic", "elder", "alley", "prior", "spoil", "awful", "angry",
        "worry", "cattle", "dollar", "county", "farmer", "oxygen", "latest", "serial", "steady", "random", "suffer",
        "network", "cabinet", "highly", "deeply", "muscle", "dönme", "maden", "temsil", "lisans", "kamyon", "marina", "illa",
        "koro", "şahsi", "buçuk", "oral", "utanç", "bedel", "damar", "içmek", "ispat", "mesai", "sakat", "yatmak", "toplum",
        "kostüm", "memnun", "mesela", "liste", "metro", "teker", "asker", "dayı", "vaat", "yoğun", "albüm", "rapor", "duman",
        "katı", "kaba", "rica", "şair", "yasak", "yasal", "mekan", "tünel", "hazır", "kanıt", "evren", "haber", "seyir", "engel"}
BAD |= {"bobby", "jesse", "scotch", "lewis", "logan", "rocky", "henry", "booze", "misery", "threat", "bodies", "flört", "sefil",
        "domuz", "nakli", "kalbi", "kanı", "marley", "china", "motel", "punch", "bahis", "iflas", "amigo", "onbaşı", "delil",
        "yemin", "malum", "grave", "madam", "anger", "penalty", "version", "policy", "junior", "cities", "accent", "unable",
        "haven", "alert", "quote", "scout", "media", "ought", "civil", "spend", "speech", "amount", "return", "fairly",
        "bother", "remote", "shown", "taken", "chosen", "began", "these", "close", "stood", "blown", "petty", "quite",
        "fully", "nerve", "işlem", "sevk", "cilt", "heba", "içten", "mühim", "anlık", "madde", "aynen", "ödemek", "uçuk",
        "topu", "eşit", "etik", "mevzu", "maddi", "tutar", "kadın", "dokuz", "kasa", "baron", "hasta", "yaver", "çifte",
        "kasım", "yaban", "kuyu", "yaya", "mümkün", "makale", "sinyal", "wealth", "barrel", "indeed", "strict", "remind",
        "simply", "proper", "silver", "moron", "stink", "mummy", "benny", "peter", "texas", "jerry", "miller", "abuse",
        "trauma", "küfür", "haydut", "amma", "uyuz", "çıkın", "kadeh", "stolen", "dirty", "duties", "adult", "minor", "casus",
        "şahit", "fella", "clerk", "chuck", "beaten", "agency", "humble", "heaven", "saint", "mercy", "shame", "crawl",
        "eaten", "whose", "nicely", "launch", "arrive", "lonely", "spoke", "harsh", "tribe", "motive", "police", "divine",
        "script", "unlike", "journey", "approve", "rescue", "statue", "silent", "hammer", "throne", "temple", "sailor",
        "deeper", "series", "denli", "nakil", "hisse", "eyalet", "iptal", "nöbet", "itaat", "hamle", "derin", "çıkma",
        "edip", "kast", "hani", "evlat", "şerif", "sadık", "kredi", "litre", "günde", "zemin", "lazer", "prova", "bitmek",
        "hector", "ralph", "warren", "joseph", "sacred", "nasty", "scandal", "poker", "zombi", "imha", "faşist", "mahkum",
        "sober", "cruel", "cheat", "kaçak", "sneak", "alien", "stomach", "granny", "auntie", "daddy", "zehir", "ihmal", "divorce", "şaplak", "pierce"}
RESERVED = {"sevgi", "heart", "cookie", "sleigh"}


def ok_word(lang, w, n):
    return len(w) == n and w.isalpha()


def hits(g, a):
    m = mp.score(g, a)
    return m.count("g"), m.count("y")


def pick_rows(lang, ans, count, rnd, climb=False):
    """Valid guesses of the answer's length: a few letters right, never the answer itself, greens climbing for duels."""
    n = len(ans)
    pool = [w for w in ANS[lang] if ok_word(lang, w, n) and w != ans and w not in BAD]
    rows, used = [], set()
    for r in range(count):
        if climb:
            lo, hi = (min(r, n - 2), min(r + 1, n - 2))
        else:
            lo, hi = 0, 1
        need = 2 if not climb else 1
        cand = [w for w in pool if w not in used and lo <= hits(w, ans)[0] <= hi and need <= sum(hits(w, ans)) <= n - 1]
        if not cand:
            cand = [w for w in pool if w not in used and sum(hits(w, ans)) >= 1]
        w = rnd.choice(cand)
        used.add(w)
        rows.append(w)
    return rows


# ---------------------------------------------------------------- schedule
TR_EXISTING = {"2026-12-03", "2026-12-05", "2026-12-08", "2026-12-10", "2026-12-12", "2026-12-15", "2026-12-17", "2026-12-20",
               "2026-12-23", "2026-12-27", "2026-12-31"}
TIME = {"tr": "17:35:00", "en": "13:05:00"}


def schedule():
    out = []
    for day in (4, 6, 9, 11, 13, 14, 16, 18, 21, 24, 25, 26, 29):
        out.append(("en", dt.date(2026, 12, day)))
    d = dt.date(2027, 1, 1)
    k = 0
    while d <= dt.date(2027, 3, 3):
        out.append(("tr" if k % 2 == 0 else "en", d))
        d += dt.timedelta(days=1)
        k += 1
    return out


def build():
    rnd = random.Random(2027)
    rid = {k: list(v) for k, v in RID.items()}
    due = {k: list(v) for k, v in DUE.items()}
    eps, count = [], {"tr": 0, "en": 0}
    for lang, d in schedule():
        theme = "winter" if d <= dt.date(2027, 1, 6) else "classic"
        i = count[lang]
        count[lang] += 1
        fmt = "riddle" if i % 2 == 0 else "duel"
        # special days
        want = None
        if d == dt.date(2027, 2, 14):
            want = "sevgi" if lang == "tr" else "heart"
            fmt = "riddle"
        if d == dt.date(2026, 12, 24) and lang == "en":
            want, fmt = "cookie", "riddle"
        if d == dt.date(2026, 12, 29) and lang == "en":
            want, fmt = "sleigh", "riddle"
        if d == dt.date(2026, 12, 25) and lang == "en":
            fmt = "duel"
        if fmt == "riddle" and not rid[lang]:
            fmt = "duel"
        if fmt == "duel" and not due[lang]:
            fmt = "riddle"
        if fmt == "riddle":
            src = rid[lang]
            item = next((x for x in src if x[0] == want), None)
            if item is None:
                # keep Feb 14 words for Feb 14, winter words for winter
                for x in src:
                    if x[0] in RESERVED:
                        continue
                    item = x
                    break
                item = item or src[0]
            src.remove(item)
            ans, hint, meaning = item
            rows = pick_rows(lang, ans, 2, rnd)
            ep = dict(format="riddle", answer=ans, hint=hint, meaning=meaning, rows=rows)
        else:
            ans = due[lang].pop(0)
            rows = pick_rows(lang, ans, 4, rnd, climb=True) + [ans]
            ep = dict(format="duel", answer=ans, rows=rows, chars=rnd.choice([[0, 2], [1, 3], [3, 0], [2, 1]]),
                      pot=rnd.choice([400, 500, 600, 800]))
        c = CAP[lang]
        first = rnd.choice(c[fmt]).format(hint=ep.get("hint", ""))
        key = f"s-{lang}-{d.isoformat()}"
        ep.update(key=key, lang=lang, theme=theme, file=f"duello-{key}", line=rnd.choice(LINES[lang]),
                  at=f"{d.isoformat()}T{TIME[lang]}.000Z", cover_ms=1500 if fmt == "riddle" else 9000,
                  text=first + c["tail"] + c["tags"], short=c["short"].format(first=first))
        eps.append(ep)
    return eps


def main():
    eps = build()
    with open(os.path.join(HERE, "series.json"), "w", encoding="utf-8") as f:
        json.dump(eps, f, ensure_ascii=False, indent=1)
    plan_path = os.path.join(HERE, "reels", "plan.json")
    plan = json.load(open(plan_path, encoding="utf-8"))
    have = {p["key"] for p in plan}
    for e in eps:
        if e["key"] not in have:
            plan.append({k: e[k] for k in ("key", "file", "at", "cover_ms", "text", "short")} | {"lang": e["lang"]})
    plan.sort(key=lambda p: p["at"])
    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print(len(eps), "episodes;", sum(e["lang"] == "tr" for e in eps), "tr,", sum(e["lang"] == "en" for e in eps), "en")


if __name__ == "__main__":
    main()
