# Vietnam elevation map

**Live map: [vietnam-elevation-map.pages.dev](https://vietnam-elevation-map.pages.dev/)**, in Vietnamese and English.

An interactive web map project of elevation across Vietnam, and an open dataset behind it. Built only from open data and open-source software, with no server to run and no paid service.

![Elevation map of Vietnam with area charts beside it](docs/screenshot.png)

About a fifth of Vietnam's land lies below 10 metres, and a third lies above 500.

## The map

- Relief in smooth colours or elevation bands, with 3D terrain
- Any elevation range highlighted, with its area in km²
- 34 provinces and cities in place since July 2025, or the 63 before them. Choose one and the title says which way its land slopes and how steep it is
- Peaks, each one's foothills and the climb from there to the top, and national parks
- Terrain and vegetation of every peak and park, with a voice description in Vietnamese and English
- Hoàng Sa and Trường Sa, shown as part of Vietnam
- An elevation profile between any two points, or from a peak's foothills to its top
- A bar between the map and the panel: drag it to give either more room, double-click for the usual size
- Links to a province by name: `#lao-cai`, or `#old-ha-giang` for a former one. Add `?lang=vi` or `?lang=en` in front to choose the language

![Fansipan in 3D, with its foothills, Trạm Tôn, the climb and the summit](docs/climb.png)

## Architecture

There is no server to run and no database to host. Everything is worked out ahead of time and kept in this repository as files. Cloudflare Pages puts the `web` folder online, and the visitor's browser draws the map.

```mermaid
flowchart TB
  S1["Published names, heights<br>and descriptions"]
  S2["NASA SRTM30 elevation,<br>and province outlines"]
  subgraph R["This repository on GitHub"]
    D["<b>data/*.csv</b><br>the files people edit"]
    U["<b>pipeline/update.py</b><br>checks them and works out<br>climbs, slopes and texts"]
    V["<b>voice/gen_voice.py</b><br>reads the texts aloud"]
    B["<b>build.py, export.py</b><br>terrain and provinces"]
    W["<b>web/</b><br>page, map data, MP3 files, open dataset"]
  end
  subgraph C["Cloudflare Pages"]
    P["Website"]
    F["<b>functions/api/suggest.js</b><br>suggestion form"]
  end
  N["Visitor's browser<br>draws the map with MapLibre GL JS"]
  I["Issue on GitHub<br>someone checks it and edits data/"]
  S1 --> D --> U --> V -- "MP3" --> W
  U -- "map data" --> W
  S2 --> B --> W
  W -- "every change on main" --> P --> N -- "suggests a name" --> F --> I
```

| Part | Built with | What it does |
|---|---|---|
| Page | HTML, CSS and plain JavaScript, with no framework and no build step. Fira Sans | The panel, the charts (SVG), both languages, the suggestion form |
| Map | [MapLibre GL JS](https://maplibre.org) 5, WebGL | Draws relief and 3D terrain from elevation tiles in `web/data`, so the colours can change in the browser. Sharper [AWS terrain tiles](https://registry.opendata.aws/terrain-tiles/) are added when you zoom in |
| Data processing | Python 3.13 with NumPy, pandas, OpenCV, Rasterio, GeoPandas, Shapely and pyogrio | Turns the open sources and `data/` into map files and tables |
| Dataset | CSV, GeoJSON, GeoTIFF and one GeoPackage database, described by a data dictionary | For Excel, Power BI, Tableau, QGIS, Python and R |
| Voices | [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) on ONNX Runtime, num2words, ffmpeg | Records each description once, as MP3. Without a recording, the browser's own voice reads the text |
| Automation | GitHub Actions: `update.yml` and `voice.yml` | Checks every change to `data/`, updates the map and records voices on eight machines side by side |
| Hosting | Cloudflare Pages, connected to this repository, with one Pages Function | Puts every change on `main` online in a minute or two. Free tier |

**What happens when someone names a peak:** the row in `data/peaks.csv` is changed → GitHub Actions runs `update.py`, which checks it and updates the climb, the texts and the dataset → Cloudflare Pages puts it online → "Record voices" is run from the Actions tab → the recording replaces the browser's voice.

```
data/         files to edit, with their dictionary
pipeline/     Python that checks and builds everything
voice/        texts and generator for the recordings
functions/    the one piece of code that runs on Cloudflare
web/          the website as it goes online
  data/         terrain, outlines, peaks and parks for the map
  audio/        recordings, in vi/ and en/
  open-data/    the dataset to download
docs/         pictures for this page
.github/      automation and the suggestion template
```

## The data

| Folder | What it is |
|---|---|
| [`data`](data) | The files to edit: peaks, national parks, descriptions and second sources, with a [data dictionary](data/README.md) |
| [`web/open-data`](web/open-data) | The finished dataset to use elsewhere: a GeoPackage database, CSV, GeoJSON and GeoTIFF, with its own [guide](web/open-data/README.md) for Excel, Power BI, Tableau, QGIS, Python and R |

Published figures are checked against a second source or method. The results are in [`fact_checks.csv`](web/open-data/csv/fact_checks.csv).

## Name a peak or fix a fact

Many peaks still have no name here. [How to contribute](CONTRIBUTING.md) explains three ways to help, one of them without any tools. *Có hướng dẫn bằng tiếng Việt.*

Every change to `data/` is checked on GitHub. Once it is merged, the map, the dataset and the voice texts are updated by themselves.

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

### Method

1. Cut the NASA SRTM30 tile E100N40 to Vietnam: one cell is about 1 km².
2. Give each cell to the province that contains its centre, using full-resolution outlines.
3. Weight every cell by its true area, since cells shrink towards the north.
4. Rebuild the 63 former provinces by joining today's communes. Official commune codes run in one block per former province.
5. Find every summit in the grid. Put a name on one only if a published position and height match it, then add each province's most prominent unnamed summits until it has six.
6. Find each summit's foothills: the lowest ground on the Vietnamese side within 10 km. The climb is the summit's height minus that. Foothills measure the mountain; they are not where a hiking trail starts. Where a popular start is known, such as Trạm Tôn for Fansipan, the map shows it too (`trail_start` in `data/peaks.csv`).
7. Fit a flat plane through the 1 km cells of each province's mainland. Its direction gives the slope in the title, unless it explains less than 8% of the relief (`slopes()` in `pipeline/update.py`, results in [`province_slopes.csv`](web/open-data/csv/province_slopes.csv)).

### Close-up terrain

When the page can reach the free [AWS terrain tiles](https://registry.opendata.aws/terrain-tiles/), it uses them past zoom 8 for roughly 30 m detail. If it can't, it uses the bundled 1 km data. Set `DETAIL = null` in `web/app.js` to turn this off. Figures, readouts and profiles always use the 1 km grid.

## Languages and voices

The texts of the page are in [`web/i18n.js`](web/i18n.js), each in English and Vietnamese.

The voices work the same way as in [train-for-trail](https://github.com/aihtn2708/train-for-trail). Everything is in [`voice/`](voice):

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

Each text says where the climb starts, how much it gains, the summit, then terrain and vegetation. Descriptions come from [`data/descriptions.csv`](data/descriptions.csv). Where a peak has none, the text gives its setting and slope from the elevation grid, and what the school geography books expect to grow at that height. If a text changes, its old recording is hidden until it is recorded again, and the visitor's own browser reads the new text. If only the voice changes, the old recording keeps playing until then.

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

## Limits

- Summits read low in the 1 km grid: Fansipan is 3,147 m by survey and 2,885 m in the grid. Named peaks use published heights.
- SRTM measures a surface that includes trees and buildings. In the Mekong Delta it runs about 2 m too high ([Minderhoud et al., 2019](https://doi.org/10.1038/s41467-019-11602-1)). Do not use this data for flood or sea-level risk.
- National park circles show size, not boundaries. The usual boundary source, WDPA, does not allow redistribution.
- Hoàng Sa (Paracel) and Trường Sa (Spratly) follow Vietnam's official commune map, and their outlines include submerged reefs. They are left out of land area and elevation figures. Sovereignty over both is disputed, so check the map rules that apply where you publish.

## Licence

Code: [MIT](LICENSE). Data: see the [dataset guide](web/open-data/README.md#licences). Made with MapLibre GL JS, NumPy, OpenCV, Rasterio, Shapely and GeoPandas.
