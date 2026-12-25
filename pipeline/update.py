"""Check the files in data/ and update the website and open dataset from them.

    python pipeline/update.py            # check, then update everything that depends on data/
    python pipeline/update.py --check    # check only, write nothing

Edit data/*.csv, run this, done. It needs no download and takes a few seconds. GitHub runs the
same script on every pull request and on every change to data/ (see .github/workflows/pages.yml).
The meaning of every column is in data/dictionary.csv, and the checks below read their rules from it.
"""
import csv, datetime, hashlib, io, json, math, os, re, sys, unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio
import rasterio
import shapely

import tables as T
from evidence import SOURCES
from places import FORMER, NAMES34, NORTH, WEST, CPD, CITIES34

ROOT = Path(__file__).resolve().parent.parent
DATA, WEB, OPEN = ROOT / "data", ROOT / "web" / "data", ROOT / "web" / "open-data"
AUDIO = ROOT / "web" / "audio"
FILES = {"peaks.csv": "peak_id", "national_parks.csv": "park_id", "descriptions.csv": "place_id", "second_sources.csv": "place_id"}
WAYS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
LANDFORMS = {"high mountain": "núi cao", "medium mountain": "núi trung bình", "low mountain": "núi thấp", "hill": "đồi"}
BELTS = {"tropical lowland": "đai nhiệt đới gió mùa", "subtropical mountain": "đai cận nhiệt đới gió mùa trên núi", "temperate mountain": "đai ôn đới gió mùa trên núi"}
KINDS_VI = {"commune": "xã", "ward": "phường", "special zone": "đặc khu"}


# ---------------------------------------------------------------- reading and checking

class Problems(list):
    """Everything wrong with the edits, in plain words, with the place to fix it."""
    def add(self, level, file, line, who, column, text):
        self.append((level, file, line, who, column, text))

    def show(self):
        for level, file, line, who, column, text in sorted(self, key=lambda p: (p[0], p[1], p[2] or 0)):
            where = f"data/{file}" + (f", line {line}" if line else "") + (f", {who}" if who else "") + (f", {column}" if column else "")
            print(f"{level.upper()}: {where}: {text}")
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::{level} file=data/{file}" + (f",line={line}" if line else "") + f"::{' '.join(x for x in (who, column) if x)}: {text}")

    @property
    def errors(self):
        return sum(p[0] == "error" for p in self)


def read_csv(name, bad):
    """Rows as dicts with their line number. Copes with what Excel does to a CSV file."""
    raw = (DATA / name).read_bytes()
    try:
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeError:
        bad.add("error", name, None, "", "", "Vietnamese letters cannot be read. Save the file as “CSV UTF-8 (comma delimited)”")
        return [], []
    text = unicodedata.normalize("NFC", text)
    head = text.split("\n", 1)[0]
    reader = csv.reader(io.StringIO(text), delimiter=max(",;\t", key=head.count))
    columns = [c.strip() for c in next(reader)]
    rows = []
    for values in reader:
        values = [v.strip() for v in values]
        if any(values):
            if len(values) > len(columns) and any(values[len(columns):]):
                bad.add("error", name, reader.line_num, values[0], "", "has more values than there are columns. Put text that contains a comma in double quotes")
            rows.append({"_line": reader.line_num, **dict(zip(columns, values + [""] * len(columns)))})
    return columns, rows


