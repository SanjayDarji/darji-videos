"""TheSDTrader lesson Reel: how tomorrow's levels are calculated (worked example, Aug 2026).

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
# Worked example (data older than 3 months): Nifty 50, Wed 12 Aug 2026 -> levels for Thu 13 Aug 2026.
HI, LO, CL = 24473.3, 24265.9, 24435.9
P = (HI + LO + CL) / 3
BC = (HI + LO) / 2
TC = 2 * P - BC
R1, S1 = 2 * P - LO, 2 * P - HI
R2, S2 = P + (HI - LO), P - (HI - LO)
CPRW = abs(TC - BC) / P * 100
DAY13 = [("09:15", 24428.9, 24428.9, 24316.5, 24343.6), ("10:15", 24346.2, 24348.7, 24311.4, 24319.1),
         ("11:15", 24319.8, 24414.9, 24317.8, 24395.7), ("12:15", 24397.4, 24403.6, 24353.6, 24362.2),
         ("13:15", 24364.6, 24396.6, 24348.8, 24356.1), ("14:15", 24356.4, 24377.5, 24336.5, 24352.7),
         ("15:15", 24353.3, 24395.8, 24353.3, 24395.8)]

SCENES = [
    dict(kind="hook", subs=["कल के लिए *Nifty* के *levels* कैसे निकलते हैं?", "सिर्फ़ *तीन numbers* से।"]),
    dict(kind="inputs", subs=["पिछले दिन का *High*, *Low* और *Close* लो।", "उदाहरण: *12 अगस्त* का data।"]),
    dict(kind="pivot", subs=["*Pivot* = High, Low और Close का *average*।", "यह अगले दिन का *बीच का level* है।"]),
    dict(kind="rs", subs=["Pivot के ऊपर *R1*: *resistance*, जहाँ बढ़ता भाव अक्सर रुकता है।",
                          "नीचे *S1*: *support*, जहाँ गिरता भाव अक्सर संभलता है।"]),
    dict(kind="cpr", subs=["Pivot के आसपास का band है *CPR*।", "*पतला CPR*: अक्सर बड़ा move। *चौड़ा CPR*: अक्सर sideways।"]),
    dict(kind="example", subs=["*13 अगस्त*: Nifty गिरकर *S1* के बिल्कुल पास आया और वहीं से संभला।",
                               "पर हर दिन ऐसा नहीं होता: *levels टूटते भी हैं*।"]),
    dict(kind="outro", subs=["ये levels रोज़ *The SD Trader* app में अपने आप मिलते हैं।",
                             "हम *SEBI रजिस्टर्ड नहीं* हैं · यह *निवेश सलाह नहीं*।"]),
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
    alpha_text(im, (190, 318), "शैक्षणिक · निवेश सलाह नहीं", F(PM, 22), MUTED, anchor="lm")
    pill(im, 838, 292, "LESSON", F(PB, 24), GOLD, DARK, padx=18)


# ------------------------------------------------------------------ scenes
def f0(x): return f"{x:,.0f}"


def ladder(im, a, show, y_top=560, y_bot=1180, hl=None, label_side=True):
    """Vertical price scale with the levels. show = list of keys to draw."""
    lv = {"R2": R2, "R1": R1, "TC": TC, "P": P, "BC": BC, "S1": S1, "S2": S2}
    lo, hi = S2 - 40, R2 + 40
    Y = lambda v: y_bot - (y_bot - y_top) * (v - lo) / (hi - lo)
    d = ImageDraw.Draw(im)
    for k in show:
        v = lv[k]
        col = RED if k.startswith("R") else GREEN if k.startswith("S") else BLUE if k in ("TC", "BC") else GOLD
        if k in ("TC", "BC"):
            continue
        y = Y(v)
        aa = a * (1.0 if hl in (None, k) else 0.35)
        rbox(im, [130, y - 3, 890, y + 3], 3, col, a=aa)
        name = {"P": "PIVOT", "R1": "R1", "R2": "R2", "S1": "S1", "S2": "S2"}[k]
        pill(im, 205, y - 30, name, F(PB, 28), col, DARK if k == "P" else WHITE, aa, padx=16)
        alpha_text(im, (885, y - 30), f0(v), F(PXB, 40), col, aa, anchor="rm", stroke=2)
    if "TC" in show:
        rbox(im, [130, Y(TC), 890, Y(BC)], 6, (40, 80, 160), a=0.55 * a)
    return Y


def sc_hook(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "LEVELS LESSON · 1", F(PB, 30), CARD2, GOLD, a)
    alpha_text(im, (CX, 540), "कल के LEVELS", F(PXB, 96), WHITE, a, stroke=4)
    alpha_text(im, (CX, 650), "कैसे निकलते हैं?", F(PXB, 70), GOLD, eo(prog(lt, 0.5, 0.4)), stroke=4)
    for k, (lab, x) in enumerate((("HIGH", 250), ("LOW", 510), ("CLOSE", 770))):
        pa = eback(prog(lt, 1.2 + k * 0.25, 0.4))
        if pa > 0:
            rbox(im, [x - 115, 820, x + 115, 960], 24, CARD, GOLD, 3, clamp(pa))
            alpha_text(im, (x, 890), lab, F(PXB, 44), WHITE, clamp(pa))
    alpha_text(im, (CX, 1060), "= Pivot · R1 · S1 · CPR", F(PB, 40), MUTED, eo(prog(lt, 2.2, 0.5)))


def sc_inputs(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "STEP 1 · पिछले दिन के 3 numbers", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 510), "NIFTY 50 · Wed 12 Aug 2026", F(PB, 40), WHITE, a)
    for k, (lab, v, col) in enumerate((("HIGH", HI, RED), ("LOW", LO, GREEN), ("CLOSE", CL, BLUE))):
        pa = eback(prog(lt, 0.5 + k * 0.5, 0.45))
        if pa <= 0:
            continue
        y = 640 + k * 175
        rbox(im, [150, y - 70, 870, y + 70], 26, CARD, col, 3, clamp(pa))
        alpha_text(im, (200, y), lab, F(PXB, 46), col, clamp(pa), anchor="lm")
        alpha_text(im, (830, y), f0(v * clamp(pa) + (1 - clamp(pa)) * 24000), F(PXB, 64), WHITE, clamp(pa), anchor="rm")
    alpha_text(im, (CX, 1210), "Old example for learning · Source: NSE index data via Yahoo Finance", F(PM, 22), MUTED, a)


def sc_pivot(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "STEP 2 · PIVOT", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 560), "Pivot = (H + L + C) ÷ 3", F(PXB, 58), WHITE, a, stroke=2)
    alpha_text(im, (CX, 650), f"({f0(HI)} + {f0(LO)} + {f0(CL)}) ÷ 3", F(PB, 38), MUTED, eo(prog(lt, 0.8, 0.5)))
    p = eo(prog(lt, 1.6, 1.2))
    if p > 0:
        rbox(im, [210, 760, 810, 920], 30, CARD, GOLD, 4, p)
        alpha_text(im, (CX, 840), f"= {f0(24000 + (P - 24000) * p)}", F(PXB, 96), GOLD, p, stroke=3)
    alpha_text(im, (CX, 1010), "अगले दिन (13 Aug) का बीच का level", F(PB, 40), WHITE, eo(prog(lt, 2.6, 0.5)))


def sc_rs(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "STEP 3 · RESISTANCE & SUPPORT", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 495), "R1 = 2×Pivot − Low   ·   S1 = 2×Pivot − High", F(PB, 30), MUTED, a)
    show = ["P"] + (["R1"] if lt > 0.2 * d else []) + (["S1"] if lt > 0.55 * d else []) + (["R2", "S2"] if lt > 0.8 * d else [])
    hl = "R1" if 0.2 * d < lt <= 0.55 * d else "S1" if 0.55 * d < lt <= 0.8 * d else None
    ladder(im, a, show, hl=hl)
    if 0.2 * d < lt <= 0.55 * d:
        alpha_text(im, (CX, 1235), "🔺 बढ़ता भाव अक्सर यहाँ रुकता है".replace("🔺 ", ""), F(PB, 34), RED, 1)
    elif 0.55 * d < lt <= 0.8 * d:
        alpha_text(im, (CX, 1235), "गिरता भाव अक्सर यहाँ संभलता है", F(PB, 34), GREEN, 1)


def sc_cpr(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "STEP 4 · CPR (Central Pivot Range)", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 495), f"Top {f0(TC)} · Bottom {f0(BC)} · width {CPRW:.2f}%", F(PB, 32), WHITE, a)
    # narrow vs wide illustration
    p = eo(prog(lt, 0.8, 0.6))
    for k, (title, h, desc, col) in enumerate((("पतला CPR", 22, "अक्सर बड़ा move", GREEN), ("चौड़ा CPR", 110, "अक्सर sideways", GOLD))):
        x0 = 120 + k * 410
        rbox(im, [x0, 570, x0 + 380, 1150], 26, CARD, (40, 54, 92), 2, p)
        alpha_text(im, (x0 + 190, 615), title, F(PXB, 40), col, p)
        cy = 850
        rbox(im, [x0 + 30, cy - h / 2, x0 + 350, cy + h / 2], 6, (40, 80, 160), a=0.8 * p)
        # price path
        pts = []
        for j in range(60):
            t = j / 59
            y = cy - (240 * t if k == 0 else 70 * math.sin(t * 6.5)) + (0 if k == 0 else 0)
            pts.append((x0 + 30 + 320 * t, y))
        n = int(len(pts) * eo(prog(lt, 1.4, 1.8)))
        if n > 1:
            ImageDraw.Draw(im).line(pts[:n], fill=WHITE, width=5)
        alpha_text(im, (x0 + 190, 1100), desc, F(PB, 34), WHITE, p)
    alpha_text(im, (CX, 1210), f"12 Aug → 13 Aug: CPR {CPRW:.2f}% = पतला", F(PB, 30), MUTED, eo(prog(lt, 3.0, 0.5)))


def sc_example(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "13 AUG 2026 · क्या हुआ?", F(PB, 30), GOLD, DARK, a)
    Y = ladder(im, a, ["R1", "TC", "P", "S1"], y_top=480, y_bot=1180)
    # hourly candles drawn over the ladder, one by one
    xs = [330 + k * 80 for k in range(len(DAY13))]
    shown = int(len(DAY13) * eo(prog(lt, 0.4, d * 0.5))) + (1 if lt > 0.4 else 0)
    dr = ImageDraw.Draw(im)
    for (t, o, h, l, c), x in list(zip(DAY13, xs))[:min(shown, len(DAY13))]:
        col = GREEN if c >= o else RED
        dr.line([(x, Y(h)), (x, Y(l))], fill=col, width=5)
        y0, y1 = sorted((Y(o), Y(c)))
        dr.rounded_rectangle([x - 24, y0, x + 24, max(y1, y0 + 4)], 4, fill=col)
        alpha_text(im, (x, 1130), t, F(PM, 20), MUTED, a)
    hit = eo(prog(lt, d * 0.35, 0.5))
    if hit > 0:
        x, y = xs[1], Y(24311.4)
        ImageDraw.Draw(im).ellipse([x - 26, y - 26, x + 26, y + 26], outline=GOLD, width=6)
        rbox(im, [300, 1195, 720, 1260], 20, CARD2, GOLD, 2, hit)
        alpha_text(im, (CX, 1227), f"Low {f0(24311.4)}  ·  S1 {f0(S1)}", F(PB, 34), GOLD, hit)
    alpha_text(im, (CX, 1165), "Hourly candles · past data for learning", F(PM, 22), MUTED, a)


def sc_outro(im, lt, d):
    a = eo(prog(lt, 0, 0.5))
    im.alpha_composite(FACE_BIG, (CX - 125, 400))
    ImageDraw.Draw(im).ellipse([CX - 128, 397, CX + 128, 653], outline=GOLD, width=5)
    alpha_text(im, (CX, 730), "TheSDTrader", F(PXB, 104), GOLD, a, stroke=3)
    pill(im, CX, 830, "📍 Levels page: हर दिन, अपने आप".replace("📍 ", ""), F(PB, 32), WHITE, DARK, eo(prog(lt, 0.5, 0.4)))
    b = eo(prog(lt, 1.2, 0.5))
    rbox(im, [110, 910, 910, 1150], 26, (60, 16, 22), RED, 2, b)
    alpha_text(im, (CX, 975), "हम SEBI रजिस्टर्ड नहीं हैं।", F(PB, 44), WHITE, b)
    alpha_text(im, (CX, 1040), "यह जानकारी सिर्फ़ शैक्षणिक है, निवेश सलाह नहीं।", F(PSB, 32), WHITE, b)
    alpha_text(im, (CX, 1100), "Levels are reference points, not buy/sell calls", F(PM, 22), MUTED, b)


DISPATCH = {"hook": sc_hook, "inputs": sc_inputs, "pivot": sc_pivot, "rs": sc_rs, "cpr": sc_cpr, "example": sc_example, "outro": sc_outro}


def frame(t):
    im = BGIMG.copy().convert("RGBA")
    i = max(k for k in range(len(STARTS)) if STARTS[k] <= t + 1e-6); lt = t - STARTS[i]; d = DURS[i]
    DISPATCH[SCENES[i]["kind"]](im, lt, d)
    brand(im, i)
    subtitle(im, i, lt)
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
    ex = [s["kind"] for s in SCENES].index("example")
    c = chime(); a = int((STARTS[ex] + 0.45 * DURS[ex]) * SR); mix[a:a + len(c)] += c * 0.8
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ cover
def cover():
    im = BGIMG.copy().convert("RGBA")
    pill(im, CX + 30, 330, "LEVELS LESSON · NIFTY", F(PB, 36), GOLD, DARK)
    alpha_text(im, (CX + 30, 450), "कल के LEVELS", F(PXB, 104), WHITE, stroke=4)
    alpha_text(im, (CX + 30, 570), "कैसे निकालें?", F(PXB, 92), GOLD, stroke=4)
    ladder(im, 1.0, ["R1", "TC", "P", "S1"], y_top=700, y_bot=1130)
    fb = circle_face(260); im.alpha_composite(fb, (90, 1250))
    ImageDraw.Draw(im).ellipse([86, 1246, 354, 1514], outline=GOLD, width=6)
    alpha_text(im, (680, 1340), "3 numbers", F(PXB, 76), WHITE, stroke=3)
    alpha_text(im, (680, 1430), "High · Low · Close", F(PB, 44), MUTED)
    alpha_text(im, (CX + 30, 1600), "TheSDTrader", F(PXB, 84), GOLD, stroke=3)
    alpha_text(im, (CX + 30, 1670), "Educational · Not SEBI-registered · No buy/sell calls", F(PM, 28), MUTED)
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
