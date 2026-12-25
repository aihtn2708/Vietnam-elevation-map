# Vietnam elevation map

An interactive web map of elevation across Vietnam, and an open dataset behind it. Built only from open data and open-source software: no server, no API key, no paid service.

By [aihtn2708](https://github.com/aihtn2708).

![Elevation map of Vietnam with area charts beside it](docs/screenshot.png)

About a fifth of Vietnam's land lies below 10 metres, and a third lies above 500.

## The map

- Relief in smooth colours or elevation bands, with 3D terrain
- Any elevation range highlighted, with its area in km²
- 34 provinces and cities in place since July 2025, or the 63 before them
- Peaks, each one's foothills and the climb from there to the top, and national parks
- Hoàng Sa and Trường Sa, shown as part of Vietnam
- An elevation profile between any two points, or from a peak's foothills to its top
- Links to a province by name: `#lao-cai`, or `#old-ha-giang` for a former one

![Fansipan in 3D, with its foothills, climb and summit](docs/climb.png)

## The data

Everything is in [`web/open-data`](web/open-data): one GeoPackage database, CSV tables, GeoJSON layers and GeoTIFF grids. Its [guide](web/open-data/README.md) covers every table, the licences, and how to load the data into Excel, Power BI, Tableau, QGIS, Python or R.

364 facts were rechecked on 25 December 2026 against a second source or method. The results are in [`fact_checks.csv`](web/open-data/csv/fact_checks.csv).

## Run it

    cd web
    python3 -m http.server 8000

Open http://localhost:8000. Opening `index.html` straight from disk does not work, because browsers block data loading from `file://`.

## Put it online for free

**GitHub Pages.** In this repository, open Settings > Pages and set Source to "GitHub Actions". Then run the "Publish map" workflow from the Actions tab, or push any change. The map appears at `https://aihtn2708.github.io/vietnam-elevation-map/`.

**Cloudflare Pages, Netlify or Render static site.** Point it at the repository, leave the build command empty and set the output folder to `web`.

## Rebuild the data

    pip install -r pipeline/requirements.txt
    python pipeline/build.py      # files for the map, in web/data
    python pipeline/export.py     # open dataset and fact checks, in web/open-data

The first run downloads about 85 MB to `pipeline/cache`.

| File | Contents |
|---|---|
| `pipeline/build.py` | Grid, provinces, summits and relief tiles for the map |
| `pipeline/places.py` | Province mergers, named peaks and national parks |
| `pipeline/evidence.py` | Published figures and the source of each one |
| `pipeline/export.py` | Open dataset and fact checks |
| `pipeline/former_communes.csv` | Which former province each of today's communes was in |

### Method

1. Cut the NASA SRTM30 tile E100N40 to Vietnam: one cell is about 1 km².
2. Give each cell to the province that contains its centre, using full-resolution outlines.
3. Weight every cell by its true area, since cells shrink towards the north.
4. Rebuild the 63 former provinces by joining today's communes. Official commune codes run in one block per former province.
5. Find every summit in the grid. Put a name on one only if a published position and height match it, then add each province's most prominent unnamed summits until it has six.
6. Find each summit's foothills: the lowest ground on the Vietnamese side within 10 km. The climb is the summit's height minus that. Foothills measure the mountain; they are not where a hiking trail starts.

### Close-up terrain

When the page can reach the free [AWS terrain tiles](https://registry.opendata.aws/terrain-tiles/), it uses them past zoom 8 for roughly 30 m detail. If it can't, it uses the bundled 1 km data. Set `DETAIL = null` in `web/app.js` to turn this off. Figures, readouts and profiles always use the 1 km grid.

## Limits

- Summits read low in the 1 km grid: Fansipan is 3,147 m by survey and 2,885 m in the grid. Named peaks use published heights.
- SRTM measures a surface that includes trees and buildings. In the Mekong Delta it runs about 2 m too high ([Minderhoud et al., 2019](https://doi.org/10.1038/s41467-019-11602-1)). Do not use this data for flood or sea-level risk.
- National park circles show size, not boundaries. The usual boundary source, WDPA, does not allow redistribution.
- Hoàng Sa (Paracel) and Trường Sa (Spratly) follow Vietnam's official commune map, and their outlines include submerged reefs. They are left out of land area and elevation figures. Sovereignty over both is disputed, so check the map rules that apply where you publish.

## Licence

Code: [MIT](LICENSE). Data: see the [dataset guide](web/open-data/README.md#licences). Made with MapLibre GL JS, NumPy, OpenCV, Rasterio, Shapely and GeoPandas.
