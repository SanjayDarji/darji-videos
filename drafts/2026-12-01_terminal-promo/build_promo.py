"""TheSDTrader Terminal promo Reel (one-off renderer).

Uses real app screenshots (shots/*.jpg, captured 30 Nov 2026) and the Hindi
voice clips voice/s1.wav ... s8.wav.
    python3 -I build_promo.py frame <t>   # still at time t -> frame.jpg
    python3 -I build_promo.py cover
    python3 -I build_promo.py render
"""
import math, os, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W, H, FPS = 1080, 1920, 30
CX = 510
FD = "/usr/share/fonts/truetype/google-fonts/"
PGU = FD + "HindVadodara-Bold.ttf"
PB, PSB, PM, PXB = FD + "Poppins-Bold.ttf", FD + "Poppins-SemiBold.ttf", FD + "Poppins-Medium.ttf", FD + "Poppins-ExtraBold.ttf"
BG = (10, 15, 31); CARD = (20, 28, 52); CARD2 = (30, 42, 78); GOLD = (245, 190, 55); WHITE = (244, 246, 250)
MUTED = (148, 160, 184); GREEN = (22, 199, 132); RED = (234, 57, 67); BLUE = (59, 130, 246); DARK = (8, 11, 22)
TEMPO, LEAD, GAP, TAIL = 1.12, 0.25, 0.25, 1.3

_fc = {}
def F(p, s):
    k = (p, s)
    if p == "GU": p = PGU; k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eback(x, s=1.7): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def prog(t, a, d): return clamp((t - a) / d)

# ------------------------------------------------------------------ script
SCENES = [
    dict(kind="hook", text="Option या swing trade लेने से पहले, क्या आपको पता है आज Nifty के levels कहाँ हैं?",
         subs=["*Option* या *swing* trade से पहले...", "आज *Nifty* के *levels* कहाँ हैं?"]),
    dict(kind="chaos", text="दस अलग apps और charts के बीच confusion? अब सब कुछ एक ही जगह: द एस डी ट्रेडर Terminal.",
         subs=["दस अलग *apps* और *charts*... *confusion*?", "अब सब कुछ एक जगह: *TheSDTrader Terminal*"]),
    dict(kind="feature", kick="FOR OPTION TRADERS", head="आज के Levels, एक screen पर",
         shots=[("lv_cards", 1380, 1443), ("lv_intra", 110, 190)],
         chips=["Pivot", "CPR", "Camarilla", "VIX Expected Move"],
         subs=["*Option traders* के लिए: *Pivot*, *CPR* और *Camarilla* levels,", "और *India VIX* से आज और इस हफ़्ते का *expected move*"]),
    dict(kind="feature", kick="FOR SWING TRADERS", head="Zones, Scanner, Heatmap",
         shots=[("lv_swing2", 90, 200), ("scan3", 440, 620), ("sectB_3", 380, 470)],
         chips=["S/R Zones", "NSE Scanner", "Sector Heatmap"],
         subs=["*Swing traders* के लिए: *support-resistance zones*,", "पूरे *NSE* का *scanner* और *sector heatmap*", "कौन सा sector *मज़बूत* है, एक नज़र में"]),
    dict(kind="season", subs=["*Seasonal data*: पिछले 11 *December* में", "*Nifty 50* का कौन सा stock औसतन सबसे ज़्यादा चढ़ा?",
                              "*Hindalco*: औसतन करीब *+6%*, 11 में से *8 साल* ऊपर", "पर *past data*, future की *guarantee नहीं*"]),
    dict(kind="ipo", subs=["*IPO*: current और upcoming, *subscription* और *GMP* एक page पर", "और *price alert*, आवाज़ के साथ"]),
    dict(kind="feature", kick="PRACTICE + GUJARATI", head="Time Machine + Gujarati",
         shots=[("tm_3", 60, 120), ("tm_buy1", 240, 280), ("guB_1", 200, 230)],
         chips=["Buy / Sell / Wait", "Score", "ગુજરાતી"],
         subs=["*Time Machine*: पुराने charts पर *Buy, Sell* या *Wait* की practice", "और पूरा app *गुजराती* में भी"]),
    dict(kind="offer", subs=["यह सब, सिर्फ़ *₹100 महीना*", "*Bio* में link खोलो, *QR scan* करके pay करो", "*Screenshot WhatsApp* करो, *access link* पाओ"]),
    dict(kind="outro", subs=["*Educational tool*, कोई buy/sell call नहीं", "हम *SEBI रजिस्टर्ड नहीं* हैं, यह *निवेश सलाह नहीं*", "Follow करो *TheSDTrader*"]),
]

