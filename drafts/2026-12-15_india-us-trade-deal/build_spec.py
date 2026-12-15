import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {
1: "200-500 500-600 600-1000 1000-1200 1200-1500 1500-1800 1800-2400 2400-2800 2800-3000 3000-3300 3500-3900 3900-4300 4300-4600 4600-5100 5300-5500 5500-5800 5800-6300 6300-6500 6500-6800 6800-7200 7200-7400 7600-7900 7900-8400 8400-8500",
2: "100-500 500-800 800-1000 1000-1300 1300-1700 1700-1800 2500-2900 2900-3400 3400-3600 3600-4100 4100-4300 4300-4700 4700-5400 5400-5700 6100-6500 6500-6700 6700-7000 7000-7200 7200-7500 8100-8500 8500-8600 9200-10100 10100-10400 10400-11200 11200-11600 11600-11800 11800-12000",
3: "200-600 600-800 800-1200 1200-1600 1600-1700 1700-1800 1800-2800 2800-3000 3000-3400 3800-4000 4000-5900 5900-6000 6000-6500 6500-7200 7400-7800 7800-8400 8400-8800 8800-9200 9200-9400 9400-10100 10300-10800 10800-11100 11100-11200 11200-11500",
4: "200-600 600-800 800-1200 1500-2000 2000-2500 2500-2800 2800-3300 3300-3400 3900-4600 4800-5300 5600-6100 6100-6200 6200-7000 7300-7800 8200-8300 8300-9000 9700-10000 10000-10200 10200-10700 10700-11100 11100-11400 11400-11700 11700-12000 12000-12200 12800-13100 13100-13200 13200-13900 14200-15000 15200-15600 15600-15800 15800-16200 16200-16300",
5: "100-300 300-900 900-1000 1000-1300 1700-2300 2400-3100 3400-4000 4100-4800 5100-5300 5300-5800 5800-6100 6100-6500 6700-6900 6900-7200 7200-7400 7400-7700 7700-8000 8000-8300 8300-8400",
6: "100-500 500-600 600-1100 1400-1800 1800-2100 2100-2400 2400-2600 2600-2900 2900-3400 3400-3800 3800-4100 4100-4400 4400-4900 4900-5300 5300-5800 5800-5900 5900-6200 6200-6400 6400-6600 6600-6800 7300-8000 8200-9200 9300-10100 10300-10500 10500-10900 10900-11300 11300-11400 11400-11700",
7: "100-700 700-800 800-1100 1100-1500 1800-2400 2600-3000 3000-3200 3200-3600 3600-3900 3900-4400 4500-5000 5000-5200 5200-5600 5600-5800 5800-6100 6400-6900 6900-7400 7400-8100 8100-8300 8300-8600 8600-9000 9000-9200 9300-9900 10200-10500 10500-11000 11000-11100 11100-11400 11400-11600 11600-12000 12000-12100 12100-12500 12500-12800 12800-13000 13300-13800 14100-14700 14700-15100 15100-15300 15300-15700 15700-15800",
8: "200-700 700-1100 1100-1600 1600-2000 2000-2300 2300-2600 2600-2700 2700-3100 3100-3300 3600-3800 4200-4900 5400-5800 6100-6700 7000-7500 7700-8400 8600-8900 8900-9200",
9: "100-500 500-800 1100-1300 1300-1700 1700-1800 1800-2200 2200-2400 3000-3300 3300-3600 3600-3800 3800-4200 4200-4400 5000-5200 5200-5600 5600-6000 6000-6300 6300-6600 6800-7000 7000-7300 7300-8000 8000-8100",
}
W = {
1: "India और America की trade deal आखिरकार sign हो गई! इससे किसका फायदा होगा, और किन sectors पर नज़र रखनी है? चलो समझते हैं।",
2: "Monday को G20 _ summit में, पीयूष गोयल और अमेरिका के trade representative ने, interim deal पर sign किए। Target है, 2030 तक $500 billion का trade।",
3: "भारत के eligible सामान पर अब 17% tariff लगेगा। और 1,850 से ज़्यादा products, करीब $16 billion _ के exports, extra tariff से बाहर।",
4: "सबसे बड़ा फायदा, ज़्यादा मज़दूरों वाले sectors को। Textile, leather, gems और jewellery, toys, और handicraft। Pharma की generic दवाइयों पर कोई tariff नहीं। साथ में seafood, basmati, चाय और coffee भी।",
5: "पर किसानों के लिए, dairy, poultry, मक्का, अनाज, और GM food को, इस deal से बाहर रखा गया है।",
6: "बदले में भारत, अगले 5 साल में करीब $500 billion _ का अमेरिकी सामान खरीदने का plan कर रहा है। Energy, aircraft, GPU, और data centre का सामान।",
7: "Investors के लिए सबक। पहला, news पर भागकर मत खरीदो। February में ऐलान पर ही, textile stocks 20% तक उछल चुके थे। दूसरा, देखो company की कमाई में US का हिस्सा कितना है। तीसरा, valuation कितनी चढ़ चुकी है।",
8: "आपको सबसे ज़्यादा फायदा किस sector में दिखता है? A: Textile। B: Pharma। C: Seafood। Comment करो।",
9: "Save करो, और दोस्त को Send करो। Follow करो TheSDTrader _ _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।",
}
words = {}
for k in R:
    ts = [tuple(int(v) for v in p.split("-")) for p in R[k].split()]
    toks = W[k].split()
    assert len(toks) == len(ts), (k, len(toks), len(ts))
    words[k] = [["" if x == "_" else x, a / 1000, max(b, a + 80) / 1000] for x, (a, b) in zip(toks, ts)]