def tidy(value, kind):
    """A value in its standard form, or a ValueError that says what is wrong."""
    if kind == "whole number":
        v = re.sub(r"[ \u00a0]|m$", "", value)
        v = re.sub(r"^(\d{1,3})[.,](\d{3})$", r"\1\2", v)              # 2,865 and 2.865 both mean 2865
        v = re.sub(r"[.,]0+$", "", v)
        if not re.fullmatch(r"-?\d+", v):
            raise ValueError(f"“{value}” is not a whole number")
        return str(int(v))
    if kind == "number":
        try:
            return f"{float(value.replace(',', '.')):.6f}".rstrip("0").rstrip(".")
        except ValueError:
            raise ValueError(f"“{value}” is not a number")
    if kind == "date":
        m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", value)
        d = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)        # Excel rewrites dates in the local style
        if d:
            a, b, y = map(int, d.groups())
            if a <= 12 and b <= 12 and a != b:
                raise ValueError(f"“{value}” could be two different days. Write it as year-month-day, such as 2026-12-25")
            m, parts = True, (y, b, a) if a > 12 else (y, a, b)
        elif m:
            parts = tuple(map(int, m.groups()))
        if not m:
            raise ValueError(f"“{value}” is not a date. Write it as year-month-day, such as 2026-12-25")
        try:
            day = datetime.date(*parts)
        except ValueError:
            raise ValueError(f"“{value}” is not a real date")
        if day > datetime.date.today() + datetime.timedelta(days=1):
            raise ValueError(f"“{value}” is in the future")
        return day.isoformat()
    if kind in ("link", "links"):
        links = [x.strip() for x in (value.split(";") if kind == "links" else [value])]
        for x in links:
            if not re.fullmatch(r"https?://[^\s/.]+\.[^\s]+", x):
                raise ValueError(f"“{x}” is not a web link. It must start with https://")
        return "; ".join(links)
    if kind == "yes/no":
        v = {"yes": "yes", "y": "yes", "có": "yes", "no": "no", "n": "no", "không": "no"}.get(value.lower())
        if not v:
            raise ValueError(f"“{value}” must be yes or no")
        return v
    if kind == "list":
        return "; ".join(x.strip() for x in value.split(";") if x.strip())
    if kind.startswith("choice: "):
        if value not in kind[8:].split(", "):
            raise ValueError(f"“{value}” is not one of: {kind[8:]}")
        return value
    if kind in ("text", "id"):
        if "\ufffd" in value or re.search(r"\w\?\w", value) and "http" not in value:
            raise ValueError("has “?” where a Vietnamese letter was. Save the file as “CSV UTF-8 (comma delimited)”")
        if re.search(r"[<>]", value):
            raise ValueError("must not contain < or >")
        return re.sub(r"\s+", " ", value)
    raise ValueError(f"unknown type {kind} in dictionary.csv")


def load(bad):
    """The four tables, checked against data/dictionary.csv."""
    rules = {}
    for r in read_csv("dictionary.csv", bad)[1]:
        rules.setdefault(r["file"], {})[r["column"]] = r
    out = {}
    for name, key in FILES.items():
        columns, rows = read_csv(name, bad)
        rule = rules[name]
        if not columns:
            out[name] = []
            continue
        for c in columns:
            if c not in rule:
                bad.add("error", name, 1, "", c, "is not a column of this file. See data/dictionary.csv")
        for c, r in rule.items():
            if r["filled_by"] == "you" and c not in columns:
                bad.add("error", name, 1, "", c, "column is missing")
        for row in rows:
            for c, r in rule.items():
                if r["filled_by"] != "you":
                    row.pop(c, None)
                    continue
                v = row.get(c) or ""
                if not v:
                    need = r["required"]
                    new = c in ("peak_id", "park_id")
                    if need == "yes" and not new and not (c == "show") or need.startswith("if ") and row.get(need[3:]):
                        bad.add("error", name, row["_line"], row.get(key, ""), c, "is empty" + (f". It is needed when {need[3:]} is filled in" if need.startswith("if ") else ""))
                    row[c] = "yes" if c == "show" else ""
                    continue
                try:
                    v = tidy(v, r["type"])
                    if r["min"] and float(v) < float(r["min"]) or r["max"] and float(v) > float(r["max"]):
                        raise ValueError(f"{v} is outside the range {r['min']} to {r['max']}" + (". Are latitude and longitude swapped?" if "tude" in c else ""))
                    row[c] = v
                except ValueError as e:
                    bad.add("error", name, row["_line"], row.get(key, ""), c, str(e))
        out[name] = rows
    return rules, out


