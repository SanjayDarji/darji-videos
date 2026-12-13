import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-500 500-600 600-1000 1000-1200 1200-1800 1800-2200 2200-2400 2600-3200 3200-4100 4100-4500 4500-4900 5100-5300 5300-5800 5800-7500 7500-7600 7600-7800 7800-8200 8300-8400 8400-8800 8800-8900 8900-9100",
2: "100-200 200-700 700-800 800-1000 1000-1800 1800-2200 2200-2400 2400-2800 2800-2900 3300-3600 3600-4100 4100-4200 4600-4800 4800-5200 5200-5800 5800-6000 6000-6400 6400-6500",
3: "100-600 600-700 700-1100 1700-2300 2600-3500 3500-3800 3800-5500 5500-6000 6600-7100 7500-7800 7800-9400 9500-9700 9700-11000 11000-11200 11200-11600",
4: "100-500 500-600 600-1100 1600-3100 3100-3200 3200-3400 3400-3800 4200-4300 4300-5600 5600-5800 5800-6100 6100-6400 6400-6800 6800-6900 7500-7600 7600-9600 9600-9900 10200-10300 10300-10800 10800-11000 11000-11400 11400-11500",
5: "200-600 600-900 1300-1700 1700-1800 1800-2300 2300-3800 4500-5000 5200-6800 6800-7200 7200-7400 8000-8500 8900-10700 10900-11400 11400-11600 11600-12100 12300-12600 12600-13000",
6: "100-300 300-700 700-1000 1000-1400 1500-2200 2200-2600 2600-2700 2700-3200 3200-3300 3300-3700 4200-4800 5100-5400 5400-5600 6200-6600 7100-7500 7500-7800 7800-8200 8300-8600 8600-9100 9100-9500 9500-9800 9900-11500 11500-11800 11800-12000 12000-12400 12400-12700",
7: "100-500 600-1000 1000-1100 1100-1500 1800-2000 2400-3000 3000-3100 3100-3500 3500-3600 3600-4500 4500-5000 5600-6000 6200-6600 6600-6800 7100-7500 7500-7700",
8: "100-500 500-800 1100-1300 1300-1700 1700-1800 1800-2200 2200-2400 3000-3300 3300-3600 3600-3800 3800-4200 4200-4400 5000-5200 5200-5600 5600-6000 6000-6300 6300-6600 6800-7000 7000-7300 7300-8000 8000-8100",
}
W = {
1: "Friday को market ने ज़बरदस्त वापसी की! Sensex 765 points उछला, और Nifty 25,922 पर बंद हुआ। अब Monday को क्या?",
2: "पर Nifty के लिए 26,000 सबसे बड़ी दीवार है। पूरे December में, ये zone बार-बार रोक चुका है।",
3: "Nifty के levels। ऊपर, 26,000 से 26,150 रुकावट। नीचे, पहले 25,800, फिर 25,500 बड़ा support।",
4: "Analysts के मुताबिक, 26,150 के ऊपर टिका, तो 26,300 का रास्ता खुल सकता है। और 25,550 टूटा, तो कमज़ोरी बढ़ सकती है।",
5: "Sensex में, Friday का close 84,605। ऊपर, 86,160 पुराना peak। नीचे, 83,840, गुरुवार का close, अहम support।",
6: "इस हफ़्ते नज़र रखो। पहला, Monday को महँगाई का data। दूसरा, crude oil। तीसरा, FII की selling, पिछले हफ़्ते उन्होंने करीब ₹1,593 करोड़ के shares बेचे।",
7: "Poll। Monday को Nifty? A: 26,000 के पार। B: वापस गिरावट। C: Range में। Comment करो।",
8: "Save करो, और दोस्त को Send करो। Follow करो TheSDTrader _ _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
}
words = {}
for k in R:
    ts = [tuple(int(v) for v in p.split("-")) for p in R[k].split()]
    toks = W[k].split()
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    words[k] = [["" if x == "_" else x, a / 1000, max(b, a + 80) / 1000] for x, (a, b) in zip(toks, ts)]
HL = ["ज़बरदस्त", "765", "25,922", "26,000", "दीवार", "26,150", "25,800,", "25,500", "26,300", "25,550", "84,605।", "86,160", "83,840,", "महँगाई", "crude", "FII", "₹1,593", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="levelopen", tag="MONDAY · 14 DEC", close_word=13, open_word=7, close_lab="NIFTY · FRIDAY CLOSE", close_val=25921.80, box_lab="SENSEX RALLY", box_val="+765 pts", box_sub="84,605.19 (+0.91%) · banks & auto aage"),
 dict(type="wallbounce", tag="NIFTY vs 26,000", nifty_word=1, sensex_word=2, wall_word=4, fail_word=14, cards=[["NIFTY 50", "25,922", "+202 pts (+0.79%)", "G", 0], ["SENSEX", "84,605", "+765 pts (+0.91%)", "G", 0]], wall_lab="NIFTY 26,000 WALL", fail_lab="पूरे DEC REJECT!"),
 dict(type="idxladder", title="NIFTY 50 · 14 DEC", lo=25300, hi=26450, close=25922, wob=10, levels=[[26150, "R", 6], [26000, "R", 4], [25800, "S", 10], [25500, "S", 12]], src="Levels: Kotak Securities, Master Capital, Liquide · 11 Dec close"),
 dict(type="ifthen", up_word=3, upt_word=8, dn_word=15, dnt_word=18, now="25,922", texts=["26,150 के ऊपर टिका", "तो 26,300 का रास्ता", "25,550 टूटा", "तो कमज़ोरी बढ़ेगी"], src="Analysts' views (Moneycontrol, CNBC-TV18) · not a call"),
 dict(type="idxladder", title="SENSEX · 14 DEC", lo=83300, hi=86600, close=84605, wob=40, levels=[[86160, "R", 7], [83840, "S", 11]], src="Ref: previous peak zone (PL) & 10 Dec close"),
 dict(type="watchout", title="इस हफ़्ते देखो", fii_word=5, fed_word=11, shock_word=14, chips=[["WPI DATA", "Monday: महँगाई के आँकड़े", "N"], ["BRENT ~$85", "Crude गिरा, थोड़ी राहत", "G"]], shock_lab="FII SOLD ₹1,593 CR"),
 dict(type="poll", head="POLL", q="Monday को Nifty?", opts=[["A", "26,000 के पार", 4], ["B", "वापस गिरावट", 8], ["C", "Range में", 11]], ask_word=14, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 5], ["FOLLOW", 7]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Levels are analysts' views · Not a buy/sell call", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="LEVELS · MONDAY", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="MONDAY · 14 DEC", l1="26,000 KI", l2="DEEWAR", hook="Nifty + Sensex levels · इस हफ़्ते क्या?", foot="Analysts' levels · Educational only · Not a call", art="levels", ladder=[["R 26,150", "R"], ["R 26,000", "R"], ["25,922", "C"], ["S 25,800", "S"], ["S 25,500", "S"]]))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
