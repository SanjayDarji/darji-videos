import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import voice, build
if "--voice" in sys.argv: voice(HERE, [1797607687675, 1797607689403, 1797607691106, 1797607693666, 1797607695343])
R = [
"100-1000 1000-1100 1100-1500 1500-1800 1800-2100 2100-2400 2400-2800 2800-3000 3200-3600 3600-3800",
"100-500 500-600 600-700 700-1100 1100-1200 1200-1700 1700-2000 2000-2200 2200-2300 2900-3100 3100-3500 3500-4000 4000-4200 4200-4600 4600-4700 4700-5100 5100-5600 5800-6400 6400-6500 6500-6800 6800-7100",
"100-500 500-800 800-900 900-1200 1200-1400 1400-1900 1900-2500 2900-3100 3100-3500 3500-3700 3700-4800 4800-5000 5300-5600 5600-5900 5900-6100 6100-6400 6400-6600 6600-6900 6900-7100 7100-7500 7500-7800 7800-8100 8100-8300",
"100-600 600-1200 1200-1300 1300-1700 1700-1900 2400-2800 2800-3000 3000-3300 3300-3700 4000-4300 4300-4700 4700-4900 4900-5300 5300-5800 5800-5900 5900-6100 6100-6400 6700-7000 7000-7400 7400-7700 7700-8000 8000-8200 8200-8500",
"100-500 500-900 900-1300 1300-1400 1400-1800 1800-2000 2300-2800 3000-3600 3600-3800 3800-4100 4400-4900 5100-5700 5900-6200 6200-6400",
]
Wd = [
"₹10,000 से trading शुरू करना कितना practical है? सच्चाई सुनो।",
"Nifty का एक lot अब 65 units का है। यानी Nifty futures में लाखों की margin चाहिए, ₹10,000 में नहीं होगा।",
"Option buying में मान लो premium ₹100, तो एक lot ₹6,500 का। यानी एक ही trade में आधे से ज़्यादा capital दांव पर।",
"इसलिए ₹10,000 को कमाई नहीं, सीखने की fees समझो। Cash market में छोटी quantity से शुरू करो, और capital अपनी कमाई से बढ़ाओ।",
"आपने कितने capital से शुरू किया? A: ₹10,000 से कम, B: ज़्यादा, Comment करो!",
]
HL = ["₹10,000", "practical", "सच्चाई", "65", "लाखों", "margin", "₹100,", "₹6,500", "आधे", "दांव", "fees", "Cash", "छोटी", "बढ़ाओ।", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="tenk", truth_word=8),
 dict(type="lotmath", lot_word=5, margin_word=15, no_word=19),
 dict(type="capitalpie", prem_word=6, lot_word=10, half_word=17),
 dict(type="learnfees", fees_word=7, cash_word=9, grow_word=22),
 dict(type="poll", head="AAPKA START", q="कितने capital से शुरू किया?", opts=[["A", "₹10,000 से कम", 6], ["B", "ज़्यादा", 10]], ask_word=12, ask="Comment करो"),
]
build(HERE, R, Wd, HL, S, "TRADER PSYCHOLOGY #7", dict(tag="TRADER PSYCHOLOGY #7", l1="₹10,000 SE", l2="TRADING?", hook="Practical sachchai, bina jhooth", foot="Nifty lot 65 (NSE, Jan 2026) · Educational only", art="tenk"),
      notice_en="Nifty lot size 65 per NSE revision (Jan 2026) · Not advice")
