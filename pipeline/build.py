"""Build the terrain and province files of the web map, from open sources.

    python pipeline/build.py            # downloads to pipeline/cache on first run
    python pipeline/build.py --summits  # list summits that data/peaks.csv does not have yet

Only needed when the terrain or the provinces change. For peaks, parks and descriptions, edit data/ and run update.py.

Outputs (web/data):
    relief-*.json           Terrarium-encoded PNG elevation tiles, zoom 4-8, as {"z/x/y": base64}
    grid.json               30 arc-second analysis grid: elevation + province number
    provinces.geojson       34 provinces in place since July 2025, simplified for display
    provinces63.geojson     the 63 former provinces, nested exactly inside the 34
    islands.geojson         reefs and islets of the Hoàng Sa and Trường Sa special zones
    mask.geojson            land and sea outside Vietnam
    provinces.csv, provinces63.csv   elevation statistics by province
    summary.json            national statistics
"""
import base64, csv, gzip, json, math, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

import cv2
import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

from places import BREAKS, CODES34, CPD, EAST, FORMER, NORTH, PROVINCES, SOUTH, WEST

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "pipeline" / "cache"
OUT = ROOT / "web" / "data"

GH = "https://raw.githubusercontent.com/"
# NASA/NGA SRTM30 v2.1, tile E100N40 (100-140E, 10S-40N), public domain.
SRTM = GH + "K-Francis-H/srtm30/master/data/e100n40.dem.zip"
# 34 provinces, derived from sapnhap.bando.com.vn, MIT licence, pinned commit.
PROV = (GH + "thanglequoc/vietnamese-provinces-database/8b78ba5118715e1fa81769286724db79346abf52/"
        "dataset-generation-scripts/resources/gis/geojson_11Mar2026/{}/province.geojson")
# The same project's 3,321 communes, used to rebuild the former provinces.
WARDS = PROV[:PROV.index("geojson_11Mar2026/")] + "geojson_11Mar2026.zip"
# Names of the communes with their accents, same project.
COMMUNES = (GH + "thanglequoc/vietnamese-provinces-database/8b78ba5118715e1fa81769286724db79346abf52/"
            "json/vn_only_simplified_json_generated_data_vn_units_minified.json")
# Natural Earth 1:10m land, public domain.
LAND = GH + "nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson"

Z_MIN, Z_MAX = 4, 8
NODATA = -999                               # grid cells more than ~30 km outside Vietnam


def fetch(url, name):
    path = CACHE / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print("download", name)
        for attempt in range(7):
            try:
                with urllib.request.urlopen(urllib.parse.quote(url, safe=":/"), timeout=120) as r:
                    path.write_bytes(r.read())
                break
            except urllib.error.HTTPError as e:         # GitHub limits quick repeat downloads
                if e.code not in (429, 502, 503) or attempt == 6:
                    raise
                wait = 5 * 2 ** attempt
                print(f"  busy ({e.code}), retrying in {wait} s")
                time.sleep(wait)
    return path


def load_dem():
    """Whole SRTM30 tile as int16 metres; row 0 = 40N, column 0 = 100E."""
    with zipfile.ZipFile(fetch(SRTM, "e100n40.dem.zip")) as z:
        raw = z.read(next(n for n in z.namelist() if n.upper().endswith(".DEM")))
    dem = np.frombuffer(raw, ">i2").reshape(6000, 4800).astype(np.int16)
    return np.where(dem == -9999, 0, dem)


def load_provinces():
    shapes = []
    for folder, _, _ in PROVINCES:
        d = json.loads(fetch(PROV.format(folder), f"prov/{folder}.geojson").read_text("utf8"))
        geoms = [shapely.make_valid(shape(f["geometry"])) for f in d["features"]]
        shapes.append(polygons(unary_union(geoms)))
    return shapes