# ------------------------------------------------------------------ timing
def wav_len(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate()

def prep_voice():
    out = []
    for i in range(1, len(SCENES) + 1):
        src, dst = os.path.join(HERE, "voice", f"s{i}.wav"), os.path.join(HERE, "voice", f"t{i}.wav")
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter:a", f"atempo={TEMPO}",
                                   "-ar", "44100", "-ac", "1", dst])
        out.append(dst)
    return out

VOICE = prep_voice()
STARTS, DURS = [], []
_t = 0.0
for i, v in enumerate(VOICE):
    d = LEAD + wav_len(v) + GAP + (TAIL if i == len(VOICE) - 1 else 0)
    STARTS.append(_t); DURS.append(d); _t += d
TOTAL = _t

# ------------------------------------------------------------------ assets
def load_shot(n): return Image.open(os.path.join(HERE, "shots", n + ".jpg")).convert("RGB")
SHOTS = {n: load_shot(n) for n in ["home", "lv_cards", "lv_intra", "lv_swing2", "scan3", "sectB_3", "tm_3", "tm_buy1", "guB_1"]}
FACE = Image.open(os.path.join(ROOT, "assets", "face_original.png")).convert("RGBA")

def circle_face(d):
    f = FACE.copy(); s = min(f.size); f = f.crop(((f.width - s) // 2, 0, (f.width - s) // 2 + s, s)).resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d * 4, d * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
    f.putalpha(m.resize((d, d), Image.LANCZOS)); return f
AV = circle_face(78); FACE_BIG = circle_face(250)

def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    base = np.array(BG, float)
    g = np.exp(-(((x - 0.5) ** 2) / 0.18 + ((y - 0.32) ** 2) / 0.05))
    img = base + g[..., None] * np.array([22, 30, 70]) + (y[..., None] * np.array([0, 4, 10]))
    img = np.clip(img, 0, 255).astype(np.uint8)
    im = Image.fromarray(img, "RGB")
    d = ImageDraw.Draw(im)
    for gx in range(0, W, 60): d.line([gx, 0, gx, H], fill=(16, 22, 42))
    for gy in range(0, H, 60): d.line([0, gy, W, gy], fill=(16, 22, 42))
    return im
BGIMG = make_bg()

CW, CH = 800, 660
_cmask = Image.new("L", (CW, CH), 0); ImageDraw.Draw(_cmask).rounded_rectangle([0, 0, CW - 1, CH - 1], 34, fill=255)
_shadow = Image.new("RGBA", (CW + 120, CH + 120), (0, 0, 0, 0))
ImageDraw.Draw(_shadow).rounded_rectangle([60, 70, CW + 60, CH + 70], 40, fill=(0, 0, 0, 170))
_shadow = _shadow.filter(ImageFilter.GaussianBlur(26))

# ------------------------------------------------------------------ drawing helpers
def alpha_text(im, xy, s, f, fill, a=1.0, anchor="mm", stroke=0, sfill=(0, 0, 0)):
    if a <= 0.01: return
    if a >= 0.99:
        ImageDraw.Draw(im).text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill); return
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, s, font=f, fill=fill + (int(255 * a),), anchor=anchor, stroke_width=stroke, stroke_fill=sfill + (int(255 * a),))
    im.alpha_composite(lay)

def rbox(im, box, r, fill, outline=None, w=0, a=1.0):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, r, fill=fill + (int(255 * a),) if fill else None,
                                          outline=outline + (int(255 * a),) if outline else None, width=w)
    im.alpha_composite(lay)

