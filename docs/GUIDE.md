# Guide

How to run, update and extend the map. For what it is and why it exists, see the [README](../README.md).

- [Folders](#folders)
- [Run it](#run-it)
- [Rebuild the data](#rebuild-the-data)
- [Method](#method)
- [Languages and voices](#languages-and-voices)
- [Suggestions from the map](#suggestions-from-the-map)
- [Icon and link preview](#icon-and-link-preview)

## Folders

```
data/         files to edit, with their dictionary
pipeline/     Python that checks and builds everything
voice/        texts and generator for the recordings
functions/    the one piece of code that runs on Cloudflare
web/          the website as it goes online
  data/         terrain, outlines, peaks and parks for the map
  audio/        recordings, in vi/ and en/
  open-data/    the dataset to download
docs/         this guide and the pictures
.github/      automation and the suggestion template
```

**What happens when someone names a peak:** the row in `data/peaks.csv` is changed → GitHub Actions runs `update.py`, which checks it and updates the climb, the texts and the dataset → Cloudflare Pages puts it online → "Record voices" is run from the Actions tab → the recording replaces the browser's voice.

## Run it

    cd web
    python3 -m http.server 8000

Open http://localhost:8000. Opening `index.html` straight from disk does not work, because browsers block data loading from `file://`.

## Rebuild the data

After editing `data/`, this is all it takes. It needs no download and runs in seconds:

    pip install -r pipeline/requirements.txt
    python pipeline/update.py

GitHub does the same after every change to `main`, and the live map updates a minute or two later.

The terrain and the provinces are built separately, and only need it when they change. The first run downloads about 85 MB to `pipeline/cache`:

    python pipeline/build.py      # terrain and provinces for the map, in web/data
    python pipeline/export.py     # their open dataset, in web/open-data

| File | Contents |
|---|---|
| `pipeline/update.py` | Checks `data/` and updates the map and dataset from it |
| `pipeline/tables.py` | The tables of the open dataset and the meaning of their columns |
| `pipeline/build.py` | Grid, provinces and relief tiles for the map |
| `pipeline/export.py` | Province tables and rasters of the open dataset |
| `pipeline/places.py` | Provinces, codes and mergers |
| `pipeline/evidence.py` | Official province figures and the list of sources |
| `pipeline/former_communes.csv` | Which former province each of today's communes was in |
| `voice/gen_voice.py` | Records the voice descriptions, reading them from `voice/scripts.json` |
| `functions/api/suggest.js` | Receives suggestions from the form on the map |

## Method

1. Cut the NASA SRTM30 tile E100N40 to Vietnam: one cell is about 1 km².
2. Give each cell to the province that contains its centre, using full-resolution outlines.
3. Weight every cell by its true area, since cells shrink towards the north.
4. Rebuild the 63 former provinces by joining today's communes. Official commune codes run in one block per former province.
5. Find every summit in the grid. Put a name on one only if a published position and height match it, then add each province's most prominent unnamed summits until it has six.
6. Find each summit's foothills: the lowest ground on the Vietnamese side within 10 km. The climb is the summit's height minus that. Foothills measure the mountain; they are not where a hiking trail starts. Where a popular start is known, such as Trạm Tôn for Fansipan, the map shows it too (`trail_start` in `data/peaks.csv`).
7. Fit a flat plane through the 1 km cells of each province's mainland. Its direction gives the slope in the title, unless it explains less than 8% of the relief (`slopes()` in `pipeline/update.py`, results in [`province_slopes.csv`](../web/open-data/csv/province_slopes.csv)).

### Close-up terrain

When the page can reach the free [AWS terrain tiles](https://registry.opendata.aws/terrain-tiles/), it uses them past zoom 8 for roughly 30 m detail. If it can't, it uses the bundled 1 km data. Set `DETAIL = null` in `web/app.js` to turn this off. Figures, readouts and profiles always use the 1 km grid.

## Languages and voices

The texts of the page are in [`web/i18n.js`](../web/i18n.js), each in English and Vietnamese.

The voices work the same way as in [train-for-trail](https://github.com/aihtn2708/train-for-trail). Everything is in [`voice/`](../voice):

| File | What it is |
|---|---|
| `voice/scripts.json` | The text of every clip, as `vi/P001` and `en/P001`. `pipeline/update.py` writes it from `data/`, so change the text there |
| `voice/gen_voice.py` | Reads the texts aloud with VieNeu-TTS and saves `web/audio/vi/*.mp3` and `web/audio/en/*.mp3` |
| `voice/requirements.txt` | What the generator needs |

[VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) is an open model (Apache-2.0) that runs on an ordinary CPU. The website only plays the MP3 files, so there is no account, no key and no voice server. The default voices are Mỹ Duyên for Vietnamese and Adam for English, with English slowed to 0.88× and a pause before terrain and vegetation. To change a voice for good, edit `VOICES` in `voice/gen_voice.py`.

**On GitHub:** open the Actions tab, choose "Record voices" and run it. Eight machines record what is missing or out of date. Tick "Record everything again" to redo all of it.

**On your computer:**

```bash
pip install -r voice/requirements.txt           # ffmpeg must be on PATH
python voice/gen_voice.py                       # every clip that is missing or out of date
python voice/gen_voice.py --only P001 --force   # one place
python voice/gen_voice.py --list-voices         # then try one with --voice-vi or --voice-en
python pipeline/update.py                       # put the new clips on the map
```

The first run downloads the model (about 540 MB) into `vieneu-model/`, which git ignores.

Each text says where the climb starts, how much it gains, the summit, then terrain and vegetation. Descriptions come from [`data/descriptions.csv`](../data/descriptions.csv). Where a peak has none, the text gives its setting and slope from the elevation grid, and what the school geography books expect to grow at that height. If a text changes, its old recording is hidden until it is recorded again, and the visitor's own browser reads the new text. If only the voice changes, the old recording keeps playing until then.

## Suggestions from the map

Under every peak and park, and below the peaks chart, visitors can suggest a name, a correction or a missing mountain. There are two ways it can arrive as an [issue](https://github.com/aihtn2708/vietnam-elevation-map/issues):

- **As it comes:** the form opens GitHub with everything filled in. The visitor needs a free GitHub account.
- **Without an account:** `functions/api/suggest.js` files the issue. It is off until you give it a key, once:
  1. On GitHub, open Settings → Developer settings → Fine-grained tokens and make a token for **this repository only**, with the permission **Issues: read and write** and nothing else.
  2. On Cloudflare, open Workers & Pages → your project → Settings → Variables and Secrets. Add `GITHUB_TOKEN` with type **Secret** and paste the token there. Never put it in the repository.
  3. Deploy again. The form now says "No account needed".

Issues sent this way are opened in the token owner's name and carry the label `from the map`. The function stores nothing about the sender, takes at most 40 suggestions a day, and puts all text in code blocks so that it cannot mention people or show pictures. Nothing on the map changes until someone edits `data/`.

## Icon and link preview

`web/icon.svg` is the picture in the browser tab. `web/favicon.ico` and `web/apple-touch-icon.png` are the same picture for older browsers and phone home screens. `web/preview.jpg` (1200 × 630) and the `og:` lines at the top of `web/index.html` are what Zalo, Facebook, Messenger and Slack show when someone pastes the link. If the address of the site changes, change it in those lines too.
