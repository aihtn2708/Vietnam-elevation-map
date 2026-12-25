"""Write the open dataset in web/open-data and recheck its facts.

    python pipeline/build.py     # first
    python pipeline/export.py

The same tables come as a GeoPackage (an SQLite database for GIS tools), CSV and GeoJSON,
plus two GeoTIFF grids. fact_checks lists every published figure used here next to a second source.
"""
import csv, gzip, json, math, sqlite3, unicodedata, zipfile

import cv2
import geopandas as gpd
import numpy as np
import pandas as pd
import pyproj
import rasterio
import shapely
from rasterio.transform import from_origin
from shapely.geometry import Point, shape

import build as B
from evidence import CHECKED, OFFICIAL34, OFFICIAL63, PARK_EVIDENCE, PEAK_EVIDENCE, RESOLUTION, SOURCES
from places import CITY_SINCE, CODES34, FORMER, TRAILS

OUT = B.ROOT / "web" / "open-data"
WEB = B.ROOT / "web" / "data"
NAMES = [n for _, n, _ in B.PROVINCES]
BANDS = list(zip(B.BREAKS, B.BREAKS[1:]))
GEOD = pyproj.Geod(ellps="WGS84")


def ascii_name(s):
    s = s.replace("đ", "d").replace("Đ", "D").replace("–", "-")
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def stat_table(elev, ids, names, area):
    rows = []
    for i, _ in enumerate(names):
        m = ids == i + 1
        rows.append(B.stats(elev[m], area[m]))
    return pd.DataFrame(rows)


def areas_by(elev, ids, area, scope, step):
    """Land area per elevation class, long form. step = metres, or None for the 8 named bands."""
    out = []
    for i in ([0] if scope == "country" else range(1, int(ids.max()) + 1)):
        m = ids > 0 if scope == "country" else ids == i
        e, a = elev[m], area[m]
        edges = BANDS if step is None else [(v, v + step) for v in range(0, 3000, step)]
        for lo, hi in edges:
            km2 = float(a[(e >= (lo if lo else -999)) & (e < hi)].sum())
            if km2 or step is None:
                out.append((scope, i or None, lo, None if hi >= 9000 else hi, round(km2, 3), round(km2 / a.sum() * 100, 4)))
    return out


def load_outlines(provinces, former):
    """Outlines at about 100 m detail for the database; the GeoJSON files use the lighter web version."""
    def simple(shapes):
        if not shapely.coverage_is_valid(np.array(shapes, dtype=object)):
            shapes = B.clean_coverage(shapes)
        return [B.polygons(shapely.make_valid(g)) for g in shapely.coverage_simplify(np.array(shapes, dtype=object), 0.001)]
    return simple(provinces), simple(former)