def check_ids(tables, bad):
    """Permanent numbers: none missing, none doubled, new rows get the next one."""
    for name, key, letter in (("peaks.csv", "peak_id", "P"), ("national_parks.csv", "park_id", "N")):
        rows, seen = tables[name], {}
        for r in rows:
            i = r[key]
            if i and not re.fullmatch(letter + r"\d{3,}", i):
                bad.add("error", name, r["_line"], i, key, f"must look like {letter}044. Leave it empty for a new place")
            elif i in seen:
                bad.add("error", name, r["_line"], i, key, f"is used twice, also on line {seen[i]}")
            if i:
                seen[i] = r["_line"]
        old = OPEN / "csv" / name
        if old.exists():
            for r in csv.DictReader(io.StringIO(old.read_text("utf-8-sig"))):
                i = r.get(key, "")
                if i.startswith(letter) and i not in seen:
                    bad.add("error", name, None, i, key, f"was removed ({r.get('name') or 'unnamed'}). Put the row back, and write no under show to hide it")
        last = max([int(i[1:]) for i in seen if i[1:].isdigit()], default=0)
        for r in rows:
            if not r[key]:
                last += 1
                r[key] = f"{letter}{last:03d}"
                bad.add("notice", name, r["_line"], r[key], key, f"new number for {r['name'] or 'the new place'}")
        rows.sort(key=lambda r: int(r[key][1:]) if r[key][1:].isdigit() else 0)
    known = {r["peak_id"] for r in tables["peaks.csv"]} | {r["park_id"] for r in tables["national_parks.csv"]}
    seen = set()
    for r in tables["descriptions.csv"]:
        if r["place_id"] in seen:
            bad.add("error", "descriptions.csv", r["_line"], r["place_id"], "place_id", "has two rows. Keep one row per place")
        seen.add(r["place_id"])
    for name in ("descriptions.csv", "second_sources.csv"):
        for r in tables[name]:
            if r["place_id"] and r["place_id"] not in known:
                bad.add("error", name, r["_line"], r["place_id"], "place_id", "is not a peak or park in this dataset")


# ---------------------------------------------------------------- working things out from the grid

def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians(a)))


class Ground:
    """Elevation, province and commune of every 1 km cell, and province outlines."""
    def __init__(self):
        read = lambda f: rasterio.open(OPEN / "raster" / f).read()
        self.elev = read("elevation_30arcsec.tif")[0]
        self.prov, self.prov63 = read("province_id_30arcsec.tif")
        self.commune = read("commune_code_30arcsec.tif")[0]
        self.communes = {int(r["commune_code"]): r for r in csv.DictReader(io.StringIO((OPEN / "csv" / "communes.csv").read_text("utf-8-sig")))}
        shapes = lambda layer: list(shapely.from_wkb(pyogrio.raw.read(OPEN / "vietnam-elevation.gpkg", layer=layer, columns=["province_id"])[2]))
        self.shapes = {34: shapes("provinces_2025"), 63: shapes("provinces_pre2025")}
        self.names63 = [r["name_vi"] for r in csv.DictReader(io.StringIO((OPEN / "csv" / "provinces_pre2025.csv").read_text("utf-8-sig")))]
        self.parent = [next(q + 1 for q, f in enumerate(FORMER) if n in f) for n in self.names63]

    def cell(self, la, lo):
        return int((NORTH - la) * CPD + 1e-6), int((lo - WEST) * CPD + 1e-6)

    def near(self, la, lo, k):
        r, c = self.cell(la, lo)
        for i in range(max(0, r - k), min(self.prov.shape[0], r + k + 1)):
            for j in range(max(0, c - k), min(self.prov.shape[1], c + k + 1)):
                yield i, j

    def place(self, i, j):
        """Commune of a cell, or of the nearest cell that has one."""
        code = int(self.commune[i, j])
        if not code:
            box = [(math.hypot(a - i, b - j), a, b) for a in range(max(0, i - 4), i + 5) for b in range(max(0, j - 4), j + 5)
                   if a < self.commune.shape[0] and b < self.commune.shape[1] and self.commune[a, b]]
            if not box:
                return None
            code = int(self.commune[min(box)[1:]])
        return self.communes[code]

    def summit(self, la, lo):
        """Highest cell at or next to the summit."""
        return max((int(self.elev[i, j]) for i, j in self.near(la, lo, 1) if self.prov[i, j] or self.elev[i, j] > -900), default=0)

    def foothills(self, la, lo):
        """Where the mountain starts: the lowest ground in Vietnam within 10 km of the summit."""
        best = None
        for i, j in self.near(la, lo, 13):
            y, x = NORTH - (i + .5) / CPD, WEST + (j + .5) / CPD
            d = km(la, lo, y, x)
            if self.prov[i, j] and d <= 10 and (best is None or (self.elev[i, j], d) < best[:2]):
                best = (self.elev[i, j], d, y, x, i, j)
        if best is None:
            return None
        e, d, y, x, i, j = best
        way = math.degrees(math.atan2((x - lo) * math.cos(math.radians(la)), y - la)) % 360
        return {"height": max(0, int(e)), "y": round(y, 4), "x": round(x, 4), "km": round(d, 1), "way": WAYS[round(way / 45) % 8], "place": self.place(i, j)}

    def touching(self, adm, la, lo, tol):
        pt = shapely.Point(lo, la)
        return [i + 1 for i, g in enumerate(self.shapes[adm]) if g.distance(pt) <= tol]