def load_former(provinces):
    """Rebuild the 63 former provinces from today's communes, so both sets share borders."""
    # former_communes.csv lists the former province of every commune in a merged province. It was
    # derived from the official commune codes, which run in one block per former province.
    with open(ROOT / "pipeline" / "former_communes.csv", encoding="utf-8") as f:
        belongs = {(int(r["new_province_no"]), int(r["commune_file_no"])): r["former_province"] for r in csv.DictReader(f)}
    assert sum(map(len, FORMER)) == 63
    groups = {}
    with zipfile.ZipFile(fetch(WARDS, "wards.zip")) as z:
        for name in z.namelist():
            parts = name.split("/")
            if len(parts) < 4 or parts[2] != "wards" or not name.endswith(".geojson"):
                continue
            q = int(parts[1].split("_")[0])
            if len(FORMER[q - 1]) == 1 or "hoang_sa" in name or "truong_sa" in name:
                continue
            g = shapely.make_valid(shape(json.loads(z.read(name))["features"][0]["geometry"]))
            groups.setdefault(belongs[q, int(parts[3].split("_")[0])], []).append(g)
    names, shapes, parent = [], [], []
    for q, members in enumerate(FORMER):
        if len(members) == 1:
            pieces = [provinces[q]]
        else:
            pieces, rest = [], provinces[q]
            for n in members:
                g = polygons(shapely.make_valid(unary_union(groups[n]).buffer(3e-4).buffer(-3e-4).intersection(rest)))
                rest = polygons(shapely.make_valid(rest.difference(g)))
                pieces.append([g])
            # Slivers and islets outside every commune go to the nearest member.
            for part in shapely.get_parts(rest):
                min(pieces, key=lambda c: c[0].distance(part)).append(part)
            pieces = [polygons(shapely.make_valid(unary_union(c))) for c in pieces]
        for n, g in zip(members, pieces):
            names.append(n); shapes.append(g); parent.append(q + 1)
    return names, shapes, parent


def load_islands():
    """Outlines of the Hoàng Sa and Trường Sa special zones, from the commune file."""
    out = []
    with zipfile.ZipFile(fetch(WARDS, "wards.zip")) as z:
        for key in ("hoang_sa", "truong_sa"):
            name = next(n for n in z.namelist() if key in n and n.endswith(".geojson"))
            out.append(polygons(shapely.make_valid(
                shape(json.loads(z.read(name))["features"][0]["geometry"]))))
    return out


