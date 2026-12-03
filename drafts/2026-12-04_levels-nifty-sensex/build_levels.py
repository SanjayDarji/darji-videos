"""TheSDTrader Reel: formula reference levels (pivot R2/R1/P/S1/S2) for Nifty 50 and Sensex, Fri 4 Dec 2026.

Inputs: 3 Dec 2026 daily High/Low/Close (NSE/BSE index data via Yahoo Finance).
Hindi voice clips voice/s1.wav ... s5.wav (Speko, Cartesia Kabir).
    python3 -I build_levels.py frame <t>   # still at time t -> frame.jpg
    python3 -I build_levels.py cover
    python3 -I build_levels.py render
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
# 3 Dec 2026 daily bars (Yahoo Finance: ^NSEI, ^BSESN), checked against 5-minute data the same evening.
DATA = {"NIFTY 50": (25820.00, 25480.75, 25648.50), "SENSEX": (84176.95, 83001.21, 83367.37)}
def piv(h, l, c):
    p = (h + l + c) / 3
    return {"R2": p + (h - l), "R1": 2 * p - l, "P": p, "S1": 2 * p - h, "S2": p - (h - l)}
LV = {k: piv(*v) for k, v in DATA.items()}

SCENES = [
    dict(kind="hook", subs=["कल, *शुक्रवार 4 दिसंबर* के लिए", "*Nifty* और *Sensex* के *reference levels*, एक नज़र में। *Save* कर लीजिए।"]),
    dict(kind="lv", name="NIFTY 50", subs=["पहले *Nifty*। *3 दिसंबर* के *High, Low, Close* पर *pivot formula*।",
                                          "ऊपर दो *resistance*: *R1, R2*। नीचे दो *support*: *S1, S2*।"]),
    dict(kind="lv", name="SENSEX", subs=["अब *Sensex*। इसी *formula* से:", "ऊपर *R1, R2*, नीचे *S1, S2*। हर level *screen* पर है।"]),
    dict(kind="how", subs=["याद रखिए: ये *buy/sell* के levels *नहीं* हैं।", "Level *टूट भी सकता है*।",
                           "Level पर price का *reaction* देखिए, हमेशा *stop loss* रखिए।"]),
    dict(kind="outro", subs=["रोज़ के levels के लिए *The SD Trader* को *follow* कीजिए।",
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
    pill(im, 838, 292, "LEVELS", F(PB, 24), GOLD, DARK, padx=18)


# ------------------------------------------------------------------ scenes
def f0(x): return f"{int(x + 0.5):,}"
COL = {"R2": RED, "R1": RED, "P": GOLD, "S1": GREEN, "S2": GREEN}


def ladder(im, name, a, show, y_top=600, y_bot=1180, hl=None):
    lv = LV[name]; lo, hi = lv["S2"], lv["R2"]; pad = (hi - lo) * 0.08; lo -= pad; hi += pad
    Y = lambda v: y_bot - (y_bot - y_top) * (v - lo) / (hi - lo)
    for k in show:
        v = lv[k]; col = COL[k]; y = Y(v)
        aa = a * (1.0 if hl in (None, k) else 0.4)
        rbox(im, [130, y - 3, 890, y + 3], 3, col, a=aa)
        pill(im, 205, y - 32, "PIVOT" if k == "P" else k, F(PB, 28), col, DARK if k == "P" else WHITE, aa, padx=16)
        kind = "" if k == "P" else ("Resistance" if k[0] == "R" else "Support")
        alpha_text(im, (330, y - 32), kind, F(PM, 26), col, aa, anchor="lm")
        alpha_text(im, (885, y - 32), f0(v), F(PXB, 50), WHITE, aa, anchor="rm", stroke=2, sfill=(0, 0, 0))
    return Y


def sc_hook(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "FRI · 4 DEC 2026", F(PB, 32), CARD2, GOLD, a)
    alpha_text(im, (CX, 550), "कल के LEVELS", F(PXB, 104), WHITE, a, stroke=4)
    alpha_text(im, (CX, 670), "NIFTY · SENSEX", F(PXB, 74), GOLD, eo(prog(lt, 0.5, 0.4)), stroke=4)
    for k, (lab, sub, col, x) in enumerate((("2", "Resistance", RED, 300), ("2", "Support", GREEN, 720))):
        pa = clamp(eback(prog(lt, 1.1 + k * 0.3, 0.45)))
        if pa <= 0: continue
        rbox(im, [x - 175, 800, x + 175, 1010], 28, CARD, col, 3, pa)
        alpha_text(im, (x, 870), lab, F(PXB, 90), col, pa)
        alpha_text(im, (x, 960), sub, F(PB, 38), WHITE, pa)
    alpha_text(im, (CX, 1090), "हर index के लिए", F(PB, 38), MUTED, eo(prog(lt, 1.9, 0.4)))
    alpha_text(im, (CX, 1170), "Formula reference levels · not buy/sell calls", F(PM, 28), MUTED, eo(prog(lt, 2.2, 0.4)))


def sc_lv(im, lt, d, name):
    a = eo(prog(lt, 0, 0.4)); h, l, c = DATA[name]
    pill(im, CX, 430, f"{name} · 4 DEC REFERENCE LEVELS", F(PB, 30), GOLD, DARK, a)
    alpha_text(im, (CX, 505), f"3 Dec:  H {f0(h)}  ·  L {f0(l)}  ·  C {f0(c)}", F(PB, 34), WHITE, a)
    seq = ["P", "R1", "R2", "S1", "S2"]; step = 0.6 * d / len(seq)
    show = [k for j, k in enumerate(seq) if lt >= 0.15 * d + j * step]
    cur = show[-1] if show and lt < 0.15 * d + len(seq) * step + 0.4 else None
    ladder(im, name, a, show, hl=cur)
    alpha_text(im, (CX, 1235), "Pivot formula · Source: NSE/BSE index data via Yahoo Finance", F(PM, 22), MUTED, a)


def sc_how(im, lt, d):
    a = eo(prog(lt, 0, 0.4))
    pill(im, CX, 430, "कैसे पढ़ें? · HOW TO READ", F(PB, 30), GOLD, DARK, a)
    items = (("✕", "Buy / Sell call नहीं", "ये सिर्फ़ formula से बने reference points हैं", RED),
             ("!", "Level टूट सकता है", "कोई level हमेशा नहीं टिकता", GOLD),
             ("✓", "Reaction देखें + Stop loss", "level पर price क्या करता है, वो देखें", GREEN))
    for k, (ic, t1, t2, col) in enumerate(items):
        pa = clamp(eback(prog(lt, 0.3 + k * d * 0.25, 0.45)))
        if pa <= 0: continue
        y = 610 + k * 210
        rbox(im, [120, y - 85, 900, y + 85], 28, CARD, col, 3, pa)
        ImageDraw.Draw(im).ellipse([150, y - 45, 240, y + 45], fill=col)
        alpha_text(im, (195, y + 2), ic, F(FD + "DejaVuSans-Bold.ttf" if os.path.exists(FD + "DejaVuSans-Bold.ttf") else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 50), DARK, pa)
        alpha_text(im, (270, y - 22), t1, F(PXB, 42), WHITE, pa, anchor="lm")
        alpha_text(im, (270, y + 32), t2, F(PM, 26), MUTED, pa, anchor="lm")


def sc_outro(im, lt, d):
    a = eo(prog(lt, 0, 0.5))
    im.alpha_composite(FACE_BIG, (CX - 125, 400))
    ImageDraw.Draw(im).ellipse([CX - 128, 397, CX + 128, 653], outline=GOLD, width=5)
    alpha_text(im, (CX, 730), "TheSDTrader", F(PXB, 104), GOLD, a, stroke=3)
    pill(im, CX, 830, "Follow · रोज़ के reference levels", F(PB, 32), WHITE, DARK, eo(prog(lt, 0.5, 0.4)))
    b = eo(prog(lt, 1.2, 0.5))
    rbox(im, [110, 910, 910, 1150], 26, (60, 16, 22), RED, 2, b)
    alpha_text(im, (CX, 975), "हम SEBI रजिस्टर्ड नहीं हैं।", F(PB, 44), WHITE, b)
    alpha_text(im, (CX, 1040), "यह जानकारी सिर्फ़ शैक्षणिक है, निवेश सलाह नहीं।", F(PSB, 32), WHITE, b)
    alpha_text(im, (CX, 1100), "Levels are reference points, not buy/sell calls", F(PM, 22), MUTED, b)


DISPATCH = {"hook": sc_hook, "lv": None, "how": sc_how, "outro": sc_outro}


def frame(t):
    im = BGIMG.copy().convert("RGBA")
    i = max(k for k in range(len(STARTS)) if STARTS[k] <= t + 1e-6); lt = t - STARTS[i]; d = DURS[i]
    sc = SCENES[i]
    if sc["kind"] == "lv": sc_lv(im, lt, d, sc["name"])
    else: DISPATCH[sc["kind"]](im, lt, d)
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
    ex = [s["kind"] for s in SCENES].index("how")
    c = chime(); a = int((STARTS[ex] + 0.45 * DURS[ex]) * SR); mix[a:a + len(c)] += c * 0.8
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ cover
def cover():
    im = BGIMG.copy().convert("RGBA")
    pill(im, CX + 30, 320, "FRI · 4 DEC 2026", F(PB, 38), GOLD, DARK)
    alpha_text(im, (CX + 30, 440), "कल के LEVELS", F(PXB, 110), WHITE, stroke=4)
    alpha_text(im, (CX + 30, 555), "NIFTY · SENSEX", F(PXB, 80), GOLD, stroke=4)
    for j, name in enumerate(("NIFTY 50", "SENSEX")):
        x0 = 120 + j * 430; lv = LV[name]
        rbox(im, [x0, 650, x0 + 400, 1180], 28, CARD, (40, 54, 92), 2)
        alpha_text(im, (x0 + 200, 700), name, F(PXB, 40), WHITE)
        for k, key in enumerate(("R2", "R1", "S1", "S2")):
            y = 790 + k * 105 + (30 if k >= 2 else 0)
            pill(im, x0 + 70, y, key, F(PB, 28), COL[key], WHITE, padx=14)
            alpha_text(im, (x0 + 375, y), f0(lv[key]), F(PXB, 46), WHITE, anchor="rm")
    fb = circle_face(230); im.alpha_composite(fb, (110, 1250))
    ImageDraw.Draw(im).ellipse([106, 1246, 344, 1484], outline=GOLD, width=6)
    alpha_text(im, (660, 1320), "Save करें", F(PXB, 70), WHITE, stroke=3)
    alpha_text(im, (660, 1405), "Reference only · not advice", F(PB, 34), MUTED)
    alpha_text(im, (CX + 30, 1580), "TheSDTrader", F(PXB, 84), GOLD, stroke=3)
    alpha_text(im, (CX + 30, 1650), "Educational · Not SEBI-registered · No buy/sell calls", F(PM, 28), MUTED)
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