def landform(height, climb):
    """Classes of the school geography books: a hill stands under 200 m above the land around it."""
    return "hill" if climb < 200 else "high mountain" if height > 2000 else "medium mountain" if height >= 1000 else "low mountain"


def belt(height, la):
    """Natural belts of the grade 12 geography book. The tropical belt ends at 600-700 m in the north
    and 900-1,000 m in the south, here taken as 650 and 950 m, with Bạch Mã (16.2 N) as the divide."""
    return "temperate mountain" if height >= 2600 else "subtropical mountain" if height >= (650 if la >= 16.2 else 950) else "tropical lowland"


def map_link(r, zoom):
    return f"https://opentopomap.org/#marker={zoom}/{r['latitude']}/{r['longitude']}"


def place_name(c):
    return f"{c['name_vi']} {c['type']}, {NAMES34[int(c['province_id']) - 1]}"


def work_out(tables, ground, bad):
    """Fill in the auto_ columns of peaks and parks, and check positions against the ground."""
    shown = [r for r in tables["peaks.csv"] if r["show"] == "yes"]
    for r in tables["peaks.csv"]:
        la, lo, pub = float(r["latitude"]), float(r["longitude"]), int(r["published_height_m"] or 0)
        say = lambda level, column, text: bad.add(level, "peaks.csv", r["_line"], r["peak_id"], column, text)
        i, j = ground.cell(la, lo)
        inside = 0 <= i < ground.prov.shape[0] and 0 <= j < ground.prov.shape[1]
        foot = ground.foothills(la, lo) if inside else None
        p34 = ground.touching(34, la, lo, .02 if r["name"] else .004)
        if foot is None or not p34:
            say("error", "latitude", f"{la}, {lo} is not in Vietnam")
            continue
        grid = ground.summit(la, lo)
        if pub and pub - grid > 500:
            say("error", "published_height_m", f"{pub} m is far above the ground at this position, which reads {grid} m. Check the position and the height")
        elif pub and grid - pub > 45:
            say("error", "published_height_m", f"{pub} m is below the average height of the ground there, {grid} m. Check the position, or leave the height empty")
        elif pub and pub - grid > 330:
            say("warning", "published_height_m", f"{pub} m is {pub - grid} m above the 1 km average there. That is unusual, so please check the position")
        for o in shown:
            if o is not r and o["peak_id"] < r["peak_id"] and r["show"] == "yes" and km(la, lo, float(o["latitude"]), float(o["longitude"])) < 1.5:
                say("warning", "latitude", f"is within 1.5 km of {o['peak_id']} {o['name'] or '(unnamed)'}. Is it the same mountain?")
        h = pub or grid
        if r["trail_start_m"] and int(r["trail_start_m"]) >= h:
            say("error", "trail_start_m", f"must be lower than the summit, {h} m")
        climb = h - foot["height"]
        top, p63 = ground.place(i, j), ground.touching(63, la, lo, .02 if r["name"] else .004)
        r.update(auto_height_m=h, auto_grid_height_m=grid, auto_foothill_m=foot["height"], auto_climb_m=climb, auto_foothill_place=place_name(foot["place"]),
                 auto_foothill_latitude=foot["y"], auto_foothill_longitude=foot["x"], auto_foothill_distance_km=foot["km"], auto_foothill_direction=foot["way"],
                 auto_summit_place=place_name(top) if top else "", auto_provinces_2025="; ".join(NAMES34[q - 1] for q in p34),
                 auto_provinces_pre2025="; ".join(ground.names63[q - 1] for q in p63),
                 auto_landform=landform(h, climb), auto_natural_belt=belt(h, la), auto_map_link=map_link(r, 14), _foot=foot, _top=top, _p63=p63)
    for r in tables["national_parks.csv"]:
        names = r["provinces_pre2025"].split("; ")
        wrong = [n for n in names if n not in ground.names63]
        if wrong:
            bad.add("error", "national_parks.csv", r["_line"], r["park_id"], "provinces_pre2025", f"“{wrong[0]}” is not one of the 63 former provinces. Spell it as in web/open-data/csv/provinces_pre2025.csv")
            continue
        ids = [ground.names63.index(n) + 1 for n in names]
        away = min(ground.shapes[63][i - 1].distance(shapely.Point(float(r["longitude"]), float(r["latitude"]))) for i in ids)
        if away > .03:
            bad.add("error", "national_parks.csv", r["_line"], r["park_id"], "latitude", f"is outside {r['provinces_pre2025']}. Check the position or the provinces")
        q34 = sorted({ground.parent[i - 1] for i in ids})
        r.update(auto_area_km2=int(r["area_ha"]) / 100, auto_provinces_2025="; ".join(NAMES34[q - 1] for q in q34), auto_map_link=map_link(r, 11), _p63=ids, _p34=q34)
    for name in ("peaks.csv", "national_parks.csv"):
        seen = {}
        for r in tables[name]:
            k = (r["name"], r.get("auto_provinces_2025"))
            if r["name"] and r["show"] == "yes" and k in seen:
                bad.add("warning", name, r["_line"], r[FILES[name]], "name", f"“{r['name']}” is also {seen[k]} in the same province")
            seen[k] = r[FILES[name]]


