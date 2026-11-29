import json, wave, os
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPO, LEAD, PAD = 1.14, 0.12, 0.15

def vdur(i):
    w = wave.open(os.path.join(HERE, "voice", f"s{i}.wav")); return w.getnframes() / w.getframerate() / TEMPO

def starts(i, subs, tail=0.0, early=0.0):
    vd = vdur(i); dur = LEAD + vd + PAD + tail
    wts = [len(x.replace("*", "")) for x in subs]; tot = float(sum(wts)); out = []; c = 0
    for w in wts:
        out.append(max(0.0, LEAD + vd * (c / tot) - early)); c += w
    return out, dur

def rev(i, subs, idxs, tail=0.0, early=0.12):
    st, dur = starts(i, subs, tail, early)
    return [round(st[k] / dur, 4) for k in idxs]

S = []
# 1 hook
subs = ["कोई बोले, पैसा *3 साल* में *double*?", "*Stop!* *72* का यह एक *test* कर लीजिए।", "दस सेकंड में *सच* सामने आ जाएगा।", "यह है, *Rule of 72*।"]
st, _ = starts(1, subs, early=0.1)
S = []
# 1 hook
subs = ["‘*ज़मीन* ख़रीद लो, पैसा *safe* रहेगा।’", "घर के *बड़े* यही कहते हैं।", "पर क्या आपने कभी इसका *असली return* calculate किया है?", "*Let's do the math.*"]
st, _ = starts(1, subs, early=0.1)
S.append(dict(type="isohook", line1="Property vs Nifty?", line2="20 yrs. Real data.", size1=64, size2=84,
              chips=["Property ~7.8%", "Nifty ~13.5%"], chip_t=[round(st[2] + 0.2, 2), round(st[2] + 1.6, 2)],
              note="स्रोत: FundsIndia report (दिस. 2025) · 20 साल CAGR", rev=rev(1, subs, [0, 1]), subs=subs))
# 2 20-year CAGR
subs = ["*FundsIndia* की report के मुताबिक़,", "पिछले *20 साल* में *real estate* ने करीब *7.8%* सालाना दिया,", "और *Nifty 50* ने करीब *13.5%*।"]
st, dur = starts(2, subs, early=0.1); t1 = st[1] + 0.3
S.append(dict(type="isobars", title="20 साल · सालाना return (CAGR)", sub="FundsIndia report (दिस. 2025) · rupee terms", step=130, hl=[1], fmt="{:.1f}%",
              offs=[0.0, round(st[2] - t1, 2)],
              rows=[["Real estate", 7.8], ["Nifty 50", 13.5]],
              gap="Nifty आगे", gap_sub="पिछला data · भविष्य की गारंटी नहीं",
              note="स्रोत: FundsIndia via Business Today (11 दिस. 2025)",
              rev=[0.03, round(t1 / dur, 4), round(min(0.95, (st[2] + 1.6) / dur), 4)], subs=subs))
# 3 ₹1 lakh test
subs = ["पर market हाल में *गिरा* है, तो *conservative* number लेते हैं।", "*June 2026* तक, 20 साल में *Nifty 50 TRI* ने करीब *12.1%* दिया, यानी *₹1 लाख* बना करीब *₹9.8 लाख*।", "वही ₹1 लाख, *7.8%* पर, बनता करीब *₹4.5 लाख*।", "यानी लगभग *आधा*।"]
st, dur = starts(3, subs, early=0.1); t1 = st[1] + 0.55 * (st[2] - st[1])
S.append(dict(type="isobars", title="₹1 लाख · 20 साल बाद", sub="Nifty 50 TRI (FundsIndia, जून 2026) vs property 7.8%", step=130, hl=[1], fmt="₹{:.1f}L",
              offs=[round(st[2] - t1, 2), 0.0],
              rows=[["Property @7.8%", 4.5], ["Nifty 50 TRI @12.1%", 9.8]],
              gap="लगभग दोगुना", gap_sub="₹4.5L = हमारी गणना · past ≠ future",
              note="स्रोत: FundsIndia via Business Today (जून 2026) · हमारी गणना",
              rev=[0.03, round(t1 / dur, 4), round(st[3] / dur, 4)], subs=subs))
# 4 hidden costs
subs = ["और *property* में खर्च *छुपे* होते हैं।", "*Stamp duty* और *registration* मिलकर *7 से 10%* तक,", "ऊपर से *maintenance*, *property tax*,", "और बेचते वक़्त *brokerage*।"]
st, dur = starts(4, subs, early=0.1)
S.append(dict(type="isocmp", badge=10, badge_cap="तक stamp duty + registration", col_name="₹50 लाख का घर · काल्पनिक",
              seg1="खर्च", seg2="कीमत", chips_head="छुपे खर्च",
              chips=[["Stamp+reg.", "7-10%"], ["₹50L पर", "₹3.5-5L"], ["हर साल", "maint. + tax"]],
              note="स्रोत: BankBazaar · राज्य के हिसाब से अलग · हमारी गणना",
              rev=[0.0, round(st[1] / dur, 4), round((st[1] + 0.8) / dur, 4), round(st[2] / dur, 4)], subs=subs))
