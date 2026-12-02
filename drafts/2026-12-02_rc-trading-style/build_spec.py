import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
T = {
1: [(100,500),(500,900),(900,1000),(1000,1300),(1300,1700),(1700,1800),(1800,2100),(2100,2500),(2500,2700),(2700,2800),(2800,3100),(3400,3600),(3600,3800),(3800,3900),(3900,4200),(4900,5200),(5200,5600),(5600,6000),(6000,6300),(6500,6800),(6800,7200),(7200,7600),(7600,7700)],
2: [(200,600),(600,800),(800,1200),(1200,1500),(1500,1700),(2100,2400),(2400,2500),(2500,3000),(3000,3100),(3100,3500),(3500,3900),(3900,4100),(4100,4400),(4400,4600),(5000,5600),(5600,5900),(5900,6000),(6000,6200)],
3: [(100,400),(400,600),(600,900),(900,1200),(1200,1400),(1800,2300),(2600,3000),(3000,3100),(3100,3500),(3500,3800),(4000,4500),(4800,5100),(5100,5300),(5300,5600),(5600,5800),(5800,6100),(6800,6900),(6900,7400),(7600,7800),(7800,8000),(8000,8100),(8100,8300),(8300,8600),(8600,8700)],
4: [(200,700),(700,800),(800,1200),(1200,1400),(1400,1700),(1700,2000),(2000,2400),(2800,3300),(3300,3500),(3500,3800),(3800,3900),(3900,4200),(4200,4600),(5400,5600),(5600,5900),(5900,6000),(6000,6500),(6500,6700),(6700,7000),(7000,7300)],
5: [(100,400),(400,800),(800,1000),(1200,1300),(1300,1800),(1800,2000),(2000,2500),(2500,2800),(2800,3200),(3200,3300),(3300,3600),(3600,3800),(3800,4200),(4600,5000),(5000,5400),(5500,5700),(5700,6100),(6100,6200),(6200,6600),(6600,6900),(6900,7200),(7200,7400)],
6: [(100,700),(700,900),(900,1200),(1200,1400),(1700,2000),(2200,2800),(3000,3400),(3600,4200),(4500,5000),(5100,5600),(5700,6000),(6000,6300)],
7: [(100,400),(400,800),(1000,1100),(1100,1200),(1200,1500),(1500,1600),(1600,2000),(2000,2300),(2300,2400),(2400,2700),(2700,2800),(2800,3200),(3200,3600),(3600,3900),(3900,4000),(4800,5100),(5100,5200),(5200,5600),(5600,6000),(6300,6500),(6500,6800),(6800,7200),(7200,7600),(7600,7900),(7900,8100),(8100,8400),(8400,8900),(8900,9000)],
}
W = {
1: "दिनभर screen के सामने बैठकर 1 minute candles देख रहे हो, और फिर भी loss? शायद problem strategy नहीं, आपका trading style है।",
2: "SEBI की intraday study में, साल में 500 से ज़्यादा trades करने वालों में, 80% loss में थे।",
3: "Trading के तीन style हैं। Scalper, seconds से minutes तक। Intraday, उसी दिन buy और sell। और Swing, कुछ दिन से कुछ हफ़्ते तक।",
4: "Scalping में पूरा दिन screen focus चाहिए। Intraday में चार से पाँच घंटे। और Swing में काफ़ी कम screen time।",
5: "Office जाते हो? तो scalping और intraday आपके lifestyle से match नहीं करते। Style गलत, तो stress और गलतियाँ दोनों बढ़ते हैं।",
6: "Poll, आप कौन हो? A: Scalper, B: Intraday, C: Swing। Comment करो।",
7: "Save करो और उस दोस्त को Send करो जो office में बैठकर scalping करता है। Follow _ TheSDTrader _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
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
HL = ["loss?", "style", "80%", "गलत,", "stress"]
S = [
 dict(type="candlestorm", loss_word=14, strategy_word=17, style_word=21),
 dict(type="meter80", title="SEBI intraday study", n_word=7, pct_word=14, foot="Source: SEBI study, Jul 2024 · traders with 500+ trades/yr"),
 dict(type="styles3", title="Trading के 3 styles", s1=5, s2=10, s3=17),
 dict(type="screentime", title="कितना screen time चाहिए?", w1=2, w2=9, w3=16, foot="Approx · aapke setup par depend"),
 dict(type="office", title="Job + Scalping = ?", x_word=11, stress_word=16, mist_word=18),
 dict(type="poll", head="POLL", q="आप कौन हो?", opts=[["A", "Scalper", 5], ["B", "Intraday", 7], ["C", "Swing", 9]], ask_word=10, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 6], ["FOLLOW", 15]], notice_word=19, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Educational only · Not advice", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · DAY 18", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="REALITY CHECK · EP 18", l1="SCALPER vs", l2="SWING?", hook="कौन सा style तुम्हारा है?", foot="SEBI: 500+ trades/साल वालों में 80% loss", art="styles"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
