# Vietnam elevation open data

Elevation, peaks and national parks for Vietnam and its provinces, before and after the July 2025 merger. Version 1.2.0.

These files are made by `pipeline/update.py`. To correct something, edit the files in [`data/`](../../data/README.md) instead.

## Pick a format

| You use | Take |
|---|---|
| QGIS, ArcGIS, or any SQL tool | `vietnam-elevation.gpkg`: every table in one file. It is a GeoPackage, which is an SQLite database |
| Excel, Power BI, Tableau, Google Sheets | `csv/`: UTF-8, one table per file |
| Web maps, Flourish, Kepler.gl, Observable, D3 | `geojson/`: lighter outlines, WGS84 |
| Raster analysis | `raster/`: elevation, province number and commune code per 30 arc-second cell |
| Code that reads data packages | `datapackage.json`: Frictionless description of every table and column |

## Tables

| Table | What it holds |
|---|---|
| `provinces_2025` | Today's 25 provinces and 9 cities with official and measured area, population, and elevation statistics |
| `provinces_pre2025` | The same for the 63 former provinces |
| `province_slopes` | Which way the land of each province falls, the average height of its high and low side, and how steep it is |
| `province_changes` | Which former province went into which new one |
| `special_zones` | Hoàng Sa and Trường Sa |
| `communes` | Today's 3,321 communes, wards and special zones, to go with `raster/commune_code_30arcsec.tif` |
| `peaks` | Summits with height, position, foothills, climb, landform and natural belt. Where `is_named` is false, the peak still needs a name |
| `national_parks` | Year, area and approximate centre |
| `descriptions` | Terrain and vegetation of peaks and parks, in English and Vietnamese |
| `voice_texts` | Text for a recording of each named peak and park, in Vietnamese and English |
| `elevation_bands` | Land area in 8 bands, for the country and each province |
| `elevation_histogram` | Land area in 10 m steps, for the country and each province |
| `fact_checks` | Every published figure used here, next to a second source |
| `copernicus_comparison` | SRTM30 against a second satellite |
| `sources` | Sources and licences |
| `data_dictionary` | Meaning of every column |

`peak_id` (such as `P001`) and `park_id` (such as `N001`) are permanent, so you can link your own data to them. Version 1.0.0 used row numbers instead.

Join provinces on `province_id` inside this dataset, or on `gso_code` with other Vietnamese statistics. `gso_code` is text: keep the leading zero (`01`, not `1`). In `elevation_bands` and `elevation_histogram`, `scope` says which set of provinces a `province_id` belongs to.

## Load it

Power BI: Get data > Web, then paste

    https://raw.githubusercontent.com/aihtn2708/vietnam-elevation-map/main/web/open-data/csv/provinces_2025.csv

Python:

    import geopandas as gpd
    peaks = gpd.read_file("vietnam-elevation.gpkg", layer="peaks")

R:

    peaks <- sf::st_read("vietnam-elevation.gpkg", "peaks")

SQL, the five highest provinces on average:

    SELECT name_vi, mean_m FROM provinces_2025 ORDER BY mean_m DESC LIMIT 5;

## How the facts were checked

`fact_checks` compares each figure with a second source or a second method, and links to it.

| Result | Meaning |
|---|---|
| match | Same, or within 1% for areas of provinces |
| close | Small difference, within 3% for provinces |
| consistent | A summit is higher than its 1 km average cell, as it should be |
| differs | Larger gap. `note` gives the reason, or the probable one |
| sources disagree | Two published figures conflict. Both are listed |
| one source only | No second source was found |

- **The grid is intact.** Its lowest and highest cells, mean and spread match the statistics file NASA shipped with it.
- **A second satellite agrees.** Across 161,950 cells, SRTM30 and Copernicus GLO-90 differ by 0.1 m on average and 25 m typically, with a correlation of 0.9986. The comparison covers hills and mountains, not the deltas.
- **The mergers are right.** All 23 match Resolution 202/2025/QH15.
- **Inland areas are right.** Former and current provinces away from the coast match official areas to about 1%. Coastal ones can differ by more, probably because of tidal flats and islands.

If you find a mistake, please [suggest a change](../../CONTRIBUTING.md) and quote the place number.

## Know before you use it

- One cell averages about 1 km². Do not use it for engineering, navigation, or flood and sea-level risk. In the Mekong Delta, SRTM reads about 2 m too high.
- `foothill_m` is the lowest 1 km cell in Vietnam within 10 km of a summit, and `rise_m` is the climb from there. It shows how far a mountain stands above its surroundings. Hiking trails often start higher: Fansipan's foothills are at 616 m, but its usual trail starts at about 1,900 m.
- Unnamed peaks use the grid height, so the real summit is higher.
- Park positions are approximate centres, not boundaries.
- Heights are above the EGM96 geoid, close to mean sea level.
- Outlines are not a legal reference. Hoàng Sa and Trường Sa follow Vietnam's official maps; sovereignty over both is disputed.

## Licences

| Part | Licence | Credit |
|---|---|---|
| Elevation grid | Public domain | NASA/NGA SRTM30 v2.1 |
| Province, commune and zone outlines | MIT | Thang Le Quoc, Vietnamese Provinces Database |
| `peaks` | ODbL 1.0 | © OpenStreetMap contributors; also GeoNames (CC BY 4.0), Wikipedia and Gunung Bagging |
| Figures and tables computed here | CC BY 4.0 | aihtn2708, Vietnam elevation map |

Short credit line: *Vietnam elevation open data by aihtn2708, from NASA/NGA SRTM30, Vietnamese Provinces Database and OpenStreetMap contributors.*
