"""Word-timestamped transcript with faster-whisper.
  transcribe.py MEDIA OUT.json [--start S --dur D] [--model small|medium] [--lang hi]
Times in OUT.json are absolute (seconds in MEDIA). Use model 'small' to scan a long
lecture section quickly, 'medium' for caption-quality text of a finished short.
Hinglish: language 'hi' gives Devanagari+English mixed text; rewrite it to clean
Roman Hinglish yourself for captions.
"""
import argparse, json, os, subprocess, tempfile
ap = argparse.ArgumentParser(); ap.add_argument("media"); ap.add_argument("out")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--dur", type=float)
ap.add_argument("--model", default="small"); ap.add_argument("--lang", default="hi")
a = ap.parse_args()
from faster_whisper import WhisperModel
tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
cmd = ["ffmpeg","-v","error","-y","-ss",str(a.start)] + (["-t",str(a.dur)] if a.dur else []) + ["-i",a.media,"-vn","-ac","1","-ar","16000",tmp]
subprocess.run(cmd, check=True)
m = WhisperModel(a.model, compute_type="int8", cpu_threads=os.cpu_count() or 4)
segs, _ = m.transcribe(tmp, language=a.lang, beam_size=5 if a.model != "small" else 1, word_timestamps=True,
                       vad_filter=True, condition_on_previous_text=False)
res = []
for s in segs:
    res.append({"start": round(s.start + a.start, 2), "end": round(s.end + a.start, 2), "text": s.text.strip(),
                "words": [[round(w.start + a.start, 2), round(w.end + a.start, 2), w.word.strip()] for w in (s.words or [])]})
    print(f"{res[-1]['start']:8.1f}  {res[-1]['text']}", flush=True)
os.unlink(tmp)
json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=0)
