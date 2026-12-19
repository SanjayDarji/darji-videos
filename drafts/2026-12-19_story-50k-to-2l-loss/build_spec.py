import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import build_auto
L = json.load(open(os.path.join(HERE, "tts.json"), encoding="utf-8"))["lines"]
L[0] = L[0].replace("पचास हज़ार का", "₹50 हज़ार का").replace("दो लाख का", "₹2 लाख का")
L[1] = L[1].replace("पचास हज़ार का", "₹50 हज़ार का")
L[2] = L[2].replace("एक लाख", "₹1 लाख")
L[3] = L[3].replace("पचास से बीस हज़ार", "50 से 20 हज़ार")
L[4] = L[4].replace("पचास हज़ार,", "-₹50 हज़ार,").replace("एक लाख,", "-₹1 लाख,").replace("डेढ़ लाख।", "-₹1.5 लाख।")
L[5] = L[5].replace("तीन बजकर बीस", "3 बजकर 20").replace("दो लाख", "₹2 लाख")
HL = ["profit,", "₹2", "loss", "कैसे?", "अमित", "काल्पनिक", "₹50", "Target", "लालच।", "पलटा।", "झिझक।", "zero", "wait.", "broker", "काट", "Final", "सबक:", "trailing", "stop-loss", "महंगी", "TheSDTrader.", "Save", "Send"]
S = [
 dict(type="pnlflip", loss_word=17, how_word=20),
 dict(type="charintro", ch=1, title="THE TRADE", name="AMIT", name_word=3, chips=[["Stock future, subah BUY", 15], ["Dopahar tak +₹50,000", 20]]),
 dict(type="greedmeter", ch=2, title="LAALACH", tgt_word=0, think_word=7, greed_word=18),
 dict(type="hesitate", ch=3, title="JHIJHAK", flip_word=2, back_word=12, hes_word=19),
 dict(type="lossladder", ch=4, title="EXIT SE INKAAR", lvl_words=[1, 5, 7, 9], wait_word=17),
 dict(type="squareoff", ch=5, title="3:20 PM", cut_word=9, final_word=11),
 dict(type="trailstop", ch=6, title="SABAK", book_word=4, trail_word=8, cost_word=17),
 dict(type="poll", head="AAPKI KAHANI?", q="Profit को loss बनते देखा है?", opts=[["A", "हाँ", 9], ["B", "नहीं", 11]], ask_word=13, ask="Comment करो"),
]
build_auto(HERE, L, S, "STORY FILES #2", dict(tag="STORY FILES #2", l1="+₹50,000 SE", l2="-₹2 LAKH TAK", hook="Laalach, jhijhak aur exit se inkaar", foot="Kalpanik kahani · Educational only", art="pnlflip"),
           notice_en="Fictional story for learning · Not advice", HL=HL)
