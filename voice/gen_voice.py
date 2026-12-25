"""Record the voice descriptions of peaks and parks with VieNeu-TTS, in Vietnamese and English.

Usage (from the repository root):
    pip install -r voice/requirements.txt           # ffmpeg must be on PATH
    python pipeline/update.py                       # refresh voice/scripts.json from data/
    python voice/gen_voice.py                       # every clip that is missing, out of date or in another voice
    python voice/gen_voice.py --only P001 --force   # redo one place; several: --only P001,N001
    python voice/gen_voice.py --list-voices
    python pipeline/update.py                       # put the new clips on the map

It works like voice/gen_voice.py in https://github.com/aihtn2708/train-for-trail, with the same options.
VieNeu-TTS v3 Turbo is an open model (Apache-2.0) and runs on an ordinary CPU: no account, no key, no cost.
The first run downloads it from Hugging Face into vieneu-model/, which git ignores.

voice/scripts.json holds the text of every clip, as "vi/<place>" and "en/<place>". The clips go to
web/audio/<language>/<place>.mp3. web/audio/index.json notes which text and voice each one was made from,
so a clip whose text has changed is found and recorded again.

GitHub can do all of this from the Actions tab ("Record voices"). It shares the work between machines:
    python voice/gen_voice.py --share 2/8 --out parts    # one of eight machines
    python voice/gen_voice.py --collect parts            # add their clips to web/audio
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent / "web" / "audio"
VOICES = {"vi": "Mỹ Duyên", "en": "Adam"}    # who reads each language. pipeline/update.py uses this too
MODEL, CODEC = "pnnbao-ump/VieNeu-TTS-v3-Turbo", "OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX"
LONGEST = 170                                # characters read in one go; the voice stays steadier in short pieces
GAP = .28                                    # seconds of silence between pieces
PACE = (7, 27)                               # characters a second; outside this a piece went wrong
STEPS = re.compile(r"\s+(?=(?:The terrain|The vegetation|Về địa hình|Về thảm thực vật): )")


def text_key(text):
    """Short fingerprint of a text, to see whether it has changed."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def speakable(text, lang):
    """English figures in words: next to Vietnamese names the model would read 3,147 the Vietnamese way, as a decimal."""
    if lang == "vi":
        return text
    from num2words import num2words
    text = re.sub(r"(\d) ?m\b", r"\1 metres", text)
    text = re.sub(r"\b(in|since) (1[89]\d\d|20\d\d)\b", lambda m: f"{m[1]} {num2words(int(m[2]), to='year')}", text).replace("%", " percent")
    return re.sub(r"\d[\d,]*(\.\d+)?", lambda m: num2words(float(m[0].replace(",", "")) if m[1] else int(m[0].replace(",", "")), lang="en_GB").replace(",", ""), text)


def chunks(text):
    """Sentences, joined while they are short and cut at a comma when they are long."""
    out = []
    for p in re.split(r"(?<=[.!?])\s+", text):
        while len(p) > LONGEST:
            cut = p.rfind(", ", 40, LONGEST) + 1 or p.rfind(" ", 0, LONGEST)
            out.append(p[:cut].strip())
            p = p[cut:].strip()
        if out and len(out[-1]) + len(p) < LONGEST and out[-1][-1] in ".!?":
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def load(folder):
    """VieNeu-TTS v3 Turbo on the CPU, from plain files: ONNX Runtime refuses weights outside the model folder."""
    from huggingface_hub import snapshot_download
    from vieneu import Vieneu
    from vieneu._v3_turbo_engine import onnx_runtime_lite as orl
    snapshot_download(MODEL, allow_patterns=["config.json", "onnx_update/*", "*.json"], local_dir=str(folder))
    codec, start = snapshot_download(CODEC, local_dir=str(folder / "codec")), orl.OnnxV3LiteEngine.__init__

    def start_here(self, *args, **options):
        options.setdefault("codec_dir", codec)
        start(self, *args, **options)
    orl.OnnxV3LiteEngine.__init__ = start_here
    return Vieneu(onnx_dir=str(folder / "onnx_update"))


def record(tts, text, voice, path, speed, pause, temperature):
    """One MP3 of the text, and its length. The model sometimes stumbles, so a piece of odd length is read again."""
    rate, sound = tts.sample_rate, []
    for step in STEPS.split(text):
        for piece in chunks(step):
            for _ in range(4):
                wav = np.asarray(tts.infer(piece, voice=voice, temperature=temperature), dtype=np.float32).reshape(-1)
                if len(piece) < 25 or PACE[0] <= len(piece) / max(len(wav) / rate, .1) <= PACE[1]:
                    break
            else:
                return None
            sound += [wav, np.zeros(int(rate * GAP), np.float32)]
        sound[-1] = np.zeros(int(rate * pause), np.float32)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        tts.save(np.concatenate(sound[:-1]), wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", f"atempo={speed},loudnorm=I=-18:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "48k",
                        "-metadata", "comment=Synthetic voice, VieNeu-TTS", str(path)], check=True)
    return round(sum(map(len, sound[:-1])) / rate / speed)


