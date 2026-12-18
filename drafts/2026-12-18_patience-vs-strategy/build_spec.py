import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import voice, build
if "--voice" in sys.argv: voice(HERE, [1797608179143, 1797608180891, 1797608182761, 1797608184448])
R = [
"100-400 400-500 500-1000 1000-1400 1400-1800 1800-2000 2000-2200 2200-2700 3100-3600 4100-4600 4800-5100 5100-5400 5400-5500 5500-5900 5900-6400 6400-6700",
"200-700 700-1100 1100-1300 1300-1600 1600-1900 1900-2200 2200-2500 2700-3300 3300-3600 3600-3800 3800-4000 4000-4300 4300-4600 4600-4900 5000-5200 5200-5600 5600-5800 5800-6100 6100-6300 6300-6700 6700-7000 7000-7100",
"200-600 600-1100 1100-1200 1200-1800 2300-2600 2600-3300 3300-3600 3700-4100 4100-4500 4500-4700 4700-5300 5600-6000 6000-6300 6300-6400",
"100-400 400-900 900-1100 1100-1300 1300-1400 1800-2000 2500-3200 3400-3800 4100-4800 5000-5400 5400-5600",
]
Wd = [
"Trading में patience ज़्यादा ज़रूरी है या strategy? जवाब: दोनों, पर एक के बिना दूसरी बेकार।",
"Strategy बताती है कब entry लेनी है। Patience उस पल तक रुकने देता है, और trade को plan तक चलने देता है।",
"बिना strategy के patience, बस इंतज़ार है। बिना patience के strategy, बस जुआ है।",
"आपकी कमज़ोरी कौन सी है? A: Patience, B: Strategy, Comment करो!",
]
HL = ["patience", "strategy?", "दोनों,", "बेकार।", "Strategy", "entry", "Patience", "रुकने", "plan", "इंतज़ार", "जुआ", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="vsscale", both_word=9, half_word=14),
 dict(type="combolock", entry_word=4, wait_word=11, plan_word=17),
 dict(type="matrix2x2", wait_word=5, gamble_word=12),
 dict(type="poll", head="AAPKI KAMZORI?", q="कौन सी कमज़ोरी है?", opts=[["A", "Patience", 5], ["B", "Strategy", 7]], ask_word=9, ask="Comment करो"),
]
build(HERE, R, Wd, HL, S, "TRADER PSYCHOLOGY #9", dict(tag="TRADER PSYCHOLOGY #9", l1="PATIENCE", l2="YA STRATEGY?", hook="Ek ke bina doosri bekaar", foot="Educational only · Not advice", art="patstrat"))
