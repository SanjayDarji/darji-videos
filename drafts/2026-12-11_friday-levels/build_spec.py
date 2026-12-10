import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-400 400-600 600-800 800-1400 1600-1800 1800-2200 2200-2800 3100-3400 3400-3900 3900-4600 4600-5000 5000-5300 5600-5800 5800-6200 6200-7800 7800-7900 7900-8100 8100-8300",
2: "100-600 600-800 800-1000 1000-1200 1200-1500 1500-3300 3300-3800 3800-4100 4100-4200 4200-4500 4500-5000 5000-5800 5800-6100 6500-6700 6700-7000 7000-7500 7700-8100 8100-8400 8400-8600 8600-8800 8800-9200 9200-9300 9300-9600",
3: "100-500 500-600 600-1000 1200-2300 2300-2400 2400-3100 3100-3500 4100-4600 4800-6000 6000-6100 6100-7200 7200-7400",
4: "200-600 600-700 700-1200 1500-1900 1900-2000 2000-2200 2200-2900 2900-3000 3000-3300 3300-3600 3600-4000 4000-4050 5100-5200 5200-6400 6400-7000 7200-7300 7300-8600 8600-8700 8700-9000 9000-9300 9300-9400",
5: "100-500 500-700 700-1100 1400-2700 2700-3100 3700-4200 4400-5100 5100-5300 5300-5700",
6: "100-500 500-600 600-800 800-1200 1500-1900 2200-2600 2600-3000 3000-3100 3100-3400 3400-3600 3600-3900 4200-4700 5100-5500 5500-5800 5800-5900 5900-6300 6300-6700 6900-7500 7700-8100 8100-8200 8200-8500 8500-9000 9000-9300 9300-9600",
7: "200-700 900-1200 1200-1300 1300-1700 2400-2800 2900-3500 3600-4200 4200-4400 4400-5000 5100-5600 5600-6100 6100-6300 6500-6800 6800-7000",
8: "100-400 400-800 1000-1200 1200-1600 1600-1900 1900-2100 2100-2400 2400-2700 3100-3500 3500-3700 3700-4200 4200-4600 4900-5100 5100-5500 5500-5900 5900-6200 6200-6400 6600-6700 6700-7000 7000-7600 7600-7700",
}
W = {
1: "Fed ने rate बढ़ाया, और market धड़ाम! आज Sensex 673 points गिरा, और Nifty 25,719 पर बंद हुआ।",
2: "अमेरिका के Fed ने rate 0.25% बढ़ाकर 4% से _ _ 4.25% किया। पर असली झटका, अगले साल दो और hike के संकेत।",
3: "Nifty में ऊपर, 25,900 से 26,000 रुकावट। नीचे, 25,600 से 25,500 support।",
4: "Analysts के मुताबिक, राहत के लिए 26,000 के ऊपर close ज़रूरी है। और 25,500 टूटा, तो 25,300 तक फिसल सकता है।",
5: "Sensex में ऊपर, 84,500 रुकावट। नीचे, 83,000 बड़ा support।",
6: "Friday को क्या करें? पहला, गिरते market में average मत करो। दूसरा, FII data पर नज़र रखो। तीसरा, weekend से पहले position हल्की रखो।",
7: "Poll। Friday को Nifty? A: वापसी। B: और गिरावट। C: Range में। Comment करो।",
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
HL = ["धड़ाम!", "673", "25,719", "0.25%", "4.25%", "झटका,", "दो", "25,900", "26,000", "25,600", "25,500", "25,300", "84,500", "83,000", "average", "FII", "weekend", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="levelopen", tag="FRIDAY · 11 DEC", close_word=14, open_word=9, close_lab="NIFTY · THURSDAY CLOSE", close_val=25719.45, box_red=True, box_lab="SENSEX CRASH", box_val="-673 pts", box_sub="83,839.77 (-0.80%) · सभी 16 sectors लाल"),
 dict(type="fedhike", hike_word=5, new_word=11, dots_word=20),
 dict(type="idxladder", title="NIFTY 50 · 11 DEC", lo=25200, hi=26150, close=25719, wob=10, levels=[[26000, "R", 5], [25900, "R", 3], [25550, "S", 8], [25300, "S", 10]], src="Levels: Livemint, IANS market notes · 10 Dec close"),
 dict(type="ifthen", up_word=6, upt_word=9, dn_word=13, dnt_word=16, now="25,719", texts=["26,000 के ऊपर close", "तो राहत की उम्मीद", "25,500 टूटा", "तो 25,300 तक"], src="Analysts' views (Livemint, IANS) · not a call"),
 dict(type="idxladder", title="SENSEX · 11 DEC", lo=82500, hi=85000, close=83840, wob=40, levels=[[84500, "R", 3], [83000, "S", 6]], src="Levels: prior close zone & option-chain OI data"),
 dict(type="toggles", title="FRIDAY RULES", label="RULE", rows=[["Average मत करो", "गिरते market में loss मत बढ़ाओ", 4], ["FII data देखो", "Foreign flows = direction का clue", 11], ["Weekend से पहले हल्का", "Friday को position size कम", 17]]),
 dict(type="poll", head="POLL", q="Friday को Nifty?", opts=[["A", "वापसी", 4], ["B", "और गिरावट", 6], ["C", "Range में", 9]], ask_word=12, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 6], ["FOLLOW", 8]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Levels are analysts' views · Not a buy/sell call", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · LEVELS", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="FRIDAY · 11 DEC", l1="FED SHOCK", l2="LEVELS", hook="Sensex -673 · अब आगे क्या?", foot="Analysts' levels · Educational only · Not a call", art="levels", ladder=[["R 26,000", "R"], ["R 25,900", "R"], ["25,719", "C"], ["S 25,500", "S"], ["SX S 83,000", "S"]]))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
