import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import voice, build
if "--voice" in sys.argv: voice(HERE, [1797608389855, 1797608391463, 1797608393042])
R = [
"100-500 500-700 700-900 900-1200 1200-1500 1500-1800 1800-2400 2400-2600 2600-2700",
"100-500 500-800 800-1200 1200-1500 1800-2500 2500-2700 2700-3000 3000-3200 3200-3500 3800-4000 4000-4200 4200-4400 4400-4700 4700-5200 5500-5700 5700-5900 5900-6200 6200-6600",
"100-400 400-700 700-900 900-1300 1400-1800 1800-2300 2700-3100 3100-3800 3800-4200 4200-4600",
]
Wd = [
"किसी और का trade copy करना ख़तरनाक क्यों है?",
"आपको उसका stop loss, quantity और exit नहीं पता। वो बेच कर निकल जाएगा, और आप फँसे रहोगे।",
"Trade copy मत करो, process सीखो। अपना plan, अपना risk।",
]
HL = ["copy", "ख़तरनाक", "stop", "quantity", "exit", "बेच", "फँसे", "process", "plan,", "risk।", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="copyhook", copy_word=4, risk_word=6),
 dict(type="blindspots", q_words=[2, 4, 6], sell_word=10, stuck_word=16),
 dict(type="ownplan", proc_word=4, plan_word=7, risk_word=9),
]
build(HERE, R, Wd, HL, S, "TRADER PSYCHOLOGY #10", dict(tag="TRADER PSYCHOLOGY #10", l1="COPY TRADING", l2="KHATARNAAK?", hook="Aapko unka exit nahi pata", foot="Educational only · Not advice", art="copytrade"))
