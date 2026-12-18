import json, os, shutil, glob
BLOB = "/tmp/claude-tool-results/1dd25017-7e22-5f07-99f7-d910bfa027c0"
OUTRO_WAV = os.path.join(os.path.dirname(__file__), "..", "drafts/2026-12-11_oyo-ipo/voice/s9.wav")
OUTRO_R = "100-500 500-800 1100-1300 1300-1700 1700-1800 1800-2200 2200-2400 3000-3300 3300-3600 3600-3800 3800-4200 4200-4400 5000-5200 5200-5600 5600-6000 6000-6300 6300-6600 6800-7000 7000-7300 7300-8000 8000-8100"
OUTRO_W = "Save करो, और दोस्त को Send करो। Follow करो TheSDTrader _ _ हम SEBI registered नहीं हैं, यह सिर्फ़ educational है।"


def voice(here, blobs):
    os.makedirs(os.path.join(here, "voice"), exist_ok=True)
    for i, b in enumerate(blobs, 1):
        shutil.copy(glob.glob(f"{BLOB}/mcp-Speko-blob-{b}-*.wav")[0], os.path.join(here, "voice", f"s{i}.wav"))
    shutil.copy(OUTRO_WAV, os.path.join(here, "voice", f"s{len(blobs) + 1}.wav"))


def build(here, R, Wd, HL, S, day_tag, cover, notice_en="Educational only · Not investment advice"):
    R = list(R) + [OUTRO_R]; Wd = list(Wd) + [OUTRO_W]
    S = list(S) + [dict(type="outro", cta=[["SAVE", 0], ["SEND", 5], ["FOLLOW", 7]], notice_word=12,
                        notice_hi="हम SEBI registered नहीं हैं · सिर्फ़ educational", notice_en=notice_en, tail=0.8)]
    assert len(R) == len(Wd) == len(S), (len(R), len(Wd), len(S))
    for k, (r, w, sc) in enumerate(zip(R, Wd, S)):
        ts = [tuple(int(v) for v in p.split("-")) for p in r.split()]
        toks = w.split()
        assert len(toks) == len(ts), (k + 1, len(toks), len(ts))
        sc["words"] = [["" if x == "_" else x, a / 1000, max(b, a + 80) / 1000] for x, (a, b) in zip(toks, ts)]
        sc["hl"] = HL
    spec = dict(brand="TheSDTrader", face="assets/face_original.png", day_tag=day_tag, gap=0.3, theme="ivory", scenes=S, cover=cover)
    json.dump(spec, open(os.path.join(here, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("spec ok", len(S), "scenes")