HL = ["deal", "sign", "फायदा", "G20", "2030", "$500", "17%", "1,850", "$16", "बाहर।", "Textile,", "leather,", "Pharma", "seafood,", "किसानों", "dairy,", "GPU,", "20%", "US", "valuation", "TheSDTrader", "Save", "Send"]
S = [
 dict(type="handshake", shake_word=3, sign_word=7, q_word=11),
 dict(type="target500", g20_word=2, sign_word=17, tgt_word=21, val_word=23),
 dict(type="tariffgate", pct_word=6, exempt_word=10, usd_word=15),
 dict(type="sectorgrid", tiles=[["TEXTILE", 8], ["LEATHER", 9], ["GEMS & JEWELLERY", 10], ["TOYS", 13], ["HANDICRAFT", 15], ["PHARMA: 0% TARIFF", 22], ["SEAFOOD", 26], ["BASMATI", 27], ["TEA", 28], ["COFFEE", 30]]),
 dict(type="farmshield", shield_word=1, out_word=15, items=[["DAIRY", 4], ["POULTRY", 5], ["MAKKA", 6], ["ANAAJ", 7], ["GM FOOD", 9]]),
 dict(type="cartflow", val_word=8, items=[["ENERGY", 20], ["AIRCRAFT", 21], ["GPUs", 22], ["DATA CENTRE", 24]]),
 dict(type="rules3", title="Investors के लिए सबक", rows=[["News पर FOMO buy नहीं", "Feb ऐलान पर textile stocks 20% तक उछले थे", 4], ["US कमाई का हिस्सा देखो", "Company का US exposure कितना?", 22], ["Valuation check करो", "कहीं rally पहले ही price में तो नहीं?", 33]]),
 dict(type="poll", head="AAPKA VOTE", q="सबसे बड़ा फायदा?", opts=[["A", "Textile", 9], ["B", "Pharma", 11], ["C", "Seafood", 13]], ask_word=15, ask="Comment में A / B / C"),
 dict(type="outro", cta=[["SAVE", 0], ["SEND", 5], ["FOLLOW", 7]], notice_word=12, notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en="News explainer · Not a buy/sell recommendation", tail=0.8),
]
for i, sc in enumerate(S):
    sc["words"] = words[i + 1]; sc["hl"] = HL
spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag="NEWS · TRADE DEAL", gap=0.3, theme="ivory", scenes=S,
            cover=dict(tag="NEWS · 15 DEC 2026", l1="INDIA-US", l2="TRADE DEAL", hook="किसका फायदा? किन sectors पर नज़र?", foot="Facts: Commerce Ministry, Reuters · Educational only", art="trade"))
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
