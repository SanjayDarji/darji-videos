import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
T = {
1: [(100,400),(400,800),(800,900),(900,1400),(1500,1800),(1800,2100),(2100,2200),(2200,2500),(2500,2800),(3000,3300),(3300,3500),(3700,4100),(4500,4700),(4700,4900),(4900,5300),(5500,5700),(5700,5800),(5800,6100)],
2: [(200,500),(500,700),(700,1000),(1000,1200),(1500,1700),(1700,2100),(2100,2600),(2600,2900),(2900,3200),(3200,3500),(3500,3600),(3600,3900),(3900,4100),(4100,4500),(4500,4800),(4800,5300),(5600,5900),(5900,6000),(6000,6300),(6300,7400),(7500,7800),(7800,8000),(8000,8300),(8300,8600),(8600,8700),(9400,9800),(9800,10200),(10400,11000)],
3: [(100,600),(600,700),(700,900),(900,1500),(1700,2000),(2000,2400),(2400,2500),(2500,2800),(2800,3100),(3100,3500),(3500,3600),(4200,4600),(4600,5000),(5100,5200),(5200,5700),(5700,6000)],
4: [(100,500),(500,600),(600,900),(900,1300),(1300,1600),(1900,2400),(2400,2500),(2500,3000),(3500,3900),(3900,4000),(4000,4400),(5100,5500),(5900,6300),(6300,6700),(7000,7400),(7900,8500),(8800,9000),(9000,9600),(9800,10100),(10100,10500),(10500,10600),(10600,11000)],
5: [(100,400),(400,1000),(1000,1400),(1400,1800),(2200,2500),(2500,2800),(2800,2900),(2900,3200),(3200,3600),(3600,3900),(3900,4200),(4200,4400),(4900,5200),(5200,5700),(5700,6100),(6100,6300),(6300,6800),(6900,7200),(7200,8000),(8100,8300),(8300,8600),(8600,8800),(8800,8900),(8900,9200),(9200,9400)],
6: [(100,800),(800,1000),(1000,1200),(1200,1400),(1400,1800),(1800,2100),(2100,2200),(2800,3100),(3400,3800),(4000,4200),(4200,4600),(4900,5300),(5500,6200),(6400,6800),(6900,7200),(7200,7600),(7700,8100),(8100,8200)],
7: [(100,700),(700,900),(1100,1400),(1400,1900),(1900,2000),(2400,2700),(2700,3000),(3400,3600),(3600,3700),(3700,4000),(4000,4100),(4100,4400),(4400,4800),(4800,4900),(4900,5200),(5200,5500),(5500,6000),(6000,6400),(6400,6500),(7100,7400),(7400,7600),(7600,8000),(8000,8400),(8600,8900),(8900,9200),(9200,9700),(9700,10000),(10000,10200),(10500,10700),(10700,10900),(10900,11500),(11500,11600)],
}
W = {
1: "पिछले Tuesday का trade, किस logic पर लिया था? याद है? नहीं? तो वही गलती फिर से होगी।",
2: "SEBI की study में, जो traders लगातार दो साल loss में रहे और trading जारी रखी, उनमें से करीब 90% अगले साल फिर loss में। Same गलती, बार-बार।",
3: "Journal के बिना trading, बिना steering के car चलाने जैसा है। लिखोगे नहीं, तो सीखोगे नहीं।",
4: "Journal में पाँच चीज़ें लिखो। Date और stock। Setup का logic। Entry, stop loss, target। Result। और emotion, डर था या greed?",
5: "हर weekend, journal पढ़ो। गिनो कौन सी गलती सबसे ज़्यादा repeat हुई। Early exit, stop loss हटाना, या overtrading। बस उसी एक को fix करो।",
6: "Poll। क्या आप trade journal रखते हो? A: हाँ, हर trade। B: कभी-कभी। C: कभी नहीं। Comment करो।",
7: "Screenshot लो, यही template है। Save करो और उस दोस्त को Send करो जो वही गलती बार-बार करता है। Follow _ TheSDTrader _ हम SEBI registered नहीं हैं। यह सिर्फ़ educational है।",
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
HL = ["Tuesday", "नहीं?", "गलती", "90%", "बार-बार।", "steering", "नहीं,", "नहीं।", "emotion,", "fix", "Screenshot", "template", "TheSDTrader", "Save", "Send"]
G, O, R = [13, 159, 110], [190, 138, 46], [214, 60, 60]
S = [
 dict(type="recall", title="पिछले हफ़्ते के trades", tue_word=1, q_word=4, stamp_word=11, repeat_word=13),
 dict(type="loop", title="SEBI: Loss का loop", nodes=[["2 साल loss", 7, 300], ["फिर भी trading", 13, 780]], pct_word=19, again_word=25, claim="Same गलती, बार-बार", foot="SEBI trading-behaviour study · Aug 2026 · FY25–FY26"),
 dict(type="steer", kick="NO JOURNAL = NO STEERING", none_word=5, lines=[["लिखोगे नहीं", 11, 1080], ["तो सीखोगे नहीं", 13, 1200]]),
 dict(type="journal", title="Trade Journal · Template", rows=[["DATE · STOCK", "01 Dec · Stock ABC (उदाहरण)", 5], ["SETUP", "Breakout + volume", 8], ["PLAN", "Entry 120 · SL 110 · Target 140", 11], ["RESULT", "SL hit · −₹1,000", 15], ["EMOTION", "डर था या greed? सच लिखो", 17]], foot="Screenshot लो · हर trade के बाद 2 minute"),
 dict(type="tally", title="इस हफ़्ते की गलतियाँ (उदाहरण)", rows=[["Early exit (डर)", 7, 12], ["Stop loss हटाया", 4, 14], ["Overtrading", 5, 18]], fix_word=19, foot="Weekend review"),
 dict(type="poll", head="POLL", q="क्या आप trade journal रखते हो?", opts=[["A", "हाँ, हर trade", 8], ["B", "कभी-कभी", 12], ["C", "कभी नहीं", 14]], ask_word=16, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 5], ["SEND", 11], ["FOLLOW", 19]], notice_word=23, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Educational only · Not advice · Trading involves risk of loss", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · DAY 16", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="REALITY CHECK · EP 16", l1="NO JOURNAL?", l2="SAME MISTAKES", hook="पिछले Tuesday का trade याद है?", foot="SEBI: 2 साल loss + trading जारी = ~90% फिर loss", art="journal"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