def pill(im, cx, cy, s, f, bg, fg, a=1.0, padx=26, h=None):
    tw = ImageDraw.Draw(im).textlength(s, font=f); h = h or int(f.size * 1.75)
    rbox(im, [cx - tw / 2 - padx, cy - h / 2, cx + tw / 2 + padx, cy + h / 2], h // 2, bg, a=a)
    alpha_text(im, (cx, cy), s, f, fg, a)
    return tw + 2 * padx

def screen_card(im, name, y0, y1, p, cy, a=1.0, scale=1.0, label=True):
    """Pan a crop of the screenshot from y0 to y1 (shot pixels) as p goes 0->1."""
    sh = SHOTS[name]; ch = int(sh.width * CH / CW)
    yy = int(y0 + (y1 - y0) * eo(p)); yy = max(0, min(sh.height - ch, yy))
    crop = sh.crop((0, yy, sh.width, yy + ch)).resize((CW, CH), Image.BILINEAR).convert("RGBA")
    crop.putalpha(_cmask)
    w, h = int(CW * scale), int(CH * scale)
    if scale != 1.0: crop = crop.resize((w, h), Image.BILINEAR); sd = _shadow.resize((w + 120, h + 120))
    else: sd = _shadow
    x0, y0c = CX - w // 2, int(cy - h // 2)
    if a < 0.99:
        crop.putalpha(Image.eval(crop.getchannel("A"), lambda v: int(v * a)))
        sd = sd.copy(); sd.putalpha(Image.eval(sd.getchannel("A"), lambda v: int(v * a)))
    im.alpha_composite(sd, (x0 - 60, y0c - 60))
    im.alpha_composite(crop, (x0, y0c))
    rbox(im, [x0, y0c, x0 + w, y0c + h], int(34 * scale), None, GOLD, 3, a * 0.9)
    if label:
        alpha_text(im, (CX, y0c + h + 26), "Real app screenshot · 30 Nov 2026 data · prices delayed", F(PM, 22), MUTED, a)

def wrap(s, f, maxw):
    d = ImageDraw.Draw(BGIMG); words, lines, cur = s.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t.replace("*", ""), font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def subtitle(im, i, lt):
    subs = SCENES[i]["subs"]; vs, vd = LEAD, DURS[i] - LEAD - GAP - (TAIL if i == len(SCENES) - 1 else 0)
    lens = [len(s) for s in subs]; tot = sum(lens); acc = vs; k = 0
    for j, L in enumerate(lens):
        if lt >= acc: k = j
        acc += vd * L / tot
    if lt < vs - 0.15: return
    s = subs[k]; f = F(PSB, 46); lines = wrap(s, f, 790)
    a = eo(prog(lt, vs - 0.15, 0.2)) if k == 0 else 1.0
    base = 1365 - (len(lines) - 1) * 33
    d = ImageDraw.Draw(im)
    for li, line in enumerate(lines):
        segs = line.split("*"); plain = line.replace("*", "")
        tw = d.textlength(plain, font=f); x = CX - tw / 2; y = base + li * 66
        rbox(im, [x - 22, y - 34, x + tw + 22, y + 36], 18, DARK, a=0.72 * a)
        for si, seg in enumerate(segs):
            if not seg: continue
            alpha_text(im, (x, y), seg, f, GOLD if si % 2 else WHITE, a, anchor="lm", stroke=2, sfill=(0, 0, 0))
            x += d.textlength(seg, font=f)

def brand(im, i):
    im.alpha_composite(AV, (92, 254))
    ImageDraw.Draw(im).ellipse([90, 252, 172, 334], outline=GOLD, width=3)
    alpha_text(im, (188, 280), "TheSDTrader", F(PXB, 40), GOLD, anchor="lm")
    alpha_text(im, (190, 318), "TERMINAL · शैक्षणिक टूल", F(PM, 22), MUTED, anchor="lm")
    if 1 <= i <= len(SCENES) - 2:
        pill(im, 840, 292, "₹100/महीना", F(PB, 26), GOLD, DARK, padx=20)

# ------------------------------------------------------------------ scenes
def sc_hook(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    screen_card(im, "lv_intra", 60, 220, lt / d, 1000 + 40 * (1 - a), a * 0.95, 0.84 + 0.04 * lt / d)
    pa = eback(prog(lt, 0.05, 0.45))
    pill(im, CX, 430, "OPTION  ·  SWING  ·  IPO", F(PB, 30), CARD2, GOLD, a)
    f1 = F(PXB, int(86 * (0.7 + 0.3 * pa)))
    alpha_text(im, (CX, 520), "आज के LEVELS", f1, WHITE, a, stroke=4)
    alpha_text(im, (CX, 610), "कहाँ हैं?", F(PXB, 74), GOLD, eo(prog(lt, 0.6, 0.4)), stroke=4)

CHAOS = [("10 Apps", 210, 470, -8), ("Charts", 700, 450, 7), ("News", 300, 620, 5), ("Telegram", 690, 640, -6),
         ("Alerts", 220, 800, 9), ("Excel", 640, 820, -4), ("Screener", 430, 960, 6)]

def sc_chaos(im, lt, d):
    split = 0.45 * d
    if lt < split + 0.3:
        fa = 1 - eo(prog(lt, split, 0.3))
        for k, (s, x, y, rot) in enumerate(CHAOS):
            pa = eback(prog(lt, 0.1 + k * 0.12, 0.35))
            if pa <= 0: continue
            f = F(PB, 40); tw = ImageDraw.Draw(im).textlength(s, font=f)
            lay = Image.new("RGBA", (int(tw + 80), 110), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([4, 10, tw + 76, 100], 26, fill=CARD2 + (230,), outline=RED + (255,), width=3)
            ld.text(((tw + 80) / 2, 55), s, font=f, fill=WHITE, anchor="mm")
            wob = math.sin(lt * 5 + k) * 3
            lay = lay.rotate(rot + wob, expand=True, resample=Image.BICUBIC)
            sc = 0.6 + 0.4 * pa; lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))))
            lay.putalpha(Image.eval(lay.getchannel("A"), lambda v: int(v * fa)))
            im.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))
        q = eo(prog(lt, 1.6, 0.4)) * fa
        alpha_text(im, (CX, 1130), "CONFUSION?", F(PXB, 84), RED, q, stroke=4)
    else:
        p = prog(lt, split, d - split); a = eo(prog(lt, split + 0.2, 0.4))
        alpha_text(im, (CX, 425), "सब कुछ एक जगह", F(PB, 46), WHITE, a)
        alpha_text(im, (CX, 500), "TheSDTrader TERMINAL", F(PXB, 64), GOLD, a, stroke=3)
        screen_card(im, "home", 0, 70, p, 905, a, 0.92 + 0.08 * eo(prog(lt, split + 0.2, 0.6)))

