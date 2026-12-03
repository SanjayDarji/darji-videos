import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
# Word timings (ms) from Speko transcription (gemini) of voice/s1..s5.wav
T = {
1: [(100,700),(700,1200),(1200,1500),(1500,2000),(2000,2100),(2100,2400),(2700,3300),(3300,3500),(3500,4000),(4000,4100),(4100,4500),(4500,5000),(5200,5500),(5500,5800),(5800,6000),(7000,7200),(7200,7400),(7400,7700)],
2: [(100,400),(400,800),(1600,1800),(1800,2200),(2200,2400),(2400,2900),(3100,3500),(3500,3600),(3600,4000),(4000,4100),(4100,4400),(4400,4700),(4700,5100),(5600,6000),(6000,6200),(6200,7000),(7200,7800),(7800,8000),(8000,8300),(8900,9200),(9200,9400),(9400,9900),(10100,10600),(10600,10800),(10800,11200)],
3: [(100,200),(200,800),(1400,1700),(1700,2100),(2100,2300),(2600,3000),(3000,3500),(3500,3800),(3800,4200),(4500,4900),(4900,5300),(5300,5500),(5500,6000),(6300,6600),(6600,6800),(6800,7100),(7100,7200),(7200,7400)],
4: [(100,400),(400,900),(1100,1300),(1300,1600),(1600,1700),(1700,1900),(1900,2000),(2000,2300),(2300,2600),(2600,2900),(3100,3500),(3500,3700),(3700,3800),(3800,4200),(4200,4500),(4600,4900),(4900,5000),(5000,5300),(5300,5400),(5400,5900),(5900,6300),(6600,6700),(6700,7200),(7200,7400),(7400,7600),(7600,8000)],
5: [(100,400),(400,600),(600,800),(800,1200),(1200,1300),(1300,1600),(1800,2100),(2100,2400),(2400,2800),(2800,2900),(2900,3100),(3100,3400),(4100,4200),(4200,4500),(4500,5000),(5000,5300),(5300,5400),(5800,6000),(6000,6500),(6500,6700),(6700,7200),(7200,7500),(7600,8000),(8000,8300),(8300,8500)],
}
W = {
1: "कल शुक्रवार 4 दिसंबर के लिए Nifty और Sensex के reference levels एक नज़र में। Save कर लीजिए।",
2: "पहले Nifty। 3 दिसंबर के High, Low और Close पर pivot formula लगाया। ऊपर दो resistance R1 और R2, नीचे दो support S1 और S2।",
3: "अब Sensex। इसी formula से ऊपर R1 और R2, नीचे S1 और S2। हर level screen पर है।",
4: "याद रखिए, ये buy या sell के levels नहीं हैं। Level टूट भी सकता है। Level पर price का reaction देखिए और हमेशा stop loss रखिए।",
5: "रोज़ ऐसे ही levels के लिए _ TheSDTrader _ को follow कीजिए। हम SEBI रजिस्टर्ड नहीं हैं। यह जानकारी सिर्फ़ शैक्षणिक है, निवेश सलाह नहीं।",
}
words = {}
for k in T:
    toks = W[k].split(); ts = T[k]
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    out = []; last = 0
    for x, (a, b) in zip(toks, ts):
        a = max(a, last); b = max(b, a + 80); last = a
        out.append(["" if x == "_" else x, a / 1000, b / 1000])
    words[k] = out
HL = ["Nifty", "Sensex", "R1", "R2", "S1", "S2", "नहीं", "टूट", "stop", "loss"]

# 3 Dec 2026 daily High/Low/Close (Yahoo Finance ^NSEI, ^BSESN), standard floor pivots
def piv(h, l, c):
    p = (h + l + c) / 3
    return {"R2": p + (h - l), "R1": 2 * p - l, "P": p, "S1": 2 * p - h, "S2": p - (h - l)}
NIFTY = piv(25820.00, 25480.75, 25648.50)
SENSEX = piv(84176.95, 83001.21, 83367.37)
FOOT = "Pivot formula · 3 Dec 2026 H/L/C · NSE/BSE data via Yahoo Finance"
S = [
 dict(type="lvhook", kick="FRI · 4 DEC 2026", l1="कल के LEVELS", l2="NIFTY · SENSEX", idx_word=6, ref_word=10, save_word=15, stamp="SAVE करें"),
 dict(type="ladder", title="NIFTY 50", sub="3 Dec:  H 25,820 · L 25,481 · C 25,649", levels=NIFTY, foot=FOOT,
      words_at={"P": 10, "R1": 16, "R2": 18, "S1": 22, "S2": 24}),
 dict(type="ladder", title="SENSEX", sub="3 Dec:  H 84,177 · L 83,001 · C 83,367", levels=SENSEX, foot=FOOT,
      words_at={"P": 3, "R1": 6, "R2": 8, "S1": 10, "S2": 12}),
 dict(type="rules3", title="कैसे पढ़ें?", rows=[["Buy / Sell call नहीं", "सिर्फ़ formula से बने reference points", 3],
                                             ["Level टूट सकता है", "कोई level हमेशा नहीं टिकता", 11],
                                             ["Reaction + Stop loss", "level पर price क्या करता है, वो देखें", 19]]),
 dict(type="outro", cta=[["SAVE", 0], ["SHARE", 3], ["FOLLOW", 10]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Reference levels · not buy/sell calls · not advice", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REFERENCE LEVELS · 4 DEC", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="REFERENCE LEVELS · FRI 4 DEC", l1="कल के", l2="LEVELS", hook="Nifty · Sensex · 2R + 2S", foot="Pivot formula · reference only, not buy/sell",
                       art="levels", levels=[["NIFTY", [["R2", NIFTY["R2"]], ["R1", NIFTY["R1"]], ["S1", NIFTY["S1"]], ["S2", NIFTY["S2"]]]],
                                             ["SENSEX", [["R2", SENSEX["R2"]], ["R1", SENSEX["R1"]], ["S1", SENSEX["S1"]], ["S2", SENSEX["S2"]]]]]))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", {k: round(v) for k, v in NIFTY.items()}, {k: round(v) for k, v in SENSEX.items()})
