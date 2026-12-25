# Vietnam elevation map

**Live map: [vietnam-elevation-map.pages.dev](https://vietnam-elevation-map.pages.dev/)**, in Vietnamese and English.

An interactive web map project of elevation across Vietnam, and an open dataset behind it. Built only from open data and open-source software: no server, no API key, no paid service.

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
| `pipeline/voice.py` | Records the voice descriptions |
| `pipeline/build.py` | Grid, provinces and relief tiles for the map |
| `pipeline/export.py` | Province tables and rasters of the open dataset |
| `pipeline/places.py` | Provinces, codes and mergers |
| `pipeline/evidence.py` | Official province figures and the list of sources |
| `pipeline/former_communes.csv` | Which former province each of today's communes was in |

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

`update.py` writes a voice text in both languages for each named peak and park: where the climb starts, how much it gains, the summit, then terrain and vegetation. The result is in [`voice_texts.csv`](web/open-data/csv/voice_texts.csv). Descriptions come from [`data/descriptions.csv`](data/descriptions.csv). Where a peak has none, the text gives its setting and slope from the elevation grid, and what the school geography books expect to grow at that height.

[VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) reads each text once, and the website plays the MP3 files, so no voice server is needed:

- **On GitHub:** open the Actions tab, choose "Record voices" and run it. Eight machines record what is missing or out of date.
- **On your computer:** `pip install -r pipeline/requirements-voice.txt`, then `python pipeline/voice.py`.

`VOICES` in `pipeline/update.py` sets who reads. Thùy Dung (Vietnamese) is part of the open model (Apache-2.0) and free. Nicholas (English) only exists on [vieneu.io](https://www.vieneu.io/giong-doc/nicholas): recording with him needs an API key from there, saved on GitHub as the secret `VIENEU_API_KEY`, and that service's terms apply to those files. Without the key, new English texts are read by Adam, an open voice.

If a text changes, its old recording is hidden until it is recorded again. If only the voice changes, the old recording keeps playing until then.

## Limits

- Summits read low in the 1 km grid: Fansipan is 3,147 m by survey and 2,885 m in the grid. Named peaks use published heights.
- SRTM measures a surface that includes trees and buildings. In the Mekong Delta it runs about 2 m too high ([Minderhoud et al., 2019](https://doi.org/10.1038/s41467-019-11602-1)). Do not use this data for flood or sea-level risk.
- National park circles show size, not boundaries. The usual boundary source, WDPA, does not allow redistribution.
- Hoàng Sa (Paracel) and Trường Sa (Spratly) follow Vietnam's official commune map, and their outlines include submerged reefs. They are left out of land area and elevation figures. Sovereignty over both is disputed, so check the map rules that apply where you publish.

## Licence

Code: [MIT](LICENSE). Data: see the [dataset guide](web/open-data/README.md#licences). Made with MapLibre GL JS, NumPy, OpenCV, Rasterio, Shapely and GeoPandas.
