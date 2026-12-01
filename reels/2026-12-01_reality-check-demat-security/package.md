# REALITY CHECK · DAY 17 — Demat & Trading Account Security

Posted as a normal Reel and a Trial Reel (`-trial` folder, MANUAL graduation).
Renderer: tools/neon_reel.py, ivory theme. New scenes: lock, chat, otp, split, freeze.

## Script (voice, Hinglish)
1. आपका demat account safe है? 2025 में Indians ने cyber fraud में ₹22,495 करोड़ गँवाए, करीब 76% investment frauds से।
2. Fake trading apps, WhatsApp tips groups, OTP माँगने वाले calls। Broker कभी OTP या password नहीं माँगता।
3. Check 1: login पर 2FA, broker दे तो authenticator TOTP। Code हर 30 second बदलता है।
4. Check 2: DDPI = limited permission (sell पर deliver)। हर sale खुद approve करनी है तो TPIN से eDIS।
5. Check 3: depository alerts पढ़ो; कुछ अजीब हो तो SEBI framework से trading account freeze करा सकते हो।
6. Poll: A हाँ · B अभी नहीं · C TOTP क्या है?
7. Save/Send, fraud हो तो 1930, Follow + SEBI notice.

## Sources
- ₹22,495 crore lost to cybercrime in 2025, ~76% investment frauds; data sourced from MHA (ThePrint, 21 Feb 2026): https://theprint.in/india/cybercrime-saw-24-spike-in-2025-indians-lost-rs-22495-crore-mainly-in-investment-scams/2859930
- SEBI circular SEBI/HO/MIRSD/POD-1/P/CIR/2024/4, 12 Jan 2024: voluntary freezing/blocking of online access to trading accounts, effective 1 July 2024: https://www.sebi.gov.in/legal/circulars/jan-2024/ease-of-doing-investments-by-investors-facility-of-voluntary-freezing-blocking-of-trading-accounts-by-clients_80597.html ; https://nsearchives.nseindia.com/content/circulars/INSP62822.pdf
- DDPI is limited-purpose and optional; eDIS with TPIN/OTP per sale, authorisation valid for the day: https://zerodha.com/z-connect/varsity/what-is-ddpi-in-the-stock-market ; https://fyers.in/api-docs/v3/api/account/edis-ddpi/
- 1930 helpline / cybercrime.gov.in: national cyber crime reporting.
- On-screen SMS ("50 shares debited") and scam messages are illustrative.

## Corrected / dropped from the plan
- Plan said DDPI ensures shares can't move without your permission. Not quite: DDPI pre-authorises the broker for limited purposes; eDIS/TPIN is the per-sale approval route. Script states this correctly.
- Dropped dramatic unsourced line about portals being "saaf" overnight / random penny-stock trades.
- "Brokers ke security loopholes" framing dropped.

## Manual
Pin the poll comment (A / B / C).