def slug(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return re.sub("[^a-z0-9]+", "_", "".join(c for c in s if not unicodedata.combining(c))).strip("_")


# Outlines whose file names are the same without accents, by (province, file number): official commune code.
SAME_SPELLING = {
    (1, 12): "10330", (8, 81): "02143", (8, 82): "05665", (13, 18): "10888", (13, 19): "10903", (22, 5): "21523", (22, 6): "21484",
    (22, 70): "21289", (22, 71): "21292", (27, 76): "25534", (27, 77): "27826", (28, 38): "25294", (28, 39): "25280",
    (29, 146): "25807", (29, 147): "27676", (31, 84): "29938", (31, 85): "30157"}


def load_communes():
    """Today's 3,321 communes as (outline, official code, name, type, province number)."""
    names, loose, by_code = {}, {}, {}
    for p in json.loads(fetch(COMMUNES, "communes.json").read_text("utf8")):
        for w in p["Wards"]:
            q, full = CODES34.index(p["Code"]) + 1, unicodedata.normalize("NFC", w["FullName"])
            full = full[0].upper() + full[1:]
            kind, name = re.match("(Xã|Phường|Đặc khu) (.+)", full).groups()
            names[q, slug(kind), slug(name)] = loose[q, slug(name)] = by_code[w["Code"]] = (kind, name, w["Code"])
            # The outline files drop these syllables from a name: "Đan Phượng" is filed as "đan".
            loose.setdefault((q, re.sub("phuong|xa|quan|huyen", "", slug(name)).strip("_")), (kind, name, w["Code"]))
    kinds = {"Xã": "commune", "Phường": "ward", "Đặc khu": "special zone"}
    out, changed, missing = [], [], []
    with zipfile.ZipFile(fetch(WARDS, "wards.zip")) as z:
        for info in z.infolist():
            parts = info.filename.split("/")
            if len(parts) < 4 or parts[2] != "wards" or not info.filename.endswith(".geojson"):
                continue
            stem, number = parts[3][:-8], int(parts[3].split("_")[0])
            try:
                stem = stem.encode("cp437").decode("utf8")          # names stored without the UTF-8 flag
            except UnicodeError:
                pass
            stem = slug(stem.split("_", 1)[1])
            kind = next(k for k in ("dac_khu", "phuong", "xa") if stem.endswith("_" + k))
            q = int(parts[1].split("_")[0])
            name = stem[:-len(kind) - 1]
            full = by_code.get(SAME_SPELLING.get((q, number))) or names.get((q, kind, name))
            if not full:                                          # a commune that has since become a ward
                full = loose.get((q, name))
                changed.append(f"{q} {name} -> {full}")
            if not full:
                missing.append(info.filename)
                continue
            out.append((shapely.make_valid(shape(json.loads(z.read(info))["features"][0]["geometry"])), full[2], full[1], kinds[full[0]], q))
    assert len({c[1] for c in out}) == len(out), "two outlines were given the same commune"
    print(f"communes: {len(out)} named, {len(changed) - len(missing)} renamed or changed type, {len(missing)} without a match {missing}")
    return out


def polygons(g):
    parts = [p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(parts)


def dump_geojson(path, features):
    def r(o):
        return [r(i) for i in o] if isinstance(o, (list, tuple)) else round(o, 4)
    for f in features:
        f["geometry"]["coordinates"] = r(f["geometry"]["coordinates"])
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                               ensure_ascii=False, separators=(",", ":")), "utf8")


def build_grid(dem, provinces, former, names63, parent):
    r0, c0 = round((40 - NORTH) * CPD), round((WEST - 100) * CPD)
    h, w = round((NORTH - SOUTH) * CPD), round((EAST - WEST) * CPD)
    elev = dem[r0:r0 + h, c0:c0 + w].copy()
    prov = rasterize([(g, i + 1) for i, g in enumerate(provinces)], (h, w),
                     transform=from_origin(WEST, NORTH, 1 / CPD, 1 / CPD), dtype="uint8")
    # Former provinces: rasterise, then keep every cell inside the province that replaced it.
    prov63 = np.zeros_like(prov)
    for q in range(1, 35):
        ids = [i for i, p in enumerate(parent) if p == q]
        inside = prov == q
        if len(ids) == 1:
            prov63[inside] = ids[0] + 1
            continue
        part = rasterize([(former[i], i + 1) for i in ids], (h, w),
                         transform=from_origin(WEST, NORTH, 1 / CPD, 1 / CPD), dtype="uint8")
        hole = inside & (part == 0)
        if hole.any():
            labels = np.stack([cv2.distanceTransform((part != i + 1).astype(np.uint8), cv2.DIST_L2, 5) for i in ids])
            part[hole] = (np.array(ids)[labels.argmin(0)] + 1)[hole]
        prov63[inside] = part[inside]
    # Keep a 0.3 degree collar around Vietnam so profiles can cross the border.
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (73, 73))
    keep = cv2.dilate((prov > 0).astype(np.uint8), k) > 0
    elev[~keep] = NODATA
    delta = np.diff(elev.astype(np.int32), axis=1, prepend=0).astype("<i2")
    pack = lambda a: base64.b64encode(gzip.compress(a.tobytes(), 9, mtime=0)).decode()
    (OUT / "grid.json").write_text(json.dumps({
        "nodata": NODATA, "west": WEST, "north": NORTH, "cellsPerDegree": CPD, "width": w, "height": h,
        "encoding": "base64 of gzip; elev = int16 LE metres, delta along rows; prov, prov63 = uint8",
        "names": [n for _, n, _ in PROVINCES], "city": [c for *_, c in PROVINCES],
        "names63": names63, "parent63": parent,
        "elev": pack(delta), "prov": pack(prov), "prov63": pack(prov63)}, ensure_ascii=False), "utf8")
    return elev, prov, prov63