def chips_row(im, chips, lt, d, y=1235):
    f = F(PB, 28); dr = ImageDraw.Draw(im)
    ws = [dr.textlength(c, font=f) + 44 for c in chips]
    rows, cur = [], []
    for c, w_ in zip(chips, ws):
        if sum(x[1] for x in cur) + w_ + 14 * len(cur) > 820 and cur: rows.append(cur); cur = []
        cur.append((c, w_))
    rows.append(cur)
    k = 0
    for ri, row in enumerate(rows):
        tw = sum(w_ for _, w_ in row) + 14 * (len(row) - 1); x = CX - tw / 2
        for c, w_ in row:
            pa = eback(prog(lt, 0.5 + k * (d * 0.55 / max(1, len(chips))), 0.35))
            if pa > 0:
                yy = y + ri * 62 + (1 - pa) * 30
                rbox(im, [x, yy - 26, x + w_, yy + 26], 26, CARD2, GOLD, 2, clamp(pa))
                gu = any('\u0a80' <= ch <= '\u0aff' for ch in c)
                alpha_text(im, (x + w_ / 2, yy + (3 if gu else 0)), c, F("GU", 32) if gu else f, WHITE, clamp(pa))
            x += w_ + 14; k += 1

def sc_feature(im, lt, d, sc):
    a = eo(prog(lt, 0, 0.35))
    pill(im, CX, 418, sc["kick"], F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 492), sc["head"], F(PXB, 52), WHITE, a, stroke=2)
    n = len(sc["shots"]); seg = d / n
    k = min(n - 1, int(lt / seg)); p = (lt - k * seg) / seg
    name, y0, y1 = sc["shots"][k]
    ca = eo(prog(lt - k * seg, 0, 0.3)) if k > 0 else a
    slide = (1 - eo(prog(lt - k * seg, 0, 0.35))) * 60
    screen_card(im, name, y0, y1, p, 845 + slide, ca, 0.9)
    if len(sc["chips"]) <= 3 or True: chips_row(im, sc["chips"], lt, d)

