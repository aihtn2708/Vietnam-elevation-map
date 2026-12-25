"""Tables of the open dataset: what each one and each column means, and how they are written."""
import json, sqlite3, unicodedata

import geopandas as gpd
import pandas as pd
import pyogrio
import shapely

from evidence import SOURCES
from places import BREAKS

VERSION = "1.2.0"
BANDS = list(zip(BREAKS, BREAKS[1:]))
CHECK_COLUMNS = ["check_id", "topic", "item", "fact", "value_used", "comparison_value", "unit", "difference", "difference_pct", "result", "comparison_source", "source_url", "note", "checked_on"]
TEXT = {"check_id", "gso_code", "former_gso_code", "commune_code", "value_used", "comparison_value"}         # never read these as numbers
POINTS = ("peaks", "national_parks")                    # layers rebuilt whenever data/ changes
AREAS = ("provinces_2025", "provinces_pre2025", "special_zones")


def ascii_name(s):
    s = s.replace("đ", "d").replace("Đ", "D").replace("–", "-")
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


FIELDS = {
    "gso_code": "Official province code of the General Statistics Office, as text with its leading zero",
    "province_id": "Row number used in this dataset: 1-34 today, 1-63 before the merger",
    "name_vi": "Name in Vietnamese", "name_ascii": "Name without accents, for tools that cannot match them", "type": "city (centrally run) or province, as of December 2026", "city_since": "Date a province became a centrally run city, if that happened in 2026",
    "official_area_km2": "Area stated by the government, which may include tidal flats and the special zones", "official_population": "Population as stated in Resolution 202 or on Wikipedia",
    "population_2022": "Population in 2022, statistics office", "land_area_km2": "Land area measured on the grid", "mean_m": "Average elevation, weighted by area",
    "p10_m": "10% of the land is at or below this elevation", "median_m": "Half of the land is at or below this elevation", "p90_m": "90% of the land is at or below this elevation",
    "min_m": "Lowest 1 km cell", "max_cell_m": "Highest 1 km cell; true summits are higher", "former_provinces": "Provinces merged to form this one", "special_zone": "Offshore special zone that belongs to this province; not in the land area",
    "now_province_id": "province_id of today's province", "now_province": "Name of today's province",
    "peak_id": "Permanent number of the peak, P001 and up", "position": "exact, or approximate if no source gives the position of the summit itself", "name": "Name; empty for summits found in the grid with no confirmed name", "is_named": "True (1 in the GeoPackage) if the summit has a confirmed name", "height_m": "Best height: published if there is one, else the grid value",
    "height_source": "published or grid", "grid_height_m": "Highest 1 km cell at the summit", "rise_m": "The climb: height_m minus foothill_m",
    "foothill_m": "Height of the foothills: the lowest 1 km cell in Vietnam within 10 km of the summit; sea level counts as 0", "foothill_longitude": "Centre of that cell, WGS84 degrees east", "foothill_latitude": "Centre of that cell, WGS84 degrees north",
    "foothill_distance_km": "Straight line from the summit to the foothills", "foothill_direction": "Direction of the foothills seen from the summit", "foothill_commune": "Today's commune, ward or special zone at the foothills",
    "foothill_province": "Today's province or city at the foothills",
    "other_names": "Other names, separated by semicolons", "landform": "high mountain above 2,000 m, medium from 1,000 m, low below; hill if the climb is under 200 m", "natural_belt": "Natural belt at the height of the summit, by the school geography classes; not a survey of what grows there",
    "summit_place": "Commune and province at the summit", "trail_start": "Popular place to start the climb on foot", "trail_start_m": "Height of that place", "trail_start_longitude": "Its position, WGS84 degrees east", "trail_start_latitude": "Its position, WGS84 degrees north", "contributor": "Person who added or corrected the entry",
    "place_id": "peak_id or park_id", "terrain": "Rock, shape and slopes, in English", "vegetation": "What grows there, in English", "terrain_vi": "The same in Vietnamese", "vegetation_vi": "The same in Vietnamese",
    "language": "vi for Vietnamese, en for English", "text": "What the voice says", "status": "ready; another voice, if it is still read by an earlier voice; not recorded; or out of date because the text has changed", "audio_file": "MP3 file, next to the web page", "seconds": "Length of the recording", "voice": "VieNeu-TTS voice used",
    "commune_code": "Official commune code of the General Statistics Office, as text with leading zeros; also the cell value in commune_code_30arcsec.tif", "province_name": "Name of today's province", "longitude": "WGS84 degrees east", "latitude": "WGS84 degrees north",
    "provinces_2025": "Today's provinces the feature lies in or touches", "provinces_pre2025": "Former provinces the feature lies in or touches", "source_url": "Where the height or area comes from", "note": "Anything a user should know",
    "park_id": "Permanent number of the park, N001 and up", "year_founded": "Year it became a national park", "area_ha": "Official area in hectares", "area_km2": "Area in km2",
    "scope": "country, 2025 (34 provinces) or pre2025 (63)", "from_m": "Lower edge of the class, included; the first class also holds cells below zero", "to_m": "Upper edge, not included; empty means no upper limit", "share_pct": "Share of the scope's land area",
    "former_province_id": "province_id before the merger", "former_province": "Name before the merger", "former_gso_code": "Code before the merger", "zone": "Name of the special zone", "outline_area_km2": "Area inside the outline, mostly reef under water",
    "check_id": "Number of the check. Checks on a peak or park start with its number, such as P001-2", "topic": "Group of facts", "item": "Place the fact is about", "fact": "What was checked", "value_used": "Value in this project", "comparison_value": "Value in the second source or method", "unit": "Unit of both values",
    "difference": "value_used minus comparison_value", "difference_pct": "Difference as a share of the comparison value", "result": "match; close; consistent (a summit reads higher than its 1 km cell, as it should); differs; sources disagree; one source only; grid used", "comparison_source": "Who published the comparison value", "checked_on": "Date of the check",
    "source_id": "Short name", "title": "Name of the source", "url": "Link", "licence": "Terms of the source", "used_for": "What it is used for here",
    "region": "Area compared", "cells": "Number of 1 km cells compared", "srtm30_mean_m": "Mean elevation in SRTM30", "copernicus_mean_m": "Mean elevation in Copernicus GLO-90", "mean_difference_m": "SRTM30 minus Copernicus", "rmse_m": "Root mean square difference", "correlation": "Pearson correlation",
    "slope_kind": "flat: nine tenths of the land within 15 m of height; tilt: one clear slope; lean: one side is higher, with high and low ground all over; mixed: no main slope", "high_side": "Side where the land is highest, from a flat plane fitted through the 1 km cells of the province's largest connected piece. Empty if no side is clearly higher",
    "low_side": "The opposite side", "uphill_bearing": "Uphill direction of that plane in degrees, 0 = north, 90 = east", "high_side_m": "Average height of the fifth of the land furthest to the high side", "low_side_m": "The same for the low side",
    "low_5pct_m": "A twentieth of the land is lower than this", "high_5pct_m": "A twentieth of the land is higher than this", "plane_fit": "Share of the relief that the plane explains (R squared), 0 to 1",
    "steepness_m_per_km": "Average change of height over 1 km, between neighbouring 1 km cells; far gentler than single hillsides",
    "table_name": "Table", "field": "Column", "meaning": "What it holds",
}
for lo, hi in BANDS:
    FIELDS[f"pct_{lo}_{hi if hi < 9000 else 'up'}"] = f"Share of land from {lo} m " + (f"up to {hi} m" if hi < 9000 else "upwards") + ", in %"
