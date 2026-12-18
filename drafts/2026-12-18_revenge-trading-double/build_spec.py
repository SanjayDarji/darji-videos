import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import voice, build
if "--voice" in sys.argv: voice(HERE, [1797607948364, 1797607951083, 1797607953085, 1797607954706, 1797607956311])
R = [
"100-500 500-900 1100-1300 1300-1600 1600-1800 1800-2200 2200-2500 2500-2800 2800-3200 3200-3400 4100-4200 4200-4500 4500-4600 4600-5100 5100-5400",
"200-500 500-700 700-1000 1000-1300 1300-1800 1800-1900 1900-2300 2300-2500 2500-2900 2900-3000 3600-3700 3700-4200 4200-4400 4400-4800 4800-5100 5100-5200 5200-5600 5600-5800 5800-6000 6000-6300",
"100-500 500-1000 1000-1300 1300-1700 1700-2000 2700-3000 3000-3300 3300-3600 3600-3700 3700-4000 4000-4200 4700-4800 4800-5200 5200-5500 5500-5900 5900-6200 6200-6400 6400-6700 6700-6800",
"100-700 800-1100 1100-1400 1400-1500 1500-1800 1800-1900 1900-2200 2200-2600 2600-3000 3100-3500 3500-3600 3600-4000 4000-4400 4400-4600 4600-5100",
"100-400 400-600 600-1000 1000-1200 1200-1500 1500-1700 1900-2000 2500-2900 3000-3300 3500-4000 4100-4400 4400-4600",
]
Wd = [
"Loss हुआ, और गुस्से में अगला trade double quantity से? इसे कहते हैं Revenge Trading।",
"Loss के बाद दिमाग़ market से बदला लेना चाहता है। पर market को आपके loss से कोई फ़र्क नहीं पड़ता।",
"Double quantity मतलब double risk। अगर अगला trade भी गलत गया, तो छोटा loss बड़ा गड्ढा बन जाता है।",
"Rule: बड़े loss के बाद, उस दिन trading बंद। अगले दिन normal quantity से वापसी।",
"आपने कभी revenge trade किया है? A: हाँ, B: नहीं, Comment करो!",
]
HL = ["गुस्से", "double", "Revenge", "बदला", "फ़र्क", "Double", "risk।", "गड्ढा", "Rule:", "बंद।", "normal", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="angrymeter", anger_word=3, dbl_word=7, name_word=13),
 dict(type="marketwall", revenge_word=6, wall_word=11, care_word=17),
 dict(type="doubledown", dbl_word=3, wrong_word=9, pit_word=15),
 dict(type="cooloff", band_word=8, next_word=9, normal_word=11),
 dict(type="poll", head="SACH BATAO", q="कभी revenge trade किया है?", opts=[["A", "हाँ", 6], ["B", "नहीं", 8]], ask_word=10, ask="Comment करो"),
]
build(HERE, R, Wd, HL, S, "TRADER PSYCHOLOGY #8", dict(tag="TRADER PSYCHOLOGY #8", l1="REVENGE", l2="TRADING", hook="Loss ke baad double quantity?", foot="Educational only · Not advice", art="revenge"))