def sc_ipo(im, lt, d):
    split = 0.58 * d
    a = eo(prog(lt, 0, 0.35))
    if lt < split + 0.25:
        fa = a * (1 - eo(prog(lt, split, 0.25)))
        pill(im, CX, 418, "FOR IPO INVESTORS", F(PB, 30), GOLD, DARK, fa)
        alpha_text(im, (CX, 492), "IPOs: open now & upcoming", F(PXB, 50), WHITE, fa, stroke=2)
        rbox(im, [130, 560, 890, 1180], 34, CARD, GOLD, 3, fa)
        rows = [("Mainboard + SME", "सारे current और upcoming IPO"), ("Price band · Lot · Dates", "एक ही table में"),
                ("Subscription", "NSE से, दिन के हिसाब से"), ("GMP", "Grey market premium · unofficial")]
        for k, (t1, t2) in enumerate(rows):
            pa = eback(prog(lt, 0.35 + k * 0.45, 0.35)) * fa
            if pa <= 0: continue
            y = 640 + k * 135; x = 190 + (1 - clamp(pa)) * 40
            ImageDraw.Draw(im).ellipse([x - 22, y - 22, x + 22, y + 22], fill=GREEN)
            ImageDraw.Draw(im).line([(x - 11, y + 1), (x - 3, y + 10), (x + 12, y - 9)], fill=DARK, width=6)
            alpha_text(im, (x + 50, y - 18), t1, F(PB, 40), WHITE, clamp(pa), anchor="lm")
            alpha_text(im, (x + 50, y + 28), t2, F(PM, 28), MUTED, clamp(pa), anchor="lm")
        alpha_text(im, (CX, 1210), "Feature list · live IPO data comes from NSE", F(PM, 22), MUTED, fa)
    else:
        b = eo(prog(lt, split + 0.15, 0.4))
        pill(im, CX, 418, "PRICE ALERTS", F(PB, 30), GOLD, DARK, b)
        alpha_text(im, (CX, 492), "Banner + Sound", F(PXB, 56), WHITE, b, stroke=2)
        y = 640 + (1 - b) * -60
        rbox(im, [150, y, 870, y + 190], 22, CARD, (36, 48, 74), 2, b)
        rbox(im, [150, y, 162, y + 190], 6, GREEN, a=b)
        alpha_text(im, (200, y + 62), "NIFTY 50 crossed above R1", F(PB, 40), WHITE, b, anchor="lm")
        alpha_text(im, (200, y + 122), "आपका set किया level · 3 सेकंड banner", F(PM, 30), MUTED, b, anchor="lm")
        dd = ImageDraw.Draw(im); dd.line([(825, y + 30), (845, y + 50)], fill=MUTED, width=4); dd.line([(845, y + 30), (825, y + 50)], fill=MUTED, width=4)
        # sound waves
        for k in range(9):
            hh = 30 + 90 * abs(math.sin(lt * 7 + k * 0.8)) * b
            x = CX - 200 + k * 50
            rbox(im, [x - 12, 1000 - hh / 2, x + 12, 1000 + hh / 2], 12, GOLD, a=b)
        alpha_text(im, (CX, 1150), "उदाहरण · Example alert", F(PM, 26), MUTED, b)

STEPS = [("1", "Bio में link खोलो"), ("2", "QR scan करके ₹100 pay करो"), ("3", "Screenshot WhatsApp करो"), ("4", "Access link पाओ")]