TABLES = {
    "provinces_2025": "The 34 provinces and cities since 1 July 2025, with elevation statistics", "provinces_pre2025": "The 63 provinces and cities before the merger, with elevation statistics",
    "province_slopes": "Which way the land of each province falls, and how steep it is", "province_changes": "Which former province went into which new one", "special_zones": "Outlines of Hoàng Sa and Trường Sa", "peaks": "Summits with height, foothills and climb", "national_parks": "National parks, as centre points",
    "descriptions": "Terrain and vegetation of peaks and parks, in English and Vietnamese", "voice_texts": "Text for a voice recording of each named peak and park, in Vietnamese and English", "communes": "Today's 3,321 communes, wards and special zones, to go with the commune grid",
    "elevation_bands": "Land area in 8 elevation bands, for the country and every province", "elevation_histogram": "Land area in 10 m steps, for the country and every province",
    "fact_checks": "Every published figure used, next to a second source", "copernicus_comparison": "SRTM30 against a second satellite", "sources": "Sources and licences", "data_dictionary": "Meaning of every column",
}


def read_all(out):
    """Every table as it stands in csv/."""
    return {t: pd.read_csv(p, encoding="utf-8-sig", dtype={c: str for c in TEXT}, keep_default_na=False, na_values=[""])
            for t in TABLES if (p := out / "csv" / f"{t}.csv").exists()}


