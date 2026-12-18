import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import voice, build
if "--voice" in sys.argv: voice(HERE, [1797607416026, 1797607418573, 1797607420254, 1797607422317, 1797607423771])
R = [
"100-700 700-1100 1100-1400 1400-1700 1700-1900 1900-2100 2100-2400 2400-2500 2500-2700 2700-3100 3600-4000 4000-4200 4700-5000 5000-5400 5400-5800 5800-5900 5900-6200 6600-6800",
"200-400 400-700 700-1000 1000-1200 1200-1400 2000-2100 2100-2300 2300-2600 2600-2800 2800-3400 3700-4000 4000-4300 4300-4600 4600-4900 4900-5200 5200-5300 5300-5700 5700-6000 6000-6200 6200-6400 6400-6500",
"200-700 700-800 800-1300 1300-1700 1700-1800 2400-2700 2700-3000 3000-3200 3200-3300 3300-3800 3800-4000 4300-4600 4600-5100 5100-5200 5200-5600 5600-5700",
"100-400 400-1000 1000-1400 1400-1800 1800-2200 2200-2300 2700-2900 2900-3200 3200-3600 3600-3800 3800-3900 3900-4400 4400-4500",
"100-400 400-700 700-1000 1000-1100 1100-1400 1400-1600 1600-1800 1800-2100 2100-2180 2900-3100 3700-4000 4400-4600 4900-5300 5300-5400 5600-5900 5900-6100",
]
Wd = [
"Profitable traders कभी कभी कई दिन trade ही नहीं करते। Screen खुली, पर order एक भी नहीं। क्यों?",
"क्योंकि उनका setup नहीं बना। वो हर move नहीं पकड़ते, सिर्फ़ वही trade लेते हैं जो उनके rules में fit हो।",
"Sideways और confusing market में, no trade भी एक position है। पैसा बचाना भी कमाई है।",
"जैसे मछुआरा घंटों इंतज़ार करता है, और सही वक़्त पर ही खींचता है।",
"आप बिना trade के पूरा दिन रह सकते हो? A: हाँ, B: मुश्किल है, Comment करो!",
]
HL = ["Profitable", "नहीं", "एक", "setup", "move", "rules", "fit", "Sideways", "no", "position", "बचाना", "कमाई", "इंतज़ार", "खींचता", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="weekzero", notrade_word=8, screen_word=10, zero_word=14, why_word=17),
 dict(type="setupfilter", setup_word=2, move_word=7, only_word=10, fit_word=19),
 dict(type="sideways", notrade_word=5, pos_word=9, save_word=12),
 dict(type="fishwait", wait_word=3, pull_word=11),
 dict(type="poll", head="CHALLENGE", q="बिना trade पूरा दिन रह सकते हो?", opts=[["A", "हाँ", 9], ["B", "मुश्किल है", 11]], ask_word=14, ask="Comment करो"),
]
build(HERE, R, Wd, HL, S, "TRADER PSYCHOLOGY #6", dict(tag="TRADER PSYCHOLOGY #6", l1="PRO TRADERS KE", l2="NO TRADE DAYS", hook="No trade bhi ek position hai", foot="Educational only · Not advice", art="notrade"))
