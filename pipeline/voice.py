"""Record the voice descriptions of peaks and parks, once, as MP3 files, in Vietnamese and English.

    pip install -r pipeline/requirements-voice.txt      # ffmpeg is needed too
    python pipeline/voice.py                            # every recording that is missing, out of date or in an earlier voice
    python pipeline/voice.py P001 N001 --lang en        # only these, only English; also --limit 10
    python pipeline/voice.py --all                      # everything again

    python pipeline/voice.py --share 2/8 --out parts    # one of eight machines working side by side ...
    python pipeline/voice.py --collect parts            # ... and putting their files together afterwards

The voices are part of VieNeu-TTS v3 Turbo, an open model (Apache-2.0) that comes from Hugging Face on the
first run (https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) and runs on an ordinary CPU: no account,
no key, no cost. Who reads each language is set by VOICES in update.py.

The words come from web/open-data/csv/voice_texts.csv, which update.py writes from data/. The MP3 files
go to web/audio, so the website only plays files and no voice server is needed. GitHub can do the same
from the Actions tab (see .github/workflows/voice.yml).
"""
import argparse, csv, io, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import numpy as np

import update

TEXTS = update.OPEN / "csv" / "voice_texts.csv"
SPEED = {"vi": 1, "en": .88}                 # English a little slower, at the same pitch, as it is full of Vietnamese names
LONGEST = 170                                # characters read in one go; the voice stays steadier in short pieces
GAP, PAUSE = .28, .9                         # seconds of silence between pieces, and before terrain and vegetation
CALM = .65                                   # temperature: lower is steadier
PACE = (7, 27)                               # characters a second; outside this a piece went wrong
PARTS = re.compile(r"\s+(?=(?:The terrain|The vegetation|Về địa hình|Về thảm thực vật): )")


def speakable(text, lang):
    """English figures in words: next to Vietnamese names the model would read 3,147 the Vietnamese way, as a decimal."""
    if lang == "vi":
        return text
    from num2words import num2words
    text = re.sub(r"(\d) ?m\b", r"\1 metres", text)
    text = re.sub(r"\b(in|since) (1[89]\d\d|20\d\d)\b", lambda m: f"{m[1]} {num2words(int(m[2]), to='year')}", text).replace("%", " percent")
    return re.sub(r"\d[\d,]*(\.\d+)?", lambda m: num2words(float(m[0].replace(",", "")) if m[1] else int(m[0].replace(",", "")), lang="en_GB").replace(",", ""), text)


def pieces(text):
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


def record(tts, text, lang, voice, path):
    """One MP3 of the text. The model sometimes stumbles, so a piece of odd length is read again."""
    rate, sound = tts.sample_rate, []
    for part in PARTS.split(text):
        for piece in pieces(part):
            for _ in range(4):
                wav = np.asarray(tts.infer(piece, voice=voice, temperature=CALM), dtype=np.float32).reshape(-1)
                if len(piece) < 25 or PACE[0] <= len(piece) / max(len(wav) / rate, .1) <= PACE[1]:
                    break
            else:
                return None
            sound += [wav, np.zeros(int(rate * GAP), np.float32)]
        sound[-1] = np.zeros(int(rate * PAUSE), np.float32)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        tts.save(np.concatenate(sound[:-1]), wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", f"atempo={SPEED[lang]},loudnorm=I=-18:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "48k",
                        "-metadata", "comment=Synthetic voice, VieNeu-TTS", str(path)], check=True)
    return round(sum(map(len, sound[:-1])) / rate / SPEED[lang])


def add_to_index(folder, new):
    """Note which text each recording was made from, so an outdated one can be found."""
    path = folder / "index.json"
    index = json.loads(path.read_text("utf8")) if path.exists() else {}
    for lang, entries in new.items():
        index[lang] = dict(sorted({**index.get(lang, {}), **entries}.items()))
    path.write_text(json.dumps(dict(sorted(index.items())), ensure_ascii=False, indent=1), "utf8")


def collect(parts):
    for part in sorted(Path(parts).rglob("index.json")):
        add_to_index(update.AUDIO, json.loads(part.read_text("utf8")))
        for mp3 in part.parent.rglob("*.mp3"):
            target = update.AUDIO / mp3.relative_to(part.parent)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mp3, target)
    return update.main([])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("places", nargs="*", help="place numbers such as P001 or N001; default: all that need it")
    p.add_argument("--lang", choices=[*update.VOICES, "both"], default="both")
    p.add_argument("--all", action="store_true", help="record everything again")
    p.add_argument("--limit", type=int, default=0, help="stop after this many")
    p.add_argument("--share", default="1/1", help="which part of the work to do, such as 2/8")
    p.add_argument("--out", type=Path, default=update.AUDIO, help="folder to write to, instead of web/audio")
    p.add_argument("--collect", help="add the recordings from this folder to web/audio and stop")
    a = p.parse_args()
    if a.collect:
        return collect(a.collect)
    if update.main([]):                                     # texts must be up to date first
        return 1
    rows = list(csv.DictReader(io.StringIO(TEXTS.read_text("utf-8-sig"))))
    unknown = set(a.places) - {r["place_id"] for r in rows}
    if unknown:
        print("No text for", ", ".join(sorted(unknown)), "(a peak needs a name first)")
        return 1
    rows = [r for r in rows if a.lang in (r["language"], "both")]
    todo = [r for r in rows if (r["place_id"] in a.places if a.places else a.all or r["status"] != "ready")]
    share, shares = map(int, a.share.split("/"))
    todo = todo[:a.limit or None][share - 1::shares]
    if not todo:
        print("Every recording is up to date.")
        return 0
    from vieneu import Vieneu
    tts = Vieneu(backend="onnx")
    failed, begun = [], time.time()
    for n, r in enumerate(todo, 1):
        i, lang = r["place_id"], r["language"]
        voice, path = update.VOICES[lang], a.out / lang / f"{i}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        seconds = record(tts, speakable(r["text"], lang), lang, voice, path)
        if seconds is None:
            failed.append(f"{i} {lang}")
            continue
        add_to_index(a.out, {lang: {i: {"text": update.text_key(r["text"]), "seconds": seconds, "voice": voice}}})
        print(f"{n}/{len(todo)} {i} {lang} {r['name']}, {voice}: {seconds} s, {time.time() - begun:.0f} s so far", flush=True)
    if failed:
        print("Not recorded, try again:", ", ".join(failed))
    return 0 if a.out != update.AUDIO else update.main([])


if __name__ == "__main__":
    sys.exit(main())
