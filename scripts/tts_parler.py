"""Natural Hindi TTS with AI4Bharat Indic Parler-TTS (Apache-2.0) + faster-whisper word timings.
drafts/<draft>/tts.json: {"engine":"parler","speaker_desc":"...","lines":[tts text...]}
Writes voice/sK.wav and voice/words.json ([[word, start_ms, end_ms], ...] per clip, from whisper)."""
import json, os, sys, torch, soundfile as sf
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

draft = sys.argv[1]; d = os.path.join("drafts", draft)
cfg = json.load(open(os.path.join(d, "tts.json"), encoding="utf-8"))
os.makedirs(os.path.join(d, "voice"), exist_ok=True)
torch.set_num_threads(os.cpu_count() or 4)
if cfg.get("engine") == "kokoro":
    import numpy as np
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="h")
    for i, line in enumerate(cfg["lines"], 1):
        out = os.path.join(d, "voice", f"s{i}.wav")
        chunks = [a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(line, voice=cfg.get("voice", "hf_alpha"), speed=cfg.get("speed", 1.0))]
        sf.write(out, np.concatenate(chunks), 24000); print("tts", i, flush=True)
    cfg["lines_done"] = True
M = "ai4bharat/indic-parler-tts"
if cfg.get("lines_done"): cfg["lines_skip"] = True
if not cfg.get("lines_skip"):
    model = ParlerTTSForConditionalGeneration.from_pretrained(M, token=os.environ.get("HF_TOKEN") or None).eval()
    tok = AutoTokenizer.from_pretrained(M, token=os.environ.get("HF_TOKEN") or None)
    dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    sr = model.config.sampling_rate
    desc = cfg.get("speaker_desc") or "Divya speaks in a warm, natural, expressive storytelling tone at a moderate pace. The recording is very clear, close-up, with no background noise."
    di = dtok(desc, return_tensors="pt")
for i, line in enumerate([] if cfg.get("lines_skip") else cfg["lines"], 1):
    out = os.path.join(d, "voice", f"s{i}.wav")
    if os.path.exists(out) and not cfg.get("force"): continue
    torch.manual_seed(cfg.get("seed", 7))
    p = tok(line, return_tensors="pt")
    with torch.no_grad():
        g = model.generate(input_ids=di.input_ids, attention_mask=di.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask, do_sample=True, temperature=cfg.get("temperature", 0.8))
    sf.write(out, g.cpu().numpy().squeeze(), sr)
    print("tts", i, flush=True)

from faster_whisper import WhisperModel
wm = WhisperModel(cfg.get("whisper", "small"), device="cpu", compute_type="int8")
res = {}
for i, line in enumerate(cfg["lines"], 1):
    segs, _ = wm.transcribe(os.path.join(d, "voice", f"s{i}.wav"), language="hi", word_timestamps=True, initial_prompt=line)
    ws = []
    for s in segs:
        for w in (s.words or []): ws.append([w.word.strip(), round(w.start * 1000), round(w.end * 1000)])
    res[f"s{i}"] = ws
    print("stt", i, len(ws), flush=True)
json.dump(res, open(os.path.join(d, "voice", "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
