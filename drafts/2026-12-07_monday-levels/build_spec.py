import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-500 500-600 600-900 900-1300 1800-2100 2100-2500 2500-2600 2600-4200 4200-4300 4300-4600 4600-4800 4800-5200 5200-5400 5400-5800 5800-6200 6200-6500 6500-6600 6600-6800 6800-7000",
2: "100-500 500-600 600-1200 1300-2500 2500-2800 2800-3200 3200-3500 3600-3900 3900-4500 5400-5900 6100-7400 7400-7700 7700-8100 8100-8500 8500-8900 8900-9100 9100-9400 9400-9700 9700-11000",
3: "100-500 500-600 600-1100 1500-2500 2500-2600 2600-2900 2900-3400 3600-3700 3700-4400 4400-4500 4500-4800 4800-5100 5100-5200 5200-5600 5600-5700 6600-6700 6700-7900 7900-8400 8600-8700 8700-9800 9800-9900 9900-10300 10300-10600 10600-10700 10700-11100 11100-11200",
4: "200-600 600-800 800-1100 1100-1300 1300-2700 2700-2800 2800-3000 3000-3300 3600-3900 3900-4600 4600-4900 4900-5400 5700-6100 6100-7000 7100-7200 7200-7500 7500-8200 8200-8500",
5: "100-400 400-700 700-1000 1400-1800 1800-2000 2000-2500 2500-2800 3100-3300 3300-3600 3600-4000 4100-4500 4500-4700 4700-4800 4800-5200 5200-5300 5900-6300 6300-6400 6400-6800 6800-7100 7100-7200 7200-7600 7600-7700",
6: "100-500 500-800 800-1000 1000-1200 1900-2300 2500-2900 2900-3200 3200-3400 3400-3800 4000-4400 4400-4500 5200-5700 5900-6200 6200-6500 6500-6600 6600-6900 6900-7200 7400-7900 8000-8400 8400-8600 8600-8700 8700-9000 9000-9200 9200-9500 9500-9700",
7: "100-700 700-1000 1000-1300 1300-1500 1500-1800 1800-2200 2400-2800 3000-4100 4100-4200 4200-4700 4800-5300 5400-5800 5800-6000 6200-6800 6900-8100 8100-8200 8200-8600 8700-9100 9100-9200",
8: "100-400 400-800 1000-1200 1200-1600 1600-1900 1900-2100 2100-2400 2400-2700 3100-3500 3500-3700 3700-4200 4200-4600 4900-5100 5100-5500 5500-5900 5900-6200 6200-6400 6600-6700 6700-7000 7000-7600 7600-7700",
}
W = {
1: "Monday के levels तैयार! Nifty Friday को 25,699 पर बंद हुआ था, और आज हल्की तेज़ी के साथ खुला।",
2: "Nifty में ऊपर, 25,800 पहली रुकावट है, फिर 26,000। नीचे, 25,500 सबसे ज़रूरी support है, और उसके नीचे 25,300।",
3: "Analysts के मुताबिक, 25,800 के ऊपर टिका, तो 26,000 की तरफ़ रास्ता खुल सकता है। और 25,500 टूटा, तो 25,300 तक profit booking हो सकती है।",
4: "Bank Nifty Friday को 64,119 पर बंद हुआ। ऊपर 65,000 बड़ी रुकावट, नीचे 64,000, और फिर 63,000 support।",
5: "आज ध्यान रखो, FIIs की बिकवाली पर, और इसी हफ़्ते US Fed के फ़ैसले पर। News पर market झटके दे सकता है।",
6: "Levels कैसे use करें? पहला, level एक line नहीं, zone है। दूसरा, candle close का wait करो। तीसरा, stop loss के बिना कोई trade नहीं।",
7: "Poll। आज Nifty कहाँ बंद होगा? A: 25,800 के ऊपर। B: Range में। C: 25,500 के नीचे। Comment करो।",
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
HL = ["25,699", "25,800", "26,000।", "26,000", "25,500", "25,300।", "25,300", "64,119", "65,000", "64,000,", "63,000", "FIIs", "Fed", "झटके", "zone", "candle", "stop", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="levelopen", close_word=7, open_word=17),
 dict(type="idxladder", title="NIFTY 50 · LEVELS", lo=25150, hi=26150, close=25699, wob=12, levels=[[25800, "R", 3], [26000, "R", 8], [25500, "S", 10], [25300, "S", 18]], src="Levels: CNBC-TV18 / Samco / Anand Rathi analyst notes, 6-7 Dec"),
 dict(type="ifthen", up_word=3, upt_word=8, dn_word=16, dnt_word=19),
 dict(type="idxladder", title="BANK NIFTY · LEVELS", lo=62500, hi=65500, close=64119, wob=40, levels=[[65000, "R", 9], [64000, "S", 13], [63000, "S", 16]], src="Levels: Samco / Univest notes, 6-7 Dec"),
 dict(type="watchout", fii_word=3, fed_word=11, shock_word=18),
 dict(type="toggles", title="HOW TO USE LEVELS", label="RULE", rows=[["Level = ZONE", "Exact line नहीं, ±20-30 points का area", 4], ["Candle close का wait", "सिर्फ़ wick से decision नहीं", 11], ["Stop loss हमेशा", "SL के बिना कोई trade नहीं", 17]]),
 dict(type="poll", head="POLL", q="आज Nifty कहाँ बंद होगा?", opts=[["A", "25,800 के ऊपर", 6], ["B", "Range में", 10], ["C", "25,500 के नीचे", 13]], ask_word=17, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 6], ["FOLLOW", 8]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Levels are analysts' views · Not a buy/sell call", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · LEVELS", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="MONDAY · 7 DEC", l1="NIFTY LEVELS", l2="TODAY", hook="Support · Resistance · Bank Nifty", foot="Analysts' levels · Educational only · Not a call", art="levels"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