def cell_areas(h):
    """km2 of a grid cell in each row (spherical zone, authalic radius)."""
    top = np.radians(NORTH - np.arange(h) / CPD)
    bot = np.radians(NORTH - (np.arange(h) + 1) / CPD)
    return 6371.0072 ** 2 * math.radians(1 / CPD) * (np.sin(top) - np.sin(bot))


def stats(elev, area):
    order = np.argsort(elev, kind="stable")
    e, a = elev[order].astype(float), area[order]
    cum = np.cumsum(a)
    q = lambda p: int(e[np.searchsorted(cum, p * cum[-1])])
    share = lambda lo, hi: float(a[(e >= lo) & (e < hi)].sum() / cum[-1] * 100)
    return {"area_km2": round(float(cum[-1])), "mean_m": round(float((e * a).sum() / cum[-1]), 1),
            "p10_m": q(.1), "median_m": q(.5), "p90_m": q(.9),
            "min_m": int(e[0]), "max_cell_m": int(e[-1]),
            **{f"pct_{lo}_{hi if hi < 9000 else 'up'}": round(share(lo if lo else -999, hi), 2)
               for lo, hi in zip(BREAKS, BREAKS[1:])}}


def build_stats(elev, prov, names, file):
    area = np.repeat(cell_areas(elev.shape[0])[:, None], elev.shape[1], 1)
    m = prov > 0
    summary = stats(elev[m], area[m])
    rows = [{"province": n, **stats(elev[prov == i + 1], area[prov == i + 1])}
            for i, n in enumerate(names)]
    rows.sort(key=lambda r: -r["mean_m"])
    with open(OUT / file, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, rows[0].keys()); wr.writeheader(); wr.writerows(rows)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), "utf8")
    return summary, rows


def clean_coverage(shapes):
    """Redraw shapes from one shared set of border lines, so neighbours match point for point."""
    lines = unary_union([shapely.set_precision(g.boundary, 1e-4) for g in shapes])
    faces = [f for f in shapely.get_parts(shapely.polygonize([lines]))]
    tree, groups = shapely.STRtree(shapes), {}
    for f in faces:
        c = f.representative_point()
        hit = tree.query(c, predicate="within")
        if len(hit) == 0 and f.area > 1e-5:
            continue                                    # sea enclosed by coastlines
        groups.setdefault(int(hit[0]) if len(hit) else int(tree.nearest(c)), []).append(f)
    return [polygons(unary_union(groups[i])) for i in range(len(shapes))]


def simplify(shapes, names, file):
    # Coverage simplification keeps shared borders identical on both sides.
    if not shapely.coverage_is_valid(np.array(shapes, dtype=object)):
        shapes = clean_coverage(shapes)
    simple = shapely.coverage_simplify(np.array(shapes, dtype=object), 0.004)
    simple = [polygons(shapely.make_valid(g)) for g in simple]
    dump_geojson(OUT / file, [
        {"type": "Feature", "id": i + 1, "properties": {"id": i + 1, "name": names[i]},
         "geometry": mapping(g)} for i, g in enumerate(simple)])
    return simple


