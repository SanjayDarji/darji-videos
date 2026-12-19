import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import build_auto
L = json.load(open(os.path.join(HERE, "tts.json"), encoding="utf-8"))["lines"]
L[2] = L[2].replace("पाँच लाख रुपये,", "₹5 लाख रुपये,")
L[3] = L[3].replace("दो प्रतिशत", "2 प्रतिशत")
L[4] = L[4].replace("पाँच लाख", "₹5 लाख").replace("अस्सी हज़ार।", "₹80 हज़ार।")
HL = ["सही", "गलती", "साफ़", "राहुल", "काल्पनिक", "यक़ीन:", "Nifty", "पूरा", "capital,", "₹5", "stop-loss,", "hedge.", "अचानक", "गिर", "आधा", "घबराया।", "बेच", "₹80", "वहीं", "नहीं।", "सबक:", "Position", "size", "game", "TheSDTrader.", "Save", "Send"]
S = [
 dict(type="storyhook", right_word=4, mist_word=12, lost_word=16),
 dict(type="charintro", ch=1, title="THE TRADER", name="RAHUL", name_word=3, chips=[["3 saal ka experience", 9], ["Yakeen: is hafte Nifty UP", 16]]),
 dict(type="allin", ch=2, title="THE BET", cap_word=7, opt_word=13, nosl_word=19, nohedge_word=21),
 dict(type="gapdown", ch=3, title="MONDAY MORNING", mon_word=0, fall_word=10, prem_word=12),
 dict(type="panicsell", ch=4, title="PANIC", hold_word=5, sell_word=12, left_word=18),
 dict(type="irony", ch=5, title="THE IRONY", next_word=1, reach_word=6, out_word=16),
 dict(type="lessoncard", ch=6, title="SABAK", k1_word=1, size_word=6, game_word=16),
 dict(type="poll", head="AAPKI KAHANI?", q="क्या आपके साथ भी ऐसा हुआ है?", opts=[["A", "हाँ", 7], ["B", "नहीं", 9]], ask_word=11, ask="Comment करो"),
]
build_auto(HERE, L, S, "STORY FILES #1", dict(tag="STORY FILES #1", l1="WO SAHI THA...", l2="PHIR BHI SAB GAYA", hook="Ek chhoti galti ki kahani", foot="Kalpanik kahani · Educational only", art="rightlost"),
           notice_en="Fictional story for learning · Not advice", HL=HL)