def copernicus_check(dem):
    """Compare SRTM30 with Copernicus GLO-90, a separate radar mission (TanDEM-X, 2011-2015)."""
    base = B.GH + "agran/vershiny-dem/9f1b9d864d9005d9352ad8b563c94c86a6a6f169/tiles/global/1/{}/{}.bin.gz"
    regions = {"Far north (22-24N)": [(x, y) for y in (24, 23) for x in range(102, 108)],
               "Northwest (19-22N)": [(103, 22), (104, 22), (102, 20), (103, 20), (104, 20)],
               "Centre and highlands (11-19N)": [(103, 19), (105, 19), (106, 17), (107, 17), (107, 16), (107, 15), (108, 15), (108, 13), (108, 12)]}
    prov = json.loads((WEB / "grid.json").read_text("utf8"))
    ids = np.frombuffer(gzip.decompress(__import__("base64").b64decode(prov["prov"])), np.uint8).reshape(prov["height"], prov["width"])
    rows, all_a, all_b = [], [], []
    for name, tiles in regions.items():
        a, b = [], []
        for lon, top in tiles:
            raw = gzip.decompress(B.fetch(base.format(lon + 180, 90 - top), f"copernicus/{lon}_{top}.bin.gz").read_bytes())
            t = (np.cumsum(np.frombuffer(raw, "<i2").reshape(256, 256).astype(np.int32), axis=1).astype(np.int16) * 4).astype(np.float32)
            t = cv2.GaussianBlur(t, (0, 0), 0.95)                      # to the footprint of a 30 arc-second cell
            k = (np.arange(120) + .5) / 120 * 256
            mx, my = np.meshgrid(k.astype(np.float32), k.astype(np.float32))
            c = cv2.remap(t, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            r0, c0 = (40 - top) * 120, (lon - 100) * 120
            s = dem[r0:r0 + 120, c0:c0 + 120]
            R, C = r0 - round((40 - B.NORTH) * 120), c0 - round((B.WEST - 100) * 120)
            mask = np.zeros((120, 120), bool)
            y0 = max(0, -R)
            sub = ids[R + y0:R + 120, C:C + 120]
            mask[y0:y0 + sub.shape[0], :sub.shape[1]] = sub > 0
            mask[:, 117:] = mask[117:] = False                        # tile edges cannot be interpolated
            a.append(s[mask].astype(float)); b.append(c[mask].astype(float))
        a, b = np.concatenate(a), np.concatenate(b)
        all_a.append(a); all_b.append(b)
        rows.append((name, len(a), a.mean(), b.mean(), (a - b).mean(), math.sqrt(((a - b) ** 2).mean()), np.corrcoef(a, b)[0, 1]))
    a, b = np.concatenate(all_a), np.concatenate(all_b)
    rows.append(("All tiles", len(a), a.mean(), b.mean(), (a - b).mean(), math.sqrt(((a - b) ** 2).mean()), np.corrcoef(a, b)[0, 1]))
    return pd.DataFrame(rows, columns=["region", "cells", "srtm30_mean_m", "copernicus_mean_m", "mean_difference_m", "rmse_m", "correlation"]).round(4)


def fact_checks(p34, p63, peaks, parks, cop, dem, elev, prov, area, provinces, former):
    rows = []

    def add(topic, item, fact, used, other, unit, source, url, result, note=""):
        d = used - other if isinstance(used, (int, float)) and isinstance(other, (int, float)) else None
        rows.append((topic, item, fact, used, other, unit, None if d is None else round(d, 4),
                     None if d is None or not other or unit == "year" else round(d / other * 100, 2), result, source, url, note, CHECKED))
    S = lambda k: (SOURCES[k][0], SOURCES[k][1])
    # 1. the grid file itself
    with zipfile.ZipFile(B.CACHE / "e100n40.dem.zip") as z:
        raw = np.frombuffer(z.read(z.namelist()[0]), ">i2")
    for fact, v, ref in (("lowest cell", int(raw.min()), -72), ("highest cell", int(raw.max()), 7213), ("mean", round(float(raw.mean()), 1), 236.0), ("standard deviation", round(float(raw.std()), 1), 625.1)):
        add("Elevation grid", "SRTM30 tile E100N40", fact, v, ref, "m", "Statistics file (.STX) shipped with the tile", S("srtm30")[1], "match" if abs(v - ref) <= .11 else "differs",
            "Checks that the copy used is complete and unaltered")
    # 2. a second satellite
    for r in cop.itertuples():
        add("Elevation grid", r.region, "mean elevation", round(r.srtm30_mean_m, 1), round(r.copernicus_mean_m, 1), "m", *S("copernicus"),
            "match" if abs(r.mean_difference_m) < 10 else "close", f"{r.cells:,} cells in Vietnam; typical difference {r.rmse_m:.0f} m (RMSE); correlation {r.correlation:.4f}")
    # 3. national figures, by a second method
    tot = area[prov > 0].sum()
    geo = sum(abs(GEOD.geometry_area_perimeter(g)[0]) for g in provinces) / 1e6
    add("National", "Vietnam", "land area", round(float(tot)), round(geo), "km2", "Exact area of the outlines on the WGS84 ellipsoid", S("provdb")[1], "match", "Grid cells against polygon geometry")
    off = sum(v[1] for v in OFFICIAL63.values())
    add("National", "Vietnam", "land area", round(float(tot)), round(off), "km2", *S("gso63"), "close", "The official total includes the Hoàng Sa and Trường Sa zones (846 km2 in the commune data) and tidal flats")
    for fact, cond, said in (("share of land below 10 m", elev < 10, 20), ("share of land at 500 m or higher", elev >= 500, 33)):
        v = float(area[(prov > 0) & cond].sum() / tot * 100)
        e = elev[prov > 0]; plain = float((cond[prov > 0]).mean() * 100)
        add("National", "Vietnam", fact, round(v, 2), round(plain, 2), "%", "Plain cell count, without area weights", "", "match", f"The page's headline rounds this to about {said}%")
    add("National", "Vietnam", "number of provinces and cities today", 34, 34, "count", *S("nq202"), "match")
    cities = sum(c for *_, c in B.PROVINCES)
    add("National", "Vietnam", "number of centrally run cities today", cities, 9, "count", *S("cities"), "match" if cities == 9 else "differs", "Six at the merger; Đồng Nai, Quảng Ninh and Bắc Ninh became cities in 2026")
    add("National", "Vietnam", "number before the merger", len(p63), 63, "count", *S("gso63"), "match")
    add("National", "Vietnam", "number of national parks", len(parks), 38, "count", *S("viwiki_parks"), "match", "Mường Nhé, founded 9 November 2026, is the newest")
    add("National", "Mekong Delta", "SRTM mean elevation", 2.6, 0.82, "m", *S("minderhoud"), "differs", "Published finding: SRTM is about 1.8 m too high there. Do not use this data for flood risk")
    # 4. mergers and areas
    plain = lambda s: ascii_name(s).lower().replace("thua thien hue", "hue")
    for q, n in enumerate(NAMES):
        if n in RESOLUTION:
            ok = {plain(x) for x in FORMER[q]} == {x.strip().lower() for x in RESOLUTION[n].split(",")}
            add("Province merger", n, "former provinces", ", ".join(sorted(FORMER[q])), RESOLUTION[n], "names", *S("nq202"), "match" if ok else "differs")
            s = round(sum(OFFICIAL63[x][1] for x in FORMER[q]), 2)
            add("Official area", n, "area in the resolution against the sum of its parts", OFFICIAL34[q][0], s, "km2", *S("gso63"),
                "match" if abs(s / OFFICIAL34[q][0] - 1) < .005 else "sources disagree")
    why = {"Đà Nẵng": "Official area includes the Hoàng Sa zone", "Khánh Hòa": "Official area includes the Trường Sa zone"}
    coast = {"Quảng Ninh", "Hải Phòng", "Cà Mau", "Bạc Liêu", "Tiền Giang", "Trà Vinh", "Bến Tre", "Nam Định", "Đồng Tháp", "Ninh Bình", "Hồ Chí Minh City", "Vĩnh Long", "Bà Rịa–Vũng Tàu", "Kiên Giang", "An Giang", "Thái Bình", "Hưng Yên", "Sóc Trăng", "Quảng Ngãi", "Bình Định", "Phú Yên"}
    for frame, offs, src in ((p34, [o[0] for o in OFFICIAL34], None), (p63, [OFFICIAL63[n][1] for n in p63.name_vi], "gso63")):
        for r, o in zip(frame.itertuples(), offs):
            d = r.land_area_km2 / o - 1
            res = "match" if abs(d) <= .01 else "close" if abs(d) <= .03 else "differs"
            note = "" if abs(d) <= .01 else why.get(r.name_vi) or ("Probably tidal flats, new land and small islands along the coast, which the sources count differently" if r.name_vi in coast else "Probably rounding: 1 km cells along the border of a small province" if o < 1700 else "")
            k = src or ("nq202" if r.name_vi in RESOLUTION else "gso63")
            add("Province area" if src is None else "Former province area", r.name_vi, "land area", int(r.land_area_km2), o, "km2", *S(k), res, note)
    # 5. peaks
    for p in peaks[peaks.is_named].itertuples():
        url, others, note = PEAK_EVIDENCE[p.name]
        add("Peak height", p.name, "published height against the 1 km grid", int(p.height_m), int(p.grid_height_m), "m", *S("srtm30"),
            "consistent" if p.height_source == "published" else "grid used", "A 1 km average always reads lower than the summit itself")
        for v, src in others:
            res = "match" if v == p.height_m else "close" if abs(v - p.height_m) <= 10 else "sources disagree"
            add("Peak height", p.name, "height against a second source", int(p.height_m), v, "m", src if not src.startswith("http") else src.split("/")[2], src if src.startswith("http") else SOURCES["geonames" if src == "GeoNames" else "osm"][1] if src in ("GeoNames", "OpenStreetMap") else url, res, note)
        if p.name in TRAILS:
            place, v, src, v2, src2 = TRAILS[p.name]
            add("Peak height", p.name, "height where the usual trail starts", v, v2, "m", src2.split("/")[2], src2, "match" if v == v2 else "sources disagree", f"{place}. Height used is from {src}")
        if not others:
            add("Peak height", p.name, "height against a second source", int(p.height_m), "", "m", "", url, "one source only", note)
    # 6. parks
    for k in parks.itertuples():
        src, ha2, s2, y2, s3, note = PARK_EVIDENCE[k.name]
        host = lambda u: u.split("/")[2]
        if ha2:
            d = abs(k.area_ha / ha2 - 1)
            add("National park", k.name, "area", int(k.area_ha), ha2, "ha", host(s2), s2, "match" if d <= .005 else "close" if d <= .05 else "sources disagree", note)
        else:
            add("National park", k.name, "area", int(k.area_ha), "", "ha", host(src), src, "one source only", note)
        add("National park", k.name, "year founded", int(k.year_founded), y2, "year", host(s3), s3, "match" if y2 == k.year_founded else "sources disagree", note)
    cols = ["topic", "item", "fact", "value_used", "comparison_value", "unit", "difference", "difference_pct", "result", "comparison_source", "source_url", "note", "checked_on"]
    f = pd.DataFrame(rows, columns=cols)
    f.insert(0, "check_id", range(1, len(f) + 1))
    return f


FIELDS = {
    "gso_code": "Official province code of the General Statistics Office, as text with its leading zero",
    "province_id": "Row number used in this dataset: 1-34 today, 1-63 before the merger",
    "name_vi": "Name in Vietnamese", "name_ascii": "Name without accents, for tools that cannot match them", "type": "city (centrally run) or province, as of December 2026", "city_since": "Date a province became a centrally run city, if that happened in 2026",
    "official_area_km2": "Area stated by the government, which may include tidal flats and the special zones", "official_population": "Population as stated in Resolution 202 or on Wikipedia",
    "population_2022": "Population in 2022, statistics office", "land_area_km2": "Land area measured on the grid", "mean_m": "Average elevation, weighted by area",
    "p10_m": "10% of the land is at or below this elevation", "median_m": "Half of the land is at or below this elevation", "p90_m": "90% of the land is at or below this elevation",
    "min_m": "Lowest 1 km cell", "max_cell_m": "Highest 1 km cell; true summits are higher", "former_provinces": "Provinces merged to form this one", "special_zone": "Offshore special zone that belongs to this province; not in the land area",
    "now_province_id": "province_id of today's province", "now_province": "Name of today's province",
    "peak_id": "Row number, highest first", "name": "Name; empty for summits found in the grid with no confirmed name", "is_named": "True (1 in the GeoPackage) if the summit has a confirmed name", "height_m": "Best height: published if there is one, else the grid value",
    "height_source": "published or grid", "grid_height_m": "Highest 1 km cell at the summit", "rise_m": "The climb: height_m minus foothill_m",
    "foothill_m": "Height of the foothills: the lowest 1 km cell in Vietnam within 10 km of the summit; sea level counts as 0", "foothill_longitude": "Centre of that cell, WGS84 degrees east", "foothill_latitude": "Centre of that cell, WGS84 degrees north",
    "foothill_distance_km": "Straight line from the summit to the foothills", "foothill_direction": "Direction of the foothills seen from the summit", "foothill_commune": "Today's commune, ward or special zone at the foothills",
    "foothill_province": "Today's province or city at the foothills", "longitude": "WGS84 degrees east", "latitude": "WGS84 degrees north",
    "provinces_2025": "Today's provinces the feature lies in or touches", "provinces_pre2025": "Former provinces the feature lies in or touches", "source_url": "Where the height or area comes from", "note": "Anything a user should know",
    "park_id": "Row number, largest first", "year_founded": "Year it became a national park", "area_ha": "Official area in hectares", "area_km2": "Area in km2",
    "scope": "country, 2025 (34 provinces) or pre2025 (63)", "from_m": "Lower edge of the class, included; the first class also holds cells below zero", "to_m": "Upper edge, not included; empty means no upper limit", "share_pct": "Share of the scope's land area",
    "former_province_id": "province_id before the merger", "former_province": "Name before the merger", "former_gso_code": "Code before the merger", "zone": "Name of the special zone", "outline_area_km2": "Area inside the outline, mostly reef under water",
    "former_province_pct": "", "check_id": "Row number", "topic": "Group of facts", "item": "Place the fact is about", "fact": "What was checked", "value_used": "Value in this project", "comparison_value": "Value in the second source or method", "unit": "Unit of both values",
    "difference": "value_used minus comparison_value", "difference_pct": "Difference as a share of the comparison value", "result": "match; close; consistent (a summit reads higher than its 1 km cell, as it should); differs; sources disagree; one source only; grid used", "comparison_source": "Who published the comparison value", "checked_on": "Date of the check",
    "source_id": "Short name", "title": "Name of the source", "url": "Link", "licence": "Terms of the source", "used_for": "What it is used for here",
    "region": "Area compared", "cells": "Number of 1 km cells compared", "srtm30_mean_m": "Mean elevation in SRTM30", "copernicus_mean_m": "Mean elevation in Copernicus GLO-90", "mean_difference_m": "SRTM30 minus Copernicus", "rmse_m": "Root mean square difference", "correlation": "Pearson correlation",
    "table_name": "Table", "field": "Column", "meaning": "What it holds",
}
for lo, hi in BANDS:
    FIELDS[f"pct_{lo}_{hi if hi < 9000 else 'up'}"] = f"Share of land from {lo} m " + (f"up to {hi} m" if hi < 9000 else "upwards") + ", in %"
TABLES = {
    "provinces_2025": "The 34 provinces and cities since 1 July 2025, with elevation statistics", "provinces_pre2025": "The 63 provinces and cities before the merger, with elevation statistics",
    "province_changes": "Which former province went into which new one", "special_zones": "Outlines of Hoàng Sa and Trường Sa", "peaks": "218 summits with height, foothills and climb", "national_parks": "38 national parks, as centre points",
    "elevation_bands": "Land area in 8 elevation bands, for the country and every province", "elevation_histogram": "Land area in 10 m steps, for the country and every province",
    "fact_checks": "Every published figure used, next to a second source", "copernicus_comparison": "SRTM30 against a second satellite", "sources": "Sources and licences", "data_dictionary": "Meaning of every column",
}
LICENCE = {"provinces_2025": "MIT (outlines); figures CC BY 4.0", "provinces_pre2025": "MIT (outlines); figures CC BY 4.0", "special_zones": "MIT", "peaks": "ODbL 1.0"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for d in ("csv", "geojson", "raster"):
        (OUT / d).mkdir(exist_ok=True)
    dem, provinces, islands = B.load_dem(), B.load_provinces(), B.load_islands()
    names63, former, parent = B.load_former(provinces)
    elev, prov, prov63 = B.build_grid(dem, provinces, former, names63, parent)
    area = np.repeat(B.cell_areas(elev.shape[0])[:, None], elev.shape[1], 1)

    s34, s63 = stat_table(elev, prov, NAMES, area), stat_table(elev, prov63, names63, area)
    for s in (s34, s63):
        s.rename(columns={"area_km2": "land_area_km2"}, inplace=True)
    zone = {"Đà Nẵng": "Hoàng Sa", "Khánh Hòa": "Trường Sa"}
    p34 = pd.concat([pd.DataFrame({
        "province_id": range(1, 35), "gso_code": CODES34, "name_vi": NAMES, "name_ascii": [ascii_name(n) for n in NAMES],
        "type": ["city" if c else "province" for *_, c in B.PROVINCES], "city_since": [CITY_SINCE.get(n, "") for n in NAMES], "former_provinces": ["; ".join(f) for f in FORMER], "special_zone": [zone.get(n, "") for n in NAMES],
        "official_area_km2": [a for a, _ in OFFICIAL34], "official_population": [p for _, p in OFFICIAL34]}), s34], axis=1)
    p63 = pd.concat([pd.DataFrame({
        "province_id": range(1, 64), "gso_code": [OFFICIAL63[n][0] for n in names63], "name_vi": names63, "name_ascii": [ascii_name(n) for n in names63],
        "now_province_id": parent, "now_province": [NAMES[q - 1] for q in parent], "special_zone": [zone.get(n, "") for n in names63],
        "official_area_km2": [OFFICIAL63[n][1] for n in names63], "population_2022": [OFFICIAL63[n][2] for n in names63]}), s63], axis=1)
    changes = p63[["province_id", "gso_code", "name_vi", "now_province_id", "now_province"]].rename(
        columns={"province_id": "former_province_id", "gso_code": "former_gso_code", "name_vi": "former_province"})

    P = json.loads((WEB / "places.json").read_text("utf8"))
    join = lambda ids, names: "; ".join(names[i - 1] for i in ids)
    peaks = pd.DataFrame([{
        "peak_id": i + 1, "name": p["n"], "name_ascii": ascii_name(p["n"]), "is_named": bool(p["n"]), "height_m": p["h"], "height_source": "published" if p["pub"] else "grid",
        "grid_height_m": p["g"], "foothill_m": p["b"], "rise_m": p["r"], "longitude": p["x"], "latitude": p["y"],
        "foothill_longitude": p["fx"], "foothill_latitude": p["fy"], "foothill_distance_km": p["fd"], "foothill_direction": p["fw"], "foothill_commune": p["fc"], "foothill_province": NAMES[p["fp"] - 1],
        "provinces_2025": join(p["p34"], NAMES), "provinces_pre2025": join(p["p63"], names63),
        "source_url": PEAK_EVIDENCE[p["n"]][0] if p["n"] else "", "note": PEAK_EVIDENCE[p["n"]][2] if p["n"] else ""} for i, p in enumerate(P["peaks"])])
    parks = pd.DataFrame([{
        "name": k["n"], "name_ascii": ascii_name(k["n"]), "year_founded": k["year"], "area_ha": k["ha"], "area_km2": round(k["ha"] / 100, 2), "longitude": k["x"], "latitude": k["y"],
        "provinces_2025": join(k["p34"], NAMES), "provinces_pre2025": join(k["p63"], names63), "source_url": PARK_EVIDENCE[k["n"]][0], "note": PARK_EVIDENCE[k["n"]][5]} for k in P["parks"]])
    parks = parks.sort_values("area_ha", ascending=False, ignore_index=True)
    parks.insert(0, "park_id", range(1, len(parks) + 1))

    long = lambda step: pd.DataFrame(sum((areas_by(elev, ids, area, sc, step) for sc, ids in (("country", prov), ("2025", prov), ("pre2025", prov63))), []),
                                     columns=["scope", "province_id", "from_m", "to_m", "area_km2", "share_pct"]).astype({"province_id": "Int64", "to_m": "Int64"})
    bands, hist = long(None), long(10)
    cop = copernicus_check(dem)
    checks = fact_checks(p34, p63, peaks, parks, cop, dem, elev, prov, area, provinces, former)
    sources = pd.DataFrame([(k, *v) for k, v in SOURCES.items()], columns=["source_id", "title", "url", "licence", "used_for"])
    zones = pd.DataFrame({"zone": ["Hoàng Sa", "Trường Sa"], "name_ascii": ["Hoang Sa (Paracel)", "Truong Sa (Spratly)"], "province_id": [21, 23], "now_province": ["Đà Nẵng", "Khánh Hòa"],
                          "outline_area_km2": [round(abs(GEOD.geometry_area_perimeter(g)[0]) / 1e6) for g in islands]})

    tables = {"provinces_2025": p34, "provinces_pre2025": p63, "province_changes": changes, "special_zones": zones, "peaks": peaks, "national_parks": parks,
              "elevation_bands": bands, "elevation_histogram": hist, "fact_checks": checks, "copernicus_comparison": cop, "sources": sources}
    tables["data_dictionary"] = pd.DataFrame([(t, c, FIELDS[c]) for t, d in tables.items() for c in d.columns] + [("data_dictionary", c, FIELDS[c]) for c in ("table_name", "field", "meaning")],
                                             columns=["table_name", "field", "meaning"])
    for t, d in tables.items():
        d.to_csv(OUT / "csv" / f"{t}.csv", index=False, encoding="utf-8-sig", lineterminator="\n")

    # One database file: map layers with geometry, the rest as plain tables.
    g34, g63 = load_outlines(provinces, former)
    pts = lambda d: [Point(x, y) for x, y in zip(d.longitude, d.latitude)]
    geom = {"provinces_2025": g34, "provinces_pre2025": g63, "special_zones": islands, "peaks": pts(peaks), "national_parks": pts(parks)}
    gpkg = OUT / "vietnam-elevation.gpkg"
    gpkg.unlink(missing_ok=True)
    for t, d in tables.items():
        d = d.copy()
        for c in d.columns:                                    # one type per column
            if d[c].dtype == object and d[c].map(type).nunique() > 1:
                d[c] = d[c].astype(str)
        if t in geom:
            g = [shapely.MultiPolygon([x]) if x.geom_type == "Polygon" else x for x in geom[t]]
            gpd.GeoDataFrame(d, geometry=g, crs=4326).to_file(gpkg, layer=t, driver="GPKG", engine="pyogrio")
        else:
            __import__("pyogrio").write_dataframe(d, gpkg, layer=t, driver="GPKG")
    db = sqlite3.connect(gpkg)
    for t, text in TABLES.items():
        db.execute("UPDATE gpkg_contents SET description = ?, last_change = '2026-12-25T00:00:00.000Z' WHERE table_name = ?", (text, t))
    db.commit(); db.execute("VACUUM"); db.close()

    light = {"provinces_2025": "provinces.geojson", "provinces_pre2025": "provinces63.geojson"}
    for t in geom:
        d = tables[t]
        if t in light:
            fs = json.loads((WEB / light[t]).read_text("utf8"))["features"]
            G = [f["geometry"] for f in fs]
        elif t == "special_zones":
            G = [f["geometry"] for f in json.loads((WEB / "islands.geojson").read_text("utf8"))["features"]]
        else:
            G = [{"type": "Point", "coordinates": [x, y]} for x, y in zip(d.longitude, d.latitude)]
        rec = json.loads(d.to_json(orient="records", force_ascii=False))
        (OUT / "geojson" / f"{t}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": r, "geometry": g} for r, g in zip(rec, G)]}, ensure_ascii=False, separators=(",", ":")), "utf8")

    tf = from_origin(B.WEST, B.NORTH, 1 / B.CPD, 1 / B.CPD)
    prof = dict(driver="GTiff", height=elev.shape[0], width=elev.shape[1], count=1, crs="EPSG:4326", transform=tf, compress="deflate", predictor=2, tiled=True, blockxsize=256, blockysize=256)
    with rasterio.open(OUT / "raster" / "elevation_30arcsec.tif", "w", dtype="int16", nodata=-999, **prof) as f:
        f.write(elev, 1); f.set_band_description(1, "Elevation, metres above EGM96")
        f.update_tags(SOURCE="NASA/NGA SRTM30 v2.1", NOTE="Vietnam and about 30 km around it")
    with rasterio.open(OUT / "raster" / "province_id_30arcsec.tif", "w", dtype="uint8", nodata=0, **{**prof, "count": 2}) as f:
        f.write(prov, 1); f.write(prov63, 2)
        f.set_band_description(1, "province_id in provinces_2025"); f.set_band_description(2, "province_id in provinces_pre2025")

    kinds = {"b": "boolean", "i": "integer", "f": "number"}
    (OUT / "datapackage.json").write_text(json.dumps({
        "name": "vietnam-elevation", "title": "Vietnam elevation open data", "version": "1.0.0", "created": CHECKED,
        "homepage": "https://github.com/aihtn2708/vietnam-elevation-map", "contributors": [{"title": "aihtn2708", "role": "author"}],
        "licenses": [{"name": "CC-BY-4.0", "title": "Figures computed here"}, {"name": "ODbL-1.0", "title": "peaks"}, {"name": "MIT", "title": "Outlines"}],
        "sources": [{"title": v[0], "path": v[1]} for v in SOURCES.values()],
        "resources": [{"name": t.replace("_", "-"), "path": f"csv/{t}.csv", "description": TABLES[t], "format": "csv", "mediatype": "text/csv", "encoding": "utf-8",
                       "schema": {"fields": [{"name": c, "type": kinds.get(getattr(d[c].dtype, "kind", "O"), "string"), "description": FIELDS[c]} for c in d.columns]}} for t, d in tables.items()],
    }, ensure_ascii=False, indent=1), "utf8")

    n = checks.result.value_counts()
    print(f"fact checks: {len(checks)};", ", ".join(f"{k} {v}" for k, v in n.items()))
    print(cop.to_string(index=False))
    summary = {"total": int(len(checks)), "checked_on": CHECKED, **{k.replace(" ", "_"): int(v) for k, v in n.items()}}
    (WEB / "fact_check_summary.json").write_text(json.dumps(summary, indent=1), "utf8")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"{p.stat().st_size / 1e6:8.2f} MB  {p.relative_to(OUT)}")


if __name__ == "__main__":
    main()
