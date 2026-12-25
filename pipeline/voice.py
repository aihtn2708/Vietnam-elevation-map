"""Record the voice descriptions of peaks and parks, once, as MP3 files, in Vietnamese and English.

    pip install -r pipeline/requirements-voice.txt      # VieNeu-TTS, runs on an ordinary CPU; ffmpeg is needed too
    python pipeline/voice.py                            # every recording that is missing, out of date or in an earlier voice
    python pipeline/voice.py P001 N001 --lang en        # only these, only English; also --limit 10

    python pipeline/voice.py --share 2/8 --out parts    # one of eight machines working side by side ...
    python pipeline/voice.py --collect parts            # ... and putting their files together afterwards

The words come from web/open-data/csv/voice_texts.csv, which update.py writes from data/. The MP3 files
go to web/audio, so the website only plays files and no voice server is needed. GitHub can do the same
from the Actions tab (see .github/workflows/voice.yml).

Who reads each language is set by VOICES in update.py. Most voices are part of the open model. Those in
CLOUD below only exist on vieneu.io: they need an API key from there in the environment variable
VIENEU_API_KEY, and the text is sent to that service. Without a key a stand-in from the open model
reads what has no usable recording yet, and everything else keeps the voice it has.
"""
import argparse, csv, io, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

import update

TEXTS = update.OPEN / "csv" / "voice_texts.csv"
CLOUD = {"Nicholas": "nicholas"}             # voice name: its id on https://www.vieneu.io/giong-doc
STAND_IN = "Adam"                            # of the open voices, the clearest one in English
API = os.environ.get("VIENEU_API", "https://api.vieneu.io/api/v1/audio/speech")
KEY = os.environ.get("VIENEU_API_KEY", "").strip()
PACE = (8, 24)                               # characters a second; outside this the recording went wrong


class CloudStop(Exception):
    """vieneu.io will not record any more now, for a reason that trying again at once does not solve."""


def speakable(text, lang):
    """English figures in words: next to Vietnamese names the model would read 3,147 the Vietnamese way, as a decimal."""
    if lang == "vi":
        return text
    from num2words import num2words
    text = re.sub(r"(\d) ?m\b", r"\1 metres", text)
    text = re.sub(r"\b(in|since) (1[89]\d\d|20\d\d)\b", lambda m: f"{m[1]} {num2words(int(m[2]), to='year')}", text).replace("%", " percent")
    return re.sub(r"\d[\d,]*(\.\d+)?", lambda m: num2words(float(m[0].replace(",", "")) if m[1] else int(m[0].replace(",", "")), lang="en_GB").replace(",", ""), text)


def cloud_audio(text, voice):
    """A WAV file from vieneu.io, as bytes. A short pause is waited out; a used-up allowance or a wrong key stops the work."""
    body = json.dumps({"model": "vieneu-v4", "voice": CLOUD[voice], "input": text, "response_format": "wav"}).encode()
    for wait in (5, 15, 30, 60, None):
        ask = urllib.request.Request(API, body, {"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "vietnam-elevation-map"})
        try:
            with urllib.request.urlopen(ask, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            said = e.read().decode("utf8", "replace")
            try:
                d = json.loads(said)
                d = d["error"] if isinstance(d.get("error"), dict) else d
                code, said = str(d.get("code") or ""), str(d.get("message") or said)
            except ValueError:
                code = ""
            later = e.headers.get("Retry-After", "")
            wait = min(int(later), 3600) if later.isdigit() else wait
            if e.code not in (429, 500, 502, 503, 504) or re.search("LIMIT|EXHAUSTED|EXPIRED|INACTIVE", code) or wait is None or wait > 90:
                raise CloudStop(f"vieneu.io answered {e.code} {code} {said[:200]}".strip())
        except (urllib.error.URLError, TimeoutError) as e:
            if wait is None:
                raise CloudStop(f"vieneu.io cannot be reached: {e}")
        time.sleep(wait)


def record(tts, text, voice, path):
    """One MP3 of the text. The model sometimes stumbles, so a recording of odd length is made again."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        for _ in range(2 if voice in CLOUD else 3):
            if voice in CLOUD:
                wav.write_bytes(cloud_audio(text, voice))
            else:
                tts.save(tts.infer(text, voice=voice), wav)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "48k",
                            "-metadata", "comment=Synthetic voice, VieNeu-TTS", str(path)], check=True)
            seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], check=True, capture_output=True, text=True).stdout)
            if PACE[0] <= len(text) / max(seconds, .1) <= PACE[1]:
                return round(seconds)
    path.unlink()
    return None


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
    waiting = lambda r: update.VOICES[r["language"]] in CLOUD and not KEY       # its voice needs a key that is not there
    rows = [r for r in rows if a.lang in (r["language"], "both")]
    todo = [r for r in rows if (r["place_id"] in a.places if a.places else r["status"] != "ready" and not (r["status"] == "another voice" and waiting(r)))]
    if any(map(waiting, rows)):
        name = next(update.VOICES[r["language"]] for r in rows if waiting(r))
        print(f"{name} is a voice of vieneu.io and needs VIENEU_API_KEY. Until it is there, {STAND_IN} reads new texts and older recordings stay.")
    share, shares = map(int, a.share.split("/"))
    voice_of = lambda r: STAND_IN if waiting(r) else update.VOICES[r["language"]]
    online = [r for r in todo[:a.limit or None] if voice_of(r) in CLOUD]        # one machine only, as the allowance is for the whole account
    todo = [r for r in todo[:a.limit or None] if voice_of(r) not in CLOUD][share - 1::shares] + (online if share == 1 else [])
    if not todo:
        print("Nothing to record here.")
        return 0
    tts = None
    failed, begun = [], time.time()
    for n, r in enumerate(todo, 1):
        i, lang, voice = r["place_id"], r["language"], voice_of(r)
        if voice not in CLOUD and tts is None:
            from vieneu import Vieneu
            tts = Vieneu(backend="onnx")
        path = a.out / lang / f"{i}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        new = path.with_suffix(".new.mp3")                  # the old recording stays until the new one is good
        try:
            seconds = record(tts, speakable(r["text"], lang), voice, new)
        except CloudStop as e:
            print(("::warning::" if os.environ.get("GITHUB_ACTIONS") else "") + f"{e}. {len(todo) - n + 1} recordings by {voice} are left. Run this again later, it goes on from here.")
            break
        if seconds is None:
            failed.append(f"{i} {lang}")
            continue
        new.replace(path)
        add_to_index(a.out, {lang: {i: {"text": update.text_key(r["text"]), "seconds": seconds, "voice": voice}}})
        print(f"{n}/{len(todo)} {i} {lang} {r['name']}, {voice}: {seconds} s of speech, {time.time() - begun:.0f} s so far", flush=True)
    if failed:
        print("Not recorded, try again:", ", ".join(failed))
    return 0 if a.out != update.AUDIO else update.main([])


if __name__ == "__main__":
    sys.exit(main())
