import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import build_auto
L = json.load(open(os.path.join(HERE, "tts.json"), encoding="utf-8"))["lines"]
L[1] = L[1].replace("छह महीने", "6 महीने")
L[2] = L[2].replace("छह लाख।", "₹6 लाख।").replace("चालीस हज़ार।", "₹40 हज़ार।")
L[4] = L[4].replace("पच्चीस प्रतिशत", "25 प्रतिशत")
L[5] = L[5].replace("साढ़े तीन लाख।", "₹3.5 _ लाख।")
L[7] = L[7].replace("एक साल", "1 साल").replace("बारह महीने", "12 महीने")
HL = ["resignation", "full-time", "विक्रम", "काल्पनिक", "profit", "नौकरी", "₹6", "₹40", "ज़रूरी", "महीना।", "Salary", "setup", "revenge", "25", "तनाव,", "गायब।", "job", "rules", "शांत", "सबक:", "consistent", "emergency", "fund.", "TheSDTrader.", "Save", "Send"]
S = [
 dict(type="resign", res_word=3, dream_word=6, q_word=11),
 dict(type="charintro", ch=1, title="THE DREAM", name="VIKRAM", name_word=3, chips=[["IT engineer · 6 mahine part-time profit", 12], ["Socha: ab naukri ki zaroorat nahi", 21]]),
 dict(type="burnrate", ch=2, title="THE MATH", sav_word=0, exp_word=7, must_word=17),
 dict(type="monthcard", ch=3, title="MAHINA 1", col="Y", kind="pressure", k1=6, k2=12),
 dict(type="monthcard", ch=4, title="MAHINA 2", col="R", kind="equity", k1=5, k2=7),
 dict(type="monthcard", ch=5, title="MAHINA 3", col="R", kind="capital", k1=4, k2=17),
 dict(type="twist", ch=6, title="AAJ", job_word=3, rules_word=8, calm_word=17),
 dict(type="checklist2", ch=7, title="SABAK", req_words=[4, 10], no_word=15, reqs=[["1 SAAL", "consistent profitable record"], ["12 MAHINE", "ka emergency fund"]]),
 dict(type="poll", head="AAPKI SOCH?", q="Full-time trading?", opts=[["A", "सपना है", 9], ["B", "अभी नहीं", 12]], ask_word=15, ask="Comment करो"),
]
build_auto(HERE, L, S, "STORY FILES #3", dict(tag="STORY FILES #3", l1="NAUKRI CHHODI", l2="3 MAHINE BAAD?", hook="Full-time trader banne ka sach", foot="Kalpanik kahani · Educational only", art="quitjob"),
           notice_en="Fictional story for learning · Not advice", HL=HL)