def build_vectors(provinces, former, names63, islands):
    simple = simplify(provinces, [n for _, n, _ in PROVINCES], "provinces.geojson")
    simplify(former, names63, "provinces63.geojson")
    dump_geojson(OUT / "islands.geojson", [
        {"type": "Feature", "properties": {"zone": zone, "id": i34, "id63": names63.index(n63) + 1},
         "geometry": mapping(polygons(shapely.make_valid(g.simplify(0.0008))))}
        for zone, i34, n63, g in (("Hoàng Sa", 21, "Đà Nẵng", islands[0]), ("Trường Sa", 23, "Khánh Hòa", islands[1]))])
    frame = box(80, -5, 132, 40)
    vn = unary_union(simple)
    # The buffer absorbs small mismatches between the two coastline sources.
    land = json.loads(fetch(LAND, "ne_10m_land.geojson").read_text("utf8"))["features"]
    land = polygons(unary_union([shapely.make_valid(shape(f["geometry"])) for f in land]).intersection(frame))
    near = vn.buffer(0.03)
    other = polygons(land.difference(vn).simplify(0.01).buffer(0))
    parts = [p for p in shapely.get_parts(other) if p.area > 0.0008 and not near.contains(p)]
    other = polygons(shapely.make_valid(unary_union(parts)).difference(vn))
    sea = polygons(frame.difference(vn).difference(other))
    dump_geojson(OUT / "mask.geojson", [
        {"type": "Feature", "properties": {"kind": k}, "geometry": mapping(g)}
        for k, g in (("sea", sea), ("land", other))])


