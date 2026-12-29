"""Neon kinetic Reel renderer (Series 2 v2 look).

Dark neon background, word-synced karaoke captions, hand-animated
scenes (calendar, coin drop, odometer, bar race, notifications, poll,
outro). Usage, from a draft folder that holds spec.json and voice/:
    python3 -I ../../tools/neon_reel.py . frame <t>   # still at time t
    python3 -I ../../tools/neon_reel.py . cover
    python3 -I ../../tools/neon_reel.py . render
"""
import json, math, os, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPB = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
POPM = "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf"
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
BG = (7, 9, 20); GOLD = (255, 196, 64); GREEN = (40, 220, 140); RED = (255, 72, 84)
WHITE = (246, 246, 250); MUTED = (150, 156, 178); CARD = (18, 22, 44); CARD2 = (28, 34, 64)
PURE = (255, 255, 255); INK = (20, 22, 34); PAGE = (250, 250, 252); RINGS = (60, 64, 80); LINE = (80, 95, 160)
GZONE = (16, 90, 60); GZTXT = (190, 255, 220); YZONE = (70, 52, 10); OKBG = (12, 60, 40); BADBG = (80, 20, 26)
STAMPBG = (70, 14, 20); PHONE = (14, 16, 30); NCARD = (36, 40, 66); TRACK = (255, 255, 255, 60); GRID = (70, 90, 180)
PEND = (170, 172, 190); STROKE = (0, 0, 0); PILLTXT = (12, 12, 20); ONCOL = (10, 10, 16); ACC = (90, 110, 255); GLOWK = 1.0; THEME = "neon"
IVORY = dict(BG=(254, 250, 243), GOLD=(190, 138, 46), GREEN=(13, 159, 110), RED=(214, 60, 60), WHITE=(18, 30, 74),
             MUTED=(112, 102, 84), CARD=(255, 255, 255), CARD2=(244, 236, 220), PAGE=(255, 255, 255), RINGS=(18, 30, 74),
             LINE=(214, 196, 160), GZONE=(206, 240, 222), GZTXT=(10, 110, 76), YZONE=(250, 232, 190), OKBG=(220, 244, 232),
             BADBG=(252, 224, 224), STAMPBG=(255, 236, 236), PHONE=(250, 246, 238), NCARD=(255, 255, 255), TRACK=(18, 30, 74, 40),
             GRID=(18, 30, 74), PEND=(150, 140, 120), STROKE=(255, 255, 255), ACC=(255, 214, 140), GLOWK=0.45, THEME="ivory", PILLTXT=(255, 255, 255), ONCOL=(255, 255, 255))


def apply_theme(name):
    if name == "ivory": globals().update(IVORY)
_FC = {}


def F(path, size):
    k = (path, size)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    return _FC[k]


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - pow(2, -10 * x) if x < 1 else 1.0
def eback(x, s=1.9):
    x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def prog(t, a, d): return clamp((t - a) / d)


def text_w(d, s, f): b = d.textbbox((0, 0), s, font=f); return b[2] - b[0], b[3] - b[1], b


def ctext(img, xy, s, f, fill, anchor="mm", stroke=0, sfill=(0, 0, 0), alpha=255):
    if alpha <= 0: return
    if alpha >= 255:
        ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, s, font=f, fill=fill + (alpha,), anchor=anchor, stroke_width=stroke, stroke_fill=sfill + (alpha,))
    img.alpha_composite(lay)


def glow_text(img, xy, s, f, fill, glow=GOLD, rad=22, scale=1.0, alpha=255, anchor="mm"):
    """Big text with neon glow, optional scale."""
    tmp = Image.new("RGBA", (1, 1)); d = ImageDraw.Draw(tmp)
    tw, th, b = text_w(d, s, f)
    pad = rad * 3
    L = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(L).text((pad - b[0], pad - b[1]), s, font=f, fill=glow + (255,))
    G = L.filter(ImageFilter.GaussianBlur(rad))
    if GLOWK != 1.0: G.putalpha(G.getchannel("A").point(lambda a: int(a * GLOWK)))
    ImageDraw.Draw(G).text((pad - b[0], pad - b[1]), s, font=f, fill=fill + (255,))
    if scale != 1.0:
        G = G.resize((max(1, int(G.width * scale)), max(1, int(G.height * scale))), Image.BICUBIC)
    if alpha < 255:
        G.putalpha(G.getchannel("A").point(lambda a: a * alpha // 255))
    x, y = xy
    img.alpha_composite(G, (int(x - G.width / 2), int(y - G.height / 2)))


def rrect(img, box, r, fill, outline=None, width=0, alpha=255):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle(box, r, fill=(fill + (alpha,)) if fill else None,
                        outline=(outline + (alpha,)) if outline else None, width=width)
    img.alpha_composite(lay)


# ---------------------------------------------------------------- spec + audio
class Spec:
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        self.s = json.load(open(os.path.join(self.dir, "spec.json"), encoding="utf-8"))
        apply_theme(self.s.get("theme", "neon"))
        self.gap = self.s.get("gap", 0.35)
        self.scenes = self.s["scenes"]
        t = 0.0; self.starts = []
        for i, sc in enumerate(self.scenes):
            w = wave.open(os.path.join(self.dir, "voice", f"s{i+1}.wav"))
            dur = w.getnframes() / w.getframerate()
            sc["_vd"] = dur; sc["_dur"] = dur + self.gap + sc.get("tail", 0.0)
            self.starts.append(t); t += sc["_dur"]
        self.total = t
        # voice amplitude envelope (for host ring)
        self.env = np.zeros(int(self.total * FPS) + 2)
        for i, sc in enumerate(self.scenes):
            w = wave.open(os.path.join(self.dir, "voice", f"s{i+1}.wav")); sr = w.getframerate()
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
            if w.getnchannels() == 2: a = a[::2]
            hop = sr // FPS
            for k in range(len(a) // hop):
                fi = int(self.starts[i] * FPS) + k
                if fi < len(self.env): self.env[fi] = np.sqrt(np.mean(a[k * hop:(k + 1) * hop] ** 2))
        m = self.env.max() or 1; self.env = np.clip(self.env / m, 0, 1)

    def at(self, t):
        for i in range(len(self.scenes) - 1, -1, -1):
            if t >= self.starts[i]: return i, t - self.starts[i]
        return 0, t

    def wt(self, sc, k):
        """start time (s) of word k in scene sc."""
        ws = sc["words"]; k = max(0, min(k, len(ws) - 1)); return ws[k][1]


# ---------------------------------------------------------------- background
_BGC = {}


def background(t, accent=(40, 60, 160)):
    if THEME == "ivory": return background_ivory(t)
    key = "base"
    if key not in _BGC:
        y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
        base = np.zeros((H, W, 3), np.float32)
        for c in range(3): base[..., c] = BG[c] + 10 * (1 - y) * (c == 2)
        vig = 1 - 0.55 * (((x - 0.5) ** 2 + (y - 0.45) ** 2) * 2.2)
        _BGC[key] = (base, np.clip(vig, 0.35, 1)[..., None])
        rs = np.random.RandomState(3)
        _BGC["grain"] = [rs.normal(0, 6, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(4)]
    base, vig = _BGC[key]
    sw, sh = W // 6, H // 6
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    g = np.zeros((sh, sw, 3), np.float32)
    for cx, cy, r, col, sp in ((0.25, 0.25, 0.45, accent, 0.13), (0.8, 0.7, 0.5, (120, 80, 20), 0.09), (0.6, 0.15, 0.3, (20, 110, 120), 0.17)):
        px = (cx + 0.12 * math.sin(t * sp * 6.28)) * sw; py = (cy + 0.08 * math.cos(t * sp * 5.1)) * sh
        d = ((xx - px) ** 2 + (yy - py) ** 2) / (r * sw) ** 2
        g += np.exp(-d)[..., None] * np.array(col, np.float32) * 0.55
    g = np.array(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
    gr = _BGC["grain"][int(t * FPS) % 4]
    gr = np.repeat(np.repeat(gr, 2, 0), 2, 1)
    out = (base + g) * vig + gr
    # faint perspective grid floor
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    hz = 1240; off = (t * 40) % 60
    for k in range(14):
        yk = hz + (k * 60 + off) ** 1.25 * 0.55
        if yk < H: d.line([(0, yk), (W, yk)], fill=GRID + (26,), width=2)
    for k in range(-8, 9):
        d.line([(W / 2 + k * 40, hz), (W / 2 + k * 260, H)], fill=GRID + (22,), width=2)
    img.alpha_composite(lay)
    return img


def background_ivory(t):
    if "ivb" not in _BGC:
        y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
        base = np.zeros((H, W, 3), np.float32)
        for c, (a0, d0) in enumerate(zip(BG, (-10, -18, -31))): base[..., c] = a0 + d0 * y
        _BGC["ivb"] = base
        rs = np.random.RandomState(3)
        _BGC["ivg"] = [rs.normal(0, 3, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(4)]
    base = _BGC["ivb"]
    sw, sh = W // 6, H // 6
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    acc = np.zeros((sh, sw, 1), np.float32); colsum = np.zeros((sh, sw, 3), np.float32)
    for cx, cy, r, col, sp_, k in ((0.8, 0.18, 0.45, (255, 214, 140), 0.11, 0.55), (0.15, 0.75, 0.5, (240, 200, 150), 0.08, 0.35), (0.5, 0.45, 0.35, (255, 236, 200), 0.15, 0.3)):
        px = (cx + 0.1 * math.sin(t * sp_ * 6.28)) * sw; py = (cy + 0.07 * math.cos(t * sp_ * 5.1)) * sh
        a = np.exp(-((xx - px) ** 2 + (yy - py) ** 2) / (r * sw) ** 2)[..., None] * k
        acc += a; colsum += a * np.array(col, np.float32)
    g = np.concatenate([colsum, acc * 255], 2)
    g = np.array(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGBA").resize((W, H), Image.BILINEAR), np.float32)
    al = g[..., 3:4] / 255; colr = g[..., :3] / np.maximum(al, 1e-3)
    gr = np.repeat(np.repeat(_BGC["ivg"][int(t * FPS) % 4], 2, 0), 2, 1)
    out = base * (1 - al) + np.clip(colr, 0, 255) * al + gr
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    hz = 1240; off = (t * 40) % 60
    for k in range(14):
        yk = hz + (k * 60 + off) ** 1.25 * 0.55
        if yk < H: d.line([(0, yk), (W, yk)], fill=GRID + (18,), width=2)
    for k in range(-8, 9):
        d.line([(W / 2 + k * 40, hz), (W / 2 + k * 260, H)], fill=GRID + (15,), width=2)
    img.alpha_composite(lay)
    return img


# ---------------------------------------------------------------- chrome
_FACE = {}


def face_circle(sp, size):
    if size not in _FACE:
        im = Image.open(os.path.join(ROOT, sp.s.get("face", "assets/face_original.png"))).convert("RGBA")
        s = min(im.size); im = im.crop(((im.width - s) // 2, 0, (im.width - s) // 2 + s, s)).resize((size, size), Image.LANCZOS)
        m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).ellipse([0, 0, size - 1, size - 1], fill=255)
        im.putalpha(m); _FACE[size] = im
    return _FACE[size]


def chrome(img, sp, t, si):
    d = ImageDraw.Draw(img)
    n = len(sp.scenes); x0, x1, y = 60, W - 60, 64; gw = (x1 - x0 - (n - 1) * 8) / n
    for k in range(n):
        a = x0 + k * (gw + 8)
        d.rounded_rectangle([a, y, a + gw, y + 7], 4, fill=TRACK)
        f = 1.0 if k < si else (prog(t, sp.starts[k], sp.scenes[k]["_dur"]) if k == si else 0)
        if f > 0: d.rounded_rectangle([a, y, a + gw * f, y + 7], 4, fill=GOLD + (255,))
    env = sp.env[min(len(sp.env) - 1, int(t * FPS))]
    cx, cy, r = 112, 150, 48
    rr = r + 6 + env * 9
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([cx - rr - 6, cy - rr - 6, cx + rr + 6, cy + rr + 6], fill=GOLD + (int(70 + 120 * env),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
    d.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill=GOLD)
    img.alpha_composite(face_circle(sp, 2 * r), (cx - r, cy - r))
    ctext(img, (182, 132), sp.s["brand"], F(POPB, 38), WHITE, "lm")
    ctext(img, (182, 176), sp.s["day_tag"], F(POPB, 24), GOLD, "lm")
    rrect(img, (W - 300, 128, W - 60, 172), 22, None, outline=MUTED, width=2, alpha=150)
    ctext(img, (W - 180, 150), "EDUCATIONAL · NOT ADVICE", F(POPB, 17), MUTED, "mm")


def captions(img, sp, sc, lt):
    ws = [w for w in sc["words"] if w[0]]
    if not ws: return
    # group into chunks of <=4 words, break after punctuation
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= 4 or w[0][-1] in "।?!,.:" : chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ci = None
    for k, c in enumerate(chunks):
        end = chunks[k + 1][0][1] if k + 1 < len(chunks) else c[-1][2] + 0.6
        if c[0][1] - 0.05 <= lt < end: ci = k
    if ci is None: return
    c = chunks[ci]
    f = F(POPB, 66); d = ImageDraw.Draw(img)
    sizes = [text_w(d, w[0], f)[0] for w in c]; sp_w = 22
    tot = sum(sizes) + sp_w * (len(c) - 1); x = (W - tot) / 2; y = 1430
    pin = eo(prog(lt, c[0][1] - 0.05, 0.18))
    hl = set(sc.get("hl", []))
    for w, wd in zip(c, sizes):
        active = w[1] <= lt < max(w[2], w[1] + 0.12) + 0.05
        done = lt >= w[1]
        col = WHITE if done else PEND
        if active:
            pad = 14
            rrect(img, (x - pad, y - 52, x + wd + pad, y + 50), 16, GOLD if w[0].strip("।?!,.:") not in hl else RED)
            ctext(img, (x, y), w[0], f, PILLTXT, "lm")
        else:
            gold = w[0].strip("।?!,.:") in hl and done
            ctext(img, (x, y + (1 - pin) * 30), w[0], f, GOLD if gold else col, "lm", stroke=5, sfill=STROKE)
        x += wd + sp_w


# ---------------------------------------------------------------- scenes
def sc_hook(img, sp, sc, lt):
    d = ImageDraw.Draw(img)
    t5 = sp.wt(sc, 3); tgone = sp.wt(sc, 14)
    ctext(img, (W / 2, 330), sc["kick"], F(POPB, 52), WHITE, stroke=0)
    # calendar page
    cx, cy = W / 2, 760
    slam = eback(prog(lt, t5 - 0.05, 0.35)) if lt >= t5 - 0.05 else 0
    sc_ = 1.0 + 0.10 * math.sin(lt * 3) * 0.2 + (0.25 * (1 - slam) if 0 < slam < 1 else 0)
    shake = (math.sin(lt * 90) * 10 * (1 - prog(lt, t5, 0.4))) if lt >= t5 else 0
    w2, h2 = 300 * sc_, 330 * sc_
    rrect(img, (cx - w2 + shake, cy - h2, cx + w2 + shake, cy + h2), 40, PAGE, outline=LINE, width=4)
    rrect(img, (cx - w2 + shake, cy - h2, cx + w2 + shake, cy - h2 + 130 * sc_), 40, RED)
    d.rectangle([cx - w2 + shake, cy - h2 + 90 * sc_, cx + w2 + shake, cy - h2 + 130 * sc_], fill=RED)
    for k in (-1, 1):
        d.ellipse([cx + k * 150 * sc_ - 18 + shake, cy - h2 - 30, cx + k * 150 * sc_ + 18 + shake, cy - h2 + 30], fill=RINGS)
    ctext(img, (cx + shake, cy - h2 + 66 * sc_), "हर महीने की", F(POPB, int(46 * sc_)), PURE)
    ctext(img, (cx + shake, cy + 60 * sc_), "5", F(ANTON, int(420 * sc_)), INK)
    # stamp
    if lt >= tgone:
        p = prog(lt, tgone, 0.25); s = 1.6 - 0.6 * eback(p)
        st = Image.new("RGBA", (760, 200), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([8, 8, 752, 192], 26, outline=RED + (255,), width=12)
        sd.text((380, 100), sc["stamp"], font=F(ANTON, 110), fill=RED + (255,), anchor="mm")
        st = st.rotate(-12, expand=True, resample=Image.BICUBIC).resize((int(st.width * s), int(st.height * s)))
        st.putalpha(st.getchannel("A").point(lambda a: int(a * clamp(p * 3))))
        img.alpha_composite(st, (int(cx - st.width / 2), int(cy + 120 - st.height / 2)))


def sc_calendar(img, sp, sc, lt):
    d = ImageDraw.Draw(img)
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    x0, y0, cw, ch = 110, 420, 124, 112
    rrect(img, (x0 - 30, y0 - 30, x0 + 7 * cw + 10, y0 + 5 * ch + 20), 36, CARD, outline=LINE, width=2)
    t5 = sp.wt(sc, 8); tsweep = sp.wt(sc, 11); tlow = sp.wt(sc, 17)
    for day in range(1, 32):
        r, c = divmod(day - 1, 7); x = x0 + c * cw; y = y0 + r * ch
        p = eback(prog(lt, 0.15 + day * 0.025, 0.3))
        if p <= 0: continue
        col = CARD2; tc = WHITE
        if day <= 5 and lt >= t5 - 0.2: col = GZONE; tc = GZTXT
        if day >= 5 and lt >= tsweep + (day - 5) * 0.04:
            col = YZONE if day > 5 else col
        s = 0.6 + 0.4 * p; bw, bh = (cw - 14) * s, (ch - 14) * s
        bx, by = x + (cw - 14) / 2, y + (ch - 14) / 2
        d.rounded_rectangle([bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2], 18, fill=col)
        ctext(img, (bx, by), str(day), F(POPB, 40), tc)
        if day == 5 and lt >= t5:
            q = eback(prog(lt, t5, 0.3)); rr = 70 * q
            d.ellipse([bx - rr, by - rr, bx + rr, by + rr], outline=GOLD, width=8)
    if lt >= t5:
        a = eo(prog(lt, t5 + 0.2, 0.3))
        rrect(img, (110, 1040, 520, 1110), 34, GZONE, alpha=int(255 * a))
        ctext(img, (315, 1075), "DEPOSIT: 1 से 5", F(POPB, 36), GZTXT, alpha=int(255 * a))
    if lt >= tsweep:
        a = eo(prog(lt, tsweep + 0.5, 0.3))
        rrect(img, (550, 1040, 980, 1110), 34, YZONE, alpha=int(255 * a))
        ctext(img, (765, 1075), "INTEREST: 5 से END", F(POPB, 34), GOLD, alpha=int(255 * a))
    if lt >= tlow:
        a = eo(prog(lt, tlow, 0.3))
        glow_text(img, (W / 2, 1200), "LOWEST BALANCE पर interest", F(POPB, 46), WHITE, GOLD, 14, alpha=int(255 * a))


def coin(img, x, y, r, col=GOLD):
    if r < 8: return
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 105, 20)); d.ellipse([x - r + 6, y - r + 4, x + r - 6, y + r - 8], fill=col)
    ctext(img, (x, y - 2), "₹", F(POPB, int(r * 1.1)), (110, 70, 0))


def sc_coins(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    d = ImageDraw.Draw(img)
    x0, x1, yl = 110, 970, 900
    d.rounded_rectangle([x0, yl - 6, x1, yl + 6], 6, fill=LINE)
    for day in (1, 5, 10, 15, 20, 25, 31):
        x = x0 + (day - 1) / 30 * (x1 - x0)
        d.line([(x, yl - 20), (x, yl + 20)], fill=LINE, width=3)
        ctext(img, (x, yl + 52), str(day), F(POPB, 30), MUTED)
    x5 = x0 + 4 / 30 * (x1 - x0)
    for yy in range(500, 880, 28): d.line([(x5, yy), (x5, yy + 14)], fill=GOLD, width=4)
    ctext(img, (x5, 470), "CUT-OFF: 5", F(POPB, 30), GOLD)
    for k, (day, ta, tl, ok, label) in enumerate(((4, sp.wt(sc, 0), sp.wt(sc, 8), True, sc["ok"]), (6, sp.wt(sc, 9), sp.wt(sc, 16), False, sc["bad"]))):
        if lt < ta - 0.05: continue
        x = x0 + (day - 1) / 30 * (x1 - x0) + (k * 2 - 1) * 10
        p = prog(lt, ta - 0.05, 0.55)
        yb = 560 + (yl - 46 - 560) * (p ** 2 if p < 1 else 1)
        if p >= 1: yb -= abs(math.sin((lt - ta - 0.5) * 9)) * 30 * math.exp(-(lt - ta - 0.5) * 5)
        coin(img, x, yb, 42)
        if lt >= tl - 0.3:
            a = eo(prog(lt, tl - 0.3, 0.3)); col = GREEN if ok else RED
            bx = 260 if ok else 820; by = 1080 + (0 if ok else 110)
            rrect(img, (bx - 250, by - 44, bx + 250, by + 44), 44, OKBG if ok else BADBG, outline=col, width=3, alpha=int(255 * a))
            ctext(img, (bx, by), label, F(POPB, 34), col, alpha=int(255 * a))


def sc_counter(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    chips = sc["chips"]
    for k, (txt, wk) in enumerate(chips):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.35)); x = 210 + k * 330; y = 560
        rrect(img, (x - 118 * p, y - 70 * p, x + 118 * p, y + 70 * p), 30, CARD2, outline=LINE, width=3)
        if p > 0.5: ctext(img, (x, y), txt, F(POPB, 50), WHITE)
        if k < len(chips) - 1 and p > 0.8: ctext(img, (x + 165, y), sc["ops"][k], F(POPB, 54), GOLD)
    tc = sp.wt(sc, sc["count_word"])
    if lt >= tc - 0.4:
        p = prog(lt, tc - 0.4, 1.0); val = int(sc["value"] * eo(p))
        glow_text(img, (W / 2, 860), f"₹{val:,}", F(ANTON, 300), GOLD, GOLD, 26, scale=1.0 + 0.08 * (1 - eo(prog(lt, tc + 0.6, 0.3))) if p >= 1 else 1.0)
        ctext(img, (W / 2, 1080), sc["sub"], F(POPB, 40), MUTED)


def sc_race(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    d = ImageDraw.Draw(img)
    vmax = max(r[1] for r in sc["rows"])
    for k, (label, val, col) in enumerate(sc["rows"]):
        y = 560 + k * 230; p = eo(prog(lt, 0.3 + k * 0.15, 2.2))
        ctext(img, (110, y - 70), label, F(POPB, 38), WHITE, "lm")
        d.rounded_rectangle([110, y - 30, 970, y + 40], 35, fill=CARD2)
        x = 110 + (860 * val / vmax) * p
        if x > 150:
            c = tuple(col)
            d.rounded_rectangle([110, y - 30, x, y + 40], 35, fill=c)
        ctext(img, (970, y - 70), f"₹{val * p:,.0f}", F(POPB, 40), tuple(col), "rm")
    tg = sp.wt(sc, sc["gap_word"])
    if lt >= tg - 0.2:
        p = prog(lt, tg - 0.2, 0.3); s = 1.5 - 0.5 * eback(p)
        st = Image.new("RGBA", (700, 190), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, 694, 184], 30, fill=STAMPBG + (235,), outline=RED + (255,), width=8)
        sd.text((350, 95), sc["gap"], font=F(ANTON, 110), fill=RED + (255,), anchor="mm")
        st = st.rotate(-6, expand=True, resample=Image.BICUBIC).resize((int(st.width * s), int(st.height * s)))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(1090 - st.height / 2)))
    ctext(img, (W / 2, 1260), sc["foot"], F(POPM, 26), MUTED)


def sc_notif(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    rrect(img, (170, 410, 910, 1280), 70, PHONE, outline=LINE, width=6)
    rrect(img, (440, 430, 640, 470), 20, (0, 0, 0))
    for k, (head, body, col, wk) in enumerate(sc["items"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.15: continue
        p = eback(prog(lt, ta - 0.15, 0.4)); y = 540 + k * 230 - (1 - p) * 120
        a = int(255 * clamp(p * 2))
        rrect(img, (200, y, 880, y + 200), 36, NCARD, outline=LINE, width=2, alpha=a)
        rrect(img, (230, y + 30, 300, y + 100), 18, tuple(col), alpha=a)
        dd = ImageDraw.Draw(img)
        if k != 1: dd.line([(247, y + 66), (262, y + 82), (286, y + 50)], fill=ONCOL, width=9)
        else: dd.line([(248, y + 48), (282, y + 82)], fill=ONCOL, width=9); dd.line([(282, y + 48), (248, y + 82)], fill=ONCOL, width=9)
        ctext(img, (325, y + 52), head, F(POPB, 30), MUTED, "lm", alpha=a)
        ctext(img, (230, y + 145), body, F(POPB, 38), WHITE, "lm", alpha=a)


def sc_poll(img, sp, sc, lt):
    glow_text(img, (W / 2, 350), sc["head"], F(ANTON, 110), WHITE, GOLD, 16)
    ctext(img, (W / 2, 480), sc["q"], F(POPB, 46), WHITE)
    for k, (L, txt, wk) in enumerate(sc["opts"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.4)); y = 640 + k * 190; x = (1 - p) * -900
        cols = (GREEN, RED, (42, 120, 214) if THEME == "ivory" else (120, 140, 255))
        rrect(img, (110 + x, y, 970 + x, y + 150), 40, CARD2, outline=cols[k], width=4)
        rrect(img, (140 + x, y + 25, 240 + x, y + 125), 26, cols[k])
        ctext(img, (190 + x, y + 75), L, F(ANTON, 70), ONCOL)
        ctext(img, (280 + x, y + 75), txt, F(POPB, 46), WHITE, "lm")
    tc = sp.wt(sc, sc["ask_word"])
    if lt >= tc:
        a = eo(prog(lt, tc, 0.3)); bob = math.sin(lt * 8) * 8
        ctext(img, (W / 2, 1250 + bob), sc["ask"], F(POPB, 44), GOLD, alpha=int(255 * a))


def sc_outro(img, sp, sc, lt):
    r = 170; cx, cy = W / 2, 620
    ang = lt * 90
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.arc([cx - r - 30, cy - r - 30, cx + r + 30, cy + r + 30], ang, ang + 250, fill=GOLD + (255,), width=10)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3))); img.alpha_composite(lay)
    img.alpha_composite(face_circle(sp, 2 * r), (int(cx - r), int(cy - r)))
    glow_text(img, (W / 2, 900), sp.s["brand"], F(POPB, 84), WHITE, GOLD, 14)
    for k, (lab, wk) in enumerate(sc["cta"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.35)); x = 230 + k * 310; y = 1050
        bw, bh = 130 * p, 46 * p
        fill = GOLD if k == 2 else CARD2
        rrect(img, (x - bw, y - bh, x + bw, y + bh), 40, fill, outline=GOLD, width=3)
        if p > 0.5: ctext(img, (x, y), lab, F(POPB, 38), PILLTXT if k == 2 else WHITE)
    tn = sp.wt(sc, sc["notice_word"])
    if lt >= tn - 0.2:
        a = int(255 * eo(prog(lt, tn - 0.2, 0.3)))
        rrect(img, (120, 1150, 960, 1290), 30, CARD, outline=LINE, width=2, alpha=a)
        ctext(img, (W / 2, 1195), sc["notice_hi"], F(POPB, 38), WHITE, alpha=a)
        ctext(img, (W / 2, 1250), sc["notice_en"], F(POPM, 26), MUTED, alpha=a)



def person(img, x, y, s, col, glow=False):
    if s <= 0.05: return
    d = ImageDraw.Draw(img)
    if glow:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([x - 70 * s, y - 80 * s, x + 70 * s, y + 110 * s], fill=GOLD + (120,))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(18)))
    d.ellipse([x - 26 * s, y - 70 * s, x + 26 * s, y - 18 * s], fill=col)
    d.rounded_rectangle([x - 42 * s, y - 8 * s, x + 42 * s, y + 92 * s], int(30 * s), fill=col)


def sc_people(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["kick"], F(POPB, 46), MUTED)
    tred = sp.wt(sc, sc["red_word"]); trule = sp.wt(sc, sc["rule_word"])
    for k in range(10):
        r, c = divmod(k, 5); x = 170 + c * 185; y = 520 + r * 250
        p = eback(prog(lt, 0.05 + k * 0.05, 0.3))
        if p <= 0: continue
        col = MUTED
        if k < 9 and lt >= tred + k * 0.07: col = RED
        if k == 9 and lt >= tred: col = GOLD
        sh = math.sin(lt * 70) * 6 * (1 - prog(lt, tred + k * 0.07, 0.25)) if (k < 9 and lt >= tred + k * 0.07) else 0
        pulse = 1 + (0.12 * math.sin((lt - trule) * 10) * math.exp(-(lt - trule) * 2) if (k == 9 and lt >= trule) else 0)
        person(img, x + sh, y, 1.15 * p * pulse, col, glow=(k == 9 and lt >= tred))
    if lt >= tred + 0.4:
        a = eo(prog(lt, tred + 0.4, 0.3))
        glow_text(img, (W / 2, 1110), "9 / 10", F(ANTON, 170), RED, RED, 18, alpha=int(255 * a))
        ctext(img, (W / 2, 1230), sc["sub"], F(POPB, 38), WHITE, alpha=int(255 * a))
    if lt >= trule:
        p = prog(lt, trule, 0.3); s_ = 1.4 - 0.4 * eback(p)
        st = Image.new("RGBA", (620, 150), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, 614, 144], 28, fill=GOLD + (255,))
        sd.text((310, 75), sc["stamp"], font=F(ANTON, 90), fill=PILLTXT + (255,), anchor="mm")
        st = st.rotate(4, expand=True, resample=Image.BICUBIC).resize((int(st.width * s_), int(st.height * s_)))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(860 - st.height / 2)))


def sc_stats(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    for k, (val, fmt, label, wk, col) in enumerate(sc["items"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.2: continue
        p = eo(prog(lt, ta - 0.2, 0.9)); y = 520 + k * 270
        a = eback(prog(lt, ta - 0.2, 0.35))
        rrect(img, (110, y - 110, 970, y + 110), 40, CARD, outline=LINE, width=3)
        rrect(img, (110, y - 110, 126, y + 110), 8, tuple(col))
        glow_text(img, (540, y - 20), fmt.format(val * p), F(ANTON, int(130 * (0.7 + 0.3 * a))), tuple(col), tuple(col), 14)
        ctext(img, (540, y + 72), label, F(POPB, 34), MUTED)
    ctext(img, (W / 2, 1300), sc["foot"], F(POPM, 26), MUTED)


def sc_jar(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    rrect(img, (150, 420, 930, 1130), 44, CARD, outline=LINE, width=3)
    tout = sp.wt(sc, sc["out_word"]); tpct = sp.wt(sc, sc["pct_word"])
    for k in range(100):
        r, c = divmod(k, 10); x = 210 + c * 73; y = 480 + r * 66
        p = eback(prog(lt, 0.2 + k * 0.012, 0.25))
        if p <= 0: continue
        if k == 99 and lt >= tout:
            q = eo(prog(lt, tout, 0.6)); x = x + (790 - x) * q; y = y + (1230 - y) * q
            coin(img, x, y, int(30 * (1 + 0.6 * q)), RED)
            continue
        coin(img, x, y, int(28 * p))
    if lt >= tout + 0.4:
        a = int(255 * eo(prog(lt, tout + 0.4, 0.3)))
        ctext(img, (500, 1230), "₹1,000 = MAX LOSS", F(POPB, 44), RED, "mm", alpha=a)
    if lt >= tpct:
        q = eback(prog(lt, tpct, 0.35)); rrect(img, (W / 2 - 230 * q, 780 - 160 * q, W / 2 + 230 * q, 780 + 160 * q), 50, CARD, outline=GOLD, width=6)
        glow_text(img, (W / 2, 780), "1%", F(ANTON, 300), GOLD, GOLD, 26, scale=1.0 + 0.2 * (1 - eback(prog(lt, tpct, 0.35))))


def sc_lines(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    x0, x1, y0, y1 = 170, 960, 450, 1150
    rrect(img, (110, 400, 990, 1240), 40, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    for k in range(5):
        yy = y0 + (y1 - y0) * k / 4
        d.line([(x0, yy), (x1, yy)], fill=LINE, width=2)
        ctext(img, (x0 - 14, yy), f"₹{int(100 - 25 * k)}K", F(POPM, 24), MUTED, "rm")
    for k in range(0, 11, 2): ctext(img, (x0 + (x1 - x0) * k / 10, y1 + 34), str(k), F(POPM, 24), MUTED)
    ctext(img, (W / 2, y1 + 70), "लगातार losses →", F(POPM, 24), MUTED)
    for (risk, col, wk, lab) in sc["series"]:
        ta = sp.wt(sc, wk)
        if lt < ta - 0.2: continue
        p = prog(lt, ta - 0.2, 1.4); n = p * 10
        pts = []
        for k in range(int(n) + 1):
            v = (1 - risk) ** k; pts.append((x0 + (x1 - x0) * k / 10, y1 - (y1 - y0) * v))
        if n % 1 and int(n) < 10:
            k = n; v = (1 - risk) ** k; pts.append((x0 + (x1 - x0) * k / 10, y1 - (y1 - y0) * v))
        if len(pts) > 1: d.line(pts, fill=tuple(col), width=9, joint="curve")
        ex, ey = pts[-1]; d.ellipse([ex - 12, ey - 12, ex + 12, ey + 12], fill=tuple(col))
        if p >= 1:
            ctext(img, (ex - 10, ey + 44 if 0.03 < risk < 0.3 else ey - 40), lab, F(POPB, 34), tuple(col), "rm")


def sc_arrows(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    base = 860; d = ImageDraw.Draw(img)
    d.line([(110, base), (970, base)], fill=LINE, width=4)
    ctext(img, (120, base - 400), "वापसी के लिए", F(POPB, 28), GREEN, "lm")
    ctext(img, (120, base + 330), "गिरावट", F(POPB, 28), RED, "lm")
    for k, (loss, need, wl, wn) in enumerate(sc["cols"]):
        x = 260 + k * 280
        tl = sp.wt(sc, wl); tn = sp.wt(sc, wn)
        if lt >= tl - 0.1:
            p = eo(prog(lt, tl - 0.1, 0.5)); L = loss * 5.0 * p
            d.rectangle([x - 34, base + 6, x + 34, base + 6 + L], fill=RED)
            d.polygon([(x - 60, base + 6 + L), (x + 60, base + 6 + L), (x, base + 66 + L)], fill=RED)
            ctext(img, (x, base + 110 + L), f"−{loss}%", F(ANTON, 60), RED)
        if lt >= tn - 0.1:
            p = eo(prog(lt, tn - 0.1, 0.6)); L = need * 3.4 * p
            d.rectangle([x - 34, base - 6 - L, x + 34, base - 6], fill=GREEN)
            d.polygon([(x - 60, base - 6 - L), (x + 60, base - 6 - L), (x, base - 66 - L)], fill=GREEN)
            ctext(img, (x, base - 110 - L), f"+{need:g}%", F(ANTON, 60), GREEN)


def sc_formula(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    tf = sp.wt(sc, sc["f_word"]); full = sc["formula"]
    if lt >= tf:
        n = int(len(full) * eo(prog(lt, tf, 1.6)))
        rrect(img, (90, 410, 990, 530), 30, CARD, outline=GOLD, width=4)
        ctext(img, (W / 2, 470), full[:n] + ("|" if n < len(full) and int(lt * 6) % 2 else ""), F(POPB, 44), WHITE)
    for k, (txt, wk) in enumerate(sc["rows"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.35)); y = 620 + k * 120
        rrect(img, (130 + (1 - p) * 300, y - 46, 950, y + 46), 24, CARD2, alpha=int(255 * clamp(p)))
        ctext(img, (160 + (1 - p) * 300, y), txt, F(POPB, 38), WHITE, "lm", alpha=int(255 * clamp(p)))
    tr = sp.wt(sc, sc["res_word"])
    if lt >= tr - 0.2:
        p = prog(lt, tr - 0.2, 0.8)
        glow_text(img, (W / 2, 930), f"{int(sc['res'] * eo(p))} SHARES", F(ANTON, 140), GOLD, GOLD, 18)
    for k, (txt, wk) in enumerate(sc["warn"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        a = int(255 * eo(prog(lt, ta - 0.1, 0.3))); y = 1090 + k * 100
        rrect(img, (130, y - 40, 950, y + 40), 40, BADBG, outline=RED, width=3, alpha=a)
        d = ImageDraw.Draw(img); d.ellipse([150, y - 26, 202, y + 26], fill=RED)
        ctext(img, (176, y), "!", F(ANTON, 40), PURE, alpha=a)
        ctext(img, (222, y), txt, F(POPB, 34), RED, "lm", alpha=a)



def sc_chain(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["kick"], F(POPB, 46), MUTED)
    cols = [MUTED, (230, 140, 40), GOLD, RED]
    for k, (txt, wk) in enumerate(sc["steps"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.35)); y = 470 + k * 175; x = W / 2 + (k % 2 * 2 - 1) * 60
        sh = math.sin(lt * 60) * 8 * (1 - prog(lt, ta, 0.4)) if k == 3 else 0
        bw = 330 * p
        rrect(img, (x - bw + sh, y - 62, x + bw + sh, y + 62), 34, CARD, outline=cols[k], width=6)
        rrect(img, (x - bw + sh, y - 62, x - bw + 26 + sh, y + 62), 12, cols[k])
        if p > 0.5: ctext(img, (x + sh, y), txt, F(POPB, 50), cols[k] if k == 3 else WHITE)
        if k < 3 and lt >= sp.wt(sc, sc["steps"][k + 1][1]) - 0.3:
            d = ImageDraw.Draw(img); ax = W / 2; ay = y + 70
            d.line([(ax, ay), (ax, ay + 40)], fill=LINE, width=6); d.polygon([(ax - 16, ay + 30), (ax + 16, ay + 30), (ax, ay + 48)], fill=LINE)
    ts = sp.wt(sc, sc["stamp_word"])
    if lt >= ts:
        p = prog(lt, ts, 0.3); s_ = 1.5 - 0.5 * eback(p)
        st = Image.new("RGBA", (840, 170), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([8, 8, 832, 162], 30, fill=STAMPBG + (240,), outline=RED + (255,), width=10)
        sd.text((420, 85), sc["stamp"], font=F(ANTON, 100), fill=RED + (255,), anchor="mm")
        st = st.rotate(-7, expand=True, resample=Image.BICUBIC).resize((int(st.width * s_), int(st.height * s_)))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(1200 - st.height / 2)))


def gauge(img, cx, cy, r, frac, col, label, sub):
    d = ImageDraw.Draw(img)
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=CARD2, width=34)
    if frac > 0.01: d.arc([cx - r, cy - r, cx + r, cy + r], 180, 180 + 180 * clamp(frac), fill=col, width=34)
    a = math.radians(180 + 180 * clamp(frac))
    d.line([(cx, cy), (cx + (r - 50) * math.cos(a), cy + (r - 50) * math.sin(a))], fill=WHITE, width=10)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=WHITE)
    ctext(img, (cx, cy + 60), label, F(POPB, 36), col)
    ctext(img, (cx, cy + 108), sub, F(POPM, 26), MUTED)


def sc_gauge(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    tl = sp.wt(sc, sc["loss_word"]); tg = sp.wt(sc, sc["gain_word"]); t2 = sp.wt(sc, sc["x2_word"])
    fg = 0.4 * eo(prog(lt, tg - 0.2, 0.6))
    fl = 0.4 * eo(prog(lt, tl - 0.2, 0.6)) + 0.4 * eback(prog(lt, t2 - 0.1, 0.5))
    rrect(img, (90, 470, 990, 1010), 40, CARD, outline=LINE, width=3)
    gauge(img, 300, 760, 180, fg, GREEN, "₹1,000 GAIN", "खुशी")
    gauge(img, 780, 760, 180, fl, RED, "₹1,000 LOSS", "दर्द")
    if lt >= t2:
        glow_text(img, (W / 2, 1110), "दर्द ≈ 2x", F(POPB, 96), RED, RED, 12, scale=1.0 + 0.25 * (1 - eback(prog(lt, t2, 0.35))))
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 26), MUTED)


def sc_donut(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    for k, (lab, wk, bad) in enumerate(sc["years"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.3)); x = 230 + k * 310
        rrect(img, (x - 130 * p, 410, x + 130 * p, 500), 45, BADBG if bad else CARD2, outline=RED if bad else LINE, width=3)
        if p > 0.5: ctext(img, (x, 455), lab, F(POPB, 36), RED if bad else WHITE)
    tv = sp.wt(sc, sc["val_word"]); cx, cy, r = W / 2, 830, 260
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CARD2, width=58)
    f = sc["value"] / 100 * eo(prog(lt, tv - 0.3, 1.0)) if lt >= tv - 0.3 else 0
    if f > 0.005: d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * f, fill=RED, width=58)
    glow_text(img, (cx, cy - 10), f"{int(round(f * 100))}%", F(ANTON, 190), RED, RED, 12)
    ctext(img, (cx, cy + 110), sc["inner"], F(POPB, 34), WHITE)
    ctext(img, (W / 2, 1180), sc["sub"], F(POPB, 38), WHITE)
    ctext(img, (W / 2, 1250), sc["foot"], F(POPM, 26), MUTED)


def sc_doubling(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    base = 1060; d = ImageDraw.Draw(img); vals = sc["bets"]; cum = 0
    d.line([(110, base), (970, base)], fill=LINE, width=4)
    for k, (v, wk) in enumerate(zip(vals, sc["bet_words"])):
        ta = sp.wt(sc, wk) + sc.get("stagger", 0) * k
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.4)); x = 200 + k * 170; h = v / max(vals) * 520 * clamp(p, 0, 1.2)
        rrect(img, (x - 62, base - h, x + 62, base), 18, RED if k == len(vals) - 1 else (230, 120, 90))
        ctext(img, (x, base - h - 34), f"₹{v // 1000}K", F(POPB, 38), RED)
        ctext(img, (x, base + 40), f"Loss {k + 1}", F(POPM, 26), MUTED)
        cum += v * clamp(p)
    tt_ = sp.wt(sc, sc["total_word"])
    if lt >= tt_ - 0.2:
        p = eo(prog(lt, tt_ - 0.2, 0.8))
        rrect(img, (150, 1130, 930, 1250), 40, BADBG, outline=RED, width=4)
        ctext(img, (W / 2, 1190), f"कुल loss ₹{int(sum(vals) * p):,} = {int(31 * p)}% capital", F(POPB, 44), RED)
    ctext(img, (W / 2, 1300), sc["foot"], F(POPM, 26), MUTED)


def toggle(img, x, y, on):
    w_, h_ = 150, 80
    rrect(img, (x, y, x + w_, y + h_), 40, GREEN if on > 0.5 else CARD2, outline=LINE, width=2)
    cx = x + 40 + (w_ - 80) * on
    ImageDraw.Draw(img).ellipse([cx - 32, y + 8, cx + 32, y + 72], fill=PURE, outline=LINE)


def sc_toggles(img, sp, sc, lt):
    glow_text(img, (W / 2, 340), sc["title"], F(ANTON, 86), WHITE, GOLD, 10)
    for k, (head, body, wk) in enumerate(sc["rows"]):
        ta = sp.wt(sc, wk); y = 470 + k * 250
        a = int(255 * eo(prog(lt, ta - 0.6, 0.4))) if lt >= ta - 0.6 else 0
        if a <= 0: continue
        rrect(img, (90, y, 990, y + 210), 36, CARD, outline=LINE, width=3, alpha=a)
        ctext(img, (130, y + 62), f"{sc.get('label', 'BRAKE')} {k + 1}", F(POPB, 28), GOLD, "lm", alpha=a)
        ctext(img, (130, y + 120), head, F(POPB, 42), WHITE, "lm", alpha=a)
        ctext(img, (130, y + 172), body, F(POPM, 28), MUTED, "lm", alpha=a)
        on = eo(prog(lt, ta + 0.2, 0.35)) if lt >= ta + 0.2 else 0
        toggle(img, 800, y + 65, on)



def sc_scale(img, sp, sc, lt):
    glow_text(img, (W / 2, 340), sc["kick"], F(ANTON, 80), WHITE, GOLD, 10)
    tsw = sp.wt(sc, sc["swing_word"]); trr = sp.wt(sc, sc["rr_word"])
    ang = -12 + 24 * eback(prog(lt, tsw - 0.1, 0.8)) if lt >= tsw - 0.1 else -12 + math.sin(lt * 3) * 1.5
    cx, cy, L = W / 2, 720, 360; a = math.radians(ang)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 70, 1080), (cx + 70, 1080), (cx, cy)], fill=LINE)
    lx, ly = cx - L * math.cos(a), cy - L * math.sin(a); rx, ry = cx + L * math.cos(a), cy + L * math.sin(a)
    d.line([(lx, ly), (rx, ry)], fill=WHITE, width=14); d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=GOLD)
    for (px, py, n, col, lab, bw) in ((lx, ly, 6, RED, "−₹1K", 70), (rx, ry, 4, GREEN, "+₹3K", 100)):
        d.line([(px, py), (px - 110, py + 150)], fill=LINE, width=4); d.line([(px, py), (px + 110, py + 150)], fill=LINE, width=4)
        d.rounded_rectangle([px - 150, py + 150, px + 150, py + 170], 10, fill=WHITE)
        for k in range(n):
            r, c = divmod(k, 3); bx = px - 100 + c * (bw * 0.95) + (0 if bw < 90 else -20); by = py + 140 - r * 62
            d.rounded_rectangle([bx - bw / 2 + 14, by - 54, bx + bw / 2 + 14, by], 10, fill=col)
        ctext(img, (px, py + 215), f"{n} × {lab}", F(POPB, 36), col)
    if lt >= trr:
        p = prog(lt, trr, 0.3); s_ = 1.5 - 0.5 * eback(p)
        st = Image.new("RGBA", (460, 170), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, 454, 164], 30, fill=GOLD + (255,))
        sd.text((230, 85), "R:R 1:3", font=F(ANTON, 110), fill=PILLTXT + (255,), anchor="mm")
        st = st.rotate(5, expand=True, resample=Image.BICUBIC).resize((int(st.width * s_), int(st.height * s_)))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(1200 - st.height / 2)))


def sc_tiles(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    for k, (txt, wk) in enumerate(sc["chips"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.3)); x = 230 + k * 310
        rrect(img, (x - 135 * p, 400, x + 135 * p, 480), 40, CARD2, outline=GOLD if k == 2 else LINE, width=3)
        if p > 0.5: ctext(img, (x, 440), txt, F(POPB, 34), WHITE)
    t0 = sp.wt(sc, sc["start_word"]); seq = sc["seq"]; pnl = 0
    for k, r in enumerate(seq):
        rr, c = divmod(k, 5); x = 150 + c * 195; y = 560 + rr * 230
        tf = t0 + k * sc.get("step", 0.32)
        flipped = lt >= tf
        q = clamp((lt - tf) / 0.18) if flipped else 0
        wscale = abs(math.cos(math.pi * q)) if q < 1 else 1
        face = (r == "W") if q >= 0.5 else None
        col = (GREEN if face else RED) if face is not None else CARD2
        w2 = 80 * max(0.05, wscale)
        rrect(img, (x - w2, y, x + w2, y + 190), 26, col, outline=LINE, width=3)
        if face is not None and wscale > 0.4:
            ctext(img, (x, y + 70), "WIN" if face else "LOSS", F(ANTON, 44), PURE)
            ctext(img, (x, y + 135), "+₹3K" if face else "−₹1K", F(POPB, 32), PURE)
        elif face is None:
            ctext(img, (x, y + 95), str(k + 1), F(ANTON, 60), MUTED)
        if q >= 0.5: pnl += 3000 if r == "W" else -1000
    if lt >= t0:
        col = GREEN if pnl >= 0 else RED
        glow_text(img, (W / 2, 1120), f"P&L {'+' if pnl >= 0 else '−'}₹{abs(pnl):,}", F(ANTON, 110), col, col, 12)
    tn = sp.wt(sc, sc["net_word"])
    if lt >= tn:
        a = int(255 * eo(prog(lt, tn, 0.3)))
        ctext(img, (W / 2, 1240), "6 गलत, 4 सही, फिर भी profit", F(POPB, 40), WHITE, alpha=a)


def sc_versus(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    for k, (head, res, val, wk, rk) in enumerate(sc["cards"]):
        ta = sp.wt(sc, wk) if wk is not None else 0
        if lt < ta - 0.1: continue
        p = eback(prog(lt, ta - 0.1, 0.4)); x = 290 + k * 500; col = RED if val < 0 else GREEN
        rrect(img, (x - 220, 440 + (1 - p) * 80, x + 220, 1060), 40, CARD, outline=col if lt >= sp.wt(sc, rk) else LINE, width=5)
        ctext(img, (x, 520), head, F(ANTON, 90), WHITE)
        ctext(img, (x, 610), "40% accuracy", F(POPB, 34), MUTED)
        ctext(img, (x, 690), res, F(POPB, 30), MUTED)
        tr = sp.wt(sc, rk)
        if lt >= tr - 0.2:
            v = int(abs(val) * eo(prog(lt, tr - 0.2, 0.8)))
            glow_text(img, (x, 860), f"{'+' if val >= 0 else '−'}₹{v:,}", F(ANTON, 104), col, col, 10)
            ctext(img, (x, 970), "NET", F(POPB, 32), col)
    tc = sp.wt(sc, sc["claim_word"])
    if lt >= tc:
        p = prog(lt, tc, 0.3); s_ = 1.4 - 0.4 * eback(p)
        st = Image.new("RGBA", (900, 150), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, 894, 144], 30, fill=GOLD + (255,))
        sd.text((450, 75), sc["claim"], font=F(POPB, 54), fill=PILLTXT + (255,), anchor="mm")
        st = st.resize((int(st.width * s_), int(st.height * s_)))
        img.alpha_composite(st, (int(W / 2 - st.width / 2), int(1180 - st.height / 2)))


def sc_meters(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    tf = sp.wt(sc, sc["f_word"])
    if lt >= tf:
        q = eback(prog(lt, tf, 0.35))
        rrect(img, (W / 2 - 400 * q, 400, W / 2 + 400 * q, 500), 40, CARD, outline=GOLD, width=4)
        if q > 0.6: ctext(img, (W / 2, 450), sc["formula"], F(POPB, 42), WHITE)
    for k, (lab, val, wk, col) in enumerate(sc["rows"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.4: continue
        y = 600 + k * 200; p = eo(prog(lt, ta - 0.4, 0.9))
        rrect(img, (110, y, 970, y + 160), 36, CARD, outline=LINE, width=3)
        ctext(img, (150, y + 80), lab, F(ANTON, 74), WHITE, "lm")
        rrect(img, (370, y + 55, 800, y + 105), 25, CARD2)
        if p > 0.02: rrect(img, (370, y + 55, 370 + 430 * val / 100 * p, y + 105), 25, tuple(col))
        ctext(img, (935, y + 80), f"{val * p:.0f}%", F(ANTON, 64), tuple(col), "rm")
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 28), MUTED)



def _stampbox(img, txt, y, col, lt, ta, fs=64, rot=-4, w=760):
    p = prog(lt, ta, 0.3); s_ = 1.5 - 0.5 * eback(p)
    st = Image.new("RGBA", (w, 150), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([6, 6, w - 6, 144], 30, fill=tuple(col) + (255,))
    sd.text((w / 2, 75), txt, font=F(POPB, fs), fill=PURE + (255,), anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC).resize((max(1, int(st.width * s_ * 0.8)), max(1, int(st.height * s_ * 0.8))))
    img.alpha_composite(st, (int(W / 2 - st.width / 2), int(y - st.height / 2)))


def sc_recall(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    tt = sp.wt(sc, sc["tue_word"])
    for k, d_ in enumerate(["MON", "TUE", "WED", "THU", "FRI"]):
        p = eback(prog(lt, 0.05 + k * 0.08, 0.35)); x = 150 + k * 195
        hot = k == 1 and lt >= tt
        sc_ = 1.0 + (0.12 * eback(prog(lt, tt, 0.4)) if hot else 0)
        w2, h2 = 82 * sc_ * p, 95 * sc_ * p
        if p > 0.05:
            rrect(img, (x - w2, 500 - h2, x + w2, 500 + h2), 24, GOLD if hot else CARD, outline=GOLD if hot else LINE, width=4)
            ctext(img, (x, 470), d_, F(ANTON, 46), PURE if hot else MUTED)
            ctext(img, (x, 535), f"{k + 1} trade" if k != 1 else "3 trades", F(POPM, 26), PURE if hot else WHITE)
    tq = sp.wt(sc, sc["q_word"])
    if lt >= tt + 0.2:
        p = eo(prog(lt, tt + 0.2, 0.5)); y0 = 660 + (1 - p) * 60
        rrect(img, (120, y0, 960, y0 + 400), 36, CARD, outline=LINE, width=3, alpha=int(255 * p))
        ctext(img, (160, y0 + 60), "TUESDAY · Trade #2", F(POPB, 38), WHITE, "lm", alpha=int(255 * p))
        for j, lab in enumerate(["Logic क्या था?", "Galti क्या हुई?", "Emotion?"]):
            yy = y0 + 150 + j * 85
            ctext(img, (160, yy), lab, F(POPM, 34), MUTED, "lm", alpha=int(255 * p))
            if lt >= tq:
                pulse = 0.5 + 0.5 * math.sin((lt - tq) * 7 + j)
                ctext(img, (900, yy), "???", F(ANTON, 52), RED, "rm", alpha=int(255 * (0.5 + 0.5 * pulse)))
    ts = sp.wt(sc, sc["stamp_word"])
    if lt >= ts: _stampbox(img, "याद नहीं?", 900, RED, lt, ts, 72, -6, 560)
    tr = sp.wt(sc, sc["repeat_word"])
    if lt >= tr:
        a = int(255 * eo(prog(lt, tr, 0.3)))
        rrect(img, (230, 1150, 850, 1240), 45, CARD2, outline=RED, width=4, alpha=a)
        ctext(img, (W / 2, 1195), "वही गलती, फिर से", F(POPB, 44), RED, alpha=a)


def sc_loop(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 46), WHITE)
    cx, cy, R = W / 2, 820, 240
    d = ImageDraw.Draw(img)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=CARD2, width=34)
    tp = sp.wt(sc, sc["pct_word"]); ta = sp.wt(sc, sc["again_word"])
    p = eo(prog(lt, tp - 0.3, 1.1))
    if p > 0.01: d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * 0.9 * p, fill=RED, width=34)
    if lt >= tp - 0.3:
        glow_text(img, (cx, cy - 20), f"{90 * p:.0f}%", F(ANTON, 170), RED, RED, 14)
        ctext(img, (cx, cy + 100), "फिर loss में", F(POPB, 40), WHITE)
    else:
        ctext(img, (cx, cy), "?", F(ANTON, 170), MUTED)
    for (lab, wk, ang) in sc["nodes"]:
        tw = sp.wt(sc, wk)
        if lt < tw - 0.1: continue
        q = eback(prog(lt, tw - 0.1, 0.35)); x, y = ang, 470
        w2 = (len(lab) * 13 + 40) * q
        rrect(img, (x - w2, y - 42 * q, x + w2, y + 42 * q), 30, CARD, outline=GOLD, width=4)
        if q > 0.6: ctext(img, (x, y), lab, F(POPB, 32), WHITE)
    if lt >= ta:
        a = int(255 * eo(prog(lt, ta, 0.3)))
        ctext(img, (W / 2, 1150), sc["claim"], F(POPB, 42), RED, alpha=a)
    ctext(img, (W / 2, 1235), sc["foot"], F(POPM, 26), MUTED)


def sc_steer(img, sp, sc, lt):
    glow_text(img, (W / 2, 340), sc["kick"], F(ANTON, 84), WHITE, GOLD, 10)
    cx, cy, R = W / 2, 740, 220
    ang = math.sin(lt * 5.5) * (10 + 22 * clamp(lt / 3))
    ws = Image.new("RGBA", (2 * R + 40, 2 * R + 40), (0, 0, 0, 0)); wd = ImageDraw.Draw(ws); c = R + 20
    wd.ellipse([20, 20, 2 * R + 20, 2 * R + 20], outline=WHITE + (255,), width=42)
    wd.ellipse([c - 55, c - 55, c + 55, c + 55], fill=GOLD + (255,))
    for a in (90, 210, 330):
        r_ = math.radians(a); wd.line([(c, c), (c + (R - 15) * math.cos(r_), c + (R - 15) * math.sin(r_))], fill=WHITE + (255,), width=34)
    ws = ws.rotate(ang, resample=Image.BICUBIC)
    img.alpha_composite(ws, (int(cx - c), int(cy - c)))
    tb = sp.wt(sc, sc["none_word"])
    if lt >= tb:
        p = eo(prog(lt, tb, 0.3)); d = ImageDraw.Draw(img)
        d.line([(cx - 260 * p, cy - 260 * p), (cx + 260 * p, cy + 260 * p)], fill=RED, width=26)
    for (txt, wk, y) in sc["lines"]:
        tw = sp.wt(sc, wk)
        if lt < tw: continue
        a = int(255 * eo(prog(lt, tw, 0.3)))
        rrect(img, (200, y - 48, 880, y + 48), 48, CARD, outline=RED, width=4, alpha=a)
        ctext(img, (W / 2, y), txt, F(POPB, 46), RED, alpha=a)


def sc_journal(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    rrect(img, (80, 400, 1000, 1270), 36, CARD, outline=GOLD, width=4)
    d = ImageDraw.Draw(img)
    for k in range(5): d.line([(120, 540 + k * 150), (960, 540 + k * 150)], fill=LINE, width=2)
    for k, (lab, val, wk) in enumerate(sc["rows"]):
        tw = sp.wt(sc, wk); y = 470 + k * 150
        if lt < tw - 0.1:
            ctext(img, (130, y), f"{k + 1}.", F(ANTON, 44), LINE, "lm"); continue
        p = eback(prog(lt, tw - 0.1, 0.3))
        rrect(img, (120, y - 30, 120 + 300 * p, y + 30), 30, GOLD)
        if p > 0.6: ctext(img, (270, y), lab, F(POPB, 30), PURE)
        words = val.split(); n = int(len(words) * clamp((lt - tw) / 0.7)) + 1
        ctext(img, (130, y + 52), " ".join(words[:n]), F(POPM, 32), WHITE, "lm")
    ctext(img, (W / 2, 1235), sc["foot"], F(POPM, 26), MUTED)


def sc_tally(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 46), WHITE)
    tf = sp.wt(sc, sc["fix_word"]); top = max(range(len(sc["rows"])), key=lambda i: sc["rows"][i][1])
    d = ImageDraw.Draw(img)
    for k, (lab, n, wk) in enumerate(sc["rows"]):
        tw = sp.wt(sc, wk); y = 480 + k * 230
        if lt < tw - 0.3: continue
        hot = k == top and lt >= tf
        rrect(img, (100, y, 980, y + 190), 36, CARD, outline=GOLD if hot else LINE, width=6 if hot else 3)
        ctext(img, (140, y + 50), lab, F(POPB, 38), WHITE, "lm")
        m = int(n * clamp((lt - tw + 0.3) / 0.9) + 0.0001)
        for j in range(m):
            g, r_ = divmod(j, 5); x0 = 150 + g * 150
            if r_ < 4: d.line([(x0 + r_ * 26, y + 100), (x0 + r_ * 26, y + 165)], fill=RED, width=9)
            else: d.line([(x0 - 14, y + 155), (x0 + 92, y + 110)], fill=RED, width=9)
        ctext(img, (940, y + 120), f"{m}×", F(ANTON, 70), RED if hot else WHITE, "rm")
    if lt >= tf: _stampbox(img, "FIX THIS ONE", 1225, GOLD, lt, tf, 60, -3, 620)
    else: ctext(img, (W / 2, 1225), sc["foot"], F(POPM, 26), MUTED)



def _padlock(img, cx, cy, s, col, open_=0.0, ang=0):
    L = Image.new("RGBA", (int(300 * s), int(380 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(L); w, h = L.size
    lift = 60 * s * open_
    d.arc([w * 0.2, h * 0.02 - lift, w * 0.8, h * 0.55 - lift], 180, 360, fill=WHITE + (255,), width=int(34 * s))
    d.line([(w * 0.2 + 17 * s, h * 0.285 - lift), (w * 0.2 + 17 * s, h * 0.45)], fill=WHITE + (255,), width=int(34 * s))
    d.line([(w * 0.8 - 17 * s, h * 0.285 - lift), (w * 0.8 - 17 * s, h * 0.45 - lift * 0.0 if open_ == 0 else h * 0.32 - lift)], fill=WHITE + (255,), width=int(34 * s))
    d.rounded_rectangle([w * 0.06, h * 0.42, w * 0.94, h * 0.98], int(40 * s), fill=tuple(col) + (255,))
    d.ellipse([w / 2 - 24 * s, h * 0.6, w / 2 + 24 * s, h * 0.6 + 48 * s], fill=PURE + (255,))
    d.rectangle([w / 2 - 9 * s, h * 0.68, w / 2 + 9 * s, h * 0.84], fill=PURE + (255,))
    L = L.rotate(ang, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(L, (int(cx - L.width / 2), int(cy - L.height / 2)))


def sc_lock(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), sc["kick"], F(ANTON, 84), WHITE, GOLD, 10)
    tc = sp.wt(sc, sc["count_word"]); tp = sp.wt(sc, sc["pct_word"])
    shake = math.sin(lt * 38) * 8 * clamp((lt - tc + 0.5) / 0.4) * (1 - clamp((lt - tc - 1.5) / 0.5)) if lt > tc - 0.5 else 0
    _padlock(img, W / 2, 610, 0.95, RED if lt >= tc else GOLD, 1.0 if lt >= tc else 0.0, shake)
    if lt >= tc - 0.2:
        p = eo(prog(lt, tc - 0.2, 1.4)); v = int(22495 * p)
        glow_text(img, (W / 2, 900), f"₹{v:,} CR", F(ANTON, 110), RED, RED, 12)
        ctext(img, (W / 2, 990), "करोड़ · 2025 में cyber fraud से गए (MHA data)", F(POPM, 32), MUTED)
    if lt >= tp - 0.3:
        q = eo(prog(lt, tp - 0.3, 1.0))
        ctext(img, (W / 2, 1075), f"{76 * q:.0f}% · investment frauds से", F(POPB, 42), RED)
        rrect(img, (140, 1130, 940, 1180), 25, CARD2)
        if q > 0.03: rrect(img, (140, 1130, 140 + 800 * 0.76 * q, 1180), 25, RED)


def sc_chat(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    rrect(img, (170, 390, 910, 1190), 60, CARD, outline=LINE, width=4)
    rrect(img, (170, 390, 910, 490), 60, CARD2)
    ctext(img, (230, 440), "Unknown +91 9XXXX", F(POPB, 32), WHITE, "lm")
    for k, (txt, wk) in enumerate(sc["msgs"]):
        tw = sp.wt(sc, wk); y = 540 + k * 170
        if lt < tw - 0.5: continue
        if lt < tw - 0.1:
            for j in range(3):
                a = 0.4 + 0.6 * abs(math.sin(lt * 8 + j))
                ImageDraw.Draw(img).ellipse([230 + j * 34, y + 30, 252 + j * 34, y + 52], fill=tuple(int(c * a + 255 * (1 - a)) for c in MUTED))
            continue
        p = eback(prog(lt, tw - 0.1, 0.35)); f = F(POPB, 36); tw_ = ImageDraw.Draw(img).textlength(txt, font=f)
        rrect(img, (210, y, 210 + (tw_ + 60) * p, y + 100), 30, CARD2, outline=LINE, width=2)
        if p > 0.7: ctext(img, (240, y + 50), txt, f, WHITE, "lm")
    ts = sp.wt(sc, sc["stamp_word"])
    if lt >= ts: _stampbox(img, "SCAM ALERT", 1110, RED, lt, ts, 70, -5, 600)
    tr = sp.wt(sc, sc["rule_word"])
    if lt >= tr:
        a = int(255 * eo(prog(lt, tr, 0.3)))
        rrect(img, (120, 1210, 960, 1290), 40, GREEN, alpha=a)
        ctext(img, (W / 2, 1250), sc["rule"], F(POPB, 36), PURE, alpha=a)


def sc_otp(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    ts = sp.wt(sc, sc["sms_word"]); tt = sp.wt(sc, sc["totp_word"]); tm = sp.wt(sc, sc["timer_word"])
    if lt >= ts - 0.1:
        p = eback(prog(lt, ts - 0.1, 0.35)); dim = lt >= tt
        rrect(img, (120, 420, 960, 600), 36, CARD2 if dim else CARD, outline=LINE, width=3, alpha=int(255 * p))
        ctext(img, (160, 470), "SMS OTP", F(POPB, 36), MUTED, "lm")
        ctext(img, (160, 545), "SIM swap / phishing में leak हो सकता है", F(POPM, 28), MUTED, "lm")
        if dim: ImageDraw.Draw(img).line([(140, 510), (940, 510)], fill=RED, width=8)
    if lt >= tt - 0.1:
        p = eback(prog(lt, tt - 0.1, 0.4))
        rrect(img, (120, 650, 960, 1180), 40, CARD, outline=GREEN, width=6, alpha=int(255 * p))
        ctext(img, (160, 710), "Authenticator app · TOTP", F(POPB, 38), GREEN, "lm")
        per = 30.0; el = (lt - tt) * 6.0
        code = int(abs(math.sin(math.floor(el / per) * 12.9898 + 4.1)) * 1e6) % 1000000
        cs = f"{code:06d}"; cs = cs[:3] + " " + cs[3:]
        glow_text(img, (W / 2 - 60, 900), cs, F(ANTON, 150), WHITE, GREEN, 10)
        frac = 1 - (el % per) / per
        cx, cy, r = 860, 900, 60; d = ImageDraw.Draw(img)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=CARD2, width=14)
        d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=GREEN, width=14)
        ctext(img, (cx, cy), f"{int(frac * 30)}", F(ANTON, 48), WHITE)
        if lt >= tm:
            a = int(255 * eo(prog(lt, tm, 0.3)))
            ctext(img, (W / 2, 1080), "हर 30 second में नया code", F(POPB, 40), WHITE, alpha=a)
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 26), MUTED)


def sc_split(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    for k, (head, sub, rows, wk) in enumerate(sc["cards"]):
        tw = sp.wt(sc, wk)
        if lt < tw - 0.1: continue
        p = eback(prog(lt, tw - 0.1, 0.4)); x0 = 70 + k * 480; col = GOLD if k == 0 else GREEN
        rrect(img, (x0, 420 + (1 - p) * 80, x0 + 460, 1170), 40, CARD, outline=col, width=5)
        rrect(img, (x0 + 30, 450, x0 + 430, 540), 30, col)
        ctext(img, (x0 + 230, 495), head, F(ANTON, 56), PURE)
        y = 590
        for line in _wrap(sub, F(POPB, 34), 400):
            ctext(img, (x0 + 230, y), line, F(POPB, 34), WHITE); y += 46
        for j, (txt, rk) in enumerate(rows):
            tr = sp.wt(sc, rk)
            if lt < tr: continue
            a = int(255 * eo(prog(lt, tr, 0.3))); yy = 780 + j * 170
            rrect(img, (x0 + 25, yy, x0 + 435, yy + 140), 26, CARD2, alpha=a)
            ImageDraw.Draw(img).ellipse([x0 + 45, yy + 50, x0 + 85, yy + 90], fill=col)
            ly = yy + 48
            for line in _wrap(txt, F(POPM, 30), 320):
                ctext(img, (x0 + 105, ly), line, F(POPM, 30), WHITE, "lm", alpha=a); ly += 42
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 26), MUTED)


def _wrap(txt, f, maxw):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10))); out, cur = [], ""
    for w_ in txt.split():
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw or not cur: cur = t
        else: out.append(cur); cur = w_
    if cur: out.append(cur)
    return out


def sc_freeze(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    ta = sp.wt(sc, sc["alert_word"]); tw = sp.wt(sc, sc["weird_word"]); tf = sp.wt(sc, sc["freeze_word"])
    if lt >= ta - 0.1:
        p = eback(prog(lt, ta - 0.1, 0.4)); y0 = 420 - (1 - p) * 120; bad = lt >= tw
        rrect(img, (110, y0, 970, y0 + 230), 36, CARD, outline=RED if bad else LINE, width=5 if bad else 3)
        ctext(img, (150, y0 + 50), "DEPOSITORY ALERT · SMS", F(POPB, 28), MUTED, "lm")
        ctext(img, (150, y0 + 115), sc["sms"], F(POPB, 36), WHITE, "lm")
        ctext(img, (150, y0 + 180), "11:42 PM", F(POPM, 28), MUTED, "lm")
        if bad:
            a = int(255 * eo(prog(lt, tw, 0.3)))
            rrect(img, (560, y0 + 160, 940, y0 + 215), 28, RED, alpha=a)
            ctext(img, (750, y0 + 188), "यह मैंने नहीं किया!", F(POPB, 28), PURE, alpha=a)
    if lt >= tw + 0.3:
        on = lt >= tf; q = eo(prog(lt, tf, 0.35)) if on else 0
        cx, cy = W / 2, 900
        rrect(img, (cx - 260, cy - 110, cx + 260, cy + 110), 110, RED if on else CARD2, outline=LINE, width=3)
        kx = cx - 150 + 300 * q
        ImageDraw.Draw(img).ellipse([kx - 95, cy - 95, kx + 95, cy + 95], fill=PURE)
        _padlock(img, kx, cy, 0.38, RED if on else MUTED, 0 if on else 1)
        ctext(img, (cx, cy + 170), "TRADING ACCOUNT FREEZE" if on else "Freeze करो?", F(ANTON if on else POPB, 54), RED if on else WHITE)
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 26), MUTED)



def _inr(v):
    n = str(v)
    if len(n) <= 3: return n
    head, tail, g = n[:-3], n[-3:], []
    while len(head) > 2: g.insert(0, head[-2:]); head = head[:-2]
    if head: g.insert(0, head)
    return ",".join(g) + "," + tail


def _phone(img, x0, y0, x1, y1):
    rrect(img, (x0, y0, x1, y1), 70, WHITE)
    rrect(img, (x0 + 16, y0 + 16, x1 - 16, y1 - 16), 56, CARD)
    rrect(img, ((x0 + x1) / 2 - 70, y0 + 30, (x0 + x1) / 2 + 70, y0 + 56), 13, WHITE)


def sc_balance(img, sp, sc, lt):
    th = sp.wt(sc, sc["hi_word"]); tp = sp.wt(sc, sc["press_word"]); tc = sp.wt(sc, sc["crash_word"]); tr = sp.wt(sc, sc["real_word"])
    jit = (math.sin(lt * 61) * 14 if tc - 0.15 <= lt <= tc + 0.5 else 0)
    _phone(img, 190 + jit, 300, 890 + jit, 1260)
    cx = W / 2 + jit
    ctext(img, (cx, 420), "MY PORTFOLIO", F(POPB, 34), MUTED)
    ctext(img, (cx, 470), "Mutual funds · SIP", F(POPM, 28), MUTED)
    crashed = lt >= tc
    if lt >= th - 0.3:
        p = eo(prog(lt, th - 0.3, 1.0))
        if not crashed:
            txt = "₹" + _inr(int(1270404 * p))
            glow_text(img, (cx, 600), txt, F(ANTON, 116), GREEN, GREEN, 10)
            ctext(img, (cx, 690), "App पर दिखा · +56%", F(POPB, 36), GREEN)
        else:
            q = eo(prog(lt, tc, 0.5))
            ctext(img, (cx, 560), "₹12,70,404", F(ANTON, 70), MUTED)
            ImageDraw.Draw(img).line([(cx - 200, 560), (cx + 200, 560)], fill=RED, width=10)
            glow_text(img, (cx, 680), "₹84,508", F(ANTON, 136), RED, RED, 16, scale=1.4 - 0.4 * q)
    if lt >= tp - 0.1:
        down = lt < tp + 0.25
        bx0, by0 = 290, 820 + (8 if down else 0)
        rrect(img, (bx0, by0, 790, by0 + 120), 60, RED if crashed else GOLD)
        ctext(img, (W / 2 + jit, by0 + 60), "WITHDRAW ₹10 लाख", F(POPB, 42), PURE)
        if tp <= lt < tc:
            for j in range(3):
                a = 0.3 + 0.7 * abs(math.sin(lt * 6 + j))
                ImageDraw.Draw(img).ellipse([W / 2 - 60 + j * 50, 1010, W / 2 - 36 + j * 50, 1034], fill=tuple(int(c * a + 255 * (1 - a)) for c in MUTED))
    if crashed:
        d = ImageDraw.Draw(img); pts = []
        for k in range(8):
            x = 260 + k * 80; y = 1050 + (0 if k < 5 else (k - 4) * 45) + (12 if k % 2 else 0)
            pts.append((x, y))
        n = max(2, int(len(pts) * clamp((lt - tc) / 0.6)))
        d.line(pts[:n], fill=RED, width=10)
    if lt >= tr: _stampbox(img, "REAL CASE", 1180, RED, lt, tr, 64, -6, 480)


def sc_timeline(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 46), WHITE)
    d = ImageDraw.Draw(img); x = 170
    n = len(sc["steps"]); last = -1
    for k, (date, txt, wk, bad) in enumerate(sc["steps"]):
        if lt >= sp.wt(sc, wk) - 0.2: last = k
    if last >= 0:
        y1 = 470 + last * 200
        d.line([(x, 470), (x, y1)], fill=LINE, width=8)
    for k, (date, txt, wk, bad) in enumerate(sc["steps"]):
        tw = sp.wt(sc, wk) - 0.2
        if lt < tw: continue
        p = eback(prog(lt, tw, 0.35)); y = 470 + k * 200; col = RED if bad else GOLD
        r = 26 * p; d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        rrect(img, (230, y - 70, 230 + 730 * p, y + 70), 30, CARD, outline=col if bad else LINE, width=4 if bad else 2)
        if p > 0.6:
            ctext(img, (260, y - 28), date, F(POPB, 28), col, "lm")
            ctext(img, (260, y + 24), txt, F(POPB, 40), RED if bad else WHITE, "lm")
    ctext(img, (W / 2, 1270), sc["foot"], F(POPM, 26), MUTED)


def sc_verdict(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 46), WHITE)
    tg = sp.wt(sc, sc["gavel_word"]); ta = sp.wt(sc, sc["amt_word"]); ti = sp.wt(sc, sc["int_word"]); tp = sp.wt(sc, sc["appeal_word"])
    rrect(img, (110, 400, 970, 1130), 36, CARD, outline=GOLD, width=5)
    ctext(img, (W / 2, 460), "CONSUMER COMMISSION ORDER", F(ANTON, 54), WHITE)
    ctext(img, (W / 2, 515), "Bengaluru (Urban) · 14 Oct 2026", F(POPM, 30), MUTED)
    ImageDraw.Draw(img).line([(170, 560), (910, 560)], fill=LINE, width=3)
    rows = [("Written reply", "45 दिन में नहीं आया", tg - 1.0), ("Refund", "₹11,85,896", ta), ("Interest", "6% p.a. + ₹12,000 costs", ti)]
    for k, (a_, b_, t_) in enumerate(rows):
        if lt < t_ - 0.2: continue
        q = eo(prog(lt, t_ - 0.2, 0.35)); y = 640 + k * 130
        ctext(img, (170, y), a_, F(POPM, 34), MUTED, "lm", alpha=int(255 * q))
        ctext(img, (910, y), b_, F(ANTON if k == 1 else POPB, 64 if k == 1 else 36), GREEN if k == 1 else WHITE, "rm", alpha=int(255 * q))
    if lt >= ti + 0.6: _stampbox(img, "REFUND ORDERED", 1010, GREEN, lt, ti + 0.6, 56, 4, 600)
    if lt >= tp: _stampbox(img, "APPEAL PENDING", 1210, RED, lt, tp, 60, -4, 640)



def _thumb(img, x0, y0, w, h, big, sub, p):
    if p <= 0.01: return
    rrect(img, (x0, y0, x0 + w * p, y0 + h), 26, (24, 32, 58))
    if p < 0.8: return
    rrect(img, (x0 + w - 120, y0 + 18, x0 + w - 20, y0 + 62), 12, RED)
    ctext(img, (x0 + w - 70, y0 + 40), "LIVE", F(POPB, 26), PURE)
    ctext(img, (x0 + 30, y0 + h * 0.42), big, F(ANTON, 76), (60, 220, 140), "lm")
    ctext(img, (x0 + 30, y0 + h * 0.78), sub, F(POPB, 32), PURE, "lm")
    cx, cy = x0 + w - 80, y0 + h - 70
    ImageDraw.Draw(img).polygon([(cx - 20, cy - 26), (cx - 20, cy + 26), (cx + 26, cy)], fill=PURE)


def sc_ytfeed(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(POPB, 46), WHITE)
    scroll = 20 * math.sin(lt * 1.3)
    for k, (big, sub, t0) in enumerate(sc["thumbs"]):
        p = eback(prog(lt, t0, 0.35)); y = 390 + k * 250 + scroll
        _thumb(img, 120, y, 840, 220, big, sub, p)
    tc = sp.wt(sc, sc["course_word"])
    if lt >= tc - 0.1:
        p = eback(prog(lt, tc - 0.1, 0.4))
        tag = Image.new("RGBA", (560, 200), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
        td.rounded_rectangle([6, 6, 554, 194], 30, fill=GOLD + (255,))
        td.text((280, 70), "COURSE ₹4,999", font=F(ANTON, 72), fill=PURE + (255,), anchor="mm")
        td.text((280, 145), "Limited seats! Join Telegram", font=F(POPB, 30), fill=PURE + (255,), anchor="mm")
        tag = tag.rotate(-8, expand=True, resample=Image.BICUBIC)
        sz = (max(1, int(tag.width * p)), max(1, int(tag.height * p)))
        tag = tag.resize(sz); img.alpha_composite(tag, (int(600 - sz[0] / 2), int(880 - sz[1] / 2)))
    tw = sp.wt(sc, sc["why_word"])
    if lt >= tw: _stampbox(img, "फिर course क्यों?", 1210, RED, lt, tw, 58, 4, 640)


def sc_yearday(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(POPB, 46), WHITE)
    tl = sp.wt(sc, sc["loss_word"]); tp = sp.wt(sc, sc["profit_word"]); ta = sp.wt(sc, sc["avg_word"])
    if lt >= tl - 0.3:
        q = eo(prog(lt, tl - 0.3, 1.0))
        rrect(img, (110, 400, 970, 500), 30, CARD2)
        rrect(img, (110, 400, 110 + 860 * 0.877 * q, 500), 30, RED)
        ctext(img, (140, 450), f"{87.7 * q:.1f}% LOSS", F(ANTON, 60), PURE, "lm")
        if lt >= tp - 0.2:
            g = eo(prog(lt, tp - 0.2, 0.6))
            rrect(img, (110 + 860 * 0.877, 400, 110 + 860 * (0.877 + 0.123 * g), 500), 30, GREEN)
            ctext(img, (965, 545), f"{12.3 * g:.1f}% profit", F(POPB, 38), GREEN, "rm")
        ctext(img, (110, 545), "Individual F&O traders · FY26", F(POPM, 28), MUTED, "lm")
    if lt >= tl + 1.5:
        p = eback(prog(lt, tl + 1.5, 0.4))
        rrect(img, (110, 640, 520, 1060), 36, CARD, outline=LINE, width=3, alpha=int(255 * clamp(p)))
        ctext(img, (315, 700), "YOUTUBE", F(ANTON, 50), RED)
        ctext(img, (315, 820), "₹1 LAKH", F(ANTON, 84), WHITE)
        ctext(img, (315, 910), "हर दिन?", F(POPB, 44), WHITE)
        if lt >= ta:
            ImageDraw.Draw(img).line([(150, 860), (480, 830)], fill=RED, width=12)
    if lt >= ta - 0.3:
        p = eback(prog(lt, ta - 0.3, 0.45))
        rrect(img, (560, 640 + (1 - p) * 60, 970, 1060), 36, CARD, outline=GREEN, width=5)
        ctext(img, (765, 700), "SEBI DATA", F(ANTON, 50), GREEN)
        v = int(122000 * eo(prog(lt, ta - 0.3, 1.0)))
        ctext(img, (765, 820), "₹" + _inr(v), F(ANTON, 76), GREEN)
        ctext(img, (765, 910), "पूरे साल में", F(POPB, 44), WHITE)
        ctext(img, (765, 990), "avg · profit-makers", F(POPM, 28), MUTED)
    ctext(img, (W / 2, 1200), sc["foot"], F(POPM, 26), MUTED)


def sc_bigmath(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(POPB, 46), WHITE)
    td = sp.wt(sc, sc["day_word"]); ty = sp.wt(sc, sc["year_word"]); tw = sp.wt(sc, sc["win_word"]); tl = sp.wt(sc, sc["loss_word"])
    if lt >= td - 0.1:
        rrect(img, (110, 390, 970, 560), 36, CARD, outline=GOLD, width=4)
        ctext(img, (W / 2, 445), "₹1 लाख × 250 trading days", F(POPB, 44), WHITE)
        if lt >= ty - 0.3:
            q = eo(prog(lt, ty - 0.3, 0.6))
            glow_text(img, (W / 2, 510), f"= ₹{2.5 * q:.1f} CR / YEAR", F(ANTON, 62), GOLD, GOLD, 8)
    rows = [("₹1–10 CR PROFIT", 1842, tw, GREEN), ("₹1–10 CR LOSS", 13663, tl, RED)]
    for k, (lab, n, t_, col) in enumerate(rows):
        if lt < t_ - 0.4: continue
        q = eo(prog(lt, t_ - 0.4, 1.0)); y = 640 + k * 230
        ctext(img, (110, y), lab, F(POPB, 36), col, "lm")
        rrect(img, (110, y + 40, 970, y + 120), 30, CARD2)
        rrect(img, (110, y + 40, 110 + max(40, 860 * n / 13663 * q), y + 120), 30, col)
        ctext(img, (960, y + 165), f"{int(n * q):,} traders", F(ANTON, 52), col, "rm")
    if lt >= tl + 1.0: _stampbox(img, "हर 1 के सामने 7", 1150, RED, lt, tl + 1.0, 56, -3, 600)
    ctext(img, (W / 2, 1255), sc["foot"], F(POPM, 26), MUTED)


def sc_cherry(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(POPB, 46), WHITE)
    tn = sp.wt(sc, sc["no_word"]); ts = sp.wt(sc, sc["shot_word"]); tp = sp.wt(sc, sc["pct_word"]); tg = sp.wt(sc, sc["green_word"]); th = sp.wt(sc, sc["hide_word"])
    greens = {3, 11, 16}
    if lt >= tn - 0.2: _stampbox(img, "REPORT गलत? नहीं", 420, GREEN, lt, tn - 0.2, 50, -3, 560)
    pick = 11
    for k in range(20):
        r, c = divmod(k, 5); x = 150 + c * 195; y = 520 + r * 150
        t0 = ts + 0.2 + k * 0.05
        if lt < t0: continue
        q = eback(prog(lt, t0, 0.25)); g = k in greens
        a = 255
        if lt >= th and not g: a = int(255 * (1 - 0.85 * eo(prog(lt, th, 0.5))))
        rrect(img, (x - 75 * q, y, x + 75 * q, y + 120), 20, GREEN if g else RED, alpha=a)
        if q > 0.7: ctext(img, (x, y + 60), f"Q{k + 1}", F(POPB, 30), PURE, alpha=a)
    if lt >= tg:
        r, c = divmod(pick, 5); x = 150 + c * 195; y = 520 + r * 150
        d = ImageDraw.Draw(img); m = 18
        for (ax, ay, sx, sy) in ((x - 95, y - 20, 1, 1), (x + 95, y - 20, -1, 1), (x - 95, y + 140, 1, -1), (x + 95, y + 140, -1, -1)):
            d.line([(ax, ay), (ax + 40 * sx, ay)], fill=WHITE, width=8); d.line([(ax, ay), (ax, ay + 40 * sy)], fill=WHITE, width=8)
        fl = 1 - clamp((lt - tg) / 0.25)
        if fl > 0: rrect(img, (0, 0, W, 1920), 0, PURE, alpha=int(160 * fl))
        ctext(img, (x, y - 50), "SCREENSHOT", F(POPB, 28), WHITE)
    if lt >= tp - 0.2:
        q = eo(prog(lt, tp - 0.2, 0.8))
        glow_text(img, (W / 2, 1180), f"{85 * q:.0f}% quarters = LOSS", F(ANTON, 72), RED, RED, 10)
    ctext(img, (W / 2, 1265), sc["foot"], F(POPM, 26), MUTED)


def sc_receipt(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(POPB, 46), WHITE)
    tc = sp.wt(sc, sc["charges_word"]); tk = sp.wt(sc, sc["cost_word"])
    rrect(img, (170, 390, 910, 860), 24, CARD, outline=LINE, width=3)
    ctext(img, (210, 440), "P&L · उदाहरण", F(POPB, 30), MUTED, "lm")
    ctext(img, (210, 520), "Gross P&L", F(POPM, 36), WHITE, "lm"); ctext(img, (870, 520), "+₹40,000", F(ANTON, 56), GREEN, "rm")
    if lt >= tc:
        q = eo(prog(lt, tc, 0.4))
        ctext(img, (210, 610), "Brokerage + STT + GST…", F(POPM, 34), WHITE, "lm", alpha=int(255 * q))
        ctext(img, (870, 610), "−₹46,500", F(ANTON, 56), RED, "rm", alpha=int(255 * q))
        ImageDraw.Draw(img).line([(210, 670), (870, 670)], fill=LINE, width=3)
        if lt >= tc + 0.8:
            q2 = eo(prog(lt, tc + 0.8, 0.4))
            ctext(img, (210, 740), "NET", F(ANTON, 54), WHITE, "lm", alpha=int(255 * q2))
            ctext(img, (870, 740), "−₹6,500", F(ANTON, 70), RED, "rm", alpha=int(255 * q2))
    if lt >= tk - 0.2:
        a = int(255 * eo(prog(lt, tk - 0.2, 0.3)))
        rrect(img, (110, 900, 970, 1000), 30, RED, alpha=a)
        ctext(img, (W / 2, 950), "SEBI: 4.4 लाख traders costs के बाद profit से loss", F(POPB, 32), PURE, alpha=a)
    for k, (txt, wk) in enumerate(sc["chips"]):
        tw = sp.wt(sc, wk)
        if lt < tw - 0.1: continue
        p = eback(prog(lt, tw - 0.1, 0.3)); x = 200 + k * 340 if k < 2 else W / 2; y = 1070 if k < 2 else 1180
        if k == 2: x = W / 2
        else: x = 290 + k * 500
        w2 = (len(txt) * 11 + 40) * p
        rrect(img, (x - w2, y - 42, x + w2, y + 42), 40, CARD2, outline=GOLD, width=3)
        if p > 0.6: ctext(img, (x, y), txt, F(POPB, 34), WHITE)



def sc_tribute(img, sp, sc, lt):
    tn = sp.wt(sc, sc["name_word"]); ty = sp.wt(sc, sc["years_word"])
    a = eo(prog(lt, 0.0, 0.8))
    ctext(img, (W / 2, 420), "IN MEMORY", F(POPB, 40), GOLD, alpha=int(255 * a))
    d = ImageDraw.Draw(img); lw = 300 * eo(prog(lt, 0.3, 0.9))
    d.line([(W / 2 - lw, 470), (W / 2 + lw, 470)], fill=GOLD, width=4)
    if lt >= tn - 0.2:
        q = eo(prog(lt, tn - 0.2, 0.6))
        glow_text(img, (W / 2, 640 + (1 - q) * 30), "WARREN", F(ANTON, 170), WHITE, GOLD, 6)
        glow_text(img, (W / 2, 820 + (1 - q) * 30), "BUFFETT", F(ANTON, 170), WHITE, GOLD, 6)
    if lt >= ty - 0.2:
        q = eo(prog(lt, ty - 0.2, 0.6))
        ctext(img, (W / 2, 990), "1930 – 2026", F(ANTON, 96), GOLD, alpha=int(255 * q))
        ctext(img, (W / 2, 1090), "The Oracle of Omaha", F(POPM, 46), MUTED, alpha=int(255 * q))
        # candle
        cx, cy = W / 2, 1250
        rrect(img, (cx - 22, cy, cx + 22, cy + 110), 8, CARD2, outline=LINE, width=3)
        fl = 1 + 0.08 * math.sin(lt * 9)
        d.ellipse([cx - 16 * fl, cy - 58 * fl, cx + 16 * fl, cy - 4], fill=GOLD)
        d.ellipse([cx - 7, cy - 34, cx + 7, cy - 8], fill=(255, 236, 190))


def sc_growth(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    ta = sp.wt(sc, sc["a_word"]); tb = sp.wt(sc, sc["b_word"]); tc = sp.wt(sc, sc["c_word"])
    if lt >= ta - 0.2:
        q = eback(prog(lt, ta - 0.2, 0.4))
        rrect(img, (W / 2 - 300 * q, 410, W / 2 + 300 * q, 520), 50, CARD, outline=GOLD, width=4)
        if q > 0.6: ctext(img, (W / 2, 465), "$10,000 invested · end 1964", F(POPB, 40), WHITE)
    base = 1200; maxh = 520
    for k, (lab, val, t_, col, txt) in enumerate([("BERKSHIRE", 696.7, tb, GOLD, "≈ $697M"), ("S&P 500", 5.0, tc, MUTED, "≈ $5M")]):
        if lt < t_ - 0.4: continue
        p = eo(prog(lt, t_ - 0.4, 1.2)); x = 330 + k * 420
        h = maxh * (val / 696.7) * p + 14
        rrect(img, (x - 110, base - h, x + 110, base), 20, col)
        ctext(img, (x, base + 50), lab, F(ANTON, 48), col)
        ctext(img, (x, base - h - 50), txt.replace("≈ ", "~"), F(ANTON, 64), col, alpha=int(255 * clamp(p * 1.3)))
    ctext(img, (W / 2, 1330), sc["foot"], F(POPM, 28), MUTED)


def sc_giving(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 48), WHITE)
    ts = sp.wt(sc, sc["simple_word"]); tg = sp.wt(sc, sc["give_word"])
    d = ImageDraw.Draw(img)
    if lt >= ts - 0.3:
        q = eo(prog(lt, ts - 0.3, 0.6)); cx, cy = W / 2, 640
        pts = [(cx - 160, cy), (cx, cy - 130), (cx + 160, cy)]
        d.line(pts, fill=GOLD, width=12, joint="curve")
        rrect(img, (cx - 130, cy, cx + 130, cy + 190), 10, CARD, outline=GOLD, width=8)
        rrect(img, (cx - 35, cy + 80, cx + 35, cy + 190), 8, GOLD)
        ctext(img, (cx, cy + 250), "Simple life · Same Omaha home", F(POPB, 40), WHITE, alpha=int(255 * q))
    if lt >= tg - 0.3:
        q = eo(prog(lt, tg - 0.3, 1.2))
        glow_text(img, (W / 2, 1060), f"${66 * q:.0f}B+", F(ANTON, 150), GOLD, GOLD, 10)
        ctext(img, (W / 2, 1180), "worth of stock given to charity", F(POPB, 40), WHITE, alpha=int(255 * q))


def _shake(lt, t0, amp=18, dur=0.45):
    if lt < t0 or lt > t0 + dur: return 0, 0
    k = 1 - (lt - t0) / dur
    return math.sin(lt * 90) * amp * k, math.cos(lt * 77) * amp * 0.6 * k


def _glitch(img, xy, txt, font, col, lt, t0, amp=14):
    g = max(0.0, 1 - (lt - t0) / 0.35) if lt >= t0 else 1
    dx = amp * g * math.sin(lt * 60)
    if g > 0.05:
        ctext(img, (xy[0] - dx, xy[1]), txt, font, RED, alpha=int(150 * g))
        ctext(img, (xy[0] + dx, xy[1] + 3), txt, font, GOLD, alpha=int(150 * g))
    ctext(img, xy, txt, font, col)


def sc_candlestorm(img, sp, sc, lt):
    tl = sp.wt(sc, sc["loss_word"]); ts = sp.wt(sc, sc["style_word"]); tg = sp.wt(sc, sc["strategy_word"])
    sx, sy = _shake(lt, tl, 22)
    d = ImageDraw.Draw(img)
    rrect(img, (90 + sx, 300 + sy, 990 + sx, 1000 + sy), 34, CARD, outline=LINE, width=3)
    ctext(img, (180 + sx, 345 + sy), "1m", F(ANTON, 40), RED, "lm")
    rng = np.random.default_rng(5); price = 650.0; vals = []
    for i in range(120):
        o = price; c = o + rng.normal(0, 22); vals.append((o, c)); price = min(900, max(420, c))
    off = (lt * 18) % 1.0; start = int(lt * 18)
    for j in range(34):
        i = (start + j) % 120; o, c = vals[i]; x = 130 + (j - off) * 25 + sx
        if x > 960: continue
        up = c < o; col = GREEN if up else RED
        y0, y1 = sorted((o, c)); y1 = max(y1, y0 + 6)
        d.line([(x, y0 - 18 + sy), (x, y1 + 18 + sy)], fill=col, width=3)
        d.rectangle([x - 8, y0 + sy, x + 8, y1 + sy], fill=col)
    # spinning clock
    cx, cy, r = 880 + sx, 380 + sy, 46
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE, width=6)
    a = lt * 9; d.line([(cx, cy), (cx + r * 0.8 * math.sin(a), cy - r * 0.8 * math.cos(a))], fill=RED, width=6)
    d.line([(cx, cy), (cx + r * 0.5 * math.sin(a / 12), cy - r * 0.5 * math.cos(a / 12))], fill=WHITE, width=6)
    if lt >= tl:
        fl = max(0, 1 - (lt - tl) / 0.25)
        if fl > 0: rrect(img, (90, 300, 990, 1000), 34, RED, alpha=int(90 * fl))
        _stampbox(img, "LOSS?", 660, RED, lt, tl, 110, -8, 520)
    if lt >= tg - 0.1:
        q = eo(prog(lt, tg - 0.1, 0.3))
        ctext(img, (W / 2, 1090), "Strategy?", F(POPB, 52), MUTED, alpha=int(255 * q))
        if lt >= tg + 0.3: d.line([(380, 1092), (380 + 320 * eo(prog(lt, tg + 0.3, 0.25)), 1092)], fill=RED, width=8)
    if lt >= ts - 0.15:
        q = eback(prog(lt, ts - 0.15, 0.4))
        _glitch(img, (W / 2, 1220), "TRADING STYLE!", F(ANTON, int(96 * (0.7 + 0.3 * q))), WHITE, lt, ts - 0.15, 20)


def sc_meter80(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 46), WHITE)
    tn = sp.wt(sc, sc["n_word"]); tp = sp.wt(sc, sc["pct_word"])
    sx, sy = _shake(lt, tp + 0.9, 16)
    cx, cy, R = W / 2 + sx, 860 + sy, 330
    d = ImageDraw.Draw(img)
    for k in range(60):
        a0 = 180 + k * 3; col = GREEN if k < 20 else (GOLD if k < 40 else RED)
        d.arc([cx - R, cy - R, cx + R, cy + R], a0, a0 + 2.4, fill=col, width=46)
    if lt >= tn - 0.2:
        q = eo(prog(lt, tn - 0.2, 0.8))
        rrect(img, (W / 2 - 230, 420, W / 2 + 230, 520), 50, CARD2, outline=GOLD, width=4)
        ctext(img, (W / 2, 470), f"{int(500 * q)}+ trades / साल", F(POPB, 44), WHITE)
    v = 0.0
    if lt >= tp - 0.5:
        v = 0.8 * eback(prog(lt, tp - 0.5, 1.1)) + 0.01 * math.sin(lt * 30) * (lt > tp + 0.6)
    ang = math.radians(180 + 180 * v)
    d.line([(cx, cy), (cx + (R - 40) * math.cos(ang), cy + (R - 40) * math.sin(ang))], fill=WHITE, width=14)
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=WHITE)
    if lt >= tp - 0.5:
        glow_text(img, (W / 2 + sx, 1010 + sy), f"{int(round(100 * min(v, 0.8)))}%", F(ANTON, 170), RED, RED, 14)
        ctext(img, (W / 2, 1150), "LOSS में (FY23 · equity cash intraday)", F(POPB, 40), WHITE, alpha=int(255 * clamp(v / 0.8)))
    ctext(img, (W / 2, 1250), sc["foot"], F(POPM, 26), MUTED)


def _icon_bolt(d, cx, cy, s, col):
    d.polygon([(cx + 10 * s, cy - 60 * s), (cx - 30 * s, cy + 8 * s), (cx - 2 * s, cy + 8 * s), (cx - 12 * s, cy + 60 * s), (cx + 32 * s, cy - 10 * s), (cx + 4 * s, cy - 10 * s)], fill=col)
def _icon_sun(d, cx, cy, s, col):
    d.ellipse([cx - 26 * s, cy - 26 * s, cx + 26 * s, cy + 26 * s], fill=col)
    for k in range(8):
        a = k * math.pi / 4; d.line([(cx + 36 * s * math.cos(a), cy + 36 * s * math.sin(a)), (cx + 54 * s * math.cos(a), cy + 54 * s * math.sin(a))], fill=col, width=int(8 * s))
def _icon_wave(d, cx, cy, s, col):
    pts = [(cx - 60 * s + i * 4 * s, cy + 22 * s * math.sin(i / 30 * 2 * math.pi)) for i in range(31)]
    d.line(pts, fill=col, width=int(10 * s), joint="curve")


def sc_styles3(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    d = ImageDraw.Draw(img)
    items = [("SCALPER", "seconds – minutes", _icon_bolt, RED, sc["s1"]), ("INTRADAY", "same day", _icon_sun, GOLD, sc["s2"]), ("SWING", "days – weeks", _icon_wave, GREEN, sc["s3"])]
    for k, (name, tf, ic, col, wk) in enumerate(items):
        ta = sp.wt(sc, wk) - 0.15
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.35)); y = 440 + k * 270
        x0 = 110 + (1 - clamp(p)) * (-700 if k % 2 == 0 else 700)
        sx, sy = _shake(lt, ta + 0.3, 10, 0.3)
        rrect(img, (x0 + sx, y + sy, x0 + 860 + sx, y + 230 + sy), 34, CARD, outline=col, width=5)
        ic(d, x0 + 120 + sx, y + 115 + sy, 1.2, col)
        ctext(img, (x0 + 240 + sx, y + 85 + sy), name, F(ANTON, 80), WHITE, "lm")
        ctext(img, (x0 + 240 + sx, y + 165 + sy), tf, F(POPB, 40), col, "lm")
        for j in range(4):  # speed lines
            ln = (1 - clamp(p)) * 300
            if ln > 5: d.line([(x0 + 870, y + 50 + j * 40), (x0 + 870 + ln, y + 50 + j * 40)], fill=col, width=4)


def sc_screentime(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    d = ImageDraw.Draw(img)
    rows = [("SCALPER", "पूरा दिन", 1.0, RED, sc["w1"]), ("INTRADAY", "4–5 घंटे", 0.6, GOLD, sc["w2"]), ("SWING", "कम", 0.15, GREEN, sc["w3"])]
    for k, (name, lab, frac, col, wk) in enumerate(rows):
        ta = sp.wt(sc, wk) - 0.3
        y = 460 + k * 250
        ctext(img, (110, y), name, F(ANTON, 56), WHITE, "lm")
        rrect(img, (110, y + 50, 970, y + 130), 40, CARD2)
        if lt >= ta:
            p = eo(prog(lt, ta, 1.0)); w = 860 * frac * p
            rrect(img, (110, y + 50, 110 + max(80, w), y + 130), 40, col)
            cx, cy = 110 + max(80, w) - 40, y + 90
            d.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=PURE, outline=col, width=5)
            a = lt * 8; d.line([(cx, cy), (cx + 18 * math.sin(a), cy - 18 * math.cos(a))], fill=col, width=5)
            ctext(img, (970, y), lab, F(POPB, 44), col, "rm", alpha=int(255 * p))
    ctext(img, (W / 2, 1240), sc["foot"], F(POPM, 28), MUTED)


def sc_office(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    tx = sp.wt(sc, sc["x_word"]); tsr = sp.wt(sc, sc["stress_word"]); tm = sp.wt(sc, sc["mist_word"])
    d = ImageDraw.Draw(img)
    # office laptop + meeting
    rrect(img, (300, 420, 780, 720), 20, CARD, outline=WHITE, width=6)
    rrect(img, (230, 720, 850, 750), 10, WHITE)
    ctext(img, (540, 520), "MEETING", F(ANTON, 56), WHITE); ctext(img, (540, 600), "10:00 – 6:00", F(POPB, 40), MUTED)
    for k, (name, col) in enumerate([("SCALPING", RED), ("INTRADAY", GOLD)]):
        x = 300 + k * 480; y = 860
        rrect(img, (x - 200, y - 60, x + 200, y + 60), 30, CARD2, outline=col, width=4)
        ctext(img, (x, y), name, F(ANTON, 60), WHITE)
        if lt >= tx + k * 0.15:
            q = eback(prog(lt, tx + k * 0.15, 0.3)); s = 70 * q
            d.line([(x - s, y - s), (x + s, y + s)], fill=RED, width=16); d.line([(x - s, y + s), (x + s, y - s)], fill=RED, width=16)
    for k, (lab, t_) in enumerate([("STRESS", tsr), ("MISTAKES", tm)]):
        if lt < t_ - 0.1: continue
        q = eback(prog(lt, t_ - 0.1, 0.35)); x = 300 + k * 480; y = 1080
        sx, sy = _shake(lt, t_, 10, 0.35)
        rrect(img, (x - 210 * q + sx, y - 70 + sy, x + 210 * q + sx, y + 70 + sy), 35, RED)
        if q > 0.6:
            ctext(img, (x - 30 + sx, y + sy), lab, F(ANTON, 62), PURE)
            ax = x + 140 + sx
            d.polygon([(ax, y - 40 + sy), (ax - 26, y + sy), (ax + 26, y + sy)], fill=PURE); d.rectangle([ax - 9, y + sy, ax + 9, y + 40 + sy], fill=PURE)

# ---------------------------------------------------------------- daily reference levels (pivot ladder)
def _fmt_lv(v): return f"{int(v + 0.5):,}"


def sc_lvhook(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["kick"], F(POPB, 48), GOLD)
    a = eback(prog(lt, 0.05, 0.45))
    glow_text(img, (W / 2, 500), sc["l1"], F(POPB, 120), WHITE, ACC, 18, scale=0.6 + 0.4 * a)
    ti = sp.wt(sc, sc["idx_word"])
    if lt >= ti - 0.1:
        q = eback(prog(lt, ti - 0.1, 0.4))
        glow_text(img, (W / 2, 660), sc["l2"], F(ANTON, 130), GOLD, GOLD, 18, scale=0.6 + 0.4 * q)
    tr = sp.wt(sc, sc["ref_word"])
    for k, (n, lab, col) in enumerate((("2", "RESISTANCE", RED), ("2", "SUPPORT", GREEN))):
        if lt < tr - 0.1 + k * 0.25: continue
        q = eback(prog(lt, tr - 0.1 + k * 0.25, 0.4)); x = 300 + k * 480; y = 920
        rrect(img, (x - 200 * q, y - 140 * q, x + 200 * q, y + 140 * q), 36, CARD, outline=col, width=5)
        if q > 0.6:
            ctext(img, (x, y - 30), n, F(ANTON, 150), col)
            ctext(img, (x, y + 90), lab, F(POPB, 40), WHITE)
    ts = sp.wt(sc, sc["save_word"])
    if lt >= ts - 0.1: _stampbox(img, sc["stamp"], 1200, GOLD, lt, ts - 0.1, 60, -4, 640)


def sc_ladder(img, sp, sc, lt):
    ctext(img, (W / 2, 320), sc["title"], F(ANTON, 88), WHITE)
    ctext(img, (W / 2, 405), sc["sub"], F(POPB, 34), MUTED)
    lv = sc["levels"]; order = ["R2", "R1", "P", "S1", "S2"]
    y0, y1 = 500, 1150; vals = [lv[k] for k in order]; hi, lo = max(vals), min(vals); pad = (hi - lo) * 0.1
    Y = lambda v: y1 - (y1 - y0) * (v - lo + pad) / (hi - lo + 2 * pad)
    d = ImageDraw.Draw(img)
    rrect(img, (90, y0 - 50, 990, y1 + 50), 34, CARD, outline=LINE, width=3)
    for k in order:
        ta = sp.wt(sc, sc["words_at"][k])
        if lt < ta - 0.15: continue
        q = eo(prog(lt, ta - 0.15, 0.45)); pop = eback(prog(lt, ta - 0.15, 0.35))
        col = RED if k[0] == "R" else GREEN if k[0] == "S" else GOLD
        y = Y(lv[k]); x_end = 130 + (950 - 130) * q
        d.rounded_rectangle([130, y - 4, x_end, y + 4], 4, fill=col)
        lab = "PIVOT" if k == "P" else k
        bw = 90 if k != "P" else 120
        rrect(img, (150, y - 34 - 30, 150 + bw * 2 * pop, y + 34 - 30), 22, col)
        if pop > 0.6:
            ctext(img, (150 + bw, y - 30), lab, F(POPB, 34), PILLTXT if k != "P" else PILLTXT)
            kind = "" if k == "P" else ("Resistance" if k[0] == "R" else "Support")
            ctext(img, (150 + bw * 2 + 22, y - 30), kind, F(POPB, 28), col, "lm")
            glow_text(img, (800, y - 32), _fmt_lv(lv[k]), F(ANTON, 76), WHITE, col, 8, scale=0.85 + 0.15 * pop)
    ctext(img, (W / 2, 1255), sc["foot"], F(POPM, 24), MUTED)


def _ic_x(d, x, y, col): d.line([(x - 22, y - 22), (x + 22, y + 22)], fill=PURE, width=11); d.line([(x - 22, y + 22), (x + 22, y - 22)], fill=PURE, width=11)
def _ic_bang(d, x, y, col): d.rounded_rectangle([x - 7, y - 30, x + 7, y + 10], 6, fill=PURE); d.ellipse([x - 8, y + 18, x + 8, y + 34], fill=PURE)
def _ic_tick(d, x, y, col): d.line([(x - 24, y + 2), (x - 6, y + 22), (x + 26, y - 20)], fill=PURE, width=11, joint="curve")


def sc_rules3(img, sp, sc, lt):
    ctext(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE)
    d = ImageDraw.Draw(img)
    for k, (t1, t2, wk) in enumerate(sc["rows"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.15: continue
        p = eback(prog(lt, ta - 0.15, 0.4)); y = 540 + k * 250; x = (1 - p) * 900
        col = (RED, GOLD, GREEN)[k]
        sx, sy = _shake(lt, ta, 10, 0.3) if k == 1 else (0, 0)
        rrect(img, (100 + x + sx, y - 100 + sy, 980 + x + sx, y + 100 + sy), 38, CARD, outline=col, width=5)
        cx = 200 + x + sx; d.ellipse([cx - 52, y - 52 + sy, cx + 52, y + 52 + sy], fill=col)
        (_ic_x, _ic_bang, _ic_tick)[k](d, cx, y + sy, col)
        ctext(img, (290 + x + sx, y - 25 + sy), t1, F(POPB, 46), WHITE, "lm")
        ctext(img, (290 + x + sx, y + 40 + sy), t2, F(POPM, 28), MUTED, "lm")


_BTCPTS = [(0.00, 126080), (0.06, 111000), (0.12, 104000), (0.19, 93470), (0.24, 87508), (0.34, 96000), (0.45, 84000),
           (0.56, 90000), (0.67, 80000), (0.78, 86000), (0.88, 77004), (0.95, 59818), (1.00, 51013)]


def _btc_xy(u, x0, x1, y0, y1, lo=45000, hi=130000):
    for (ua, pa), (ub, pb) in zip(_BTCPTS, _BTCPTS[1:]):
        if ua <= u <= ub:
            q = (u - ua) / (ub - ua); p = pa + (pb - pa) * q
            p += 1800 * math.sin(u * 140) * math.sin(u * 37) * (0 if u > 0.94 else 1)
            break
    else: p = _BTCPTS[-1][1]
    return x0 + (x1 - x0) * u, y1 - (p - lo) / (hi - lo) * (y1 - y0), p


def _btc_coin(img, cx, cy, r, alpha=255):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD + (alpha,), outline=WHITE + (alpha,), width=max(2, r // 12))
    d.text((cx, cy + 2), "B", font=F(ANTON, int(r * 1.3)), fill=PURE + (alpha,), anchor="mm")
    for k in (-1, 1): d.line([(cx + k * r * 0.14, cy - r * 0.78), (cx + k * r * 0.14, cy + r * 0.78)], fill=PURE + (alpha,), width=max(2, r // 14))
    img.alpha_composite(lay)


def sc_btcchart(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pct_word"]); tdy = sp.wt(sc, sc["day_word"])
    sx, sy = _shake(lt, tdy, 20); s2x, s2y = _shake(lt, tp, 12)
    sx += s2x; sy += s2y
    x0, x1, y0, y1 = 150, 960, 520, 1180
    rrect(img, (80 + sx, 300 + sy, 1000 + sx, 1260 + sy), 36, CARD, outline=LINE, width=3)
    _btc_coin(img, 160 + sx, 380 + sy, 46)
    ctext(img, (225 + sx, 362 + sy), "BITCOIN · USD", F(POPB, 30), MUTED, "lm")
    draw = eo(prog(lt, 0.15, 2.4))
    _, _, pnow = _btc_xy(draw, x0, x1, y0, y1)
    ctext(img, (225 + sx, 412 + sy), f"${pnow:,.0f}", F(ANTON, 62), RED if draw > 0.5 else WHITE, "lm")
    d = ImageDraw.Draw(img)
    for lv in (60000, 90000, 120000):
        yy = y1 - (lv - 45000) / 85000 * (y1 - y0)
        for xx in range(x0, x1, 26): d.line([(xx + sx, yy + sy), (xx + 12 + sx, yy + sy)], fill=LINE, width=2)
        ctext(img, (x1 + 8 + sx, yy + sy), f"{lv // 1000}K", F(POPB, 22), MUTED, "lm")
    n = max(2, int(220 * draw)); pts = [_btc_xy(i / 220, x0, x1, y0, y1)[:2] for i in range(n)]
    pts = [(x + sx, y + sy) for x, y in pts]
    poly = pts + [(pts[-1][0], y1 + sy), (pts[0][0], y1 + sy)]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon(poly, fill=RED + (40,)); img.alpha_composite(lay)
    d = ImageDraw.Draw(img); d.line(pts, fill=RED, width=7, joint="curve")
    hx, hy = pts[-1]; pr = 14 + 6 * math.sin(lt * 8)
    d.ellipse([hx - pr, hy - pr, hx + pr, hy + pr], fill=RED, outline=PURE, width=3)
    px, py = pts[0]
    d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=GOLD)
    ctext(img, (px + 30, py - 4), "PEAK $126K · OCT 2025", F(POPB, 26), GOLD, "lm")
    ctext(img, (x0 + sx, y1 + 38 + sy), "OCT 2025", F(POPB, 22), MUTED, "lm")
    ctext(img, (x1 + sx, y1 + 38 + sy), "3 DEC 2026", F(POPB, 22), MUTED, "rm")
    if lt >= tp - 0.1:
        _stampbox(img, "-57%", 700, RED, lt, tp - 0.1, 120, -6, 380)
    if lt >= tdy - 0.1:
        q = eback(prog(lt, tdy - 0.1, 0.35))
        rrect(img, (600 + sx, 860 + sy, 960 + sx, 990 + sy), 26, RED, alpha=int(255 * clamp(q)))
        ctext(img, (780 + sx, 925 + sy), "1 DAY: ~-13%", F(ANTON, int(54 * (0.6 + 0.4 * q))), PURE)
    ctext(img, (W / 2, 1300), "Key points: Fortune / FXStreet price data · path between them simplified", F(POPM, 22), MUTED)


def sc_quantum(img, sp, sc, lt):
    tq = sp.wt(sc, sc["q_word"]); tn = sp.wt(sc, sc["nsa_word"]); tpn = sp.wt(sc, sc["panic_word"]); tpr = sp.wt(sc, sc["proof_word"])
    glow_text(img, (W / 2, 330), "धक्का 1 · QUANTUM SCARE", F(POPB, 50), WHITE, GOLD, 8)
    sx, sy = _shake(lt, tpn, 24, 0.6)
    cx, cy = W / 2 + sx, 800 + sy
    if lt >= tpn and lt < tpr:
        fl = 0.5 + 0.5 * math.sin(lt * 14)
        rrect(img, (60, 420, 1020, 1280), 40, RED, alpha=int(40 * fl))
    _padlock(img, cx, cy - 60, 1.0, GOLD if lt < tpn else (GREEN if lt >= tpr else RED), 0.0)
    _btc_coin(img, cx, cy + 60, 62)
    d = ImageDraw.Draw(img)
    if tpn <= lt < tpr + 0.3:
        a = int(255 * (1 - prog(lt, tpr, 0.3)))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        for seg in ([(cx - 40, cy - 30), (cx - 10, cy + 20), (cx - 50, cy + 70), (cx - 20, cy + 140)], [(cx + 60, cy - 10), (cx + 30, cy + 50), (cx + 80, cy + 110)]):
            ld.line(seg, fill=INK + (a,), width=7)
        img.alpha_composite(lay)
        for k in range(3):
            ang = lt * 2 + k * 2.1
            ctext(img, (cx + 300 * math.cos(ang), cy - 40 + 160 * math.sin(ang)), "?", F(ANTON, 110), RED, alpha=a)
    if lt >= tq - 0.2 and lt < tn:
        q = eo(prog(lt, tq - 0.2, 0.3))
        ctext(img, (W / 2, 470), "AI + QUANTUM computer = encryption खतरा?", F(POPB, 36), MUTED, alpha=int(255 * q))
    if lt >= tn - 0.2:
        q = eback(prog(lt, tn - 0.2, 0.4)); y = 420 + (1 - clamp(q)) * -150
        rrect(img, (110, y, 970, y + 120), 30, CARD, outline=LINE, width=3)
        rrect(img, (140, y + 25, 210, y + 95), 18, INK)
        ctext(img, (175, y + 60), "!", F(ANTON, 52), GOLD)
        ctext(img, (240, y + 42), "US NSA · security alert", F(POPB, 28), MUTED, "lm")
        ctext(img, (240, y + 86), "\"Post-quantum upgrade तेज़ करो\"", F(POPB, 32), WHITE, "lm")
    if lt >= tpr - 0.1:
        _stampbox(img, "NO PUBLIC PROOF", 1150, GREEN, lt, tpr - 0.1, 76, -4, 760)
        ctext(img, (W / 2, 1270), "कि Bitcoin की cryptography टूटी है", F(POPB, 32), GZTXT)


def sc_dominoes(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), sc["title"], F(POPB, 50), WHITE, GOLD, 8)
    items = sc["items"]; base = 1060; d = ImageDraw.Draw(img)
    d.rounded_rectangle([70, base, 1010, base + 16], 8, fill=LINE)
    for k, (lab, val, wk) in enumerate(items):
        ta = -1 if wk < 0 else sp.wt(sc, wk)
        f = 1.0 if wk < 0 else (eo(prog(lt, ta, 0.45)) if lt >= ta else 0)
        last = k == len(items) - 1
        ang = (50 if last else 32) * f; x = 100 + k * 200; w_, h_ = 110, 330
        rad = math.radians(ang)
        D = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); dd = ImageDraw.Draw(D)
        col = RED if f > 0.5 else GOLD
        dd.rounded_rectangle([0, 0, w_ - 1, h_ - 1], 22, fill=CARD + (255,), outline=col + (255,), width=8)
        L = Image.new("RGBA", (h_, w_), (0, 0, 0, 0)); ImageDraw.Draw(L).text((h_ / 2, w_ / 2), lab, font=F(ANTON, 44), fill=col + (255,), anchor="mm")
        D.alpha_composite(L.rotate(90, expand=True))
        R = D.rotate(-ang, expand=True, resample=Image.BICUBIC)
        # bottom-right pivot: compute where the pivot lands after rotation about center
        px, py = w_ / 2, h_ / 2
        vx, vy = w_ / 2, h_ / 2  # pivot relative to center
        rx = vx * math.cos(rad) - vy * math.sin(rad); ry = vx * math.sin(rad) + vy * math.cos(rad)
        pivx, pivy = x + w_, base
        img.alpha_composite(R, (int(pivx - rx - R.width / 2), int(pivy - ry - R.height / 2)))
        if f > 0.6:
            q = eback(prog(lt, max(ta, 0) + 0.25, 0.35)) if wk >= 0 else 1
            ctext(img, (x + 60, base + 80), val, F(POPB, int(46 * (0.6 + 0.4 * clamp(q)))), RED)
    tb = sp.wt(sc, sc["buyer_word"])
    if lt >= tb - 0.2:
        _stampbox(img, "ज़्यादातर BUYERS (LONGS) साफ़", 1250, RED, lt, tb - 0.2, 46, -3, 820)


def sc_btcladder(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "अब आगे क्या? · LEVELS", F(POPB, 50), WHITE, GOLD, 8)
    x0, x1, y0, y1 = 150, 930, 430, 1230
    lo, hi = 47000, 63000
    def Y(p): return y1 - (p - lo) / (hi - lo) * (y1 - y0)
    rrect(img, (90, 400, 990, 1260), 36, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    for lv, lab, col, wk in sc["levels"]:
        ta = sp.wt(sc, wk); col = tuple(col)
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.5)); y = Y(lv); xe = x0 + (x1 - x0) * q
        d.line([(x0, y), (xe, y)], fill=col, width=8)
        rrect(img, (x0, y - 70, x0 + 440, y - 14), 16, col, alpha=int(255 * q))
        ctext(img, (x0 + 16, y - 42), f"${lv // 1000}K · {lab}", F(POPB, 30), PURE, "lm", alpha=int(255 * q))
        if lt < ta + 0.5:
            pr = 30 * (1 - prog(lt, ta, 0.5)); d.ellipse([xe - pr, y - pr, xe + pr, y + pr], outline=col, width=4)
    # price ball bobbing near 51.4K
    p = 51400 + 700 * math.sin(lt * 2.2) + 300 * math.sin(lt * 5.3)
    bx, by = 800, Y(p)
    for k in range(1, 3):
        tx = 800 - k * 90; tp = 51400 + 700 * math.sin((lt - k * 0.25) * 2.2)
        d.ellipse([tx - 6, Y(tp) - 6, tx + 6, Y(tp) + 6], fill=MUTED)
    _btc_coin(img, bx, by, 40)
    ctext(img, (bx + 52, by), "~$51K", F(ANTON, 38), WHITE, "lm")
    tf = sp.wt(sc, sc["fed_word"])
    if lt >= tf - 0.2:
        q = eback(prog(lt, tf - 0.2, 0.4)); s = 0.6 + 0.4 * clamp(q) + 0.04 * math.sin(lt * 9)
        cw, ch = 300 * s, 200 * s; cx, cy = 760, 760
        rrect(img, (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), 26, PAGE, outline=RED, width=6)
        rrect(img, (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy - ch / 2 + 60 * s), 26, RED)
        ctext(img, (cx, cy - ch / 2 + 30 * s), "FED", F(ANTON, int(40 * s)), PURE)
        ctext(img, (cx, cy + 30 * s), "9 DEC", F(ANTON, int(78 * s)), INK)


def _rbi_bank(img, cx, cy, s, col, label):
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 90 * s, cy - 40 * s), (cx, cy - 95 * s), (cx + 90 * s, cy - 40 * s)], fill=col)
    for k in range(4):
        x = cx - 60 * s + k * 40 * s; d.rectangle([x - 9 * s, cy - 32 * s, x + 9 * s, cy + 40 * s], fill=col)
    d.rectangle([cx - 95 * s, cy + 42 * s, cx + 95 * s, cy + 58 * s], fill=col)
    ctext(img, (cx, cy + 95 * s), label, F(POPB, int(34 * s)), WHITE)


def sc_ratejump(img, sp, sc, lt):
    tj = sp.wt(sc, sc["jump_word"]); t6 = sp.wt(sc, sc["six_word"]); te = sp.wt(sc, sc["exp_word"])
    sx, sy = _shake(lt, tj, 18)
    ctext(img, (W / 2, 330), "RBI REPO RATE", F(ANTON, 70), WHITE)
    v = 5.50 + 0.50 * eo(prog(lt, tj, 1.0)) if lt >= tj else 5.50
    col = RED if lt >= tj else WHITE
    glow_text(img, (W / 2 + sx, 470 + sy), f"{v:.2f}%", F(ANTON, 170), col, RED if lt >= tj else GOLD, 10)
    if lt >= tj:
        q = eback(prog(lt, tj, 0.4))
        rrect(img, (W / 2 - 150 + sx, 580 + sy, W / 2 + 150 + sx, 650 + sy), 30, RED, alpha=int(255 * clamp(q)))
        ctext(img, (W / 2 + sx, 615 + sy), "+0.50% HIKE", F(ANTON, 46), PURE)
    # step history
    hist = sc["hist"]; x0, x1, y0, y1 = 140, 940, 760, 1050
    rrect(img, (90, 690, 990, 1110), 32, CARD, outline=LINE, width=3)
    def Y(r): return y1 - (r - 5.0) / 1.2 * (y1 - y0)
    d = ImageDraw.Draw(img); n = len(hist); seg = (x1 - x0) / n
    reveal = eo(prog(lt, 0.2, 2.0))
    for i, (lab, r) in enumerate(hist):
        if i / n > reveal: break
        last = i == n - 1
        if last and lt < tj: r = hist[i - 1][1]
        xa, xb = x0 + i * seg, x0 + (i + 1) * seg
        c = RED if last and lt >= tj else (GREEN if r < 5.5 else GOLD)
        d.line([(xa + 6, Y(r)), (xb - 6, Y(r))], fill=c, width=12)
        if i: d.line([(xa + 6, Y(hist[i - 1][1] if not (last and lt < tj) else r)), (xa + 6, Y(r))], fill=LINE, width=4)
        ctext(img, ((xa + xb) / 2, Y(r) - 30), f"{r:.2f}", F(POPB, 28), c)
        ctext(img, ((xa + xb) / 2, y1 + 30), lab, F(POPB, 24), MUTED)
    if lt >= te - 0.2:
        q = eo(prog(lt, te - 0.2, 0.5)); by = 1140
        for k, (lab, val, c) in enumerate([("EXPECTED", 0.25, MUTED), ("ACTUAL", 0.50, RED)]):
            y = by + k * 80; w_ = 560 * val / 0.5 * q
            ctext(img, (110, y + 30), lab, F(POPB, 30), c, "lm")
            rrect(img, (330, y + 8, 330 + max(20, w_), y + 54), 16, c)
            ctext(img, (350 + max(20, w_), y + 31), f"+{val:.2f}%", F(ANTON, 38), c, "lm")


def sc_pipeline(img, sp, sc, lt):
    tc = sp.wt(sc, sc["costly_word"]); tb = sp.wt(sc, sc["bank_word"]); tl = sp.wt(sc, sc["loan_word"])
    glow_text(img, (W / 2, 330), "REPO RATE = ?", F(ANTON, 76), WHITE, GOLD, 8)
    hot1 = lt >= tc; hot2 = lt >= tb; hot3 = lt >= tl
    _rbi_bank(img, 230, 560, 1.0, WHITE if not hot1 else RED, "RBI")
    _rbi_bank(img, 850, 560, 1.0, WHITE if not hot2 else RED, "BANK")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([330, 590, 750, 620], 15, fill=(RED if hot1 else GOLD))
    for k in range(4):
        u = (lt * 0.5 + k / 4) % 1; x = 340 + 400 * u
        d.ellipse([x - 22, 583, x + 22, 627], fill=GOLD, outline=PURE, width=3)
    ctext(img, (540, 545), "REPO 6%" if hot1 else "REPO 5.5%", F(ANTON, 44), RED if hot1 else GOLD)
    # down pipe to you
    d.rounded_rectangle([835, 700, 865, 960], 15, fill=(RED if hot2 else GOLD))
    for k in range(3):
        u = (lt * 0.5 + k / 3) % 1; y = 710 + 240 * u
        d.ellipse([828, y - 22, 872, y + 22], fill=GOLD, outline=PURE, width=3)
    # you + house
    hx, hy = 540, 1080
    d.polygon([(hx - 130, hy - 20), (hx, hy - 130), (hx + 130, hy - 20)], fill=(RED if hot3 else GREEN))
    d.rectangle([hx - 100, hy - 20, hx + 100, hy + 120], fill=CARD, outline=(RED if hot3 else GREEN), width=6)
    d.rectangle([hx - 25, hy + 40, hx + 25, hy + 120], fill=(RED if hot3 else GREEN))
    d.line([(850, 960), (850, 1040), (680, 1040)], fill=(RED if hot2 else GOLD), width=12)
    ctext(img, (hx, hy + 165), "YOU · HOME / CAR LOAN", F(POPB, 34), WHITE)
    if hot1:
        _stampbox(img, "महंगा पैसा", 760, RED, lt, tc, 50, -5, 360)
    if hot3:
        q = eback(prog(lt, tl, 0.4))
        rrect(img, (690, 1110, 990, 1200), 26, RED, alpha=int(255 * clamp(q)))
        ctext(img, (840, 1155), "EMI ↑", F(ANTON, int(60 * (0.6 + 0.4 * clamp(q)))), PURE)


def sc_inflation(img, sp, sc, lt):
    tc = sp.wt(sc, sc["cpi_word"]); tl = sp.wt(sc, sc["lim_word"]); tg = sp.wt(sc, sc["gov_word"]); tv = sp.wt(sc, sc["vote_word"])
    glow_text(img, (W / 2, 330), "क्यों? · INFLATION", F(POPB, 54), WHITE, GOLD, 8)
    sx, sy = _shake(lt, tl, 14)
    cx, top, bot = 300 + sx, 450 + sy, 1150 + sy
    def Y(v): return bot - v / 8 * (bot - top)
    d = ImageDraw.Draw(img)
    rrect(img, (cx - 50, top - 20, cx + 50, bot + 20), 50, CARD, outline=LINE, width=5)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rectangle([cx - 46, Y(6), cx + 46, Y(2)], fill=GREEN + (45,)); img.alpha_composite(lay); d = ImageDraw.Draw(img)
    v = 6.09 * eo(prog(lt, 0.3, max(0.5, tc - 0.3))) if lt < tc else 6.09
    c = RED if v > 6 else GOLD
    d.rounded_rectangle([cx - 30, Y(v), cx + 30, bot + 5], 30, fill=c)
    d.ellipse([cx - 75, bot - 30, cx + 75, bot + 120], fill=c, outline=PURE, width=6)
    for g in range(0, 9, 2):
        d.line([(cx + 55, Y(g)), (cx + 80, Y(g))], fill=MUTED, width=3); ctext(img, (cx + 92, Y(g)), f"{g}%", F(POPB, 24), MUTED, "lm")
    ctext(img, (cx, Y(v) - 50), f"{v:.2f}%", F(ANTON, 56), c)
    ctext(img, (cx + 92, Y(4)), "4% target", F(POPB, 24), GREEN, "lm")
    if lt >= tl - 0.3:
        q = eo(prog(lt, tl - 0.3, 0.5)); y = Y(6)
        for xx in range(int(cx - 70), int(cx - 70 + 700 * q), 30): d.line([(xx, y), (xx + 16, y)], fill=RED, width=6)
        ctext(img, (cx + 240, y - 40), "6% UPPER LIMIT", F(ANTON, 46), RED, "lm")
        ctext(img, (cx + 240, y + 20), "Oct 2026 CPI: 6.09%", F(POPB, 30), WHITE, "lm")
    if lt >= tg - 0.2:
        q = eback(prog(lt, tg - 0.2, 0.4)); a = int(255 * clamp(q))
        rrect(img, (470, 820, 1000, 990), 30, CARD, outline=GOLD, width=4)
        ctext(img, (500, 860), "RBI Governor:", F(POPB, 28), MUTED, "lm", alpha=a)
        ctext(img, (500, 920), "\"Decisive action ज़रूरी\"", F(POPB, 38), WHITE, "lm", alpha=a)
    if lt >= tv - 0.2:
        ctext(img, (735, 1060), "MPC VOTE", F(POPB, 30), MUTED)
        for k in range(6):
            q = eback(prog(lt, tv - 0.2 + k * 0.1, 0.3)); r = 30 * clamp(q)
            x = 535 + k * 80; c = RED if k < 5 else GOLD
            d.ellipse([x - r, 1120 - r, x + r, 1120 + r], fill=c)
        ctext(img, (735, 1190), "5 → +0.50%   ·   1 → +0.25%", F(POPB, 28), WHITE)


def sc_emi(img, sp, sc, lt):
    tlo = sp.wt(sc, sc["loan_word"]); tr = sp.wt(sc, sc["rate_word"]); te = sp.wt(sc, sc["emi_word"]); tt = sp.wt(sc, sc["total_word"]); tf = sp.wt(sc, sc["fd_word"])
    glow_text(img, (W / 2, 330), "आप पर असर · EMI", F(POPB, 54), WHITE, GOLD, 8)
    rrect(img, (90, 410, 990, 900), 36, CARD, outline=LINE, width=3)
    if lt >= tlo - 0.2:
        a = int(255 * eo(prog(lt, tlo - 0.2, 0.4)))
        ctext(img, (140, 470), "HOME LOAN ₹50 लाख · 20 YEARS", F(POPB, 36), WHITE, "lm", alpha=a)
    r = 8.0 + 0.5 * eo(prog(lt, tr, 0.8)) if lt >= tr else 8.0
    ctext(img, (140, 560), "Interest", F(POPB, 30), MUTED, "lm")
    ctext(img, (140, 625), f"{r:.2f}%", F(ANTON, 80), RED if r > 8.01 else WHITE, "lm")
    def emi(a):
        rr = a / 1200; return 5e6 * rr * (1 + rr) ** 240 / ((1 + rr) ** 240 - 1)
    e = emi(r)
    ctext(img, (580, 560), "Monthly EMI", F(POPB, 30), MUTED, "lm")
    ctext(img, (580, 625), f"₹{e:,.0f}", F(ANTON, 80), RED if r > 8.01 else WHITE, "lm")
    if lt >= te - 0.2:
        _stampbox(img, "+₹1,569 / महीना", 760, RED, lt, te - 0.2, 64, -3, 620)
    ctext(img, (W / 2, 870), "Example: अगर bank पूरा 0.5% pass करे", F(POPM, 26), MUTED)
    if lt >= tt - 0.2:
        q = eback(prog(lt, tt - 0.2, 0.4))
        rrect(img, (140, 940, 940, 1060), 30, RED, alpha=int(255 * clamp(q)))
        ctext(img, (540, 1000), "20 साल में ~₹3.77 लाख ज़्यादा", F(POPB, int(46 * (0.6 + 0.4 * clamp(q)))), PURE)
    if lt >= tf - 0.2:
        q = eback(prog(lt, tf - 0.2, 0.4)); s = clamp(q); d = ImageDraw.Draw(img)
        rrect(img, (140, 1100, 940, 1230), 30, CARD, outline=GREEN, width=5)
        ctext(img, (200, 1165), "FD", F(ANTON, int(64 * (0.6 + 0.4 * s))), GREEN, "lm")
        ctext(img, (330, 1165), "rates बढ़ सकते हैं ↑", F(POPB, 44), GREEN, "lm")


def sc_outlook(img, sp, sc, lt):
    ts = sp.wt(sc, sc["stance_word"]); th = sp.wt(sc, sc["hike_word"]); tg = sp.wt(sc, sc["gdp_word"])
    glow_text(img, (W / 2, 330), "आगे क्या?", F(POPB, 60), WHITE, GOLD, 8)
    if lt >= ts - 0.3:
        q = eback(prog(lt, ts - 0.3, 0.4))
        rrect(img, (90, 420, 990, 760), 36, CARD, outline=RED, width=4)
        ctext(img, (140, 480), "RBI STANCE", F(POPB, 30), MUTED, "lm")
        ctext(img, (140, 560), "CALIBRATED TIGHTENING", F(ANTON, int(62 * (0.6 + 0.4 * clamp(q)))), RED, "lm")
        if lt >= th - 0.2:
            for k in range(3):
                a = eo(prog(lt, th - 0.2 + k * 0.15, 0.3)); x = 180 + k * 90; y = 690 - 10 * k
                d = ImageDraw.Draw(img); d.polygon([(x, y - 40 * a), (x - 28, y), (x + 28, y)], fill=RED)
            ctext(img, (470, 680), "आगे और hike possible", F(POPB, 40), WHITE, "lm")
    if lt >= tg - 0.3:
        q = eo(prog(lt, tg - 0.3, 0.8))
        rrect(img, (90, 820, 990, 1240), 36, CARD, outline=GREEN, width=4)
        ctext(img, (140, 880), "FY27 GDP GROWTH FORECAST", F(POPB, 30), MUTED, "lm")
        for k, (lab, v, c) in enumerate([("पहले", 7.2, MUTED), ("अब", 7.5, GREEN)]):
            y = 960 + k * 120; w_ = 600 * v / 7.5 * q
            ctext(img, (140, y + 35), lab, F(POPB, 34), c, "lm")
            rrect(img, (260, y + 5, 260 + max(20, w_), y + 65), 20, c)
            ctext(img, (280 + max(20, w_), y + 35), f"{v}%", F(ANTON, 50), c, "lm")


def _gbar(img, cx, cy, s, col=None, alpha=255):
    col = col or GOLD
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w1, w2, h = 150 * s, 110 * s, 70 * s
    d.polygon([(cx - w1, cy + h / 2), (cx + w1, cy + h / 2), (cx + w2, cy - h / 2), (cx - w2, cy - h / 2)], fill=col + (alpha,), outline=(150, 105, 30, alpha), width=max(2, int(5 * s)))
    d.polygon([(cx - w2 + 12 * s, cy - h / 2 + 8 * s), (cx - 20 * s, cy - h / 2 + 8 * s), (cx - 40 * s, cy + h / 2 - 10 * s), (cx - w1 + 30 * s, cy + h / 2 - 10 * s)], fill=(255, 236, 170, int(alpha * 0.55)))
    img.alpha_composite(lay)


def _necklace(img, cx, cy, s, col):
    d = ImageDraw.Draw(img)
    d.arc([cx - 90 * s, cy - 80 * s, cx + 90 * s, cy + 80 * s], 10, 170, fill=col, width=int(10 * s))
    for k in range(7):
        a = math.radians(20 + k * 23); x = cx + 90 * s * math.cos(a); y = cy + 80 * s * math.sin(a)
        r = (12 if k != 3 else 22) * s; d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=PURE, width=2)


def sc_goldalert(img, sp, sc, lt):
    ts = sp.wt(sc, sc["warn_word"]); tn = sp.wt(sc, sc["notice_word"]); td = sp.wt(sc, sc["date_word"])
    sx, sy = _shake(lt, ts, 16); s2 = _shake(lt, td, 22); sx += s2[0]; sy += s2[1]
    if lt >= ts and int(lt * 4) % 2 == 0 and lt < ts + 2.0:
        rrect(img, (40, 280, 1040, 1300), 40, RED, alpha=40)
    _necklace(img, W / 2 + sx, 450 + sy, 2.2, GOLD)
    ctext(img, (W / 2 + sx, 680 + sy), "आपका सोना · BANK में गिरवी", F(POPB, 44), WHITE)
    if lt >= ts - 0.1:
        q = eback(prog(lt, ts - 0.1, 0.35))
        glow_text(img, (W / 2 + sx, 330 + sy), "सावधान!", F(POPB, int(70 * (0.6 + 0.4 * clamp(q)))), RED, RED, 8)
    if lt >= tn - 0.2:
        q = eo(prog(lt, tn - 0.2, 0.5)); y = 720 + (1 - q) * 500
        rrect(img, (150 + sx, y + sy, 930 + sx, y + 520 + sy), 20, PAGE, outline=LINE, width=4)
        ctext(img, (W / 2 + sx, y + 60 + sy), "GOLD LOAN · AUCTION NOTICE", F(ANTON, 50), INK)
        d = ImageDraw.Draw(img)
        for k in range(5):
            ww = [620, 540, 600, 420, 560][k]; d.rounded_rectangle([200 + sx, y + 120 + k * 50 + sy, 200 + ww + sx, y + 138 + k * 50 + sy], 8, fill=(205, 205, 215))
        if lt >= td - 0.1:
            q2 = eback(prog(lt, td - 0.1, 0.3))
            rrect(img, (560 + sx, y + 380 + sy, 900 + sx, y + 500 + sy), 22, RED, alpha=int(255 * clamp(q2)))
            ctext(img, (730 + sx, y + 420 + sy), "AUCTION DATE", F(POPB, 26), PURE)
            ctext(img, (730 + sx, y + 465 + sy), "10 DEC", F(ANTON, int(56 * (0.6 + 0.4 * clamp(q2)))), PURE)
            ctext(img, (200 + sx, y + 440 + sy), "एक lender ने", F(POPB, 32), INK, "lm")


def sc_goldfall(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pct_word"]); tf = sp.wt(sc, sc["from_word"]); tn = sp.wt(sc, sc["now_word"])
    glow_text(img, (W / 2, 330), "सोना गिरा · GOLD 10g", F(POPB, 54), WHITE, GOLD, 8)
    q = eo(prog(lt, tf, max(0.6, tn - tf + 0.4))) if lt >= tf else 0
    price = 180000 - 55000 * q
    s = 1.6 - 0.45 * q
    _gbar(img, W / 2, 700, s, GOLD)
    if q > 0.05:
        for k in range(int(10 * q)):
            a = k * 0.9 + lt * 2; r = 260 + 40 * math.sin(k)
            x = W / 2 + r * math.cos(a); y = 700 + 0.5 * r * math.sin(a) + (lt * 120 + k * 40) % 200
            d = ImageDraw.Draw(img); d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=GOLD)
    sx, sy = _shake(lt, tn, 14)
    ctext(img, (W / 2 + sx, 940 + sy), f"₹{price:,.0f}", F(ANTON, 130), RED if q > 0.5 else WHITE)
    ctext(img, (W / 2, 1040), "JAN 2026 PEAK ~₹1.80 लाख  →  अब ~₹1.25 लाख", F(POPB, 32), MUTED)
    if lt >= tp - 0.1:
        _stampbox(img, "-30%", 1160, RED, lt, tp - 0.1, 110, -6, 380)


def sc_ltvscale(img, sp, sc, lt):
    tg = sp.wt(sc, sc["gold_word"]); tl = sp.wt(sc, sc["loan_word"]); tf = sp.wt(sc, sc["fall_word"]); tv = sp.wt(sc, sc["val_word"]); tm = sp.wt(sc, sc["more_word"]); tb = sp.wt(sc, sc["breach_word"])
    glow_text(img, (W / 2, 330), "खेल समझो · LOAN vs GOLD", F(POPB, 50), WHITE, GOLD, 8)
    gv = 100000 - 30000 * eo(prog(lt, tf, max(0.6, tv - tf))) if lt >= tf else 100000
    loan = 75000
    tilt = (loan - gv) / 100000 * 0.9  # radians-ish; positive -> loan side down
    tilt = max(-0.3, min(0.3, tilt * 1.2 - 0.25 * (1 if gv > loan else 0) * 0))
    sx, sy = _shake(lt, tm, 18)
    cx, cy = W / 2 + sx, 560 + sy; L = 330
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 40, 1000 + sy), (cx + 40, 1000 + sy), (cx, cy)], fill=LINE)
    lx, ly = cx - L * math.cos(tilt), cy + L * math.sin(-tilt)
    rx, ry = cx + L * math.cos(tilt), cy + L * math.sin(tilt)
    d.line([(lx, ly), (rx, ry)], fill=WHITE, width=12); d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=GOLD)
    for (px, py, lab, val, col, ta) in ((lx, ly, "GOLD VALUE", gv, GOLD if gv > loan else RED, tg), (rx, ry, "LOAN", loan, WHITE, tl)):
        d.line([(px, py), (px - 90, py + 150)], fill=MUTED, width=3); d.line([(px, py), (px + 90, py + 150)], fill=MUTED, width=3)
        d.chord([px - 130, py + 90, px + 130, py + 230], 0, 180, fill=CARD, outline=col, width=5)
        if lt >= ta - 0.2:
            ctext(img, (px, py + 245), lab, F(POPB, 28), MUTED)
            ctext(img, (px, py + 295), f"₹{val:,.0f}", F(ANTON, 56), col)
            if lab == "GOLD VALUE": _necklace(img, px, py + 120, 0.6, col)
            else: ctext(img, (px, py + 150), "₹", F(ANTON, 80), WHITE)
    ltv = loan / gv * 100
    c = GREEN if ltv <= 75.5 else (GOLD if ltv < 100 else RED)
    rrect(img, (200, 1120, 880, 1220), 30, CARD, outline=c, width=5)
    ctext(img, (240, 1170), "LTV = Loan ÷ Gold", F(POPB, 34), MUTED, "lm")
    ctext(img, (840, 1170), f"{ltv:.0f}%", F(ANTON, 70), c, "rm")
    if lt >= tb - 0.1:
        _stampbox(img, "LTV BREACH", 760, RED, lt, tb - 0.1, 90, -6, 620)


def sc_grid40(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pct_word"]); tf = sp.wt(sc, sc["four_word"])
    glow_text(img, (W / 2, 330), "GOLD LOAN ACCOUNTS", F(ANTON, 66), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    for k in range(10):
        x = 190 + (k % 5) * 175; y = 560 + (k // 5) * 300
        red = k < 4 and lt >= tp + k * 0.12
        if tf <= lt and k < 4: red = True
        c = RED if red else GOLD
        q = eback(prog(lt, 0.1 + k * 0.06, 0.3)); s = clamp(q)
        if s <= 0: continue
        r = 55 * s; d.ellipse([x - r, y - 90 * s - r, x + r, y - 90 * s + r], fill=c)
        d.rounded_rectangle([x - 70 * s, y - 20 * s, x + 70 * s, y + 110 * s], int(40 * s), fill=c)
        if red and lt >= tf:
            pulse = 1 + 0.08 * math.sin(lt * 10)
            d.ellipse([x - 95 * pulse, y - 170 * pulse, x + 95 * pulse, y + 130 * pulse], outline=RED, width=5)
    if lt >= tp - 0.1:
        _stampbox(img, "~40% LIMIT से बाहर", 1220, RED, lt, tp - 0.1, 70, -3, 760)
    if lt >= tf - 0.1:
        glow_text(img, (W / 2, 1100), "हर 10 में से 4", F(POPB, 58), RED, RED, 6)


def sc_twopath(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pay_word"]); tg = sp.wt(sc, sc["gold_word"]); ti = sp.wt(sc, sc["ignore_word"]); ts = sp.wt(sc, sc["sell_word"])
    glow_text(img, (W / 2, 330), "BANK का MARGIN CALL", F(POPB, 54), WHITE, GOLD, 8)
    for k, (lab, sub, ta) in enumerate((("PART PAYMENT", "कुछ पैसा चुकाओ", tp), ("MORE GOLD", "और सोना जमा करो", tg))):
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.4)); x0 = 90 + k * 470; s = clamp(q)
        rrect(img, (x0, 430, x0 + 430, 700), 30, CARD, outline=GREEN, width=5)
        ctext(img, (x0 + 215, 520), lab, F(ANTON, int(54 * (0.6 + 0.4 * s))), GREEN)
        ctext(img, (x0 + 215, 600), sub, F(POPB, 32), WHITE)
        ctext(img, (x0 + 215, 660), "SAFE", F(POPB, 30), GREEN)
    if lt >= ti - 0.2:
        q = eback(prog(lt, ti - 0.2, 0.4)); s = clamp(q)
        sx, sy = _shake(lt, ts, 22)
        rrect(img, (90 + sx, 770 + sy, 990 + sx, 1240 + sy), 30, CARD, outline=RED, width=6)
        ctext(img, (W / 2 + sx, 840 + sy), "NOTICE IGNORE किया?", F(POPB, int(46 * (0.6 + 0.4 * s))), RED)
        if lt >= ts - 0.4:
            a = clamp(prog(lt, ts - 0.4, 0.4)); ang = -60 + 70 * eo(a)
            hx, hy = W / 2 + sx - 40, 1010 + sy
            H = Image.new("RGBA", (360, 120), (0, 0, 0, 0)); hd = ImageDraw.Draw(H)
            hd.rounded_rectangle([0, 50, 260, 74], 10, fill=(120, 80, 40, 255)); hd.rounded_rectangle([240, 0, 340, 120], 18, fill=(90, 60, 30, 255))
            R = H.rotate(ang, expand=True, resample=Image.BICUBIC); img.alpha_composite(R, (int(hx - R.width / 2), int(hy - R.height / 2)))
            d = ImageDraw.Draw(img); d.rounded_rectangle([W / 2 + sx + 80, 1080 + sy, W / 2 + sx + 260, 1110 + sy], 8, fill=(90, 60, 30))
            if lt >= ts:
                _stampbox(img, "AUCTION में बिक्री", 1180, RED, lt, ts, 56, -4, 600)


def sc_rights(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "आपके RIGHTS · RBI RULES", F(POPB, 52), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img); cx, cy = 200, 760
    d.polygon([(cx, cy - 190), (cx + 140, cy - 130), (cx + 120, cy + 90), (cx, cy + 190), (cx - 120, cy + 90), (cx - 140, cy - 130)], fill=GREEN)
    ctext(img, (cx, cy - 10), "RBI", F(ANTON, 70), PURE)
    for k, (big, sub, wk) in enumerate(sc["rules"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.3: continue
        q = eback(prog(lt, ta - 0.3, 0.4)); y = 470 + k * 230; s = clamp(q)
        rrect(img, (380, y, 1000, y + 190), 28, CARD, outline=GREEN, width=4)
        ctext(img, (420, y + 70), big, F(ANTON, int(58 * (0.6 + 0.4 * s))), GREEN, "lm")
        ctext(img, (420, y + 140), sub, F(POPB, 30), WHITE, "lm")
    ctext(img, (W / 2, 1250), "Source: RBI gold & silver collateral directions (from 1 Apr 2026)", F(POPM, 22), MUTED)


def sc_levelopen(img, sp, sc, lt):
    tc = sp.wt(sc, sc["close_word"]); to = sp.wt(sc, sc["open_word"])
    q0 = eback(prog(lt, 0.05, 0.4))
    rrect(img, (W / 2 - 230, 290, W / 2 + 230, 380), 40, GOLD, alpha=int(255 * clamp(q0)))
    ctext(img, (W / 2, 335), sc.get("tag", "MONDAY · 7 DEC"), F(ANTON, int(50 * (0.6 + 0.4 * clamp(q0)))), PURE)
    glow_text(img, (W / 2, 480), "आज के LEVELS", F(POPB, 84), WHITE, GOLD, 10)
    rrect(img, (110, 600, 970, 1220), 40, CARD, outline=LINE, width=3)
    ctext(img, (160, 670), "NIFTY 50", F(ANTON, 56), WHITE, "lm")
    if lt >= tc - 0.2:
        cv_ = sc.get("close_val", 25698.90); q = eo(prog(lt, tc - 0.2, 0.9)); v = (cv_ - 700) + 700 * q
        ctext(img, (160, 760), sc.get("close_lab", "FRIDAY CLOSE"), F(POPB, 28), MUTED, "lm")
        ctext(img, (160, 840), f"{v:,.2f}", F(ANTON, 96), WHITE, "lm")
    if lt >= to - 0.2:
        q = eback(prog(lt, to - 0.2, 0.4)); s = clamp(q)
        bc = RED if sc.get("box_red") else GREEN
        rrect(img, (160, 930, 920, 1170), 30, bc, alpha=int(40 * s))
        ctext(img, (200, 990), sc.get("box_lab", "MONDAY OPEN"), F(POPB, 28), bc, "lm")
        ctext(img, (200, 1075), sc.get("box_val", "~25,727"), F(ANTON, int(90 * (0.6 + 0.4 * s))), bc, "lm")
        d = ImageDraw.Draw(img); x, y = 800, 1050 - 12 * math.sin(lt * 4)
        if sc.get("box_red"):
            d.polygon([(x, y + 70), (x - 55, y), (x + 55, y)], fill=bc); d.rectangle([x - 20, y - 60, x + 20, y], fill=bc)
        else:
            d.polygon([(x, y - 60), (x - 55, y + 10), (x + 55, y + 10)], fill=bc); d.rectangle([x - 20, y + 10, x + 20, y + 70], fill=bc)
        ctext(img, (200, 1140), sc.get("box_sub", "+0.11% at 9:24 am"), F(POPB, 26), MUTED, "lm")


def sc_idxladder(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), sc["title"], F(ANTON, 72), WHITE, GOLD, 8)
    lo, hi = sc["lo"], sc["hi"]; y0, y1 = 430, 1230; x0, x1 = 120, 960
    def Y(p): return y1 - (p - lo) / (hi - lo) * (y1 - y0)
    rrect(img, (90, 400, 990, 1260), 36, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    cl = sc["close"]
    for lv, kind, wk in sc["levels"]:
        ta = sp.wt(sc, wk)
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.5)); y = Y(lv); col = RED if kind == "R" else GREEN
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rectangle([x0, y - 18, x0 + (x1 - x0) * q, y + 18], fill=col + (50,)); img.alpha_composite(lay); d = ImageDraw.Draw(img)
        d.line([(x0, y), (x0 + (x1 - x0) * q, y)], fill=col, width=6)
        lab = ("RESISTANCE " if kind == "R" else "SUPPORT ") + f"{lv:,}"
        rrect(img, (x0 + 10, y - 72, x0 + 430, y - 22), 16, col, alpha=int(255 * q))
        ctext(img, (x0 + 26, y - 47), lab, F(ANTON, 34), PURE, "lm", alpha=int(255 * q))
        if lt < ta + 0.5:
            pr = 40 * (1 - prog(lt, ta, 0.5)); d.ellipse([x1 - 80 - pr, y - pr, x1 - 80 + pr, y + pr], outline=col, width=4)
    # price marker
    p = cl + sc.get("wob", 15) * math.sin(lt * 2.3)
    y = Y(p); d = ImageDraw.Draw(img)
    d.polygon([(x1 - 40, y), (x1 - 10, y - 22), (x1 - 10, y + 22)], fill=GOLD)
    rrect(img, (x1 - 300, y - 30, x1 - 45, y + 30), 16, INK)
    ctext(img, (x1 - 172, y), f"{cl:,.0f}", F(ANTON, 40), PURE)
    ctext(img, (W / 2, 1290), sc["src"], F(POPM, 22), MUTED)


def sc_ifthen(img, sp, sc, lt):
    tu = sp.wt(sc, sc["up_word"]); tut = sp.wt(sc, sc["upt_word"]); td = sp.wt(sc, sc["dn_word"]); tdt = sp.wt(sc, sc["dnt_word"])
    glow_text(img, (W / 2, 330), "IF → THEN · NIFTY", F(ANTON, 72), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img); cx, cy = 230, 800
    d.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=INK)
    ctext(img, (cx, cy - 18), "NOW", F(POPB, 26), GOLD); ctext(img, (cx, cy + 22), sc.get("now", "~25.7K"), F(ANTON, 44), PURE)
    tx = sc.get("texts", ["25,800 के ऊपर टिका", "तो 26,000 की तरफ़", "25,500 टूटा", "तो 25,300 तक"])
    for (ta, tt, col, ty, cond, tgt) in ((tu, tut, GREEN, 640, tx[0], tx[1]), (td, tdt, RED, 990, tx[2], tx[3])):
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.6))
        ex, ey = cx + 90 + (700 - cx) * q, cy + (ty - cy) * q
        d.line([(cx + 80, cy), (ex, ey)], fill=col, width=10)
        d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=col)
        rrect(img, (420, ty - 170 if ty < cy else ty + 40, 1000, ty - 50 if ty < cy else ty + 160), 26, CARD, outline=col, width=5)
        yy = ty - 110 if ty < cy else ty + 100
        ctext(img, (450, yy - 25), "IF " + cond, F(POPB, 32), WHITE, "lm")
        if lt >= tt - 0.2:
            q2 = eback(prog(lt, tt - 0.2, 0.4))
            ctext(img, (450, yy + 25), tgt, F(POPB, int(40 * (0.6 + 0.4 * clamp(q2)))), col, "lm")
    ctext(img, (W / 2, 1290), sc.get("src", "Analysts' views (CNBC-TV18, SBI Securities, Samco) · not a call"), F(POPM, 22), MUTED)


def sc_watchout(img, sp, sc, lt):
    tf = sp.wt(sc, sc["fii_word"]); tfe = sp.wt(sc, sc["fed_word"]); ts = sp.wt(sc, sc["shock_word"])
    glow_text(img, (W / 2, 330), sc.get("title", "आज ध्यान रखो"), F(POPB, 66), WHITE, GOLD, 8)
    sx, sy = _shake(lt, ts, 22)
    ch = sc.get("chips", [["FII SELLING", "Foreign investors बेच रहे", "R"], ["US FED", "इसी हफ़्ते rate फ़ैसला", "G"]])
    cmap = {"R": RED, "G": GOLD, "N": GREEN}
    for k, (big, sub, ta, col) in enumerate(((ch[0][0], ch[0][1], tf, cmap[ch[0][2]]), (ch[1][0], ch[1][1], tfe, cmap[ch[1][2]]))):
        if lt < ta - 0.3: continue
        q = eback(prog(lt, ta - 0.3, 0.4)); s = clamp(q); y = 440 + k * 300
        rrect(img, (110 + sx, y + sy, 970 + sx, y + 250 + sy), 32, CARD, outline=col, width=6)
        ctext(img, (160 + sx, y + 95 + sy), big, F(ANTON, int(80 * (0.6 + 0.4 * s))), col, "lm")
        ctext(img, (160 + sx, y + 185 + sy), sub, F(POPB, 36), WHITE, "lm")
    if lt >= ts - 0.1:
        q = eback(prog(lt, ts - 0.1, 0.3)); d = ImageDraw.Draw(img)
        bx, by = W / 2 + sx, 1130 + sy; s = 1.2 * clamp(q)
        d.polygon([(bx + 20 * s, by - 90 * s), (bx - 50 * s, by + 10 * s), (bx - 5 * s, by + 10 * s), (bx - 25 * s, by + 90 * s), (bx + 50 * s, by - 15 * s), (bx + 5 * s, by - 15 * s)], fill=RED)
        ctext(img, (W / 2 + sx, 1250 + sy), sc.get("shock_lab", "NEWS = VOLATILITY"), F(ANTON, 50), RED)


def sc_flip(img, sp, sc, lt):
    tb = sp.wt(sc, sc["break_word"]); tf = sp.wt(sc, sc["flip_word"]); tk = sp.wt(sc, sc["key_word"])
    glow_text(img, (W / 2, 330), "RESISTANCE → SUPPORT", F(ANTON, 66), WHITE, GOLD, 8)
    rrect(img, (90, 420, 990, 1180), 36, CARD, outline=LINE, width=3)
    ly = 780; flipped = lt >= tf; col = GREEN if flipped else RED
    d = ImageDraw.Draw(img)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rectangle([120, ly - 22, 960, ly + 22], fill=col + (50,)); img.alpha_composite(lay); d = ImageDraw.Draw(img)
    d.line([(120, ly), (960, ly)], fill=col, width=8)
    rrect(img, (130, ly - 80, 520, ly - 30), 16, col)
    ctext(img, (150, ly - 55), ("SUPPORT " if flipped else "RESISTANCE ") + sc.get("lvl", "25,800"), F(ANTON, 34), PURE, "lm")
    # candle path: rise, break, retest, bounce
    path = [(0.0, 1060), (0.12, 960), (0.22, 880), (0.30, 830), (0.40, 800), (0.50, 700), (0.60, 640), (0.70, 720), (0.78, 770), (0.86, 690), (0.95, 600), (1.0, 560)]
    prog_ = clamp(prog(lt, 0.2, max(1.0, tk - 0.2)))
    n = int(prog_ * 26)
    for i in range(n):
        u = i / 26
        for (ua, ya), (ub, yb) in zip(path, path[1:]):
            if ua <= u <= ub: y = ya + (yb - ya) * (u - ua) / (ub - ua); break
        u2 = (i + 1) / 26
        for (ua, ya), (ub, yb) in zip(path, path[1:]):
            if ua <= u2 <= ub: y2 = ya + (yb - ya) * (u2 - ua) / (ub - ua); break
        x = 150 + i * 30; up = y2 < y; c = GREEN if up else RED
        o, cl = y, y2
        d.line([(x + 10, min(o, cl) - 18), (x + 10, max(o, cl) + 18)], fill=c, width=3)
        d.rectangle([x, min(o, cl), x + 20, max(o, cl) + 2], fill=c)
    if lt >= tb - 0.1:
        q = eback(prog(lt, tb - 0.1, 0.3)); a = clamp(q)
        for k in range(8):
            ang = k * math.pi / 4; r1, r2 = 30, 30 + 40 * a
            d.line([(420 + r1 * math.cos(ang), ly + r1 * math.sin(ang)), (420 + r2 * math.cos(ang), ly + r2 * math.sin(ang))], fill=GOLD, width=6)
        ctext(img, (440, ly - 130), "BREAK!", F(ANTON, int(56 * (0.6 + 0.4 * a))), GOLD)
    if flipped and lt < tf + 2.5:
        ctext(img, (680, ly + 70), "RETEST → BOUNCE", F(ANTON, 40), GREEN)
    if lt >= tk - 0.2:
        _stampbox(img, "कल का KEY LEVEL: " + sc.get("lvl", "25,800"), 1250, GOLD, lt, tk - 0.2, 50, -3, 760)


def sc_wallbounce(img, sp, sc, lt):
    tn = sp.wt(sc, sc["nifty_word"]); ts = sp.wt(sc, sc["sensex_word"]); tw = sp.wt(sc, sc["wall_word"]); tf = sp.wt(sc, sc["fail_word"])
    q0 = eback(prog(lt, 0.05, 0.4))
    rrect(img, (W / 2 - 250, 290, W / 2 + 250, 380), 40, GOLD, alpha=int(255 * clamp(q0)))
    ctext(img, (W / 2, 335), sc.get("tag", "WEDNESDAY · 9 DEC"), F(ANTON, int(50 * (0.6 + 0.4 * clamp(q0)))), PURE)
    for k, (lab, val, chg, col, ta) in enumerate(sc["cards"]):
        ta = tn if k == 0 else ts
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.4)); s = clamp(q); x0 = 90 + k * 460
        rrect(img, (x0, 420, x0 + 440, 620), 30, CARD, outline=GREEN if col == "G" else RED, width=5)
        ctext(img, (x0 + 30, 465), lab, F(POPB, 30), MUTED, "lm")
        ctext(img, (x0 + 30, 535), val, F(ANTON, int(64 * (0.6 + 0.4 * s))), WHITE, "lm")
        ctext(img, (x0 + 30, 590), chg, F(POPB, 28), GREEN if col == "G" else RED, "lm")
    if lt >= tw - 0.3:
        q = eo(prog(lt, tw - 0.3, 0.4)); wy = 760; d = ImageDraw.Draw(img)
        for k in range(int(14 * q)):
            x = 110 + k * 62; d.rectangle([x, wy - 28, x + 56, wy], fill=RED); d.rectangle([x + 28, wy, x + 84 if k < 13 else x + 56, wy + 28], fill=(190, 40, 40))
        ctext(img, (W / 2, wy - 70), sc.get("wall_lab", "NIFTY 26,000 WALL"), F(ANTON, 50), RED)
        # bouncing ball
        tt = lt - tw; floor = 1160
        if tt > 0:
            ph = (tt % 1.3) / 1.3; h = 4 * ph * (1 - ph)
            y = floor - (floor - (wy + 60)) * h; x = 300 + 480 * ((tt / 3.0) % 1)
            d.ellipse([x - 34, y - 34, x + 34, y + 34], fill=GREEN, outline=PURE, width=4)
            if h > 0.96:
                for a in range(6):
                    ang = math.pi + a * math.pi / 5
                    d.line([(x + 40 * math.cos(ang), wy + 40 - 10 * math.sin(ang)), (x + 70 * math.cos(ang), wy + 40 - 30 * math.sin(ang))], fill=GOLD, width=5)
        d.line([(110, floor + 40), (970, floor + 40)], fill=LINE, width=4)
    if lt >= tf - 0.1:
        _stampbox(img, sc.get("fail_lab", "फिर REJECT!"), 1250, RED, lt, tf - 0.1, 70, -5, 520)


def sc_fedclock(img, sp, sc, lt):
    tf = sp.wt(sc, sc["fed_word"]); tp = sp.wt(sc, sc["port_word"]); tg = sp.wt(sc, sc["gold_word"]); ts = sp.wt(sc, sc["shake_word"])
    sx, sy = _shake(lt, ts, 26, 0.7)
    q0 = eback(prog(lt, 0.0, 0.4))
    glow_text(img, (W / 2 + sx, 330 + sy), "आज रात · TONIGHT", F(POPB, 56), RED, RED, 8)
    cx, cy, R = W / 2 + sx, 640 + sy, 210 * (0.6 + 0.4 * clamp(q0))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=GOLD)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=CARD)
    for k in range(12):
        a = k * math.pi / 6; d.line([(cx + (R - 30) * math.sin(a), cy - (R - 30) * math.cos(a)), (cx + (R - 8) * math.sin(a), cy - (R - 8) * math.cos(a))], fill=INK, width=6 if k % 3 == 0 else 3)
    ma = math.radians(180 + 6 * (lt * 20 % 60)); ha = math.radians(15)
    d.line([(cx, cy), (cx + 0.55 * R * math.sin(ha), cy - 0.55 * R * math.cos(ha))], fill=INK, width=12)
    d.line([(cx, cy), (cx + 0.82 * R * math.sin(ma), cy - 0.82 * R * math.cos(ma))], fill=RED, width=6)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=RED)
    rrect(img, (cx - 190, cy + R + 30, cx + 190, cy + R + 120), 30, INK)
    ctext(img, (cx, cy + R + 75), "12:30 AM IST", F(ANTON, 58), PURE)
    if lt >= tf - 0.2:
        _stampbox(img, "US FED DECISION", 1060 + sy, RED, lt, tf - 0.2, 60, -4, 620)
    for k, (lab, ta, col) in enumerate((("PORTFOLIO", tp, INK), ("GOLD", tg, GOLD))):
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.4)); x = 290 + k * 500
        wob = 8 * math.sin(lt * 30) if lt >= ts else 0
        rrect(img, (x - 180 + sx + wob, 1150 + sy, x + 180 + sx + wob, 1250 + sy), 28, col, alpha=int(255 * clamp(q)))
        ctext(img, (x + sx + wob, 1200 + sy), lab, F(ANTON, 52), PURE)


def sc_probmeter(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pct_word"]); ti = sp.wt(sc, sc["infl_word"]); tt = sp.wt(sc, sc["tgt_word"])
    glow_text(img, (W / 2, 330), "FED: RATE HIKE?", F(ANTON, 76), WHITE, GOLD, 8)
    cx, cy, R = W / 2, 760, 300; d = ImageDraw.Draw(img)
    d.arc([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=LINE, width=60)
    v = 95 * eo(prog(lt, tp - 0.4, 1.0)) if lt >= tp - 0.4 else 0
    if v > 0: d.arc([cx - R, cy - R, cx + R, cy + R], 180, 180 + 180 * v / 100, fill=RED, width=60)
    a = math.radians(180 + 180 * v / 100)
    d.line([(cx, cy), (cx + (R - 70) * math.cos(a), cy + (R - 70) * math.sin(a))], fill=INK, width=12); d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=INK)
    ctext(img, (cx, cy + 70), f"{v:.0f}%", F(ANTON, 110), RED)
    ctext(img, (cx, cy + 150), "chance of +0.25% hike (futures)", F(POPB, 30), MUTED)
    if lt >= ti - 0.3:
        q = eo(prog(lt, ti - 0.3, 0.6))
        for k, (lab, val, col) in enumerate((("US महंगाई", 3.8, RED), ("Fed target", 2.0, GREEN))):
            y = 1010 + k * 110; w_ = 600 * val / 3.8 * q
            ctext(img, (110, y + 35), lab, F(POPB, 32), col, "lm")
            rrect(img, (330, y + 8, 330 + max(20, w_), y + 62), 18, col)
            ctext(img, (350 + max(20, w_), y + 35), f"{val}%", F(ANTON, 48), col, "lm")
    if lt >= tt - 0.1:
        _stampbox(img, "~2x TARGET", 1250, RED, lt, tt - 0.1, 50, -4, 360)


def sc_realgame(img, sp, sc, lt):
    tp = sp.wt(sc, sc["priced_word"]); tw = sp.wt(sc, sc["warsh_word"]); td = sp.wt(sc, sc["dots_word"])
    glow_text(img, (W / 2, 330), "असली खेल क्या है?", F(POPB, 60), WHITE, GOLD, 8)
    rrect(img, (140, 430, 940, 640), 30, CARD, outline=LINE, width=4)
    ctext(img, (W / 2, 535), "+0.25% HIKE", F(ANTON, 90), MUTED)
    if lt >= tp - 0.1:
        q = eo(prog(lt, tp - 0.1, 0.4)); d = ImageDraw.Draw(img)
        d.line([(170, 535), (170 + 740 * q, 535)], fill=RED, width=14)
        _stampbox(img, "ALREADY PRICED IN", 690, GOLD, lt, tp, 44, -4, 560)
    if lt >= tw - 0.3:
        q = eback(prog(lt, tw - 0.3, 0.4)); s = clamp(q); d = ImageDraw.Draw(img)
        mx, my = 260, 930
        d.rounded_rectangle([mx - 40 * s, my - 110 * s, mx + 40 * s, my + 10 * s], int(40 * s), fill=INK)
        d.arc([mx - 70 * s, my - 60 * s, mx + 70 * s, my + 40 * s], 0, 180, fill=INK, width=8)
        d.line([(mx, my + 40 * s), (mx, my + 100 * s)], fill=INK, width=8); d.line([(mx - 50 * s, my + 100 * s), (mx + 50 * s, my + 100 * s)], fill=INK, width=8)
        rrect(img, (380, 820, 980, 1000), 40, RED, alpha=int(255 * s))
        ctext(img, (680, 885), "FED CHAIR का बयान", F(POPB, 44), PURE)
        ctext(img, (680, 950), "Press conference · 1:00 AM IST", F(POPM, 28), PURE)
    if lt >= td - 0.2:
        q = eback(prog(lt, td - 0.2, 0.4)); d = ImageDraw.Draw(img)
        rrect(img, (140, 1060, 940, 1240), 30, CARD, outline=GOLD, width=5)
        ctext(img, (180, 1110), "2027 के संकेत (DOT PLOT)", F(POPB, 36), WHITE, "lm")
        for k in range(14):
            x = 200 + k * 50; y = 1190 - (k % 5) * 12 * clamp(q)
            d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=GOLD)


def sc_twoscen(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "भारत पर असर", F(POPB, 62), WHITE, GOLD, 8)
    for k, (title, col, items, ta_w) in enumerate((("सख़्त (HAWKISH)", RED, sc["hawk"], sc["hawk_word"]), ("नरम (DOVISH)", GREEN, sc["dove"], sc["dove_word"]))):
        ta = sp.wt(sc, ta_w)
        if lt < ta - 0.3: continue
        x0 = 80 + k * 470; q = eback(prog(lt, ta - 0.3, 0.4)); s = clamp(q)
        rrect(img, (x0, 430, x0 + 450, 1240), 34, CARD, outline=col, width=6)
        rrect(img, (x0, 430, x0 + 450, 530), 34, col)
        ctext(img, (x0 + 225, 480), title, F(POPB, 36), PURE)
        for j, (lab, arrow, wk) in enumerate(items):
            tj = sp.wt(sc, wk)
            if lt < tj - 0.2: continue
            qq = eback(prog(lt, tj - 0.2, 0.4)); y = 620 + j * 200; d = ImageDraw.Draw(img)
            ax = x0 + 70; up = arrow == "U"
            ac = GREEN if (up and lab != "DOLLAR") else RED
            if lab == "DOLLAR": ac = RED
            sz = 40 * clamp(qq)
            if up: d.polygon([(ax, y - sz), (ax - sz, y + sz * 0.6), (ax + sz, y + sz * 0.6)], fill=ac)
            else: d.polygon([(ax, y + sz), (ax - sz, y - sz * 0.6), (ax + sz, y - sz * 0.6)], fill=ac)
            ctext(img, (x0 + 130, y), lab, F(ANTON, int(56 * (0.6 + 0.4 * clamp(qq)))), WHITE, "lm")


def sc_ratevsgold(img, sp, sc, lt):
    tg = sp.wt(sc, sc["press_word"]); ty = sp.wt(sc, sc["ytd_word"]); tb = sp.wt(sc, sc["bounce_word"])
    glow_text(img, (W / 2, 330), "RATE ↑ = GOLD ↓ ?", F(ANTON, 76), WHITE, GOLD, 8)
    x0, x1, y0, y1 = 140, 940, 470, 1060
    rrect(img, (90, 430, 990, 1110), 34, CARD, outline=LINE, width=3)
    q = eo(prog(lt, 0.3, max(1.0, tg - 0.3))); n = max(2, int(60 * q)); d = ImageDraw.Draw(img)
    rp = [(x0 + (x1 - x0) * i / 59, y1 - 60 - 380 * (i / 59) ** 1.2 + 10 * math.sin(i * 0.7)) for i in range(n)]
    gp = [(x0 + (x1 - x0) * i / 59, y0 + 80 + 300 * (i / 59) ** 1.1 + 18 * math.sin(i * 0.9)) for i in range(n)]
    d.line(rp, fill=RED, width=8, joint="curve"); d.line(gp, fill=GOLD, width=8, joint="curve")
    ctext(img, (x0 + 10, y1 + 25), "— Rates", F(POPB, 28), RED, "lm"); ctext(img, (x0 + 220, y1 + 25), "— Gold", F(POPB, 28), GOLD, "lm")
    ctext(img, (x1, y1 + 25), "illustration · अक्सर, हमेशा नहीं", F(POPM, 22), MUTED, "rm")
    if lt >= ty - 0.1:
        _stampbox(img, "GOLD 2026: -13%", 1170, RED, lt, ty - 0.1, 60, -4, 520)
    if lt >= tb - 0.2:
        qq = eback(prog(lt, tb - 0.2, 0.4)); s = clamp(qq); d = ImageDraw.Draw(img)
        bx, by = 820, 700 - 60 * s
        d.polygon([(bx, by - 80 * s), (bx - 60 * s, by), (bx + 60 * s, by)], fill=GREEN); d.rectangle([bx - 22 * s, by, bx + 22 * s, by + 70 * s], fill=GREEN)
        ctext(img, (bx, by + 110 * s), "नरम बयान?", F(POPB, int(34 * (0.6 + 0.4 * s))), GREEN)


def sc_dualladder(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), sc.get("title", "LEVELS · FED के बाद"), F(ANTON, 66), WHITE, GOLD, 8)
    for k, (name, cl, lo, hi, levels, cw) in enumerate(sc["cols"]):
        x0 = 80 + k * 470; xw = 450; y0, y1 = 520, 1200
        rrect(img, (x0, 420, x0 + xw, 1240), 34, CARD, outline=LINE, width=3)
        ctext(img, (x0 + xw / 2, 470), name, F(ANTON, 52), WHITE)
        def Y(p): return y1 - (p - lo) / (hi - lo) * (y1 - y0)
        d = ImageDraw.Draw(img)
        for lv, kind, wk in levels:
            ta = sp.wt(sc, wk)
            if lt < ta - 0.3: continue
            q = eo(prog(lt, ta - 0.3, 0.5)); y = Y(lv); col = RED if kind == "R" else GREEN
            d.line([(x0 + 20, y), (x0 + 20 + (xw - 40) * q, y)], fill=col, width=7)
            rrect(img, (x0 + 20, y - 58, x0 + 300, y - 12), 14, col, alpha=int(255 * q))
            ctext(img, (x0 + 34, y - 35), ("R " if kind == "R" else "S ") + f"{lv:,}", F(ANTON, 34), PURE, "lm", alpha=int(255 * q))
        tc = sp.wt(sc, cw)
        if lt >= tc - 0.2:
            y = Y(cl + (hi - lo) * 0.01 * math.sin(lt * 2.5))
            rrect(img, (x0 + xw - 230, y - 28, x0 + xw - 20, y + 28), 14, INK)
            ctext(img, (x0 + xw - 125, y), f"{cl:,}", F(ANTON, 36), PURE)
    ctext(img, (W / 2, 1290), sc.get("src", ""), F(POPM, 22), MUTED)


def sc_fedhike(img, sp, sc, lt):
    th = sp.wt(sc, sc["hike_word"]); tn = sp.wt(sc, sc["new_word"]); td = sp.wt(sc, sc["dots_word"])
    glow_text(img, (W / 2, 330), "US FED · RESULT", F(ANTON, 76), WHITE, GOLD, 8)
    rrect(img, (110, 420, 970, 760), 36, CARD, outline=RED, width=5)
    ctext(img, (W / 2, 480), "FED FUNDS RATE", F(POPB, 34), MUTED)
    q = eo(prog(lt, tn - 0.3, 0.8)) if lt >= tn - 0.3 else 0
    lo_ = 3.75 + 0.25 * q; hi_ = 4.00 + 0.25 * q
    ctext(img, (W / 2, 600), f"{lo_:.2f}–{hi_:.2f}%", F(ANTON, 120), RED if q > 0.5 else WHITE)
    if lt >= th - 0.1:
        _stampbox(img, "+0.25% HIKE", 720, RED, lt, th - 0.1, 50, -4, 360)
    if lt >= td - 0.4:
        qq = eo(prog(lt, td - 0.4, 0.8)); d = ImageDraw.Draw(img)
        rrect(img, (110, 830, 970, 1240), 36, CARD, outline=GOLD, width=5)
        ctext(img, (150, 880), "2027 DOT PLOT (median)", F(POPB, 34), WHITE, "lm")
        x0, x1, ybase = 200, 880, 1180
        for k, (lab, v) in enumerate((("NOW", 4.125), ("2027", 4.6))):
            x = x0 + k * (x1 - x0); y = ybase - (v - 3.8) * 300 * (qq if k else 1)
            d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=GOLD if k else RED)
            ctext(img, (x, y - 50), f"{v if k else 4.1}%", F(ANTON, 44), GOLD if k else RED)
            ctext(img, (x, ybase + 35), lab, F(POPB, 28), MUTED)
        y2 = ybase - (4.6 - 3.8) * 300 * qq; y1 = ybase - (4.125 - 3.8) * 300
        d.line([(x0, y1), (x1, y2)], fill=GOLD, width=6)
        if qq > 0.6: ctext(img, ((x0 + x1) / 2, (y1 + y2) / 2 - 60), "+2 HIKES?", F(ANTON, 60), RED)


MANILA = (232, 200, 140); MANILA_D = (196, 160, 98); PAPER = (250, 246, 236)


def _folder(img, box, tab="CASE FILE"):
    x0, y0, x1, y1 = box
    rrect(img, (x0, y0 - 50, x0 + 300, y0 + 30), 22, MANILA_D)
    ctext(img, (x0 + 150, y0 - 14), tab, F(ANTON, 36), (70, 46, 14))
    rrect(img, (x0, y0, x1, y1), 30, MANILA, outline=MANILA_D, width=5)


def _redstamp(img, txt, xy, lt, ta, fs=60, rot=-8, col=None):
    col = col or RED
    if lt < ta: return
    p = prog(lt, ta, 0.25); s_ = 1.8 - 0.8 * eback(p)
    f = F(POPB if any(ord(c) > 127 for c in txt) else ANTON, fs)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1))); tw, th, b = text_w(tmp, txt, f)
    st = Image.new("RGBA", (tw + 70, th + 60), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([4, 4, st.width - 4, st.height - 4], 14, outline=tuple(col) + (235,), width=8)
    sd.text((st.width / 2, st.height / 2), txt, font=f, fill=tuple(col) + (235,), anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    st = st.resize((max(1, int(st.width * s_)), max(1, int(st.height * s_))))
    img.alpha_composite(st, (int(xy[0] - st.width / 2), int(xy[1] - st.height / 2)))


def sc_casefile(img, sp, sc, lt):
    t_man = sp.wt(sc, sc["man_word"]); t_x4 = sp.wt(sc, sc["x4_word"]); t_bull = sp.wt(sc, sc["bull_word"]); t_q = sp.wt(sc, sc["q_word"])
    p0 = eback(prog(lt, 0, 0.5))
    _folder(img, (120, 420 + (1 - p0) * 300, 960, 1240 + (1 - p0) * 300), "CASE FILE")
    if p0 < 0.95: return
    glow_text(img, (W / 2, 560), "1992", F(ANTON, 190), WHITE, GOLD, 14, scale=1 + 0.15 * (1 - eo(prog(lt, 0, 0.8))))
    if lt >= t_man - 0.2:
        q = eback(prog(lt, t_man - 0.2, 0.4))
        person(img, 330, 900, 2.1 * q, (60, 52, 44))
        if q > 0.8: ctext(img, (330, 790), "?", F(ANTON, 90), MANILA)
    if lt >= t_x4 - 0.3:
        q = eo(prog(lt, t_x4 - 0.3, 0.9)); d = ImageDraw.Draw(img)
        x0, y0, x1, y1 = 520, 1080, 900, 760
        pts = [(x0 + (x1 - x0) * u, y0 - (y0 - y1) * (u ** 1.8) + 14 * math.sin(u * 30) * (1 - u)) for u in [i / 30 * q for i in range(31)]]
        d.line(pts, fill=GREEN, width=10)
        if q > 0.5: ctext(img, (720, 1140), "SENSEX 4x", F(ANTON, 52), GREEN)
    if lt >= t_bull - 0.1:
        _redstamp(img, "BIG BULL", (W / 2, 1310), lt, t_bull - 0.1, 70, -4, GOLD)
    if lt >= t_q - 0.15:
        _redstamp(img, "पैसा किसका?", (W / 2, 700), lt, t_q - 0.15, 66, 8)


def sc_bullrun(img, sp, sc, lt):
    ta = sp.wt(sc, sc["a_word"]); tb = sp.wt(sc, sc["b_word"]); tacc = sp.wt(sc, sc["acc_word"]); t9 = sp.wt(sc, sc["k9_word"])
    glow_text(img, (W / 2, 330), "THE BULL RUN", F(ANTON, 84), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    gx0, gx1, gy0, gy1 = 150, 930, 430, 900
    rrect(img, (110, 400, 970, 960), 30, CARD, outline=LINE, width=3)
    for k in range(5):
        y = gy1 - k * (gy1 - gy0) / 4; d.line([(gx0, y), (gx1, y)], fill=LINE, width=1)
    lo, hi = 800, 4800
    pts_raw = [(0, 1194), (.1, 1250), (.2, 1400), (.3, 1600), (.4, 1800), (.5, 1950), (.6, 2100), (.7, 2600), (.8, 3100), (.88, 3600), (.95, 4200), (1, 4467)]
    q = eo(prog(lt, ta, tb - ta + 0.4)) if lt >= ta else 0
    if q > 0:
        pts = []
        for (u0, v0), (u1, v1) in zip(pts_raw, pts_raw[1:]):
            if u0 > q: break
            uu = min(u1, q); vv = v0 + (v1 - v0) * (uu - u0) / (u1 - u0)
            if not pts: pts.append((gx0 + u0 * (gx1 - gx0), gy1 - (v0 - lo) / (hi - lo) * (gy1 - gy0)))
            pts.append((gx0 + uu * (gx1 - gx0), gy1 - (vv - lo) / (hi - lo) * (gy1 - gy0)))
        if len(pts) > 1: d.line(pts, fill=GREEN, width=9, joint="curve")
        ex, ey = pts[-1]; d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=GOLD)
        val = 1194 + (4467 - 1194) * (q ** 1.6)
        ctext(img, (ex - 20, ey - 50), f"{val:,.0f}", F(ANTON, 54), GREEN, "rm")
    ctext(img, (gx0, 935), "APR 1991", F(POPB, 28), MUTED, "lm"); ctext(img, (gx1, 935), "APR 1992", F(POPB, 28), MUTED, "rm")
    if lt >= tb:
        _redstamp(img, "+274%", (760, 700), lt, tb, 64, 6, GREEN)
    if lt >= tacc - 0.3:
        p = eback(prog(lt, tacc - 0.3, 0.4))
        rrect(img, (110 + (1 - p) * 900, 1000, 970 + (1 - p) * 900, 1330), 30, CARD, outline=GOLD, width=4)
        if p > 0.8:
            ctext(img, (160, 1050), "ACC SHARE", F(ANTON, 50), WHITE, "lm")
            qq = eo(prog(lt, tacc + 0.6, t9 - tacc + 0.2))
            v = 200 + (9000 - 200) * qq ** 2
            ctext(img, (160, 1130), "₹200", F(ANTON, 60), MUTED, "lm")
            rrect(img, (330, 1105, 330 + 420 * max(0.03, qq), 1155), 25, GOLD)
            ctext(img, (930, 1130), f"₹{v:,.0f}", F(ANTON, 64), GOLD, "rm")
            if qq > 0.95: ctext(img, (W / 2, 1250), "45x · sirf kuch mahino me", F(POPB, 40), RED)


def _bankbox(img, cx, cy, w, label, col):
    d = ImageDraw.Draw(img)
    rrect(img, (cx - w, cy - 80, cx + w, cy + 90), 24, CARD, outline=col, width=5)
    d.polygon([(cx - w + 20, cy - 80), (cx, cy - 135), (cx + w - 20, cy - 80)], fill=col)
    for k in range(4):
        x = cx - w * 0.6 + k * w * 0.4; d.rectangle([x - 10, cy - 60, x + 10, cy + 40], fill=col)
    ctext(img, (cx, cy + 65), label, F(POPB, 30), WHITE)


def sc_fakebr(img, sp, sc, lt):
    tr = sp.wt(sc, sc["br_word"]); tf = sp.wt(sc, sc["fake_word"]); tbig = sp.wt(sc, sc["big_word"]); tm = sp.wt(sc, sc["mkt_word"])
    glow_text(img, (W / 2, 330), "THE SECRET", F(ANTON, 84), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    _bankbox(img, 260, 560, 150, "Chhota bank", MUTED)
    if lt >= tr - 0.3:
        p = eo(prog(lt, tr - 0.3, 0.6)); x = 260 + 420 * p
        rrect(img, (x + 60, 470, x + 300, 650), 10, PAPER, outline=LINE, width=3)
        ctext(img, (x + 180, 505), "BANK RECEIPT", F(ANTON, 30), (40, 40, 60))
        for k in range(4): d.line([(x + 85, 545 + k * 25), (x + 275, 545 + k * 25)], fill=(190, 190, 200), width=5)
        if lt >= tf: _redstamp(img, "FAKE", (x + 180, 575), lt, tf, 54, -12)
    if lt >= tbig - 0.3:
        p = eback(prog(lt, tbig - 0.3, 0.4))
        _bankbox(img, W / 2, 900 + (1 - p) * 400, 230, "Bade banks ka paisa", GOLD)
        d.line([(W / 2, 700), (W / 2, 770)], fill=GOLD, width=6)
    if lt >= tm - 0.3:
        p = eo(prog(lt, tm - 0.3, 0.5))
        rrect(img, (170, 1110, 910, 1330), 26, CARD, outline=GREEN, width=5)
        ctext(img, (W / 2, 1155), "SHARE MARKET", F(ANTON, 50), GREEN)
        for k in range(7):
            x = 260 + k * 95; h = (20 + k * 12) * p
            d.line([(x, 1300 - h - 20), (x, 1300)], fill=GREEN, width=4)
            d.rectangle([x - 18, min(1300 - h, 1286), x + 18, 1290], fill=GREEN)
        for k in range(6):
            u = ((lt - tm) * 1.6 + k / 6) % 1
            if lt >= tm: coin(img, W / 2 + 40 * math.sin(k * 2.1), 1000 + 110 * u, 20)


def sc_newspaper(img, sp, sc, lt):
    th = sp.wt(sc, sc["head_word"]); tn = sp.wt(sc, sc["name_word"])
    p = eo(prog(lt, 0, 0.7)); rot = (1 - p) * 540; s_ = 0.15 + 0.85 * p
    pg = Image.new("RGBA", (860, 980), (0, 0, 0, 0)); pd = ImageDraw.Draw(pg)
    pd.rounded_rectangle([0, 0, 859, 979], 18, fill=PAPER + (255,), outline=(60, 60, 70, 255), width=4)
    pd.text((430, 70), "BOMBAY · 23 APRIL 1992", font=F(POPB, 34), fill=(60, 60, 70, 255), anchor="mm")
    pd.line([(40, 110), (820, 110)], fill=(40, 40, 50, 255), width=5)
    pd.text((430, 200), "SECURITIES", font=F(ANTON, 110), fill=(20, 22, 34, 255), anchor="mm")
    pd.text((430, 320), "SCAM EXPOSED", font=F(ANTON, 110), fill=(20, 22, 34, 255), anchor="mm")
    for k in range(14):
        y = 430 + k * 36; w_ = 380 if k % 5 == 4 else 780
        pd.line([(40, y), (40 + w_ * (0.95 if k % 2 else 1), y)], fill=(185, 185, 195, 255), width=12)
    if rot > 0.5: pg = pg.rotate(rot, expand=True, resample=Image.BICUBIC)
    pg = pg.resize((max(1, int(pg.width * s_)), max(1, int(pg.height * s_))))
    img.alpha_composite(pg, (int(W / 2 - pg.width / 2), int(860 - pg.height / 2)))
    if p > 0.98:
        if lt >= tn - 0.2:
            q = eback(prog(lt, tn - 0.2, 0.4))
            rrect(img, (150, 1200, 150 + 780 * q, 1290), 40, INK if THEME == "ivory" else CARD2)
            if q > 0.7: ctext(img, (W / 2, 1245), "Report: Sucheta Dalal · Times of India", F(POPB, 32), PURE)
        if lt >= th - 0.1:
            _stampbox(img, "SBI: ₹500 Cr ka hisaab nahi!", 1020, RED, lt, th - 0.1, 52, -3, 900)


def sc_bubble(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pop_word"]); tc0 = sp.wt(sc, sc["c0_word"]); tc1 = sp.wt(sc, sc["c1_word"]); tw = sp.wt(sc, sc["wipe_word"]); tj = sp.wt(sc, sc["jc_word"]); tv = sp.wt(sc, sc["val_word"])
    glow_text(img, (W / 2, 330), "THE CRASH", F(ANTON, 84), WHITE, RED, 8)
    d = ImageDraw.Draw(img)
    if lt < tp + 0.05:
        r = 210 + 14 * math.sin(lt * 6) + 30 * lt
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.ellipse([W / 2 - r, 720 - r, W / 2 + r, 720 + r], fill=GOLD + (60,), outline=GOLD + (220,), width=8)
        ld.ellipse([W / 2 - r * 0.55, 720 - r * 0.75, W / 2 - r * 0.25, 720 - r * 0.45], fill=PURE + (170,))
        img.alpha_composite(lay)
        ctext(img, (W / 2, 690), "SENSEX", F(ANTON, 56), WHITE); ctext(img, (W / 2, 770), "4,467", F(ANTON, 100), GOLD)
    elif lt < tp + 0.6:
        q = (lt - tp) / 0.6
        for k in range(18):
            a = k / 18 * 2 * math.pi; rr = 120 + 360 * eo(q)
            x = W / 2 + math.cos(a) * rr; y = 720 + math.sin(a) * rr; s = 16 * (1 - q)
            d.ellipse([x - s, y - s, x + s, y + s], fill=GOLD)
    if lt >= tc0 - 0.2:
        rrect(img, (110, 440, 970, 1000), 30, CARD, outline=RED, width=4)
        gx0, gx1, gy0, gy1 = 160, 920, 500, 920; lo, hi = 2000, 4700
        q = eo(prog(lt, tc0 - 0.2, tc1 - tc0 + 0.6))
        raw = [(0, 4467), (.15, 4100), (.3, 3600), (.45, 3300), (.6, 3000), (.75, 2850), (.9, 2650), (1, 2529)]
        pts = []
        for (u0, v0), (u1, v1) in zip(raw, raw[1:]):
            if u0 > q: break
            uu = min(u1, q); vv = v0 + (v1 - v0) * (uu - u0) / (u1 - u0)
            if not pts: pts.append((gx0, gy1 - (v0 - lo) / (hi - lo) * (gy1 - gy0)))
            pts.append((gx0 + uu * (gx1 - gx0), gy1 - (vv - lo) / (hi - lo) * (gy1 - gy0) + 8 * math.sin(uu * 40)))
        if len(pts) > 1: d.line(pts, fill=RED, width=9, joint="curve")
        ex, ey = pts[-1] if pts else (gx0, gy0)
        ctext(img, (190, 470), "4,467  (APR)", F(POPB, 30), MUTED, "lm")
        if q > 0.97:
            ctext(img, (ex, ey + 45), "2,529 (AUG)", F(ANTON, 46), RED, "rm")
            _redstamp(img, "-43%", (700, 600), lt, tc1 + 0.2, 70, -6)
    if lt >= tw - 0.2:
        p = eback(prog(lt, tw - 0.2, 0.4))
        rrect(img, (150, 1030, 150 + 780 * p, 1120), 40, RED)
        if p > 0.7: ctext(img, (W / 2, 1075), "Market cap: ₹1 lakh crore+ saaf", F(POPB, 40), PURE)
    if lt >= tj - 0.2:
        p = eback(prog(lt, tj - 0.2, 0.4))
        rrect(img, (150, 1150, 930, 1330), 30, CARD, outline=GOLD, width=4, alpha=int(255 * clamp(p)))
        if p > 0.7:
            ctext(img, (W / 2, 1195), "RBI · Janakiraman Committee", F(POPB, 32), MUTED)
            if lt >= tv - 0.2:
                v = 4024 * eo(prog(lt, tv - 0.2, 0.8))
                ctext(img, (W / 2, 1275), f"SCAM: ₹{v:,.0f} CRORE", F(ANTON, 70), RED)


def sc_dossier(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), sc.get("title", "THE END"), F(ANTON, 84), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    vis = [(k, c) for k, c in enumerate(sc["cards"]) if lt >= sp.wt(sc, c[2]) - 0.25]
    pins = [(c[3], c[4] - 120) for k, c in vis]
    if len(pins) > 1: d.line(pins, fill=RED, width=5)
    for k, (date, txt, wk, x, y, rot) in vis:
        ta = sp.wt(sc, wk) - 0.25; p = eback(prog(lt, ta, 0.4))
        cd = Image.new("RGBA", (520, 260), (0, 0, 0, 0)); cdd = ImageDraw.Draw(cd)
        cdd.rounded_rectangle([0, 0, 519, 259], 16, fill=PAPER + (255,), outline=(120, 110, 90, 255), width=3)
        cdd.text((260, 85), date, font=F(ANTON, 58), fill=tuple(RED if k else GOLD) + (255,), anchor="mm")
        cdd.text((260, 180), txt, font=F(POPB, 40), fill=(20, 22, 34, 255), anchor="mm")
        cd = cd.rotate(rot, expand=True, resample=Image.BICUBIC)
        s_ = 1.6 - 0.6 * p; cd = cd.resize((max(1, int(cd.width * s_)), max(1, int(cd.height * s_))))
        img.alpha_composite(cd, (int(x - cd.width / 2), int(y - cd.height / 2)))
    for (x, y) in pins: d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=RED, outline=PURE, width=3)
    ctext(img, (W / 2, 1335), sc["foot"], F(POPM, 26), MUTED)


def _star(d, cx, cy, r, col):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)


def sc_fromto(img, sp, sc, lt):
    ts = sp.wt(sc, sc["seller_word"]); tt_ = sp.wt(sc, sc["star_word"]); ta = sp.wt(sc, sc["ab_word"])
    d = ImageDraw.Draw(img)
    p = eback(prog(lt, ts - 0.3, 0.4))
    rrect(img, (110, 470 + (1 - p) * 200, 500, 900 + (1 - p) * 200), 30, CARD, outline=MUTED, width=4)
    if p > 0.7:
        person(img, 305, 640, 1.5, MUTED)
        for k in range(3):
            d.rounded_rectangle([200 + k * 75, 770, 255 + k * 75, 820], 8, fill=MANILA_D)
        ctext(img, (305, 870), "SALESMAN", F(ANTON, 44), MUTED)
    if lt >= tt_ - 0.3:
        q = eo(prog(lt, tt_ - 0.3, 0.6))
        x0, y0, x1, y1 = 500, 690, 580, 690
        d.line([(500, 690), (500 + 80 * q, 690)], fill=GOLD, width=10)
        if q > 0.9: d.polygon([(585, 665), (620, 690), (585, 715)], fill=GOLD)
        pp = eback(prog(lt, tt_, 0.45))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([620, 420, 1000, 960], fill=GOLD + (int(90 * pp),))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(30)))
        rrect(img, (640, 470 + (1 - pp) * 200, 970, 900 + (1 - pp) * 200), 30, CARD, outline=GOLD, width=6)
        if pp > 0.7:
            _star(d, 805, 540, 46 + 6 * math.sin(lt * 5), GOLD)
            person(img, 805, 690, 1.4, GOLD, glow=True)
            ctext(img, (805, 870), "BIG BULL", F(ANTON, 48), GOLD)
    if lt >= ta - 0.1:
        _stampbox(img, "Stock Market ka AMITABH BACHCHAN", 1080, GOLD, lt, ta - 0.1, 46, -2, 980)
    if lt >= sp.wt(sc, sc["story_word"]):
        ctext(img, (W / 2, 1240), "Mehnat wali kahani · 1954 se 1990", F(POPB, 38), WHITE, alpha=int(255 * eo(prog(lt, sp.wt(sc, sc["story_word"]), 0.4))))


def sc_journey(img, sp, sc, lt):
    tb = sp.wt(sc, sc["born_word"]); tv = sp.wt(sc, sc["village_word"]); tm = sp.wt(sc, sc["mum_word"]); tr = sp.wt(sc, sc["rai_word"]); tc = sp.wt(sc, sc["cricket_word"])
    glow_text(img, (W / 2, 330), "THE BEGINNING", F(ANTON, 84), WHITE, GOLD, 8)
    p = eback(prog(lt, tb, 0.4))
    rrect(img, (140, 410, 140 + 800 * p, 560), 30, CARD, outline=GOLD, width=4)
    if p > 0.8:
        ctext(img, (W / 2, 455), "BORN", F(POPB, 30), MUTED); ctext(img, (W / 2, 515), "29 JULY 1954", F(ANTON, 64), GOLD)
    d = ImageDraw.Draw(img)
    stops = [("PANELI MOTI", "Gujarat", 260, 760, tv), ("MUMBAI", "Borivali", 800, 820, tm), ("RAIPUR", "School + cricket", 300, 1060, tr)]
    shown = [s for s in stops if lt >= s[4] - 0.2]
    for (a, b) in zip(shown, shown[1:]):
        q = eo(prog(lt, b[4] - 0.2, 0.5))
        x = a[2] + (b[2] - a[2]) * q; y = a[3] + (b[3] - a[3]) * q
        for k in range(24):
            u = k / 24
            if u > q: break
            xx = a[2] + (b[2] - a[2]) * u; yy = a[3] + (b[3] - a[3]) * u
            d.ellipse([xx - 5, yy - 5, xx + 5, yy + 5], fill=GOLD)
    for nm, sub, x, y, t0 in shown:
        q = eback(prog(lt, t0 - 0.2, 0.4)); r = 26 * q
        d.ellipse([x - r, y - r, x + r, y + r], fill=RED, outline=PURE, width=4)
        if q > 0.7:
            ctext(img, (x, y - 70), nm, F(ANTON, 50), WHITE); ctext(img, (x, y + 55), sub, F(POPB, 28), MUTED)
    if lt >= tc - 0.2:
        q = eback(prog(lt, tc - 0.2, 0.4)); cx, cy = 780, 1130
        d.rounded_rectangle([cx - 14, cy - 110 * q, cx + 14, cy + 20], 8, fill=MANILA_D)
        d.ellipse([cx + 40, cy - 20, cx + 80, cy + 20], fill=RED)
        ctext(img, (cx, cy + 70), "CRICKETER", F(ANTON, 40), GOLD, alpha=int(255 * clamp(q)))


def sc_jobs(img, sp, sc, lt):
    ty_ = sp.wt(sc, sc["yrs_word"]); tn = sp.wt(sc, sc["never_word"])
    glow_text(img, (W / 2, 330), "THE STRUGGLE", F(ANTON, 84), WHITE, GOLD, 8)
    if lt >= ty_ - 0.3:
        q = eo(prog(lt, ty_ - 0.3, 0.8)); n = int(round(8 * q))
        ctext(img, (W / 2, 470), f"{n} SAAL", F(ANTON, 90), RED)
        ctext(img, (W / 2, 545), "chhoti-chhoti naukriyan", F(POPB, 34), MUTED)
    d = ImageDraw.Draw(img)
    for k, (lab, wk) in enumerate(sc["jobs"]):
        ta = sp.wt(sc, wk) - 0.2
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.4)); r_, c = divmod(k, 2)
        x = 140 + c * 420; y = 620 + r_ * 300
        fl = abs(math.cos((1 - p) * math.pi / 2)); w_ = 380 * max(0.05, fl)
        rrect(img, (x + 190 - w_ / 2, y, x + 190 + w_ / 2, y + 260), 26, CARD, outline=GOLD, width=4)
        if fl > 0.7:
            cx, cy = x + 190, y + 100
            if k == 0:
                for j in range(3): d.rounded_rectangle([cx - 70 + j * 50, cy - 30, cx - 30 + j * 50, cy + 40], 8, fill=(170, 120, 200))
            elif k == 1:
                d.polygon([(cx - 60, cy + 40), (cx + 60, cy + 40), (cx + 40, cy - 40), (cx - 40, cy - 40)], fill=(150, 150, 160))
            elif k == 2:
                d.polygon([(cx, cy + 50), (cx - 55, cy - 10), (cx - 30, cy - 45), (cx + 30, cy - 45), (cx + 55, cy - 10)], fill=(90, 180, 230))
            else:
                d.rounded_rectangle([cx - 45, cy - 50, cx + 45, cy + 50], 10, fill=PAPER, outline=LINE, width=3)
                for j in range(3): d.line([(cx - 30, cy - 25 + j * 22), (cx + 30, cy - 25 + j * 22)], fill=LINE, width=4)
            ctext(img, (x + 190, y + 210), lab, F(ANTON, 46), WHITE)
    if lt >= tn - 0.1:
        _stampbox(img, "HAAR NAHI MAANI", 1300, GREEN, lt, tn - 0.1, 58, -3, 760)


def sc_stairs(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "THE CLIMB", F(ANTON, 84), WHITE, GOLD, 8)
    steps = sc["steps"]; n = len(steps); top = -1
    for k, (lab, sub, wk) in enumerate(steps):
        if lt >= sp.wt(sc, wk) - 0.25: top = k
    for k, (lab, sub, wk) in enumerate(steps):
        x0 = 110 + k * 215; y0 = 1250 - (k + 1) * 170
        ta = sp.wt(sc, wk) - 0.25
        p = eo(prog(lt, ta, 0.4)) if lt >= ta else 0
        col = GOLD if k == n - 1 else CARD2
        rrect(img, (x0, y0 + (1 - p) * 60, x0 + 205, 1250), 14, col if p > 0 else CARD, outline=LINE, width=2, alpha=int(255 * max(0.25, p)))
        if p > 0.5:
            ctext(img, (x0 + 102, y0 + 45), lab, F(ANTON, 36), PURE if k == n - 1 else WHITE)
            ctext(img, (x0 + 102, y0 + 90), sub, F(POPB, 24), PURE if k == n - 1 else MUTED)
    if top >= 0:
        tt0 = sp.wt(sc, steps[top][2]) - 0.25; q = eo(prog(lt, tt0, 0.5))
        kprev = max(0, top - 1)
        xa = 110 + kprev * 215 + 102; ya = 1250 - (kprev + 1) * 170
        xb = 110 + top * 215 + 102; yb = 1250 - (top + 1) * 170
        x = xa + (xb - xa) * q; y = ya + (yb - ya) * q - 40 * math.sin(q * math.pi)
        person(img, x, y - 100, 1.0, RED, glow=(top == n - 1))


def sc_replace(img, sp, sc, lt):
    tp = sp.wt(sc, sc["plant_word"]); tc = sp.wt(sc, sc["cheap_word"]); tt_ = sp.wt(sc, sc["term_word"])
    glow_text(img, (W / 2, 330), "THE VISION", F(ANTON, 84), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    tilt = eo(prog(lt, tc, 0.7)) if lt >= tc else 0
    cx, cy = W / 2, 760; L = 300; ang = -0.22 * tilt
    d.polygon([(cx - 40, cy + 330), (cx + 40, cy + 330), (cx, cy)], fill=LINE)
    xl, yl = cx - L * math.cos(ang), cy - L * math.sin(ang); xr, yr = cx + L * math.cos(ang), cy + L * math.sin(ang)
    d.line([(xl, yl), (xr, yr)], fill=WHITE, width=10)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=GOLD)
    if lt >= tp - 0.2:
        q = eback(prog(lt, tp - 0.2, 0.4))
        rrect(img, (xl - 160, yl + 20, xl + 160, yl + 300 * q), 24, CARD, outline=RED, width=4)
        if q > 0.8:
            d.rectangle([xl - 90, yl + 110, xl + 60, yl + 200], fill=(150, 150, 160)); d.rectangle([xl + 70, yl + 60, xl + 100, yl + 200], fill=(150, 150, 160))
            ctext(img, (xl, yl + 240), "NAYI FACTORY", F(ANTON, 40), RED); ctext(img, (xl, yl + 282), "= MEHENGI", F(POPB, 26), RED)
    if lt >= tc - 0.4:
        q = eback(prog(lt, tc - 0.4, 0.4))
        rrect(img, (xr - 160, yr + 20, xr + 160, yr + 300 * q), 24, CARD, outline=GREEN, width=4)
        if q > 0.8:
            ctext(img, (xr, yr + 140), "ACC", F(ANTON, 90), GREEN)
            ctext(img, (xr, yr + 240), "SHARE", F(ANTON, 40), GREEN); ctext(img, (xr, yr + 282), "= SASTA", F(POPB, 26), GREEN)
    if lt >= tt_ - 0.1:
        _stampbox(img, "REPLACEMENT COST THEORY", 1290, GOLD, lt, tt_ - 0.1, 50, -2, 900)


def sc_spotlight(img, sp, sc, lt):
    tm = sp.wt(sc, sc["mag_word"]); tt_ = sp.wt(sc, sc["title_word"]); tc = sp.wt(sc, sc["crowd_word"])
    d = ImageDraw.Draw(img)
    p = eo(prog(lt, tm - 0.3, 0.6))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.polygon([(W / 2 - 60, 280), (W / 2 + 60, 280), (W / 2 + 330, 980), (W / 2 - 330, 980)], fill=GOLD + (int(70 * p),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(20)))
    if lt >= tm - 0.3:
        q = eback(prog(lt, tm - 0.3, 0.5)); rot = (1 - q) * 25
        mg = Image.new("RGBA", (560, 700), (0, 0, 0, 0)); md = ImageDraw.Draw(mg)
        md.rounded_rectangle([0, 0, 559, 699], 16, fill=PAPER + (255,), outline=GOLD + (255,), width=6)
        md.rectangle([0, 0, 559, 110], fill=RED + (255,))
        md.text((280, 58), "BUSINESS · 1990", font=F(ANTON, 60), fill=PURE + (255,), anchor="mm")
        person_l = Image.new("RGBA", (560, 700), (0, 0, 0, 0))
        md.ellipse([230, 170, 330, 270], fill=(60, 52, 44, 255)); md.rounded_rectangle([190, 280, 370, 470], 50, fill=(60, 52, 44, 255))
        _star(md, 450, 200, 40, GOLD + (255,))
        if lt >= tt_ - 0.2:
            md.text((280, 540), "THE BIG BULL", font=F(ANTON, 72), fill=(20, 22, 34, 255), anchor="mm")
            md.text((280, 620), "Stock Market ka Amitabh", font=F(POPB, 34), fill=RED + (255,), anchor="mm")
        mg = mg.rotate(rot, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(mg, (int(W / 2 - mg.width / 2), int(700 - mg.height / 2 + (1 - q) * 300)))
    if lt >= tc - 0.3:
        for k in range(9):
            ta = tc - 0.3 + k * 0.12
            if lt < ta: continue
            q = eback(prog(lt, ta, 0.3)); x = 150 + k * 97
            person(img, x, 1170, 0.85 * q, GOLD if (lt - ta) > 0.4 else MUTED)
        ctext(img, (W / 2, 1300), "Middle class + share market = pehli baar", F(POPB, 36), WHITE, alpha=int(255 * eo(prog(lt, tc + 0.6, 0.4))))



def sc_ipoticket(img, sp, sc, lt):
    tp = sp.wt(sc, sc["price_word"]); tw = sp.wt(sc, sc["wait_word"]); t5 = sp.wt(sc, sc["five_word"])
    p = eback(prog(lt, 0, 0.5))
    tk = Image.new("RGBA", (820, 520), (0, 0, 0, 0)); td = ImageDraw.Draw(tk)
    td.rounded_rectangle([0, 0, 819, 519], 40, fill=PAPER + (255,), outline=GOLD + (255,), width=8)
    for k in range(12): td.ellipse([598, 20 + k * 42, 618, 40 + k * 42], fill=(225, 215, 190, 255))
    td.text((300, 110), "IPO", font=F(ANTON, 120), fill=(20, 22, 34, 255), anchor="mm")
    td.text((300, 230), "OYO · PRISM", font=F(ANTON, 70), fill=RED + (255,), anchor="mm")
    td.text((300, 330), "11 - 15 DEC 2026", font=F(POPB, 40), fill=(90, 90, 100, 255), anchor="mm")
    td.text((300, 420), "Issue: ₹3,350 Cr", font=F(POPB, 40), fill=(90, 90, 100, 255), anchor="mm")
    td.text((712, 200), "₹", font=F(ANTON, 90), fill=GREEN + (255,), anchor="mm")
    td.text((712, 320), "13", font=F(ANTON, 130), fill=GREEN + (255,), anchor="mm") if lt >= tp - 0.2 else None
    rot = 6 * math.sin(lt * 2.2) * (1 - 0.5 * clamp(lt / 3))
    tk = tk.rotate(rot, expand=True, resample=Image.BICUBIC)
    s_ = 0.3 + 0.7 * p; tk = tk.resize((max(1, int(tk.width * s_)), max(1, int(tk.height * s_))))
    img.alpha_composite(tk, (int(W / 2 - tk.width / 2), int(730 - tk.height / 2)))
    if lt >= 0.8: _redstamp(img, "OPEN TODAY", (760, 470), lt, 0.8, 54, 10, GREEN)
    if lt >= tw - 0.1: _stampbox(img, "RUKO! Pehle ye 5 baatein", 1080, RED, lt, tw - 0.1, 52, -2, 860)
    if lt >= t5 - 0.2:
        d = ImageDraw.Draw(img)
        for k in range(5):
            q = eback(prog(lt, t5 - 0.2 + k * 0.08, 0.3)); x = W / 2 - 240 + k * 120; r = 42 * q
            d.ellipse([x - r, 1230 - r, x + r, 1230 + r], fill=GOLD)
            if q > 0.8: ctext(img, (x, 1230), str(k + 1), F(ANTON, 50), PURE)


def sc_ipodetails(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "IPO DETAILS", F(ANTON, 84), WHITE, GOLD, 8)
    for k, (lab, val, wk) in enumerate(sc["rows"]):
        ta = sp.wt(sc, wk) - 0.25
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.35)); y = 430 + k * 125
        rrect(img, (110 + (1 - p) * 300, y, 970, y + 105), 26, CARD, outline=LINE, width=3, alpha=int(255 * clamp(p)))
        if p > 0.6:
            ctext(img, (150, y + 52), lab, F(POPB, 34), MUTED, "lm"); ctext(img, (935, y + 52), val, F(ANTON, 54), GOLD if k < 3 else WHITE, "rm")
    td_ = sp.wt(sc, sc["cal_word"]) - 0.3
    if lt >= td_:
        d = ImageDraw.Draw(img)
        days = [(11, "OPEN", GREEN), (15, "CLOSE", RED), (16, "ALLOT", MUTED), (18, "LIST", GOLD)]
        for k, (dd, lab, col) in enumerate(days):
            q = eback(prog(lt, td_ + k * 0.15, 0.35)); x = 200 + k * 227
            rrect(img, (x - 95, 1100, x + 95, 1100 + 210 * q), 22, CARD, outline=col, width=5)
            if q > 0.8:
                d.rectangle([x - 93, 1102, x + 93, 1150], fill=col)
                ctext(img, (x, 1126), "DEC", F(ANTON, 34), PURE); ctext(img, (x, 1215), str(dd), F(ANTON, 80), WHITE); ctext(img, (x, 1285), lab, F(POPB, 26), col)


def sc_moneysplit(img, sp, sc, lt):
    ti = sp.wt(sc, sc["issue_word"]); tf = sp.wt(sc, sc["fresh_word"]); td_ = sp.wt(sc, sc["debt_word"])
    glow_text(img, (W / 2, 330), "#1  PAISA KAHAN JAYEGA?", F(ANTON, 70), WHITE, GOLD, 8)
    if lt >= ti - 0.2:
        v = 3350 * eo(prog(lt, ti - 0.2, 0.9))
        ctext(img, (W / 2, 470), f"₹{v:,.0f} CR", F(ANTON, 110), GOLD)
    x0, x1, y0, y1 = 120, 960, 560, 760
    rrect(img, (x0, y0, x1, y1), 30, CARD, outline=LINE, width=3)
    if lt >= td_ - 0.3:
        q = eo(prog(lt, td_ - 0.3, 0.8)); xs = x0 + (x1 - x0) * 0.75 * q
        rrect(img, (x0, y0, xs, y1), 30, RED)
        rrect(img, (xs + 8, y0, x1, y1), 30, GREEN, alpha=int(255 * q))
        if q > 0.9:
            ctext(img, ((x0 + xs) / 2, 640), "KARZ CHUKANA", F(ANTON, 50), PURE); ctext(img, ((x0 + xs) / 2, 705), "₹2,512.5 Cr · 75%", F(POPB, 32), PURE)
            ctext(img, ((xs + x1) / 2, 660), "BAAKI", F(ANTON, 38), PURE)
    if lt >= tf - 0.1:
        _redstamp(img, "100% FRESH · 0 OFS", (W / 2, 900), lt, tf - 0.1, 60, -4, GREEN)
    if lt >= sp.wt(sc, sc["nosell_word"]):
        ctext(img, (W / 2, 1060), "Koi purana investor share nahi bech raha", F(POPB, 36), WHITE, alpha=int(255 * eo(prog(lt, sp.wt(sc, sc["nosell_word"]), 0.4))))
    if lt >= td_ + 0.8:
        ctext(img, (W / 2, 1140), "Paisa Singapore subsidiary ka loan chukane me", F(POPM, 30), MUTED)


def sc_valdrop(img, sp, sc, lt):
    tv = sp.wt(sc, sc["val_word"]); td_ = sp.wt(sc, sc["deal_word"]); tp = sp.wt(sc, sc["pct_word"])
    glow_text(img, (W / 2, 330), "#2  VALUATION", F(ANTON, 80), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img); base = 1150; sc_ = 105
    bars = [("2024 DEAL", 4.6, MUTED, td_), ("IPO 2026", 2.4, GOLD, tv)]
    for k, (lab, v, col, ta) in enumerate(bars):
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.8)); x = 300 + k * 480; h = v * sc_ * q
        rrect(img, (x - 130, base - h, x + 130, base), 24, col)
        ctext(img, (x, base - h - 50), f"${v * q:.1f} BN", F(ANTON, 64), col)
        ctext(img, (x, base + 45), lab, F(POPB, 32), WHITE)
    if lt >= tv:
        ctext(img, (W / 2, 470), "IPO mcap ≈ ₹22,957 Cr", F(POPB, 40), WHITE)
    if lt >= tp - 0.1:
        _redstamp(img, "-48%", (W / 2 + 20, 820), lt, tp - 0.1, 90, -6)


def sc_profitbars(img, sp, sc, lt):
    tpr = sp.wt(sc, sc["profit_word"]); ti = sp.wt(sc, sc["inc_word"]); tp2 = sp.wt(sc, sc["p2_word"])
    glow_text(img, (W / 2, 330), "#3  PROFIT ME HAI", F(ANTON, 80), WHITE, GREEN, 8)
    d = ImageDraw.Draw(img)
    data = [("FY24", 5542, 230), ("FY25", 6326, 245), ("FY26", 9698, 994)]
    base = 1150
    for k, (fy, inc, pat) in enumerate(data):
        x = 240 + k * 300
        qi = eo(prog(lt, tpr - 0.3 + k * 0.25, 0.7)) if lt >= tpr - 0.3 else 0
        hi_ = inc / 9698 * 560 * qi
        rrect(img, (x - 110, base - hi_, x - 5, base), 16, CARD2, outline=LINE, width=2)
        qp = eo(prog(lt, tp2 - 0.6 + k * 0.2, 0.7)) if lt >= tp2 - 0.6 else 0
        hp = pat / 994 * 420 * qp
        rrect(img, (x + 5, base - hp, x + 110, base), 16, GREEN)
        if qi > 0.9: ctext(img, (x - 57, base - hi_ - 30), f"{inc:,}", F(ANTON, 34), MUTED)
        if qp > 0.9: ctext(img, (x + 57, base - hp - 30), f"{pat:,}", F(ANTON, 38), GREEN)
        ctext(img, (x, base + 40), fy, F(ANTON, 44), WHITE)
    ctext(img, (180, 470), "Grey = Total income", F(POPB, 30), MUTED, "lm"); ctext(img, (580, 470), "Green = Profit (₹ Cr)", F(POPB, 30), GREEN, "lm")
    if lt >= tp2 + 0.6: _redstamp(img, "4x PROFIT JUMP", (W / 2, 1290), lt, tp2 + 0.6, 46, -3, GREEN)


def sc_risks(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "#4  RISK BHI SAMJHO", F(ANTON, 76), WHITE, RED, 8)
    d = ImageDraw.Draw(img)
    for k, (head, sub, wk) in enumerate(sc["items"]):
        ta = sp.wt(sc, wk) - 0.3
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.4)); y = 450 + k * 250
        sh = 8 * math.sin((lt - ta) * 40) * max(0, 1 - (lt - ta) * 3)
        rrect(img, (110 + sh, y, 970 + sh, y + 210), 30, CARD, outline=RED, width=5, alpha=int(255 * clamp(p)))
        if p > 0.6:
            cx, cy = 200 + sh, y + 105
            d.polygon([(cx, cy - 55), (cx - 58, cy + 45), (cx + 58, cy + 45)], fill=RED)
            ctext(img, (cx, cy + 12), "!", F(ANTON, 64), PURE)
            ctext(img, (300 + sh, y + 80), head, F(POPB, 42), WHITE, "lm"); ctext(img, (300 + sh, y + 140), sub, F(POPM, 28), MUTED, "lm")


def sc_subsmeter(img, sp, sc, lt):
    t1 = sp.wt(sc, sc["all_word"]); t2 = sp.wt(sc, sc["ret_word"])
    glow_text(img, (W / 2, 330), "#5  DAY 1 SUBSCRIPTION", F(ANTON, 70), WHITE, GOLD, 8)
    ctext(img, (W / 2, 420), "11 Dec · 10:54 am tak", F(POPB, 32), MUTED)
    rows = [("OVERALL", 0.07, t1), ("RETAIL", 0.18, t2), ("QIB", 0.07, t2 + 0.6), ("NII", 0.02, t2 + 0.8), ("EMPLOYEE", 1.14, t2 + 1.0)]
    for k, (lab, v, ta) in enumerate(rows):
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.8)); y = 500 + k * 150
        ctext(img, (120, y + 20), lab, F(ANTON, 40), WHITE, "lm")
        rrect(img, (120, y + 55, 960, y + 105), 25, CARD, outline=LINE, width=2)
        fw = min(1.0, v) * 840 * q
        rrect(img, (120, y + 55, 120 + max(50, fw), y + 105), 25, GREEN if v >= 1 else GOLD)
        ctext(img, (960, y + 20), f"{v * q:.2f}x", F(ANTON, 44), GREEN if v >= 1 else GOLD, "rm")
    d = ImageDraw.Draw(img)
    if lt >= t1: ctext(img, (W / 2, 1290), "1.00x = poora bhar gaya · abhi 3 din baaki", F(POPB, 32), MUTED)



def _flag_in(img, x, y, w, h):
    rrect(img, (x, y, x + w, y + h / 3), 8, (240, 140, 50)); rrect(img, (x, y + h / 3, x + w, y + 2 * h / 3), 0, PURE)
    rrect(img, (x, y + 2 * h / 3, x + w, y + h), 8, (40, 150, 70))
    d = ImageDraw.Draw(img); r = h / 7; d.ellipse([x + w / 2 - r, y + h / 2 - r, x + w / 2 + r, y + h / 2 + r], outline=(20, 40, 140), width=4)


def _flag_us(img, x, y, w, h):
    d = ImageDraw.Draw(img)
    for k in range(7): d.rectangle([x, y + k * h / 7, x + w, y + (k + 0.5) * h / 7], fill=(190, 40, 50))
    d.rectangle([x, y + 3.5 * h / 7, x + w, y + h], fill=None)
    for k in range(7):
        d.rectangle([x, y + (k + 0.5) * h / 7, x + w, y + (k + 1) * h / 7], fill=PURE)
    d.rectangle([x, y, x + w * 0.42, y + h * 0.55], fill=(40, 50, 120))
    for i in range(4):
        for j in range(3): d.ellipse([x + 14 + i * w * 0.09, y + 14 + j * h * 0.15, x + 22 + i * w * 0.09, y + 22 + j * h * 0.15], fill=PURE)


def sc_handshake(img, sp, sc, lt):
    ts = sp.wt(sc, sc["shake_word"]); tg = sp.wt(sc, sc["sign_word"]); tq = sp.wt(sc, sc["q_word"])
    q = eo(prog(lt, 0, ts + 0.2)) if ts > 0 else 1
    xi = -300 + 380 * q; xu = W + 40 - 380 * q
    _flag_in(img, xi, 470, 260, 175); _flag_us(img, xu, 470, 260, 175)
    ctext(img, (xi + 130, 690), "INDIA", F(ANTON, 54), WHITE); ctext(img, (xu + 130, 690), "USA", F(ANTON, 54), WHITE)
    if q > 0.95:
        d = ImageDraw.Draw(img); cx, cy = W / 2, 560; bob = 8 * math.sin(lt * 9) * max(0, 1 - (lt - ts) * 1.5)
        d.rounded_rectangle([cx - 120, cy - 35 + bob, cx, cy + 35 + bob], 30, fill=(214, 160, 120))
        d.rounded_rectangle([cx, cy - 35 - bob, cx + 120, cy + 35 - bob], 30, fill=(240, 200, 170))
    if lt >= tg - 0.1: _redstamp(img, "DEAL SIGNED", (W / 2, 860), lt, tg - 0.1, 76, -5, GREEN)
    if lt >= tg + 0.5: ctext(img, (W / 2, 990), "Interim trade agreement · 14 Dec 2026", F(POPB, 34), MUTED)
    if lt >= tq - 0.2:
        p = eback(prog(lt, tq - 0.2, 0.4))
        for k, (lab, col) in enumerate((("KISKA FAYDA?", GREEN), ("KAHAN NAZAR?", GOLD))):
            x = 140 + k * 420
            rrect(img, (x, 1080, x + 380 * p, 1180), 26, col)
            if p > 0.8: ctext(img, (x + 190, 1130), lab, F(ANTON, 46), PURE)


def sc_target500(img, sp, sc, lt):
    tg = sp.wt(sc, sc["g20_word"]); ts = sp.wt(sc, sc["sign_word"]); tt_ = sp.wt(sc, sc["tgt_word"]); tv = sp.wt(sc, sc["val_word"])
    glow_text(img, (W / 2, 330), "G20 SUMMIT · USA", F(ANTON, 76), WHITE, GOLD, 8)
    for k, (nm, role) in enumerate((("PIYUSH GOYAL", "Commerce Minister, India"), ("JAMIESON GREER", "US Trade Representative"))):
        ta = tg + 0.6 + k * 0.6
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.4)); y = 430 + k * 150
        rrect(img, (140 + (1 - p) * 600, y, 940, y + 125), 26, CARD, outline=LINE, width=3)
        if p > 0.7: ctext(img, (180, y + 45), nm, F(ANTON, 46), WHITE, "lm"); ctext(img, (180, y + 95), role, F(POPM, 28), MUTED, "lm")
    if lt >= ts: _redstamp(img, "SIGNED", (820, 520), lt, ts, 44, 10, GREEN)
    if lt >= tt_ - 0.3:
        d = ImageDraw.Draw(img); cx, cy, r = W / 2, 1060, 210
        q = eo(prog(lt, tv - 0.2, 1.2)) if lt >= tv - 0.2 else 0
        d.arc([cx - r, cy - r, cx + r, cy + r], 135, 405, fill=LINE, width=34)
        if q > 0: d.arc([cx - r, cy - r, cx + r, cy + r], 135, 135 + 270 * q, fill=GOLD, width=34)
        ctext(img, (cx, cy - 20), f"${500 * q:.0f} BN", F(ANTON, 88), GOLD)
        ctext(img, (cx, cy + 60), "Trade target · 2030", F(POPB, 32), WHITE)


def sc_tariffgate(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pct_word"]); te = sp.wt(sc, sc["exempt_word"]); tu = sp.wt(sc, sc["usd_word"])
    glow_text(img, (W / 2, 330), "TARIFF KA HISAAB", F(ANTON, 80), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    if lt >= tp - 0.3:
        q = eo(prog(lt, tp - 0.3, 0.8))
        rrect(img, (140, 420, 940, 700), 34, CARD, outline=GOLD, width=5)
        ctext(img, (W / 2, 475), "Eligible Indian goods par US tariff", F(POPB, 32), MUTED)
        ctext(img, (W / 2, 600), f"{17 * q:.0f}%", F(ANTON, 160), GOLD)
    if lt >= te - 0.3:
        n = int(1850 * eo(prog(lt, te - 0.3, 1.2)))
        rrect(img, (140, 760, 940, 1040), 34, CARD, outline=GREEN, width=5)
        ctext(img, (W / 2, 830), f"{n:,}+ PRODUCTS", F(ANTON, 80), GREEN)
        ctext(img, (W / 2, 910), "Extra tariff se BAHAR", F(POPB, 38), WHITE)
        for k in range(12):
            x = 200 + k * 58; ok = n >= (k + 1) * 150
            d.rounded_rectangle([x, 960, x + 44, 1004], 8, fill=GREEN if ok else LINE)
    if lt >= tu - 0.1: _stampbox(img, "≈ $16 BN exports exempt", 1120, GREEN, lt, tu - 0.1, 50, -2, 760)


def sc_sectorgrid(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "WINNER SECTORS", F(ANTON, 80), WHITE, GREEN, 8)
    for k, (lab, wk) in enumerate(sc["tiles"]):
        ta = sp.wt(sc, wk) - 0.2; r_, c = divmod(k, 2); x = 120 + c * 430; y = 420 + r_ * 168
        lit = lt >= ta
        p = eback(prog(lt, ta, 0.35)) if lit else 0
        rrect(img, (x, y, x + 410, y + 145), 26, GREEN if lit else CARD, outline=GREEN if lit else LINE, width=3, alpha=255 if lit else 120)
        ctext(img, (x + 205, y + 72), lab, F(ANTON, int(44 * (0.8 + 0.2 * p)) if lit else 44), PURE if lit else MUTED)


def sc_farmshield(img, sp, sc, lt):
    ts = sp.wt(sc, sc["shield_word"]); to = sp.wt(sc, sc["out_word"])
    glow_text(img, (W / 2, 330), "KISAN SURAKSHIT", F(ANTON, 80), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img); cx, cy = W / 2, 820
    p = eback(prog(lt, ts, 0.5)); s = 1.0 * p
    pts = [(cx, cy - 360 * s), (cx + 300 * s, cy - 250 * s), (cx + 270 * s, cy + 120 * s), (cx, cy + 360 * s), (cx - 270 * s, cy + 120 * s), (cx - 300 * s, cy - 250 * s)]
    if p > 0.05:
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon(pts, fill=GOLD + (60,), outline=GOLD + (255,), width=10); img.alpha_composite(lay)
    for k, (lab, wk) in enumerate(sc["items"]):
        ta = sp.wt(sc, wk) - 0.2
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.35)); y = 560 + k * 105
        rrect(img, (cx - 200, y, cx - 200 + 400 * q, y + 85), 22, CARD, outline=GOLD, width=3)
        if q > 0.8: ctext(img, (cx, y + 43), lab, F(ANTON, 44), WHITE)
    if lt >= to - 0.1: _stampbox(img, "DEAL SE BAHAR", 1270, RED, lt, to - 0.1, 54, -3, 620)


def sc_cartflow(img, sp, sc, lt):
    tv = sp.wt(sc, sc["val_word"])
    glow_text(img, (W / 2, 330), "INDIA KYA KHAREEDEGA?", F(ANTON, 72), WHITE, GOLD, 8)
    if lt >= tv - 0.3:
        v = 500 * eo(prog(lt, tv - 0.3, 1.0))
        ctext(img, (W / 2, 460), f"${v:.0f} BN", F(ANTON, 120), GOLD)
        ctext(img, (W / 2, 545), "Agle 5 saal me US products (plan)", F(POPB, 34), MUTED)
    d = ImageDraw.Draw(img)
    for k, (lab, wk) in enumerate(sc["items"]):
        ta = sp.wt(sc, wk) - 0.3
        if lt < ta: continue
        q = eo(prog(lt, ta, 0.6)); r_, c = divmod(k, 2)
        tx = 120 + c * 430; ty = 640 + r_ * 200
        y = ty - 250 * (1 - q)
        rrect(img, (tx, y, tx + 410, y + 170), 28, CARD, outline=GOLD, width=4, alpha=int(255 * clamp(q)))
        if q > 0.6: ctext(img, (tx + 205, y + 85), lab, F(ANTON, 48), WHITE)
    if lt >= sp.wt(sc, sc["items"][-1][1]) + 0.4:
        cx, cy = W / 2, 1150
        d.rounded_rectangle([cx - 150, cy - 40, cx + 150, cy + 60], 20, outline=GOLD, width=8)
        d.line([(cx - 190, cy - 70), (cx - 150, cy - 40)], fill=GOLD, width=8)
        for wx in (cx - 100, cx + 100): d.ellipse([wx - 22, cy + 70, wx + 22, cy + 114], fill=GOLD)
        ctext(img, (cx, cy + 10), "USA → INDIA", F(ANTON, 40), GOLD)



def _grid30(img, lt, t0, y0, lit_all=False, hi=None):
    for k in range(30):
        r_, c = divmod(k, 6); x = 140 + c * 135; y = y0 + r_ * 110
        ta = t0 + k * 0.05; q = eback(prog(lt, ta, 0.3)) if lt >= ta else 0
        if q <= 0: continue
        col = GOLD if (hi is not None and k == hi) else (GREEN if lit_all else CARD2)
        s = 50 * q
        rrect(img, (x + 55 - s, y + 45 - s * 0.8, x + 55 + s, y + 45 + s * 0.8), 18, col, outline=LINE, width=2)
        if q > 0.7: ctext(img, (x + 55, y + 45), str(k + 1), F(ANTON, 40), PURE if (lit_all or hi == k) else WHITE)


def sc_toolhook(img, sp, sc, lt):
    tf = sp.wt(sc, sc["free_word"]); ts = sp.wt(sc, sc["save_word"])
    q = eo(prog(lt, 0, 0.9))
    glow_text(img, (W / 2, 420), f"{int(30 * q)}", F(ANTON, 230), GOLD, GOLD, 14)
    ctext(img, (W / 2, 570), "TRADING TOOLS", F(ANTON, 80), WHITE)
    if lt >= tf - 0.1: _redstamp(img, "FREE", (840, 360), lt, tf - 0.1, 70, 12, GREEN)
    _grid30(img, lt, 0.6, 660, lit_all=lt >= sp.wt(sc, sc["unknown_word"]))
    if lt >= ts - 0.1:
        _stampbox(img, "SAVE KARO · baad me kaam aayega", 1290, GOLD, lt, ts - 0.1, 46, -2, 860)


def sc_toolstack(img, sp, sc, lt):
    col = {"G": GREEN, "R": RED, "Y": GOLD, "N": WHITE}[sc.get("col", "Y")]
    glow_text(img, (W / 2, 330), sc["title"], F(ANTON, 76), WHITE, col, 8)
    tools = sc["tools"]; n = len(tools); h = min(165, 820 // max(n, 1)); y0 = 410
    for k, (num, dom, use, wk) in enumerate(tools):
        ta = sp.wt(sc, wk) - 0.2
        if lt < ta: continue
        p = eback(prog(lt, ta, 0.35)); y = y0 + k * h; xo = (1 - p) * 700
        active = (k == n - 1) or lt < sp.wt(sc, tools[k + 1][3]) - 0.2
        rrect(img, (100 + xo, y, 980 + xo, y + h - 18), 26, CARD, outline=col if active else LINE, width=5 if active else 2)
        d = ImageDraw.Draw(img); cx = 165 + xo; cy = y + (h - 18) / 2
        d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=col)
        ctext(img, (cx, cy), str(num), F(ANTON, 44), PURE)
        ctext(img, (230 + xo, cy - 24), dom, F(POPB, 40 if len(dom) < 24 else 34), WHITE, "lm")
        ctext(img, (230 + xo, cy + 26), use, F(POPM, 28), MUTED, "lm")


def sc_toolcta(img, sp, sc, lt):
    glow_text(img, (W / 2, 330), "KAUNSA PEHLE?", F(ANTON, 84), WHITE, GOLD, 8)
    hi = int((lt * 6) % 30) if lt < sp.wt(sc, sc["num_word"]) else None
    _grid30(img, lt, 0.0, 430, lit_all=False, hi=hi)
    if lt >= sp.wt(sc, sc["num_word"]) - 0.1:
        _stampbox(img, "Comment: tool NUMBER", 1050, GREEN, lt, sp.wt(sc, sc["num_word"]) - 0.1, 56, -2, 800)
    if lt >= sp.wt(sc, sc["cap_word"]) - 0.2:
        ctext(img, (W / 2, 1200), "Poori list + links caption me", F(POPB, 40), WHITE)



TGBLUE = (42, 140, 210)


def _bubble(img, x, y, w, h, col, txt, f, tcol=(20, 22, 34), tail="l"):
    rrect(img, (x, y, x + w, y + h), 26, col)
    d = ImageDraw.Draw(img)
    if tail == "l": d.polygon([(x + 6, y + h - 30), (x - 18, y + h), (x + 40, y + h - 6)], fill=col)
    else: d.polygon([(x + w - 6, y + h - 30), (x + w + 18, y + h), (x + w - 40, y + h - 6)], fill=col)
    ctext(img, (x + 28, y + h / 2), txt, f, tcol, "lm")


def sc_tipphone(img, sp, sc, lt):
    tb = sp.wt(sc, sc["buy_word"]); ts = sp.wt(sc, sc["sell_word"]); tsb = sp.wt(sc, sc["sebi_word"])
    p = eback(prog(lt, 0, 0.5)); px = 90; pw = 470; py = 380 + (1 - p) * 400
    rrect(img, (px, py, px + pw, py + 820), 56, (25, 28, 40))
    rrect(img, (px + 18, py + 70, px + pw - 18, py + 790), 30, (232, 240, 246))
    rrect(img, (px + 18, py + 70, px + pw - 18, py + 150), 0, TGBLUE)
    ctext(img, (px + 50, py + 110), "SME MULTIBAGGER CALLS", F(POPB, 24), PURE, "lm")
    if p > 0.9:
        _bubble(img, px + 40, py + 190, 390, 90, PURE, "BUY XYZ @ 40", F(ANTON, 42))
        _bubble(img, px + 40, py + 310, 390, 90, PURE, "TARGET 2X !!", F(ANTON, 42), GREEN)
        if lt >= 1.2: _bubble(img, px + 40, py + 430, 390, 90, PURE, "Jaldi lo, mauka hai", F(POPB, 30))
        if lt >= tb - 0.2:
            for k in range(6):
                q = eback(prog(lt, tb - 0.2 + k * 0.1, 0.3)); x = px + 60 + k * 62
                d = ImageDraw.Draw(img); r = 22 * q; d.ellipse([x - r, py + 640 - r, x + r, py + 640 + r], fill=GREEN)
            ctext(img, (px + pw / 2, py + 720), "Followers: BUY BUY BUY", F(POPB, 28), GREEN)
    if lt >= ts - 0.4:
        q = eback(prog(lt, ts - 0.4, 0.5)); x0 = 600 + (1 - q) * 500
        rrect(img, (x0, 560, x0 + 400, 900), 30, CARD, outline=RED, width=6)
        ctext(img, (x0 + 200, 610), "TIP DENE WALA", F(POPB, 28), MUTED)
        ctext(img, (x0 + 200, 700), "SELL", F(ANTON, 110), RED)
        ctext(img, (x0 + 200, 800), "usi waqt", F(POPB, 34), WHITE)
        ctext(img, (x0 + 200, 850), "@ 80", F(ANTON, 40), RED)
    ctext(img, (W / 2, 1230), "Illustration · stock name & prices imaginary", F(POPM, 26), MUTED)
    if lt >= tsb - 0.1: _redstamp(img, "SEBI ORDER", (800, 1040), lt, tsb - 0.1, 70, -5)


def _silhouettes(img, n, y, lt, t0, col, barred=False):
    for k in range(n):
        ta = t0 + k * 0.12
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.3)); x = 180 + k * 120
        person(img, x, y, 0.95 * q, col)
        if barred and q > 0.9:
            d = ImageDraw.Draw(img); d.line([(x - 45, y - 90), (x + 45, y + 90)], fill=RED, width=8)


def sc_orderfile(img, sp, sc, lt):
    t7 = sp.wt(sc, sc["seven_word"]); t82 = sp.wt(sc, sc["n82_word"]); tc = sp.wt(sc, sc["cr_word"])
    p = eback(prog(lt, 0, 0.5))
    rrect(img, (140, 380 + (1 - p) * 300, 940, 620 + (1 - p) * 300), 24, PAPER, outline=LINE, width=4)
    if p > 0.9:
        ctext(img, (W / 2, 430), "SECURITIES AND EXCHANGE BOARD OF INDIA", F(POPB, 26), (60, 60, 80))
        ctext(img, (W / 2, 505), "INTERIM ORDER", F(ANTON, 76), (20, 22, 34))
        ctext(img, (W / 2, 575), "22 May 2026 · 234 pages · ex-parte", F(POPM, 28), (90, 90, 100))
    _silhouettes(img, 7, 790, lt, t7 - 0.2, WHITE)
    if lt >= t7: ctext(img, (W / 2, 900), "Ek hi parivaar ke 7 log", F(POPB, 38), WHITE)
    for k, (tt, val, lab, col) in enumerate(((t82, 82, "SME STOCKS", GOLD), (tc, 20.25, "₹ CRORE (aarop)", RED))):
        if lt < tt - 0.3: continue
        q = eo(prog(lt, tt - 0.3, 0.9)); x = 140 + k * 410
        rrect(img, (x, 980, x + 390, 1250), 28, CARD, outline=col, width=5)
        v = val * q
        ctext(img, (x + 195, 1090), f"{v:.0f}" if k == 0 else f"{v:.2f}", F(ANTON, 110), col)
        ctext(img, (x + 195, 1200), lab, F(POPB, 30), WHITE)


def sc_pumpdump(img, sp, sc, lt):
    t1 = sp.wt(sc, sc["p1_word"]); t2 = sp.wt(sc, sc["p2_word"]); t3 = sp.wt(sc, sc["p3_word"]); tcr = sp.wt(sc, sc["crash_word"])
    glow_text(img, (W / 2, 330), "PUMP & DUMP", F(ANTON, 90), WHITE, RED, 8)
    d = ImageDraw.Draw(img); x0, x1, yb, ytop = 130, 950, 1000, 460
    rrect(img, (100, 420, 980, 1040), 30, CARD, outline=LINE, width=3)
    for k, (lab, xa, xb, ta, col) in enumerate((("1 · CHUPCHAP BUY", 130, 400, t1, GREEN), ("2 · TIP + HYPE", 400, 680, t2, GOLD), ("3 · DUMP", 680, 950, t3, RED))):
        if lt >= ta - 0.2:
            q = eo(prog(lt, ta - 0.2, 0.4)); lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).rectangle([xa, 440, xa + (xb - xa) * q, 1020], fill=col + (28,)); img.alpha_composite(lay)
            ctext(img, ((xa + xb) / 2, 1080), lab, F(ANTON, 34), col)
    def price(u):
        if u < 0.33: return 0.12 + 0.03 * math.sin(u * 60)
        if u < 0.66: return 0.12 + 0.78 * ((u - 0.33) / 0.33) ** 1.6
        return 0.9 - 0.8 * min(1, (u - 0.66) / 0.2) ** 0.7
    tend = t3 + 1.2
    q = clamp((lt - t1 + 0.3) / (tend - t1 + 0.3)) if lt >= t1 - 0.3 else 0
    if q > 0:
        pts = [(x0 + (x1 - x0) * u, yb - (yb - ytop) * price(u)) for u in [i / 120 * q for i in range(121)]]
        d.line(pts, fill=WHITE, width=8)
        ex, ey = pts[-1]; d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=GOLD)
    if lt >= t2:
        for k in range(5):
            ta = t2 + 0.3 + k * 0.35
            if lt < ta: continue
            qq = eback(prog(lt, ta, 0.3)); x = 420 + k * 52; y = 560 + (k % 2) * 70
            rrect(img, (x, y, x + 110 * qq, y + 48), 18, TGBLUE)
            if qq > 0.8: ctext(img, (x + 55, y + 24), "BUY!", F(ANTON, 28), PURE)
    if lt >= tcr - 0.2:
        _redstamp(img, "RETAIL FASA", (800, 860), lt, tcr - 0.2, 50, -8)
    if lt >= t3 + 0.5:
        for k in range(4):
            qq = eo(prog(lt, t3 + 0.5 + k * 0.15, 0.5)); x = 720 + k * 55
            d.polygon([(x, 500 + 120 * qq), (x - 18, 470 + 120 * qq), (x + 18, 470 + 120 * qq)], fill=RED)
    ctext(img, (W / 2, 1180), "Pattern as alleged in SEBI order · illustrative chart", F(POPM, 26), MUTED)


def sc_reachstats(img, sp, sc, lt):
    tf = sp.wt(sc, sc["f_word"]); t0 = sp.wt(sc, sc["t0_word"]); t1 = sp.wt(sc, sc["t1_word"])
    glow_text(img, (W / 2, 330), "KITNI BADI REACH?", F(ANTON, 80), WHITE, GOLD, 8)
    if lt >= tf - 0.3:
        q = eo(prog(lt, tf - 0.3, 1.0))
        rrect(img, (140, 420, 940, 700), 30, CARD, outline=TGBLUE, width=5)
        ctext(img, (W / 2, 530), f"{int(54000 * q):,}+", F(ANTON, 130), TGBLUE)
        ctext(img, (W / 2, 640), "followers · 2 X handles", F(POPB, 36), WHITE)
        d = ImageDraw.Draw(img)
        for k in range(24):
            if q * 24 < k: break
            x = 160 + (k % 12) * 64; y = 740 + (k // 12) * 80
            person(img, x + 30, y + 30, 0.35, TGBLUE)
    if lt >= t0 - 0.3:
        q = eo(prog(lt, t0 - 0.3, (t1 - t0) + 0.6))
        y = 1080; rrect(img, (140, y, 940, y + 40), 20, CARD2)
        rrect(img, (140, y, 140 + 800 * q, y + 40), 20, RED)
        ctext(img, (140, y + 90), "DEC 2023", F(ANTON, 44), WHITE, "lm")
        if q > 0.95: ctext(img, (940, y + 90), "JAN 2026", F(ANTON, 44), RED, "rm")
        ctext(img, (W / 2, y + 160), "Lagbhag 2 saal tak chala khel (aarop)", F(POPB, 32), MUTED)


def sc_chatleak(img, sp, sc, lt):
    tc = sp.wt(sc, sc["chat_word"]); tt_ = sp.wt(sc, sc["type_word"]); te = sp.wt(sc, sc["end_word"])
    glow_text(img, (W / 2, 330), "LEAKED CHAT", F(ANTON, 86), WHITE, RED, 8)
    if lt >= tc - 0.3:
        p = eback(prog(lt, tc - 0.3, 0.4))
        rrect(img, (130, 420 + (1 - p) * 200, 950, 1180 + (1 - p) * 200), 40, (232, 240, 246), outline=LINE, width=3)
        if p > 0.9:
            rrect(img, (130, 420, 950, 500), 0, (37, 150, 100))
            ctext(img, (180, 460), "Family chat · seized in search", F(POPB, 30), PURE, "lm")
            msg = ["Agar SEBI ki nazar", "me aaye, to zindagi", "bhar ki kamai", "chali jayegi..."]
            full = " ".join(msg); n = int(len(full) * clamp((lt - tt_) / max(0.5, te - tt_ + 1.5))) if lt >= tt_ else 0
            shown = full[:n]; lines = []; acc = 0
            for m in msg:
                seg = shown[acc:acc + len(m)]; acc += len(m) + 1; lines.append(seg)
            rrect(img, (170, 560, 860, 880), 30, PURE)
            for k, ln in enumerate(lines): ctext(img, (210, 620 + k * 70), ln, F(POPB, 44), (20, 22, 34), "lm")
            if lt < tt_ + 0.2:
                for k in range(3):
                    d = ImageDraw.Draw(img); x = 220 + k * 40; yy = 700 + 8 * math.sin(lt * 10 + k)
                    d.ellipse([x - 10, yy - 10, x + 10, yy + 10], fill=MUTED)
            ctext(img, (180, 960), "Paraphrased from SEBI order (Hindi/Hinglish)", F(POPM, 26), MUTED, "lm")
    if lt >= te - 0.1: _redstamp(img, "UNHE PATA THA", (W / 2, 1100), lt, te - 0.1, 64, -6)


def sc_sebiaction(img, sp, sc, lt):
    tb = sp.wt(sc, sc["bar_word"]); ti = sp.wt(sc, sc["imp_word"]); tn = sp.wt(sc, sc["note_word"])
    glow_text(img, (W / 2, 330), "SEBI KA ACTION", F(ANTON, 86), WHITE, GOLD, 8)
    _silhouettes(img, 7, 560, lt, 0.2, WHITE, barred=lt >= tb)
    if lt >= tb - 0.1: _redstamp(img, "MARKET SE BAAHAR", (W / 2, 720), lt, tb - 0.1, 60, -4)
    if lt >= ti - 0.3:
        q = eo(prog(lt, ti - 0.3, 0.9))
        rrect(img, (140, 820, 940, 1060), 30, CARD, outline=RED, width=5)
        ctext(img, (W / 2, 910), f"₹{20.25 * q:.2f} CR", F(ANTON, 100), RED)
        ctext(img, (W / 2, 1010), "IMPOUND karne ka aadesh", F(POPB, 36), WHITE)
    if lt >= tn - 0.3:
        p = eback(prog(lt, tn - 0.3, 0.4))
        rrect(img, (180, 1110, 180 + 720 * p, 1200), 40, GOLD)
        if p > 0.8: ctext(img, (W / 2, 1155), "INTERIM ORDER · JAANCH JAARI", F(ANTON, 40), PURE)



def sc_nineoften(img, sp, sc, lt):
    t9 = sp.wt(sc, sc["nine_word"]); ts = sp.wt(sc, sc["sebi_word"]); tq = sp.wt(sc, sc["why_word"])
    glow_text(img, (W / 2, 330), "OPTIONS TRADERS", F(ANTON, 84), WHITE, GOLD, 8)
    for k in range(10):
        q = eback(prog(lt, 0.1 + k * 0.07, 0.3)); x = 150 + (k % 5) * 195; y = 560 + (k // 5) * 270
        red = k < 9 and lt >= t9 - 0.2 + k * 0.08
        person(img, x, y, 1.15 * q, RED if red else GREEN)
        if red and q > 0.9: ctext(img, (x, y + 120), "LOSS", F(ANTON, 34), RED)
        elif k == 9 and lt >= t9 + 0.6: ctext(img, (x, y + 120), "PROFIT", F(ANTON, 34), GREEN)
    if lt >= t9:
        p = eback(prog(lt, t9, 0.4))
        glow_text(img, (W / 2, 1140), "9 / 10", F(ANTON, int(150 * p) + 1), RED, RED, 10)
    if lt >= ts - 0.1: _redstamp(img, "SEBI STUDY", (830, 1300), lt, ts - 0.1, 56, -6)
    if lt >= tq - 0.1:
        p = eback(prog(lt, tq - 0.1, 0.4)); ctext(img, (300, 1260), "KYUN?", F(ANTON, int(80 * p) + 1), GOLD)


def sc_lossbars(img, sp, sc, lt):
    t1 = sp.wt(sc, sc["b1_word"]); t2 = sp.wt(sc, sc["b2_word"]); tl = sp.wt(sc, sc["loss_word"])
    glow_text(img, (W / 2, 330), "SEBI KE NUMBERS", F(ANTON, 84), WHITE, GOLD, 8)
    rrect(img, (110, 420, 970, 1000), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); yb = 920
    d.line([(160, yb), (920, yb)], fill=LINE, width=4)
    for k, (tt, val, lab, sub) in enumerate(((t1, 91.0, "FY25", "~₹1.06 L Cr loss"), (t2, 87.7, "FY26", "₹91,685 Cr loss"))):
        if lt < tt - 0.3: continue
        q = eo(prog(lt, tt - 0.3, 0.9)); x = 260 + k * 340; h = 420 * val / 100 * q
        rrect(img, (x, yb - h, x + 220, yb), 4, RED if k == 0 else (225, 110, 60))
        ctext(img, (x + 110, yb - h - 50), f"{val * q:.1f}%" if k else f"{val * q:.0f}%", F(ANTON, 64), RED)
        ctext(img, (x + 110, yb + 40), lab, F(ANTON, 40), WHITE)
        ctext(img, (x + 110, yb + 85), sub, F(POPB, 24), MUTED)
    if lt >= tl - 0.3:
        q = eo(prog(lt, tl - 0.3, 1.0))
        rrect(img, (140, 1090, 940, 1270), 30, CARD2, outline=RED, width=5)
        ctext(img, (W / 2, 1160), f"₹{int(91685 * q):,} CR", F(ANTON, 86), RED)
        ctext(img, (W / 2, 1235), "FY26 · individual traders ka net loss", F(POPB, 28), WHITE)
    ctext(img, (W / 2, 1310), "% = individual F&O traders jo loss me rahe", F(POPM, 24), MUTED)


def sc_thetamelt(img, sp, sc, lt):
    tt = sp.wt(sc, sc["theta_word"]); tm = sp.wt(sc, sc["mkt_word"]); tp = sp.wt(sc, sc["melt_word"])
    glow_text(img, (W / 2, 330), "THETA = TIME DECAY", F(ANTON, 80), WHITE, GOLD, 8)
    days = ["MON", "TUE", "WED", "THU", "EXPIRY"]; vals = [100, 82, 61, 37, 6]
    u = clamp((lt - 1.5) / max(1, sp.wt(sc, len(sc["words"]) - 1) - 1.5)) * 4.0
    i = min(4, int(u)); f = u - i; v = vals[i] + (vals[min(4, i + 1)] - vals[i]) * f
    rrect(img, (120, 430, 560, 1150), 30, CARD, outline=LINE, width=3)
    ctext(img, (340, 480), "PREMIUM", F(ANTON, 40), MUTED)
    h = 560 * v / 100; rrect(img, (210, 1110 - h, 470, 1110), 20, GOLD)
    for k in range(int(5 - v / 25)):
        dx = 230 + (k * 53) % 220; dy = 1110 - h + ((lt * 260 + k * 90) % 200)
        if dy < 1120: ImageDraw.Draw(img).ellipse([dx - 9, dy - 12, dx + 9, dy + 12], fill=GOLD)
    ctext(img, (340, 1110 - h - 40), f"₹{v:.0f}", F(ANTON, 60), WHITE)
    rrect(img, (600, 430, 960, 1150), 30, CARD, outline=LINE, width=3)
    ctext(img, (780, 480), "DIN", F(ANTON, 40), MUTED)
    for k, dname in enumerate(days):
        on = k <= i; y = 560 + k * 110
        rrect(img, (640, y - 40, 920, y + 40), 20, (RED if k == 4 else GOLD) if on else CARD2)
        ctext(img, (780, y), dname, F(ANTON, 38), PURE if on else MUTED)
    if lt >= tm - 0.2:
        q = eo(prog(lt, tm - 0.2, 0.6)); d = ImageDraw.Draw(img)
        d.line([(140, 1230), (140 + 800 * q, 1230)], fill=WHITE, width=6)
        ctext(img, (W / 2, 1280), "Nifty flat... phir bhi premium ghata", F(POPB, 32), RED)
    ctext(img, (W / 2, 1340), "Illustrative numbers", F(POPM, 24), MUTED)


def sc_lottery(img, sp, sc, lt):
    tl = sp.wt(sc, sc["lot_word"]); tz = sp.wt(sc, sc["zero_word"]); tf = sp.wt(sc, sc["far_word"])
    glow_text(img, (W / 2, 330), "SASTA = SAFE?", F(ANTON, 90), WHITE, RED, 8)
    p = eback(prog(lt, 0.8, 0.5)); y0 = 480 + (1 - p) * 300
    rot_s = math.sin(lt * 3) * 2
    rrect(img, (150, y0, 930, y0 + 360), 30, (255, 236, 170), outline=GOLD, width=8)
    d = ImageDraw.Draw(img)
    for k in range(9): d.ellipse([140 - 14, y0 + 30 + k * 38, 140 + 14, y0 + 58 + k * 38], fill=PAPER)
    ctext(img, (540, y0 + 70), "OTM CALL TICKET", F(ANTON, 50), (120, 80, 10))
    v = 2.0 if lt < tz - 0.3 else max(0.0, 2.0 * (1 - prog(lt, tz - 0.3, 0.8)))
    ctext(img, (540, y0 + 190), f"₹{v:.2f}", F(ANTON, 140), RED if lt >= tz - 0.3 else (20, 22, 34))
    if lt >= tl - 0.2 and lt < tz - 0.3:
        b = 1 + 0.06 * math.sin(lt * 12); ctext(img, (540, y0 + 310), "JACKPOT?!", F(ANTON, int(56 * b)), GREEN)
    if lt >= tf - 0.2:
        q = eo(prog(lt, tf - 0.2, 0.8)); d.line([(150, 1000), (930, 1000)], fill=LINE, width=4)
        for k, (lab, x) in enumerate((("SPOT", 220), ("ATM", 400), ("OTM", 640), ("FAR OTM", 860))):
            ctext(img, (x, 1050), lab, F(POPB, 28), WHITE if k < 3 else RED)
        d.ellipse([220 - 14, 986, 220 + 14, 1014], fill=GOLD)
        xx = 220 + (860 - 220) * q; d.line([(220, 960), (xx, 960)], fill=RED, width=6)
        ctext(img, (W / 2, 1120), "Market ko bahut door jaana padega", F(POPB, 32), MUTED)
    if lt >= tz - 0.1: _redstamp(img, "EXPIRY PE ₹0", (W / 2, 1250), lt, tz - 0.1, 72, -6)


def sc_chargeleak(img, sp, sc, lt):
    tsl = sp.wt(sc, sc["sl_word"]); tt = sp.wt(sc, sc["trade_word"]); cks = sc["chg_words"]
    glow_text(img, (W / 2, 330), "PAISA KAHAN LEAK HOTA HAI?", F(ANTON, 64), WHITE, RED, 8)
    n = 0 if lt < tt else min(40, int((lt - tt) * 6))
    lvl = 1 - 0.012 * n
    d = ImageDraw.Draw(img); x0, x1, y0, y1 = 330, 750, 470, 1000
    d.polygon([(x0, y0), (x1, y0), (x1 - 40, y1), (x0 + 40, y1)], outline=WHITE, width=8)
    h = (y1 - y0 - 20) * lvl; yt = y1 - 10 - h
    d.polygon([(x0 + 40 - 40 * (y1 - yt) / (y1 - y0) + 8, yt), (x1 - 40 + 40 * (y1 - yt) / (y1 - y0) - 8, yt), (x1 - 48, y1 - 10), (x0 + 48, y1 - 10)], fill=(240, 205, 120))
    ctext(img, (540, (yt + y1) / 2), f"CAPITAL {lvl * 100:.0f}%", F(ANTON, 52), (20, 22, 34))
    labs = ["BROKERAGE", "STT", "CHARGES"]
    for k, wk in enumerate(cks):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.35)); y = 620 + k * 150; side = -1 if k % 2 == 0 else 1
        xh = (x0 + 30) if side < 0 else (x1 - 30)
        for j in range(4):
            yy = y + ((lt * 300 + j * 40) % 140); xx = xh + side * (20 + j * 8)
            d.ellipse([xx - 8, yy - 8, xx + 8, yy + 8], fill=RED)
        rrect(img, (xh + side * 40 - (230 if side < 0 else 0), y - 35, xh + side * 40 + (230 if side > 0 else 0), y + 35), 18, RED)
        ctext(img, (xh + side * 155, y), labs[k], F(ANTON, int(34 * q) + 1), PURE)
    if lt >= tsl - 0.2:
        rrect(img, (140, 1060, 940, 1150), 26, CARD, outline=RED, width=4)
        ctext(img, (W / 2, 1105), "NO STOP-LOSS", F(ANTON, 50), RED)
    if lt >= tt:
        ctext(img, (W / 2, 1220), f"Aaj ke trades: {n}", F(ANTON, 58), WHITE)



def sc_sellhold(img, sp, sc, lt):
    ts = sp.wt(sc, sc["sell_word"]); th = sp.wt(sc, sc["hold_word"]); tq = sp.wt(sc, sc["q_word"])
    glow_text(img, (W / 2, 330), "AAPKI AADAT?", F(ANTON, 90), WHITE, GOLD, 8)
    for k, (col, lab, amt) in enumerate(((GREEN, "PROFIT", "+₹2,000"), (RED, "LOSS", "-₹8,000"))):
        p = eback(prog(lt, 0.1 + k * 0.25, 0.4)); x = 100 + k * 450; y = 430 + (1 - p) * 300
        rrect(img, (x, y, x + 430, y + 560), 34, CARD, outline=col, width=6)
        ctext(img, (x + 215, y + 70), lab, F(ANTON, 60), col)
        ctext(img, (x + 215, y + 170), amt, F(ANTON, 70), WHITE)
    if lt >= ts - 0.1: _redstamp(img, "TURANT BECHA", (315, 780), lt, ts - 0.1, 50, -6, GREEN)
    if lt >= th - 0.4:
        months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN"]
        i = min(5, int((lt - th + 0.4) * 4))
        rrect(img, (640, 680, 900, 900), 24, PAPER, outline=RED, width=4)
        rrect(img, (640, 680, 900, 740), 0, RED); ctext(img, (770, 710), "HOLD...", F(ANTON, 34), PURE)
        ctext(img, (770, 820), months[i], F(ANTON, 80), (20, 22, 34))
    if lt >= tq - 0.1:
        p = eback(prog(lt, tq - 0.1, 0.4))
        glow_text(img, (W / 2, 1150), "ASLI GALTI KAUN?", F(ANTON, int(86 * p) + 1), GOLD, GOLD, 8)


def sc_disposition(img, sp, sc, lt):
    tt = sp.wt(sc, sc["title_word"]); tc = sp.wt(sc, sc["cut_word"]); tu = sp.wt(sc, sc["hope_word"])
    if lt >= tt - 0.2:
        p = eback(prog(lt, tt - 0.2, 0.4)); glow_text(img, (W / 2, 330), "DISPOSITION EFFECT", F(ANTON, int(80 * p) + 1), WHITE, GOLD, 8)
    rrect(img, (100, 420, 980, 1220), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); x0 = 140; ym = 820
    d.line([(x0, ym), (940, ym)], fill=LINE, width=3); ctext(img, (150, ym - 25), "ENTRY", F(POPB, 24), MUTED, "lm")
    gq = clamp((lt - 0.3) / max(0.5, tc - 0.3)); gx = x0 + 300 * gq
    gpts = [(x0 + 300 * u, ym - 160 * u - 20 * math.sin(u * 18)) for u in [i / 40 * gq for i in range(41)]]
    if len(gpts) > 1: d.line(gpts, fill=GREEN, width=8)
    if lt >= tc:
        ex, ey = gpts[-1]; d.ellipse([ex - 16, ey - 16, ex + 16, ey + 16], fill=GREEN)
        ctext(img, (ex + 20, ey - 50), "JALDI EXIT", F(ANTON, 36), GREEN, "lm")
        fq = clamp((lt - tc) / 2.5); fp = [(ex + 330 * u, ey - 200 * u - 15 * math.sin(u * 20)) for u in [i / 30 * fq for i in range(31)]]
        if len(fp) > 1:
            for a, b in zip(fp[::2], fp[1::2]): d.line([a, b], fill=GREEN, width=4)
        if fq > 0.6: ctext(img, (820, 470), "...aur upar gaya", F(POPB, 28), GREEN)
    rq = clamp((lt - tc - 0.5) / 3.0) if lt >= tc + 0.5 else 0
    rp = [(x0 + 780 * u, ym + 330 * u + 25 * math.sin(u * 22)) for u in [i / 60 * rq for i in range(61)]]
    if len(rp) > 1: d.line(rp, fill=RED, width=8)
    if lt >= tu - 0.2:
        for k in range(3):
            q = eback(prog(lt, tu - 0.2 + k * 0.25, 0.3)); x = 380 + k * 200; y = 1000 + k * 60
            rrect(img, (x - 90 * q, y - 34, x + 90 * q, y + 34), 30, PAPER, outline=RED, width=3)
            if q > 0.8: ctext(img, (x, y), ("umeed...", "wapas aayega", "hold...")[k], F(POPB, 26), RED)


def sc_painscale(img, sp, sc, lt):
    tp = sp.wt(sc, sc["pain_word"]); tb = sp.wt(sc, sc["book_word"]); tl = sp.wt(sc, sc["myth_word"])
    glow_text(img, (W / 2, 330), "LOSS KA DARD", F(ANTON, 90), WHITE, RED, 8)
    ang = 0.0 if lt < tp - 0.2 else -0.22 * eback(prog(lt, tp - 0.2, 0.8))
    cx, cy = W / 2, 600; L = 340; d = ImageDraw.Draw(img)
    d.polygon([(cx, cy), (cx - 50, cy + 420), (cx + 50, cy + 420)], fill=WHITE)
    lx, ly = cx - L * math.cos(ang), cy + L * math.sin(ang); rx, ry = cx + L * math.cos(ang), cy - L * math.sin(ang)
    d.line([(lx, ly), (rx, ry)], fill=WHITE, width=12); d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=GOLD)
    for (px, py, col, t1, t2) in ((lx, ly, GREEN, "PROFIT KI", "KHUSHI"), (rx, ry, RED, "LOSS KA", "DARD")):
        d.line([(px, py), (px - 80, py + 150)], fill=MUTED, width=3); d.line([(px, py), (px + 80, py + 150)], fill=MUTED, width=3)
        rrect(img, (px - 130, py + 150, px + 130, py + 290), 24, CARD, outline=col, width=5)
        ctext(img, (px, py + 195), t1, F(ANTON, 34), col); ctext(img, (px, py + 245), t2, F(ANTON, 40), col)
    ctext(img, (W / 2, 1080), "Same ₹1,000... par dard zyada bhaari", F(POPB, 32), MUTED)
    if lt >= tb - 0.2:
        p = eback(prog(lt, tb - 0.2, 0.4))
        rrect(img, (140, 1150, 940, 1250), 30, CARD2, outline=GOLD, width=4, alpha=int(255 * p))
        ctext(img, (W / 2, 1200), "Book nahi kiya = loss nahi hua?", F(POPB, 36), WHITE, alpha=int(255 * p))
    if lt >= tl - 0.1: _redstamp(img, "BHRAM!", (800, 1290), lt, tl - 0.1, 60, -8)


def sc_winrate(img, sp, sc, lt):
    gw = sc["g_words"]; tr = sp.wt(sc, sc["r_word"]); tg = sp.wt(sc, sc["grow_word"]); tw = sp.wt(sc, sc["wr_word"]); tt = sp.wt(sc, sc["tot_word"])
    glow_text(img, (W / 2, 330), "WIN RATE KA DHOKHA", F(ANTON, 80), WHITE, GOLD, 8)
    total = 0
    for k in range(5):
        ta = sp.wt(sc, gw[0]) + k * (sp.wt(sc, gw[1]) - sp.wt(sc, gw[0]) + 0.6) / 5
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.3)); x = 120 + (k % 3) * 290; y = 440 + (k // 3) * 190
        rrect(img, (x, y, x + 260 * q, y + 160), 24, CARD, outline=GREEN, width=5)
        if q > 0.8: ctext(img, (x + 130, y + 55), f"TRADE {k + 1}", F(POPB, 26), MUTED); ctext(img, (x + 130, y + 110), "+₹2,000", F(ANTON, 48), GREEN)
        total += 2000
    if lt >= tr - 0.2:
        q = eback(prog(lt, tr - 0.2, 0.3)); x = 120 + 2 * 290; y = 630
        g = clamp((lt - tg + 0.8) / 1.2) if lt >= tg - 0.8 else 0; v = 2000 + 13000 * g
        sx = math.sin(lt * 40) * 4 * (g > 0 and g < 1)
        rrect(img, (x + sx, y, x + 260 * q + sx, y + 160), 24, CARD, outline=RED, width=6)
        if q > 0.8: ctext(img, (x + 130 + sx, y + 55), "TRADE 6", F(POPB, 26), MUTED); ctext(img, (x + 130 + sx, y + 110), f"-₹{int(v):,}", F(ANTON, 44), RED)
        total -= v
    if lt >= tw - 0.2:
        q = eback(prog(lt, tw - 0.2, 0.4))
        rrect(img, (120, 880, 960, 1000), 30, CARD2, outline=GREEN, width=4)
        ctext(img, (W / 2, 940), "WIN RATE: 5/6 = 83%", F(ANTON, int(56 * q) + 1), GREEN)
    if lt >= tt - 0.3:
        q = eback(prog(lt, tt - 0.3, 0.4))
        rrect(img, (120, 1040, 960, 1200), 30, CARD, outline=RED, width=6)
        ctext(img, (W / 2, 1120), f"TOTAL: -₹5,000", F(ANTON, int(84 * q) + 1), RED)
    ctext(img, (W / 2, 1270), "Example for learning", F(POPM, 24), MUTED)


def sc_planchart(img, sp, sc, lt):
    tn = sp.wt(sc, sc["noplan_word"]); th = sp.wt(sc, sc["hold_word"]); tt = sp.wt(sc, sc["tgt_word"]); tsl = sp.wt(sc, sc["sl_word"])
    glow_text(img, (W / 2, 330), "JAWAB", F(ANTON, 96), WHITE, GOLD, 8)
    for k, (ta, txt, col) in enumerate(((tn, "Profit booking OK · Bina plan = galat", GOLD), (th, "Loss hold = sabse mehngi aadat", RED))):
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.4)); y = 440 + k * 110; x = (1 - p) * -900
        rrect(img, (100 + x, y, 980 + x, y + 90), 26, CARD, outline=col, width=4)
        ctext(img, (540 + x, y + 45), txt, F(POPB, 34), col)
    if lt >= tt - 1.2:
        q = eo(prog(lt, tt - 1.2, 0.6)); d = ImageDraw.Draw(img)
        rrect(img, (100, 680, 980, 1230), 30, CARD, outline=LINE, width=3, alpha=int(255 * q))
        ye, yt, ys = 960, 760, 1090
        d.line([(140, ye), (940, ye)], fill=WHITE, width=4); ctext(img, (930, ye - 28), "ENTRY", F(ANTON, 30), WHITE, "rm")
        if lt >= tt - 0.2:
            a = eo(prog(lt, tt - 0.2, 0.5))
            for x in range(140, int(140 + 800 * a), 40): d.line([(x, yt), (x + 22, yt)], fill=GREEN, width=6)
            ctext(img, (930, yt - 28), "TARGET", F(ANTON, 34), GREEN, "rm")
        if lt >= tsl - 0.2:
            a = eo(prog(lt, tsl - 0.2, 0.5))
            for x in range(140, int(140 + 800 * a), 40): d.line([(x, ys), (x + 22, ys)], fill=RED, width=6)
            ctext(img, (930, ys + 30), "STOP-LOSS", F(ANTON, 34), RED, "rm")
        pq = clamp((lt - tsl) / 1.5) if lt >= tsl else 0
        pts = [(160 + 500 * u, ye - 170 * u * (1 + 0.4 * math.sin(u * 9))) for u in [i / 30 * pq for i in range(31)]]
        if len(pts) > 1: d.line(pts, fill=GOLD, width=7)
        ctext(img, (W / 2, 1270), "Plan entry se PEHLE", F(ANTON, 48), GOLD)



def _cpath(img, pts, col, wd=8):
    if len(pts) > 1: ImageDraw.Draw(img).line(pts, fill=col, width=wd, joint="curve")


def _dash(d, x0, x1, y, col, wd=5, seg=26):
    for x in range(int(x0), int(x1), seg + 14): d.line([(x, y), (min(x1, x + seg), y)], fill=col, width=wd)


def sc_slhit(img, sp, sc, lt):
    th = sp.wt(sc, sc["hit_word"]); tr = sp.wt(sc, sc["run_word"]); tq = sp.wt(sc, sc["q_word"])
    glow_text(img, (W / 2, 330), "HAR BAAR YAHI?", F(ANTON, 90), WHITE, RED, 8)
    rrect(img, (90, 420, 990, 1180), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); ye, ys = 760, 900
    d.line([(130, ye), (950, ye)], fill=WHITE, width=3); ctext(img, (140, ye - 26), "BUY", F(ANTON, 30), WHITE, "lm")
    _dash(d, 130, 950, ys, RED); ctext(img, (140, ys + 28), "STOP-LOSS", F(ANTON, 30), RED, "lm")
    def y_at(u):
        if u < 0.45: return ye + (ys + 20 - ye) * (u / 0.45) ** 1.3 + 12 * math.sin(u * 40)
        return ys + 20 - (ys + 20 - 470) * ((u - 0.45) / 0.55) ** 0.8 + 8 * math.sin(u * 50)
    T = clamp(lt / max(1, tr + 0.4))
    _cpath(img, [(130 + 820 * u, y_at(u)) for u in [i / 80 * T for i in range(81)]], GOLD, 8)
    if lt >= th - 0.1: _redstamp(img, "SL HIT", (420, 1040), lt, th - 0.1, 64, -6)
    if lt >= tr - 0.2:
        p = eback(prog(lt, tr - 0.2, 0.4)); ctext(img, (760, 520), "AB UPAR?!", F(ANTON, int(70 * p) + 1), GREEN)
    if lt >= tq - 0.1:
        p = eback(prog(lt, tq - 0.1, 0.4)); glow_text(img, (W / 2, 1260), "KYUN?", F(ANTON, int(100 * p) + 1), GOLD, GOLD, 8)


def sc_stopcluster(img, sp, sc, lt):
    tsu = sp.wt(sc, sc["sup_word"]); tro = sp.wt(sc, sc["round_word"]); tp = sp.wt(sc, sc["pile_word"]); tt = sp.wt(sc, sc["trig_word"]); tv = sp.wt(sc, sc["rev_word"])
    glow_text(img, (W / 2, 330), "STOP-LOSS KA DHER", F(ANTON, 82), WHITE, GOLD, 8)
    rrect(img, (90, 420, 990, 1220), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); ysup = 880
    if lt >= tsu - 0.3:
        d.line([(130, ysup), (950, ysup)], fill=GREEN, width=6); ctext(img, (140, ysup - 28), "SUPPORT", F(ANTON, 34), GREEN, "lm")
    if lt >= tro - 0.2:
        ctext(img, (940, ysup - 28), "25,000 (round no.)", F(POPB, 26), MUTED, "rm")
    import random
    rnd = random.Random(7)
    dots = [(rnd.uniform(170, 900), rnd.uniform(ysup + 25, ysup + 120)) for _ in range(46)]
    for k, (x, y) in enumerate(dots):
        ta = tp - 0.4 + k * 0.03
        if lt < ta: continue
        popd = lt >= tt + (k % 10) * 0.05
        q = eback(prog(lt, ta, 0.25))
        if popd:
            a = prog(lt, tt + (k % 10) * 0.05, 0.4)
            if a < 1: d.ellipse([x - 22 * (1 + a), y - 22 * (1 + a), x + 22 * (1 + a), y + 22 * (1 + a)], outline=RED, width=3)
        else:
            rrect(img, (x - 26 * q, y - 16 * q, x + 26 * q, y + 16 * q), 8, RED)
            if q > 0.9: ctext(img, (x, y), "SL", F(ANTON, 20), PURE)
    if lt >= tp - 0.5:
        ctext(img, (W / 2, 1060), "Sab ka SL yahin", F(POPB, 32), RED)
    def y_at(u):
        if u < 0.5: return 620 + (ysup + 110 - 620) * (u / 0.5) ** 1.5 + 10 * math.sin(u * 45)
        return ysup + 110 - (ysup + 110 - 520) * ((u - 0.5) / 0.5) ** 0.7
    T = clamp((lt - (tt - 2.0)) / 3.6) if lt >= tt - 2.0 else 0
    _cpath(img, [(140 + 800 * u, y_at(u)) for u in [i / 80 * T for i in range(81)]], GOLD, 8)
    if lt >= tv - 0.1: _redstamp(img, "WAPAS MUDA", (720, 560), lt, tv - 0.1, 50, -6, GREEN)
    ctext(img, (W / 2, 1270), "Illustration · koi bhi stock/index", F(POPM, 24), MUTED)


def sc_noiseband(img, sp, sc, lt):
    tti = sp.wt(sc, sc["tight_word"]); t50 = sp.wt(sc, sc["n50_word"]); t20 = sp.wt(sc, sc["n20_word"]); th = sp.wt(sc, sc["hit_word"])
    glow_text(img, (W / 2, 330), "TIGHT SL = NOISE ME OUT", F(ANTON, 70), WHITE, GOLD, 8)
    rrect(img, (90, 420, 990, 1100), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); ym = 760; amp = 170
    if lt >= t50 - 0.3:
        q = eo(prog(lt, t50 - 0.3, 0.6))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rectangle([130, ym - amp * q, 950, ym + amp * q], fill=GOLD + (45,)); img.alpha_composite(lay)
        ctext(img, (940, ym - amp - 22), "Normal hilna: ±50 pts", F(POPB, 28), (150, 110, 20), "rm")
    if lt >= t20 - 0.3:
        y20 = ym + amp * 0.4; _dash(d, 130, 950, y20, RED); ctext(img, (140, y20 + 26), "SL 20 pts", F(ANTON, 32), RED, "lm")
    T = clamp(lt / max(1.0, th + 0.6))
    pts = [(130 + 820 * u, ym + amp * 0.85 * math.sin(u * 23) * math.cos(u * 7)) for u in [i / 160 * T for i in range(161)]]
    _cpath(img, pts, WHITE, 5)
    if lt >= th - 0.1: _redstamp(img, "NOISE NE NIKAAL DIYA", (W / 2, 1180), lt, th - 0.1, 50, -4)
    if lt >= tti - 0.2 and lt < t50 - 0.3:
        ctext(img, (W / 2, 760), "Bahut paas SL?", F(ANTON, 70), RED)
    ctext(img, (W / 2, 1290), "Example numbers", F(POPM, 24), MUTED)


def sc_lateentry(img, sp, sc, lt):
    tl = sp.wt(sc, sc["late_word"]); te = sp.wt(sc, sc["entry_word"]); tp = sp.wt(sc, sc["pull_word"]); ts = sp.wt(sc, sc["sl_word"])
    glow_text(img, (W / 2, 330), "LATE ENTRY", F(ANTON, 96), WHITE, RED, 8)
    rrect(img, (90, 420, 990, 1200), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    def y_at(u):
        if u < 0.6: return 1120 - 560 * (u / 0.6) ** 1.2 + 10 * math.sin(u * 40)
        return 560 + 200 * math.sin((u - 0.6) / 0.4 * math.pi) ** 0.8
    T = 0.6 * clamp(lt / max(0.5, te)) if lt < te else 0.6 + 0.4 * clamp((lt - te) / max(0.5, ts - te + 0.6))
    _cpath(img, [(140 + 800 * u, y_at(u)) for u in [i / 100 * T for i in range(101)]], GOLD, 8)
    if T > 0.25:
        ctext(img, (260, 1000), "Smart entry", F(POPB, 26), GREEN); d.ellipse([200, 1010, 224, 1034], fill=GREEN)
    if lt >= te - 0.2:
        x = 140 + 800 * 0.6; y = 560
        d.ellipse([x - 18, y - 18, x + 18, y + 18], fill=RED); ctext(img, (x - 30, y - 50), "AAPKI ENTRY", F(ANTON, 34), RED, "rm")
        _dash(d, x - 60, 950, y + 120, RED); ctext(img, (940, y + 150), "SL", F(ANTON, 34), RED, "rm")
    if lt >= tp - 0.2:
        ctext(img, (790, 470), "chhota pullback", F(POPB, 28), MUTED)
    if lt >= ts - 0.1: _redstamp(img, "SL GAYA", (700, 1000), lt, ts - 0.1, 60, -6)


def sc_atrcalc(img, sp, sc, lt):
    tlg = sp.wt(sc, sc["logic_word"]); tf = sp.wt(sc, sc["fear_word"]); ta = sp.wt(sc, sc["atr_word"]); tq = sp.wt(sc, sc["qty_word"])
    glow_text(img, (W / 2, 330), "FIX", F(ANTON, 110), WHITE, GREEN, 10)
    rows = [(tlg, "SL = chart ka logic", GREEN), (tf, "SL = apna darr", RED)]
    for k, (tt, txt, col) in enumerate(rows):
        if lt < tt - 0.2: continue
        p = eback(prog(lt, tt - 0.2, 0.4)); y = 450 + k * 120; x = (1 - p) * 900
        rrect(img, (120 + x, y, 960 + x, y + 95), 26, CARD, outline=col, width=5)
        ctext(img, (540 + x, y + 48), txt, F(POPB, 38), col)
        if k == 1 and p > 0.9: ImageDraw.Draw(img).line([(220, y + 48), (860, y + 48)], fill=RED, width=6)
    if lt >= ta - 0.3:
        q = eback(prog(lt, ta - 0.3, 0.4))
        rrect(img, (120, 720, 960, 1240), 30, CARD2, outline=GOLD, width=5, alpha=int(255 * q))
        ctext(img, (540, 780), "EXAMPLE", F(ANTON, 36), MUTED)
        ctext(img, (540, 860), "ATR (rozana range) = 50 pts", F(POPB, 36), WHITE)
        ctext(img, (540, 930), "SL door rakha = 60 pts", F(POPB, 36), WHITE)
        ctext(img, (540, 1000), "Max risk = ₹1,200", F(POPB, 36), WHITE)
    if lt >= tq - 0.3:
        q = eback(prog(lt, tq - 0.3, 0.5))
        ctext(img, (540, 1100), "Quantity = 1,200 / 60 = 20", F(ANTON, int(54 * q) + 1), GOLD)
        ctext(img, (540, 1180), "SL bada, quantity chhoti, risk same", F(POPB, 30), GREEN)



def sc_jackpot(img, sp, sc, lt):
    tw = sp.wt(sc, sc["win_word"]); to = sp.wt(sc, sc["ok_word"]); tr = sp.wt(sc, sc["risk_word"])
    glow_text(img, (W / 2, 330), "EK BADA PROFIT", F(ANTON, 90), WHITE, GOLD, 8)
    if lt >= tw - 0.2:
        p = eback(prog(lt, tw - 0.2, 0.5)); sx = math.sin(lt * 50) * 6 if lt >= tr else 0
        rrect(img, (150 + sx, 470, 930 + sx, 820), 40, CARD, outline=GREEN, width=8)
        ctext(img, (540 + sx, 560), "AAJ KA P&L", F(POPB, 36), MUTED)
        ctext(img, (540 + sx, 700), f"+₹{int(50000 * eo(prog(lt, tw - 0.2, 1.0))):,}", F(ANTON, int(130 * p) + 1), GREEN)
        import random
        rnd = random.Random(3)
        for k in range(40):
            t0 = tw + rnd.uniform(0, 0.6); a = lt - t0
            if a < 0 or a > 2.5: continue
            x = 540 + rnd.uniform(-1, 1) * 450 * min(1, a * 2); y = 640 - 300 * a + 260 * a * a
            col = (GOLD, GREEN, RED, (42, 120, 214))[k % 4]
            rrect(img, (x - 10, y - 6, x + 10, y + 6), 3, col)
    if lt >= to - 0.2:
        p = eback(prog(lt, to - 0.2, 0.4)); ctext(img, (W / 2, 900), "\"Ab sab theek ho gaya\"", F(POPB, int(44 * p) + 1), WHITE)
    if lt >= tr - 0.2:
        d = ImageDraw.Draw(img); q = eo(prog(lt, tr - 0.2, 0.4))
        for (a, b) in (((300, 470), (380, 600)), ((380, 600), (340, 700)), ((340, 700), (420, 820)), ((760, 470), (700, 580)), ((700, 580), (780, 680))):
            d.line([a, (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)], fill=RED, width=6)
        _redstamp(img, "KHATRA YAHIN SE", (W / 2, 1050), lt, tr - 0.2, 64, -5)


def sc_habitloop(img, sp, sc, lt):
    ks = [sc["noplan_word"], sc["brain_word"], sc["wrong_word"], sc["qty_word"]]
    tr = sp.wt(sc, sc["risk_word"])
    glow_text(img, (W / 2, 330), "GALAT AADAT KA LOOP", F(ANTON, 80), WHITE, RED, 8)
    cx, cy, R = W / 2, 820, 320
    labs = [("BINA PLAN", "TRADE"), ("BADA", "PROFIT"), ("DIMAAG: YE", "SAHI HAI"), ("QUANTITY", "BADHAO")]
    cols = [RED, GREEN, GOLD, RED]
    d = ImageDraw.Draw(img)
    spin = lt * 30 if lt >= sp.wt(sc, ks[3]) else 0
    for k in range(4):
        ta = sp.wt(sc, ks[k])
        if lt < ta - 0.3: continue
        a = math.radians(-90 + k * 90 + spin); x = cx + R * math.cos(a); y = cy + R * math.sin(a)
        q = eback(prog(lt, ta - 0.3, 0.4))
        rrect(img, (x - 160 * q, y - 70 * q, x + 160 * q, y + 70 * q), 26, CARD, outline=cols[k], width=5)
        if q > 0.8: ctext(img, (x, y - 20), labs[k][0], F(ANTON, 32), cols[k]); ctext(img, (x, y + 22), labs[k][1], F(ANTON, 36), WHITE)
        if k > 0 or lt >= sp.wt(sc, ks[3]):
            b = math.radians(-90 + (k - 0.5) * 90 + spin)
            ax, ay = cx + (R - 10) * math.cos(b), cy + (R - 10) * math.sin(b)
            d.ellipse([ax - 14, ay - 14, ax + 14, ay + 14], fill=GOLD)
    d.arc([cx - R, cy - R, cx + R, cy + R], 0, 360, fill=LINE, width=3)
    if lt >= tr - 0.2:
        q = eback(prog(lt, tr - 0.2, 0.5))
        ctext(img, (cx, cy - 20), "RISK", F(ANTON, int(70 * q) + 1), RED)
        ctext(img, (cx, cy + 50), "BADHTA HI JAATA", F(ANTON, int(34 * q) + 1), RED)


def sc_drawdown(img, sp, sc, lt):
    t50 = sp.wt(sc, sc["n50_word"]); t100 = sp.wt(sc, sc["n100_word"]); tp = sp.wt(sc, sc["pit_word"])
    glow_text(img, (W / 2, 330), "LOSS KI ULTI MATH", F(ANTON, 84), WHITE, GOLD, 8)
    rows = [(10, 11), (25, 33), (50, 100), (75, 300)]
    ctext(img, (300, 460), "LOSS", F(ANTON, 44), RED); ctext(img, (780, 460), "WAPAS AANE KO", F(ANTON, 44), GREEN)
    for k, (l, g) in enumerate(rows):
        ta = 0.3 + k * 0.4 if k != 2 else t50 - 0.3
        if k == 3: ta = t100 + 0.4
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.4)); y = 560 + k * 140; hi = k == 2
        rrect(img, (120, y - 55, 960, y + 55), 26, CARD2 if not hi else CARD, outline=GOLD if hi else LINE, width=6 if hi else 2)
        ctext(img, (300, y), f"-{l}%", F(ANTON, int(62 * q) + 1), RED)
        if k != 2 or lt >= t100 - 0.3:
            ctext(img, (780, y), f"+{g}%", F(ANTON, int(62 * q) + 1), GREEN)
        ImageDraw.Draw(img).line([(450, y), (600, y)], fill=MUTED, width=4)
    if lt >= tp - 0.3:
        q = eo(prog(lt, tp - 0.3, 0.6))
        rrect(img, (140, 1130, 940, 1250), 30, CARD, outline=RED, width=5)
        ctext(img, (W / 2, 1190), "Ek bada trade ye gaddha nahi bharta", F(POPB, int(34 * q) + 1), RED)
    ctext(img, (W / 2, 1300), "Math: gain needed = loss / (1 - loss)", F(POPM, 24), MUTED)


def sc_processvs(img, sp, sc, lt):
    t1 = sp.wt(sc, sc["one_word"]); th = sp.wt(sc, sc["habit_word"]); tp = sp.wt(sc, sc["proc_word"]); tr = sp.wt(sc, sc["res_word"])
    glow_text(img, (W / 2, 330), "PROCESS > RESULT", F(ANTON, 90), WHITE, GREEN, 8)
    d = ImageDraw.Draw(img)
    rrect(img, (90, 430, 520, 1180), 30, CARD, outline=RED, width=4); ctext(img, (305, 480), "EK TRADE", F(ANTON, 42), RED)
    rrect(img, (560, 430, 990, 1180), 30, CARD, outline=GREEN, width=4); ctext(img, (775, 480), "ROZ KI AADAT", F(ANTON, 42), GREEN)
    if lt >= t1 - 0.3:
        q = clamp((lt - t1 + 0.3) / 2.0)
        pts = []
        for i in range(61):
            u = i / 60 * q; y = 1050 - (380 * math.exp(-((u - 0.3) / 0.06) ** 2)) + (u > 0.35) * 200 * (u - 0.35)
            pts.append((120 + 370 * u, y))
        _cpath(img, pts, RED, 7)
    if lt >= th - 0.3:
        habits = ["Stop-loss", "1-2% risk", "Journal", "No revenge", "Plan"]
        for k, hb in enumerate(habits):
            ta = th - 0.3 + k * 0.35
            if lt < ta: continue
            q = eback(prog(lt, ta, 0.3)); y = 1080 - k * 115; x = 600 + k * 30
            rrect(img, (x, y - 45, x + 230 * q, y + 45), 18, GREEN)
            if q > 0.9: ctext(img, (x + 115, y), hb, F(POPB, 28), PURE)
    if lt >= tp - 0.1: _redstamp(img, "FOCUS", (775, 1240), lt, tp - 0.1, 56, -5, GREEN)
    if lt >= tr - 0.1:
        ctext(img, (305, 1240), "sirf result nahi", F(POPB, 32), RED)



def sc_tradecounter(img, sp, sc, lt):
    t20 = sp.wt(sc, sc["n20_word"]); tr = sp.wt(sc, sc["red_word"]); tn = sp.wt(sc, sc["name_word"]); te = sp.wt(sc, sc["enemy_word"])
    q = clamp(lt / max(0.5, tr))
    cx, cy, R = 300, 640, 170; d = ImageDraw.Draw(img)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=CARD, outline=WHITE, width=8)
    for k in range(12):
        a = math.radians(k * 30); d.line([(cx + (R - 25) * math.sin(a), cy - (R - 25) * math.cos(a)), (cx + (R - 8) * math.sin(a), cy - (R - 8) * math.cos(a))], fill=WHITE, width=4)
    ah = math.radians(-60 + 220 * q); am = math.radians(q * 360 * 6)
    d.line([(cx, cy), (cx + 90 * math.sin(ah), cy - 90 * math.cos(ah))], fill=WHITE, width=10)
    d.line([(cx, cy), (cx + 140 * math.sin(am), cy - 140 * math.cos(am))], fill=GOLD, width=6)
    hh = 9.25 + 6.25 * q; ctext(img, (cx, cy + R + 50), f"{int(hh):02d}:{int((hh % 1) * 60):02d}", F(ANTON, 54), WHITE)
    n = min(20, int(20 * clamp(lt / max(0.5, t20 + 0.3))))
    rrect(img, (540, 470, 980, 800), 30, CARD, outline=GOLD, width=5)
    ctext(img, (760, 530), "AAJ KE TRADES", F(ANTON, 38), MUTED)
    ctext(img, (760, 670), str(n), F(ANTON, 150), GOLD)
    bal = 100000 - 6500 * q
    col = RED if lt >= tr - 0.3 else WHITE
    rrect(img, (100, 930, 980, 1080), 30, CARD, outline=col, width=5)
    ctext(img, (540, 1005), f"ACCOUNT: ₹{int(bal):,}", F(ANTON, 66), col)
    if lt >= tn - 0.2:
        p = eback(prog(lt, tn - 0.2, 0.4)); glow_text(img, (W / 2, 330), "OVERTRADING", F(ANTON, int(110 * p) + 1), WHITE, RED, 10)
    if lt >= te - 0.1: _redstamp(img, "DUSHMAN NO. 1", (W / 2, 1200), lt, te - 0.1, 64, -5)


def sc_triggers(img, sp, sc, lt):
    ks = [sc["bore_word"], sc["fomo_word"], sc["rec_word"]]; tc = sp.wt(sc, sc["candle_word"]); to = sp.wt(sc, sc["opp_word"])
    glow_text(img, (W / 2, 330), "KYUN HOTA HAI?", F(ANTON, 90), WHITE, GOLD, 8)
    labs = [("BOREDOM", "khaali baithe"), ("FOMO", "move chhoot na jaaye"), ("RECOVER", "loss jaldi wapas")]
    cols = [(42, 120, 214), GOLD, RED]
    for k in range(3):
        ta = sp.wt(sc, ks[k])
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.4)); x = 90 + k * 305; y = 440 + (1 - p) * 200
        rrect(img, (x, y, x + 285, y + 260), 28, CARD, outline=cols[k], width=5)
        d = ImageDraw.Draw(img); ix, iy = x + 142, y + 80
        if k == 0:
            for j in range(3): ctext(img, (ix - 30 + j * 30, iy + 20 - j * 25), "z", F(ANTON, 34 + j * 10), cols[k])
        elif k == 1:
            d.polygon([(ix, iy - 50), (ix - 26, iy + 20), (ix + 26, iy + 20)], fill=cols[k]); d.rectangle([ix - 14, iy + 20, ix + 14, iy + 40], fill=RED)
        else:
            d.ellipse([ix - 42, iy - 42, ix + 42, iy + 42], outline=cols[k], width=6); d.line([(ix, iy), (ix, iy - 30)], fill=cols[k], width=6); d.line([(ix, iy), (ix + 24, iy + 8)], fill=cols[k], width=6)
        ctext(img, (x + 142, y + 170), labs[k][0], F(ANTON, 40), cols[k]); ctext(img, (x + 142, y + 220), labs[k][1], F(POPB, 22), MUTED)
    if lt >= tc - 0.3:
        rrect(img, (90, 760, 990, 1240), 30, CARD, outline=LINE, width=3)
        import random
        rnd = random.Random(5); price = 1000
        for j in range(14):
            o = price; c = o + rnd.uniform(-60, 60); hi = max(o, c) + rnd.uniform(5, 30); lo = min(o, c) - rnd.uniform(5, 30); price = c
            x = 140 + j * 60; sy = lambda v: 1000 - (v - 1000) * 1.3
            col = GREEN if c >= o else RED; d = ImageDraw.Draw(img)
            d.line([(x, sy(hi)), (x, sy(lo))], fill=col, width=3); d.rectangle([x - 16, min(sy(o), sy(c)), x + 16, max(sy(o), sy(c)) + 2], fill=col)
            ta = to - 0.4 + j * 0.12
            if lt >= ta:
                q = eback(prog(lt, ta, 0.3)); rrect(img, (x - 26 * q, sy(hi) - 60, x + 26 * q, sy(hi) - 26), 10, GOLD)
                if q > 0.8: ctext(img, (x, sy(hi) - 43), "BUY?", F(ANTON, 16), PURE)


def sc_chargemeter(img, sp, sc, lt):
    t50 = sp.wt(sc, sc["n50_word"]); td = sp.wt(sc, sc["day_word"]); tk = sp.wt(sc, sc["k1_word"]); tm = sp.wt(sc, sc["month_word"])
    glow_text(img, (W / 2, 330), "HAR TRADE KI KEEMAT", F(ANTON, 80), WHITE, GOLD, 8)
    rrect(img, (170, 420, 910, 1250), 50, (40, 44, 60))
    rrect(img, (220, 470, 860, 640), 24, (205, 225, 190))
    val = 0
    if lt >= t50 - 0.3: val = 50
    if lt >= td - 0.2: val = 50 * min(20, 1 + int((lt - td + 0.2) * 12))
    if lt >= tk: val = 1000
    if lt >= tm - 0.3: val = int(1000 + 19000 * eo(prog(lt, tm - 0.3, 1.0)))
    ctext(img, (830, 560), f"₹{val:,}", F(ANTON, 100), (30, 40, 30), "rm")
    lines = [(t50, "1 trade charges ≈ ₹50"), (td, "x 20 trades / din"), (tk, "= ₹1,000 / din"), (tm, "x 20 din = ₹20,000 / mahina")]
    for k, (ta, txt) in enumerate(lines):
        if lt < ta - 0.3: continue
        q = eback(prog(lt, ta - 0.3, 0.3)); y = 720 + k * 110
        ctext(img, (540, y), txt.replace("≈", "~").replace("~", "approx"), F(POPB, int(40 * q) + 1), RED if k == 3 else PURE)
    ctext(img, (W / 2, 1300), "Example · asli charges broker/product par depend", F(POPM, 24), MUTED)


def sc_fatigue(img, sp, sc, lt):
    tt = sp.wt(sc, sc["tired_word"]); tw = sp.wt(sc, sc["wrong_word"]); tq = sp.wt(sc, sc["qual_word"]); tn = sp.wt(sc, sc["qty_word"])
    glow_text(img, (W / 2, 330), "THAKA DIMAAG", F(ANTON, 96), WHITE, RED, 8)
    lvl = 1 - 0.8 * clamp((lt - 0.3) / max(1.0, tq))
    x0, y0 = 340, 430; rrect(img, (x0, y0, x0 + 400, y0 + 180), 24, CARD, outline=WHITE, width=6)
    rrect(img, (x0 + 400, y0 + 60, x0 + 430, y0 + 120), 6, WHITE)
    col = GREEN if lvl > 0.6 else (GOLD if lvl > 0.35 else RED)
    rrect(img, (x0 + 14, y0 + 14, x0 + 14 + 372 * lvl, y0 + 166), 16, col)
    ctext(img, (x0 + 200, y0 + 90), f"FOCUS {lvl * 100:.0f}%", F(ANTON, 50), WHITE if lvl < 0.5 else PURE)
    if lt >= tt - 0.3:
        rrect(img, (100, 680, 980, 1180), 30, CARD, outline=LINE, width=3)
        d = ImageDraw.Draw(img); g = clamp((lt - tt + 0.3) / max(1.0, tn - tt + 0.8))
        q1 = [(150 + 780 * u, 1120 - 380 * u) for u in [i / 40 * g for i in range(41)]]
        q2 = [(150 + 780 * u, 760 + 360 * u ** 0.8) for u in [i / 40 * g for i in range(41)]]
        if lt >= tq - 0.3: _cpath(img, q2, RED, 7); ctext(img, (900, 1150), "QUALITY", F(ANTON, 34), RED, "rm")
        if lt >= tn - 0.3: _cpath(img, q1, GOLD, 7); ctext(img, (900, 720), "QUANTITY", F(ANTON, 34), GOLD, "rm")
    if lt >= tw - 0.1: _redstamp(img, "GALAT FAISLE", (W / 2, 1250), lt, tw - 0.1, 56, -5)


def sc_rulecard(img, sp, sc, lt):
    rs = [sc["r1"], sc["r2"], sc["r3"]]
    glow_text(img, (W / 2, 330), "MERE TRADING RULES", F(ANTON, 82), WHITE, GREEN, 8)
    p = eback(prog(lt, 0.0, 0.5))
    rrect(img, (120, 420 + (1 - p) * 400, 960, 1200 + (1 - p) * 400), 30, PAPER, outline=GOLD, width=6)
    items = ["Max 3 trades / din", "2 loss = screen BAND", "Sirf apna setup"]
    d = ImageDraw.Draw(img)
    for k, it in enumerate(items):
        y = 560 + k * 190; ta = sp.wt(sc, rs[k])
        rrect(img, (180, y - 50, 280, y + 50), 16, PURE, outline=(60, 60, 80), width=4)
        ctext(img, (320, y), it, F(ANTON, 54), (20, 22, 34), "lm")
        if lt >= ta - 0.1:
            q = eo(prog(lt, ta - 0.1, 0.35))
            pts = [(198, y), (222, y + 26), (266, y - 34)]
            if q < 0.5: d.line([pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * q * 2, pts[0][1] + (pts[1][1] - pts[0][1]) * q * 2)], fill=GREEN, width=10)
            else: d.line([pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * (q - 0.5) * 2, pts[1][1] + (pts[2][1] - pts[1][1]) * (q - 0.5) * 2)], fill=GREEN, width=10)
    if lt >= sp.wt(sc, rs[2]) + 0.4:
        ctext(img, (700, 1130), "- signed: Trader", F(POPB, 30), (90, 90, 100))



def sc_weekzero(img, sp, sc, lt):
    tn = sp.wt(sc, sc["notrade_word"]); ts = sp.wt(sc, sc["screen_word"]); tz = sp.wt(sc, sc["zero_word"]); tw = sp.wt(sc, sc["why_word"])
    glow_text(img, (W / 2, 330), "IS HAFTE KE TRADES", F(ANTON, 80), WHITE, GOLD, 8)
    days = ["MON", "TUE", "WED", "THU", "FRI"]
    for k, dn in enumerate(days):
        q = eback(prog(lt, 0.2 + k * 0.15, 0.35)); x = 100 + k * 180; y = 440
        rrect(img, (x, y, x + 160, y + 200), 22, CARD, outline=LINE, width=3)
        rrect(img, (x, y, x + 160, y + 50), 0, GOLD); ctext(img, (x + 80, y + 25), dn, F(ANTON, 32), PURE)
        if lt >= tn - 0.2 + k * 0.15:
            ctext(img, (x + 80, y + 125), "0", F(ANTON, int(90 * q) + 1), MUTED)
    if lt >= ts - 0.3:
        p = eback(prog(lt, ts - 0.3, 0.4))
        rrect(img, (170, 720, 910, 1120), 26, (30, 34, 48)); rrect(img, (480, 1120, 600, 1180), 0, (30, 34, 48)); rrect(img, (380, 1180, 700, 1200), 8, (30, 34, 48))
        d = ImageDraw.Draw(img)
        pts = [(200 + 680 * u, 920 + 40 * math.sin(u * 20 + lt * 2) * math.cos(u * 5)) for u in [i / 80 for i in range(81)]]
        d.line(pts, fill=GOLD, width=5)
        ctext(img, (540, 770), "ORDERS: 0", F(ANTON, 40), GREEN if lt >= tz else PURE)
    if lt >= tw - 0.1:
        p = eback(prog(lt, tw - 0.1, 0.4)); glow_text(img, (W / 2, 1270), "PHIR BHI PROFITABLE?", F(ANTON, int(64 * p) + 1), GOLD, GOLD, 8)


def sc_setupfilter(img, sp, sc, lt):
    tsu = sp.wt(sc, sc["setup_word"]); tm = sp.wt(sc, sc["move_word"]); to = sp.wt(sc, sc["only_word"]); tf = sp.wt(sc, sc["fit_word"])
    glow_text(img, (W / 2, 330), "SETUP FILTER", F(ANTON, 96), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    d.polygon([(200, 640), (880, 640), (600, 940), (480, 940)], fill=CARD, outline=GOLD, width=6)
    rrect(img, (480, 940, 600, 1040), 0, CARD, outline=GOLD, width=6)
    ctext(img, (540, 700), "MERE RULES", F(ANTON, 44), GOLD)
    import random
    rnd = random.Random(11)
    if lt >= tm - 0.5:
        for k in range(22):
            ta = tm - 0.5 + k * 0.17; a = lt - ta
            if a < 0: continue
            x0 = rnd.uniform(220, 860); good = k == 15
            if not good:
                y = 430 + a * 420
                if y < 640: d.ellipse([x0 - 16, y - 16, x0 + 16, y + 16], fill=RED)
                else:
                    xx = x0 + (1 if x0 > 540 else -1) * (a - 0.5) * 500; yy = 640 - (a - 0.5) * 100
                    if a < 1.4: d.ellipse([xx - 14, yy - 14, xx + 14, yy + 14], outline=RED, width=3)
            else:
                y = 430 + a * 420 if a < 1.6 else 1100
                x = x0 + (540 - x0) * clamp((y - 640) / 400)
                d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=GREEN)
    if lt >= to - 0.2:
        rrect(img, (100, 470, 400, 560), 22, CARD, outline=RED, width=3); ctext(img, (250, 515), "Har move: NO", F(POPB, 30), RED)
    if lt >= tf - 0.2:
        p = eback(prog(lt, tf - 0.2, 0.4))
        rrect(img, (330, 1110, 750, 1220), 30, GREEN); ctext(img, (540, 1165), "A+ TRADE", F(ANTON, int(60 * p) + 1), PURE)


def sc_sideways(img, sp, sc, lt):
    tn = sp.wt(sc, sc["notrade_word"]); tp = sp.wt(sc, sc["pos_word"]); ts = sp.wt(sc, sc["save_word"])
    glow_text(img, (W / 2, 330), "SIDEWAYS MARKET", F(ANTON, 90), WHITE, GOLD, 8)
    rrect(img, (90, 420, 990, 1000), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); yt, yb = 560, 860
    q = clamp(lt / 2.5)
    pts = [(130 + 820 * u, 710 + 140 * math.sin(u * 30) * math.cos(u * 11) * (0.7 + 0.3 * math.sin(u * 4))) for u in [i / 120 * q for i in range(121)]]
    _cpath(img, pts, WHITE, 5)
    _dash(d, 130, 950, yt, MUTED, 3); _dash(d, 130, 950, yb, MUTED, 3)
    if lt >= tn - 0.3:
        a = eo(prog(lt, tn - 0.3, 0.5))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rectangle([130, yt, 950, yb], fill=RED + (int(50 * a),)); img.alpha_composite(lay)
        ctext(img, (540, 710), "NO TRADE ZONE", F(ANTON, int(80 * a) + 1), RED)
    if lt >= tp - 0.2:
        p = eback(prog(lt, tp - 0.2, 0.4))
        rrect(img, (140, 1040, 940, 1140), 30, CARD2, outline=GOLD, width=4)
        ctext(img, (540, 1090), "Cash bhi ek POSITION hai", F(POPB, int(40 * p) + 1), WHITE)
    if lt >= ts - 0.2:
        q = eo(prog(lt, ts - 0.2, 1.0))
        ctext(img, (540, 1220), f"Bacha liya: ₹{int(8000 * q):,}", F(ANTON, 64), GREEN)
        ctext(img, (540, 1290), "(example)", F(POPM, 24), MUTED)


def sc_fishwait(img, sp, sc, lt):
    tw = sp.wt(sc, sc["wait_word"]); tp = sp.wt(sc, sc["pull_word"])
    glow_text(img, (W / 2, 330), "PATIENCE = EDGE", F(ANTON, 90), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img); wy = 900
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rectangle([90, wy, 990, 1250], fill=(42, 120, 214, 60)); img.alpha_composite(lay)
    for j in range(3):
        pts = [(90 + x, wy + j * 70 + 10 * math.sin(x / 40 + lt * 2 + j)) for x in range(0, 901, 15)]
        d.line(pts, fill=(42, 120, 214), width=4)
    d.line([(150, 520), (560, 470)], fill=(110, 70, 30), width=14)
    pulled = lt >= tp - 0.1
    fy = wy - 10 + (6 * math.sin(lt * 4) if not pulled else -240 * eo(prog(lt, tp - 0.1, 0.5)))
    fx = 720
    d.line([(560, 470), (fx, fy)], fill=MUTED, width=3)
    d.ellipse([fx - 18, fy - 18, fx + 18, fy + 18], fill=RED, outline=PURE, width=3)
    if pulled:
        rrect(img, (fx - 120, fy + 30, fx + 120, fy + 110), 30, GREEN); ctext(img, (fx, fy + 70), "A+ SETUP", F(ANTON, 40), PURE)
    if lt >= tw - 0.2 and not pulled:
        hrs = 1 + int((lt - tw + 0.2) * 2)
        ctext(img, (330, 640), f"Intezaar... {hrs} ghante", F(POPB, 36), MUTED)
    ctext(img, (540, 1300), "Har din trade zaroori nahi", F(ANTON, 50), WHITE)



def sc_tenk(img, sp, sc, lt):
    tt = sp.wt(sc, sc["truth_word"])
    glow_text(img, (W / 2, 330), "₹10,000 SE TRADING?", F(ANTON, 84), WHITE, GOLD, 8)
    for k in range(5):
        q = eback(prog(lt, 0.1 + k * 0.15, 0.35)); y = 820 - k * 46
        rrect(img, (260, y - 70 * q, 820, y + 70 * q), 16, (200, 225, 190), outline=(90, 130, 80), width=4)
        if q > 0.9 and k == 4:
            ctext(img, (540, y), "₹2,000 x 5", F(ANTON, 52), (40, 70, 40))
    ctext(img, (540, 990), "= ₹10,000", F(ANTON, 90), GREEN)
    if lt >= 1.6:
        p = eback(prog(lt, 1.6, 0.4)); ctext(img, (540, 1120), "Kitna PRACTICAL?", F(ANTON, int(70 * p) + 1), WHITE)
    if lt >= tt - 0.1: _redstamp(img, "SACHCHAI", (W / 2, 1240), lt, tt - 0.1, 60, -5)


def sc_lotmath(img, sp, sc, lt):
    tl = sp.wt(sc, sc["lot_word"]); tm = sp.wt(sc, sc["margin_word"]); tn = sp.wt(sc, sc["no_word"])
    glow_text(img, (W / 2, 330), "NIFTY LOT KI MATH", F(ANTON, 84), WHITE, GOLD, 8)
    if lt >= tl - 0.3:
        q = eback(prog(lt, tl - 0.3, 0.4))
        rrect(img, (110, 430, 970, 640), 30, CARD, outline=GOLD, width=5)
        ctext(img, (540, 490), "1 LOT = 65 units (Jan 2026 se)", F(POPB, 36), WHITE)
        ctext(img, (540, 575), "65 x ~25,000 = ~₹16 LAKH", F(ANTON, int(58 * q) + 1), GOLD)
    if lt >= tm - 0.6:
        d = ImageDraw.Draw(img); yb = 1130
        rows = [("FUTURES MARGIN", 175000, RED), ("AAPKA CAPITAL", 10000, GREEN)]
        for k, (lab, v, col) in enumerate(rows):
            q = eo(prog(lt, tm - 0.6 + k * (tn - tm + 0.3), 0.8)); x = 230 + k * 380; h = 400 * v / 175000 * q
            rrect(img, (x, yb - max(h, 6), x + 240, yb), 8, col)
            ctext(img, (x + 120, yb - max(h, 6) - 45), f"~₹{int(v * q):,}" if k == 0 else f"₹{int(v * q):,}", F(ANTON, 48), col)
            ctext(img, (x + 120, yb + 40), lab, F(ANTON, 32), WHITE)
        d.line([(180, yb), (900, yb)], fill=LINE, width=4)
    if lt >= tn - 0.1: _redstamp(img, "NAHI HOGA", (760, 860), lt, tn - 0.1, 58, -6)
    ctext(img, (W / 2, 1270), "Approx · margin Nifty level/volatility par badalta hai", F(POPM, 24), MUTED)


def sc_capitalpie(img, sp, sc, lt):
    tp = sp.wt(sc, sc["prem_word"]); tl = sp.wt(sc, sc["lot_word"]); th = sp.wt(sc, sc["half_word"])
    glow_text(img, (W / 2, 330), "OPTION BUYING", F(ANTON, 96), WHITE, GOLD, 8)
    if lt >= tp - 0.3:
        q = eback(prog(lt, tp - 0.3, 0.4))
        rrect(img, (110, 420, 970, 540), 30, CARD, outline=LINE, width=3)
        ctext(img, (540, 480), "Premium ₹100 x 65 = ₹6,500 / lot", F(POPB, int(40 * q) + 1), WHITE)
    cx, cy, R = W / 2, 850, 230; d = ImageDraw.Draw(img)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=GREEN)
    if lt >= tl - 0.3:
        a = 360 * 0.65 * eo(prog(lt, tl - 0.3, 0.9))
        d.pieslice([cx - R, cy - R, cx + R, cy + R], -90, -90 + a, fill=RED)
        d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=PAPER)
        ctext(img, (cx, cy - 20), f"{int(65 * a / 234)}%", F(ANTON, 80), RED)
        ctext(img, (cx, cy + 50), "ek trade me", F(POPB, 28), MUTED)
    if lt >= th - 0.1: _redstamp(img, "AADHE SE ZYADA DAAV PAR", (W / 2, 1150), lt, th - 0.1, 50, -4)
    if lt >= th + 0.6:
        ctext(img, (W / 2, 1260), "1-2% risk rule: sirf ₹100-200 / trade", F(POPB, 34), GREEN)


def sc_learnfees(img, sp, sc, lt):
    tf = sp.wt(sc, sc["fees_word"]); tc = sp.wt(sc, sc["cash_word"]); tg = sp.wt(sc, sc["grow_word"])
    glow_text(img, (W / 2, 330), "SAHI SOCH", F(ANTON, 100), WHITE, GREEN, 8)
    if lt >= tf - 0.3:
        q = eback(prog(lt, tf - 0.3, 0.45))
        rrect(img, (200, 430, 880, 700), 20, PAPER, outline=GOLD, width=5)
        ctext(img, (540, 480), "RECEIPT", F(ANTON, 36), (90, 90, 100))
        ctext(img, (540, 570), "Seekhne ki fees: ₹10,000", F(ANTON, int(50 * q) + 1), (20, 22, 34))
        ctext(img, (540, 650), "Kamai ka target nahi", F(POPB, 30), RED)
    steps = [(tc, "1. Cash market, chhoti quantity", GOLD), (tc + 1.2, "2. Journal + 1-2% risk", GOLD), (tg - 0.4, "3. Capital apni kamai/saving se badhao", GREEN)]
    for k, (ta, txt, col) in enumerate(steps):
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.4)); y = 790 + k * 140; x = (1 - p) * 900
        rrect(img, (110 + x, y - 55, 970 + x, y + 55), 26, CARD, outline=col, width=5)
        ctext(img, (540 + x, y), txt, F(POPB, 34), WHITE)
    if lt >= tg:
        d = ImageDraw.Draw(img); q = eo(prog(lt, tg, 0.8))
        for k in range(5):
            h = 30 + k * 30 * q; x = 380 + k * 70
            rrect(img, (x, 1290 - h, x + 50, 1290), 6, GREEN)



def sc_angrymeter(img, sp, sc, lt):
    ta = sp.wt(sc, sc["anger_word"]); td = sp.wt(sc, sc["dbl_word"]); tn = sp.wt(sc, sc["name_word"])
    if lt >= tn - 0.2:
        p = eback(prog(lt, tn - 0.2, 0.4)); glow_text(img, (W / 2, 330), "REVENGE TRADING", F(ANTON, int(90 * p) + 1), WHITE, RED, 10)
    p = eback(prog(lt, 0.0, 0.4))
    rrect(img, (110, 430, 560, 640), 30, CARD, outline=RED, width=6)
    ctext(img, (335, 490), "TRADE 1", F(POPB, 30), MUTED); ctext(img, (335, 575), "-₹2,000", F(ANTON, int(76 * p) + 1), RED)
    tx, ty0, ty1 = 780, 440, 1000; d = ImageDraw.Draw(img)
    rrect(img, (tx - 40, ty0, tx + 40, ty1), 40, CARD, outline=WHITE, width=5)
    d.ellipse([tx - 70, ty1 - 40, tx + 70, ty1 + 100], fill=RED, outline=WHITE, width=5)
    lvl = 0.1 + 0.85 * eo(prog(lt, ta - 0.2, 1.2)) if lt >= ta - 0.2 else 0.1
    rrect(img, (tx - 24, ty1 - (ty1 - ty0 - 20) * lvl, tx + 24, ty1 + 10), 24, RED)
    ctext(img, (tx, ty1 + 30), "GUSSA", F(ANTON, 30), PURE)
    if lt >= td - 0.3:
        q = eback(prog(lt, td - 0.3, 0.4))
        rrect(img, (110, 700, 560, 1000), 30, CARD, outline=GOLD, width=6)
        ctext(img, (335, 760), "TRADE 2", F(POPB, 30), MUTED)
        ctext(img, (335, 870), "QTY x2", F(ANTON, int(100 * q) + 1), GOLD)
    if lt >= td + 0.4:
        sx = math.sin(lt * 45) * 5
        ctext(img, (W / 2 + sx, 1150), "\"Abhi sab wapas laata hoon!\"", F(POPB, 40), RED)


def sc_marketwall(img, sp, sc, lt):
    tr = sp.wt(sc, sc["revenge_word"]); tw = sp.wt(sc, sc["wall_word"]); tc = sp.wt(sc, sc["care_word"])
    glow_text(img, (W / 2, 330), "BADLA KISSE?", F(ANTON, 96), WHITE, GOLD, 8)
    d = ImageDraw.Draw(img)
    if lt >= tw - 0.4:
        q = eback(prog(lt, tw - 0.4, 0.5))
        for r in range(7):
            for c in range(4):
                x = 620 + c * 90 + (45 if r % 2 else 0); y = 1150 - r * 90 * q
                if x + 86 > 1000: continue
                rrect(img, (x, y - 84, x + 86, y), 6, (170, 80, 60), outline=(120, 50, 40), width=3)
        if q > 0.9:
            rrect(img, (630, 640, 980, 740), 20, (30, 34, 48)); ctext(img, (805, 690), "MARKET", F(ANTON, 54), PURE)
    if lt >= tr - 0.3:
        for k in range(4):
            a = lt - (tr - 0.3 + k * 0.45)
            if a < 0: continue
            u = (a % 1.2) / 1.2; x = 180 + 420 * (u * 2 if u < 0.5 else 2 - u * 2); y = 700 + k * 110
            d.polygon([(x, y - 20), (x + 60, y), (x, y + 20)], fill=RED)
            ctext(img, (x - 60, y), "BADLA", F(ANTON, 26), RED)
    if lt >= tc - 0.2:
        p = eback(prog(lt, tc - 0.2, 0.4))
        rrect(img, (110, 1200, 970, 1290), 30, CARD2, outline=GOLD, width=4)
        ctext(img, (540, 1245), "Market ko aapke loss se farak nahi padta", F(POPB, int(32 * p) + 1), WHITE)


def sc_doubledown(img, sp, sc, lt):
    td = sp.wt(sc, sc["dbl_word"]); tw = sp.wt(sc, sc["wrong_word"]); tp = sp.wt(sc, sc["pit_word"])
    glow_text(img, (W / 2, 330), "DOUBLE QTY = DOUBLE RISK", F(ANTON, 72), WHITE, RED, 8)
    rows = [(0.2, "Trade 1 (1 lot)", -2000, RED), (tw - 0.3, "Trade 2 (2 lot)", -4000, RED)]
    tot = 0
    for k, (ta, lab, v, col) in enumerate(rows):
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.4)); y = 480 + k * 130
        rrect(img, (110, y - 55, 970, y + 55), 26, CARD, outline=col, width=4)
        ctext(img, (150, y), lab, F(POPB, 38), WHITE, "lm"); ctext(img, (930, y), f"₹{int(v * q):,}", F(ANTON, 54), col, "rm")
        tot += v * q
    if lt >= td - 0.2:
        ctext(img, (540, 760), "Risk: 1x  ->  2x", F(ANTON, 60), GOLD)
    d = ImageDraw.Draw(img); x0, x1, yg = 160, 920, 900
    d.line([(x0, yg), (x1, yg)], fill=WHITE, width=5)
    depth = 120 * (abs(tot) / 6000) * (1 + 0.3 * (lt >= tp))
    if depth > 1:
        d.polygon([(380, yg), (700, yg), (640, yg + depth * 2.2), (440, yg + depth * 2.2)], fill=(120, 70, 40))
    if lt >= tw:
        ctext(img, (540, 1250), f"TOTAL: ₹{int(tot):,}", F(ANTON, 70), RED)
    if lt >= tp - 0.1: _redstamp(img, "BADA GADDHA", (820, 1060), lt, tp - 0.1, 50, -6)


def sc_cooloff(img, sp, sc, lt):
    tb = sp.wt(sc, sc["band_word"]); tn = sp.wt(sc, sc["next_word"]); tq = sp.wt(sc, sc["normal_word"])
    glow_text(img, (W / 2, 330), "RULE", F(ANTON, 110), WHITE, GREEN, 10)
    d = ImageDraw.Draw(img); cx, cy, R = W / 2, 700, 170
    off = lt >= tb - 0.1
    col = RED if off else GREEN
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=CARD, outline=col, width=14)
    d.arc([cx - 90, cy - 90, cx + 90, cy + 90], -60, 240, fill=col, width=16); d.line([(cx, cy - 110), (cx, cy - 10)], fill=col, width=16)
    ctext(img, (cx, cy + R + 60), "BADE LOSS KE BAAD: TRADING BAND" if off else "TRADING ON", F(ANTON, 44), col)
    if lt >= tn - 0.2:
        q = eo(prog(lt, tn - 0.2, 0.8)); sy = 1200 - 120 * q
        d.pieslice([cx - 110, sy - 110, cx + 110, sy + 110], 180, 360, fill=GOLD)
        for k in range(7):
            a = math.radians(180 + k * 30); d.line([(cx + 130 * math.cos(a), sy + 130 * math.sin(a)), (cx + 170 * math.cos(a), sy + 170 * math.sin(a))], fill=GOLD, width=6)
        d.line([(110, 1200), (970, 1200)], fill=WHITE, width=4)
    if lt >= tq - 0.2:
        ctext(img, (cx, 1270), "Agla din: NORMAL quantity", F(ANTON, 54), GREEN)



def _hourglass(d, cx, cy, s, col, sand):
    d.polygon([(cx - 50 * s, cy - 80 * s), (cx + 50 * s, cy - 80 * s), (cx, cy), (cx - 50 * s, cy + 80 * s), (cx + 50 * s, cy + 80 * s), (cx, cy)], outline=col, width=5)
    d.line([(cx - 60 * s, cy - 80 * s), (cx + 60 * s, cy - 80 * s)], fill=col, width=8); d.line([(cx - 60 * s, cy + 80 * s), (cx + 60 * s, cy + 80 * s)], fill=col, width=8)
    top = 1 - sand; d.polygon([(cx - 40 * s * top, cy - 10 * s - 60 * s * top), (cx + 40 * s * top, cy - 10 * s - 60 * s * top), (cx, cy - 5 * s)], fill=GOLD)
    d.polygon([(cx - 45 * s * sand, cy + 75 * s), (cx + 45 * s * sand, cy + 75 * s), (cx, cy + 75 * s - 60 * s * sand)], fill=GOLD)


def sc_vsscale(img, sp, sc, lt):
    tb = sp.wt(sc, sc["both_word"]); th = sp.wt(sc, sc["half_word"])
    glow_text(img, (W / 2, 330), "PATIENCE YA STRATEGY?", F(ANTON, 76), WHITE, GOLD, 8)
    merge = eo(prog(lt, tb - 0.2, 0.6)) if lt >= tb - 0.2 else 0
    d = ImageDraw.Draw(img)
    for k, (lab, col) in enumerate((("PATIENCE", GOLD), ("STRATEGY", (42, 120, 214)))):
        p = eback(prog(lt, 0.2 + k * 0.6, 0.4)); x = (110 if k == 0 else 590) + (60 if k == 0 else -60) * merge
        rrect(img, (x, 470, x + 380, 900), 30, CARD, outline=col, width=6)
        ctext(img, (x + 190, 840), lab, F(ANTON, int(50 * p) + 1), col)
        if k == 0: _hourglass(d, x + 190, 650, 1.1, col, (lt * 0.25) % 1)
        else:
            for j in range(3):
                y = 570 + j * 70; d.rectangle([x + 70, y - 18, x + 106, y + 18], outline=col, width=4)
                d.line([(x + 76, y), (x + 86, y + 12), (x + 102, y - 14)], fill=GREEN, width=5); d.line([(x + 130, y), (x + 310, y)], fill=MUTED, width=6)
    if lt < tb - 0.2:
        ctext(img, (545, 690), "VS", F(ANTON, 56), RED)
    if lt >= tb:
        p = eback(prog(lt, tb, 0.4)); ctext(img, (540, 1010), "JAWAB: DONO", F(ANTON, int(90 * p) + 1), GREEN)
    if lt >= th - 0.2:
        ctext(img, (540, 1140), "Ek ke bina doosri bekaar", F(POPB, 44), RED)


def sc_combolock(img, sp, sc, lt):
    te = sp.wt(sc, sc["entry_word"]); tw = sp.wt(sc, sc["wait_word"]); tp = sp.wt(sc, sc["plan_word"])
    glow_text(img, (W / 2, 330), "DONO KAISE KAAM KARTE?", F(ANTON, 72), WHITE, GOLD, 8)
    rrect(img, (90, 420, 990, 1000), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    def y_at(u): return 800 + 70 * math.sin(u * 18) * (1 - u) - (u > 0.55) * 380 * (u - 0.55) / 0.45
    ex = 140 + 800 * 0.55
    if lt >= te - 0.3:
        d.line([(ex, 460), (ex, 960)], fill=(42, 120, 214), width=4)
        rrect(img, (ex - 110, 440, ex + 110, 500), 16, (42, 120, 214)); ctext(img, (ex, 470), "ENTRY ZONE", F(ANTON, 30), PURE)
        ctext(img, (300, 470), "Strategy batati", F(POPB, 28), (42, 120, 214))
    T = 0.55 * clamp((lt - 0.3) / max(0.5, tw - 0.3)) if lt < tp - 0.5 else 0.55 + 0.45 * clamp((lt - tp + 0.5) / 1.2)
    _cpath(img, [(140 + 800 * u, y_at(u)) for u in [i / 100 * T for i in range(101)]], GOLD, 7)
    if lt >= tw - 0.4 and lt < tp:
        _hourglass(d, 300, 880, 0.7, GOLD, clamp((lt - tw + 0.4) / 2))
        ctext(img, (300, 970), "Patience: ruko", F(POPB, 28), GOLD)
    if lt >= tp - 0.2:
        _dash(d, 140, 940, 560, GREEN); ctext(img, (930, 535), "PLAN TARGET", F(ANTON, 30), GREEN, "rm")
        if T > 0.95: _redstamp(img, "PLAN TAK CHALA", (W / 2, 1130), lt, tp + 1.0, 54, -5, GREEN)


def sc_matrix2x2(img, sp, sc, lt):
    tw = sp.wt(sc, sc["wait_word"]); tg = sp.wt(sc, sc["gamble_word"])
    glow_text(img, (W / 2, 330), "EK KE BINA?", F(ANTON, 96), WHITE, RED, 8)
    cells = [(0, "Strategy NAHI", "Patience HAAN", "= Bas intezaar", GOLD, tw - 0.3), (1, "Strategy HAAN", "Patience NAHI", "= Bas JUAA", RED, tg - 0.3), (2, "Strategy HAAN", "Patience HAAN", "= EDGE", GREEN, tg + 1.0)]
    for k, l1, l2, res, col, ta in cells:
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.4)); y = 460 + k * 270
        rrect(img, (110, y, 970, y + 240), 30, CARD, outline=col, width=6)
        ctext(img, (330, y + 80), l1, F(POPB, 34), WHITE); ctext(img, (330, y + 150), l2, F(POPB, 34), WHITE)
        ctext(img, (760, y + 120), res, F(ANTON, int(56 * q) + 1), col)



def _phone(img, x, y, w, h, title, col):
    rrect(img, (x, y, x + w, y + h), 40, (25, 28, 40))
    rrect(img, (x + 14, y + 50, x + w - 14, y + h - 30), 24, (232, 240, 246))
    rrect(img, (x + 14, y + 50, x + w - 14, y + 120), 0, col); ctext(img, (x + w / 2, y + 85), title, F(ANTON, 34), PURE)


def sc_copyhook(img, sp, sc, lt):
    tc = sp.wt(sc, sc["copy_word"]); tk = sp.wt(sc, sc["risk_word"])
    glow_text(img, (W / 2, 330), "COPY TRADING?", F(ANTON, 96), WHITE, RED, 8)
    _phone(img, 90, 430, 380, 640, "EXPERT", GOLD)
    rrect(img, (130, 560, 430, 650), 20, PURE); ctext(img, (280, 605), "BUY XYZ", F(ANTON, 46), GREEN)
    if lt >= tc - 0.3:
        q = eo(prog(lt, tc - 0.3, 0.5)); d = ImageDraw.Draw(img)
        d.line([(480, 750), (480 + 120 * q, 750)], fill=GOLD, width=10)
        if q > 0.9: d.polygon([(600, 730), (630, 750), (600, 770)], fill=GOLD)
        ctext(img, (540, 700), "COPY", F(ANTON, 30), GOLD)
        _phone(img, 610, 430, 380, 640, "AAP", (42, 120, 214))
        rrect(img, (650, 560, 950, 650), 20, PURE); ctext(img, (800, 605), "BUY XYZ", F(ANTON, int(46 * q) + 1), GREEN)
    if lt >= tk - 0.1: _redstamp(img, "KHATARNAAK", (W / 2, 1180), lt, tk - 0.1, 70, -5)


def sc_blindspots(img, sp, sc, lt):
    ks = sc["q_words"]; ts = sp.wt(sc, sc["sell_word"]); tf = sp.wt(sc, sc["stuck_word"])
    glow_text(img, (W / 2, 330), "AAPKO NAHI PATA", F(ANTON, 90), WHITE, GOLD, 8)
    labs = ["Uska STOP-LOSS", "Uski QUANTITY", "Uska EXIT"]
    for k in range(3):
        ta = sp.wt(sc, ks[k])
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.35)); y = 450 + k * 125; x = (1 - p) * 900
        rrect(img, (110 + x, y, 970 + x, y + 105), 26, CARD, outline=LINE, width=3)
        ctext(img, (150 + x, y + 52), labs[k], F(POPB, 38), WHITE, "lm"); ctext(img, (930 + x, y + 52), "???", F(ANTON, 56), RED, "rm")
    if lt >= ts - 0.3:
        q = eo(prog(lt, ts - 0.3, 0.8))
        rrect(img, (110, 860, 520, 1130), 30, CARD, outline=GREEN, width=5)
        ctext(img, (315, 920), "EXPERT", F(ANTON, 40), GREEN); ctext(img, (315, 1010), "BECH KE", F(ANTON, 48), GREEN); ctext(img, (315, 1075), "NIKAL GAYA", F(ANTON, 40), GREEN)
        person(img, 315 + 200 * q, 1200, 0.7, GREEN)
    if lt >= tf - 0.3:
        sx = math.sin(lt * 40) * 5
        rrect(img, (560 + sx, 860, 970 + sx, 1130), 30, CARD, outline=RED, width=5)
        ctext(img, (765 + sx, 920), "AAP", F(ANTON, 40), RED); ctext(img, (765 + sx, 1030), "FANSE", F(ANTON, 76), RED)


def sc_ownplan(img, sp, sc, lt):
    tp = sp.wt(sc, sc["proc_word"]); tl = sp.wt(sc, sc["plan_word"]); tr = sp.wt(sc, sc["risk_word"])
    glow_text(img, (W / 2, 330), "SAHI RAASTA", F(ANTON, 100), WHITE, GREEN, 8)
    d = ImageDraw.Draw(img)
    rrect(img, (380, 440, 560, 620), 20, CARD, outline=MUTED, width=6); rrect(img, (430, 490, 610, 670), 20, CARD, outline=MUTED, width=6)
    ctext(img, (520, 580), "COPY", F(ANTON, 36), MUTED)
    q = eo(prog(lt, 0.3, 0.4)); d.line([(360, 690 - 270 * q), (360 + 280 * q, 690 - 270 * q * 0 + -270 * q * 0)], fill=RED, width=0)
    d.line([(360, 420), (360 + 280 * q, 420 + 280 * q)], fill=RED, width=14)
    if lt >= tp - 0.3:
        p = eback(prog(lt, tp - 0.3, 0.4))
        rrect(img, (160, 760, 920, 880), 34, GOLD); ctext(img, (540, 820), "PROCESS SEEKHO", F(ANTON, int(60 * p) + 1), PURE)
    for k, (ta, txt) in enumerate(((tl, "APNA PLAN"), (tr, "APNA RISK"))):
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.4)); x = 130 + k * 430
        rrect(img, (x, 960, x + 390, 1100), 30, CARD, outline=GREEN, width=6)
        ctext(img, (x + 195, 1030), txt, F(ANTON, int(56 * p) + 1), GREEN)



def _chapter(img, lt, num, title, col=None):
    col = col or GOLD
    p = eback(prog(lt, 0.0, 0.45))
    rrect(img, (W / 2 - 230, 250, W / 2 + 230, 300), 25, col, alpha=int(255 * min(1, p)))
    ctext(img, (W / 2, 275), f"CHAPTER {num}", F(ANTON, 30), PURE, alpha=int(255 * min(1, p)))
    glow_text(img, (W / 2, 360), title, F(ANTON, int(78 * p) + 1), WHITE, col, 8)


def sc_storyhook(img, sp, sc, lt):
    tr = sp.wt(sc, sc["right_word"]); tg = sp.wt(sc, sc["mist_word"]); tl = sp.wt(sc, sc["lost_word"])
    rrect(img, (W / 2 - 170, 255, W / 2 + 170, 305), 25, (20, 22, 34)); ctext(img, (W / 2, 280), "STORY FILES", F(ANTON, 32), GOLD)
    if lt >= tr - 0.3:
        p = eback(prog(lt, tr - 0.3, 0.4))
        glow_text(img, (W / 2, 450), "WO SAHI THA.", F(ANTON, int(120 * p) + 1), GREEN, GREEN, 10)
    rrect(img, (140, 560, 940, 940), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); T = clamp(lt / max(1, tl))
    pts = [(170 + 740 * u, 860 - 260 * u - 60 * math.sin(u * 9) * (u < 0.5)) for u in [i / 80 * T for i in range(81)]]
    _cpath(img, pts, GREEN, 7)
    if lt >= tg - 0.2:
        q = eo(prog(lt, tg - 0.2, 1.2)); v = 500000 - 420000 * q
        sx = math.sin(lt * 50) * 6 * (q < 1)
        ctext(img, (W / 2 + sx, 1030), "₹" + inr(v), F(ANTON, 110), RED if q > 0.3 else WHITE)
        ctext(img, (W / 2, 1120), "ACCOUNT", F(POPB, 32), MUTED)
    if lt >= tl - 0.1:
        _redstamp(img, "PHIR BHI SAB GAYA", (W / 2, 1250), lt, tl - 0.1, 66, -5)


def sc_charintro(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"])
    tn = sp.wt(sc, sc["name_word"])
    q = eback(prog(lt, 0.2, 0.5))
    rrect(img, (300, 450, 780, 900), 40, CARD, outline=GOLD, width=6)
    person(img, 540, 690, 2.0 * q, WHITE)
    if lt >= tn - 0.2:
        rrect(img, (330, 860, 750, 940), 24, GOLD); ctext(img, (540, 900), sc["name"], F(ANTON, 46), PURE)
        ctext(img, (540, 975), "(kalpanik kirdaar)", F(POPB, 28), MUTED)
    for k, (txt, wk) in enumerate(sc["chips"]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.35)); y = 1050 + k * 100
        rrect(img, (160, y - 40, 920, y + 40), 30, CARD2, outline=LINE, width=3, alpha=int(255 * min(1, p)))
        ctext(img, (540, y), txt, F(POPB, int(36 * p) + 1), WHITE)


def sc_allin(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    tc = sp.wt(sc, sc["cap_word"]); to = sp.wt(sc, sc["opt_word"]); tn = sp.wt(sc, sc["nosl_word"]); th = sp.wt(sc, sc["nohedge_word"])
    rrect(img, (300, 980, 780, 1180), 30, CARD, outline=GOLD, width=6)
    ctext(img, (540, 1040), "1 CALL OPTION", F(ANTON, 50), GOLD); ctext(img, (540, 1120), "Nifty · weekly", F(POPB, 30), MUTED)
    for k in range(10):
        ta = tc - 0.2 + k * 0.08
        if lt < ta: continue
        start = to - 0.2 + k * 0.1; m = eo(prog(lt, start, 0.6)) if lt >= start else 0
        x0 = 200 + (k % 5) * 150; y0 = 480 + (k // 5) * 130
        x = x0 + (540 - 60 - x0) * m; y = y0 + (1040 - y0) * m
        if m < 0.98:
            rrect(img, (x, y, x + 120, y + 80), 10, (200, 225, 190), outline=(90, 130, 80), width=3)
            ctext(img, (x + 60, y + 40), "₹50K", F(ANTON, 28), (40, 70, 40))
    if lt >= tc:
        ctext(img, (540, 820), "₹5,00,000 = 100% CAPITAL", F(ANTON, 52), WHITE)
    if lt >= tn - 0.1: _redstamp(img, "NO STOP-LOSS", (330, 1280), lt, tn - 0.1, 46, -6)
    if lt >= th - 0.1: _redstamp(img, "NO HEDGE", (780, 1280), lt, th - 0.1, 46, 5)


def sc_gapdown(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    tm = sp.wt(sc, sc["mon_word"]); tf = sp.wt(sc, sc["fall_word"]); tp = sp.wt(sc, sc["prem_word"])
    rrect(img, (90, 440, 990, 960), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img)
    for k in range(6):
        x = 150 + k * 80; o = 760 - k * 25; c = o - 30
        d.line([(x, c - 20), (x, o + 20)], fill=GREEN, width=3); d.rectangle([x - 22, c, x + 22, o], fill=GREEN)
    ctext(img, (330, 480), "FRIDAY", F(ANTON, 30), MUTED)
    if lt >= tm - 0.2:
        ctext(img, (760, 480), "MONDAY", F(ANTON, 30), RED)
        q = eo(prog(lt, tf - 0.4, 0.8)) if lt >= tf - 0.4 else 0
        x = 760; o = 620; c = o + 280 * q
        d.line([(x, o - 20), (x, c + 25)], fill=RED, width=4); d.rectangle([x - 40, o, x + 40, max(o + 2, c)], fill=RED)
        if q > 0.5: ctext(img, (880, c), "-2%", F(ANTON, 60), RED)
    if lt >= tp - 0.4:
        q = eo(prog(lt, tp - 0.4, 0.9))
        rrect(img, (140, 1020, 940, 1180), 30, CARD, outline=RED, width=5)
        ctext(img, (330, 1100), "PREMIUM", F(ANTON, 50), WHITE)
        ctext(img, (720, 1100), f"₹{int(200 - 100 * q)}", F(ANTON, 90), RED)
        ctext(img, (540, 1240), "Position: ₹5L  ->  ~₹2.5L", F(POPB, 36), RED)
    ctext(img, (540, 1310), "Kalpanik kahani · illustrative numbers", F(POPM, 24), MUTED)


def sc_panicsell(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    th = sp.wt(sc, sc["hold_word"]); ts = sp.wt(sc, sc["sell_word"]); tl = sp.wt(sc, sc["left_word"])
    d = ImageDraw.Draw(img)
    rate = 2 + 6 * clamp(lt / max(1, ts))
    pts = []
    for i in range(160):
        x = 110 + i * 5.4; ph = (i * 0.06 * rate - lt * rate) % 6.28
        y = 620 - (120 * math.exp(-((ph - 3) * 4) ** 2)) + 50 * math.exp(-((ph - 3.4) * 6) ** 2)
        pts.append((x, y))
    _cpath(img, pts, RED, 5)
    ctext(img, (540, 470), f"DHADKAN: {int(72 + 70 * clamp(lt / max(1, ts)))} bpm", F(ANTON, 40), RED)
    if lt >= th - 0.3:
        days = ["MON", "TUE", "WED"]; i = min(2, int((lt - th + 0.3) * 1.5))
        for k, dn in enumerate(days):
            rrect(img, (230 + k * 220, 740, 410 + k * 220, 830), 20, GOLD if k <= i else CARD2)
            ctext(img, (320 + k * 220, 785), dn, F(ANTON, 40), PURE if k <= i else MUTED)
    if lt >= ts - 0.3:
        pr = lt >= ts
        rrect(img, (290, 880 + (8 if pr else 0), 790, 1010 + (8 if pr else 0)), 60, RED)
        ctext(img, (540, 945 + (8 if pr else 0)), "SELL ALL", F(ANTON, 70), PURE)
    if lt >= tl - 0.5:
        q = eo(prog(lt, tl - 0.5, 1.0))
        ctext(img, (540, 1120), "₹5,00,000  ->  ₹" + inr(500000 - 420000 * q), F(ANTON, 58), RED)
    if lt >= tl + 0.6:
        _redstamp(img, "-84%", (W / 2, 1240), lt, tl + 0.6, 70, -6)


def sc_irony(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GOLD)
    tn = sp.wt(sc, sc["next_word"]); tr = sp.wt(sc, sc["reach_word"]); tx = sp.wt(sc, sc["out_word"])
    rrect(img, (90, 440, 990, 1080), 30, CARD, outline=LINE, width=3)
    d = ImageDraw.Draw(img); yt = 540
    _dash(d, 130, 950, yt, GREEN); ctext(img, (940, yt - 28), "RAHUL KA TARGET", F(ANTON, 32), GREEN, "rm")
    def y_at(u):
        if u < 0.35: return 800 + 200 * (u / 0.35)
        return 1000 - 460 * ((u - 0.35) / 0.65) ** 0.9 + 12 * math.sin(u * 30)
    xe = 130 + 820 * 0.35
    T = 0.35 + 0.65 * clamp((lt - tn + 0.3) / max(1, tr - tn + 0.6)) if lt >= tn - 0.3 else 0.35
    pts = [(130 + 820 * u, y_at(u)) for u in [i / 100 * T for i in range(101)]]
    _cpath(img, pts, GOLD, 7)
    d.ellipse([xe - 16, 1000 - 16, xe + 16, 1000 + 16], fill=RED); ctext(img, (xe, 1050), "RAHUL EXIT", F(ANTON, 28), RED)
    if T > 0.99:
        d.ellipse([950 - 20, yt - 20, 950 + 20, yt + 20], fill=GREEN)
    if lt >= tr:
        p = eback(prog(lt, tr, 0.4)); glow_text(img, (W / 2, 1160), "WO SAHI THA...", F(ANTON, int(70 * p) + 1), GREEN, GREEN, 8)
    if lt >= tx - 0.1: _redstamp(img, "PAR MARKET SE BAAHAR", (W / 2, 1270), lt, tx - 0.1, 52, -4)


def sc_lessoncard(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GREEN)
    tk = sp.wt(sc, sc["k1_word"]); ts = sp.wt(sc, sc["size_word"]); tg = sp.wt(sc, sc["game_word"])
    if lt >= tk - 0.3:
        p = eback(prog(lt, tk - 0.3, 0.4))
        rrect(img, (110, 450, 970, 570), 30, CARD, outline=GOLD, width=5)
        ctext(img, (540, 510), "Sahi direction  +  galat size  =  LOSS", F(POPB, int(36 * p) + 1), RED)
    if lt >= ts - 0.4:
        q = eo(prog(lt, ts - 0.4, 1.0)); v = 100 - 95 * q
        ctext(img, (540, 650), "EK TRADE ME CAPITAL", F(ANTON, 40), MUTED)
        rrect(img, (140, 700, 940, 760), 30, CARD2)
        rrect(img, (140, 700, 140 + 800 * v / 100, 760), 30, RED if v > 30 else GREEN)
        ctext(img, (540, 830), f"{v:.0f}%", F(ANTON, 80), RED if v > 30 else GREEN)
    if lt >= tg - 0.4:
        q = eback(prog(lt, tg - 0.4, 0.5))
        rrect(img, (180, 960, 900, 1120), 40, GREEN)
        ctext(img, (540, 1040), "GAME ME BANE RAHO", F(ANTON, int(66 * q) + 1), PURE)
        ctext(img, (540, 1200), "Survive first. Profit later.", F(POPB, 36), WHITE)



def inr(v):
    v = int(round(v)); s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return s


def _thought(img, x, y, w, h, txt, col=None, fs=34):
    col = col or WHITE
    d = ImageDraw.Draw(img)
    rrect(img, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), int(h / 2), PURE, outline=LINE, width=3)
    for k, r in enumerate((16, 10, 6)):
        cx, cy = x - w / 4 - k * 26, y + h / 2 + 18 + k * 24
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PURE, outline=LINE, width=2)
    ctext(img, (x, y), txt, F(POPB, fs), (20, 22, 34))


def sc_pnlflip(img, sp, sc, lt):
    tl = sp.wt(sc, sc["loss_word"]); tq = sp.wt(sc, sc["how_word"])
    rrect(img, (W / 2 - 170, 255, W / 2 + 170, 305), 25, (20, 22, 34)); ctext(img, (W / 2, 280), "STORY FILES", F(ANTON, 32), GOLD)
    q = eo(prog(lt, tl - 1.2, 1.6)) if lt >= tl - 1.2 else 0
    v = 50000 - 250000 * q
    pre = lt < 0.5
    col = GREEN if v >= 0 else RED
    sx = (math.sin(lt * 60) * 8) if 0 < q < 1 else 0
    rrect(img, (110, 420, 970, 760), 40, CARD, outline=col, width=8)
    ctext(img, (540, 490), "TODAY'S P&L", F(POPB, 36), MUTED)
    ctext(img, (540 + sx, 640), ("+" if v >= 0 else "-") + "₹" + inr(abs(v)), F(ANTON, 130), col)
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(101):
        u = i / 100; y = 1080 - 220 * math.sin(min(u, 0.35) / 0.35 * math.pi / 2) + 420 * (max(0.0, u - 0.35) / 0.65) ** 1.3
        pts.append((140 + 800 * u, y))
    T = 0.35 + 0.65 * q
    _cpath(img, [p for p in pts if p[0] <= 140 + 800 * T], col, 7)
    if lt >= tq - 0.1:
        p = eback(prog(lt, tq - 0.1, 0.4)); glow_text(img, (W / 2, 1320), "KAISE?", F(ANTON, int(110 * p) + 1), GOLD, GOLD, 10)


def sc_greedmeter(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GOLD)
    tt = sp.wt(sc, sc["tgt_word"]); tth = sp.wt(sc, sc["think_word"]); tg = sp.wt(sc, sc["greed_word"])
    rrect(img, (90, 440, 990, 860), 30, CARD, outline=LINE, width=3); d = ImageDraw.Draw(img)
    _dash(d, 130, 950, 560, GREEN); ctext(img, (940, 535), "TARGET", F(ANTON, 30), GREEN, "rm")
    pts = [(130 + 820 * u, 800 - 250 * u + 15 * math.sin(u * 25)) for u in [i / 80 for i in range(81)]]
    _cpath(img, pts, GREEN, 7)
    if lt >= tt - 0.2: ctext(img, (560, 650), "TARGET HIT!", F(ANTON, 50), GREEN)
    if lt >= tth - 0.2:
        _thought(img, 540, 960, 760, 110, "Thoda aur... ₹1 lakh bana loon?", fs=36)
    cx, cy, R = 540, 1260, 150
    d.pieslice([cx - R, cy - R, cx + R, cy + R], 180, 240, fill=GREEN); d.pieslice([cx - R, cy - R, cx + R, cy + R], 240, 300, fill=GOLD); d.pieslice([cx - R, cy - R, cx + R, cy + R], 300, 360, fill=RED)
    d.pieslice([cx - 90, cy - 90, cx + 90, cy + 90], 180, 360, fill=PAPER)
    a = math.radians(200 + 140 * (eo(prog(lt, tg - 1.0, 1.0)) if lt >= tg - 1.0 else 0.2) + math.sin(lt * 20) * 3 * (lt >= tg))
    d.line([(cx, cy), (cx + 130 * math.cos(a), cy + 130 * math.sin(a))], fill=WHITE, width=8); d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=WHITE)
    if lt >= tg - 0.1: _redstamp(img, "LAALACH", (cx, cy + 50), lt, tg - 0.1, 50, -5)


def sc_hesitate(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    tf = sp.wt(sc, sc["flip_word"]); tb = sp.wt(sc, sc["back_word"]); th = sp.wt(sc, sc["hes_word"])
    q = eo(prog(lt, tf - 0.2, 2.0)) if lt >= tf - 0.2 else 0
    v = 50000 - 30000 * q
    rrect(img, (140, 440, 940, 620), 30, CARD, outline=GOLD, width=5)
    ctext(img, (540, 530), f"P&L +₹{int(v):,}", F(ANTON, 80), GREEN if v > 30000 else GOLD)
    rrect(img, (330, 820, 750, 940), 60, RED); ctext(img, (540, 880), "EXIT", F(ANTON, 70), PURE)
    fy = 720 + 30 * math.sin(lt * 5); d = ImageDraw.Draw(img)
    d.rounded_rectangle([515, fy - 90, 565, fy + 10], 25, fill=(230, 190, 160), outline=(120, 80, 60), width=3)
    if lt >= tb - 0.2: _thought(img, 540, 1060, 700, 100, "Wapas aayega... abhi nahi bechunga", fs=32)
    if lt >= th - 0.1: _redstamp(img, "JHIJHAK", (W / 2, 1250), lt, th - 0.1, 70, -5)


def sc_lossladder(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    lv = sc["lvl_words"]; tw = sp.wt(sc, sc["wait_word"])
    labs = ["₹0", "-₹50,000", "-₹1,00,000", "-₹1,50,000"]
    d = ImageDraw.Draw(img); x0, y0 = 140, 470
    for k in range(4):
        ta = sp.wt(sc, lv[k])
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.35)); x = x0 + k * 190; y = y0 + k * 160
        rrect(img, (x, y, x + 260, y + 110), 16, RED if k else GOLD)
        ctext(img, (x + 130, y + 55), labs[k], F(ANTON, int(40 * q) + 1), PURE)
        if k > 0 and q > 0.9:
            ctext(img, (x + 130, y + 140), "bas thoda aur...", F(POPB, 24), MUTED)
    if lt >= tw - 0.3:
        p = eback(prog(lt, tw - 0.3, 0.4))
        rrect(img, (140, 1180, 940, 1290), 30, CARD2, outline=RED, width=4)
        ctext(img, (540, 1235), "\"Bas thoda aur WAIT\"", F(ANTON, int(56 * p) + 1), RED)


def sc_squareoff(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], RED)
    tc = sp.wt(sc, sc["cut_word"]); tf = sp.wt(sc, sc["final_word"])
    cx, cy, R = 540, 660, 190; d = ImageDraw.Draw(img)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=CARD, outline=WHITE, width=8)
    for k in range(12):
        a = math.radians(k * 30); d.line([(cx + (R - 30) * math.sin(a), cy - (R - 30) * math.cos(a)), (cx + (R - 10) * math.sin(a), cy - (R - 10) * math.cos(a))], fill=WHITE, width=4)
    mins = 10 + 10 * clamp(lt / max(1, tc))
    ah = math.radians(90 + mins * 0.5); am = math.radians(mins * 6)
    d.line([(cx, cy), (cx + 100 * math.sin(ah), cy - 100 * math.cos(ah))], fill=WHITE, width=10)
    d.line([(cx, cy), (cx + 150 * math.sin(am), cy - 150 * math.cos(am))], fill=RED, width=6)
    ctext(img, (cx, cy + R + 50), f"3:{int(mins):02d} PM", F(ANTON, 56), RED if mins >= 19.9 else WHITE)
    if lt >= tc - 0.2:
        p = eback(prog(lt, tc - 0.2, 0.4))
        rrect(img, (120, 970, 960, 1070), 30, RED); ctext(img, (540, 1020), "AUTO SQUARE-OFF", F(ANTON, int(60 * p) + 1), PURE)
    if lt >= tf - 0.3:
        q = eo(prog(lt, tf - 0.3, 0.8))
        ctext(img, (540, 1170), "FINAL: -₹" + inr(200000 * q), F(ANTON, 86), RED)
    ctext(img, (540, 1300), "Kalpanik kahani · intraday auto square-off example", F(POPM, 24), MUTED)


def sc_trailstop(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GREEN)
    tb = sp.wt(sc, sc["book_word"]); tt = sp.wt(sc, sc["trail_word"]); tm = sp.wt(sc, sc["cost_word"])
    rrect(img, (90, 440, 990, 1000), 30, CARD, outline=LINE, width=3); d = ImageDraw.Draw(img)
    def y_at(u): return 920 - 330 * math.sin(min(u, 0.7) / 0.7 * math.pi / 2) + (u > 0.7) * 300 * (u - 0.7) / 0.3 + 12 * math.sin(u * 30)
    T = clamp(lt / max(1.0, tm))
    pts = [(130 + 820 * u, y_at(u)) for u in [i / 100 * T for i in range(101)]]
    _cpath(img, pts, GOLD, 7)
    if lt >= tb - 0.2:
        xb = 130 + 820 * 0.45; d.ellipse([xb - 16, y_at(0.45) - 16, xb + 16, y_at(0.45) + 16], fill=GREEN)
        ctext(img, (xb, y_at(0.45) - 50), "50% BOOK", F(ANTON, 32), GREEN)
    if lt >= tt - 0.3:
        steps = [(0.2, 880), (0.4, 780), (0.55, 700), (0.7, 650)]
        prevx = 130
        for u, y in steps:
            if T < u: break
            x = 130 + 820 * u
            d.line([(prevx, y + 40), (x, y + 40)], fill=RED, width=5); prevx = x
        if T > 0.75:
            x = 130 + 820 * 0.78; d.ellipse([x - 14, 690 - 14, x + 14, 690 + 14], fill=RED); ctext(img, (x + 20, 740), "TRAIL SL EXIT: profit bacha", F(POPB, 26), GREEN, "lm")
        ctext(img, (150, 970), "TRAILING STOP-LOSS", F(ANTON, 30), RED, "lm")
    if lt >= tm - 0.3:
        p = eback(prog(lt, tm - 0.3, 0.4))
        rrect(img, (120, 1080, 960, 1220), 30, RED)
        ctext(img, (540, 1150), "Profit ko loss banne mat do", F(ANTON, int(54 * p) + 1), PURE)



def sc_resign(img, sp, sc, lt):
    tr = sp.wt(sc, sc["res_word"]); td = sp.wt(sc, sc["dream_word"]); tq = sp.wt(sc, sc["q_word"])
    rrect(img, (W / 2 - 170, 255, W / 2 + 170, 305), 25, (20, 22, 34)); ctext(img, (W / 2, 280), "STORY FILES", F(ANTON, 32), GOLD)
    p = eback(prog(lt, 0.1, 0.5)); y0 = 380 + (1 - p) * 300
    rrect(img, (200, y0, 880, y0 + 520), 14, PAPER, outline=LINE, width=4)
    ctext(img, (540, y0 + 60), "RESIGNATION LETTER", F(ANTON, 44), (20, 22, 34))
    d = ImageDraw.Draw(img)
    for k in range(6): d.line([(260, y0 + 140 + k * 50), (820 - (k % 3) * 80, y0 + 140 + k * 50)], fill=(180, 180, 190), width=6)
    if lt >= tr - 0.1: _redstamp(img, "RESIGNED", (560, y0 + 430), lt, tr - 0.1, 70, -8)
    if lt >= td - 0.2:
        q = eback(prog(lt, td - 0.2, 0.4))
        rrect(img, (160, 960, 920, 1060), 40, GOLD); ctext(img, (540, 1010), "SAPNA: FULL-TIME TRADER", F(ANTON, int(50 * q) + 1), PURE)
    if lt >= tq - 0.3:
        p2 = eback(prog(lt, tq - 0.3, 0.4)); glow_text(img, (W / 2, 1200), "3 MAHINE BAAD?", F(ANTON, int(90 * p2) + 1), RED, RED, 10)


def sc_burnrate(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GOLD)
    ts = sp.wt(sc, sc["sav_word"]); te = sp.wt(sc, sc["exp_word"]); tm = sp.wt(sc, sc["must_word"])
    tx, ty0, ty1 = 330, 470, 1060
    rrect(img, (tx - 130, ty0, tx + 130, ty1), 40, CARD, outline=WHITE, width=6)
    lvl = 1.0
    if lt >= te: lvl = 1 - 0.4 * eo(prog(lt, te, 3.0))
    if lt >= ts - 0.2:
        rrect(img, (tx - 112, ty1 - 18 - (ty1 - ty0 - 36) * lvl, tx + 112, ty1 - 18), 30, GREEN)
        ctext(img, (tx, ty0 - 40 + 0), "SAVINGS", F(ANTON, 40), WHITE)
        ctext(img, (tx, (ty0 + ty1) / 2 + 100), "₹" + inr(600000 * lvl), F(ANTON, 50), PURE)
    if lt >= te - 0.3:
        d = ImageDraw.Draw(img)
        for k in range(6):
            yy = ty1 + 20 + ((lt * 200 + k * 50) % 220)
            if yy < 1300: d.ellipse([tx - 10, yy - 14, tx + 10, yy + 14], fill=GREEN)
        rrect(img, (540, 640, 960, 840), 30, CARD, outline=RED, width=5)
        ctext(img, (750, 700), "GHAR KA KHARCH", F(ANTON, 36), MUTED); ctext(img, (750, 780), "-₹40,000/mahina", F(ANTON, 46), RED)
    if lt >= tm - 0.3:
        p = eback(prog(lt, tm - 0.3, 0.4))
        rrect(img, (540, 900, 960, 1080), 30, RED)
        ctext(img, (750, 960), "HAR MAHINE", F(ANTON, int(40 * p) + 1), PURE); ctext(img, (750, 1030), "KAMANA ZAROORI", F(ANTON, int(44 * p) + 1), PURE)


def sc_monthcard(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], sc.get("col") and {"R": RED, "G": GREEN, "Y": GOLD}[sc["col"]] or RED)
    kind = sc["kind"]; d = ImageDraw.Draw(img)
    rrect(img, (90, 440, 990, 1000), 30, CARD, outline=LINE, width=3)
    t1 = sp.wt(sc, sc["k1"]); t2 = sp.wt(sc, sc["k2"])
    if kind == "pressure":
        n = min(15, int(clamp((lt - t1 + 0.3) / 3.0) * 15)) if lt >= t1 - 0.3 else 0
        cx, cy, R = 330, 760, 170
        d.pieslice([cx - R, cy - R, cx + R, cy + R], 180, 240, fill=GREEN); d.pieslice([cx - R, cy - R, cx + R, cy + R], 240, 300, fill=GOLD); d.pieslice([cx - R, cy - R, cx + R, cy + R], 300, 360, fill=RED)
        d.pieslice([cx - 100, cy - 100, cx + 100, cy + 100], 180, 360, fill=CARD)
        a = math.radians(190 + 150 * clamp(lt / max(1, t2)) + math.sin(lt * 25) * 3)
        d.line([(cx, cy), (cx + 150 * math.cos(a), cy + 150 * math.sin(a))], fill=WHITE, width=8)
        ctext(img, (cx, cy + 70), "PRESSURE", F(ANTON, 40), RED)
        ctext(img, (760, 620), "TRADES", F(ANTON, 40), MUTED); ctext(img, (760, 750), str(n), F(ANTON, 130), GOLD)
        if lt >= t2 - 0.2:
            ctext(img, (760, 880), "Setup? nahi...", F(POPB, 32), RED); ctext(img, (760, 930), "bas trade!", F(POPB, 32), RED)
    elif kind == "equity":
        T = clamp(lt / max(1, t2 + 0.5))
        pts = []
        for i in range(101):
            u = i / 100 * T; y = 560 + 300 * u + 40 * math.sin(u * 25) - (60 if 0.5 < u < 0.55 else 0)
            pts.append((130 + 820 * u, y))
        _cpath(img, pts, RED, 7)
        if lt >= t1 - 0.2:
            for k, u in enumerate((0.3, 0.52, 0.75)):
                if T > u: ctext(img, (130 + 820 * u, 560 + 300 * u - 70), "REVENGE", F(ANTON, 26), RED)
        if lt >= t2 - 0.3:
            p = eback(prog(lt, t2 - 0.3, 0.4)); ctext(img, (540, 1100), "CAPITAL -25%", F(ANTON, int(90 * p) + 1), RED)
    elif kind == "capital":
        q = eo(prog(lt, t1 - 0.5, 1.2)) if lt >= t1 - 0.5 else 0
        ctext(img, (540, 520), "ACCOUNT", F(ANTON, 40), MUTED)
        ctext(img, (540, 640), "₹" + inr(600000 - 250000 * q), F(ANTON, 110), RED if q > 0.5 else WHITE)
        cx, cy = 300, 860
        d.ellipse([cx - 60, cy - 60, cx + 60, cy + 60], fill=GOLD); d.ellipse([cx - 30, cy - 75, cx + 80, cy + 35], fill=CARD)
        ctext(img, (cx + 10, cy + 100), "Neend gaayab", F(POPB, 28), MUTED)
        if lt >= t2 - 0.3:
            rrect(img, (520, 780, 940, 960), 16, (30, 34, 48)); rrect(img, (540, 800, 920, 840), 10, PURE)
            ctext(img, (560, 820), "Naukri search...", F(POPB, 24), (20, 22, 34), "lm")
            for k in range(3): rrect(img, (540, 860 + k * 30, 900 - k * 60, 878 + k * 30), 6, MUTED)
    ctext(img, (540, 1300), "Kalpanik kahani · illustrative", F(POPM, 24), MUTED)


def sc_twist(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GREEN)
    tj = sp.wt(sc, sc["job_word"]); tr = sp.wt(sc, sc["rules_word"]); ts = sp.wt(sc, sc["calm_word"])
    d = ImageDraw.Draw(img)
    if lt >= tj - 0.3:
        q = eback(prog(lt, tj - 0.3, 0.5))
        bx, by = 300, 980
        rrect(img, (bx - 140, by - 480 * q, bx + 140, by), 10, (60, 70, 100))
        for r in range(8):
            for c in range(3):
                y = by - 60 - r * 55
                if y > by - 480 * q + 20: rrect(img, (bx - 110 + c * 80, y - 30, bx - 60 + c * 80, y), 4, GOLD if (r + c + int(lt * 2)) % 4 else PAPER)
        ctext(img, (bx, by + 50), "NAUKRI", F(ANTON, 40), WHITE)
    if lt >= tr - 0.3:
        items = ["Max 1-2% risk", "Max 2 trades", "Journal roz"]
        for k, it in enumerate(items):
            p = eback(prog(lt, tr - 0.3 + k * 0.3, 0.35)); y = 560 + k * 130
            rrect(img, (540, y, 980, y + 100), 24, CARD, outline=GREEN, width=4, alpha=int(255 * min(1, p)))
            ctext(img, (760, y + 50), it, F(POPB, int(34 * p) + 1), GREEN)
    if lt >= ts - 0.3:
        p = eback(prog(lt, ts - 0.3, 0.4))
        rrect(img, (120, 1100, 960, 1220), 34, GREEN); ctext(img, (540, 1160), "Salary = shaant dimaag", F(ANTON, int(56 * p) + 1), PURE)


def sc_checklist2(img, sp, sc, lt):
    _chapter(img, lt, sc["ch"], sc["title"], GREEN)
    ks = sc["req_words"]; tn = sp.wt(sc, sc["no_word"])
    reqs = sc["reqs"]
    for k, (big, small) in enumerate(reqs):
        ta = sp.wt(sc, ks[k])
        if lt < ta - 0.3: continue
        p = eback(prog(lt, ta - 0.3, 0.45)); y = 470 + k * 290
        rrect(img, (110, y, 970, y + 250), 34, CARD, outline=GOLD, width=6)
        ctext(img, (540, y + 100), big, F(ANTON, int(70 * p) + 1), GOLD)
        ctext(img, (540, y + 180), small, F(POPB, 32), WHITE)
    if lt >= tn - 0.1: _redstamp(img, "ISKE BINA NAUKRI MAT CHHODO", (W / 2, 1150), lt, tn - 0.1, 46, -4)




# ---------------------------------------------------------------- FOMC DESK (broadcast style)
NAVY = (18, 30, 74)


def _seghead(img, lt, num, title):
    p = eo(prog(lt, 0.35, 0.4))
    rrect(img, (90, 250, 200, 306), 12, GOLD); ctext(img, (145, 278), f"{num:02d}", F(ANTON, 40), PURE)
    if p > 0.03:
        rrect(img, (212, 250, 212 + max(30, 640 * p), 306), 12, NAVY)
        if p > 0.7: ctext(img, (234, 278), title, F(ANTON, 34), PURE, "lm")


def _ticker(img, sp, t):
    items = sp.s.get("ticker")
    if not items: return
    y0, y1 = 1494, 1538
    rrect(img, (90, y0, 930, y1), 10, NAVY)
    txt = "     |     ".join(items) + "     |     "
    f = F(POPB, 23); lay = Image.new("RGBA", (930 - 222, y1 - y0), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    tw = text_w(d, txt, f)[0]; off = (t * 120) % tw
    for k in range(3): d.text((-off + k * tw, (y1 - y0) / 2), txt, font=f, fill=(255, 255, 255, 255), anchor="lm")
    img.alpha_composite(lay, (222, y0))
    rrect(img, (90, y0, 214, y1), 10, RED); ctext(img, (152, (y0 + y1) / 2), "FOMC", F(ANTON, 28), PURE)


def _bumper(img, x0, seg):
    x0 = int(x0); d = ImageDraw.Draw(img)
    d.rectangle([x0, 0, x0 + W, H], fill=NAVY)
    d.rectangle([x0 - 16, 0, x0, H], fill=GOLD); d.rectangle([x0 + W, 0, x0 + W + 16, H], fill=GOLD)
    for k in range(9): d.line([(x0 + 90 + k * 120, 1600), (x0 + 150 + k * 120, 1540)], fill=(40, 56, 110), width=6)
    if seg:
        ctext(img, (x0 + W / 2, 860), f"{seg[0]:02d}", F(ANTON, 190), GOLD)
        ctext(img, (x0 + W / 2, 1040), seg[1], F(ANTON, 72), PURE)
    ctext(img, (x0 + W / 2, 1150), "TheSDTrader · FOMC DESK", F(POPB, 30), GOLD)


def _tri(d, cx, cy, s, up, col):
    if up: d.polygon([(cx - s, cy + s * 0.7), (cx + s, cy + s * 0.7), (cx, cy - s * 0.8)], fill=col)
    else: d.polygon([(cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7), (cx, cy + s * 0.8)], fill=col)


def _clock(img, cx, cy, r, mins, col):
    d = ImageDraw.Draw(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CARD, outline=col, width=9)
    for k in range(12):
        a = math.radians(k * 30 - 90)
        d.line([(cx + (r - 26) * math.cos(a), cy + (r - 26) * math.sin(a)), (cx + (r - 12) * math.cos(a), cy + (r - 12) * math.sin(a))], fill=NAVY, width=5)
    hh, mm = divmod(mins, 60)
    am = math.radians(mm * 6 - 90); ah = math.radians((hh % 12) * 30 + mm * 0.5 - 90)
    d.line([(cx, cy), (cx + r * 0.74 * math.cos(am), cy + r * 0.74 * math.sin(am))], fill=NAVY, width=7)
    d.line([(cx, cy), (cx + r * 0.5 * math.cos(ah), cy + r * 0.5 * math.sin(ah))], fill=col, width=12)
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=col)


def sc_fwhook(img, sp, sc, lt):
    tn = sp.wt(sc, sc["night_word"]); tf = sp.wt(sc, sc["nifty_word"]); tq = sp.wt(sc, sc["q_word"])
    rrect(img, (W / 2 - 200, 255, W / 2 + 200, 305), 25, NAVY); ctext(img, (W / 2 + 14, 280), "FOMC DESK · 9 DEC 2026", F(ANTON, 32), GOLD)
    d = ImageDraw.Draw(img)
    if int(lt * 2.5) % 2 == 0: d.ellipse([W / 2 - 184, 271, W / 2 - 166, 289], fill=RED)
    e = eo(prog(lt, 0.1, 1.4))
    for k, (cx, lab, sub, m0, col) in enumerate([(290, "WASHINGTON", "2:00 PM ET · 9 DEC", 13 * 60 + 30, GOLD), (790, "MUMBAI", "12:30 AM IST · 10 DEC", 0, RED)]):
        p = eback(prog(lt, 0.05 + k * 0.2, 0.5))
        if p <= 0: continue
        _clock(img, cx, 580, max(20, int(150 * min(1.2, p))), int(m0 + 30 * e), col)
        ctext(img, (cx, 780), lab, F(ANTON, 46), NAVY); ctext(img, (cx, 830), sub, F(POPB, 26), MUTED)
    if lt >= tn - 0.3:
        u = clamp((lt - tn + 0.3) / 1.0)
        pts = [(450 + 180 * v, 580 - 120 * math.sin(math.pi * v)) for v in [i / 30 for i in range(31)]]
        for i in range(0, 30, 2): d.line([pts[i], pts[i + 1]], fill=GOLD, width=6)
        bx, by = pts[int(u * 30)]; d.ellipse([bx - 14, by - 14, bx + 14, by + 14], fill=RED)
    if lt >= tf - 0.2:
        p = eback(prog(lt, tf - 0.2, 0.45)); y0 = 900 + (1 - min(1, p)) * 200
        rrect(img, (130, y0, 950, y0 + 230), 30, CARD, outline=RED, width=7)
        ctext(img, (180, y0 + 80), "NIFTY 50", F(ANTON, 56), NAVY, "lm"); ctext(img, (180, y0 + 160), "10 Dec 2026 close", F(POPB, 28), MUTED, "lm")
        _tri(ImageDraw.Draw(img), 545, y0 + 115, 36, False, RED)
        ctext(img, (910, y0 + 115), "-0.94%", F(ANTON, 96), RED, "rm")
    if lt >= tq - 0.3:
        p = eback(prog(lt, tq - 0.3, 0.45)); glow_text(img, (W / 2, 1270), "FOMC KYA HAI?", F(ANTON, int(104 * p) + 1), NAVY, GOLD, 10)


def sc_whatfomc(img, sp, sc, lt):
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    p = eback(prog(lt, 0.1, 0.5))
    if p > 0:
        cx, by = 290, 760; s = min(1, p)
        d.polygon([(cx - 190 * s, by - 290 * s), (cx + 190 * s, by - 290 * s), (cx, by - 380 * s)], fill=NAVY)
        d.rectangle([cx - 200 * s, by - 290 * s, cx + 200 * s, by - 262 * s], fill=GOLD)
        for k in range(5): d.rectangle([cx - 170 * s + k * 76 * s, by - 250 * s, cx - 140 * s + k * 76 * s, by - 30 * s], fill=CARD2, outline=NAVY, width=3)
        d.rectangle([cx - 210 * s, by - 30 * s, cx + 210 * s, by], fill=NAVY)
        ctext(img, (cx, by + 40), "US FEDERAL RESERVE", F(ANTON, 36), NAVY)
    tf = sp.wt(sc, sc["fed_word"])
    if lt >= tf - 0.2:
        q = eback(prog(lt, tf - 0.2, 0.45))
        rrect(img, (540, 420, 980, 760), 30, CARD, outline=GOLD, width=6, alpha=int(255 * min(1, q)))
        ctext(img, (760, 500), "FOMC", F(ANTON, int(96 * q) + 1), GOLD)
        ctext(img, (760, 590), "Federal Open Market", F(POPB, 28), NAVY); ctext(img, (760, 630), "Committee", F(POPB, 28), NAVY)
        ctext(img, (760, 700), "= rate tay karne wali team", F(POPB, 24), MUTED)
    t8 = sp.wt(sc, sc["eight_word"])
    if lt >= t8 - 0.3:
        ctext(img, (540, 890), "SAAL MEIN 8 MEETINGS", F(ANTON, 44), NAVY)
        for k in range(8):
            q = eback(prog(lt, t8 - 0.3 + k * 0.09, 0.3))
            if q <= 0: continue
            x = 170 + k * 106; r = 36 * min(1.2, q)
            d.ellipse([x - r, 990 - r, x + r, 990 + r], fill=GOLD if k < 7 else RED)
            ctext(img, (x, 990), str(k + 1), F(ANTON, 34), PURE)
    opts = [("UP", RED, sc["up_word"], 1), ("HOLD", GOLD, sc["hold_word"], 0), ("DOWN", GREEN, sc["down_word"], -1)]
    order = sorted(opts, key=lambda o: sp.wt(sc, o[2]))
    for k, (lab, col, wk, dirn) in enumerate([opts[0], opts[2], opts[1]]):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.2: continue
        q = eback(prog(lt, ta - 0.2, 0.35)); x = 230 + k * 310; y = 1170
        live = ta - 0.1 <= lt < ta + 0.6
        s = (1.12 if live else 1.0) * min(1, q)
        rrect(img, (x - 130 * s, y - 70 * s, x + 130 * s, y + 70 * s), 30, col if live else CARD, outline=col, width=6)
        tc = PURE if live else col
        if dirn: _tri(ImageDraw.Draw(img), x - 70 * s, y, 26 * s, dirn > 0, tc)
        else: d.rectangle([x - 96 * s, y - 8 * s, x - 44 * s, y + 8 * s], fill=tc)
        ctext(img, (x + 30 * s, y), lab, F(ANTON, int(52 * s) + 1), tc)


def sc_ratelift(img, sp, sc, lt):
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    th = sp.wt(sc, sc["hike_word"]); tr = sp.wt(sc, sc["range_word"]); tv = sp.wt(sc, sc["vote_word"]); t2 = sp.wt(sc, sc["second_word"])
    steps = [("3.50-3.75%", "DEC 2025", 0.15), ("3.75-4.00%", "HIKE 1 · 2026", 0.5), ("4.00-4.25%", "HIKE 2 · 9 DEC", th - 0.2)]
    top = -1
    for k, (r_, lab, ta) in enumerate(steps):
        if lt < ta: continue
        q = eback(prog(lt, ta, 0.4)); top = k
        x0 = 120 + k * 285; x1 = x0 + 270; yt = 900 - k * 110
        h = (1060 - yt) * min(1, q)
        rrect(img, (x0, 1060 - h, x1, 1060), 14, RED if k == 2 else CARD2, outline=NAVY, width=3)
        if q > 0.6:
            ctext(img, ((x0 + x1) / 2, yt + 34), r_, F(ANTON, 40), PURE if k == 2 else NAVY)
            ctext(img, ((x0 + x1) / 2, yt - 24), lab, F(POPB, 24), RED if k == 2 else MUTED)
    if top >= 0:
        x = 120 + top * 285 + 135; y = 900 - top * 110 - 72 - abs(math.sin(lt * 5)) * 14
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=GOLD)
    if lt >= tr - 0.25:
        q = eback(prog(lt, tr - 0.25, 0.45))
        ctext(img, (540, 380), "NEW FED FUNDS RANGE", F(POPB, 30), MUTED)
        glow_text(img, (540, 470), "4.00% - 4.25%", F(ANTON, int(100 * q) + 1), NAVY, GOLD, 8)
        ctext(img, (540, 560), "+0.25% (25 basis points)", F(POPB, 30), RED)
    if lt >= tv - 0.2:
        for k in range(12):
            q = prog(lt, tv - 0.2 + k * 0.07, 0.15); x = 188 + k * 64
            d.ellipse([x - 24, 1130 - 24, x + 24, 1130 + 24], fill=GREEN if q > 0.5 else CARD2, outline=NAVY, width=2)
        ctext(img, (540, 1200), "VOTE 12-0 · SAB SEHMAT", F(ANTON, 40), GREEN)
    if lt >= t2 - 0.1: _redstamp(img, "2026 KA 2ND HIKE", (W / 2, 1300), lt, t2 - 0.1, 44, -4)


def sc_dotplot(img, sp, sc, lt):
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    tp = sp.wt(sc, sc["plot_word"]); tn = sp.wt(sc, sc["n_word"])
    X0, X1, Y0, Y1 = 150, 950, 360, 1130
    def yy(r): return Y1 - 30 - (r - 3.75) / 1.25 * (Y1 - Y0 - 60)
    rrect(img, (X0, Y0, X1, Y1), 24, CARD, outline=LINE, width=3)
    for k in range(6):
        r = 3.75 + k * 0.25; y = yy(r)
        _dash(d, X0 + 110, X1 - 20, y, LINE, 2, 14); ctext(img, (X0 + 20, y), f"{r:.2f}%", F(POPB, 22), MUTED, "lm")
    for x, lab in ((420, "2026 END"), (730, "2027 END")): ctext(img, (x, Y1 + 34), lab, F(ANTON, 34), NAVY)
    if lt >= tp - 0.3:
        for k in range(18):
            q = prog(lt, tp - 0.3 + k * 0.04, 0.2)
            if q <= 0: continue
            c, r = divmod(k, 2); x = 420 - 4 * 34 + (k // 2) * 34 - 136 + 136; x = 420 - 8 * 17 + (k % 9) * 34; y = yy(4.125) - (k // 9) * 0 
            x = 420 - 4 * 30 + (k % 9) * 30; y = yy(4.125) + (12 if k >= 9 else -12)
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=NAVY)
        ctext(img, (420, yy(4.125) - 52), "18 / 18 @ 4.125%", F(POPB, 22), NAVY)
    if lt >= tn - 0.4:
        for k in range(17):
            q = eo(prog(lt, tn - 0.4 + k * 0.06, 0.5))
            if q <= 0: continue
            tgt = 4.875 if k < 8 else 4.625
            row = k if k < 8 else k - 8; n = 8 if k < 8 else 9
            x = 730 - (n - 1) * 15 + row * 30; y = yy(4.125) + (yy(tgt) - yy(4.125)) * q
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=RED if k < 8 else GOLD)
        if lt >= tn + 0.8:
            ctext(img, (730, yy(4.875) - 34), "8: teen hikes", F(POPB, 22), RED)
            ctext(img, (730, yy(4.625) + 36), "9: do hikes", F(POPB, 22), GOLD)
        if lt >= tn + 1.4:
            p = eback(prog(lt, tn + 1.4, 0.4))
            rrect(img, (130, 1190, 950, 1320), 30, RED)
            ctext(img, (540, 1238), "17 / 18 OFFICIALS", F(ANTON, int(52 * p) + 1), PURE)
            ctext(img, (540, 1290), "2027 mein kam se kam 2 aur hikes · median 4.6%", F(POPB, 26), PURE)
    ctext(img, (540, 1350), "Source: Fed projections (SEP), 9 Dec 2026", F(POPM, 22), MUTED)


def sc_dalal(img, sp, sc, lt):
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    rrect(img, (110, 340, 970, 1220), 30, NAVY)
    ctext(img, (540, 400), "10 DEC 2026 · MARKET CLOSE", F(ANTON, 38), GOLD)
    rows = [("SENSEX", "83,839.77", "-673 pts", "-0.80%", 0.80, sc["sx_word"]), ("NIFTY 50", "25,719.45", "", "-0.94%", 0.94, sc["nf_word"]), ("NIFTY IT", "sector index", "", "-1.9%", 1.9, sc["it_word"])]
    for k, (nm, val, pts, pc, mag, wk) in enumerate(rows):
        ta = sp.wt(sc, wk)
        if lt < ta - 0.3: continue
        q = eo(prog(lt, ta - 0.3, 0.45)); y = 470 + k * 245; xo = (1 - q) * 500
        rrect(img, (140 + xo, y, 940 + xo, y + 215), 22, (30, 44, 98))
        ctext(img, (175 + xo, y + 58), nm, F(ANTON, 50), PURE, "lm"); ctext(img, (175 + xo, y + 112), val, F(POPB, 30), (200, 206, 230), "lm")
        ctext(img, (905 + xo, y + 70), pc, F(ANTON, 72), (255, 110, 110), "rm")
        if pts: ctext(img, (905 + xo, y + 125), pts, F(POPB, 28), (255, 150, 150), "rm")
        bl = 720 * mag / 2.0 * eo(prog(lt, ta, 0.8))
        rrect(img, (175 + xo, y + 160, 175 + xo + max(10, bl), y + 188), 12, (255, 90, 90))
    ctext(img, (540, 1270), "Source: Reuters, 5paisa · 10 Dec 2026 close", F(POPM, 22), MUTED)


def sc_pipes(img, sp, sc, lt):
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    tu = sp.wt(sc, sc["usd_word"]); ti = sp.wt(sc, sc["inr_word"]); tf = sp.wt(sc, sc["fpi_word"])
    flow = eo(prog(lt, tf, 2.5)) if lt >= tf else 0
    for k, (cx, lab, sym, col, lv) in enumerate([(250, "INDIA", "₹", GOLD, 0.7 - 0.2 * flow), (830, "USA", "$", NAVY, 0.45 + 0.2 * flow)]):
        p = eback(prog(lt, 0.1 + k * 0.15, 0.45))
        if p <= 0: continue
        x0, x1, y0, y1 = cx - 150, cx + 150, 560, 1000
        rrect(img, (x0, y0, x1, y1), 36, CARD, outline=NAVY, width=6)
        rrect(img, (x0 + 14, y1 - 14 - (y1 - y0 - 28) * lv, x1 - 14, y1 - 14), 26, col)
        ctext(img, (cx, (y0 + y1) / 2 + 60), sym, F(ANTON, 130), PURE)
        ctext(img, (cx, y1 + 50), lab, F(ANTON, 48), NAVY)
    d.rounded_rectangle([400, 690, 680, 730], 20, fill=CARD2, outline=NAVY, width=3)
    if flow > 0:
        for k in range(7):
            u = ((lt - tf) * 0.9 + k / 7) % 1; x = 410 + 260 * u
            d.ellipse([x - 14, 696, x + 14, 724], fill=GOLD)
        p = eback(prog(lt, tf, 0.4))
        rrect(img, (230, 1110, 850, 1200), 45, RED); ctext(img, (540, 1155), "FPI OUTFLOW KA DAR", F(ANTON, int(50 * p) + 1), PURE)
    for ta, x, lab, up, col in ((tu, 830, "DOLLAR MAZBOOT", True, GREEN), (ti, 250, "RUPEE KAMZOR", False, RED)):
        if lt < ta - 0.2: continue
        p = eback(prog(lt, ta - 0.2, 0.4))
        rrect(img, (x - 190, 380, x + 190, 480), 26, col, alpha=int(255 * min(1, p)))
        _tri(ImageDraw.Draw(img), x - 140, 430, 22, up, PURE)
        ctext(img, (x + 20, 430), lab, F(ANTON, int(40 * p) + 1), PURE)
    ctext(img, (540, 1270), "Simple explainer · har baar aisa ho, zaroori nahi", F(POPM, 24), MUTED)


def sc_nextdate(img, sp, sc, lt):
    import datetime
    _seghead(img, lt, sc["seg"][0], sc["seg"][1]); d = ImageDraw.Draw(img)
    tdt = sp.wt(sc, sc["date_word"]); ti = sp.wt(sc, sc["ist_word"]); ts = sp.wt(sc, sc["size_word"]); tg = sp.wt(sc, sc["guide_word"])
    p = eback(prog(lt, 0.1, 0.45))
    if p > 0:
        x0, y0 = 110, 350
        rrect(img, (x0, y0, x0 + 430, y0 + 470), 26, CARD, outline=NAVY, width=4)
        rrect(img, (x0, y0, x0 + 430, y0 + 80), 26, RED); d.rectangle([x0, y0 + 50, x0 + 430, y0 + 80], fill=RED)
        ctext(img, (x0 + 215, y0 + 42), "JANUARY 2027", F(ANTON, 40), PURE)
        off = datetime.date(2027, 1, 1).weekday()  # Mon=0
        for i, dn in enumerate("MTWTFSS"): ctext(img, (x0 + 40 + i * 58, y0 + 112), dn, F(POPB, 22), MUTED)
        for day in range(1, 32):
            cell = off + day - 1; r, c = divmod(cell, 7); cx = x0 + 40 + c * 58; cy = y0 + 160 + r * 58
            hit = day in (26, 27) and lt >= tdt - 0.2
            if hit:
                q = eback(prog(lt, tdt - 0.2 + (day - 26) * 0.15, 0.35)); rr = 26 * min(1.15, q)
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=GOLD)
            ctext(img, (cx, cy), str(day), F(POPB, 24), PURE if hit else NAVY)
    if lt >= ti - 0.3:
        q = eback(prog(lt, ti - 0.3, 0.45)); x0 = 570
        rrect(img, (x0, 350, 970, 820), 26, NAVY, alpha=int(255 * min(1, q)))
        _clock(img, x0 + 200, 480, 80, 30, GOLD)
        ctext(img, (x0 + 200, 610), "FED DECISION", F(ANTON, 40), GOLD)
        ctext(img, (x0 + 200, 662), "27 JAN · 2:00 PM ET", F(POPB, 26), PURE)
        ctext(img, (x0 + 200, 718), "= 28 JAN", F(ANTON, 40), PURE)
        ctext(img, (x0 + 200, 772), "12:30 AM IST", F(ANTON, 46), GOLD)
    if lt >= ts - 0.3:
        q = eback(prog(lt, ts - 0.3, 0.4))
        rrect(img, (110, 870, 970, 1000), 30, CARD, outline=GREEN, width=6)
        d.line([(160, 935), (185, 962), (230, 905)], fill=GREEN, width=12)
        ctext(img, (270, 935), "FOMC DIN: POSITION SIZE CHHOTA", F(ANTON, int(44 * q) + 1), GREEN, "lm")
    if lt >= tg - 0.4:
        q = eback(prog(lt, tg - 0.4, 0.45))
        rrect(img, (110, 1030, 970, 1170), 30, GOLD)
        ctext(img, (540, 1080), "RATE SE ZYADA", F(ANTON, int(44 * q) + 1), PURE)
        ctext(img, (540, 1135), "AAGE KA ISHARA DEKHO", F(ANTON, int(50 * q) + 1), PURE)
    ctext(img, (540, 1250), "Source: federalreserve.gov · FOMC 2027 calendar", F(POPM, 22), MUTED)


SCENES = dict(fwhook=sc_fwhook, whatfomc=sc_whatfomc, ratelift=sc_ratelift, dotplot=sc_dotplot, dalal=sc_dalal, pipes=sc_pipes, nextdate=sc_nextdate, resign=sc_resign, burnrate=sc_burnrate, monthcard=sc_monthcard, twist=sc_twist, checklist2=sc_checklist2, pnlflip=sc_pnlflip, greedmeter=sc_greedmeter, hesitate=sc_hesitate, lossladder=sc_lossladder, squareoff=sc_squareoff, trailstop=sc_trailstop, storyhook=sc_storyhook, charintro=sc_charintro, allin=sc_allin, gapdown=sc_gapdown, panicsell=sc_panicsell, irony=sc_irony, lessoncard=sc_lessoncard, copyhook=sc_copyhook, blindspots=sc_blindspots, ownplan=sc_ownplan, vsscale=sc_vsscale, combolock=sc_combolock, matrix2x2=sc_matrix2x2, angrymeter=sc_angrymeter, marketwall=sc_marketwall, doubledown=sc_doubledown, cooloff=sc_cooloff, tenk=sc_tenk, lotmath=sc_lotmath, capitalpie=sc_capitalpie, learnfees=sc_learnfees, weekzero=sc_weekzero, setupfilter=sc_setupfilter, sideways=sc_sideways, fishwait=sc_fishwait, tradecounter=sc_tradecounter, triggers=sc_triggers, chargemeter=sc_chargemeter, fatigue=sc_fatigue, rulecard=sc_rulecard, jackpot=sc_jackpot, habitloop=sc_habitloop, drawdown=sc_drawdown, processvs=sc_processvs, slhit=sc_slhit, stopcluster=sc_stopcluster, noiseband=sc_noiseband, lateentry=sc_lateentry, atrcalc=sc_atrcalc, sellhold=sc_sellhold, disposition=sc_disposition, painscale=sc_painscale, winrate=sc_winrate, planchart=sc_planchart, nineoften=sc_nineoften, lossbars=sc_lossbars, thetamelt=sc_thetamelt, lottery=sc_lottery, chargeleak=sc_chargeleak, tipphone=sc_tipphone, orderfile=sc_orderfile, pumpdump=sc_pumpdump, reachstats=sc_reachstats, chatleak=sc_chatleak, sebiaction=sc_sebiaction, toolhook=sc_toolhook, toolstack=sc_toolstack, toolcta=sc_toolcta, handshake=sc_handshake, target500=sc_target500, tariffgate=sc_tariffgate, sectorgrid=sc_sectorgrid, farmshield=sc_farmshield, cartflow=sc_cartflow, ipoticket=sc_ipoticket, ipodetails=sc_ipodetails, moneysplit=sc_moneysplit, valdrop=sc_valdrop, profitbars=sc_profitbars, risks=sc_risks, subsmeter=sc_subsmeter, fromto=sc_fromto, journey=sc_journey, jobs=sc_jobs, stairs=sc_stairs, replace=sc_replace, spotlight=sc_spotlight, casefile=sc_casefile, bullrun=sc_bullrun, fakebr=sc_fakebr, newspaper=sc_newspaper, bubble=sc_bubble, dossier=sc_dossier, fedhike=sc_fedhike, fedclock=sc_fedclock, probmeter=sc_probmeter, realgame=sc_realgame, twoscen=sc_twoscen, ratevsgold=sc_ratevsgold, dualladder=sc_dualladder, wallbounce=sc_wallbounce, flip=sc_flip, levelopen=sc_levelopen, idxladder=sc_idxladder, ifthen=sc_ifthen, watchout=sc_watchout, goldalert=sc_goldalert, goldfall=sc_goldfall, ltvscale=sc_ltvscale, grid40=sc_grid40, twopath=sc_twopath, rights=sc_rights, ratejump=sc_ratejump, pipeline=sc_pipeline, inflation=sc_inflation, emi=sc_emi, outlook=sc_outlook, btcchart=sc_btcchart, quantum=sc_quantum, dominoes=sc_dominoes, btcladder=sc_btcladder, hook=sc_hook, calendar=sc_calendar, coins=sc_coins, counter=sc_counter, race=sc_race,
              notif=sc_notif, poll=sc_poll, outro=sc_outro, people=sc_people, stats=sc_stats, jar=sc_jar,
              lines=sc_lines, arrows=sc_arrows, formula=sc_formula, chain=sc_chain, gauge=sc_gauge,
              donut=sc_donut, doubling=sc_doubling, toggles=sc_toggles, scale=sc_scale, tiles=sc_tiles,
              versus=sc_versus, meters=sc_meters, recall=sc_recall, loop=sc_loop, steer=sc_steer,
              journal=sc_journal, tally=sc_tally, lock=sc_lock, chat=sc_chat, otp=sc_otp, split=sc_split,
              freeze=sc_freeze, balance=sc_balance, timeline=sc_timeline, verdict=sc_verdict, ytfeed=sc_ytfeed,
              yearday=sc_yearday, bigmath=sc_bigmath, cherry=sc_cherry, receipt=sc_receipt,
              tribute=sc_tribute, growth=sc_growth, giving=sc_giving, candlestorm=sc_candlestorm, meter80=sc_meter80,
              styles3=sc_styles3, screentime=sc_screentime, office=sc_office,
              lvhook=sc_lvhook, ladder=sc_ladder, rules3=sc_rules3)

_SP = None


def frame(t, sp=None):
    sp = sp or _SP
    si, lt = sp.at(t); sc = sp.scenes[si]
    img = background(t, tuple(sc.get("accent", (40, 60, 160))))
    # transition: punch-in + flash for the first 0.25 s of a scene
    content = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENES[sc["type"]](content, sp, sc, lt)
    tp = prog(lt, 0, 0.28)
    if sp.s.get("layout") == "broadcast":
        img.alpha_composite(content)
        if si + 1 < len(sp.scenes):
            tn = sp.starts[si + 1] - t
            if tn < 0.22: _bumper(img, W - W * eo(1 - tn / 0.22), sp.scenes[si + 1].get("seg"))
        if si > 0 and lt < 0.55: _bumper(img, -W * eo(lt / 0.55) if lt > 0.12 else 0, sc.get("seg"))
        chrome(img, sp, t, si); captions(img, sp, sc, lt); _ticker(img, sp, t)
        return img.convert("RGB")
    if si > 0 and tp < 1:
        s = 1.12 - 0.12 * eo(tp)
        c2 = content.resize((int(W * s), int(H * s)), Image.BILINEAR)
        content = c2.crop(((c2.width - W) // 2, (c2.height - H) // 2, (c2.width - W) // 2 + W, (c2.height - H) // 2 + H))
    img.alpha_composite(content)
    if si > 0 and tp < 1:
        fl = Image.new("RGBA", (W, H), (255, 255, 255, int(110 * (1 - tp)))); img.alpha_composite(fl)
    chrome(img, sp, t, si)
    captions(img, sp, sc, lt)
    return img.convert("RGB")


def _init(folder):
    global _SP; _SP = Spec(folder)


def _render(i):
    return frame(i / FPS).tobytes()


# ---------------------------------------------------------------- audio
def build_audio(sp, out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    SR = 44100; N = int(sp.total * SR) + SR
    rs = np.random.RandomState(5)
    def tt(L): return np.arange(int(L * SR)) / SR
    def whoosh(L=0.35):
        m = int(L * SR); x = rs.randn(m); y = np.zeros(m); v = 0.0
        a = 0.02 + 0.5 * (np.arange(m) / m) ** 1.5
        for i in range(m): v += a[i] * (x[i] - v); y[i] = v
        return y / (np.abs(y).max() + 1e-9) * np.sin(np.pi * np.arange(m) / m) ** 2 * 0.5
    def boom(L=1.0):
        t = tt(L); f = 75 * np.exp(-t * 3) + 40
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5) + rs.randn(len(t)) * np.exp(-t * 60) * 0.3) * 0.9
    def pop(f=1000, L=0.07): t = tt(L); return np.sin(2 * np.pi * (f + f * 5 * t) * t) * np.exp(-t * 55) * 0.45
    def tick(): t = tt(0.025); return rs.randn(len(t)) * np.exp(-t * 300) * 0.25
    def clink(): t = tt(0.4); return (np.sin(2 * np.pi * 2400 * t) + 0.6 * np.sin(2 * np.pi * 3700 * t)) * np.exp(-t * 14) * 0.25
    def click(): t = tt(0.04); return (rs.randn(len(t)) * 0.5 + np.sin(2 * np.pi * 3000 * t)) * np.exp(-t * 200) * 0.5
    def ding(): t = tt(0.6); return (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-t * 7) * 0.22
    def stamp(): t = tt(0.4); return (np.sin(2 * np.pi * 60 * t) * np.exp(-t * 14) + rs.randn(len(t)) * np.exp(-t * 40) * 0.5) * 0.8
    fx = np.zeros(N)
    def add(sig, t0, g=1.0):
        s = int(t0 * SR); e = min(N, s + len(sig))
        if e > s: fx[s:e] += sig[:e - s] * g
    for i, sc in enumerate(sp.scenes):
        T0 = sp.starts[i]; w = lambda k: T0 + sp.wt(sc, k)
        if i > 0: add(whoosh(), T0 - 0.15, 0.8)
        ty = sc["type"]
        if ty == "hook": add(boom(), w(3) - 0.02, 1.0); add(stamp(), w(14), 1.0)
        if ty == "calendar":
            for day in range(1, 32): add(tick(), T0 + 0.15 + day * 0.025, 0.7)
            add(pop(1300), w(8), 0.8); add(whoosh(0.5), w(11), 0.5); add(ding(), w(17), 0.8)
        if ty == "coins":
            for k, (a, b) in enumerate(((0, 8), (9, 16))):
                add(whoosh(0.3), w(a), 0.4); add(clink(), w(a) + 0.5, 1.0); add(pop(1500 if k == 0 else 500), w(b) - 0.3, 0.8)
        if ty == "counter":
            for txt, wk in sc["chips"]: add(pop(900), w(wk) - 0.1, 0.7)
            tc = w(sc["count_word"]) - 0.4
            for k in range(22): add(tick(), tc + k * 0.045, 0.9)
            add(ding(), tc + 1.0, 1.0)
        if ty == "race":
            t = tt(2.4); r = np.sin(2 * np.pi * np.cumsum(220 + 500 * (t / 2.4) ** 2) / SR) * (t / 2.4) ** 2 * 0.15
            add(r, T0 + 0.3, 1.0); add(stamp(), w(sc["gap_word"]) - 0.2, 1.0)
        if ty == "notif":
            for it in sc["items"]: add(ding(), w(it[3]) - 0.15, 1.0)
        if ty == "poll":
            for o in sc["opts"]: add(pop(800), w(o[2]) - 0.1, 0.8)
        if ty == "people":
            add(boom(0.8), w(sc["red_word"]), 0.8)
            for k in range(9): add(pop(500 + 40 * k), w(sc["red_word"]) + k * 0.07, 0.5)
            add(stamp(), w(sc["rule_word"]), 1.0); add(ding(), w(sc["rule_word"]) + 0.1, 0.8)
        if ty == "stats":
            for it in sc["items"]:
                tc = w(it[3]) - 0.2
                for k in range(14): add(tick(), tc + k * 0.06, 0.8)
                add(boom(0.6), tc + 0.9, 0.5)
        if ty == "jar":
            for k in range(0, 100, 4): add(tick(), T0 + 0.2 + k * 0.012, 0.5)
            add(whoosh(0.5), w(sc["out_word"]), 0.6); add(clink(), w(sc["out_word"]) + 0.55, 1.0); add(ding(), w(sc["pct_word"]), 1.0)
        if ty == "lines":
            for r_ in sc["series"]:
                t = tt(1.4); add(np.sin(2 * np.pi * np.cumsum(900 - 500 * (t / 1.4) * (r_[0] * 2)) / SR) * 0.08 * np.sin(np.pi * t / 1.4), w(r_[2]) - 0.2, 1.0)
            add(boom(), w(sc["series"][-1][2]) + 1.2, 0.8)
        if ty == "arrows":
            for c_ in sc["cols"]: add(whoosh(0.3), w(c_[2]) - 0.1, 0.5); add(pop(1400), w(c_[3]) - 0.1, 0.7)
        if ty == "formula":
            tf = w(sc["f_word"])
            for k in range(30): add(tick(), tf + k * 0.05, 0.6)
            for r_ in sc["rows"]: add(pop(900), w(r_[1]) - 0.1, 0.6)
            add(ding(), w(sc["res_word"]), 1.0)
            for r_ in sc["warn"]: add(stamp(), w(r_[1]) - 0.1, 0.6)
        if ty == "chain":
            for k, st_ in enumerate(sc["steps"]): add(pop(500 + 250 * k), w(st_[1]) - 0.1, 0.7)
            add(boom(), w(sc["steps"][-1][1]), 0.7); add(stamp(), w(sc["stamp_word"]), 1.0)
        if ty == "gauge":
            add(whoosh(0.4), w(sc["loss_word"]) - 0.2, 0.5); add(whoosh(0.4), w(sc["gain_word"]) - 0.2, 0.5); add(boom(0.8), w(sc["x2_word"]), 0.8)
        if ty == "donut":
            for y_ in sc["years"]: add(pop(700), w(y_[1]) - 0.1, 0.6)
            tv = w(sc["val_word"]) - 0.3
            for k in range(18): add(tick(), tv + k * 0.055, 0.8)
            add(stamp(), tv + 1.0, 0.7)
        if ty == "doubling":
            for k, wk in enumerate(sc["bet_words"]): add(pop(400 + 120 * k), w(wk) + sc.get("stagger", 0) * k - 0.1, 0.7)
            add(boom(), w(sc["total_word"]), 0.8)
        if ty == "toggles":
            for r_ in sc["rows"]: add(whoosh(0.3), w(r_[2]) - 0.6, 0.4); add(click(), w(r_[2]) + 0.2, 1.0)
        if ty == "scale":
            add(whoosh(0.6), w(sc["swing_word"]) - 0.1, 0.7); add(boom(0.8), w(sc["swing_word"]) + 0.5, 0.6); add(stamp(), w(sc["rr_word"]), 1.0)
        if ty == "tiles":
            for c_ in sc["chips"]: add(pop(900), w(c_[1]) - 0.1, 0.6)
            t0 = w(sc["start_word"])
            for k, r_ in enumerate(sc["seq"]): add(pop(1500 if r_ == "W" else 450), t0 + k * sc.get("step", 0.32) + 0.09, 0.8)
            add(ding(), w(sc["net_word"]), 1.0)
        if ty == "versus":
            for c_ in sc["cards"]:
                if c_[3] is not None: add(whoosh(0.4), w(c_[3]) - 0.1, 0.5)
                tr = w(c_[4]) - 0.2
                for k in range(12): add(tick(), tr + k * 0.06, 0.7)
            add(stamp(), w(sc["claim_word"]), 1.0)
        if ty == "meters":
            add(pop(900), w(sc["f_word"]), 0.7)
            for r_ in sc["rows"]:
                tr = w(r_[2]) - 0.4
                for k in range(14): add(tick(), tr + k * 0.06, 0.7)
        if ty == "recall":
            for k in range(5): add(pop(700 + k * 120), 0.05 + k * 0.08, 0.4)
            add(whoosh(0.4), w(sc["tue_word"]), 0.6); add(stamp(), w(sc["stamp_word"]), 1.0); add(boom(0.7), w(sc["repeat_word"]), 0.5)
        if ty == "loop":
            for n_ in sc["nodes"]: add(pop(900), w(n_[1]) - 0.1, 0.6)
            tp = w(sc["pct_word"]) - 0.3
            for k in range(16): add(tick(), tp + k * 0.065, 0.7)
            add(boom(0.8), w(sc["again_word"]), 0.6)
        if ty == "steer":
            add(whoosh(0.8), 0.1, 0.5); add(stamp(), w(sc["none_word"]), 0.9)
            for l_ in sc["lines"]: add(pop(500), w(l_[1]), 0.7)
        if ty == "journal":
            for r_ in sc["rows"]:
                add(pop(1100), w(r_[2]) - 0.1, 0.6)
                for k in range(5): add(tick(), w(r_[2]) + k * 0.12, 0.4)
        if ty == "tally":
            for r_ in sc["rows"]:
                t0 = w(r_[2]) - 0.3
                for k in range(r_[1]): add(tick(), t0 + 0.9 * (k + 1) / r_[1], 0.8)
            add(stamp(), w(sc["fix_word"]), 1.0)
        if ty == "lock":
            tc = w(sc["count_word"]); add(boom(0.9), tc, 0.6); add(stamp(), tc - 0.4, 0.6)
            for k in range(18): add(tick(), tc - 0.2 + k * 0.075, 0.6)
            for k in range(12): add(tick(), w(sc["pct_word"]) - 0.3 + k * 0.08, 0.5)
        if ty == "chat":
            for m_ in sc["msgs"]: add(pop(1300), w(m_[1]) - 0.1, 0.8)
            add(stamp(), w(sc["stamp_word"]), 1.0); add(ding(), w(sc["rule_word"]), 0.8)
        if ty == "otp":
            add(pop(700), w(sc["sms_word"]), 0.6); add(whoosh(0.5), w(sc["totp_word"]) - 0.1, 0.6); add(ding(), w(sc["totp_word"]) + 0.3, 0.8)
        if ty == "split":
            for c_ in sc["cards"]:
                add(whoosh(0.4), w(c_[3]) - 0.1, 0.6)
                for r_ in c_[2]: add(pop(1000), w(r_[1]), 0.6)
        if ty == "freeze":
            add(pop(1400), w(sc["alert_word"]), 0.8); add(boom(0.6), w(sc["weird_word"]), 0.5); add(stamp(), w(sc["freeze_word"]), 1.0)
        if ty == "balance":
            th = w(sc["hi_word"])
            for k in range(14): add(tick(), th - 0.3 + k * 0.07, 0.7)
            add(ding(), th + 0.7, 0.7); add(pop(600), w(sc["press_word"]), 0.9)
            add(boom(1.0), w(sc["crash_word"]), 0.9); add(whoosh(0.5), w(sc["crash_word"]) - 0.1, 0.6); add(stamp(), w(sc["real_word"]), 1.0)
        if ty == "timeline":
            for st_ in sc["steps"]: add(pop(1300 if not st_[3] else 450), w(st_[2]) - 0.2, 0.8)
        if ty == "verdict":
            add(stamp(), w(sc["int_word"]) + 0.6, 1.0); add(boom(0.6), w(sc["gavel_word"]), 0.5)
            for k in range(14): add(tick(), w(sc["amt_word"]) - 0.2 + k * 0.06, 0.6)
            add(ding(), w(sc["int_word"]), 0.7); add(stamp(), w(sc["appeal_word"]), 1.0)
        if ty == "ytfeed":
            for t_ in sc["thumbs"]: add(whoosh(0.3), t_[2], 0.5); add(ding(), t_[2] + 0.2, 0.5)
            add(stamp(), w(sc["course_word"]), 0.9); add(boom(0.6), w(sc["why_word"]), 0.6); add(stamp(), w(sc["why_word"]), 1.0)
        if ty == "yearday":
            for k in range(14): add(tick(), w(sc["loss_word"]) - 0.3 + k * 0.07, 0.6)
            add(pop(1300), w(sc["profit_word"]), 0.7); add(whoosh(0.4), w(sc["loss_word"]) + 1.5, 0.5)
            for k in range(12): add(tick(), w(sc["avg_word"]) - 0.3 + k * 0.08, 0.6)
            add(stamp(), w(sc["avg_word"]), 0.8)
        if ty == "bigmath":
            add(pop(900), w(sc["day_word"]), 0.6); add(ding(), w(sc["year_word"]), 0.8)
            for k in range(14): add(tick(), w(sc["win_word"]) - 0.4 + k * 0.07, 0.6)
            for k in range(14): add(tick(), w(sc["loss_word"]) - 0.4 + k * 0.07, 0.6)
            add(stamp(), w(sc["loss_word"]) + 1.0, 1.0)
        if ty == "cherry":
            add(stamp(), w(sc["no_word"]) - 0.2, 0.9)
            for k in range(20): add(pop(500 if k not in (3, 11, 16) else 1400), w(sc["shot_word"]) + 0.2 + k * 0.05, 0.4)
            add(whoosh(0.3), w(sc["green_word"]) - 0.1, 0.6); add(ding(), w(sc["green_word"]), 0.9)
        if ty == "receipt":
            add(pop(700), w(sc["charges_word"]), 0.7); add(boom(0.6), w(sc["charges_word"]) + 0.8, 0.6); add(stamp(), w(sc["cost_word"]) - 0.2, 0.8)
            for c_ in sc["chips"]: add(pop(1100), w(c_[1]) - 0.1, 0.6)
        if ty == "tribute":
            add(ding(), w(sc["name_word"]), 0.6); add(ding(), w(sc["years_word"]), 0.5)
        if ty == "growth":
            add(pop(900), w(sc["a_word"]), 0.6)
            for k in range(14): add(tick(), w(sc["b_word"]) - 0.4 + k * 0.08, 0.5)
            add(pop(600), w(sc["c_word"]), 0.6)
        if ty == "giving":
            add(pop(900), w(sc["simple_word"]), 0.5); add(ding(), w(sc["give_word"]) + 0.6, 0.7)
        if ty == "candlestorm":
            for k in range(10): add(tick(), 0.1 + k * 0.33, 0.35)
            add(boom(1.0), w(sc["loss_word"]), 0.9); add(stamp(), w(sc["loss_word"]), 1.0)
            add(whoosh(0.4), w(sc["strategy_word"]), 0.5); add(stamp(), w(sc["strategy_word"]) + 0.3, 0.6)
            add(whoosh(0.6), w(sc["style_word"]) - 0.2, 0.7); add(boom(0.7), w(sc["style_word"]), 0.7)
        if ty == "meter80":
            for k in range(12): add(tick(), w(sc["n_word"]) - 0.2 + k * 0.07, 0.5)
            add(whoosh(0.8), w(sc["pct_word"]) - 0.5, 0.7); add(boom(1.0), w(sc["pct_word"]) + 0.5, 0.9); add(stamp(), w(sc["pct_word"]) + 0.6, 0.8)
        if ty == "styles3":
            for k in ("s1", "s2", "s3"): add(whoosh(0.35), w(sc[k]) - 0.2, 0.7); add(boom(0.5), w(sc[k]) + 0.15, 0.6)
        if ty == "screentime":
            for k in ("w1", "w2", "w3"):
                for j in range(8): add(tick(), w(sc[k]) - 0.3 + j * 0.12, 0.4)
                add(ding(), w(sc[k]) + 0.7, 0.5)
        if ty == "office":
            add(pop(700), 0.1, 0.5); add(stamp(), w(sc["x_word"]), 1.0); add(stamp(), w(sc["x_word"]) + 0.15, 0.9)
            add(boom(0.6), w(sc["stress_word"]), 0.7); add(boom(0.6), w(sc["mist_word"]), 0.7)
        if ty == "lvhook":
            add(boom(0.8), 0.05, 0.7); add(whoosh(0.4), w(sc["idx_word"]) - 0.2, 0.6)
            add(pop(700), w(sc["ref_word"]), 0.7); add(pop(1100), w(sc["ref_word"]) + 0.25, 0.7); add(stamp(), w(sc["save_word"]), 0.9)
        if ty == "ladder":
            for k_, wk in sc["words_at"].items(): add(whoosh(0.3), w(wk) - 0.2, 0.4); add(pop(1300 if k_[0] == "R" else 600 if k_[0] == "S" else 900), w(wk), 0.7)
        if ty == "rules3":
            for k_, r_ in enumerate(sc["rows"]): add(stamp() if k_ == 0 else pop(500) if k_ == 1 else ding(), w(r_[2]) - 0.1, 0.8)
        if ty == "btcchart":
            add(whoosh(0.8), 0.1, 0.6)
            for k in range(16): add(tick(), 0.2 + k * 0.14, 0.35)
            add(boom(0.8), w(sc["pct_word"]), 0.8); add(stamp(), w(sc["pct_word"]), 0.9)
            add(boom(1.0), w(sc["day_word"]), 0.9); add(whoosh(0.4), w(sc["day_word"]) - 0.3, 0.6)
        if ty == "quantum":
            add(whoosh(0.5), w(sc["nsa_word"]) - 0.3, 0.6); add(ding(), w(sc["nsa_word"]), 0.6)
            add(boom(1.0), w(sc["panic_word"]), 0.9)
            for k in range(6): add(pop(500 + k * 90), w(sc["panic_word"]) + 0.2 + k * 0.18, 0.35)
            add(stamp(), w(sc["proof_word"]), 1.0); add(ding(), w(sc["proof_word"]) + 0.3, 0.5)
        if ty == "dominoes":
            for lab, val, wk in sc["items"]:
                if wk >= 0: add(whoosh(0.35), w(wk) - 0.1, 0.6); add(boom(0.6), w(wk) + 0.35, 0.8); add(stamp(), w(wk) + 0.4, 0.6)
            add(stamp(), w(sc["buyer_word"]), 0.9)
        if ty == "btcladder":
            for lv, lab, col, wk in sc["levels"]: add(whoosh(0.35), w(wk) - 0.35, 0.5); add(pop(900), w(wk), 0.6)
            add(stamp(), w(sc["fed_word"]), 0.9); add(ding(), w(sc["fed_word"]) + 0.3, 0.5)
        if ty == "ratejump":
            add(whoosh(0.6), 0.1, 0.5); add(boom(1.0), w(sc["jump_word"]), 0.9); add(stamp(), w(sc["jump_word"]) + 0.1, 0.8)
            for k in range(10): add(tick(), w(sc["jump_word"]) + k * 0.1, 0.35)
            add(ding(), w(sc["six_word"]), 0.6); add(whoosh(0.4), w(sc["exp_word"]) - 0.3, 0.5); add(pop(900), w(sc["exp_word"]), 0.6)
        if ty == "pipeline":
            add(whoosh(0.5), 0.2, 0.5); add(stamp(), w(sc["costly_word"]), 0.9); add(pop(700), w(sc["bank_word"]), 0.6); add(boom(0.6), w(sc["loan_word"]), 0.8)
        if ty == "inflation":
            for k in range(8): add(tick(), 0.3 + k * 0.2, 0.3)
            add(boom(0.8), w(sc["lim_word"]), 0.8); add(ding(), w(sc["gov_word"]), 0.6)
            for k in range(6): add(pop(600 + k * 80), w(sc["vote_word"]) - 0.2 + k * 0.1, 0.5)
        if ty == "emi":
            add(pop(800), w(sc["loan_word"]), 0.5)
            for k in range(8): add(tick(), w(sc["rate_word"]) + k * 0.1, 0.35)
            add(stamp(), w(sc["emi_word"]), 1.0); add(boom(0.7), w(sc["total_word"]), 0.8); add(ding(), w(sc["fd_word"]), 0.7)
        if ty == "outlook":
            add(stamp(), w(sc["stance_word"]), 0.8); add(whoosh(0.4), w(sc["hike_word"]) - 0.2, 0.5); add(pop(1100), w(sc["gdp_word"]), 0.7); add(ding(), w(sc["gdp_word"]) + 0.6, 0.5)
        if ty == "goldalert":
            for k in range(3): add(boom(0.5), w(sc["warn_word"]) + k * 0.45, 0.6)
            add(whoosh(0.5), w(sc["notice_word"]) - 0.3, 0.6); add(stamp(), w(sc["notice_word"]), 0.7)
            add(boom(1.0), w(sc["date_word"]), 0.9); add(stamp(), w(sc["date_word"]), 0.9)
        if ty == "goldfall":
            for k in range(14): add(tick(), w(sc["from_word"]) + k * 0.15, 0.3)
            add(boom(0.9), w(sc["pct_word"]), 0.9); add(stamp(), w(sc["pct_word"]), 0.9); add(boom(0.6), w(sc["now_word"]), 0.7)
        if ty == "ltvscale":
            add(pop(800), w(sc["gold_word"]), 0.6); add(pop(600), w(sc["loan_word"]), 0.6)
            for k in range(10): add(tick(), w(sc["fall_word"]) + k * 0.12, 0.3)
            add(boom(0.9), w(sc["more_word"]), 0.9); add(stamp(), w(sc["breach_word"]), 1.0)
        if ty == "grid40":
            for k in range(10): add(pop(700 + k * 40), 0.1 + k * 0.06, 0.35)
            add(stamp(), w(sc["pct_word"]), 0.9)
            for k in range(4): add(boom(0.3), w(sc["pct_word"]) + k * 0.12, 0.5)
            add(ding(), w(sc["four_word"]), 0.5)
        if ty == "twopath":
            add(pop(900), w(sc["pay_word"]), 0.6); add(pop(1000), w(sc["gold_word"]), 0.6)
            add(whoosh(0.4), w(sc["ignore_word"]) - 0.2, 0.6); add(boom(1.0), w(sc["sell_word"]), 1.0); add(stamp(), w(sc["sell_word"]), 0.9)
        if ty == "rights":
            for big, sub, wk in sc["rules"]: add(whoosh(0.35), w(wk) - 0.3, 0.5); add(ding(), w(wk), 0.6)
        if ty == "fwhook":
            for k in range(14): add(tick(), T0 + 0.1 + k * 0.1, 0.6)
            add(whoosh(0.6), w(sc["night_word"]) - 0.2, 0.6); add(boom(0.9), w(sc["nifty_word"]) - 0.1, 1.0); add(stamp(), w(sc["q_word"]) - 0.2, 0.9)
        if ty == "whatfomc":
            add(pop(700), T0 + 0.3, 0.6); add(ding(), w(sc["fed_word"]) - 0.1, 0.6)
            for k in range(8): add(pop(800 + k * 60), w(sc["eight_word"]) - 0.3 + k * 0.09, 0.5)
            for wk in ("up_word", "down_word", "hold_word"): add(click(), w(sc[wk]) - 0.1, 0.9)
        if ty == "ratelift":
            add(pop(600), T0 + 0.15, 0.6); add(pop(800), T0 + 0.5, 0.6); add(boom(0.8), w(sc["hike_word"]) - 0.2, 0.9)
            add(ding(), w(sc["range_word"]) - 0.2, 0.7)
            for k in range(12): add(tick(), w(sc["vote_word"]) - 0.2 + k * 0.07, 0.8)
            add(stamp(), w(sc["second_word"]) - 0.1, 1.0)
        if ty == "dotplot":
            for k in range(18): add(tick(), w(sc["plot_word"]) - 0.3 + k * 0.04, 0.6)
            for k in range(17): add(pop(900 + k * 30), w(sc["n_word"]) - 0.4 + k * 0.06, 0.35)
            add(boom(0.8), w(sc["n_word"]) + 1.4, 0.8)
        if ty == "dalal":
            for wk in ("sx_word", "nf_word", "it_word"): add(whoosh(0.3), w(sc[wk]) - 0.4, 0.5); add(boom(0.5), w(sc[wk]) - 0.1, 0.6)
        if ty == "pipes":
            add(ding(), w(sc["usd_word"]) - 0.2, 0.6); add(boom(0.5), w(sc["inr_word"]) - 0.2, 0.6)
            for k in range(12): add(pop(1100), w(sc["fpi_word"]) + k * 0.16, 0.3)
        if ty == "nextdate":
            add(pop(900), w(sc["date_word"]) - 0.2, 0.7); add(pop(1000), w(sc["date_word"]) - 0.05, 0.7); add(ding(), w(sc["ist_word"]) - 0.3, 0.7)
            add(stamp(), w(sc["size_word"]) - 0.3, 0.8); add(ding(), w(sc["guide_word"]) - 0.4, 0.8)
        if ty == "resign":
            add(whoosh(0.5), T0 + 0.1, 0.5); add(stamp(), w(sc["res_word"]), 1.0); add(ding(), w(sc["dream_word"]) - 0.2, 0.5); add(boom(0.6), w(sc["q_word"]) - 0.3, 0.7)
        if ty == "burnrate":
            add(pop(600), w(sc["sav_word"]) - 0.2, 0.5)
            for k in range(10): add(tick(), w(sc["exp_word"]) + k * 0.3, 0.35)
            add(stamp(), w(sc["must_word"]) - 0.3, 0.7)
        if ty == "monthcard":
            if sc["kind"] == "pressure":
                for k in range(15): add(click(), w(sc["k1"]) - 0.3 + k * 0.2, 0.35)
            elif sc["kind"] == "equity":
                for k in range(3): add(boom(0.3), w(sc["k1"]) + k * 0.6, 0.5)
                add(stamp(), w(sc["k2"]) - 0.3, 0.8)
            else:
                for k in range(10): add(tick(), w(sc["k1"]) - 0.5 + k * 0.12, 0.4)
                add(pop(500), w(sc["k2"]) - 0.3, 0.5)
        if ty == "twist":
            add(whoosh(0.6), w(sc["job_word"]) - 0.3, 0.5)
            for k in range(3): add(ding(), w(sc["rules_word"]) - 0.3 + k * 0.3, 0.4)
            add(pop(800), w(sc["calm_word"]) - 0.3, 0.6)
        if ty == "checklist2":
            for wk in sc["req_words"]: add(boom(0.4), w(wk) - 0.3, 0.5)
            add(stamp(), w(sc["no_word"]), 0.9)
        if ty == "pnlflip":
            add(boom(0.8), T0, 0.6)
            for k in range(16): add(tick(), w(sc["loss_word"]) - 1.2 + k * 0.1, 0.4)
            add(boom(1.0), w(sc["loss_word"]) + 0.4, 0.8); add(ding(), w(sc["how_word"]), 0.6)
        if ty == "greedmeter":
            add(ding(), w(sc["tgt_word"]), 0.6); add(pop(900), w(sc["think_word"]) - 0.2, 0.5)
            for k in range(8): add(tick(), w(sc["greed_word"]) - 1.0 + k * 0.12, 0.35)
            add(stamp(), w(sc["greed_word"]), 0.9)
        if ty == "hesitate":
            for k in range(10): add(tick(), w(sc["flip_word"]) - 0.2 + k * 0.2, 0.35)
            add(pop(800), w(sc["back_word"]) - 0.2, 0.5); add(stamp(), w(sc["hes_word"]), 0.9)
        if ty == "lossladder":
            for wk in sc["lvl_words"]: add(boom(0.4), w(wk) - 0.2, 0.55)
            add(stamp(), w(sc["wait_word"]) - 0.3, 0.7)
        if ty == "squareoff":
            for k in range(int((w(sc["cut_word"]) - T0) / 0.5)): add(tick(), T0 + k * 0.5, 0.45)
            add(clink(), w(sc["cut_word"]) - 0.2, 0.8); add(boom(0.9), w(sc["final_word"]) - 0.3, 0.9)
        if ty == "trailstop":
            add(ding(), w(sc["book_word"]) - 0.2, 0.6)
            for k in range(4): add(click(), w(sc["trail_word"]) + k * 0.4, 0.5)
            add(stamp(), w(sc["cost_word"]) - 0.3, 0.7)
        if ty in ("charintro", "allin", "gapdown", "panicsell", "irony", "lessoncard", "greedmeter", "hesitate", "lossladder", "squareoff", "trailstop", "burnrate", "monthcard", "twist", "checklist2"):
            add(whoosh(0.5), T0, 0.55); add(boom(0.4), T0 + 0.1, 0.35)
        if ty == "storyhook":
            add(boom(0.8), T0, 0.6); add(ding(), w(sc["right_word"]) - 0.3, 0.6)
            for k in range(12): add(tick(), w(sc["mist_word"]) - 0.2 + k * 0.1, 0.4)
            add(boom(1.0), w(sc["lost_word"]) - 0.1, 0.9); add(stamp(), w(sc["lost_word"]), 0.9)
        if ty == "charintro":
            add(pop(600), w(sc["name_word"]) - 0.2, 0.6)
            for _, wk in sc["chips"]: add(pop(800), w(wk) - 0.2, 0.45)
        if ty == "allin":
            for k in range(10): add(click(), w(sc["opt_word"]) - 0.2 + k * 0.1, 0.4)
            add(clink(), w(sc["opt_word"]) + 1.0, 0.6); add(stamp(), w(sc["nosl_word"]), 0.9); add(stamp(), w(sc["nohedge_word"]), 0.9)
        if ty == "gapdown":
            add(ding(), w(sc["mon_word"]), 0.4); add(boom(0.9), w(sc["fall_word"]) - 0.3, 0.9)
            for k in range(8): add(tick(), w(sc["prem_word"]) - 0.4 + k * 0.11, 0.4)
        if ty == "panicsell":
            for k in range(14): add(boom(0.15), T0 + k * 0.55 * (1 - k * 0.04), 0.35)
            add(clink(), w(sc["sell_word"]), 0.8)
            for k in range(10): add(tick(), w(sc["left_word"]) - 0.5 + k * 0.1, 0.4)
            add(stamp(), w(sc["left_word"]) + 0.6, 0.9)
        if ty == "irony":
            add(whoosh(1.2), w(sc["next_word"]) - 0.3, 0.6); add(ding(), w(sc["reach_word"]), 0.7); add(stamp(), w(sc["out_word"]), 0.9)
        if ty == "lessoncard":
            add(pop(500), w(sc["k1_word"]) - 0.3, 0.5)
            for k in range(8): add(tick(), w(sc["size_word"]) - 0.4 + k * 0.12, 0.35)
            add(ding(), w(sc["game_word"]) - 0.4, 0.7)
        if ty == "copyhook":
            add(pop(700), T0 + 0.1, 0.5); add(whoosh(0.4), w(sc["copy_word"]) - 0.3, 0.6); add(stamp(), w(sc["risk_word"]), 0.9)
        if ty == "blindspots":
            for wk in sc["q_words"]: add(pop(500), w(wk) - 0.2, 0.55)
            add(whoosh(0.6), w(sc["sell_word"]) - 0.3, 0.6); add(boom(0.6), w(sc["stuck_word"]) - 0.3, 0.7)
        if ty == "ownplan":
            add(clink(), T0 + 0.3, 0.6); add(ding(), w(sc["proc_word"]) - 0.3, 0.6); add(pop(600), w(sc["plan_word"]) - 0.2, 0.5); add(pop(800), w(sc["risk_word"]) - 0.2, 0.5)
        if ty == "vsscale":
            add(pop(600), T0 + 0.2, 0.5); add(pop(800), T0 + 0.8, 0.5); add(whoosh(0.6), w(sc["both_word"]) - 0.2, 0.6); add(ding(), w(sc["both_word"]) + 0.3, 0.6)
            add(clink(), w(sc["half_word"]) - 0.2, 0.5)
        if ty == "combolock":
            add(pop(700), w(sc["entry_word"]) - 0.3, 0.6)
            for k in range(6): add(tick(), w(sc["wait_word"]) - 0.4 + k * 0.3, 0.35)
            add(whoosh(1.0), w(sc["plan_word"]) - 0.5, 0.6); add(stamp(), w(sc["plan_word"]) + 1.0, 0.8)
        if ty == "matrix2x2":
            add(pop(500), w(sc["wait_word"]) - 0.3, 0.6); add(boom(0.5), w(sc["gamble_word"]) - 0.3, 0.7); add(ding(), w(sc["gamble_word"]) + 1.0, 0.7)
        if ty == "angrymeter":
            add(boom(0.5), T0, 0.6)
            for k in range(8): add(tick(), w(sc["anger_word"]) - 0.2 + k * 0.15, 0.4)
            add(clink(), w(sc["dbl_word"]) - 0.3, 0.7); add(stamp(), w(sc["name_word"]) - 0.2, 0.8)
        if ty == "marketwall":
            for k in range(4): add(whoosh(0.3), w(sc["revenge_word"]) - 0.3 + k * 0.45, 0.4)
            for k in range(7): add(click(), w(sc["wall_word"]) - 0.4 + k * 0.07, 0.4)
            add(ding(), w(sc["care_word"]), 0.5)
        if ty == "doubledown":
            add(pop(500), T0 + 0.2, 0.5); add(clink(), w(sc["dbl_word"]) - 0.2, 0.6); add(pop(300), w(sc["wrong_word"]) - 0.3, 0.6)
            add(boom(0.8), w(sc["pit_word"]) - 0.2, 0.8); add(stamp(), w(sc["pit_word"]), 0.9)
        if ty == "cooloff":
            add(clink(), w(sc["band_word"]) - 0.1, 0.8); add(whoosh(0.8), w(sc["next_word"]) - 0.2, 0.5); add(ding(), w(sc["normal_word"]), 0.6)
        if ty == "tenk":
            for k in range(5): add(pop(500 + 60 * k), T0 + 0.1 + k * 0.15, 0.45)
            add(ding(), T0 + 1.6, 0.5); add(stamp(), w(sc["truth_word"]), 0.9)
        if ty == "lotmath":
            add(whoosh(0.4), w(sc["lot_word"]) - 0.3, 0.5)
            for k in range(8): add(tick(), w(sc["margin_word"]) - 0.6 + k * 0.1, 0.4)
            add(stamp(), w(sc["no_word"]), 0.9)
        if ty == "capitalpie":
            add(pop(700), w(sc["prem_word"]) - 0.3, 0.5); add(whoosh(0.9), w(sc["lot_word"]) - 0.3, 0.6); add(stamp(), w(sc["half_word"]), 0.9)
        if ty == "learnfees":
            add(clink(), w(sc["fees_word"]) - 0.3, 0.6)
            for k in range(3): add(pop(600 + 100 * k), [w(sc["cash_word"]), w(sc["cash_word"]) + 1.2, w(sc["grow_word"]) - 0.4][k] - 0.2, 0.5)
            add(ding(), w(sc["grow_word"]), 0.6)
        if ty == "weekzero":
            for k in range(5): add(pop(600 + 50 * k), T0 + 0.2 + k * 0.15, 0.4)
            for k in range(5): add(click(), w(sc["notrade_word"]) - 0.2 + k * 0.15, 0.4)
            add(whoosh(0.4), w(sc["screen_word"]) - 0.3, 0.5); add(ding(), w(sc["zero_word"]), 0.5); add(boom(0.5), w(sc["why_word"]), 0.6)
        if ty == "setupfilter":
            for k in range(22): add(tick(), w(sc["move_word"]) - 0.5 + k * 0.17, 0.25)
            add(ding(), w(sc["fit_word"]) - 0.2, 0.7)
        if ty == "sideways":
            add(stamp(), w(sc["notrade_word"]) - 0.3, 0.7); add(pop(700), w(sc["pos_word"]) - 0.2, 0.5)
            for k in range(8): add(tick(), w(sc["save_word"]) - 0.2 + k * 0.12, 0.35)
        if ty == "fishwait":
            add(whoosh(0.8), w(sc["pull_word"]) - 0.1, 0.7); add(ding(), w(sc["pull_word"]) + 0.3, 0.7)
        if ty == "tradecounter":
            for k in range(20): add(click(), T0 + k * (w(sc["n20_word"]) - T0 + 0.3) / 20, 0.35)
            add(boom(0.5), w(sc["red_word"]) - 0.3, 0.6); add(whoosh(0.4), w(sc["name_word"]) - 0.2, 0.6); add(stamp(), w(sc["enemy_word"]), 0.9)
        if ty == "triggers":
            for k in ("bore_word", "fomo_word", "rec_word"): add(pop(650), w(sc[k]) - 0.2, 0.55)
            for k in range(14): add(tick(), w(sc["opp_word"]) - 0.4 + k * 0.12, 0.3)
        if ty == "chargemeter":
            add(ding(), w(sc["n50_word"]) - 0.3, 0.5)
            for k in range(12): add(click(), w(sc["day_word"]) - 0.2 + k * 0.08, 0.35)
            add(clink(), w(sc["k1_word"]), 0.6)
            for k in range(10): add(tick(), w(sc["month_word"]) - 0.3 + k * 0.1, 0.4)
            add(boom(0.6), w(sc["month_word"]) + 0.7, 0.6)
        if ty == "fatigue":
            add(whoosh(0.6), w(sc["tired_word"]) - 0.3, 0.5); add(stamp(), w(sc["wrong_word"]), 0.8)
            add(pop(300), w(sc["qual_word"]) - 0.3, 0.5); add(pop(900), w(sc["qty_word"]) - 0.3, 0.5)
        if ty == "rulecard":
            add(whoosh(0.5), T0, 0.5)
            for k in ("r1", "r2", "r3"): add(ding(), w(sc[k]), 0.55)
        if ty == "jackpot":
            add(boom(0.5), w(sc["win_word"]) - 0.2, 0.6)
            for k in range(10): add(tick(), w(sc["win_word"]) - 0.2 + k * 0.1, 0.35)
            add(ding(), w(sc["win_word"]) + 0.8, 0.6); add(clink(), w(sc["risk_word"]) - 0.2, 0.7); add(stamp(), w(sc["risk_word"]), 0.9)
        if ty == "habitloop":
            for k in ("noplan_word", "brain_word", "wrong_word", "qty_word"): add(pop(600), w(sc[k]) - 0.3, 0.55)
            add(whoosh(1.0), w(sc["qty_word"]), 0.5); add(boom(0.6), w(sc["risk_word"]) - 0.2, 0.7)
        if ty == "drawdown":
            for k in range(2): add(pop(700), T0 + 0.3 + k * 0.4, 0.45)
            add(clink(), w(sc["n50_word"]) - 0.3, 0.6); add(boom(0.6), w(sc["n100_word"]) - 0.3, 0.8); add(pop(400), w(sc["n100_word"]) + 0.4, 0.5)
            add(whoosh(0.5), w(sc["pit_word"]) - 0.3, 0.5)
        if ty == "processvs":
            add(whoosh(0.6), w(sc["one_word"]) - 0.3, 0.5)
            for k in range(5): add(ding(), w(sc["habit_word"]) - 0.3 + k * 0.35, 0.35)
            add(stamp(), w(sc["proc_word"]), 0.8)
        if ty == "slhit":
            add(stamp(), w(sc["hit_word"]), 0.9); add(whoosh(0.8), w(sc["run_word"]) - 0.3, 0.7); add(boom(0.6), w(sc["q_word"]), 0.6)
        if ty == "stopcluster":
            add(ding(), w(sc["sup_word"]), 0.4)
            for k in range(12): add(pop(500 + 30 * k), w(sc["pile_word"]) - 0.4 + k * 0.12, 0.3)
            for k in range(10): add(click(), w(sc["trig_word"]) + k * 0.05, 0.5)
            add(boom(0.6), w(sc["trig_word"]), 0.6); add(stamp(), w(sc["rev_word"]), 0.8)
        if ty == "noiseband":
            add(whoosh(0.5), w(sc["n50_word"]) - 0.3, 0.5); add(clink(), w(sc["n20_word"]), 0.6); add(stamp(), w(sc["hit_word"]), 0.9)
        if ty == "lateentry":
            add(ding(), w(sc["late_word"]), 0.5); add(pop(400), w(sc["entry_word"]), 0.7); add(stamp(), w(sc["sl_word"]), 0.9)
        if ty == "atrcalc":
            add(whoosh(0.4), w(sc["logic_word"]) - 0.2, 0.5); add(whoosh(0.4), w(sc["fear_word"]) - 0.2, 0.5)
            add(pop(700), w(sc["atr_word"]) - 0.3, 0.6); add(ding(), w(sc["qty_word"]), 0.7)
        if ty == "sellhold":
            add(whoosh(0.4), T0 + 0.1, 0.5); add(whoosh(0.4), T0 + 0.35, 0.5); add(stamp(), w(sc["sell_word"]), 0.8)
            for k in range(6): add(tick(), w(sc["hold_word"]) - 0.4 + k * 0.25, 0.4)
            add(boom(0.6), w(sc["q_word"]), 0.6)
        if ty == "disposition":
            add(ding(), w(sc["title_word"]), 0.5); add(clink(), w(sc["cut_word"]), 0.7)
            add(whoosh(1.0), w(sc["cut_word"]) + 0.5, 0.5)
            for k in range(3): add(pop(600), w(sc["hope_word"]) - 0.2 + k * 0.25, 0.5)
        if ty == "painscale":
            add(boom(0.8), w(sc["pain_word"]) - 0.2, 0.8); add(pop(800), w(sc["book_word"]), 0.5); add(stamp(), w(sc["myth_word"]), 0.9)
        if ty == "winrate":
            for k in range(5): add(ding(), w(sc["g_words"][0]) + k * (w(sc["g_words"][1]) - w(sc["g_words"][0]) + 0.6) / 5, 0.35)
            add(pop(300), w(sc["r_word"]) - 0.2, 0.6)
            for k in range(8): add(tick(), w(sc["grow_word"]) - 0.8 + k * 0.15, 0.4)
            add(whoosh(0.5), w(sc["wr_word"]) - 0.2, 0.5); add(boom(0.8), w(sc["tot_word"]) - 0.3, 0.8)
        if ty == "planchart":
            add(whoosh(0.4), w(sc["noplan_word"]) - 0.2, 0.5); add(whoosh(0.4), w(sc["hold_word"]) - 0.2, 0.5)
            add(ding(), w(sc["tgt_word"]), 0.6); add(stamp(), w(sc["sl_word"]), 0.7)
        if ty == "nineoften":
            for k in range(10): add(pop(700 + 40 * k), T0 + 0.1 + k * 0.07, 0.35)
            for k in range(9): add(click(), w(sc["nine_word"]) - 0.2 + k * 0.08, 0.4)
            add(boom(0.6), w(sc["nine_word"]), 0.7); add(stamp(), w(sc["sebi_word"]), 0.9); add(ding(), w(sc["why_word"]), 0.5)
        if ty == "lossbars":
            add(whoosh(0.6), w(sc["b1_word"]) - 0.3, 0.6); add(whoosh(0.6), w(sc["b2_word"]) - 0.3, 0.6)
            for k in range(10): add(tick(), w(sc["loss_word"]) - 0.3 + k * 0.1, 0.4)
            add(boom(0.6), w(sc["loss_word"]) + 0.7, 0.6)
        if ty == "thetamelt":
            add(ding(), w(sc["theta_word"]), 0.5)
            for k in range(5): add(tick(), T0 + 1.5 + k * 1.6, 0.5)
            add(whoosh(0.6), w(sc["mkt_word"]) - 0.2, 0.5)
        if ty == "lottery":
            add(whoosh(0.5), T0 + 0.8, 0.6); add(ding(), w(sc["lot_word"]), 0.6)
            add(whoosh(0.8), w(sc["far_word"]) - 0.2, 0.5); add(boom(0.8), w(sc["zero_word"]) - 0.3, 0.8); add(stamp(), w(sc["zero_word"]), 0.9)
        if ty == "chargeleak":
            add(stamp(), w(sc["sl_word"]), 0.7)
            for k in range(14): add(click(), w(sc["trade_word"]) + k * 0.17, 0.3)
            for wk in sc["chg_words"]: add(pop(500), w(wk), 0.6)
        if ty == "tipphone":
            add(whoosh(0.5), T0, 0.6)
            for k in range(3): add(pop(1000), T0 + 0.5 + k * 0.4, 0.6)
            for k in range(6): add(clink(), w(sc["buy_word"]) - 0.2 + k * 0.1, 0.4)
            add(boom(0.7), w(sc["sell_word"]) - 0.3, 0.8); add(stamp(), w(sc["sebi_word"]), 1.0)
        if ty == "orderfile":
            add(whoosh(0.5), T0, 0.6); add(stamp(), T0 + 0.5, 0.6)
            for k in range(7): add(pop(600 + 60 * k), w(sc["seven_word"]) - 0.2 + k * 0.12, 0.45)
            for k in range(8): add(tick(), w(sc["n82_word"]) - 0.3 + k * 0.1, 0.4)
            add(boom(0.6), w(sc["cr_word"]), 0.7)
        if ty == "pumpdump":
            add(click(), w(sc["p1_word"]), 0.6)
            for k in range(5): add(pop(900 + 80 * k), w(sc["p2_word"]) + 0.3 + k * 0.35, 0.5)
            add(boom(1.0), w(sc["p3_word"]) + 0.3, 0.9); add(stamp(), w(sc["crash_word"]), 0.9)
        if ty == "reachstats":
            for k in range(10): add(tick(), w(sc["f_word"]) - 0.3 + k * 0.1, 0.4)
            add(whoosh(0.8), w(sc["t0_word"]) - 0.3, 0.6)
        if ty == "chatleak":
            add(pop(1100), w(sc["chat_word"]) - 0.3, 0.7)
            for k in range(14): add(click(), w(sc["type_word"]) + k * 0.2, 0.35)
            add(stamp(), w(sc["end_word"]), 1.0)
        if ty == "sebiaction":
            for k in range(7): add(pop(700), T0 + 0.2 + k * 0.12, 0.4)
            add(stamp(), w(sc["bar_word"]), 1.0); add(boom(0.6), w(sc["imp_word"]), 0.7); add(ding(), w(sc["note_word"]), 0.6)
        if ty == "toolhook":
            for k in range(10): add(tick(), T0 + k * 0.09, 0.4)
            for k in range(0, 30, 3): add(pop(700 + 30 * k), T0 + 0.6 + k * 0.05, 0.3)
            add(stamp(), w(sc["free_word"]), 0.9); add(ding(), w(sc["unknown_word"]), 0.7); add(stamp(), w(sc["save_word"]), 0.9)
        if ty == "toolstack":
            add(whoosh(0.4), T0, 0.5)
            for t_ in sc["tools"]: add(whoosh(0.25), w(t_[3]) - 0.25, 0.45); add(pop(900), w(t_[3]) - 0.1, 0.5)
        if ty == "toolcta":
            for k in range(0, 30, 3): add(pop(700 + 30 * k), T0 + k * 0.05, 0.3)
            add(stamp(), w(sc["num_word"]), 0.9)
        if ty == "handshake":
            add(whoosh(0.7), T0, 0.7); add(boom(0.6), w(sc["shake_word"]) + 0.2, 0.7); add(stamp(), w(sc["sign_word"]), 1.0); add(pop(800), w(sc["q_word"]) - 0.2, 0.6)
        if ty == "target500":
            add(whoosh(0.4), w(sc["g20_word"]) + 0.6, 0.5); add(whoosh(0.4), w(sc["g20_word"]) + 1.2, 0.5); add(stamp(), w(sc["sign_word"]), 0.8)
            for k in range(10): add(tick(), w(sc["val_word"]) - 0.2 + k * 0.12, 0.4)
            add(ding(), w(sc["val_word"]) + 1.0, 0.8)
        if ty == "tariffgate":
            for k in range(8): add(tick(), w(sc["pct_word"]) - 0.3 + k * 0.1, 0.4)
            for k in range(12): add(pop(700 + 40 * k), w(sc["exempt_word"]) - 0.3 + k * 0.1, 0.3)
            add(stamp(), w(sc["usd_word"]), 0.8)
        if ty == "sectorgrid":
            for lab, wk in sc["tiles"]: add(pop(900), w(wk) - 0.2, 0.55)
        if ty == "farmshield":
            add(whoosh(0.6), w(sc["shield_word"]), 0.6)
            for lab, wk in sc["items"]: add(click(), w(wk) - 0.2, 0.6)
            add(stamp(), w(sc["out_word"]), 0.9)
        if ty == "cartflow":
            for k in range(10): add(tick(), w(sc["val_word"]) - 0.3 + k * 0.1, 0.4)
            for lab, wk in sc["items"]: add(whoosh(0.3), w(wk) - 0.3, 0.5); add(clink(), w(wk) + 0.2, 0.5)
        if ty == "ipoticket":
            add(whoosh(0.6), T0, 0.7); add(stamp(), T0 + 0.8, 0.8); add(ding(), w(sc["price_word"]), 0.9); add(stamp(), w(sc["wait_word"]), 0.9)
            for k in range(5): add(pop(700 + 100 * k), w(sc["five_word"]) - 0.2 + k * 0.08, 0.5)
        if ty == "ipodetails":
            for r_ in sc["rows"]: add(whoosh(0.3), w(r_[2]) - 0.25, 0.4); add(pop(800), w(r_[2]) - 0.1, 0.5)
            for k in range(4): add(click(), w(sc["cal_word"]) - 0.3 + k * 0.15, 0.7)
        if ty == "moneysplit":
            for k in range(8): add(tick(), w(sc["issue_word"]) - 0.2 + k * 0.1, 0.4)
            add(stamp(), w(sc["fresh_word"]), 0.9); add(whoosh(0.5), w(sc["debt_word"]) - 0.3, 0.6)
            for k in range(5): add(clink(), w(sc["debt_word"]) + k * 0.15, 0.5)
        if ty == "valdrop":
            add(pop(500), w(sc["deal_word"]) - 0.3, 0.6); add(pop(800), w(sc["val_word"]) - 0.3, 0.6); add(boom(0.8), w(sc["pct_word"]), 0.8); add(stamp(), w(sc["pct_word"]), 0.8)
        if ty == "profitbars":
            for k in range(3): add(pop(600 + 150 * k), w(sc["profit_word"]) - 0.3 + k * 0.25, 0.5)
            for k in range(3): add(clink(), w(sc["p2_word"]) - 0.6 + k * 0.2, 0.6)
            add(ding(), w(sc["p2_word"]) + 0.6, 0.8)
        if ty == "risks":
            for it in sc["items"]: add(boom(0.5), w(it[2]) - 0.3, 0.6); add(stamp(), w(it[2]) - 0.25, 0.5)
        if ty == "subsmeter":
            add(whoosh(0.5), w(sc["all_word"]) - 0.3, 0.6)
            for k in range(4): add(pop(600 + 120 * k), w(sc["ret_word"]) - 0.3 + k * 0.25, 0.5)
        if ty == "fromto":
            add(whoosh(0.4), w(sc["seller_word"]) - 0.3, 0.6); add(whoosh(0.5), w(sc["star_word"]) - 0.3, 0.7); add(ding(), w(sc["star_word"]), 0.9); add(stamp(), w(sc["ab_word"]), 0.9)
        if ty == "journey":
            add(stamp(), w(sc["born_word"]), 0.8)
            for k_ in ("village_word", "mum_word", "rai_word"): add(pop(900), w(sc[k_]) - 0.2, 0.7)
            add(clink(), w(sc["cricket_word"]), 0.8)
        if ty == "jobs":
            for k in range(8): add(tick(), w(sc["yrs_word"]) - 0.3 + k * 0.1, 0.4)
            for lab, wk in sc["jobs"]: add(whoosh(0.3), w(wk) - 0.3, 0.4); add(pop(700), w(wk) - 0.1, 0.6)
            add(stamp(), w(sc["never_word"]), 1.0)
        if ty == "stairs":
            for k, st in enumerate(sc["steps"]): add(pop(500 + 200 * k), w(st[2]) - 0.25, 0.7)
            add(ding(), w(sc["steps"][-1][2]), 0.9)
        if ty == "replace":
            add(pop(600), w(sc["plant_word"]) - 0.2, 0.6); add(boom(0.6), w(sc["cheap_word"]), 0.6); add(stamp(), w(sc["term_word"]), 0.9)
        if ty == "spotlight":
            add(whoosh(0.6), w(sc["mag_word"]) - 0.3, 0.7); add(stamp(), w(sc["title_word"]), 0.8)
            for k in range(9): add(pop(800 + 60 * k), w(sc["crowd_word"]) - 0.3 + k * 0.12, 0.4)
        if ty == "casefile":
            add(boom(1.0), w(0), 0.9); add(pop(700), w(sc["man_word"]), 0.6); add(whoosh(0.5), w(sc["x4_word"]) - 0.3, 0.5)
            add(stamp(), w(sc["bull_word"]), 0.9); add(stamp(), w(sc["q_word"]), 1.0)
        if ty == "bullrun":
            for k in range(16): add(tick(), w(sc["a_word"]) + k * 0.25, 0.35)
            add(ding(), w(sc["b_word"]), 0.8); add(stamp(), w(sc["b_word"]), 0.6); add(whoosh(0.4), w(sc["acc_word"]) - 0.3, 0.6); add(ding(), w(sc["k9_word"]), 0.8)
        if ty == "fakebr":
            add(whoosh(0.5), w(sc["br_word"]) - 0.3, 0.6); add(stamp(), w(sc["fake_word"]), 1.0)
            add(pop(500), w(sc["big_word"]), 0.7)
            for k in range(6): add(clink(), w(sc["mkt_word"]) + k * 0.18, 0.6)
        if ty == "newspaper":
            add(whoosh(0.7), T0, 0.8); add(boom(0.8), T0 + 0.7, 0.7); add(pop(900), w(sc["name_word"]), 0.6); add(stamp(), w(sc["head_word"]), 1.0)
        if ty == "bubble":
            add(pop(1600, 0.12), w(sc["pop_word"]), 1.0); add(boom(1.2), w(sc["c0_word"]), 1.0); add(stamp(), w(sc["c1_word"]) + 0.2, 0.9)
            add(whoosh(0.4), w(sc["wipe_word"]) - 0.2, 0.6); add(stamp(), w(sc["val_word"]), 0.9)
        if ty == "dossier":
            for c in sc["cards"]: add(stamp(), w(c[2]) - 0.25, 0.8)
        if ty == "fedhike":
            add(stamp(), w(sc["hike_word"]), 0.9)
            for k in range(8): add(tick(), w(sc["new_word"]) - 0.3 + k * 0.1, 0.3)
            add(boom(0.9), w(sc["dots_word"]), 0.9)
        if ty == "fedclock":
            for k in range(12): add(tick(), 0.1 + k * 0.5, 0.4)
            add(stamp(), w(sc["fed_word"]), 0.9); add(pop(800), w(sc["port_word"]), 0.6); add(pop(1000), w(sc["gold_word"]), 0.6); add(boom(1.0), w(sc["shake_word"]), 0.9)
        if ty == "probmeter":
            for k in range(10): add(tick(), w(sc["pct_word"]) - 0.4 + k * 0.1, 0.35)
            add(ding(), w(sc["pct_word"]) + 0.6, 0.6); add(whoosh(0.4), w(sc["infl_word"]) - 0.3, 0.5); add(stamp(), w(sc["tgt_word"]), 0.9)
        if ty == "realgame":
            add(whoosh(0.4), w(sc["priced_word"]) - 0.1, 0.6); add(stamp(), w(sc["priced_word"]), 0.9); add(boom(0.6), w(sc["warsh_word"]), 0.7); add(ding(), w(sc["dots_word"]), 0.6)
        if ty == "twoscen":
            add(stamp(), w(sc["hawk_word"]), 0.8); add(stamp(), w(sc["dove_word"]), 0.8)
            for lab, arrow, wk in sc["hawk"] + sc["dove"]: add(pop(600 if arrow == "D" else 1000), w(wk), 0.55)
        if ty == "ratevsgold":
            add(whoosh(0.6), 0.3, 0.5); add(boom(0.6), w(sc["press_word"]), 0.6); add(stamp(), w(sc["ytd_word"]), 0.9); add(ding(), w(sc["bounce_word"]), 0.7)
        if ty == "dualladder":
            for name, cl, lo, hi, levels, cw in sc["cols"]:
                add(pop(900), w(cw), 0.5)
                for lv, kind, wk in levels: add(whoosh(0.3), w(wk) - 0.3, 0.4); add(pop(1100 if kind == "R" else 650), w(wk), 0.6)
        if ty == "wallbounce":
            add(stamp(), 0.05, 0.7); add(pop(900), w(sc["nifty_word"]), 0.6); add(pop(700), w(sc["sensex_word"]), 0.6)
            for k in range(6): add(boom(0.25), w(sc["wall_word"]) + 0.65 + k * 1.3, 0.45)
            add(stamp(), w(sc["fail_word"]), 1.0)
        if ty == "flip":
            for k in range(12): add(tick(), 0.3 + k * 0.12, 0.25)
            add(boom(0.8), w(sc["break_word"]), 0.8); add(stamp(), w(sc["flip_word"]), 0.9); add(ding(), w(sc["flip_word"]) + 0.3, 0.5); add(stamp(), w(sc["key_word"]), 0.9)
        if ty == "levelopen":
            add(stamp(), 0.05, 0.7); add(whoosh(0.5), 0.3, 0.5)
            for k in range(9): add(tick(), w(sc["close_word"]) + k * 0.1, 0.3)
            add(ding(), w(sc["open_word"]), 0.7); add(pop(1000), w(sc["open_word"]) + 0.1, 0.5)
        if ty == "idxladder":
            for lv, kind, wk in sc["levels"]: add(whoosh(0.35), w(wk) - 0.35, 0.5); add(pop(1100 if kind == "R" else 650), w(wk), 0.7)
        if ty == "ifthen":
            add(whoosh(0.5), w(sc["up_word"]) - 0.3, 0.6); add(ding(), w(sc["upt_word"]), 0.6)
            add(whoosh(0.5), w(sc["dn_word"]) - 0.3, 0.6); add(boom(0.6), w(sc["dnt_word"]), 0.7)
        if ty == "watchout":
            add(stamp(), w(sc["fii_word"]), 0.8); add(stamp(), w(sc["fed_word"]), 0.8); add(boom(1.0), w(sc["shock_word"]), 0.9)
        if ty == "outro":
            for lab, wk in sc["cta"]: add(pop(1200), w(wk) - 0.1, 0.8)
    # music: 112 bpm, warm minor-ish chords + kick/hat
    t = np.arange(N) / SR; mus = np.zeros(N); calm = sp.s.get("music") == "calm"; beat = 60 / (68 if calm else 112); bar = beat * 4
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66], [164.81, 207.65, 246.94]]
    for k in range(int(sp.total / bar) + 2):
        s0 = k * bar; m = (t >= s0) & (t < s0 + bar)
        if not m.any(): continue
        lt = t[m] - s0; ch = chords[k % 4]
        y = sum(np.sin(2 * np.pi * f * lt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.5 * lt)) for f in ch) / 3
        y += 0.5 * np.sin(2 * np.pi * ch[0] / 2 * lt)
        mus[m] += y * 0.06 * np.minimum(1, lt / 0.05)
        for b in range(0 if calm else 4):
            bs = s0 + b * beat; mk = (t >= bs) & (t < bs + 0.25)
            if mk.any():
                l = t[mk] - bs; mus[mk] += np.sin(2 * np.pi * (50 + 110 * np.exp(-l * 35)) * l) * np.exp(-l * 13) * 0.28
            for hh in (0.5, ):
                hs = bs + beat * hh; mh = (t >= hs) & (t < hs + 0.04)
                if mh.any(): mus[mh] += rs.randn(mh.sum()) * np.exp(-(t[mh] - hs) * 140) * 0.05
    fade = np.minimum(1, t / 0.6) * np.minimum(1, np.maximum(0, (sp.total - t)) / 1.2); mus *= fade
    voice = np.zeros(N)
    for i, sc in enumerate(sp.scenes):
        wv = wave.open(os.path.join(sp.dir, "voice", f"s{i+1}.wav")); sr = wv.getframerate()
        a = np.frombuffer(wv.readframes(wv.getnframes()), np.int16).astype(float) / 32768
        if wv.getnchannels() == 2: a = a[::2]
        if sr != SR: a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
        s = int(sp.starts[i] * SR); voice[s:s + len(a)] += a[:N - s]
    def wr(p, x):
        w = wave.open(p, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    base = os.path.join(sp.dir, "_a_")
    wr(base + "voice.wav", voice); wr(base + "music.wav", mus); wr(base + "fx.wav", fx * 0.9)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + "voice.wav", "-i", base + "music.wav", "-i", base + "fx.wav", "-filter_complex",
                    "[0:a]highpass=f=70,acompressor=threshold=-18dB:ratio=3:makeup=2,asplit=2[v][sc];[1:a]volume=0.8[m];"
                    "[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[md];[2:a]volume=0.9[f];"
                    "[v][md][f]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=11", "-t", f"{sp.total:.2f}", "-ar", "48000", out], check=True)


# ---------------------------------------------------------------- cover
def cover(sp, out):
    cv = sp.s["cover"]
    img = background(2.0, (60, 40, 140))
    glow_text(img, (W / 2, 300), cv["tag"], F(POPB, 40), GOLD, GOLD, 8)
    glow_text(img, (W / 2, 470), cv["l1"], F(POPB if any(ord(ch) > 127 for ch in cv["l1"]) else ANTON, 130 if any(ord(ch) > 127 for ch in cv["l1"]) else 150), WHITE, ACC, 20)
    glow_text(img, (W / 2, 640), cv["l2"], F(ANTON, 150), GOLD, GOLD, 24)
    ctext(img, (W / 2, 790), cv["hook"], F(POPB, 54), WHITE)
    cx, cy = 300, 1220
    if cv.get("art") == "people":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, CARD, outline=LINE, width=4)
        for k in range(10):
            r, c = divmod(k, 5); person(img, cx - 148 + c * 74, cy - 120 + r * 150, 0.62, RED if k < 9 else GOLD, glow=(k == 9))
        ctext(img, (cx, cy + 170), "9 / 10", F(ANTON, 70), RED)
    elif cv.get("art") == "styles":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, CARD, outline=GOLD, width=5)
        d = ImageDraw.Draw(img)
        for k, (nm, col, ic) in enumerate([("SCALPER", RED, _icon_bolt), ("INTRADAY", GOLD, _icon_sun), ("SWING", GREEN, _icon_wave)]):
            y = cy - 160 + k * 160
            ic(d, cx - 120, y, 0.8, col); ctext(img, (cx + 40, y), nm, F(ANTON, 56), col)
    elif cv.get("art") == "compound":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, CARD, outline=GOLD, width=5)
        d = ImageDraw.Draw(img); pts = []
        for i in range(41):
            u = i / 40; x = cx - 170 + u * 340; y = cy + 150 - (math.exp(u * 4.2) - 1) / (math.exp(4.2) - 1) * 330
            pts.append((x, y))
        d.line([(cx - 175, cy + 160), (cx + 175, cy + 160)], fill=LINE, width=4)
        d.line(pts, fill=GOLD, width=10)
        x50 = cx - 170 + 0.55 * 340
        for yy in range(int(cy - 190), int(cy + 160), 22): d.line([(x50, yy), (x50, yy + 11)], fill=MUTED, width=3)
        ctext(img, (x50, cy + 195), "AGE 50", F(ANTON, 34), MUTED)
        ctext(img, (cx - 150, cy + 195), "AGE 11", F(ANTON, 34), RED)
        d.ellipse([cx - 182, cy + 138, cx - 158, cy + 162], fill=RED)
        ctext(img, (cx + 60, cy - 205), "COMPOUNDING", F(ANTON, 40), GOLD)
    elif cv.get("art") == "pnl":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, (24, 32, 58))
        rrect(img, (cx + 80, cy - 215, cx + 190, cy - 170), 12, RED); ctext(img, (cx + 135, cy - 192), "LIVE", F(POPB, 26), PURE)
        ctext(img, (cx, cy - 110), "TODAY'S P&L", F(POPB, 32), (200, 200, 210))
        glow_text(img, (cx, cy - 20), "+₹2,43,180", F(ANTON, 84), (60, 220, 140), (60, 220, 140), 10)
        st = Image.new("RGBA", (380, 120), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([5, 5, 375, 115], 24, fill=RED + (255,)); sd.text((190, 60), "SIRF 1 DIN?", font=F(ANTON, 64), fill=PURE + (255,), anchor="mm")
        st = st.rotate(-8, expand=True, resample=Image.BICUBIC); img.alpha_composite(st, (int(cx - st.width / 2), int(cy + 120 - st.height / 2)))
    elif cv.get("art") == "crash":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 50, WHITE)
        rrect(img, (cx - 196, cy - 226, cx + 196, cy + 226), 40, CARD)
        ctext(img, (cx, cy - 170), "PORTFOLIO", F(POPB, 28), MUTED)
        ctext(img, (cx, cy - 100), "₹12,70,404", F(ANTON, 62), MUTED)
        ImageDraw.Draw(img).line([(cx - 150, cy - 100), (cx + 150, cy - 100)], fill=RED, width=8)
        glow_text(img, (cx, cy + 10), "₹84,508", F(ANTON, 96), RED, RED, 12)
        d = ImageDraw.Draw(img); pts = [(cx - 160, cy + 110), (cx - 90, cy + 95), (cx - 30, cy + 115), (cx + 20, cy + 100), (cx + 70, cy + 150), (cx + 120, cy + 140), (cx + 160, cy + 190)]
        d.line(pts, fill=RED, width=9)
    elif cv.get("art") == "btc":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, CARD, outline=RED, width=5)
        _btc_coin(img, cx - 120, cy - 165, 50)
        ctext(img, (cx - 55, cy - 165), "BTC", F(ANTON, 54), WHITE, "lm")
        pts = [_btc_xy(i / 80, cx - 175, cx + 175, cy - 90, cy + 170)[:2] for i in range(81)]
        d = ImageDraw.Draw(img); d.line(pts, fill=RED, width=9, joint="curve")
        d.ellipse([pts[-1][0] - 16, pts[-1][1] - 16, pts[-1][0] + 16, pts[-1][1] + 16], fill=RED, outline=PURE, width=3)
        st = Image.new("RGBA", (300, 120), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([5, 5, 295, 115], 24, fill=RED + (255,)); sd.text((150, 60), "-57%", font=F(ANTON, 80), fill=PURE + (255,), anchor="mm")
        st = st.rotate(-8, expand=True, resample=Image.BICUBIC); img.alpha_composite(st, (int(cx - 30 - st.width / 2), int(cy + 150 - st.height / 2)))
    elif cv.get("art") == "repo":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, CARD, outline=RED, width=5)
        ctext(img, (cx, cy - 170), "REPO RATE", F(ANTON, 52), WHITE)
        ctext(img, (cx, cy - 75), "5.50%", F(ANTON, 70), MUTED)
        d = ImageDraw.Draw(img); d.polygon([(cx, cy - 25), (cx - 40, cy + 15), (cx + 40, cy + 15)], fill=RED)
        glow_text(img, (cx, cy + 95), "6.00%", F(ANTON, 120), RED, RED, 8)
        rrect(img, (cx - 150, cy + 170, cx + 150, cy + 225), 26, RED)
        ctext(img, (cx, cy + 198), "+0.50% HIKE", F(ANTON, 40), PURE)
    elif cv.get("art") == "goldloan":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, CARD, outline=RED, width=5)
        _necklace(img, cx, cy - 150, 1.0, GOLD)
        rrect(img, (cx - 170, cy - 20, cx + 170, cy + 200), 16, PAGE, outline=LINE, width=3)
        ctext(img, (cx, cy + 20), "AUCTION NOTICE", F(ANTON, 40), INK)
        d = ImageDraw.Draw(img)
        for k in range(3): d.rounded_rectangle([cx - 140, cy + 60 + k * 30, cx + 100 - k * 40, cy + 72 + k * 30], 6, fill=(205, 205, 215))
        st = Image.new("RGBA", (320, 110), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([5, 5, 315, 105], 22, fill=RED + (255,)); sd.text((160, 55), "-30% GOLD", font=F(ANTON, 60), fill=PURE + (255,), anchor="mm")
        st = st.rotate(-8, expand=True, resample=Image.BICUBIC); img.alpha_composite(st, (int(cx + 20 - st.width / 2), int(cy + 175 - st.height / 2)))
    elif cv.get("art") == "levels":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, CARD, outline=GOLD, width=5)
        ctext(img, (cx, cy - 190), "NIFTY 50", F(ANTON, 46), WHITE)
        for k, (lab, col) in enumerate([(a, {"R": RED, "S": GREEN, "C": INK}[b]) for a, b in cv.get("ladder", [["R 26,000", "R"], ["R 25,800", "R"], ["25,699", "C"], ["S 25,500", "S"], ["S 25,300", "S"]])]):
            y = cy - 110 + k * 75
            rrect(img, (cx - 170, y - 28, cx + 170, y + 28), 14, col)
            ctext(img, (cx, y), lab, F(ANTON, 38), PURE)
    elif cv.get("art") == "fomcdesk":
        d = ImageDraw.Draw(img)
        rrect(img, (cx - 220, cy - 240, cx + 220, cy + 240), 30, NAVY)
        ctext(img, (cx, cy - 190), "FED RATE", F(ANTON, 40), GOLD)
        for k, (r_, col) in enumerate((("3.50-3.75", (60, 76, 130)), ("3.75-4.00", (90, 100, 150)), ("4.00-4.25", RED))):
            x0 = cx - 190 + k * 128; yt = cy + 40 - k * 70
            rrect(img, (x0, yt, x0 + 120, cy + 90), 10, col); ctext(img, (x0 + 60, yt + 28), r_, F(ANTON, 24), PURE)
        _tri(d, cx - 175, cy + 170, 26, False, RED)
        ctext(img, (cx + 25, cy + 170), "NIFTY -0.94%", F(ANTON, 46), (255, 120, 120))
    elif cv.get("art") == "quitjob":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 40), 14, PAPER, outline=LINE, width=4)
        ctext(img, (cx, cy - 180), "RESIGNATION", F(ANTON, 40), (20, 22, 34))
        _redstamp(img, "RESIGNED", (cx, cy - 60), 9, 0, 60, -8)
        ctext(img, (cx, cy + 130), "3 MAHINE BAAD?", F(ANTON, 56), RED)
    elif cv.get("art") == "pnlflip":
        rrect(img, (cx - 220, cy - 210, cx + 220, cy - 40), 26, CARD, outline=GREEN, width=6)
        ctext(img, (cx, cy - 125), "+₹50,000", F(ANTON, 76), GREEN)
        ImageDraw.Draw(img).polygon([(cx - 30, cy - 10), (cx + 30, cy - 10), (cx, cy + 35)], fill=GOLD)
        rrect(img, (cx - 220, cy + 60, cx + 220, cy + 230), 26, CARD, outline=RED, width=6)
        ctext(img, (cx, cy + 145), "-₹2,00,000", F(ANTON, 70), RED)
    elif cv.get("art") == "rightlost":
        d = ImageDraw.Draw(img)
        rrect(img, (cx - 220, cy - 210, cx + 220, cy + 60), 26, CARD, outline=LINE, width=4)
        pts = [(cx - 190 + 380 * u, cy + 20 - 200 * u) for u in [i / 20 for i in range(21)]]
        d.line(pts, fill=GREEN, width=8)
        ctext(img, (cx, cy - 160), "SAHI PREDICTION", F(ANTON, 34), GREEN)
        ctext(img, (cx, cy + 140), "₹5L -> ₹80K", F(ANTON, 64), RED)
    elif cv.get("art") == "copytrade":
        rrect(img, (cx - 210, cy - 200, cx - 20, cy + 20), 26, CARD, outline=GOLD, width=6)
        ctext(img, (cx - 115, cy - 130), "EXPERT", F(ANTON, 34), GOLD); ctext(img, (cx - 115, cy - 60), "BUY", F(ANTON, 50), GREEN)
        rrect(img, (cx + 20, cy - 200, cx + 210, cy + 20), 26, CARD, outline=(42, 120, 214), width=6)
        ctext(img, (cx + 115, cy - 130), "AAP", F(ANTON, 34), (42, 120, 214)); ctext(img, (cx + 115, cy - 60), "COPY", F(ANTON, 50), GOLD)
        ctext(img, (cx, cy + 110), "KHATRA!", F(ANTON, 80), RED)
    elif cv.get("art") == "patstrat":
        rrect(img, (cx - 210, cy - 190, cx - 10, cy + 10), 26, CARD, outline=GOLD, width=6)
        ctext(img, (cx - 110, cy - 90), "PATIENCE", F(ANTON, 34), GOLD)
        rrect(img, (cx + 10, cy - 190, cx + 210, cy + 10), 26, CARD, outline=(42, 120, 214), width=6)
        ctext(img, (cx + 110, cy - 90), "STRATEGY", F(ANTON, 34), (42, 120, 214))
        ctext(img, (cx, cy + 110), "KAUN JEETEGA?", F(ANTON, 60), RED)
    elif cv.get("art") == "revenge":
        rrect(img, (cx - 210, cy - 200, cx - 10, cy - 20), 26, CARD, outline=RED, width=6)
        ctext(img, (cx - 110, cy - 145), "LOSS", F(ANTON, 36), RED); ctext(img, (cx - 110, cy - 80), "-₹2K", F(ANTON, 50), RED)
        rrect(img, (cx + 10, cy - 200, cx + 210, cy - 20), 26, CARD, outline=GOLD, width=6)
        ctext(img, (cx + 110, cy - 145), "NEXT", F(ANTON, 36), GOLD); ctext(img, (cx + 110, cy - 80), "QTY x2", F(ANTON, 46), GOLD)
        ctext(img, (cx, cy + 90), "BADLA?", F(ANTON, 90), RED)
    elif cv.get("art") == "tenk":
        for k in range(4):
            y = cy - 60 - k * 36
            rrect(img, (cx - 200, y - 60, cx + 200, y + 60), 14, (200, 225, 190), outline=(90, 130, 80), width=4)
        ctext(img, (cx, cy - 170), "₹10,000", F(ANTON, 76), (40, 70, 40))
        ctext(img, (cx, cy + 90), "PRACTICAL?", F(ANTON, 64), RED)
    elif cv.get("art") == "notrade":
        for k in range(5):
            x = cx - 200 + k * 100
            rrect(img, (x - 44, cy - 160, x + 44, cy - 40), 14, CARD, outline=LINE, width=3)
            ctext(img, (x, cy - 100), "0", F(ANTON, 60), MUTED)
        rrect(img, (cx - 200, cy + 10, cx + 200, cy + 110), 30, GREEN)
        ctext(img, (cx, cy + 60), "NO TRADE = OK", F(ANTON, 48), PURE)
    elif cv.get("art") == "overtrade":
        rrect(img, (cx - 200, cy - 200, cx + 200, cy + 60), 30, CARD, outline=RED, width=8)
        ctext(img, (cx, cy - 140), "AAJ KE TRADES", F(ANTON, 34), MUTED)
        ctext(img, (cx, cy - 40), "20", F(ANTON, 140), RED)
        ctext(img, (cx, cy + 140), "ACCOUNT LAAL", F(ANTON, 54), RED)
    elif cv.get("art") == "bigwin":
        rrect(img, (cx - 220, cy - 170, cx + 220, cy + 40), 34, CARD, outline=GREEN, width=8)
        ctext(img, (cx, cy - 70), "+₹50,000", F(ANTON, 90), GREEN)
        d = ImageDraw.Draw(img); d.line([(cx - 80, cy - 170), (cx - 30, cy - 80), (cx - 70, cy + 40)], fill=RED, width=8)
        ctext(img, (cx, cy + 130), "BAD HABITS", F(ANTON, 60), RED)
    elif cv.get("art") == "slhunt":
        d = ImageDraw.Draw(img)
        pts = [(cx - 220 + 440 * u, cy - 60 + (160 * (u / 0.45) if u < 0.45 else 160 - 360 * ((u - 0.45) / 0.55))) for u in [i / 40 for i in range(41)]]
        d.line(pts, fill=GOLD, width=10)
        for x in range(int(cx - 220), int(cx + 220), 40): d.line([(x, cy + 90), (x + 24, cy + 90)], fill=RED, width=6)
        ctext(img, (cx - 210, cy + 130), "STOP-LOSS", F(ANTON, 40), RED, "lm")
        _redstamp(img, "SL HIT", (cx - 60, cy + 210), 9, 0, 60, -6)
    elif cv.get("art") == "bookhold":
        rrect(img, (cx - 210, cy - 200, cx - 10, cy + 60), 26, CARD, outline=GREEN, width=6)
        ctext(img, (cx - 110, cy - 130), "PROFIT", F(ANTON, 40), GREEN); ctext(img, (cx - 110, cy - 40), "BOOK?", F(ANTON, 46), WHITE)
        rrect(img, (cx + 10, cy - 200, cx + 210, cy + 60), 26, CARD, outline=RED, width=6)
        ctext(img, (cx + 110, cy - 130), "LOSS", F(ANTON, 40), RED); ctext(img, (cx + 110, cy - 40), "HOLD?", F(ANTON, 46), WHITE)
        ctext(img, (cx, cy + 150), "VS", F(ANTON, 90), GOLD)
    elif cv.get("art") == "nineten":
        for k in range(10):
            x = cx - 180 + (k % 5) * 90; y = cy - 110 + (k // 5) * 160
            person(img, x, y, 0.62, RED if k < 9 else GREEN)
        ctext(img, (cx, cy + 210), "9/10 LOSS", F(ANTON, 64), RED)
    elif cv.get("art") == "tgtip":
        rrect(img, (cx - 200, cy - 250, cx + 200, cy + 250), 46, (25, 28, 40))
        rrect(img, (cx - 182, cy - 200, cx + 182, cy + 230), 26, (232, 240, 246))
        rrect(img, (cx - 182, cy - 200, cx + 182, cy - 140), 0, TGBLUE)
        ctext(img, (cx, cy - 170), "SME CALLS", F(ANTON, 34), PURE)
        rrect(img, (cx - 160, cy - 110, cx + 150, cy - 40), 20, PURE); ctext(img, (cx - 140, cy - 75), "BUY NOW 2X!", F(ANTON, 36), GREEN, "lm")
        rrect(img, (cx - 160, cy - 20, cx + 150, cy + 50), 20, PURE); ctext(img, (cx - 140, cy + 15), "Jaldi lo...", F(POPB, 30), (20, 22, 34), "lm")
        rrect(img, (cx - 170, cy + 90, cx + 170, cy + 200), 20, RED); ctext(img, (cx, cy + 145), "WO BECH RAHA THA", F(ANTON, 36), PURE)
    elif cv.get("art") == "tools30":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, CARD, outline=GOLD, width=6)
        ctext(img, (cx, cy - 120), "30", F(ANTON, 200), GOLD)
        ctext(img, (cx, cy + 20), "FREE TOOLS", F(ANTON, 56), WHITE)
        for k in range(12):
            r_, c = divmod(k, 4); x = cx - 170 + c * 88; y = cy + 75 + r_ * 50
            rrect(img, (x, y, x + 76, y + 40), 10, GREEN if (k % 3 == 0) else CARD2)
    elif cv.get("art") == "trade":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, CARD, outline=GOLD, width=6)
        _flag_in(img, cx - 180, cy - 200, 160, 108); _flag_us(img, cx + 20, cy - 200, 160, 108)
        ctext(img, (cx, cy - 20), "17%", F(ANTON, 130), GOLD)
        ctext(img, (cx, cy + 80), "US TARIFF", F(ANTON, 44), WHITE)
        rrect(img, (cx - 180, cy + 140, cx + 180, cy + 200), 18, GREEN)
        ctext(img, (cx, cy + 170), "DEAL SIGNED", F(ANTON, 40), PURE)
    elif cv.get("art") == "ipo":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, PAPER, outline=GOLD, width=6)
        ctext(img, (cx, cy - 150), "IPO", F(ANTON, 110), (20, 22, 34))
        ctext(img, (cx, cy - 50), "OYO · PRISM", F(ANTON, 54), RED)
        ctext(img, (cx, cy + 90), "₹12-13", F(ANTON, 100), GREEN)
        rrect(img, (cx - 180, cy + 160, cx + 180, cy + 215), 18, RED)
        ctext(img, (cx, cy + 187), "11-15 DEC", F(ANTON, 40), PURE)
    elif cv.get("art") == "rise":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 34, CARD, outline=GOLD, width=5)
        d = ImageDraw.Draw(img)
        for k in range(4):
            x0 = cx - 190 + k * 95; y0 = cy + 200 - (k + 1) * 85
            d.rounded_rectangle([x0, y0, x0 + 90, cy + 200], 10, fill=GOLD if k == 3 else CARD2)
        person(img, cx + 142, cy - 210, 0.9, RED, glow=True)
        ctext(img, (cx - 100, cy - 170), "1954", F(ANTON, 54), MUTED); ctext(img, (cx - 100, cy - 105), "1990", F(ANTON, 54), GOLD)
    elif cv.get("art") == "scam":
        rrect(img, (cx - 210, cy - 270, cx + 10, cy - 200), 18, MANILA_D)
        ctext(img, (cx - 100, cy - 236), "CASE FILE", F(ANTON, 32), (70, 46, 14))
        rrect(img, (cx - 210, cy - 220, cx + 210, cy + 240), 30, MANILA, outline=MANILA_D, width=5)
        ctext(img, (cx, cy - 120), "1992", F(ANTON, 130), (40, 30, 14))
        person(img, cx, cy + 80, 1.5, (60, 52, 44))
        ctext(img, (cx, cy + 20), "?", F(ANTON, 70), MANILA)
        rrect(img, (cx - 190, cy + 170, cx + 190, cy + 225), 16, RED)
        ctext(img, (cx, cy + 197), "₹4,024 CRORE", F(ANTON, 40), PURE)
    elif cv.get("art") == "fedgold":
        rrect(img, (cx - 210, cy - 240, cx + 210, cy + 240), 40, CARD, outline=RED, width=5)
        ctext(img, (cx, cy - 185), "US FED", F(ANTON, 60), RED)
        ctext(img, (cx, cy - 120), "12:30 AM IST", F(POPB, 34), WHITE)
        for k, (lab, col, up) in enumerate((("NIFTY", INK, None), ("SENSEX", INK, None), ("GOLD", GOLD, None))):
            y = cy - 40 + k * 85
            rrect(img, (cx - 170, y - 32, cx + 170, y + 32), 16, col)
            ctext(img, (cx - 20, y), lab, F(ANTON, 40), PURE)
            ctext(img, (cx + 120, y), "?", F(ANTON, 48), GOLD if col == INK else PURE)
        rrect(img, (cx - 150, cy + 190, cx + 150, cy + 232), 20, RED)
        ctext(img, (cx, cy + 211), "+0.25% HIKE?", F(ANTON, 30), PURE)
    elif cv.get("art") == "lock":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, CARD, outline=RED, width=5)
        _padlock(img, cx, cy - 40, 0.6, RED, 1.0)
        ctext(img, (cx, cy + 165), "₹22,495 Cr", F(ANTON, 58), RED)
    elif cv.get("art") == "journal":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, CARD, outline=GOLD, width=5)
        for k, lab in enumerate(["DATE", "SETUP", "PLAN", "RESULT", "EMOTION"]):
            y = cy - 185 + k * 82
            rrect(img, (cx - 170, y, cx + 10, y + 50), 25, GOLD)
            ctext(img, (cx - 80, y + 25), lab, F(POPB, 24), PURE)
            ImageDraw.Draw(img).line([(cx + 30, y + 40), (cx + 170, y + 40)], fill=LINE, width=4)
    elif cv.get("art") == "tiles":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, CARD, outline=LINE, width=4)
        for k, r_ in enumerate("LWLLWLWLLW"):
            rr, c = divmod(k, 5); x = cx - 148 + c * 74; y = cy - 180 + rr * 150
            rrect(img, (x - 30, y, x + 30, y + 120), 12, GREEN if r_ == "W" else RED)
            ctext(img, (x, y + 60), "W" if r_ == "W" else "L", F(ANTON, 44), PURE)
        ctext(img, (cx, cy + 170), "+₹6,000", F(ANTON, 64), GREEN)
    elif cv.get("art") == "doubling":
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, CARD, outline=LINE, width=4)
        vals = [1, 2, 4, 8, 16]; d = ImageDraw.Draw(img); base = cy + 120
        for k, v in enumerate(vals):
            x = cx - 150 + k * 75; h = v / 16 * 250
            d.rounded_rectangle([x - 28, base - h, x + 28, base], 10, fill=RED if k == 4 else (230, 120, 90))
            ctext(img, (x, base - h - 22), f"{v}K", F(POPB, 26), RED)
        ctext(img, (cx, cy + 175), "−₹31,000", F(ANTON, 64), RED)
    elif cv.get("art") == "levels":
        rrect(img, (cx - 210, 990, cx + 210, 1470), 34, CARD, outline=GOLD, width=5)
        y = 1024
        for nm, rows in cv["levels"]:
            ctext(img, (cx, y), nm, F(ANTON, 38), GOLD); y += 44
            for lab, v in rows:
                col = RED if lab[0] == "R" else GREEN
                rrect(img, (cx - 180, y - 17, cx - 104, y + 17), 17, col); ctext(img, (cx - 142, y), lab, F(POPB, 22), PILLTXT)
                ctext(img, (cx + 180, y), _fmt_lv(v), F(ANTON, 38), WHITE, "rm"); y += 42
            y += 18
    else:
        rrect(img, (cx - 200, cy - 230, cx + 200, cy + 230), 34, PAGE, outline=LINE, width=4)
        rrect(img, (cx - 200, cy - 230, cx + 200, cy - 140), 34, RED)
        ImageDraw.Draw(img).rectangle([cx - 200, cy - 170, cx + 200, cy - 140], fill=RED)
        ctext(img, (cx, cy - 185), "हर महीने", F(POPB, 40), PURE)
        ctext(img, (cx, cy + 40), "5", F(ANTON, 300), INK)
    # face card right (uncut photo, rounded)
    im = Image.open(os.path.join(ROOT, sp.s.get("face", "assets/face_original.png"))).convert("RGBA")
    fw = 440; fh = int(im.height * fw / im.width); im = im.resize((fw, fh), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], 40, fill=255); im.putalpha(m)
    rrect(img, (560 - 10, 1000 - 10, 560 + fw + 10, 1000 + fh + 10), 46, GOLD)
    img.alpha_composite(im, (560, 1000))
    ctext(img, (W / 2, 1610), cv["foot"], F(POPB, 34), MUTED)
    ctext(img, (W / 2, 1680), "TheSDTrader · Educational · Not advice · Not SEBI registered", F(POPM, 26), MUTED)
    img.convert("RGB").save(out, quality=92)


def main():
    folder, mode = sys.argv[1], sys.argv[2]
    sp = Spec(folder)
    if mode == "frame":
        for tv in sys.argv[3].split(","):
            frame(float(tv), sp).save(os.path.join(sp.dir, f"_f_{tv}.png"))
        print("total", round(sp.total, 2)); return
    if mode == "cover":
        cover(sp, os.path.join(sp.dir, "cover.jpg")); return
    aud = os.path.join(sp.dir, "_audio.wav"); build_audio(sp, aud)
    n = int(sp.total * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", aud, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "5500k", "-bufsize", "11M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", os.path.join(sp.dir, "video.mp4")], stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=_init, initargs=(folder,)) as pool:
        for k, b in enumerate(pool.imap(_render, range(n), chunksize=8)):
            enc.stdin.write(b)
            if k % 300 == 0: print(f"{k / FPS:.1f}s / {sp.total:.1f}s", flush=True)
    enc.stdin.close(); enc.wait(); print("wrote video.mp4", round(sp.total, 2))


if __name__ == "__main__":
    _SP = None
    main()