# December returns of Nifty 50 stocks, Dec 2015 - Dec 2025 (11 Decembers), Yahoo Finance monthly closes,
# computed with the app's own core.monthly_returns. Ranked by average December return.
DEC = [("HINDALCO", 6.11, 8), ("ADANI ENT", 5.91, 7), ("WIPRO", 5.11, 9), ("TATA STEEL", 4.89, 8), ("INFOSYS", 3.92, 9)]
NIFTY_DEC = (1.42, 6)

def sc_season(im, lt, d):
    a = eo(prog(lt, 0, 0.35))
    pill(im, CX, 418, "SEASONAL DATA · DECEMBER", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 492), "December में कौन चढ़ा?", F(PXB, 54), WHITE, a, stroke=2)
    rbox(im, [110, 545, 910, 1215], 30, CARD, (40, 54, 92), 2, a)
    alpha_text(im, (150, 595), "Nifty 50 stocks · avg December return", F(PB, 30), WHITE, a, anchor="lm")
    alpha_text(im, (150, 635), "Dec 2015 – Dec 2025 · 11 साल", F(PM, 24), MUTED, a, anchor="lm")
    hl = prog(lt, 0.5 * d, 0.4)
    mx = DEC[0][1]
    for k, (nm, v, up) in enumerate(DEC):
        pa = eo(prog(lt, 0.6 + k * 0.35, 0.7))
        if pa <= 0: continue
        y = 715 + k * 92; bw = int(260 * v / mx * pa)
        on = k == 0 and hl > 0
        if on: rbox(im, [124, y - 40, 896, y + 40], 18, (60, 48, 14), GOLD, 3, hl)
        alpha_text(im, (150, y), nm, F(PB, 30), GOLD if on else WHITE, pa, anchor="lm")
        rbox(im, [400, y - 16, 400 + max(bw, 8), y + 16], 12, GREEN, a=pa)
        alpha_text(im, (410 + bw + 10, y), f"+{v * pa:.1f}%", F(PB, 30), WHITE, pa, anchor="lm")
        alpha_text(im, (880, y), f"{up}/11 up", F(PM, 24), MUTED, pa, anchor="rm")
    nb = eo(prog(lt, 2.6, 0.5))
    alpha_text(im, (CX, 1185), f"Nifty 50 index: avg +{NIFTY_DEC[0]:.1f}%, up {NIFTY_DEC[1]} of 11 Decembers", F(PM, 24), MUTED, nb)
    alpha_text(im, (CX, 1245), "Past data · not a recommendation · Source: Yahoo Finance", F(PM, 22), MUTED, a)

def sc_offer(im, lt, d):
    a = eback(prog(lt, 0.05, 0.5))
    alpha_text(im, (CX, 420), "यह सब, सिर्फ़", F(PB, 44), WHITE, clamp(a))
    f = F(PXB, int(150 * (0.6 + 0.4 * clamp(a))))
    alpha_text(im, (CX - 70, 545), "₹100", f, GOLD, clamp(a), stroke=4)
    alpha_text(im, (CX + 200, 575), "/ महीना", F(PB, 50), WHITE, clamp(a))
    starts = [0.22, 0.38, 0.55, 0.72]
    for k, (n, s) in enumerate(STEPS):
        pa = eback(prog(lt, starts[k] * d, 0.4))
        if pa <= 0: continue
        y = 720 + k * 125; x0 = 140 + (1 - clamp(pa)) * 60
        rbox(im, [x0, y - 50, 880, y + 50], 26, CARD, GOLD if k == 3 else (40, 54, 92), 3, clamp(pa))
        ImageDraw.Draw(im).ellipse([x0 + 22, y - 32, x0 + 86, y + 32], fill=GOLD)
        alpha_text(im, (x0 + 54, y), n, F(PXB, 36), DARK, clamp(pa))
        alpha_text(im, (x0 + 112, y), s, F(PB, 38), WHITE, clamp(pa), anchor="lm")
    alpha_text(im, (CX, 1230), "Educational tool · No buy/sell calls · No profit promise", F(PM, 24), MUTED, eo(prog(lt, 1.0, 0.5)))