def text_of(d):
    return d.to_csv(index=False, lineterminator="\n")


def write_all(out, tables, fresh, areas=None):
    """Write the fresh tables as CSV, GeoJSON and layers of the GeoPackage. Files that would not change are left alone.

    areas = outlines for the AREAS layers, to make the GeoPackage from scratch."""
    tables = {t: tables[t] for t in TABLES if t in tables and t != "data_dictionary"}
    tables["data_dictionary"] = pd.DataFrame([(t, c, FIELDS[c]) for t, d in tables.items() for c in d.columns] + [("data_dictionary", c, FIELDS[c]) for c in ("table_name", "field", "meaning")],
                                             columns=["table_name", "field", "meaning"])
    changed, new = [], []
    for t in [*fresh, "data_dictionary"]:
        d = tables[t]
        path, data = out / "csv" / f"{t}.csv", text_of(d).encode("utf-8-sig")
        if not path.exists() or path.read_bytes() != data:
            path.write_bytes(data); changed.append(f"csv/{t}.csv"); new.append(t)
    for t in [t for t in POINTS if t in fresh]:
        d = tables[t]
        rec = json.loads(d.to_json(orient="records", force_ascii=False))
        text = json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "id": r[d.columns[0]], "properties": r, "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]}} for r in rec]},
                          ensure_ascii=False, separators=(",", ":")).replace('},{"type":"Feature"', '},\n{"type":"Feature"')
        path = out / "geojson" / f"{t}.geojson"
        if not path.exists() or path.read_text("utf8") != text:
            path.write_text(text, "utf8"); changed.append(f"geojson/{t}.geojson")
    gpkg = out / "vietnam-elevation.gpkg"
    if areas:
        gpkg.unlink(missing_ok=True); new = list(tables)
    if new:
        write_layers(gpkg, {t: tables[t] for t in new}, areas or {}); changed.append(gpkg.name)
    day = str(tables["fact_checks"]["checked_on"].max())
    kinds = {"b": "boolean", "i": "integer", "f": "number"}
    types = {t: d.dtypes.items() for t, d in read_all(out).items()}
    package = json.dumps({
        "name": "vietnam-elevation", "title": "Vietnam elevation open data", "version": VERSION, "created": day,
        "homepage": "https://github.com/aihtn2708/vietnam-elevation-map", "contributors": [{"title": "aihtn2708", "role": "author"}],
        "licenses": [{"name": "CC-BY-4.0", "title": "Figures computed here"}, {"name": "ODbL-1.0", "title": "peaks"}, {"name": "MIT", "title": "Outlines"}],
        "sources": [{"title": v[0], "path": v[1]} for v in SOURCES.values()],
        "resources": [{"name": t.replace("_", "-"), "path": f"csv/{t}.csv", "description": TABLES[t], "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
                       "schema": {"fields": [{"name": c, "type": "string" if c in TEXT else kinds.get(getattr(k, "kind", "O"), "string"), "description": FIELDS[c]} for c, k in types[t]]}} for t in tables],
    }, ensure_ascii=False, indent=1)
    path = out / "datapackage.json"
    if not path.exists() or path.read_text("utf8") != package:
        path.write_text(package, "utf8"); changed.append(path.name)
    return changed


def write_layers(gpkg, tables, areas):
    """One database file: map layers with geometry, the rest as plain tables."""
    for t, d in tables.items():
        d = d.copy()
        for c in d.columns:                                    # one type per column
            if d[c].dtype == object and d[c].map(type).nunique() > 1:
                d[c] = d[c].map(lambda v: None if pd.isna(v) else str(v))
        if t in AREAS:
            if t not in areas:
                raise SystemExit(f"{t} has changed: run pipeline/export.py to rebuild the database")
            shapes = [shapely.MultiPolygon([x]) if x.geom_type == "Polygon" else x for x in areas[t]]
        elif t in POINTS:
            shapes = list(shapely.points(d.longitude.astype(float), d.latitude.astype(float)))
        else:
            pyogrio.write_dataframe(d, gpkg, layer=t, driver="GPKG")
            continue
        gpd.GeoDataFrame(d, geometry=shapes, crs=4326).to_file(gpkg, layer=t, driver="GPKG", engine="pyogrio")
    db = sqlite3.connect(gpkg)
    for t, text in TABLES.items():
        db.execute("UPDATE gpkg_contents SET description = ?, last_change = '2026-12-25T00:00:00.000Z' WHERE table_name = ?", (text, t))
    db.commit(); db.execute("VACUUM"); db.close()
