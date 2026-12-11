import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "100-400 400-700 700-1300 1300-1600 1600-1800 1800-2000 2400-2500 2500-2900 2900-3200 3200-3800 3800-4000 4500-4700 4700-5000 5200-5700 5700-6000 6000-6100 6100-6400 6400-6600 6600-7000 7000-7300 7300-7600 7600-7700",
2: "100-400 400-800 800-1200 1200-1800 1800-1900 1900-2500 3000-3300 3300-3600 3600-3700 3700-5400 5400-5900 6400-6600 6600-6900 6900-7000 7000-7300 7300-9400 9900-10400 10400-10700 10700-11200 11200-11400 11400-11700 11700-12100 12100-12300 12300-12800 12800-13400 13400-13800 13800-14000",
3: "100-300 300-600 1000-1400 1400-2800 2800-3100 3100-3300 3300-3500 3500-4000 4000-4400 4400-4700 4900-5100 5100-5500 5500-6000 6000-6200 6200-6600 6600-6800 6800-7100 7100-7300 8000-8100 8100-8400 8400-9900 9900-10500 10500-10900 10900-11300 11300-11400 11400-11700",
4: "100-500 500-900 1100-1800 1800-2200 2200-3000 3000-3100 3600-3800 3800-4800 4800-5000 5000-5400 5400-5600 5600-5900 5900-6600 6600-6900 6900-7200 7200-8200 8200-8500 8500-8600",
5: "100-500 500-800 1300-1700 1700-1800 1800-2200 2200-2300 2300-2600 2800-3200 3200-3400 3400-3800 3800-4000 4000-5700 5700-6100 6500-6700 6700-7100 7100-8100 8100-8400",
6: "200-500 500-900 1000-1400 1400-1500 1500-1900 2600-3000 3000-3100 3100-3300 3300-3800 3800-4100 4100-4200 4200-4600 4600-4700 4700-5000 5000-5300 5400-5800 5800-6200 6200-6500 6700-6900 6900-7400 7400-7800 7800-8000 8000-8300 8300-8600 8600-9000 9000-9200 9200-9300 9300-9600 9600-9700",
7: "100-600 600-800 1300-1600 1600-1800 1800-2100 2100-2300 2300-2900 2900-3200 3200-4700 4700-4900 4900-5200 5200-5400 5800-6200 6200-6400 6400-7600 7600-8000",
8: "100-200 200-400 400-800 1100-1600 1600-2000 2000-2400 2700-3000 3600-3900 3900-4200 5000-5300 5600-6000 6000-6400 6700-7100 7100-7300",
9: "100-500 500-800 1100-1300 1300-1700 1700-1800 1800-2200 2200-2400 3000-3300 3300-3600 3600-3800 3800-4200 4200-4400 5000-5200 5200-5600 5600-6000 6000-6300 6300-6600 6800-7000 7000-7300 7300-8000 8000-8100",
}
W = {
1: "OYO का IPO आज खुल गया, और share सिर्फ़ ₹13 का! पर रुको, apply करने से पहले ये 5 बातें जान लो।",
2: "Price band है, ₹12 से ₹13। एक lot में 1,153 shares, यानी कम से कम ₹14,989। IPO 15 दिसंबर तक खुला है, और listing 18 दिसंबर को।",
3: "पहली बात, issue ₹3,350 करोड़ का है, पूरा fresh issue। कोई पुराना investor अपने shares नहीं बेच रहा। और करीब ₹2,512 करोड़, कर्ज़ चुकाने में जाएंगे।",
4: "दूसरी बात, valuation लगभग ₹23,000 करोड़। ये 2024 की एक deal वाली valuation से करीब 48% कम है।",
5: "तीसरी बात, कंपनी अब profit में है। पिछले साल income करीब ₹9,698 करोड़, और profit ₹994 करोड़।",
6: "चौथी बात, risk भी समझो। कमाई का बड़ा हिस्सा India के बाहर से आता है, कर्ज़ ज़्यादा है, और latest profit में एक tax credit का भी हाथ है।",
7: "पाँचवीं बात, पहले दिन सुबह तक IPO सिर्फ़ 0.07 गुना भरा था। Retail में 0.18 गुना।",
8: "आप क्या करोगे? A: apply करेंगे। B: skip करेंगे। C: listing देखकर। Comment करो।",
9: "Save करो, और दोस्त को Send करो। Follow करो TheSDTrader _ _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
}
words = {}
for k in R:
    ts = [tuple(int(v) for v in p.split("-")) for p in R[k].split()]
    toks = W[k].split()
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    words[k] = [["" if x == "_" else x, a / 1000, max(b, a + 80) / 1000] for x, (a, b) in zip(toks, ts)]
HL = ["IPO", "₹13", "5", "₹12", "1,153", "₹14,989।", "18", "₹3,350", "fresh", "₹2,512", "कर्ज़", "₹23,000", "48%", "profit", "₹9,698", "₹994", "risk", "बाहर", "tax", "credit", "0.07", "0.18", "apply", "skip", "listing", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="ipoticket", price_word=9, wait_word=11, five_word=18),
 dict(type="ipodetails", rows=[["Price band", "₹12 - ₹13", 3], ["1 lot", "1,153 shares", 9], ["Min. investment", "₹14,989", 15]], cal_word=16),
 dict(type="moneysplit", issue_word=3, fresh_word=8, nosell_word=10, debt_word=19),
 dict(type="valdrop", val_word=2, deal_word=7, pct_word=15),
 dict(type="profitbars", profit_word=4, inc_word=9, p2_word=14),
 dict(type="risks", items=[["Kamai zyada videsh se", "US / Europe business bada hissa", 5], ["Karz zyada", "IPO ka 75% loan chukane me", 15], ["Profit me tax credit", "Deferred tax ne profit badhaya", 19]]),
 dict(type="subsmeter", all_word=6, ret_word=12),
 dict(type="poll", head="AAP KYA KAROGE?", q="OYO IPO?", opts=[["A", "Apply", 4], ["B", "Skip", 7], ["C", "Listing dekhkar", 10]], ask_word=12, ask="Comment me A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 5], ["FOLLOW", 7]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Not a recommendation to apply · Read the RHP", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="IPO ALERT", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="IPO ALERT · 11-15 DEC", l1="OYO IPO", l2="₹13 KA SHARE", hook="Apply se pehle ye 5 baatein", foot="Facts from RHP & news · Not a recommendation", art="ipo"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
