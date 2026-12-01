import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
T = {
1: [(100,400),(400,700),(700,1000),(1000,1300),(1300,1400),(2300,2400),(2400,2600),(2600,2800),(2800,2900),(2900,3200),(3200,3200),(3900,4700),(4700,4900),(4900,5400),(5400,5500),(5500,5900),(5900,6100),(6100,6300),(6300,8000),(8000,8300),(8300,8500),(8500,8600),(9500,9600),(9600,9800),(9800,10100),(10100,11700),(11700,12300),(12300,12500),(12500,12700),(12700,12800)],
2: [(200,400),(400,800),(800,1300),(1300,1800),(1800,2200),(2200,2800),(3000,3300),(3300,3600),(3600,4000),(4000,4200),(4200,4700),(5100,5400),(5400,6000),(6000,6400),(6400,6700),(6700,7000),(7000,7300),(7300,7600),(7600,7800),(7800,8200),(8200,8400),(8400,8600)],
3: [(200,400),(400,600),(1200,1600),(1600,1800),(1800,2000),(2000,2400),(2700,3000),(3000,3300),(3300,3600),(3600,4000),(4000,4300),(4400,4600),(4600,5000),(5100,5500),(5500,5600),(5600,6000),(6000,6800),(6800,7000),(7000,7200),(7200,7700),(7700,8100),(8400,8700),(8700,8900),(8900,9200),(9200,9400),(9400,9500),(9500,10000),(10000,10100)],
4: [(200,400),(400,600),(1000,1700),(1700,2000),(2000,2100),(2100,2400),(2400,2800),(2800,3300),(3300,3600),(3600,3900),(4000,4400),(4400,4600),(4600,4900),(4900,5000),(5000,5400),(5400,5700),(5700,6100),(6400,6700),(6700,7000),(7000,7200),(7200,7500),(7500,7800),(7800,7900),(8400,8500),(8500,9100),(9100,9200),(9200,9500),(9800,10200),(10200,10400),(10400,10900),(10900,11200)],
5: [(100,600),(600,800),(1300,1800),(1800,2000),(2000,2400),(2400,2600),(2600,3000),(3000,3300),(3300,3600),(3600,3700),(3700,4000),(4400,4600),(4600,4800),(4800,5100),(5100,5500),(5800,5900),(5900,6400),(6400,6500),(6500,6700),(6700,6800),(6800,7000),(7000,7200),(7200,7600),(7600,8000),(8000,8200),(8200,8500),(8500,8700),(8700,9000),(9000,9200)],
6: [(100,500),(800,900),(900,1100),(1100,1700),(1700,2000),(2000,2000),(2600,2800),(3100,3500),(3700,4000),(4300,4500),(4500,4900),(5100,5400),(5600,6200),(6200,6400),(6400,6600),(6800,7000),(7000,7200)],
7: [(200,500),(500,900),(1100,1300),(1300,1700),(1700,1800),(1800,2000),(2000,2400),(2400,2600),(2600,2900),(2900,3000),(3000,3300),(3300,3500),(4000,4400),(4400,4500),(4900,5000),(5000,5300),(5300,6200),(6200,6300),(6300,6600),(6600,6700),(7400,7700),(7700,7800),(7800,8200),(8200,8500),(8900,9100),(9100,9500),(9500,9900),(9900,10200),(10200,10500),(10500,10700),(10700,11000),(11000,11600),(11600,11700)],
}
W = {
1: "आपका demat account safe है? एक बार फिर से सोच लो। 2025 में Indians ने cyber fraud में ₹22,495 करोड़ गँवाए। _ और इसका करीब 76% investment frauds से। _",
2: "Fake trading apps, WhatsApp tips groups, और OTP माँगने वाले calls। याद रखो, आपका broker कभी आपका OTP या password नहीं माँगता।",
3: "Check एक। Login पर two factor। अगर आपका broker देता है, तो SMS OTP की जगह authenticator app वाला TOTP लगाओ। Code हर 30 second में बदलता है।",
4: "Check दो। DDPI broker को सिर्फ़ limited permission देता है, जैसे sell होने पर shares deliver करना। हर sale खुद approve करनी है? तो DDPI की जगह, TPIN से eDIS करो।",
5: "Check तीन। Depository के SMS और email alerts ध्यान से पढ़ो। कुछ भी अजीब दिखे, तो SEBI के rule से आप अपना trading account खुद freeze करा सकते हो।",
6: "Poll। क्या आपने TOTP लगाया है? A: हाँ। B: अभी नहीं। C: TOTP क्या है? Comment करो।",
7: "Save करो, और family में हर demat account वाले को Send करो। Fraud हो, तो तुरंत 1930 पर call करो। Follow _ TheSDTrader _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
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
HL = ["safe", "₹22,495", "76%", "OTP", "password", "TOTP", "DDPI", "eDIS", "freeze", "1930", "TheSDTrader", "Save", "Send", "नहीं"]
S = [
 dict(type="lock", kick="IS YOUR DEMAT SAFE?", count_word=18, pct_word=25),
 dict(type="chat", title="ये messages पहचानो", msgs=[["इस app पर 3x return!", 1], ["Sure-shot tips group join करो", 3], ["Sir, OTP बता दीजिए", 7]], stamp_word=11, rule_word=14, rule="Broker कभी OTP / password नहीं माँगता"),
 dict(type="otp", title="Check 1 · Login पर 2FA", sms_word=12, totp_word=19, timer_word=21, foot="अगर आपका broker TOTP देता है · settings में on करो"),
 dict(type="split", title="Check 2 · DDPI या eDIS?", cards=[["DDPI", "Broker को limited permission", [["Sell पर shares deliver", 15], ["Margin के लिए pledge", 6]], 2], ["eDIS + TPIN", "हर sale आप approve करो", [["हर sale पर TPIN + OTP", 27], ["Approval उसी दिन तक valid", 29]], 17]], foot="दोनों SEBI के तहत · आपकी choice · POA जैसी broad permission नहीं"),
 dict(type="freeze", title="Check 3 · Alerts + Freeze", alert_word=4, weird_word=13, freeze_word=25, sms="50 shares debited from your demat", foot="SEBI circular, 12 Jan 2024 · facility 1 July 2024 से · उदाहरण SMS"),
 dict(type="poll", head="POLL", q="क्या आपने TOTP लगाया है?", opts=[["A", "हाँ", 7], ["B", "अभी नहीं", 9], ["C", "TOTP क्या है?", 12]], ask_word=15, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 10], ["FOLLOW", 20]], notice_word=24, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Fraud helpline 1930 · cybercrime.gov.in · Not advice", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · DAY 17", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="REALITY CHECK · EP 17", l1="DEMAT SAFE?", l2="3 CHECKS", hook="TOTP · DDPI/eDIS · Freeze", foot="2025: ₹22,495 करोड़ cyber fraud (MHA)", art="lock"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
