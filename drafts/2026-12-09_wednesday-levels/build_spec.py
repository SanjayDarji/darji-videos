import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-600 600-800 800-1200 1900-2200 2200-2500 2500-4100 4100-4300 4300-4500 4500-4900 5200-5400 5400-5900 5900-7400 7400-7500 8200-8600 8600-8900 8900-9600 9600-9700 9700-9900 9900-10100 10100-10300 10300-10600",
2: "100-500 500-600 600-1000 1300-2500 2500-2800 2800-3200 3700-3900 3900-5000 6000-6400 6700-8000 8500-8600 8600-9800 9800-9900 9900-11000 11000-11200 11200-11400",
3: "100-500 500-600 600-1100 1500-2700 2700-2800 2800-3000 3000-3400 3600-3800 3800-5000 5000-5100 5100-5400 5400-5700 5700-5900 5900-6300 6300-6350 7200-7300 7300-8800 8800-9400 9500-9600 9600-10700 10700-10900 10900-11200 11200-11500 11500-11600",
4: "200-700 700-800 800-1300 1500-2400 2400-2600 2600-3000 3700-4200 4500-5400 5400-5800 5800-6200 6200-6600 6600-6700",
5: "100-300 300-500 500-900 1200-1700 1700-1800 1800-2200 2200-2300 2300-2800 2800-3100 3100-3200 3200-3700 3700-4000 4000-4400 4700-5000 5000-5200 5200-5600 5600-5800 5800-5900 5900-6100 6100-6600 6600-6700",
6: "100-600 600-700 700-1000 1000-1300 1300-1600 1600-1900 1900-2000 2000-2300 2300-2500 2500-2700 3600-4000 4200-4700 4700-5100 5100-5500 5500-5900 6300-6800 7100-7600 7600-7650 7650-8000 8000-8400 8400-8500 8500-8800 9200-9800 10000-10300 10300-10400 10400-10600 10600-10900 10900-11200 11200-11400 11400-11600 11600-11800",
7: "100-500 700-900 900-1300 1300-2000 2000-2100 2100-2300 2300-2500 2500-2900 3100-3400 3500-4000 4100-4400 4600-5100 5200-5600 5700-6100 6100-6300 6500-6800 6800-7000",
8: "100-400 400-800 1000-1200 1200-1600 1600-1900 1900-2100 2100-2400 2400-2700 3100-3500 3500-3700 3700-4200 4200-4600 4900-5100 5100-5500 5500-5900 5900-6200 6200-6400 6600-6700 6700-7000 7000-7600 7600-7700",
}
W = {
1: "Wednesday के levels! आज Nifty 25,935 पर बंद हुआ, और Sensex 84,407 पर। Nifty फिर 26,000 के ऊपर टिक नहीं पाया।",
2: "Nifty में ऊपर, 26,100 बड़ी रुकावट, फिर 26,200। नीचे, 25,800, फिर 25,600 से 25,700 का zone।",
3: "Analysts के मुताबिक, 26,100 के ऊपर टिका, तो 26,200 की तरफ़ रास्ता खुल सकता है। और 25,770 टूटा, तो 25,600 तक फिसल सकता है।",
4: "Sensex में ऊपर, 85,000 बड़ी रुकावट। नीचे, 84,000 सबसे ज़रूरी support है।",
5: "कल ध्यान रखो, अमेरिका के Fed का फ़ैसला भारत में गुरुवार सुबह आएगा। उससे पहले market range में रह सकता है।",
6: "अमेरिका के Fed जैसे बड़े event से पहले क्या करें? पहला, overnight position छोटी रखो। दूसरा, options में महंगे premium से बचो। तीसरा, news के बाद पहली candle पर मत कूदो।",
7: "Poll। कल Nifty 26,000 के ऊपर बंद होगा? A: हाँ। B: नहीं। C: Range में। Comment करो।",
8: "Save करो, और trader दोस्त को Send करो। Follow करो TheSDTrader _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
}
words = {}
for k in R:
    ts = [tuple(int(v) for v in p.split("-")) for p in R[k].split()]
    toks = W[k].split()
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    out = []; last = 0
    for x, (a, b) in zip(toks, ts):
        a = max(a, last); b = max(b, a + 80); last = a
        out.append(["" if x == "_" else x, a / 1000, b / 1000])
    words[k] = out
HL = ["25,935", "84,407", "26,000", "26,100", "26,200।", "26,200", "25,800,", "zone।", "25,770", "25,600", "85,000", "84,000", "Fed", "गुरुवार", "range", "overnight", "premium", "candle", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="wallbounce", tag="WEDNESDAY · 9 DEC", nifty_word=5, sensex_word=11, wall_word=15, fail_word=19, cards=[["NIFTY 50", "25,935", "+14 pts (+0.05%)", "G", 0], ["SENSEX", "84,407", "-71 pts (-0.08%)", "R", 0]], wall_lab="NIFTY 26,000 WALL", fail_lab="फिर REJECT!"),
 dict(type="idxladder", title="NIFTY 50 · 9 DEC", lo=25450, hi=26300, close=25935, wob=10, levels=[[26100, "R", 3], [26200, "R", 7], [25800, "S", 9], [25650, "S", 11]], src="Levels: SBI Securities, Angel One, IANS notes, 8 Dec"),
 dict(type="ifthen", up_word=3, upt_word=8, dn_word=16, dnt_word=19, now="25,935", texts=["26,100 के ऊपर टिका", "तो 26,200 की तरफ़", "25,770 टूटा", "तो 25,600 तक"], src="Analysts' views (SBI Securities, Angel One, IANS) · not a call"),
 dict(type="idxladder", title="SENSEX · 9 DEC", lo=83400, hi=85500, close=84407, wob=40, levels=[[85000, "R", 3], [84000, "S", 7]], src="Levels: market notes (The Open Press), 8 Dec"),
 dict(type="watchout", title="कल ध्यान रखो", fii_word=5, fed_word=11, shock_word=16, chips=[["US FED", "फ़ैसला भारत में गुरुवार सुबह", "G"], ["RANGE DAY?", "Event से पहले चाल धीमी", "R"]], shock_lab="EVENT RISK AHEAD"),
 dict(type="toggles", title="BIG EVENT RULES", label="RULE", rows=[["Overnight छोटी", "Event से पहले position size कम", 10], ["महंगा premium नहीं", "Event से पहले options महंगे होते हैं", 15], ["पहली candle नहीं", "News के बाद जल्दबाज़ी नहीं", 22]]),
 dict(type="poll", head="POLL", q="कल Nifty 26,000 के ऊपर बंद होगा?", opts=[["A", "हाँ", 8], ["B", "नहीं", 10], ["C", "Range में", 12]], ask_word=15, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 6], ["FOLLOW", 8]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Levels are analysts' views · Not a buy/sell call", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · LEVELS", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="WEDNESDAY · 9 DEC", l1="NIFTY & SENSEX", l2="LEVELS", hook="26,000 फिर reject · Fed से पहले", foot="Analysts' levels · Educational only · Not a call", art="levels", ladder=[["R 26,100", "R"], ["25,935", "C"], ["S 25,800", "S"], ["SX R 85,000", "R"], ["SX S 84,000", "S"]]))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
