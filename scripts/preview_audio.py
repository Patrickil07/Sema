"""Pre-make natural audio for the browser preview of the learning page.

A browser preview can't run Sema's voices, so every word the page can say is rendered once
with Kokoro (Spanish words with a Spanish voice, English words with an English one) and
shipped as small script files next to the page: dist/learn-preview/audio/<lang>-<n>.js.

    python scripts/preview_audio.py --model-dir <folder with kokoro-v1.0.onnx and voices-v1.0.bin>
"""
import argparse, base64, json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sema.learn.lessons import lessons
from sema.learn.data_everyday import EVERYDAY

SHARDS = 8                     # per language; must match AUDIO_SHARDS in build_preview.py
VOICES = {"es": ("ef_dora", "es"), "en": ("af_heart", "en-us")}
SAMPLE = ("La educación es la herramienta más importante para transformar la sociedad. Los estudiantes de la "
          "universidad estudian historia, biología y filosofía con mucha curiosidad. El presidente anunció una nueva "
          "política económica, pero muchas personas están preocupadas por la inflación. Mi hermana está embarazada y "
          "actualmente trabaja en una librería.")


def items() -> list[tuple[str, str]]:
    """Every (text, language) the page can say: word pairs, quiz answers, everyday words, the sample."""
    out = set()
    def add(t, l):
        t = (t or "").strip()
        if t:
            out.add((t, l))
    first = lambda s: re.split(r"[,(]", s)[0].strip()
    for lesson in lessons():
        for es, en in lesson["pairs"]:
            add(es, "es"); add(en, "en"); add(first(en), "en"); add(first(es), "es")
    for row in EVERYDAY:
        add(row[0], "en"); add(row[1], "es"); add(row[0].split(",")[0], "en"); add(row[1].split(",")[0], "es")
    add(SAMPLE, "es")
    for w in re.findall(r"\w+", SAMPLE):      # Read mode: tapping a word in the sample says it
        add(w, "es")
    return sorted(out)


def key(text, lang):
    return lang + "|" + text.strip().lower()


def shard(k):
    h = 0
    for c in k:
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return h % SHARDS


def render(model_dir: Path, cache: Path, out: Path):
    from kokoro_onnx import Kokoro
    tts = Kokoro(str(model_dir / "kokoro-v1.0.onnx"), str(model_dir / "voices-v1.0.bin"))
    cache.mkdir(parents=True, exist_ok=True)
    shards = {}
    for i, (text, lang) in enumerate(items()):
        mp3 = cache / f"{lang}-{abs(hash_text(text)):016x}.mp3"
        if not mp3.exists():
            voice, code = VOICES[lang]
            samples, sr = tts.create(text if text[-1] in ".!?" else text + ".", voice=voice, speed=0.95, lang=code)
            pcm = (samples.clip(-1, 1) * 32767).astype("<i2").tobytes()
            trim = "silenceremove=start_periods=1:start_threshold=-50dB"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
                            "-af", f"{trim},areverse,{trim},areverse,apad=pad_dur=0.05", "-b:a", "40k", str(mp3)],
                           input=pcm, check=True)
        k = key(text, lang)
        shards.setdefault(f"{lang}-{shard(k)}", {})[k] = base64.b64encode(mp3.read_bytes()).decode()
    out.mkdir(parents=True, exist_ok=True)
    for sid, clips in shards.items():
        (out / f"{sid}.js").write_text(f"semaAudio({json.dumps(sid)},{json.dumps(clips, ensure_ascii=False)});\n",
                                       encoding="utf-8")
    print(f"{sum(len(c) for c in shards.values())} clips in {len(shards)} files")


def hash_text(text):
    import hashlib
    return int(hashlib.sha1(text.encode()).hexdigest()[:15], 16)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", type=Path, required=True)
    ap.add_argument("--cache", type=Path, default=ROOT / "dist" / "audio-cache")
    a = ap.parse_args()
    render(a.model_dir, a.cache, ROOT / "dist" / "learn-preview" / "audio")
