# Vietnam elevation map

**Live map: [vietnam-elevation-map.pages.dev](https://vietnam-elevation-map.pages.dev/)**, in Vietnamese and English.

Pick a province and see how high it is, which way it slopes, its peaks and its national parks. It is a web GIS project: a free interactive map with an open geospatial dataset behind it, made only from open data and open-source software.

![Elevation map of Vietnam with area charts beside it](docs/screenshot.png)

**My ambition:** a picture of Vietnam's land that anyone can explore, check, correct and build on, at no cost.

- [Why did I build it?](#why-did-i-build-it)
- [How did I approach the problem?](#how-did-i-approach-the-problem)
- [GIS and geospatial skills used](#gis-and-geospatial-skills-used)
- [What worked, and what didn't?](#what-worked-and-what-didnt)
- [What did I learn along the way?](#what-did-i-learn-along-the-way)
- [What comes next?](#what-comes-next)
- [Use it, or help](#use-it-or-help)

## Why did I build it?

About a fifth of Vietnam's land lies below 10 metres, and a third lies above 500. I wanted people to see that for the place they know, on a map they can open and play with.

Three things mattered to me from the start:

- **It should be free to make and free to use.** Only open data, open-source tools and free hosting.
- **It should fit the Vietnam people know.** In July 2025 the 63 provinces became 34, so the map shows both. Hoàng Sa and Trường Sa are on it as part of Vietnam, and everything is in Vietnamese and English.
- **It should not end with me.** The facts are in files that others can check, correct and reuse in their own tools. A map with missing names gets better when people who know the mountains can add them.

## How did I approach the problem?

**1. Start from open elevation data.** NASA's SRTM30 gives one height for about every square kilometre. From it I worked out areas, slopes, summits and climbs for every province, old and new.

**2. Turn heights into something you can picture.** A summit height alone says little about a mountain. So each peak also shows its foothills, meaning the lowest ground within 10 km, and the climb from there to the top. Each province's title says which way its land falls.

**3. Keep facts apart from code.** Names, heights, descriptions and sources are in [plain CSV files](data) with a [data dictionary](data/README.md). One script checks them and updates the map, the dataset and the voice texts.

**4. Check every figure twice where possible.** Published figures are compared with a second source or a second method. The [402 checks](web/open-data/csv/fact_checks.csv) are part of the dataset, including the ones that disagree.

**5. Do the work ahead of time.** Everything is prepared once and saved as files. There is no server to run and no database to host.

![Fansipan in 3D, with its foothills, Trạm Tôn, the climb and the summit](docs/climb.png)

### Architecture

```
names, heights, sources    →  data/*.csv  →  pipeline/update.py    →  web/
elevation and outlines     →  pipeline/build.py, export.py         →  web/
voice/scripts.json         →  voice/gen_voice.py                   →  web/audio/
web/                       →  Cloudflare Pages                     →  visitor's browser
suggestion on the map      →  functions/api/suggest.js             →  issue on GitHub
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

The [guide](docs/GUIDE.md) has the full method, the folders and all the commands.

## GIS and geospatial skills used

| Topic | In this project |
|---|---|
| Raster data | NASA SRTM30, a digital elevation model (DEM) of about 1 km per cell, cut to Vietnam and shared as GeoTIFF |
| Vector data | Outlines of 34 current and 63 former provinces, with peaks and parks as points, in GeoJSON and GeoPackage |
| Spatial analysis | Giving each cell to a province, areas corrected for latitude, summit detection, the lowest ground within 10 km of a peak, slope direction, elevation profiles |
| Merging boundaries | The 63 former provinces, dissolved from today's communes by their codes |
| Web mapping | MapLibre GL JS with elevation tiles, relief shading and 3D terrain |
| Tools | Rasterio, GeoPandas, Shapely and pyogrio in Python. The dataset opens directly in QGIS |
| Data quality | Sources beside the figures, 402 checks, a data dictionary, and positions marked where they are approximate |

## What worked, and what didn't?

**What worked**

- **Plain files on free hosting.** Every change on `main` is online a minute or two later, with no server to look after.
- **One file to edit, one script to run.** Adding 17 mountains in one go meant filling in rows with their sources. The climbs, texts and tables followed by themselves.
- **Rebuilding the 63 former provinces.** Today's commune codes still run in one block for each former province, so their outlines could be put back together from open data.
- **An open voice model.** [VieNeu-TTS](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo) runs on GitHub's free machines. It recorded all 230 descriptions, in the same way as in my other project, [train-for-trail](https://github.com/aihtn2708/train-for-trail).

**What didn't work, and what I did instead**

| Problem | What I did |
|---|---|
| A 1 km grid flattens summits. Fansipan reads 2,885 m instead of 3,147 m, and named peaks are typically about 150 m too low | Named peaks use published heights. The rest are marked ≈ |
| "Foothills" is not where people start walking. For Fansipan it is 616 m, but hikers start at Trạm Tôn, at 1,900 m | The map shows both, and says that the real route may climb less |
| Good positions are hard to find. For five mountains no source I found gives the exact spot | They are on the map, marked as approximate |
| The usual source for national park boundaries does not allow redistribution | Parks are circles that show their size |
| My first choice of English voice needed an online service | I changed to a voice from the open model, so that anyone can record again |
| Next to Vietnamese names, the voice read 3,147 as a decimal | Figures in the English texts are written out in words before recording |
| The first "suggest a name" link only helped people with a GitHub account | There is now a form on the map, which can also [send without an account](docs/GUIDE.md#suggestions-from-the-map) once it has a key |

## What did I learn along the way?

- **A height is an answer to a question.** Grid, survey, foothills and trailhead all give different numbers for the same mountain. The work is in saying which one is shown.
- **Sources disagree more than I expected.** Núi Lớn is 245 m or 254 m, depending on who you ask. Keeping the source beside each number is worth more than choosing quietly.
- **"Open" is about the licence, not about being online.** Some of the best-known sources can be read by anyone but not reused. That shaped the map as much as the technology did.
- **Making data easy to correct is design work.** Permanent numbers, a dictionary, automatic checks and a form took real effort. They are what lets someone else fix a mistake.
- **Saying "we don't know" makes a map more useful.** Missing names, approximate spots and conflicting figures are marked, which also shows where help is needed.
- **Free is a good constraint.** Without a server or a paid service to lean on, I had to make everything simpler.

## What comes next?

As of December 2026, 77 of the 232 peaks have a name. What I would like to do next:

- Name the other 155, starting with the official place-name lists of each province and the people who live there
- Find exact positions for the five approximate summits
- See what others make with the dataset

## Use it, or help

| You want to | Go to |
|---|---|
| Explore the map | [vietnam-elevation-map.pages.dev](https://vietnam-elevation-map.pages.dev/) |
| Use the data in Excel, Power BI, Tableau, QGIS, Python or R | [Open dataset and its guide](web/open-data/README.md) |
| Name a peak or fix a fact, even without any tools | [How to contribute](CONTRIBUTING.md). *Có hướng dẫn bằng tiếng Việt* |
| Run it, change it or record voices | [Guide](docs/GUIDE.md) |

To try it on your computer:

    cd web
    python3 -m http.server 8000      # then open http://localhost:8000

You can link to a province by name: `#lao-cai`, or `#old-ha-giang` for a former one. Put `?lang=vi` or `?lang=en` in front to choose the language.

## Limits

- Summits read low in the 1 km grid: Fansipan is 3,147 m by survey and 2,885 m in the grid. Named peaks use published heights.
- SRTM measures a surface that includes trees and buildings. In the Mekong Delta it runs about 2 m too high ([Minderhoud et al., 2019](https://doi.org/10.1038/s41467-019-11602-1)). Do not use this data for flood or sea-level risk.
- National park circles show size, not boundaries. The usual boundary source, WDPA, does not allow redistribution.
- Hoàng Sa (Paracel) and Trường Sa (Spratly) follow Vietnam's official commune map, and their outlines include submerged reefs. They are left out of land area and elevation figures. Sovereignty over both is disputed, so check the map rules that apply where you publish.

## Licence

Code: [MIT](LICENSE). Data: see the [dataset guide](web/open-data/README.md#licences). Made with MapLibre GL JS, NumPy, OpenCV, Rasterio, Shapely and GeoPandas.
