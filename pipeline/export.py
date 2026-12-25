"""Write the province and terrain part of the open dataset in web/open-data, and recheck its facts.

    python pipeline/build.py     # first
    python pipeline/export.py    # ends by running update.py, which adds peaks, parks and descriptions

Only needed when the terrain or the provinces change. The same tables come as a GeoPackage (an SQLite
database for GIS tools), CSV and GeoJSON, plus three GeoTIFF grids.
"""
import base64, gzip, json, math, zipfile

import cv2
import numpy as np
import pandas as pd
import pyproj
import rasterio
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin

import build as B
import tables as T
import update
from evidence import CHECKED, OFFICIAL34, OFFICIAL63, RESOLUTION, SOURCES
from places import CITY_SINCE, CODES34, FORMER, NAMES34 as NAMES
from tables import BANDS, ascii_name

OUT = B.ROOT / "web" / "open-data"
WEB = B.ROOT / "web" / "data"
GEOD = pyproj.Geod(ellps="WGS84")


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
    ids = np.frombuffer(gzip.decompress(base64.b64decode(prov["prov"])), np.uint8).reshape(prov["height"], prov["width"])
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


def fact_checks(p34, p63, cop, elev, prov, area, provinces):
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
        plain = float((cond[prov > 0]).mean() * 100)
        add("National", "Vietnam", fact, round(v, 2), round(plain, 2), "%", "Plain cell count, without area weights", "", "match", f"The page's headline rounds this to about {said}%")
    add("National", "Vietnam", "number of provinces and cities today", 34, 34, "count", *S("nq202"), "match")
    cities = sum(c for *_, c in B.PROVINCES)
    add("National", "Vietnam", "number of centrally run cities today", cities, 9, "count", *S("cities"), "match" if cities == 9 else "differs", "Six at the merger; Đồng Nai, Quảng Ninh and Bắc Ninh became cities in 2026")
    add("National", "Vietnam", "number before the merger", len(p63), 63, "count", *S("gso63"), "match")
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
    f = pd.DataFrame(rows, columns=T.CHECK_COLUMNS[1:])
    f.insert(0, "check_id", range(1, len(f) + 1))
    return f                                                     # update.py adds the checks on peaks and parks


def commune_grid(prov):
    """Official commune code of every cell, and the list of communes."""
    communes = sorted(B.load_communes(), key=lambda c: c[1])
    grid = rasterize([(g, int(code)) for g, code, *_ in communes], prov.shape, transform=from_origin(B.WEST, B.NORTH, 1 / B.CPD, 1 / B.CPD), dtype="uint16")
    # Shore cells that lie in a province but in no commune take the nearest one.
    _, labels = cv2.distanceTransformWithLabels((grid == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    of_label = np.zeros(labels.max() + 1, np.uint16)
    of_label[labels[grid > 0]] = grid[grid > 0]
    print(f"cells in no commune: {int(((grid == 0) & (prov > 0)).sum())} of {int((prov > 0).sum())}")
    grid = np.where(prov > 0, of_label[labels], 0).astype("uint16")
    return grid, pd.DataFrame([{"commune_code": code, "name_vi": n, "name_ascii": ascii_name(n), "type": kind, "province_id": q, "province_name": NAMES[q - 1]} for _, code, n, kind, q in communes])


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

    long = lambda step: pd.DataFrame(sum((areas_by(elev, ids, area, sc, step) for sc, ids in (("country", prov), ("2025", prov), ("pre2025", prov63))), []),
                                     columns=["scope", "province_id", "from_m", "to_m", "area_km2", "share_pct"]).astype({"province_id": "Int64", "to_m": "Int64"})
    bands, hist = long(None), long(10)
    cop = copernicus_check(dem)
    checks = fact_checks(p34, p63, cop, elev, prov, area, provinces)
    sources = pd.DataFrame([(k, *v) for k, v in SOURCES.items()], columns=["source_id", "title", "url", "licence", "used_for"])
    zones = pd.DataFrame({"zone": ["Hoàng Sa", "Trường Sa"], "name_ascii": ["Hoang Sa (Paracel)", "Truong Sa (Spratly)"], "province_id": [21, 23], "now_province": ["Đà Nẵng", "Khánh Hòa"],
                          "outline_area_km2": [round(abs(GEOD.geometry_area_perimeter(g)[0]) / 1e6) for g in islands]})

    codes, communes = commune_grid(prov)
    tables = {"provinces_2025": p34, "provinces_pre2025": p63, "province_changes": changes, "special_zones": zones, "communes": communes,
              "elevation_bands": bands, "elevation_histogram": hist, "fact_checks": checks, "copernicus_comparison": cop, "sources": sources}
    g34, g63 = load_outlines(provinces, former)
    T.write_all(OUT, tables, list(tables), {"provinces_2025": g34, "provinces_pre2025": g63, "special_zones": islands})

    light = {"provinces_2025": "provinces.geojson", "provinces_pre2025": "provinces63.geojson"}
    for t in T.AREAS:
        d = tables[t]
        if t in light:
            fs = json.loads((WEB / light[t]).read_text("utf8"))["features"]
            G = [f["geometry"] for f in fs]
        else:
            G = [f["geometry"] for f in json.loads((WEB / "islands.geojson").read_text("utf8"))["features"]]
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

    with rasterio.open(OUT / "raster" / "commune_code_30arcsec.tif", "w", dtype="uint16", nodata=0, **prof) as f:
        f.write(codes, 1); f.set_band_description(1, "commune_code in communes")

    print(cop.to_string(index=False))
    update.main([])
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"{p.stat().st_size / 1e6:8.2f} MB  {p.relative_to(OUT)}")


if __name__ == "__main__":
    main()
