import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "200-500 500-800 800-1200 1200-1600 1800-2200 2200-2400 2400-2500 2500-3100 3100-3500 3500-3800 3800-3900 3900-4400 4900-5000 5000-5400 5400-5600 5600-6000 6000-6200 6200-6400 6500-6800 6800-7000 7000-7600 7600-7800 7800-8100",
2: "100-400 400-500 1200-1800 2400-2700 2700-3400 3600-4000 4000-4200 4600-4800 4800-5200 6000-6200 6200-6800 7100-7600 8100-8200 8200-8600 8600-9100 9100-9200 9200-9400",
3: "100-700 1000-1500 1500-1700 1700-1800 1800-2200 2200-2500 2800-3200 3200-3500 3500-3700 3700-4000 4000-4500 4500-4700 4700-5400 5700-6100 6100-6500 6500-6700 6700-7000 7000-7400 7400-7500 7500-8200 8400-9000 9000-9300 9300-9500 9500-10000 10000-10500 10700-11200 11200-11600 11600-11800 11800-12300 12300-12700 12700-12900 12900-13400 13700-13800 13800-14200 14200-14600 14600-14900 14900-15100 15100-15400 15400-15900",
4: "100-700 900-1400 1400-1500 1500-1800 2400-2800 2800-3200 3200-3500 3600-4000 4000-4600 4900-5300 5300-6000 6000-6300 6300-6500 6500-6900 6900-7200 7200-7400 7400-7800 7800-8000 8600-9000 9000-9400 9400-9500 9500-9900 9900-10300 10600-10800 10800-11200 11200-11400 11400-11700 11700-12100",
5: "200-700 800-1400 2000-2400 2400-2800 2800-3500 3500-3700 3700-4200 4200-4500 4500-4800 4800-5300 5300-5600 6100-6400 6400-6500 6500-6700 6700-7100 7100-7200 7200-7800 8000-8200 8200-8700 8700-9000 9000-9300 9300-9600 9600-9900",
6: "100-800 800-1200 2000-2300 2300-2900 3200-3600 3600-4200 4400-4900 4900-5400 5900-6200 6200-6300 6300-6700 6700-7100 7400-7600 7600-7900 7900-8100 8100-8500",
7: "100-400 900-1300 2000-2400 2400-2800 2800-3000 3000-3400 3400-3700 3700-3900 3900-4300 4300-4600 4600-5100 5200-5600 5600-5900 5900-6000 6000-6600 6600-7000 7000-7200 7200-7600 7600-7900 7900-8000 8000-8300 8300-8600",
8: "100-800 1000-1300 1300-1700 2400-2700 2700-3000 3000-3200 3200-3800 4100-4400 4400-4800 4800-5000 5000-5300 5300-5700 6100-6700 6700-7300 7300-7400 7400-8000 8600-8900 8900-10100 10100-10400 10400-10800 10800-11300",
9: "100-400 400-800 1200-1500 1500-1700 1700-2000 2000-2500 2500-3000 3000-3400 3400-3500 3500-3700 3700-3900 4100-4300 4300-4500 4500-4600 4600-4900 4900-5200 5200-5400 5400-5800 5800-5900 6500-6800 6800-7200 7200-7300 7300-7500 7500-7800 7800-8100 8100-8200",
10: "100-400 400-700 700-1000 1000-1200 1200-1400 1400-1600 1600-1800 1800-2300 2500-2800 2800-3200 3200-3500 3600-3900 3900-4200 4200-4600 4600-4700 4700-4900",
11: "100-500 500-800 1100-1300 1300-1700 1700-1800 1800-2200 2200-2400 3000-3300 3300-3600 3600-3800 3800-4200 4200-4400 5000-5200 5200-5600 5600-6000 6000-6300 6300-6600 6800-7000 7000-7300 7300-8000 8000-8100",
}
W = {
1: "30 free trading tools, जिनके बारे में ज़्यादातर traders जानते ही नहीं! ये video अभी save कर लो, बाद में बहुत काम आएगा।",
2: "पहला group, research. Stock Analysis, Chart Mill, और Koyfin. Stock screener, earnings, और market research के लिए।",
3: "दूसरा, smart money को follow करो। Data Roma पर बड़े investors के portfolio, Whale Wisdom पर hedge funds की holdings, Insider Bolt पर insider buying, Capitol Trades पर अमेरिकी नेताओं के trades, और Short Interest Desk पर short interest।",
4: "तीसरा, market का mood। Earnings Whispers पर, earnings calendar, Index Indicators और The Trading Tools पर market breadth, Vant Alpha पर sector trends, और Zensei पर leading sectors।",
5: "चौथा, options. Options Profit Calculator और Option Strat से strategy बनाओ, GEX _ _ Metrix पर gamma, और Apex Vol पर IV rank।",
6: "पाँचवाँ, macro. Forex Sentiment, COT Reports, Seasonal Charts, FRED का economic data, और Econoday का calendar।",
7: "छठा, discipline. Trades Viz और Stonk Journal में trading journal रखो, Pos Size और Minimalist Trading से position size और risk निकालो।",
8: "आखिरी, back testing. Quant Connect पर algo, Omni Charting पर बिना coding, Portfolio Visualizer पर portfolio, और AAII पर investor sentiment।",
9: "ध्यान रखो, इनमें से कई tools US market के लिए हैं, और कुछ में सिर्फ़ free plan मिलता है। Indian stocks के लिए पहले check करो।",
10: "आप सबसे पहले कौन सा tool try करोगे? Number comment करो। पूरी list caption में है।",
11: "Save करो, और दोस्त को Send करो। Follow करो TheSDTrader _ _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
}
words = {}
for k in R:
    ts = [tuple(int(v) for v in p.split("-")) for p in R[k].split()]
    toks = W[k].split()
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    words[k] = [["" if x == "_" else x, a / 1000, max(b, a + 80) / 1000] for x, (a, b) in zip(toks, ts)]
HL = ["30", "free", "save", "research.", "smart", "money", "mood।", "options.", "macro.", "discipline.", "testing.", "US", "Indian", "Number", "TheSDTrader", "Save", "Send"]
T = lambda title, col, tools: dict(type="toolstack", title=title, col=col, tools=tools)
S = [
 dict(type="toolhook", free_word=1, unknown_word=9, save_word=15),
 T("1 · RESEARCH", "Y", [[1, "stockanalysis.com", "Stock screener + earnings", 3], [2, "chartmill.com", "Screener + market monitor", 5], [3, "koyfin.com", "Market research", 8]]),
 T("2 · SMART MONEY", "G", [[4, "dataroma.com", "Superinvestor portfolios", 6], [5, "whalewisdom.com", "Hedge fund 13F holdings", 13], [6, "insiderbolt.com", "Insider buying & selling (US)", 20], [7, "capitoltrades.com", "US Congress stock trades", 25], [8, "shortinterestdesk.com", "Short interest", 33]]),
 T("3 · MARKET MOOD", "Y", [[9, "earningswhispers.com", "Earnings calendar", 4], [10, "indexindicators.com", "Breadth + put/call", 9], [11, "thetrading.tools", "Market breadth dashboard", 12], [12, "vantalpha.com", "Sector trends / rotation", 18], [13, "zensei.com", "Leading sectors (free plan)", 24]]),
 T("4 · OPTIONS", "R", [[14, "optionsprofitcalculator.com", "Options payoff calculator", 2], [15, "optionstrat.com", "Strategy builder", 6], [16, "gexmetrix.com", "Gamma exposure (free tier)", 11], [17, "apexvol.com", "IV rank (limited free)", 18]]),
 T("5 · MACRO", "G", [[18, "forexsentiment.live", "Retail forex sentiment", 2], [19, "cot-reports.com", "COT positioning", 4], [20, "seasonalcharts.com", "Seasonal charts", 6], [21, "fred.stlouisfed.org", "Economic data", 8], [22, "econoday.com", "Economic calendar", 13]]),
 T("6 · DISCIPLINE", "Y", [[23, "tradesviz.com", "Trading journal", 2], [24, "stonkjournal.com", "Free trading journal", 5], [25, "possize.com", "Position size calculator", 11], [26, "minimalisttrading.com", "Risk calculators", 14]]),
 T("7 · BACKTESTING", "R", [[27, "quantconnect.com", "Algo backtesting", 3], [28, "omnicharting.com", "No-code backtesting", 7], [29, "portfoliovisualizer.com", "Portfolio backtesting", 12], [30, "aaii.com", "Investor sentiment survey", 17]]),
 dict(type="watchout", title="ध्यान रखो", fii_word=6, fed_word=14, shock_word=19, chips=[["US FOCUS", "कई tools सिर्फ़ US stocks", "N"], ["FREE PLAN", "कुछ में limited free", "N"]], shock_lab="INDIA: PEHLE CHECK"),
 dict(type="toolcta", num_word=8, cap_word=11),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 5], ["FOLLOW", 7]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="Not sponsored · No tool recommendation for trades", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="TOOLS · SAVE THIS", gap=0.25, theme="ivory", scenes=S,
            cover=dict(tag="SAVE THIS POST", l1="30 FREE", l2="TRADING TOOLS", hook="जो ज़्यादातर traders नहीं जानते", foot="Not sponsored · Educational only", art="tools30"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