def sc_outro(im, lt, d):
    a = eo(prog(lt, 0, 0.5))
    im.alpha_composite(FACE_BIG, (CX - 125, 400))
    ImageDraw.Draw(im).ellipse([CX - 128, 397, CX + 128, 653], outline=GOLD, width=5)
    alpha_text(im, (CX, 730), "TheSDTrader", F(PXB, 104), GOLD, a, stroke=3)
    pill(im, CX, 830, "FOLLOW  ·  SAVE  ·  SHARE", F(PB, 32), WHITE, DARK, eo(prog(lt, 0.5, 0.4)))
    b = eo(prog(lt, 1.2, 0.5))
    rbox(im, [110, 910, 910, 1150], 26, (60, 16, 22), RED, 2, b)
    alpha_text(im, (CX, 975), "हम SEBI रजिस्टर्ड नहीं हैं।", F(PB, 44), WHITE, b)
    alpha_text(im, (CX, 1040), "यह जानकारी सिर्फ़ शैक्षणिक है, निवेश सलाह नहीं।", F(PSB, 32), WHITE, b)
    alpha_text(im, (CX, 1100), "Educational only · Not investment advice · Markets carry risk", F(PM, 22), MUTED, b)
    alpha_text(im, (CX, 1210), "Not SEBI-registered", F(PM, 24), MUTED, b)

def frame(t):
    im = BGIMG.copy().convert("RGBA")
    i = max(k for k in range(len(STARTS)) if STARTS[k] <= t + 1e-6); lt = t - STARTS[i]; d = DURS[i]
    sc = SCENES[i]; kd = sc["kind"]
    if kd == "hook": sc_hook(im, lt, d)
    elif kd == "chaos": sc_chaos(im, lt, d)
    elif kd == "feature": sc_feature(im, lt, d, sc)
    elif kd == "ipo": sc_ipo(im, lt, d)
    elif kd == "season": sc_season(im, lt, d)
    elif kd == "offer": sc_offer(im, lt, d)
    elif kd == "outro": sc_outro(im, lt, d)
    brand(im, i)
    subtitle(im, i, lt)
    # flash on scene cut
    if lt < 0.12 and i > 0:
        rbox(im, [0, 0, W, H], 0, (255, 255, 255), a=0.18 * (1 - lt / 0.12))
    return im.convert("RGB")

# ------------------------------------------------------------------ audio
SR = 44100
def read_wav(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def music(n):
    t = np.arange(n) / SR; bpm = 100; beat = 60 / bpm
    chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    out = np.zeros(n, np.float32); bar = beat * 4
    for ci in range(int(n / SR / bar) + 1):
        notes = chords[ci % 4]; a, b = int(ci * bar * SR), min(n, int((ci + 1) * bar * SR))
        if a >= n: break
        tt = t[a:b] - ci * bar; env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.3)
        for m in notes:
            f = 440 * 2 ** ((m - 69) / 12)
            out[a:b] += 0.05 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt))
        bf = 440 * 2 ** ((notes[0] - 12 - 69) / 12)
        out[a:b] += 0.07 * env * np.sin(2 * np.pi * bf * tt)
    rng = np.random.default_rng(1)
    for k in range(int(n / SR / beat)):
        a = int(k * beat * SR); L = min(int(0.25 * SR), n - a)
        if L <= 0: break
        tt = np.arange(L) / SR
        out[a:a + L] += 0.22 * np.sin(2 * np.pi * (50 + 70 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14)
        h = int((k + 0.5) * beat * SR); L2 = min(int(0.05 * SR), n - h)
        if L2 > 0: out[h:h + L2] += 0.03 * rng.standard_normal(L2) * np.exp(-np.arange(L2) / SR * 80)
    return out

def whoosh(L=0.4):
    n = int(L * SR); rng = np.random.default_rng(7); x = rng.standard_normal(n).astype(np.float32)
    x = np.convolve(x, np.ones(18) / 18, "same"); env = np.sin(np.pi * np.arange(n) / n) ** 2
    return 0.35 * x * env

def chime():
    out = []
    for f, d in ((880, 0.18), (1320, 0.3)):
        n = int(d * SR); tt = np.arange(n) / SR; out.append(0.25 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9))
    return np.concatenate(out)