def find_summits(dem):
    """Every local top in the grid with its prominence, by flooding from the highest cell down."""
    n, w0, rows, cols = 24, 101.5, 16 * CPD, int(8.5 * CPD)
    z = dem[(40 - n) * CPD:(40 - n) * CPD + rows, round((w0 - 100) * CPD):round((w0 - 100) * CPD) + cols].astype(np.int32)
    flat, parent, prom = z.ravel(), np.full(rows * cols, -1, np.int64), {}

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i in np.argsort(-z, axis=None, kind="stable"):
        if flat[i] <= 20:
            break
        parent[i] = i
        y, x = divmod(int(i), cols)
        near = {root(yy * cols + xx) for yy in range(max(0, y - 1), min(rows, y + 2))
                for xx in range(max(0, x - 1), min(cols, x + 2))
                if (yy, xx) != (y, x) and parent[yy * cols + xx] >= 0}
        if not near:
            prom[int(i)] = int(flat[i])
            continue
        top, *lower = sorted(near, key=lambda r: -flat[r])
        parent[i] = top
        for r in lower:
            prom[int(r)] = int(flat[r] - flat[i])
            parent[r] = top
    return [(n - (i // cols + .5) / CPD, w0 + (i % cols + .5) / CPD, int(flat[i]), p) for i, p in prom.items() if p >= 60]


def list_summits(dem, provinces):
    """Summits with at least 200 m of prominence that data/peaks.csv does not have yet."""
    with open(ROOT / "data" / "peaks.csv", encoding="utf-8-sig") as f:
        have = [(float(r["latitude"]), float(r["longitude"])) for r in csv.DictReader(f)]
    km = lambda a, b, c, d: math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))
    rows = []
    for la, lo, height, prominence in find_summits(dem):
        if prominence >= 200 and all(km(la, lo, *p) > 3 for p in have):
            q = next((i for i, g in enumerate(provinces) if g.contains(shapely.Point(lo, la))), None)
            if q is not None:
                rows.append((round(la, 4), round(lo, 4), height, prominence, PROVINCES[q][1]))
    rows.sort(key=lambda r: -r[3])
    path = CACHE / "unlisted_summits.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["latitude", "longitude", "grid_height_m", "prominence_m", "province_2025"]); w.writerows(rows)
    print(f"{len(rows)} summits not in data/peaks.csv: {path}")


def build_tiles(dem):
    """Resample to Web Mercator and write Terrarium PNGs, packed by zoom: h = R*256 + G + B/256 - 32768."""
    src = np.clip(dem[round((40 - 30) * CPD):round((40 - 4) * CPD), :15 * CPD], 0, None).astype(np.float32)
    # Fade neighbouring terrain to zero at the frame edge (100-101E, 110.5-112E, 24.5-26N)
    # so the shading ends softly. Vietnam lies wholly inside the untouched part.
    lon = 100 + (np.arange(src.shape[1]) + .5) / CPD
    lat = 30 - (np.arange(src.shape[0]) + .5) / CPD
    src *= (np.clip(lon - 100, 0, 1) * np.clip((112 - lon) / 1.5, 0, 1))[None, :] * np.clip((26 - lat) / 1.5, 0, 1)[:, None]
    packs = {}
    for z in range(Z_MAX, Z_MIN - 1, -1):
        n = 2 ** z
        x0, x1 = int((100 + 180) / 360 * n), int((112 + 180) / 360 * n)
        ty = lambda la: int((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n)
        y0, y1 = ty(26), ty(7.5)
        W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
        px = (x0 * 256 + np.arange(W) + .5) / (256 * n) * 360 - 180
        t = (y0 * 256 + np.arange(H) + .5) / (256 * n)
        py = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * t))))
        mx, my = np.meshgrid((px - 100) * CPD - .5, (30 - py) * CPD - .5)
        # Average first when shrinking, so coarse zooms do not alias.
        step = 360 / (256 * n) * CPD
        img = cv2.GaussianBlur(src, (0, 0), step / 2.2) if step > 1.3 else src
        out = cv2.remap(img, mx.astype(np.float32), my.astype(np.float32),
                        cv2.INTER_CUBIC, borderValue=0)
        q = np.round(np.clip(out, 0, None) * 4).astype(np.int32)       # 0.25 m steps
        v = q // 4 + 32768
        rgb = np.dstack([(q % 4) * 64, v % 256, v // 256]).astype(np.uint8)   # OpenCV wants BGR
        for i in range(y1 - y0 + 1):
            for j in range(x1 - x0 + 1):
                tile = rgb[i * 256:(i + 1) * 256, j * 256:(j + 1) * 256]
                if not q[i * 256:(i + 1) * 256, j * 256:(j + 1) * 256].any():
                    continue                            # flat sea: the page fills these in
                png = cv2.imencode(".png", tile, [cv2.IMWRITE_PNG_COMPRESSION, 9])[1].tobytes()
                # Zoom 8 is split at tile row 116 (about 16.6N) so a close-up loads only its half.
                name = "4-6" if z <= 6 else "7" if z == 7 else "8n" if y0 + i < 116 else "8s"
                packs.setdefault(name, {})[f"{z}/{x0 + j}/{y0 + i}"] = base64.b64encode(png).decode()
    flat = cv2.imencode(".png", np.full((256, 256, 3), (0, 0, 128), np.uint8))[1].tobytes()
    packs["4-6"]["flat"] = base64.b64encode(flat).decode()
    for name, tiles in packs.items():
        p = OUT / f"relief-{name}.json"
        p.write_text(json.dumps(tiles, separators=(",\n", ":")))
        print(f"{p.name}: {len(tiles)} tiles, {p.stat().st_size / 1e6:.1f} MB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dem, provinces = load_dem(), load_provinces()
    if "--summits" in sys.argv:
        return list_summits(dem, provinces)
    islands = load_islands()
    names63, former, parent = load_former(provinces)
    elev, prov, prov63 = build_grid(dem, provinces, former, names63, parent)
    summary, rows = build_stats(elev, prov, [n for _, n, _ in PROVINCES], "provinces.csv")
    _, rows63 = build_stats(elev, prov63, names63, "provinces63.csv")
    print(json.dumps(summary))
    for r in rows + rows63:
        print(f"{r['province']:<18}{r['area_km2']:>7}{r['mean_m']:>8}{r['median_m']:>6}{r['max_cell_m']:>6}")
    build_vectors(provinces, former, names63, islands)
    build_tiles(dem)


if __name__ == "__main__":
    sys.exit(main())
