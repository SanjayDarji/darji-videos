import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-500 500-600 600-1100 1600-1800 1800-2300 2300-3000 3000-3300 3300-3800 3800-5300 5300-5400 5400-5700 5700-6100 6300-6500 6500-7600 7600-7700 7700-8200 8200-8400 8400-8700",
2: "200-400 400-800 1200-1300 1300-1900 1900-2300 2300-2600 2900-3000 3000-3300 3300-3700 3700-3900 3900-4200 4200-4500 4600-5100 5100-5200 5200-6600 6600-7000 7000-7300 7300-7600 7600-7700",
3: "100-500 500-600 600-1100 1200-2000 2000-2300 2300-2800 3100-3200 3200-4600 5300-5800 6000-7400 7500-7600 7600-9000 9000-9100 9100-10200 10200-10300 10300-10500",
4: "100-500 500-600 600-1300 1400-2100 2100-2200 2200-2500 2500-2900 3200-3300 3300-4900 4900-5000 5000-5200 5200-5500 5500-5700 5700-6100 6100-6150 7000-7100 7100-8200 8200-8600 8900-9000 9000-10200 10200-10400 10400-10600 10600-11000 11000-11100",
5: "100-400 400-800 800-1100 1100-2600 2600-2800 2800-3000 3000-3300 3500-3900 3900-5200 5400-5600 5600-6800 6800-7300 7700-8100 8100-8800 9200-9400 9400-10600 10600-11000",
6: "100-200 200-500 500-900 1100-1400 1400-1800 1800-2100 2100-2200 2200-3800 3800-4000 4000-4400 4400-4700 4800-5000 5000-5400 5400-5600 5600-5700 5700-6100 6100-6400 6400-6700 6700-7100 7200-7600 7600-7900 7900-8100 8100-8400 8400-8500 8500-8800 8800-8900",
7: "100-200 200-400 400-700 1300-1800 2000-2400 2400-2700 2700-2900 2900-3200 3200-3600 3600-3800 3800-4000 4700-5300 5500-5800 5800-6000 6000-6300 6300-6400 6400-6900 6900-7200 7200-7500 8000-8500 8700-9100 9100-9500 9800-10000 10000-10300 10300-10600 10800-11200",
8: "100-500 800-1000 1000-1300 1300-2000 2000-2300 2300-2700 3000-3300 3400-3800 4000-4200 4400-4900 5000-5400 5500-5800 5800-5900 5900-6300 6500-6800 6800-7000",
9: "100-400 400-800 1000-1200 1200-1600 1600-1900 1900-2100 2100-2400 2400-2700 3100-3500 3500-3700 3700-4200 4200-4600 4900-5100 5100-5500 5500-5900 5900-6200 6200-6400 6600-6700 6700-7000 7000-7600 7600-7700",
}
W = {
1: "Tuesday के levels! आज Nifty 222 points उछलकर 25,921 पर बंद हुआ, और 25,800 का resistance तोड़ दिया।",
2: "याद रखो, जो resistance टूटता है, वो अक्सर support बन जाता है। इसलिए कल 25,800 सबसे ज़रूरी level है।",
3: "Nifty में ऊपर, 26,000 बड़ी रुकावट, फिर 26,150। नीचे, 25,800, फिर 25,600 से 25,700 का zone।",
4: "Analysts के मुताबिक, 26,000 के ऊपर टिका, तो 26,150 की तरफ़ रास्ता खुल सकता है। और 25,800 टूटा, तो 25,600 तक फिसल सकता है।",
5: "Bank Nifty आज 64,266 पर बंद हुआ। ऊपर 64,800, फिर 65,200 रुकावट। नीचे 64,000, फिर 63,500 support।",
6: "कल ध्यान रखो, आज IT stocks में 4.6% की तेज़ी आई, और US Fed का फ़ैसला इसी हफ़्ते है। दोनों तरफ़ तेज़ moves आ सकते हैं।",
7: "तो करें क्या? पहला, gap opening पर पहले 15 minute रुको। दूसरा, Fed वाले हफ़्ते में position छोटी रखो। तीसरा, level टूटा, तो ego नहीं, exit।",
8: "Poll। कल Nifty 26,000 पार करेगा? A: हाँ। B: नहीं। C: Range में रहेगा। Comment करो।",
9: "Save करो, और trader दोस्त को Send करो। Follow करो TheSDTrader _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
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
HL = ["222", "25,921", "25,800", "support", "26,000", "26,150।", "26,150", "25,600", "zone।", "64,266", "64,800,", "65,200", "64,000,", "63,500", "4.6%", "Fed", "moves", "15", "ego", "exit।", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="levelopen", tag="TUESDAY · 8 DEC", close_word=8, open_word=13, close_lab="MONDAY CLOSE", close_val=25921.20, box_lab="25,800 RESISTANCE टूटा", box_val="+222 pts", box_sub="+0.87% · IT stocks led the rally"),
 dict(type="flip", break_word=4, flip_word=8, key_word=14, lvl="25,800"),
 dict(type="idxladder", title="NIFTY 50 · 8 DEC", lo=25450, hi=26250, close=25921, wob=10, levels=[[26000, "R", 3], [26150, "R", 7], [25800, "S", 9], [25650, "S", 11]], src="Levels: HDFC Securities, Religare, IANS market notes, 7 Dec"),
 dict(type="ifthen", up_word=3, upt_word=8, dn_word=16, dnt_word=19, now="25,921", texts=["26,000 के ऊपर टिका", "तो 26,150 की तरफ़", "25,800 टूटा", "तो 25,600-25,700 तक"], src="Analysts' views (HDFC Securities, Religare, IANS) · not a call"),
 dict(type="idxladder", title="BANK NIFTY · 8 DEC", lo=63200, hi=65500, close=64266, wob=30, levels=[[64800, "R", 8], [65200, "R", 10], [64000, "S", 13], [63500, "S", 15]], src="Levels: Liquide / Anand Rathi / Enrich Money notes"),
 dict(type="watchout", title="कल ध्यान रखो", fii_word=7, fed_word=13, shock_word=22, chips=[["IT +4.6%", "आज IT stocks ने rally lead की", "N"], ["US FED", "इसी हफ़्ते rate फ़ैसला", "G"]], shock_lab="BIG MOVES POSSIBLE"),
 dict(type="toggles", title="FED WEEK RULES", label="RULE", rows=[["15 MIN रुको", "Gap opening पर पहले 15 minute", 4], ["Position छोटी", "Fed वाले हफ़्ते में size कम", 12], ["Level टूटा = Exit", "Ego नहीं, plan follow", 20]]),
 dict(type="poll", head="POLL", q="कल Nifty 26,000 पार करेगा?", opts=[["A", "हाँ", 6], ["B", "नहीं", 8], ["C", "Range में रहेगा", 10]], ask_word=14, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 6], ["FOLLOW", 8]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Levels are analysts' views · Not a buy/sell call", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · LEVELS", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="TUESDAY · 8 DEC", l1="NIFTY LEVELS", l2="TOMORROW", hook="25,800 टूटा · अब support? · Bank Nifty", foot="Analysts' levels · Educational only · Not a call", art="levels", ladder=[["R 26,150", "R"], ["R 26,000", "R"], ["25,921", "C"], ["S 25,800", "S"], ["S 25,650", "S"]]))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