def build_audio(path):
    n = int((TOTAL + 0.5) * SR); voice = np.zeros(n, np.float32)
    for i, v in enumerate(VOICE):
        x = read_wav(v); a = int((STARTS[i] + LEAD) * SR); voice[a:a + len(x)] += x[: n - a] * 1.25
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    duck = 1 - 0.55 * np.clip(env / 0.03, 0, 1)
    mix = voice + music(n) * duck * 0.9
    for i in range(1, len(STARTS)):
        w = whoosh(); a = int((STARTS[i] - 0.15) * SR); mix[a:a + len(w)] += w[: n - a]
    ipo = SCENES.index(next(s for s in SCENES if s["kind"] == "ipo"))
    c = chime(); a = int((STARTS[ipo] + 0.58 * DURS[ipo] + 0.2) * SR); mix[a:a + len(c)] += c
    c2 = chime(); a = int((STARTS[[s["kind"] for s in SCENES].index("offer")] + 0.3) * SR); mix[a:a + len(c2)] += c2 * 0.8
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

# ------------------------------------------------------------------ cover
def cover():
    im = BGIMG.copy().convert("RGBA")
    pill(im, CX + 30, 330, "OPTION · SWING · IPO", F(PB, 36), GOLD, DARK)
    alpha_text(im, (CX + 30, 450), "सब एक", F(PXB, 110), WHITE, stroke=4)
    alpha_text(im, (CX + 30, 575), "TERMINAL में", F(PXB, 104), GOLD, stroke=4)
    sh = SHOTS["lv_intra"]; crop = sh.crop((0, 110, sh.width, 110 + int(sh.width * 560 / 700))).resize((700, 560)).convert("RGBA")
    m = Image.new("L", (700, 560), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 699, 559], 30, fill=255); crop.putalpha(m)
    crop = crop.rotate(-4, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(_shadow.resize((crop.width + 120, crop.height + 120)), (CX + 30 - crop.width // 2 - 60, 690 - 60))
    im.alpha_composite(crop, (CX + 30 - crop.width // 2, 690))
    fb = circle_face(300); im.alpha_composite(fb, (70, 1180))
    ImageDraw.Draw(im).ellipse([66, 1176, 374, 1484], outline=GOLD, width=6)
    alpha_text(im, (700, 1290), "₹100", F(PXB, 150), GOLD, stroke=4)
    alpha_text(im, (700, 1410), "/ महीना", F(PB, 60), WHITE)
    alpha_text(im, (CX + 30, 1580), "TheSDTrader", F(PXB, 84), GOLD, stroke=3)
    alpha_text(im, (CX + 30, 1650), "Educational tool · Not SEBI-registered · No buy/sell calls", F(PM, 28), MUTED)
    im.convert("RGB").save(os.path.join(HERE, "cover.jpg"), quality=92)

def _render(fi): return frame(fi / FPS).tobytes()

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "frame":
        frame(float(sys.argv[2])).save(os.path.join(HERE, "frame.jpg"), quality=88)
    elif cmd == "sheet":
        ts = [float(x) for x in sys.argv[2:]]; ims = [frame(t).resize((360, 640)) for t in ts]
        sh = Image.new("RGB", (360 * len(ims), 640))
        for k, x in enumerate(ims): sh.paste(x, (k * 360, 0))
        sh.save(os.path.join(HERE, "sheet.jpg"), quality=85)
    elif cmd == "cover": cover()
    elif cmd == "render":
        print("total", round(TOTAL, 2), "s; starts", [round(s, 2) for s in STARTS])
        apath = os.path.join(HERE, "audio.wav"); build_audio(apath)
        nf = int(TOTAL * FPS); out = os.path.join(HERE, "video.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(FPS), "-i", "-", "-i", apath, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                              stdin=subprocess.PIPE)
        with Pool(max(1, os.cpu_count() - 1)) as pool:
            for b in pool.imap(_render, range(nf), chunksize=8): ff.stdin.write(b)
        ff.stdin.close(); ff.wait(); os.remove(apath); print("ok", out)
