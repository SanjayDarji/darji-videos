"""Free TTS via edge-tts. Reads drafts/<draft>/tts.json:
{"voice": "hi-IN-SwaraNeural", "rate": "+8%", "lines": ["...", "..."]}
Writes drafts/<draft>/voice/s1.wav... and voice/words.json with word timings (ms)."""
import asyncio, json, os, subprocess, sys
import edge_tts

draft = sys.argv[1]
d = os.path.join("drafts", draft)
cfg = json.load(open(os.path.join(d, "tts.json"), encoding="utf-8"))
os.makedirs(os.path.join(d, "voice"), exist_ok=True)


async def one(text, mp3):
    kw = dict(rate=cfg.get("rate", "+0%"), pitch=cfg.get("pitch", "+0Hz"))
    try:
        c = edge_tts.Communicate(text, cfg["voice"], boundary="WordBoundary", **kw)
    except TypeError:
        c = edge_tts.Communicate(text, cfg["voice"], **kw)
    words = []
    with open(mp3, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                a = ch["offset"] / 1e4; b = (ch["offset"] + ch["duration"]) / 1e4
                words.append([ch["text"], round(a), round(b)])
    return words


async def main():
    out = {}
    for i, line in enumerate(cfg["lines"], 1):
        mp3 = os.path.join(d, "voice", f"s{i}.mp3")
        for attempt in range(3):
            try:
                out[f"s{i}"] = await one(line, mp3); break
            except Exception as e:
                print("retry", i, e); await asyncio.sleep(3)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", "24000", "-ac", "1",
                        os.path.join(d, "voice", f"s{i}.wav")], check=True)
        os.remove(mp3)
        print(i, len(out[f"s{i}"]), "words")
    json.dump(out, open(os.path.join(d, "voice", "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

asyncio.run(main())
