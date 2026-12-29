import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
from reelkit import build_auto
L = [
 "रात 12:30 _ बजे America में फ़ैसला आया, और सुबह Nifty लाल। ये FOMC _ _ _ क्या है?",
 "FOMC _ _ _ यानी Fed की rate committee. साल में 8 meetings, एक सवाल: rate ऊपर, नीचे, या वहीं?",
 "9 दिसंबर को Fed ने rate 25 basis points बढ़ाया, 4.00% से 4.25% _ _ Vote 12-0 _ और इस साल की दूसरी बढ़ोतरी।",
 "पर असली झटका dot plot था: 18 में से 17 officials को अगले साल कम से कम 2 और बढ़ोतरी दिख रही है।",
 "अगली सुबह Sensex -673 _ _ points गिरा, Nifty -0.94% _ _ IT _ सबसे ज़्यादा।",
 "क्यों? Rate बढ़े तो Dollar मज़बूत, rupee कमज़ोर, और foreign पैसा India से निकलने का डर।",
 "सबक: अगला फ़ैसला 27 जनवरी को, India में रात 12:30 _ बजे। उस दिन position size छोटा रखो, market अक्सर आगे के इशारे पर चलता है।",
 json.load(open(os.path.join(HERE, "tts.json"), encoding="utf-8"))["lines"][-1],
]
def ix(k, tok): return next(i for i, t in enumerate(L[k].split()) if t.strip("।?!,.:").startswith(tok))
HL = ["12:30", "Nifty", "FOMC", "Fed", "8", "ऊपर", "नीचे", "वहीं", "25", "4.25%", "12-0", "दूसरी", "dot", "plot", "17", "Sensex", "-673", "-0.94%", "IT", "Dollar", "rupee", "foreign", "डर", "27", "position", "size", "इशारे", "TheSDTrader.", "Save", "Send"]
S = [
 dict(type="fwhook", night_word=ix(0, "12:30"), nifty_word=ix(0, "Nifty"), q_word=ix(0, "FOMC")),
 dict(type="whatfomc", seg=[1, "FOMC KYA HAI?"], fed_word=ix(1, "Fed"), eight_word=ix(1, "8"), up_word=ix(1, "ऊपर"), down_word=ix(1, "नीचे"), hold_word=ix(1, "वहीं")),
 dict(type="ratelift", seg=[2, "9 DEC: KYA HUA?"], hike_word=ix(2, "बढ़ाया"), range_word=ix(2, "4.00%"), vote_word=ix(2, "Vote"), second_word=ix(2, "दूसरी")),
 dict(type="dotplot", seg=[3, "ASLI JHATKA: DOT PLOT"], plot_word=ix(3, "dot"), n_word=ix(3, "17")),
 dict(type="dalal", seg=[4, "DALAL STREET PE ASAR"], sx_word=ix(4, "Sensex"), nf_word=ix(4, "Nifty"), it_word=ix(4, "IT")),
 dict(type="pipes", seg=[5, "AISA KYUN HUA?"], usd_word=ix(5, "Dollar"), inr_word=ix(5, "rupee"), fpi_word=ix(5, "foreign")),
 dict(type="nextdate", seg=[6, "TRADER KA SABAK"], date_word=ix(6, "27"), ist_word=ix(6, "12:30"), size_word=ix(6, "position"), guide_word=ix(6, "इशारे")),
]
build_auto(HERE, L, S, "FOMC DESK", dict(tag="FOMC DESK · 9 DEC 2026", l1="FED HIKE", l2="NIFTY PE ASAR?", hook="FOMC simple Hinglish mein", foot="Real data · Fed, Reuters · Educational only", art="fomcdesk"),
           notice_en="Educational only · Not investment advice", HL=HL)
sp = json.load(open(os.path.join(HERE, "spec.json"), encoding="utf-8"))
sp["layout"] = "broadcast"
sp["ticker"] = ["FED +0.25% TO 4.00-4.25% (9 DEC 2026)", "VOTE 12-0", "DOT PLOT: 2027 MEDIAN 4.6%", "SENSEX -673 PTS (10 DEC)", "NIFTY -0.94%", "NEXT FOMC: 26-27 JAN 2027", "EDUCATIONAL ONLY · NOT ADVICE"]
json.dump(sp, open(os.path.join(HERE, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