def read_index(folder):
    path = folder / "index.json"
    return json.loads(path.read_text("utf8")) if path.exists() else {}


def add_to_index(folder, new):
    index = read_index(folder)
    for lang, entries in new.items():
        index[lang] = dict(sorted({**index.get(lang, {}), **entries}.items()))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.json").write_text(json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=1), "utf8")


def collect(parts, out):
    """Clips made on several machines, put together in one folder."""
    count = 0
    for part in sorted(Path(parts).rglob("index.json")):
        for mp3 in part.parent.rglob("*.mp3"):
            target = out / mp3.relative_to(part.parent)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mp3, target)
            count += 1
        add_to_index(out, json.loads(part.read_text("utf8")))
    print(f"{count} clips added. Now run: python pipeline/update.py")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scripts", type=Path, default=HERE / "scripts.json", help="text of every clip, written by pipeline/update.py")
    p.add_argument("--out", type=Path, default=AUDIO)
    p.add_argument("--lang", choices=[*VOICES, "both"], default="both")
    p.add_argument("--voice-vi", default=VOICES["vi"])
    p.add_argument("--voice-en", default=VOICES["en"])
    p.add_argument("--only", help="comma-separated place numbers, such as P001,N001")
    p.add_argument("--force", action="store_true", help="record again, even if a clip is up to date")
    p.add_argument("--list-voices", action="store_true")
    p.add_argument("--speed-en", type=float, default=.88, help="English playback speed (pitch kept); slower helps with the Vietnamese names")
    p.add_argument("--speed-vi", type=float, default=1)
    p.add_argument("--step-pause", type=float, default=.9, help="seconds of silence before terrain and vegetation")
    p.add_argument("--temperature", type=float, default=.65, help="lower is steadier")
    p.add_argument("--model-dir", type=Path, default=HERE.parent / "vieneu-model", help="where the model files are kept")
    p.add_argument("--share", default="1/1", help="which part of the work to do, such as 2/8")
    p.add_argument("--collect", help="add the clips in this folder to --out and stop")
    a = p.parse_args()
    if a.collect:
        return collect(a.collect, a.out)
    if a.list_voices:
        for v in load(a.model_dir).list_preset_voices():
            print(v)
        return
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed to write MP3 files. Install it and try again.")

    scripts, made = json.loads(a.scripts.read_text("utf8")), read_index(AUDIO)
    voice, speed = {"vi": a.voice_vi, "en": a.voice_en}, {"vi": a.speed_vi, "en": a.speed_en}
    only = {x.strip() for x in a.only.split(",") if x.strip()} if a.only else set()
    unknown = only - {k.split("/")[1] for k in scripts}
    if unknown:
        sys.exit(f"No text for {', '.join(sorted(unknown))}. A peak needs a name first, then run python pipeline/update.py")

    def ready(lang, i, text):
        clip = made.get(lang, {}).get(i)
        return clip and clip["text"] == text_key(text) and clip["voice"] == voice[lang] and (AUDIO / lang / f"{i}.mp3").exists()
    todo = [(*key.split("/"), text) for key, text in scripts.items()]
    todo = [(lang, i, text) for lang, i, text in todo if a.lang in (lang, "both") and (not only or i in only) and (a.force or not ready(lang, i, text))]
    share, shares = map(int, a.share.split("/"))
    todo = todo[share - 1::shares]
    if not todo:
        print("Every clip is up to date.")
        return
    tts, failed, begun = load(a.model_dir), [], time.time()
    for n, (lang, i, text) in enumerate(todo, 1):
        seconds = record(tts, speakable(text, lang), voice[lang], a.out / lang / f"{i}.mp3", speed[lang], a.step_pause, a.temperature)
        if seconds is None:
            failed.append(f"{lang}/{i}")
            continue
        add_to_index(a.out, {lang: {i: {"text": text_key(text), "seconds": seconds, "voice": voice[lang]}}})
        print(f"[{n}/{len(todo)}] {lang}/{i}, {voice[lang]}: {seconds} s, {time.time() - begun:.0f} s so far", flush=True)
    if failed:
        print("Not recorded, try again:", ", ".join(failed))
    print("Done:", a.out)


if __name__ == "__main__":
    main()
