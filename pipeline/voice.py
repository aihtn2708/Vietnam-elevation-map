"""Record the voice descriptions of peaks and parks, once, as MP3 files, in Vietnamese and English.

    pip install -r pipeline/requirements-voice.txt      # VieNeu-TTS, runs on an ordinary CPU; ffmpeg is needed too
    python pipeline/voice.py                            # every recording that is missing or out of date
    python pipeline/voice.py P001 N001 --lang en        # only these, only English
    python pipeline/voice.py --voice "Ngọc Huyền"       # another voice; also --limit 10

    python pipeline/voice.py --share 2/8 --out parts    # one of eight machines working side by side ...
    python pipeline/voice.py --collect parts            # ... and putting their files together afterwards

The words come from web/open-data/csv/voice_texts.csv, which update.py writes from data/. The MP3 files
go to web/audio, so the website only plays files and no voice server is needed. GitHub can do the same
from the Actions tab (see .github/workflows/voice.yml).
"""
import argparse, csv, io, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

import update

TEXTS = update.OPEN / "csv" / "voice_texts.csv"
VOICES = {"vi": "Thanh Bình", "en": "Adam"}  # northern storyteller; southern voice, the clearest one in English
PACE = (8, 24)                               # characters a second; outside this the recording went wrong


def speakable(text, lang):
    """English figures in words: next to Vietnamese names the model would read 3,147 the Vietnamese way, as a decimal."""
    if lang == "vi":
        return text
    from num2words import num2words
    text = re.sub(r"(\d) ?m\b", r"\1 metres", text)
    text = re.sub(r"\b(in|since) (1[89]\d\d|20\d\d)\b", lambda m: f"{m[1]} {num2words(int(m[2]), to='year')}", text).replace("%", " percent")
    return re.sub(r"\d[\d,]*(\.\d+)?", lambda m: num2words(float(m[0].replace(",", "")) if m[1] else int(m[0].replace(",", "")), lang="en_GB").replace(",", ""), text)


def record(tts, text, voice, path):
    """One MP3 of the text. The model sometimes stumbles, so a recording of odd length is made again."""
    for _ in range(3):
        audio = tts.infer(text, voice=voice)
        seconds = len(audio) / tts.sample_rate
        if PACE[0] <= len(text) / max(seconds, .1) <= PACE[1]:
            break
    else:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        tts.save(audio, wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "48k",
                        "-metadata", "comment=Synthetic voice, VieNeu-TTS", str(path)], check=True)
    return round(seconds)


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
    p.add_argument("--lang", choices=[*VOICES, "both"], default="both")
    p.add_argument("--voice", default="", help="VieNeu-TTS voice, instead of the usual one for the language")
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
    todo = [r for r in rows if (r["place_id"] in a.places if a.places else r["status"] != "ready")]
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
        voice, path = a.voice or VOICES[lang], a.out / lang / f"{i}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        seconds = record(tts, speakable(r["text"], lang), voice, path)
        if seconds is None:
            failed.append(f"{i} {lang}")
            continue
        add_to_index(a.out, {lang: {i: {"text": update.text_key(r["text"]), "seconds": seconds, "voice": voice}}})
        print(f"{n}/{len(todo)} {i} {lang} {r['name']}: {seconds} s of speech, {time.time() - begun:.0f} s so far", flush=True)
    if failed:
        print("Not recorded, try again:", ", ".join(failed))
    return 0 if a.out != update.AUDIO else update.main([])


if __name__ == "__main__":
    sys.exit(main())