# 5 fair side
subs = ["पर *fair* रहना ज़रूरी है।", "Property का एक *plus* है, *rent*, आम तौर पर करीब *3% gross*।", "और *equity volatile* है।", "पिछले *एक साल* में *Nifty 50 TRI* करीब *8.7%* गिरा।"]
S.append(dict(type="lesson", rows=[dict(t="Property: rent ~3%", s="GROSS YIELD · BEFORE COSTS"), dict(t="Equity: 1 साल −8.7%", s="NIFTY 50 TRI · TO 1 OCT 2026"),
              dict(t="कोई asset हमेशा ऊपर नहीं", s="EVERY ASSET HAS RISK")], rev=rev(5, subs, [1, 2, 3]), subs=subs))
# 6 lesson
subs = ["तो *lesson* क्या है?", "*Property* मतलब घर और rent, पर *महँगी* और जल्दी *बिकती नहीं*।", "*Equity* मतलब *liquid*, पर *उतार-चढ़ाव* वाली।", "दोनों का *role* अलग है, अपने *goal* के हिसाब से समझिए।"]
S.append(dict(type="lesson", rows=[dict(t="Property = घर + rent", s="COSTLY · SLOW TO SELL"), dict(t="Equity = liquid", s="BUT VOLATILE"),
              dict(t="Goal देखकर समझें", s="DIFFERENT ROLES · NOT ADVICE")], rev=rev(6, subs, [1, 2, 3]), subs=subs))
# 7 poll
subs = ["आज का *poll*।", "आपका ज़्यादा पैसा *कहाँ* है?", "*A*: Property।", "*B*: Equity।", "*C*: दोनों बराबर।", "*Comment* में लिखिए।"]
st, dur = starts(7, subs, early=0.1)
S.append(dict(type="poll", head="आज का Poll", q="ज़्यादा पैसा कहाँ है?", opts=[["A", "Property"], ["B", "Equity"], ["C", "दोनों बराबर"]],
              ask="Comment में A, B या C लिखिए", note="सिर्फ़ जानने के लिए · कोई सलाह नहीं",
              rev=[0.0, round(st[2] / dur, 4), round(st[3] / dur, 4), round(st[5] / dur, 4)], opt_rev=[round(st[2] / dur, 4), round(st[3] / dur, 4), round(st[4] / dur, 4)], subs=subs))
# 8 outro
subs = ["काम का लगा तो *Save* कीजिए।", "यह video उस दोस्त को *Send* कीजिए, जो कहता है *ज़मीन कभी नहीं गिरती*।", "*Follow* कीजिए *TheSDTrader*।",
        "हम *SEBI registered नहीं* हैं। यह जानकारी सिर्फ़ *educational* है, *investment advice नहीं*।"]
S.append(dict(type="outro", tag="Reality Check · Hindi + English", cta=["SAVE", "SEND", "FOLLOW"], notice_hi="हम SEBI registered नहीं हैं।",
              notice_en="Educational purposes only · Not investment advice", tail=0.8, rev=[0.04, rev(8, subs, [3], tail=0.8)[0]], subs=subs))
spec = dict(brand="TheSDTrader", tagline="Educational · शैक्षणिक जानकारी · Not advice", face="assets/face_original.png",
            voice_tempo=TEMPO, lead=LEAD, pad=PAD, music_vol=0.2, sfx_vol=0.4, voice_vol=1.5, day_tag="REALITY CHECK · DAY 11",
            theme=dict(BG=[254, 250, 243], bg_delta=[-10, -18, -31], WHITE=[18, 30, 74], MUTED=[112, 102, 84], GOLD=[190, 138, 46], CARD=[255, 255, 255],
                       CARD2=[232, 218, 188], DARK=[18, 30, 74], BLUE=[255, 236, 200], ORANGE=[217, 89, 38], GREEN=[13, 159, 110], RED=[214, 60, 60],
                       PW=[255, 255, 255], SUB_HL=[255, 214, 120], BRANDC=[18, 30, 74], SLAB=[226, 214, 194],
                       SER3=[[42, 120, 214], [217, 89, 38], [13, 159, 110]]),
            cover=dict(style="s5", serif=True, face="card", tag="REALITY CHECK · EP 11", l1="Property vs", l2="Nifty?", mid="THE BIG REVEAL", graphic="steps",
                       gtitle="1 LAKH · 20 YEARS", gvals=[4.5, 9.8], glabs=["PROPERTY", "NIFTY 50 TRI"], gfmt="₹{:.1f}L", gfoot="PAST DATA · NOT A PROMISE",
                       badge="", va="", vb="", src="FundsIndia · own calc",
                       hook=[["", [["ज़मीन ", False], ["safe", True], [" है?", False]]], ["", [["20 साल का ", False], ["real data", True]]]]),
            scenes=S)
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", sum(vdur(i) + LEAD + PAD for i in range(1, 9)) + 0.8)
