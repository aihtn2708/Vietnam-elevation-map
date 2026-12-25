"""Record the Vietnamese voice description of peaks and parks, once, as MP3 files.

    pip install -r pipeline/requirements-voice.txt      # VieNeu-TTS, runs on an ordinary CPU; ffmpeg is needed too
    python pipeline/voice.py                            # every named place whose recording is missing or out of date
    python pipeline/voice.py P001 N001                  # only these
    python pipeline/voice.py --voice "Ngọc Huyền"       # another voice; also --limit 10

The words come from web/open-data/csv/voice_texts.csv, which update.py writes from data/. The MP3 files
go to web/audio, so the website only plays files and no voice server is needed. GitHub can do the same
from the Actions tab (see .github/workflows/voice.yml).
"""
import argparse, csv, io, json, subprocess, sys, tempfile, time
from pathlib import Path

import update

TEXTS = update.OPEN / "csv" / "voice_texts.csv"
INDEX = update.AUDIO / "index.json"
VOICE = "Thanh Bình"                         # male, northern, storytelling
PACE = (8, 24)                               # characters a second; outside this the recording went wrong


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
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-ar", "44100", "-ac", "1", "-b:a", "64k",
                        "-metadata", "comment=Synthetic voice, VieNeu-TTS", str(path)], check=True)
    return round(seconds)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("places", nargs="*", help="place numbers such as P001 or N001; default: all that need it")
    p.add_argument("--voice", default=VOICE)
    p.add_argument("--limit", type=int, default=0, help="stop after this many")
    a = p.parse_args()
    if update.main([]):                                     # texts must be up to date first
        return 1
    rows = list(csv.DictReader(io.StringIO(TEXTS.read_text("utf-8-sig"))))
    unknown = set(a.places) - {r["place_id"] for r in rows}
    if unknown:
        print("No text for", ", ".join(sorted(unknown)), "(a peak needs a name first)")
        return 1
    todo = [r for r in rows if (r["place_id"] in a.places if a.places else r["status"] != "ready")]
    todo = todo[:a.limit or None]
    if not todo:
        print("Every recording is up to date.")
        return 0
    from vieneu import Vieneu
    tts = Vieneu(backend="onnx")
    update.AUDIO.mkdir(parents=True, exist_ok=True)
    made, failed, begun = json.loads(INDEX.read_text("utf8")) if INDEX.exists() else {}, [], time.time()
    for n, r in enumerate(todo, 1):
        i = r["place_id"]
        seconds = record(tts, r["text"], a.voice, update.AUDIO / f"{i}.mp3")
        if seconds is None:
            failed.append(i)
            continue
        made[i] = {"text": update.text_key(r["text"]), "seconds": seconds, "voice": a.voice, "language": "vi"}
        INDEX.write_text(json.dumps(dict(sorted(made.items())), ensure_ascii=False, indent=1), "utf8")
        print(f"{n}/{len(todo)} {i} {r['name']}: {seconds} s of speech, {time.time() - begun:.0f} s so far", flush=True)
    if failed:
        print("Not recorded, try again:", ", ".join(failed))
    return update.main([])


if __name__ == "__main__":
    sys.exit(main())