# ---------------------------------------------------------------- text for the voice

def metres(n):
    return f"{int(n):,}".replace(",", ".") + " mét"


def province_vi(q):
    n = NAMES34[q - 1]
    return "Thành phố Hồ Chí Minh" if n.startswith("Hồ Chí Minh") else ("thành phố " if CITIES34[q - 1] else "tỉnh ") + n


def commune_vi(c):
    return f"{KINDS_VI[c['type']]} {c['name_vi']}, {province_vi(int(c['province_id']))}"


def listed(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " và " + items[-1]


def voice_text(r, d):
    """What the voice says in Vietnamese: start, gain and summit, then terrain and vegetation."""
    if d.get("voice_text_vi"):
        return d["voice_text_vi"]
    name = re.sub(r"\s*\((.+?)\)", r" ở \1", r["name"]).replace("–", " ")
    if "park_id" in r:
        size = f"{round(int(r['area_ha']) / 100):,}".replace(",", ".")
        said = [f"Vườn quốc gia {name} được thành lập năm {r['year_founded']}, rộng khoảng {size} ki-lô-mét vuông, nằm ở {listed([province_vi(q) for q in r['_p34']])}."]
        return " ".join(said + [d[k] for k in ("terrain_vi", "vegetation_vi") if d.get(k)])
    foot, h, start = r["_foot"], r["auto_height_m"], "" if re.match("(Núi|Hòn|Đỉnh|Đồi) ", name) else "Đỉnh "
    about = "" if r["published_height_m"] else "khoảng "
    said = [f"{start}{name} cao {about}{metres(h)}, nằm ở {listed([province_vi(NAMES34.index(n) + 1) for n in r['auto_provinces_2025'].split('; ')])}.",
            f"Chân núi ở {commune_vi(foot['place'])}, " + (f"cao khoảng {metres(foot['height'])}." if foot["height"] > 5 else "gần như ngang mực nước biển."),
            f"Từ chân núi lên đỉnh, độ cao tăng khoảng {metres(r['auto_climb_m'])}."]
    if r["trail_start"]:
        said.append(f"Đường leo thông thường bắt đầu từ {r['trail_start']}, ở độ cao khoảng {metres(r['trail_start_m'])}.")
    said.append(d.get("terrain_vi") or f"Đây là {LANDFORMS[r['auto_landform']]}.")
    said.append(d.get("vegetation_vi") or f"Xét theo độ cao, đỉnh núi thuộc {BELTS[r['auto_natural_belt']]}.")
    return " ".join(said)


def text_key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def voice_table(tables):
    made = json.loads((AUDIO / "index.json").read_text("utf8")) if (AUDIO / "index.json").exists() else {}
    about = {d["place_id"]: d for d in tables["descriptions.csv"]}
    rows = []
    for name, key in (("peaks.csv", "peak_id"), ("national_parks.csv", "park_id")):
        for r in tables[name]:
            if not r["name"] or r["show"] != "yes":
                continue                                # an unnamed peak gets its text once it has a name
            text, a = voice_text(r, about.get(r[key], {})), made.get(r[key])
            state = "not recorded" if not a or not (AUDIO / f"{r[key]}.mp3").exists() else "ready" if a["text"] == text_key(text) else "out of date"
            rows.append({"place_id": r[key], "name": r["name"], "language": "vi", "text": text, "text_key": text_key(text), "status": state,
                         "audio_file": f"audio/{r[key]}.mp3" if state == "ready" else "", "seconds": a["seconds"] if state == "ready" else "", "voice": a["voice"] if state == "ready" else ""})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- writing

def write_text(path, text):
    """Write only when something changed, so git shows real changes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8-sig" if path.suffix == ".csv" else "utf8")
    if path.exists() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


def write_source_files(rules, tables):
    changed = []
    for name in FILES:
        columns = list(rules[name])
        buf = io.StringIO()
        w = csv.DictWriter(buf, columns, extrasaction="ignore", lineterminator="\n")
        w.writeheader(); w.writerows(tables[name])
        if write_text(DATA / name, buf.getvalue()):
            changed.append(f"data/{name}")
    guide = DATA / "README.md"
    if guide.exists():
        out = []
        for name in FILES:
            out += [f"### `{name}`", "", "| Column | Needed | Kind | Example | What to write |", "|---|---|---|---|---|"]
            for c, r in rules[name].items():
                if r["filled_by"] == "you":
                    need = r["required"].replace("if ", "if there is a ").replace("a published_height_m", "a height").replace("_", " ")
                    out.append(f"| `{c}` | {need} | {r['type']} | {r['example']} | {r['meaning']}<br>*{r['meaning_vi']}* |")
            auto = [(c, r) for c, r in rules[name].items() if r["filled_by"] != "you"]
            if auto:
                out += ["", "Filled in by the script. Anything typed here is replaced:", "", "| Column | Example | Meaning |", "|---|---|---|"]
                out += [f"| `{c}` | {r['example']} | {r['meaning']}<br>*{r['meaning_vi']}* |" for c, r in auto]
            out.append("")
        text = re.sub(r"(<!-- dictionary -->\n).*?(<!-- end -->)", lambda m: m[1] + "\n".join(out) + m[2], guide.read_text("utf8"), flags=re.S)
        if write_text(guide, text):
            changed.append("data/README.md")
    return changed


def write_web(tables, voices):
    about = {d["place_id"]: d for d in tables["descriptions.csv"]}
    sound = {v.place_id: v.seconds for v in voices.itertuples() if v.status == "ready"}
    code = {n: i + 1 for i, n in enumerate(NAMES34)}

    def extra(r, i, src):
        d = about.get(i, {})
        e = {"o": r["other_names"], "t": d.get("terrain") or d.get("terrain_vi"), "v": d.get("vegetation") or d.get("vegetation_vi"),
             "src": d.get("source_link", "").split("; ")[0], "by": "; ".join(dict.fromkeys(x for x in (r["contributor"], d.get("contributor")) if x)), "au": sound.get(i), "u": src}
        return {k: v for k, v in e.items() if v}
    peaks, parks, circles = [], [], []
    for r in tables["peaks.csv"]:
        if r["show"] != "yes":
            continue
        f = r["_foot"]
        peaks.append({"id": r["peak_id"], "n": r["name"], "h": r["auto_height_m"], "pub": bool(r["published_height_m"]), "g": r["auto_grid_height_m"], "r": r["auto_climb_m"],
                      "b": f["height"], "fx": f["x"], "fy": f["y"], "fd": f["km"], "fw": f["way"], "fc": f"{f['place']['name_vi']} {f['place']['type']}", "fp": int(f["place"]["province_id"]),
                      "x": float(r["longitude"]), "y": float(r["latitude"]), "p34": [code[n] for n in r["auto_provinces_2025"].split("; ")], "p63": r["_p63"],
                      "c": f"{r['_top']['name_vi']} {r['_top']['type']}" if r["_top"] else "", "lf": r["auto_landform"], "nb": r["auto_natural_belt"],
                      **({"trail": [r["trail_start"], int(r["trail_start_m"])]} if r["trail_start"] else {}), **extra(r, r["peak_id"], r["height_link"] or r["name_link"])})
    peaks.sort(key=lambda p: -p["h"])
    for r in tables["national_parks.csv"]:
        if r["show"] != "yes":
            continue
        ha, la, lo = int(r["area_ha"]), float(r["latitude"]), float(r["longitude"])
        parks.append({"id": r["park_id"], "n": r["name"], "year": int(r["year_founded"]), "ha": ha, "x": lo, "y": la, "p34": r["_p34"], "p63": r["_p63"], **extra(r, r["park_id"], r["source_link"])})
        rad = math.sqrt(ha / 100 / math.pi) / 111.2
        ring = [[round(lo + rad * math.cos(t) / math.cos(math.radians(la)), 4), round(la + rad * math.sin(t), 4)] for t in np.linspace(0, 2 * math.pi, 65)]
        circles.append({"type": "Feature", "properties": {"n": r["name"], "i": len(parks) - 1}, "geometry": {"type": "Polygon", "coordinates": [ring]}})
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    return [f for f, text in (("places.json", dump({"peaks": peaks, "parks": parks}).replace("},{", "},\n{")), ("parks.geojson", dump({"type": "FeatureCollection", "features": circles})))
            if write_text(WEB / f, text)]


def open_tables(tables, voices):
    """The same places as clean tables for the open dataset."""
    num = lambda v: int(v) if v != "" else pd.NA
    def place(r, key):
        return {key: r[key], "name": r["name"], "name_ascii": T.ascii_name(r["name"]), "other_names": r["other_names"]}
    peaks = pd.DataFrame([{
        **place(r, "peak_id"), "is_named": bool(r["name"]), "height_m": r["auto_height_m"], "height_source": "published" if r["published_height_m"] else "grid", "grid_height_m": r["auto_grid_height_m"],
        "foothill_m": r["auto_foothill_m"], "rise_m": r["auto_climb_m"], "landform": r["auto_landform"], "natural_belt": r["auto_natural_belt"], "longitude": float(r["longitude"]), "latitude": float(r["latitude"]),
        "summit_place": r["auto_summit_place"], "foothill_longitude": r["_foot"]["x"], "foothill_latitude": r["_foot"]["y"], "foothill_distance_km": r["_foot"]["km"], "foothill_direction": r["_foot"]["way"],
        "foothill_commune": f"{r['_foot']['place']['name_vi']} {r['_foot']['place']['type']}", "foothill_province": NAMES34[int(r["_foot"]["place"]["province_id"]) - 1],
        "provinces_2025": r["auto_provinces_2025"], "provinces_pre2025": r["auto_provinces_pre2025"], "trail_start": r["trail_start"], "trail_start_m": num(r["trail_start_m"]),
        "source_url": r["height_link"] or r["name_link"], "note": r["note"], "contributor": r["contributor"]} for r in tables["peaks.csv"] if r["show"] == "yes"]).astype({"trail_start_m": "Int64"})
    parks = pd.DataFrame([{
        **place(r, "park_id"), "year_founded": int(r["year_founded"]), "area_ha": int(r["area_ha"]), "area_km2": round(int(r["area_ha"]) / 100, 2), "longitude": float(r["longitude"]), "latitude": float(r["latitude"]),
        "provinces_2025": r["auto_provinces_2025"], "provinces_pre2025": r["provinces_pre2025"], "source_url": r["source_link"], "note": r["note"], "contributor": r["contributor"]}
        for r in tables["national_parks.csv"] if r["show"] == "yes"])
    names = {r[k]: r["name"] for f, k in (("peaks.csv", "peak_id"), ("national_parks.csv", "park_id")) for r in tables[f]}
    about = pd.DataFrame([{"place_id": d["place_id"], "name": names[d["place_id"]], **{k: d[k] for k in ("terrain", "vegetation", "terrain_vi", "vegetation_vi")}, "source_url": d["source_link"],
                           "checked_on": d["checked_on"], "contributor": d["contributor"]} for d in tables["descriptions.csv"]])
    script = voices.drop(columns=["text_key"]).copy()
    script["seconds"] = pd.to_numeric(script["seconds"], errors="coerce")
    return {"peaks": peaks, "national_parks": parks, "descriptions": about, "voice_texts": script}


def place_checks(tables):
    """Every published figure about a place, next to the second source in data/second_sources.csv."""
    others, rows, count = {}, [], {}
    for s in tables["second_sources.csv"]:
        others.setdefault((s["place_id"], s["fact"]), []).append(s)

    def add(topic, r, fact, used, other, unit, source, url, result, note="", day=""):
        i = r.get("peak_id") or r["park_id"]
        count[i] = count.get(i, 0) + 1
        d = used - other if other != "" else None
        rows.append((f"{i}-{count[i]}", topic, r["name"], fact, used, other, unit, d, None if not d and d != 0 or not other or unit == "year" else round(d / other * 100, 2), result, source, url, note, day or r["checked_on"]))
    for r in tables["peaks.csv"]:
        if not r["name"] or r["show"] != "yes":
            continue
        h, i = r["auto_height_m"], r["peak_id"]
        add("Peak height", r, "published height against the 1 km grid", h, r["auto_grid_height_m"], "m", *SOURCES["srtm30"][:2], "consistent" if r["published_height_m"] else "grid used", "A 1 km average always reads lower than the summit itself")
        for s in others.get((i, "trail_start_m"), []) if r["trail_start_m"] else []:
            v, v2 = int(r["trail_start_m"]), int(s["value"])
            add("Peak height", r, "height where the usual trail starts", v, v2, "m", s["source_name"], s["source_link"], "match" if v == v2 else "close" if abs(v - v2) <= 50 else "sources disagree", f"{r['trail_start']}. Height used is from {r['trail_link']}", s["checked_on"])
        found = others.get((i, "height_m"), [])
        for s in found:
            v = int(s["value"])
            add("Peak height", r, "height against a second source", h, v, "m", s["source_name"], s["source_link"], "match" if v == h else "close" if abs(v - h) <= 10 else "sources disagree", r["note"], s["checked_on"])
        if not found:
            add("Peak height", r, "height against a second source", h, "", "m", "", r["height_link"] or r["name_link"], "one source only", r["note"])
    for r in tables["national_parks.csv"]:
        if r["show"] != "yes":
            continue
        for fact, label, unit, limits in (("area_ha", "area", "ha", (.005, .05)), ("year_founded", "year founded", "year", (0, 0))):
            v, found = int(r[fact]), others.get((r["park_id"], fact), [])
            for s in found:
                w = int(s["value"]); d = abs(v / w - 1)
                add("National park", r, label, v, w, unit, s["source_name"], s["source_link"], "match" if d <= limits[0] else "close" if d <= limits[1] else "sources disagree", r["note"], s["checked_on"])
            if not found:
                add("National park", r, label, v, "", unit, "", r["source_link"], "one source only", r["note"])
    return pd.DataFrame(rows, columns=T.CHECK_COLUMNS)


def main(argv):
    bad = Problems()
    rules, tables = load(bad)
    if not bad.errors:
        check_ids(tables, bad)
    if not bad.errors:
        ground = Ground()
        work_out(tables, ground, bad)
    bad.show()
    if bad.errors:
        print(f"\n{bad.errors} to fix. Nothing was updated.")
        return 1
    unnamed = sum(not r["name"] for r in tables["peaks.csv"])
    voices = voice_table(tables)
    print(f"{len(tables['peaks.csv'])} peaks ({unnamed} without a name), {len(tables['national_parks.csv'])} parks, {len(tables['descriptions.csv'])} descriptions, "
          + ", ".join(f"{n} voice files {k}" for k, n in voices.status.value_counts().items()))
    if "--check" in argv:
        print("Everything is in order.")
        return 0
    changed = write_source_files(rules, tables)
    changed += [f"web/data/{f}" for f in write_web(tables, voices)]
    ready, places = T.read_all(OPEN), open_tables(tables, voices)
    ready.update(places)
    fixed = ready["fact_checks"]
    fixed = fixed[~fixed.topic.isin(["Peak height", "National park"])]
    checks = pd.concat([fixed.astype(object), place_checks(tables).astype(object)], ignore_index=True)
    for c, digits in (("difference", 4), ("difference_pct", 2)):
        checks[c] = pd.to_numeric(checks[c]).astype(float).round(digits)
    ready["fact_checks"] = checks
    changed += [f"web/open-data/{f}" for f in T.write_all(OPEN, ready, [*places, "fact_checks"])]
    n = checks.result.value_counts()
    write_text(WEB / "fact_check_summary.json", json.dumps({"total": len(checks), "checked_on": str(checks.checked_on.max()), **{k.replace(" ", "_"): int(v) for k, v in n.items()}}, indent=1))
    print("\n".join(["Updated:"] + [f"  {c}" for c in changed]) if changed else "Nothing changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
