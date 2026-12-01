import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
T = {
1: [(100,400),(400,600),(600,1100),(1400,2800),(3400,3800),(3800,4200),(4500,4700),(4700,5100),(5100,5200),(5200,5400),(5800,7100),(7500,7600),(7600,7900),(7900,8200),(8200,8300)],
2: [(100,600),(600,800),(800,1000),(1000,1400),(1400,1600),(1600,1900),(1900,2100),(2100,2600),(2600,2700),(2700,3100),(3100,4200),(4200,4500),(5100,5500),(5500,6300),(6300,6500),(6500,7000),(7000,7200),(7200,8400),(8400,8800),(9200,9600),(9600,9800),(9800,10100),(10100,10600),(10700,10900),(10900,11200),(11200,11400),(11400,11500),(11500,11800),(11800,13000)],
3: [(100,400),(400,500),(500,800),(800,1200),(1400,2000),(2000,2100),(2100,2300),(2300,2600),(2600,2700),(2700,2900),(2900,3100),(3100,3600),(3600,3800),(3800,4100),(4100,4200),(4200,4600),(4600,4700),(4700,5000),(5000,5200),(5700,6000),(6000,6600),(6700,7100),(7400,7600),(7600,8000),(8000,8400),(8400,9200),(9200,9400),(9400,9600)],
4: [(100,600),(600,1000),(1000,1100),(1100,1400),(1400,1600),(1600,1900),(1900,2200),(2200,2400),(2400,2500),(2500,2800),(2800,3100),(3400,3500),(3500,4000),(4000,4400),(4400,4600),(4600,5000),(5000,5100),(5100,5300),(6100,6400),(7000,8400),(8400,8800),(9100,9800),(9800,10200),(10200,10300),(10300,10500),(11200,11300),(11300,11700),(11700,11800),(11800,12100),(12100,12300),(12300,12600),(12600,13000)],
5: [(100,400),(1100,1200),(1200,1400),(1400,1700),(1700,1900),(1900,2400),(2400,2600),(2900,3200),(3200,3600),(3600,3700),(3700,3900),(3900,4600),(4600,5000),(5100,5200),(5200,5600),(5600,5900),(5900,6200),(6400,7000),(7000,7200),(7300,7500),(7500,8000),(8000,8300),(8500,8600),(8600,9000),(9000,9100),(9100,9400),(9400,9500),(9500,10000),(10000,10300),(10300,10400),(10400,10900),(10900,11000)],
6: [(100,700),(800,1100),(1100,1300),(1300,1500),(1500,1800),(1800,2100),(2100,2300),(2300,2500),(2500,2600),(3300,3400),(4000,4200),(4500,4700),(4700,5000),(5600,5800),(6100,6600),(7200,7500),(7900,8400),(8400,8600),(8600,8700),(9000,9300),(9300,9500)],
7: [(200,500),(500,800),(1100,1200),(1200,1600),(1600,2000),(2000,2300),(2300,2500),(2500,2600),(2600,2900),(2900,3100),(3900,4200),(4200,4400),(4400,4700),(4700,5000),(5700,5800),(5800,6200),(6200,6600),(6600,7000),(7000,7300),(7400,7600),(7600,7800),(7800,8500),(8500,8600)],
}
W = {
1: "App पर balance ₹12,70,000 Withdraw दबाया, और balance हो गया ₹84,500 यह असली case है।",
2: "Bengaluru की एक investor ने Groww पर SIP से करीब ₹8,12,000 लगाए। November 2025 में dashboard ने ₹12,70,000 दिखाया। ₹10 लाख redeem किए, तो bank में आए सिर्फ़ ₹15,500",
3: "Groww का कहना है, dashboard पर वो units भी दिख रहे थे, जो पहले ही redeem हो चुके थे। यानी display error, और असली holding ₹84K ही थी।",
4: "Consumer commission में Groww का written reply time पर नहीं आया, तो फैसला investor के records पर हुआ। Order: ₹11,85,000 refund, 6% interest के साथ। पर Groww इस order को challenge करेगा।",
5: "सबक? App का number सिर्फ़ display है। असली record है आपका CAS statement। हर महीने match करो। Mismatch हो, तो screenshot लो, और जवाब न मिले तो SEBI SCORES पर complaint करो।",
6: "Poll। क्या आपने कभी अपना CAS check किया है? A: हाँ, हर महीने। B: कभी-कभी। C: CAS क्या है? Comment करो।",
7: "Save करो, और हर SIP वाले दोस्त को Send करो। Follow _ TheSDTrader _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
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
HL = ["₹12,70,000", "₹84,500", "₹15,500", "₹84K", "display", "error,", "₹11,85,000", "6%", "challenge", "CAS", "SCORES", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="balance", hi_word=3, press_word=4, crash_word=10, real_word=12),
 dict(type="timeline", title="Investor का पक्ष (court records)", steps=[["SIP", "करीब ₹8.12 लाख invest", 10, False], ["26 NOV 2025", "Dashboard: ₹12,70,404", 17, False], ["REDEEM", "₹10 लाख का request", 21, False], ["30 NOV 2025", "Bank में आए ₹15,500", 28, True]], foot="Source: consumer commission order, media reports (TOI)"),
 dict(type="split", title="दोनों पक्ष", cards=[["INVESTOR", "₹11.86 लाख का फ़र्क", [["App पर ₹12.70 लाख दिखा", 0], ["Redeem पर value गिरी", 2]], 0], ["GROWW", "Display error था", [["पहले redeemed units भी दिख रहे थे", 15], ["असली holding ~₹84.5K", 23]], 4]], foot="Groww: पुराने redemptions का पैसा पहले ही bank में गया था"),
 dict(type="verdict", title="फ़ैसला (अभी final नहीं)", gavel_word=12, amt_word=19, int_word=21, appeal_word=30),
 dict(type="toggles", title="YOUR SAFETY CHECK", label="CHECK", rows=[["CAS statement देखो", "CAMS / KFintech / NSDL / CDSL से", 11], ["हर महीने app vs CAS", "Mismatch? तुरंत screenshot", 15], ["जवाब नहीं? SEBI SCORES", "scores.sebi.gov.in · consumer helpline", 27]]),
 dict(type="poll", head="POLL", q="क्या आपने कभी CAS check किया है?", opts=[["A", "हाँ, हर महीने", 10], ["B", "कभी-कभी", 14], ["C", "CAS क्या है?", 16]], ask_word=19, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 8], ["FOLLOW", 10]], notice_word=14, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="News explainer · Order under appeal · Not advice", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="REALITY CHECK · NEWS", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="REALITY CHECK · NEWS", l1="₹12.7 LAKH", l2="BECAME ₹84,508?", hook="Groww app case · Court ने कहा refund", foot="दोनों पक्ष video में · Order पर appeal pending", art="crash"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
