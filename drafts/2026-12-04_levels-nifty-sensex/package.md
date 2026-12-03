# REFERENCE LEVELS · 4 DEC: Nifty & Sensex (DRAFT, new style)
neon_reel ivory (same look as the Reality Check series). New scenes: lvhook, ladder, rules3; cover art: levels.
Build: python3 -I build_spec.py && python3 -I ../../tools/neon_reel.py . render (needs Anton font).

**Status:** draft, awaiting owner approval. New style (daily levels), so it is kept in drafts/, not reels/.
**Series:** Technical Analysis Simplified (daily "reference levels" format). No DAY tag used.

## Topic and angle
Formula pivot levels (R2, R1, Pivot, S1, S2) for Nifty 50 and Sensex for the next session, shown as reference points with a
"how to read" scene (not buy/sell, levels can break, watch the reaction, use a stop loss).

## Audience and objective
Hindi/Gujarati retail traders. Objective: saves and follows; teach that levels are reference points, not calls.

## Hooks
1. "कल के LEVELS: Nifty · Sensex" (picked: clear, saveable, matches the cover)
2. "Pivot formula से कल के 2 support और 2 resistance"
3. "3 numbers से कल के levels: High, Low, Close"

## Data and sources
- 3 Dec 2026 daily bars, Yahoo Finance (^NSEI, ^BSESN), checked against 5-minute data on 3 Dec evening.
  - Nifty 50: H 25,820.00 · L 25,480.75 · C 25,648.50
  - Sensex: H 84,176.95 · L 83,001.21 · C 83,367.37
- Formula: P = (H+L+C)/3 · R1 = 2P−L · S1 = 2P−H · R2 = P+(H−L) · S2 = P−(H−L)
  - Nifty 50: R2 25,989 · R1 25,819 · P 25,650 · S1 25,480 · S2 25,311
  - Sensex: R2 84,691 · R1 84,029 · P 83,515 · S1 82,853 · S2 82,339
- "Strong" is not used on screen: pivot levels have no proven strength, and calling them strong implies they will hold.

## Script (voice in Hindi, Speko Cartesia Kabir, speed 1.1, no extra tempo; word timings from Speko transcription)
| # | Time | Hindi voice | English meaning |
|---|---|---|---|
| 1 | 0.0–7.5 | कल, शुक्रवार चार दिसंबर के लिए, निफ़्टी और सेंसेक्स के रेफ़रेंस लेवल्स, एक नज़र में। सेव कर लीजिए। | Tomorrow, Friday 4 Dec: Nifty and Sensex reference levels at a glance. Save it. |
| 2 | 7.5–18.1 | पहले निफ़्टी। तीन दिसंबर के हाई, लो और क्लोज़ पर पिवट फ़ॉर्मूला लगाया। ऊपर दो रेज़िस्टेंस, आर वन और आर टू। नीचे दो सपोर्ट, एस वन और एस टू। | First Nifty. Pivot formula on 3 Dec H/L/C. Two resistances above, two supports below. |
| 3 | 18.1–25.3 | अब सेंसेक्स। इसी फ़ॉर्मूले से, ऊपर आर वन और आर टू, नीचे एस वन और एस टू। हर लेवल स्क्रीन पर है। | Now Sensex, same formula. Every level is on screen. |
| 4 | 25.3–33.0 | याद रखिए, ये बाय या सेल के लेवल नहीं हैं। लेवल टूट भी सकता है। लेवल पर प्राइस का रिएक्शन देखिए, और हमेशा स्टॉप लॉस रखिए। | These are not buy/sell levels. Levels can break. Watch the reaction; always use a stop loss. |
| 5 | 33.0–42.5 | रोज़ ऐसे ही लेवल्स के लिए, द एस डी ट्रेडर को फ़ॉलो कीजिए। हम सेबी रजिस्टर्ड नहीं हैं। यह जानकारी सिर्फ़ शैक्षणिक है, निवेश सलाह नहीं। | Follow The SD Trader for daily levels. Not SEBI-registered; educational only, not advice. |

## Storyboard and visuals (timings above are for the voice clips; video is 45.7 s with 0.3 s gaps)
1. Hook: date pill, "कल के LEVELS", "NIFTY · SENSEX", "2 Resistance / 2 Support" cards pop in.
2. Nifty ladder: 3 Dec H/L/C line, then Pivot, R1, R2, S1, S2 draw in one by one (highlighted as named).
3. Sensex ladder: same animation.
4. How to read: three cards (✕ not a call, ! can break, ✓ reaction + stop loss).
5. Outro: owner's face (circle, unaltered), TheSDTrader large, red SEBI notice box.
Brand avatar + TheSDTrader + LEVELS pill on every frame (inside the safe area). Hindi subtitles with gold keywords.
Sound: original code-made beat (Am-F-C-G), whoosh on cuts, chime in the "how to read" scene. No copyrighted audio.

## Cover
Date pill, "कल के LEVELS / NIFTY · SENSEX", two cards with R2/R1/S1/S2 for each index, face, "Save करें · Reference only",
TheSDTrader and the not-SEBI-registered line. Key content within the central 1080x1440.

## Caption, CTA, hashtags
See caption.txt (contains SEBI, both notices, source and date, 7 hashtags incl. #TheSDTrader). CTA: save + comment.
Pinned comment: "ये formula से बने reference levels हैं, buy/sell calls नहीं। आप कौन-सा indicator साथ में देखते हैं?"

## Posting notes
- Must go out before the market opens on 4 Dec (by about 09:00 IST). The daily Action posts at 19:00 IST, so the same-day
  slot is the evening of 3 Dec. After 4 Dec the Reel is out of date: do not queue it later.
- Do not post a "levels hit" follow-up or any P&L.
