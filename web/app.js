"use strict";
{
const $ = id => document.getElementById(id);
const nf = new Intl.NumberFormat("en-US");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- settings ---------- */

// Finer tiles used when zooming in past the bundled 1 km data (about 30 m, no key needed).
// Set to null to stay fully self-hosted. If the host can't be reached, the bundled data is used.
const DETAIL = {
  url: "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
  maxzoom: 12,
  credit: ["Terrain Tiles on AWS", "https://registry.opendata.aws/terrain-tiles/"]
};
// The open dataset lives beside this page in open-data/ and in the repository.
const REPO = "https://github.com/aihtn2708/vietnam-elevation-map/";
const FILES = [["All files and guide", "tree/main/web/open-data"], ["Name a peak or fix a fact", "blob/main/CONTRIBUTING.md"], ["Database (GeoPackage)", "raw/main/web/open-data/vietnam-elevation.gpkg"],
  ["34 provinces, CSV", "blob/main/web/open-data/csv/provinces_2025.csv"], ["63 provinces, CSV", "blob/main/web/open-data/csv/provinces_pre2025.csv"],
  ["Peaks, CSV", "blob/main/web/open-data/csv/peaks.csv"], ["National parks, CSV", "blob/main/web/open-data/csv/national_parks.csv"],
  ["Fact checks, CSV", "blob/main/web/open-data/csv/fact_checks.csv"]];
const LOCAL_MAX = 8;
const TOP = 3000;                                   // top of the slider, open-ended
const RAMP = [[0, "#0f6b52"], [10, "#1f8257"], [50, "#4f9a55"], [200, "#8bb05a"], [500, "#c4bd63"],
              [1000, "#e3b968"], [1500, "#efc694"], [2000, "#f6dfc6"], [3000, "#ffffff"]];
const BANDS = [[0, "#0f6b52"], [10, "#35905a"], [50, "#6aa757"], [200, "#a5b95c"], [500, "#d9bd61"],
               [1000, "#e9b273"], [1500, "#f3cda8"], [2000, "#ffffff"]];
const MUTED = "#2d5a66", SEA = "#0e3a47", ABROAD = "#1d4a57";
const PRESETS = [["All", 0, TOP], ["Lowlands, under 10 m", 0, 10], ["Hills, 200–500 m", 200, 500],
                 ["Highlands, 500–1,500 m", 500, 1500], ["High mountains, over 1,500 m", 1500, TOP]];
const LINES = [["Fansipan to the Red River Delta", [103.775, 22.303], [106.5, 20.3]],
               ["Laos border to Đà Nẵng", [107.2, 15.75], [108.22, 16.06]],
               ["Central Highlands to Nha Trang", [107.6, 12.75], [109.19, 12.24]],
               ["Across the Mekong Delta", [104.95, 10.6], [106.65, 9.85]]];
const PLACES = [["Hà Nội", 105.85, 21.03], ["Hồ Chí Minh City", 106.70, 10.776], ["Đà Nẵng", 108.21, 16.06, "left"],
  ["Hải Phòng", 106.68, 20.86, "minor"], ["Huế", 107.59, 16.46, "minor"], ["Vinh", 105.68, 18.68, "minor"],
  ["Nha Trang", 109.19, 12.24, "minor"], ["Đà Lạt", 108.44, 11.94, "minor left"], ["Cần Thơ", 105.78, 10.03, "minor left"],
  ["Buôn Ma Thuột", 108.04, 12.67, "minor left"], ["Điện Biên Phủ", 103.02, 21.39, "minor"]];
// Special zones: name, centre of the label, bounds, parent province in each version.
const ZONES = [
  { n: "Hoàng Sa", x: 111.95, y: 16.45, box: [[111.0, 15.6], [112.9, 17.25]], of: { 34: "Đà Nẵng", 63: "Đà Nẵng" } },
  { n: "Trường Sa", x: 113.9, y: 9.6, box: [[109.3, 7.0], [118.0, 11.7]], of: { 34: "Khánh Hòa", 63: "Khánh Hòa" } }];
// Provinces that became centrally run cities after the merger.
const CITIES = { "Đồng Nai": "30 April 2026", "Quảng Ninh": "1 September 2026", "Bắc Ninh": "20 September 2026" };
const HOME = [[102.1, 7.0], [117.9, 23.4]];
const HOMEPAD = { top: 84, bottom: 20, left: 12, right: 12 };
const NEAR = 7;                                     // zoom from which peaks and parks show without a selection

/* ---------- state ---------- */

const S = { lo: 0, hi: TOP, adm: 34, prov: 0, mode: "smooth", sort: "mean", peaks: true, parks: true };
let G, P, shapes, map, sets = {}, hist, area, info, line = [], dots = [], hoverDot, on3d = false;

/* ---------- colour ---------- */

const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
function smooth(e) {
  let i = RAMP.findIndex(s => s[0] > e);
  if (i < 0) return RAMP.at(-1)[1];
  if (i === 0) return RAMP[0][1];
  const [a, ca] = RAMP[i - 1], [b, cb] = RAMP[i], t = (e - a) / (b - a), A = rgb(ca), B = rgb(cb);
  return "#" + A.map((v, k) => Math.round(v + (B[k] - v) * t).toString(16).padStart(2, "0")).join("");
}
const band = e => BANDS.findLast(b => b[0] <= Math.max(0, e))[1];
const colour = e => S.mode === "smooth" ? smooth(e) : band(e);

/** MapLibre colour expression: elevations outside the chosen range turn flat and recede. */
function reliefExpression() {
  const E = 0.02, lo = S.lo <= 0 ? -500 : S.lo, hi = S.hi >= TOP ? 9000 : S.hi, st = [];
  if (lo > -500) st.push([-500, MUTED], [lo - E, MUTED]);
  st.push([lo, colour(lo)]);
  const table = S.mode === "smooth" ? RAMP : BANDS;
  for (const [e, c] of table) {
    if (e <= lo || e >= hi) continue;
    if (S.mode === "bands") st.push([e - E, colour(e - 1e-6)]);
    st.push([e, c]);
  }
  st.push([hi - E, colour(hi - E)]);
  if (hi < 9000) st.push([hi, MUTED], [9000, MUTED]);
  const out = [];
  let last = -Infinity;
  for (const [e, c] of st) if (e > last) { out.push(e, c); last = e; }
  return ["interpolate", ["linear"], ["elevation"], ...out];
}

/* ---------- analysis grid ---------- */

async function unpack(b64) {
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
}
async function loadGrid() {
  const g = await (await fetch("data/grid.json")).json();
  const [e, p, q] = await Promise.all([unpack(g.elev), unpack(g.prov), unpack(g.prov63)]);
  g.elev = new Int16Array(e); g.prov34 = new Uint8Array(p); g.prov63 = new Uint8Array(q); g.names34 = g.names;
  for (let r = 0; r < g.height; r++)
    for (let i = r * g.width + 1, end = (r + 1) * g.width; i < end; i++) g.elev[i] += g.elev[i - 1];
  return g;
}
/** hist[p][m] = km² of province p (0 = whole country) lying below m metres. */
function buildHistograms(adm) {
  const n = TOP + 2, grid = G["prov" + adm], size = G["names" + adm].length + 1;
  const hist = Array.from({ length: size }, () => new Float64Array(n));
  const info = Array.from({ length: size }, () => ({ sum: 0, max: -Infinity }));
  const rad = Math.PI / 180, k = 6371.0072 ** 2 * rad / G.cellsPerDegree;
  for (let r = 0, i = 0; r < G.height; r++) {
    const a = k * (Math.sin((G.north - r / G.cellsPerDegree) * rad) - Math.sin((G.north - (r + 1) / G.cellsPerDegree) * rad));
    for (let c = 0; c < G.width; c++, i++) {
      const p = grid[i];
      if (!p) continue;
      const e = G.elev[i], b = Math.min(TOP, Math.max(0, e)) + 1;
      for (const q of [0, p]) { hist[q][b] += a; info[q].sum += a * e; if (e > info[q].max) info[q].max = e; }
    }
  }
  for (const h of hist) for (let m = 1; m < n; m++) h[m] += h[m - 1];
  const area = hist.map(h => h[n - 1]);
  info.forEach((o, p) => { o.mean = o.sum / area[p]; });
  return { hist, area, info };
}
/** Point the page at the current (34) or former (63) provinces. */
function useSet(adm) {
  S.adm = adm; ({ hist, area, info } = sets[adm]);
  G.prov = G["prov" + adm]; G.names = G["names" + adm];
}
const provId = n => G.names.indexOf(n) + 1;
/** km² with lo <= elevation < hi; the top of the scale is open-ended. */
const km2 = (p, lo = S.lo, hi = S.hi) => (hi >= TOP ? area[p] : hist[p][hi]) - (lo <= 0 ? 0 : hist[p][lo]);

function cell(lng, lat) {
  const c = Math.floor((lng - G.west) * G.cellsPerDegree), r = Math.floor((G.north - lat) * G.cellsPerDegree);
  return c < 0 || r < 0 || c >= G.width || r >= G.height ? -1 : r * G.width + c;
}
function sample(lng, lat) {                          // bilinear, null where not covered
  const x = (lng - G.west) * G.cellsPerDegree - .5, y = (G.north - lat) * G.cellsPerDegree - .5;
  const c = Math.floor(x), r = Math.floor(y), fx = x - c, fy = y - r;
  if (c < 0 || r < 0 || c + 1 >= G.width || r + 1 >= G.height) return null;
  const i = r * G.width + c, v = [G.elev[i], G.elev[i + 1], G.elev[i + G.width], G.elev[i + G.width + 1]];
  if (v.includes(G.nodata)) return null;
  return (v[0] * (1 - fx) + v[1] * fx) * (1 - fy) + (v[2] * (1 - fx) + v[3] * fx) * fy;
}

/* ---------- panel ---------- */

const toS = e => Math.sqrt(Math.min(e, TOP) / TOP), toE = s => s * s * TOP;   // square-root scale
const snap = e => { const q = e < 50 ? 1 : e < 200 ? 5 : e < 1000 ? 10 : 50; return Math.round(e / q) * q; };
const svgEl = (tag, at, text) => {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in at) n.setAttribute(k, at[k]);
  if (text != null) n.textContent = text;
  return n;
};
const pct = v => v > 0 && v < .1 ? "under 0.1%" : v.toFixed(v < 10 ? 1 : 0) + "%";

const GUTTER = 44, BINS = 44;
let histHover = -1;
function drawHist() {
  const el = $("hist"), W = el.clientWidth, H = el.clientHeight;
  if (!W || !hist) return;
  const n = BINS, w = (W - GUTTER) / n, t = 10, X = i => GUTTER + i * w, bins = [];
  const below = e => { const h = hist[S.prov], k = Math.floor(e); return h[k] + (h[Math.min(TOP, k + 1)] - h[k]) * (e - k); };
  for (let i = 0; i < n; i++) {
    const a = Math.round(toE(i / n)), b = i === n - 1 ? TOP + 1 : Math.max(a + 1, Math.round(toE((i + 1) / n)));
    bins.push([a, b, (b > TOP ? area[S.prov] : hist[S.prov][b]) - hist[S.prov][a], (i === n - 1 ? area[S.prov] : below(toE((i + 1) / n))) - below(toE(i / n))]);
  }
  const max = Math.max(...bins.map(b => b[3])), step = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].find(s => max / s <= 4.2) || 50000;
  const top = Math.max(max, step), Y = v => H - 2 - v / top * (H - t - 2);
  el.replaceChildren();
  for (let v = step; v <= top; v += step) el.append(svgEl("text", { x: GUTTER - 9, y: Y(v) + 5, "text-anchor": "end" }, v >= 1000 ? v / 1000 + "K" : v));
  el.append(svgEl("text", { x: GUTTER - 9, y: H, "text-anchor": "end" }, "km²"));
  const pts = [[X(0), Y(bins[0][3])], ...bins.map((b, i) => [X(i + .5), Y(b[3])]), [X(n), Y(bins[n - 1][3])]];
  // Monotone curve: smooth, but never above or below the real values.
  const m = pts.map((p, i) => { const l = pts[i - 1], r = pts[i + 1]; if (!l || !r) return 0; const a = (p[1] - l[1]) / (p[0] - l[0]), b = (r[1] - p[1]) / (r[0] - p[0]); return a * b <= 0 ? 0 : 2 * a * b / (a + b); });
  let d = `M${pts[0]}`;
  for (let i = 1; i < pts.length; i++) { const [a, b] = [pts[i - 1], pts[i]], h = (b[0] - a[0]) / 3; d += `C${a[0] + h},${a[1] + m[i - 1] * h} ${b[0] - h},${b[1] - m[i] * h} ${b}`; }
  d += `L${X(n)},${H - 2}L${X(0)},${H - 2}Z`;
  const x0 = GUTTER + toS(S.lo) * (W - GUTTER), x1 = GUTTER + toS(S.hi) * (W - GUTTER);
  const clip = svgEl("clipPath", { id: "inrange" }); clip.append(svgEl("rect", { x: x0, y: 0, width: Math.max(1, x1 - x0), height: H }));
  el.append(clip, svgEl("path", { d, style: "fill:var(--sand)" }), svgEl("path", { d, style: "fill:var(--orange)", "clip-path": "url(#inrange)" }));
  el.append(svgEl("path", { d: `M${GUTTER - 1.5},0V${H - .5}H${W}`, style: "fill:none;stroke:#fff;stroke-width:3" }));
  const i = histHover;
  if (i >= 0 && i < n) {
    const [a, b, v, y] = bins[i];
    el.append(svgEl("line", { x1: X(i + .5), x2: X(i + .5), y1: 4, y2: H - 2, style: "stroke:#fff;stroke-width:2" }));
    el.append(svgEl("circle", { cx: X(i + .5), cy: Y(y), r: 5, style: "fill:#fff" }));
    $("hinfo").textContent = `${nf.format(a)}${b > TOP ? " m and up" : "–" + nf.format(b) + " m"}: ${nf.format(Math.round(v))} km²`;
  } else $("hinfo").textContent = "Land area at each elevation";
}

function drawRings() {
  const all = area[S.prov];
  $("rings").replaceChildren(...[["Under 50 m", 0, 50, "var(--sand)"], ["50–500 m", 50, 500, "var(--orange)"], ["Above 500 m", 500, TOP, "var(--clay2)"]].map(([t, lo, hi, c]) => {
    const v = km2(S.prov, lo, hi) / all * 100, box = document.createElement("div"), L = 2 * Math.PI * 40;
    const g = svgEl("svg", { viewBox: "0 0 108 108", role: "img", "aria-label": `${t}: ${pct(v)}` });
    g.append(svgEl("circle", { cx: 54, cy: 54, r: 40, style: "fill:none;stroke:var(--well);stroke-width:14" }));
    if (v >= .5) g.append(svgEl("circle", { cx: 54, cy: 54, r: 40, transform: "rotate(-90 54 54)", "stroke-dasharray": `${v / 100 * L} ${L}`, style: `fill:none;stroke:${c};stroke-width:14;stroke-linecap:${v > 97 ? "butt" : "round"}` }));
    g.append(svgEl("text", { x: 54, y: 60, "text-anchor": "middle", style: "font-size:18px;font-weight:600" }, v > 0 && v < .5 ? "<1%" : Math.round(v) + "%"));
    box.append(g, t);
    return box;
  }));
}

const here = list => S.prov ? list.filter(o => o["p" + S.adm].includes(S.prov)) : list;
const approx = p => (p.pub ? "" : "≈") + nf.format(p.h) + " m";
const where = () => S.prov ? G.names[S.prov - 1] : "Vietnam";
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
let climb = null;                                    // the peak whose climb is drawn on the map
function drawPlaces() {
  const all = here(P.peaks), list = S.prov ? all : all.slice(0, 12), top = list[0]?.h ?? 0;
  const max = [500, 1000, 1500, 2000, 2500, 3200].find(m => m >= top) ?? 3200, at = v => v / max * 100;
  $("peakhead").textContent = "Highest peaks in " + where();
  $("peaknote").textContent = list.length ? "Foothills are where a mountain starts to rise: the lowest ground in Vietnam within 10 km of its top. Pick a peak to see its climb on the map."
    : "No peaks here. This is flat delta land.";
  $("caps").hidden = $("peakkey").hidden = $("climb").hidden = !list.length;
  $("caps").replaceChildren(...list.map(p => {
    const b = el("button"), t = el("div", "tube"), lo = el("i", "k1"), hi = el("i", "k2");
    b.type = "button"; lo.style.height = `calc(${at(p.b)}% + 15px)`; hi.style.bottom = at(p.b) + "%"; hi.style.height = at(p.r) + "%";
    if (at(p.b) > 2) t.append(lo);
    t.append(hi); b.append(el("b", "", approx(p)), t, el("em", "", "+" + nf.format(p.r) + " m"), el("small", "", "from " + nf.format(p.b) + " m"), el("span", "", p.n || "Unnamed " + p.id));
    b.onclick = () => flyPeak(p); b.peak = p;
    return b;
  }));
  $("caps").scrollLeft = 0;
  if (list.length) showClimb(climb ?? list[0]);
  const parks = here(P.parks).toSorted((a, b) => b.ha - a.ha), some = S.prov ? parks : parks.slice(0, 5);
  $("parkhead").textContent = S.prov ? "National parks in " + where() : "Largest national parks";
  $("parknote").textContent = !S.prov ? `Vietnam has ${P.parks.length}. Choose a province to see its own.`
    : parks.length ? "" : "There is no national park in this province.";
  $("parknote").hidden = !$("parknote").textContent;
  $("parks").replaceChildren(...some.map(k => {
    const li = document.createElement("li"), b = document.createElement("button"), v = svgEl("svg", { "aria-hidden": "true" }), t = document.createElement("span"), y = document.createElement("small"), a = document.createElement("span");
    v.append(svgEl("use", { href: "#i-tree" })); b.type = "button"; t.textContent = k.n; y.textContent = "National park since " + k.year; t.append(y); a.textContent = nf.format(Math.round(k.ha / 100)) + " km²";
    b.append(v, t, a); b.onclick = () => flyPark(k); b.park = k; li.append(b);
    return li;
  }));
  $("parks").hidden = !some.length; showPark(null);
}

/** What the peak and park panels share: description, voice, position, and a way to correct it. */
const player = new Audio();
function details(o, isPeak) {
  const out = [], line = (label, text) => { const e = el("p"); e.append(el("strong", "", label + " "), text); out.push(e); };
  if (o.t) line("Terrain", o.t); else if (isPeak) line("Landform", o.lf[0].toUpperCase() + o.lf.slice(1) + ".");
  if (o.v) line("Vegetation", o.v); else if (isPeak) line("Natural belt", `${o.nb[0].toUpperCase() + o.nb.slice(1)}, going by the height of the summit.`);
  player.pause(); player.onplay = player.onpause = player.onerror = null;
  if (o.au) {
    const b = el("button", "listen"), idle = `Listen in Vietnamese, ${o.au} s`;
    b.type = "button"; b.textContent = idle; b.title = "Synthetic voice, VieNeu-TTS";
    b.onclick = () => {
      if (!player.paused) { player.pause(); return; }
      if (!player.src.endsWith(`audio/${o.id}.mp3`)) player.src = `audio/${o.id}.mp3`;
      player.onplay = () => { b.textContent = "Pause"; }; player.onpause = () => { b.textContent = idle; }; player.onerror = () => { b.textContent = "The recording could not be loaded"; };
      player.play().catch(() => {});
    };
    out.push(b);
  }
  const at = el("p", "small"), link = (text, href) => { const a = el("a", "", text); a.href = href; return a; }, q = new URLSearchParams({
    template: "suggest-a-change.yml", title: `${o.id} ${o.n || "unnamed peak"}: `, place: o.id,
    now: isPeak ? `${o.n || "no name"}, ${o.h} m, ${o.y}, ${o.x}` : `${o.n}, ${o.ha} ha, since ${o.year}, ${o.y}, ${o.x}` });
  at.append(`${o.id}, ${o.y}° N ${o.x}° E. `, link("Find it on OpenTopoMap", `https://opentopomap.org/#marker=${isPeak ? 14 : 11}/${o.y}/${o.x}`), " or ",
    link(o.n ? "suggest a change" : "suggest a name", REPO + "issues/new?" + q), ".");
  if (o.o) at.prepend(`Also called ${o.o}. `);
  if (o.by) at.append(` Thanks to ${o.by}.`);
  out.push(at);
  return out;
}
/** The three figures behind a tube: where the climb starts, how high it is, where it ends. */
function showClimb(p) {
  for (const b of $("caps").children) b.setAttribute("aria-pressed", b.peak === p);
  const step = (cls, value, name, text) => { const li = el("li", cls), d = el("div"); d.append(el("strong", "", name), text); li.append(el("b", "", value), d); return li; };
  const steps = el("ol"), side = el("button", "wide", "See the slope from the side");
  steps.append(step("k1", nf.format(p.b) + " m", "Foothills", `${p.fc}, ${G.names34[p.fp - 1]}, ${p.fd} km ${p.fw} of the top`),
    step("k2", "+" + nf.format(p.r) + " m", "Climb", ""),
    step("k3", approx(p), "Summit", (p.c ? p.c + ", " : "") + p["p" + S.adm].map(q => G.names[q - 1]).join(" and ")));
  side.type = "button"; side.onclick = () => sideView(p);
  const left = p.trail && Math.round((p.h - p.trail[1]) / 50) * 50;
  $("climb").replaceChildren(el("h3", "", p.n || "Unnamed peak " + p.id), steps,
    el("p", "", p.trail ? `The trailhead is higher than the foothills. The usual trail starts at ${p.trail[0]}, about ${nf.format(p.trail[1])} m, which leaves about ${nf.format(left)} m to climb.`
      : "Trails often start higher than the foothills, so a hike may climb less than this."), ...details(p, true), side);
}
function showPark(k) {
  const box = $("park");
  box.hidden = !k;
  if (k) box.replaceChildren(el("h3", "", k.n + " National Park"), el("p", "", `${nf.format(k.ha)} ha, a national park since ${k.year}, in ${k["p" + S.adm].map(q => G.names[q - 1]).join(", ")}.`), ...details(k, false));
  for (const b of $("parks").querySelectorAll("button")) b.setAttribute("aria-pressed", b.park === k);
}

function drawList() {
  const key = { mean: p => info[p].mean, max: p => info[p].max, km2: p => km2(p), share: p => km2(p) / area[p] * 100 }[S.sort];
  const show = { mean: v => nf.format(Math.round(v)) + " m", max: v => nf.format(v) + " m",
                 km2: v => nf.format(Math.round(v)) + " km²", share: v => v.toFixed(v < 10 ? 1 : 0) + "%" }[S.sort];
  const rows = G.names.map((n, i) => [i + 1, n, key(i + 1)]).sort((a, b) => b[2] - a[2]);
  const top = S.sort === "share" ? 100 : Math.max(1e-9, rows[0][2]);
  const focus = document.activeElement?.dataset?.p;
  $("list").replaceChildren(...rows.map(([p, n, v]) => {
    const li = document.createElement("li"), b = document.createElement("button"), a = document.createElement("span"), c = document.createElement("b"), i = document.createElement("i");
    b.type = "button"; b.dataset.p = p; b.setAttribute("aria-pressed", p === S.prov);
    a.textContent = n; c.textContent = show(v); i.style.setProperty("--w", Math.max(0, v / top * 100) + "%");
    const now = S.adm === 63 && G.names34[G.parent63[p - 1] - 1];
    if (now && now !== n && n !== "Thừa Thiên Huế") { const s = document.createElement("small"); s.textContent = ", now " + now; a.append(s); }
    b.append(a, c, i); li.append(b);
    return li;
  }));
  if (focus) $("list").querySelector(`[data-p="${focus}"]`)?.focus({ preventScroll: true });
}

/** One line on how the chosen province relates to the July 2025 merger. */
function lineage() {
  if (!S.prov) return S.adm === 34 ? "34 provinces and cities, in place since 1 July 2025" : "63 provinces and cities, as they were before 1 July 2025";
  const and = l => l.length > 1 ? l.slice(0, -1).join(", ") + " and " + l.at(-1) : l[0], n = G.names[S.prov - 1];
  const parts = q => G.names63.filter((_, i) => G.parent63[i] === q);
  const zone = ZONES.find(z => z.of[S.adm] === n), tail = zone ? ` Includes the ${zone.n} special zone.` : "";
  if (S.adm === 34) { const l = parts(S.prov); return (l.length > 1 ? `Formed in 2025 from ${and(l)}.` : "Not merged in 2025.") + (CITIES[n] ? ` A centrally run city since ${CITIES[n]}.` : "") + tail; }
  const q = G.parent63[S.prov - 1], l = parts(q).filter(x => x !== n);
  return (l.length ? `Merged in 2025 with ${and(l)} to form ${G.names34[q - 1]}.` : "Not merged in 2025.") + tail;
}
function fillPicker() {
  const opt = (v, t) => { const o = document.createElement("option"); o.value = v; o.textContent = t; return o; };
  const g = (label, items) => { const o = document.createElement("optgroup"); o.label = label; o.append(...items); return o; };
  const sorted = G.names.map((n, i) => [i + 1, n]).sort((a, b) => a[1].localeCompare(b[1], "vi"));
  $("pick").replaceChildren(opt(0, "All Vietnam"), g("Provinces and cities", sorted.map(([p, n]) => opt(p, n))),
    g("Special zones", ZONES.map((z, i) => opt("z" + i, `${z.n} (${z.of[S.adm]})`))));
}

let queued = 0, shown = "";
function refresh() { if (!queued) queued = requestAnimationFrame(() => { queued = 0; paint(); }); }
function paint() {
  const v = km2(S.prov), part = v / area[S.prov] * 100;
  $("scope").textContent = S.prov ? G.names[S.prov - 1] : "All Vietnam"; $("sub").textContent = lineage();
  $("km2").textContent = nf.format(Math.round(v));
  $("share").textContent = `${pct(part)} of ${S.prov ? "the area" : "the country"}`;
  $("a34").setAttribute("aria-pressed", S.adm === 34); $("a63").setAttribute("aria-pressed", S.adm === 63);
  if (!$("pick").value.startsWith("z") || !zoneOpen) $("pick").value = S.prov;
  $("lo").value = toS(S.lo) * 1000; $("hi").value = toS(S.hi) * 1000;
  $("lo").setAttribute("aria-valuetext", S.lo + " metres"); $("hi").setAttribute("aria-valuetext", S.hi + " metres");
  $("lo").style.zIndex = S.lo > 1500 ? 2 : 1; $("hi").style.zIndex = S.lo > 1500 ? 1 : 2;
  if (document.activeElement !== $("nlo")) $("nlo").value = S.lo;
  if (document.activeElement !== $("nhi")) $("nhi").value = S.hi;
  const stops = [];
  for (let i = 0; i <= 60; i++) {
    const e = toE(i / 60), c = e >= S.lo && (e <= S.hi) ? colour(e) : "var(--well)";
    stops.push(`${c} ${i / 60 * 100}%`);
  }
  $("ramp").style.background = `linear-gradient(90deg,${stops})`;
  for (const b of $("presets").children) b.setAttribute("aria-pressed", +b.dataset.lo === S.lo && +b.dataset.hi === S.hi);
  $("msmooth").setAttribute("aria-pressed", S.mode === "smooth"); $("mbands").setAttribute("aria-pressed", S.mode === "bands");
  $("sort").value = S.sort;
  drawHist(); drawList();
  if (shown !== S.adm + "/" + S.prov) { shown = S.adm + "/" + S.prov; climb = null; drawRings(); drawPlaces(); }
  $("tpeaks").setAttribute("aria-pressed", S.peaks); $("tparks").setAttribute("aria-pressed", S.parks);
  if (map?.getLayer("relief")) {
    map.setPaintProperty("relief", "color-relief-color", reliefExpression());
    const f = ["==", ["get", "id"], S.prov];
    map.setFilter("prov-sel", f);
    map.setFilter("prov-dim", S.prov ? ["!", f] : ["==", ["get", "id"], -1]);
    const mine = ["==", ["get", S.adm === 34 ? "id" : "id63"], S.prov], low = S.lo < 10;
    map.setPaintProperty("isl-fill", "fill-color", low ? "#2c9a6b" : MUTED);
    map.setPaintProperty("isl-line", "line-color", low ? "#8fe0b8" : "#5f8b95");
    for (const [l, k] of [["isl-fill", "fill-opacity"], ["isl-line", "line-opacity"]]) map.setPaintProperty(l, k, S.prov ? ["case", mine, 1, .35] : 1);
    placeMarkers();
  }
}
function setRange(lo, hi) {
  S.lo = Math.max(0, Math.min(lo, TOP - 10)); S.hi = Math.min(TOP, Math.max(hi, S.lo + 1)); refresh();
}
const slug = n => n.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().replace(/[^a-z]+/g, "-");
function bounds(p) {
  let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
  G.prov.forEach((v, i) => { if (v === p) { const c = i % G.width, r = (i / G.width) | 0; if (c < x0) x0 = c; if (c > x1) x1 = c; if (r < y0) y0 = r; if (r > y1) y1 = r; } });
  const d = G.cellsPerDegree;
  return [[G.west + x0 / d, G.north - (y1 + 1) / d], [G.west + (x1 + 1) / d, G.north - y0 / d]];
}
const PAD = { top: 92, bottom: 70, left: 40, right: 70 };
const narrow = () => innerWidth <= 900;
const time = () => still ? 0 : 1000;
let zoneOpen = false;
function setHash() {
  const h = S.prov ? "#" + (S.adm === 63 ? "old-" : "") + slug(G.names[S.prov - 1]) : location.pathname + location.search;
  try { history.replaceState(null, "", h); } catch {}
}
function select(p, fly = true) {
  S.prov = p === S.prov ? 0 : p; zoneOpen = false; refresh(); setHash();
  if (!fly || !map) return;
  map.fitBounds(S.prov ? bounds(S.prov) : HOME, { padding: PAD, duration: time(), pitch: map.getPitch(), bearing: map.getBearing() });
  if (narrow()) $("stage").scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" }); else $("controls").scrollTop = 0;
}
function openZone(z) {
  S.prov = provId(z.of[S.adm]); zoneOpen = true; refresh(); setHash();
  map?.fitBounds(z.box, { padding: PAD, duration: time() });
}
/** Swap between the 34 and 63 provinces, staying on the same place where possible. */
function setAdm(adm) {
  if (adm === S.adm) return;
  let to = 0;
  if (S.prov) {
    if (adm === 34) to = G.parent63[S.prov - 1];
    else { const n = G.names[S.prov - 1], kids = G.names63.map((_, i) => i).filter(i => G.parent63[i] === S.prov); to = (kids.find(i => G.names63[i] === n) ?? kids[0]) + 1; }
  }
  useSet(adm); fillPicker(); S.prov = 0; zoneOpen = false;
  map?.getSource("prov").setData(shapes[adm]);
  if (to) select(to); else { refresh(); setHash(); }
}

/* ---------- peaks and parks on the map ---------- */

const pins = [];                                     // every marker that stands on the ground
const marks = new Map();                             // place -> marker, created the first time it shows
function mark(o, isPeak) {
  let m = marks.get(o);
  if (m) return m;
  const el = document.createElement("div"), tx = document.createElement("div"), sub = document.createElement("span");
  el.className = "mk " + (isPeak ? "peak" : "park"); tx.className = "tx";
  let ic, off;
  const lines = (a, b) => {                          // one line on a computer, two on a phone
    if (a) { const i = document.createElement("i"), c = document.createElement("s"); i.textContent = a; c.textContent = ", "; sub.append(i, c); }
    const i = document.createElement("i"); i.textContent = b; sub.append(i);
  };
  if (isPeak) {
    const w = Math.round(16 + Math.min(1, o.r / 2500) * 24), h = Math.round(w * .9);       // bigger triangle, bigger rise
    ic = svgEl("svg", { width: w + 4, height: h + 4, viewBox: `-2 -2 ${w + 4} ${h + 4}`, class: "ic" });
    ic.append(svgEl("path", { d: `M0,${h}L${w * .5},0L${w},${h}Z`, style: "fill:#a14a33;stroke:#fff;stroke-width:2;stroke-linejoin:round" }),
      svgEl("path", { d: `M${w * .33},${h * .34}L${w * .5},0L${w * .67},${h * .34}L${w * .5},${h * .24}Z`, style: "fill:#fff" }));
    off = w / 2 + 5; tx.textContent = o.n || approx(o);
    lines(o.n ? approx(o) : "", nf.format(o.r) + " m climb");
  } else {
    ic = svgEl("svg", { viewBox: "0 0 24 24", class: "ic" }); ic.append(svgEl("use", { href: "#i-tree" }));
    off = 17; tx.textContent = o.n; lines("National park", nf.format(Math.round(o.ha / 100)) + " km²");
  }
  tx.append(sub); tx.style.left = off + "px"; el.append(ic, tx);
  el.addEventListener("click", e => { if (!$("profile").hidden) return; e.stopPropagation(); isPeak ? flyPeak(o) : flyPark(o); });
  m = new maplibregl.Marker({ element: el, anchor: "center" }).setLngLat([o.x, o.y]);
  pins.push(m); m.rank = isPeak ? o.h + (o.n ? 5000 : 0) : 4500 + o.ha / 1000; m.on = false; m.off = off;
  marks.set(o, m);
  return m;
}
function placeMarkers() {
  if (!map || !P) return;
  const near = map.getZoom() >= NEAR, open = S.prov || near;
  const peaks = !S.peaks ? [] : S.prov ? [...here(P.peaks)] : near ? P.peaks.filter(p => p.n) : P.peaks.slice(0, 1);
  if (climb && S.peaks && !peaks.includes(climb)) peaks.push(climb);
  drawClimb();
  const parks = S.parks && open ? here(P.parks) : [];
  const want = new Set([...peaks, ...parks]);
  for (const o of want) { const m = mark(o, "h" in o); if (!m.on) { m.addTo(map); m.on = true; } }
  for (const [o, m] of marks) if (m.on && !want.has(o)) { m.remove(); m.on = false; }
  const ids = parks.map(k => P.parks.indexOf(k));
  for (const l of ["park-fill", "park-case", "park-line"]) map.setFilter(l, ["in", ["get", "i"], ["literal", ids]]);
  declutter();
}
/** Foothills, summit and the straight line between them, for the peak that was picked. */
let foot = null, footOf = null, foot0 = -1;
function drawClimb() {
  const p = S.peaks ? climb : null;
  if (p === footOf) return;
  footOf = p; foot?.remove(); foot = null;
  map.getSource("climb").setData(p ? { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[p.fx, p.fy], [p.x, p.y]] } } : { type: "FeatureCollection", features: [] });
  if (!p) return;
  const e = el("div", "foot"), t = el("div", "tx", "Foothills"); t.append(el("span", "", nf.format(p.b) + " m")); e.append(el("div", "ic"), t);
  foot = new maplibregl.Marker({ element: e, anchor: "center" }).setLngLat([p.fx, p.fy]).addTo(map);
  if (foot0 >= 0) pins[foot0] = foot; else foot0 = pins.push(foot) - 1;
}
/** Hide labels that would overlap a more important one; the symbols always stay. */
function declutter() {
  const W = map.getContainer().clientWidth, H = map.getContainer().clientHeight, base = map.getContainer().getBoundingClientRect(), taken = [];
  const free = b => b.left > 3 && b.right < W - 3 && b.top > 3 && b.bottom < H - 3 && !taken.some(t => b.left < t.right + 3 && b.right > t.left - 3 && b.top < t.bottom + 1 && b.bottom > t.top - 1);
  const rect = el => { const b = el.getBoundingClientRect(); return { left: b.left - base.left, right: b.right - base.left, top: b.top - base.top, bottom: b.bottom - base.top }; };
  for (const el of document.querySelectorAll(".tools button, #map .maplibregl-ctrl-group button, #readout, #exagbox:not([hidden])")) taken.push(rect(el));
  const live = [...marks.values()].filter(m => m.on).sort((a, b) => (b === marks.get(climb)) - (a === marks.get(climb)) || b.rank - a.rank);
  if (foot) for (const n of foot.getElement().children) taken.push(rect(n));
  for (const m of live) taken.push(rect(m.getElement().querySelector(".ic")));
  for (const el of [...document.querySelectorAll(".lab.sea"), ...document.querySelectorAll(".lab:not(.sea)")]) { const b = rect(el), ok = free(b); el.classList.toggle("hush", !ok); if (ok) taken.push(b); }
  for (const m of live) {
    const el = m.getElement(), tx = el.querySelector(".tx"), own = rect(el.querySelector(".ic"));
    taken.splice(taken.findIndex(t => t.left === own.left && t.top === own.top), 1);
    let ok = false;
    for (const side of ["left", "right"]) {             // try the right of the symbol, then the left
      tx.style.left = tx.style.right = ""; tx.style[side] = m.off + "px"; tx.style.textAlign = side === "right" ? "right" : "";
      const b = rect(tx); if (free(b)) { ok = true; taken.push(b); break; }
    }
    el.classList.toggle("hush", !ok); taken.push(own);
  }
}
function flyTo(o, zoom, pitch) {
  if (narrow()) $("stage").scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  map.flyTo({ center: [o.x, o.y], zoom, pitch, bearing: pitch ? -20 : map.getBearing(), duration: still ? 0 : 1800 });
}
/** Look uphill: the foothills in front, the summit behind. */
function flyPeak(p) {
  S.peaks = true; climb = p; showClimb(p);
  if (!$("profile").hidden) profileMode(false);
  if (!on3d) set3d(true, 2, false);
  refresh();
  const up = Math.atan2((p.x - p.fx) * Math.cos(p.y * Math.PI / 180), p.y - p.fy) * 180 / Math.PI;
  if (narrow()) $("stage").scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  map.flyTo({ center: [(p.x + p.fx) / 2, (p.y + p.fy) / 2], zoom: Math.min(10.4, 13.6 - Math.log2(Math.max(p.fd, 1))), pitch: 58, bearing: up, offset: [0, narrow() ? 80 : 50], duration: still ? 0 : 1800 });
}
function sideView(p) {
  climb = p; S.peaks = true; showClimb(p); refresh();
  if (on3d) set3d(false, 0, false);
  const l = ["Foothills to " + (p.n || "the summit"), [p.fx, p.fy], [p.x, p.y]];
  profileMode(true, l);
  $("pinfo").textContent = `${p.fd} km in a straight line, not a trail. The 1 km grid rounds off the top, so ${p.pub ? `it reads lower than ${approx(p)}` : "the real one is higher"}.`;
  if (narrow()) $("stage").scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  showLine(l, 10.4);
}
function flyPark(k) { S.parks = true; showPark(k); refresh(); flyTo(k, Math.min(10, 12.6 - Math.log2(Math.sqrt(k.ha / 100))), map.getPitch()); }

/* ---------- profile ---------- */

let prof = null;
const dist = ([a, b], [c, d]) => new maplibregl.LngLat(a, b).distanceTo(new maplibregl.LngLat(c, d)) / 1000;
function setProfile(title, a, b) {
  line = [a, b];
  const N = 300, L = dist(a, b), pts = [];
  for (let i = 0; i <= N; i++) { const t = i / N, p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; pts.push([t * L, sample(...p), p]); }
  prof = { title, L, pts };
  const ok = pts.filter(p => p[1] !== null).map(p => p[1]);
  $("ptitle").textContent = title;
  $("pinfo").textContent = ok.length ? `${nf.format(Math.round(L))} km, from ${nf.format(Math.round(Math.min(...ok)))} to ${nf.format(Math.round(Math.max(...ok)))} m. Click two points on the map to draw your own.`
    : "That line is outside the area covered. Click two points in Vietnam.";
  dots.forEach(d => d.remove()); dots = line.map(p => pin(p));
  map.getSource("line").setData({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: line } });
  for (const c of $("ppresets").children) c.setAttribute("aria-pressed", c.textContent === title);
  drawProfile();
}
function pin(p, cls = "") {
  const el = document.createElement("div"); el.className = "dot " + cls; el.style.pointerEvents = "none";
  return new maplibregl.Marker({ element: el }).setLngLat(p).addTo(map);
}
function drawProfile(hx = -1) {
  const el = $("pchart"), W = el.clientWidth, H = el.clientHeight;
  if (!prof || !W) return;
  const l = 46, b = 22, t = 16, max = Math.max(10, ...prof.pts.map(p => p[1] ?? 0));
  const step = [5, 10, 20, 50, 100, 200, 500, 1000, 2000].find(s => max / s <= 3.2) || 2000, yMax = Math.max(max, step);
  const X = k => l + k / prof.L * (W - l - 8), Y = e => H - b - Math.max(0, e) / yMax * (H - b - t);
  el.replaceChildren();
  for (let e = 0; e <= yMax; e += step) {
    el.append(svgEl("line", { x1: l, x2: W - 8, y1: Y(e), y2: Y(e), style: "stroke:#ffffff40" }));
    el.append(svgEl("text", { x: l - 6, y: Y(e) + 4, "text-anchor": "end" }, nf.format(e)));
  }
  el.append(svgEl("text", { x: l - 6, y: H - 3, "text-anchor": "end" }, "m"));
  let run = [];
  const flush = () => {
    if (run.length > 1) {
      const d = run.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join("L");
      el.append(svgEl("path", { d: `M${d}L${X(run.at(-1)[0])},${Y(0)}L${X(run[0][0])},${Y(0)}Z`, style: "fill:var(--sand)" }));
      el.append(svgEl("path", { d: "M" + d, style: "fill:none;stroke:var(--orange);stroke-width:4;stroke-linejoin:round" }));
    }
    run = [];
  };
  for (const p of prof.pts) p[1] === null ? flush() : run.push(p);
  flush();
  const ks = [10, 20, 50, 100, 200, 500].find(s => prof.L / s <= 6) || 500;
  for (let k = 0; k <= prof.L; k += prof.L < 20 ? 5 : ks) if (X(k) < W - 30 || k === 0)
    el.append(svgEl("text", { x: X(k), y: H - 3, "text-anchor": k ? "middle" : "start" }, k ? k : "0 km"));
  if (hx >= 0) {
    const i = Math.round(Math.min(1, Math.max(0, (hx - l) / (W - l - 8))) * 300), p = prof.pts[i], x = X(p[0]);
    el.append(svgEl("line", { x1: x, x2: x, y1: t, y2: H - b, style: "stroke:#fff;stroke-width:2" }));
    if (p[1] !== null) el.append(svgEl("circle", { cx: x, cy: Y(p[1]), r: 6, style: "fill:var(--clay);stroke:#fff;stroke-width:2" }));
    el.append(svgEl("text", { x: x + (i > 150 ? -8 : 8), y: 12, class: "v", "text-anchor": i > 150 ? "end" : "start" },
      p[1] === null ? "Not covered" : `${nf.format(Math.round(p[1]))} m at ${nf.format(Math.round(p[0]))} km`));
    hoverDot ??= pin(p[2], "hover"); hoverDot.setLngLat(p[2]);
  } else { hoverDot?.remove(); hoverDot = null; }
}
let first = null;
function showLine([, a, b], maxZoom) {
  map.fitBounds(new maplibregl.LngLatBounds(a, a).extend(b), { padding: { top: 90, left: 50, right: 70, bottom: Math.min($("profile").offsetHeight + 30, $("stage").clientHeight * .6) }, duration: still ? 0 : 900, maxZoom, pitch: 0, bearing: 0 });
}
function profileMode(on, l) {
  document.body.classList.toggle("profiling", on);
  $("tprofile").setAttribute("aria-pressed", on); $("profile").hidden = !on; first = null;
  if (on) { setProfile(...(l ?? (prof && line.length ? [prof.title, ...line] : LINES[0]))); return; }
  dots.forEach(d => d.remove()); dots = []; hoverDot?.remove(); hoverDot = null;
  map.getSource("line").setData({ type: "FeatureCollection", features: [] });
}

/* ---------- map ---------- */

let useDetail = false;
const packs = {};
/** Bundled tiles come in a few files, each loaded the first time a zoom level needs it. */
function pack(name) {
  return packs[name] ??= fetch(`data/relief-${name}.json`).then(r => { if (!r.ok) throw new Error(name); return r.json(); })
    .catch(e => { delete packs[name]; throw e; });
}
async function demTile({ url }, ctl) {
  const [z, x, y] = url.slice(6).split("/").map(Number), key = `${z}/${x}/${y}`;
  if (z <= LOCAL_MAX) {
    const b64 = (await pack(z <= 6 ? "4-6" : z === 7 ? "7" : y < 116 ? "8n" : "8s"))[key] ?? (await pack("4-6")).flat;
    return { data: Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer };
  }
  const r = await fetch(DETAIL.url.replace("{z}", z).replace("{x}", x).replace("{y}", y), { signal: ctl.signal });
  if (!r.ok) throw new Error("tile " + key);
  // The AWS tiles include the sea floor; flatten anything below sea level.
  const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const cv = new OffscreenCanvas(256, 256), cx = cv.getContext("2d", { willReadFrequently: true });
  cx.drawImage(bmp, 0, 0);
  const im = cx.getImageData(0, 0, 256, 256), d = im.data;
  for (let i = 0; i < d.length; i += 4) if (d[i] < 128) { d[i] = 128; d[i + 1] = d[i + 2] = 0; }
  cx.putImageData(im, 0, 0);
  return { data: await (await cv.convertToBlob({ type: "image/png" })).arrayBuffer() };
}
async function probeDetail() {
  if (!DETAIL) return false;
  try {
    const u = DETAIL.url.replace("{z}", 9).replace("{x}", 403).replace("{y}", 224);
    return (await fetch(u, { signal: AbortSignal.timeout(2500) })).ok;
  } catch { return false; }
}
function makeMap(mask, islands, circles) {
  maplibregl.addProtocol("dem", demTile);
  const dem = () => ({ type: "raster-dem", tiles: ["dem://{z}/{x}/{y}"], encoding: "terrarium", tileSize: 256,
    minzoom: 4, maxzoom: useDetail ? DETAIL.maxzoom : LOCAL_MAX, bounds: [100, 7.5, 112, 26] });
  map = new maplibregl.Map({
    container: "map", bounds: HOME, fitBoundsOptions: { padding: HOMEPAD },
    minZoom: 3.4, maxZoom: useDetail ? 13 : 10.5, maxPitch: 75, maxBounds: [[86, -2], [134, 34]],
    attributionControl: false, dragRotate: true, cooperativeGestures: matchMedia("(max-width:900px)").matches,
    style: {
      version: 8,
      sources: {
        dem: dem(), dem3d: dem(),
        prov: { type: "geojson", data: shapes[S.adm], tolerance: .2 }, islands: { type: "geojson", data: islands, tolerance: .1 }, parks: { type: "geojson", data: circles }, mask: { type: "geojson", data: mask, tolerance: .2 },
        climb: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
        line: { type: "geojson", data: { type: "FeatureCollection", features: [] } }
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": SEA } },
        { id: "relief", type: "color-relief", source: "dem", paint: { "color-relief-color": reliefExpression() } },
        { id: "abroad", type: "fill", source: "mask", filter: ["==", ["get", "kind"], "land"], paint: { "fill-color": ABROAD, "fill-antialias": false } },
        { id: "shade", type: "hillshade", source: "dem", paint: { "hillshade-exaggeration": ["interpolate", ["linear"], ["zoom"], 5, .45, 9, .6],
            "hillshade-shadow-color": "#1a2416", "hillshade-highlight-color": "rgba(255,250,235,.18)", "hillshade-accent-color": "#1a2416" } },
        { id: "sea", type: "fill", source: "mask", filter: ["==", ["get", "kind"], "sea"], paint: { "fill-color": SEA } },
        { id: "isl-fill", type: "fill", source: "islands", paint: { "fill-color": "#2c9a6b" } },
        { id: "isl-line", type: "line", source: "islands", paint: { "line-color": "#8fe0b8", "line-width": 1.2 } },
        { id: "prov-dim", type: "fill", source: "prov", filter: ["==", ["get", "id"], -1], paint: { "fill-color": SEA, "fill-opacity": .62 } },
        { id: "prov-line", type: "line", source: "prov", paint: { "line-color": "#06222b", "line-opacity": .55, "line-width": ["interpolate", ["linear"], ["zoom"], 5, .5, 9, 1.4] } },
        { id: "prov-sel", type: "line", source: "prov", filter: ["==", ["get", "id"], 0], paint: { "line-color": "#fff", "line-width": 2.5 } },
        { id: "park-fill", type: "fill", source: "parks", filter: ["==", ["get", "i"], -1], paint: { "fill-color": "#0b4a36", "fill-opacity": .16 } },
        { id: "park-case", type: "line", source: "parks", filter: ["==", ["get", "i"], -1], paint: { "line-color": "#0b4a36", "line-width": 4, "line-opacity": .75 } },
        { id: "park-line", type: "line", source: "parks", filter: ["==", ["get", "i"], -1], paint: { "line-color": "#fff", "line-width": 2, "line-dasharray": [2, 1.6] } },
        { id: "climb-case", type: "line", source: "climb", layout: { "line-cap": "round" }, paint: { "line-color": "#12302e", "line-width": 8, "line-opacity": .8 } },
        { id: "climb", type: "line", source: "climb", layout: { "line-cap": "round" }, paint: { "line-color": "#e5a570", "line-width": 4.5 } },
        { id: "line-case", type: "line", source: "line", paint: { "line-color": "#fff", "line-width": 6 } },
        { id: "line", type: "line", source: "line", paint: { "line-color": "#e0432b", "line-width": 3 } }
      ]
    }
  });
  map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");
  map.addControl(new maplibregl.ScaleControl({ maxWidth: 90 }), "bottom-right");
  for (const [n, x, y, c = ""] of PLACES) {
    const el = document.createElement("div"); el.className = "lab " + c; el.textContent = n;
    const left = c.includes("left");
    pins.push(new maplibregl.Marker({ element: el, anchor: left ? "right" : "left", offset: [left ? 4 : -4, 0] }).setLngLat([x, y]).addTo(map));
  }
  for (const z of ZONES) {
    const el = document.createElement("div"); el.className = "lab sea"; el.append("Quần đảo " + z.n, document.createElement("br"), `(${z.of[34]})`);
    new maplibregl.Marker({ element: el, anchor: "center" }).setLngLat([z.x, z.y]).addTo(map);
  }
  const far = () => $("map").classList.toggle("far", map.getZoom() < 5.9);
  map.on("zoom", far); far();
  map.on("moveend", placeMarkers);
  map.on("idle", () => { if (on3d) { for (const m of pins) m.setLngLat(m.getLngLat()); declutter(); } });   // lift markers onto terrain that has just loaded
  map.on("mousemove", e => read(e.lngLat, e.point));
  map.on("click", e => {
    read(e.lngLat, e.point);
    if (!$("profile").hidden) {
      const p = [e.lngLat.lng, e.lngLat.lat];
      if (!first) { first = p; dots.forEach(d => d.remove()); dots = [pin(p)];
        map.getSource("line").setData({ type: "FeatureCollection", features: [] });
        $("ptitle").textContent = "Now click the end point"; $("pinfo").textContent = "The profile runs in a straight line between the two."; }
      else { const a = first; first = null; setProfile("Your line", a, p); }
      return;
    }
    const i = cell(e.lngLat.lng, e.lngLat.lat);
    const p = i >= 0 && G.prov[i] || zoneAt(e.point)?.[S.adm === 34 ? "id" : "id63"];
    if (p && p !== S.prov) select(p, i >= 0 && !!G.prov[i] && map.getZoom() < NEAR);
  });
  return new Promise((ok, no) => {
    const slow = setTimeout(() => no(new Error("The map took too long to start.")), 45000);
    map.once("load", () => { clearTimeout(slow); ok(); });
  });
}
const zoneAt = pt => map.queryRenderedFeatures([[pt.x - 4, pt.y - 4], [pt.x + 4, pt.y + 4]], { layers: ["isl-fill", "isl-line"] })[0]?.properties;
function read({ lng, lat }, pt) {
  const i = cell(lng, lat), p = i < 0 ? 0 : G.prov[i], el = $("readout"), at = `${lat.toFixed(3)}°N ${lng.toFixed(3)}°E`;
  const zone = !p && pt && map.getLayer("isl-fill") && zoneAt(pt);
  if (zone) { el.textContent = `${zone.zone} special zone: reefs and low islets, close to sea level`; return; }
  if (!p) { el.textContent = `Outside Vietnam’s land area, ${at}`; return; }
  const b = document.createElement("b"); b.textContent = nf.format(G.elev[i]) + " m";
  el.replaceChildren(b, ` ${G.names[p - 1]}, ${at}`);
}
function setExag(v) {
  $("exag").value = v; $("exagout").textContent = v + "×";
  if (on3d) map.setTerrain({ source: "dem3d", exaggeration: +v });
}
function set3d(on, height, move = true) {
  on3d = on; $("t3d").setAttribute("aria-pressed", on); $("exagbox").hidden = !on;
  if (on) setExag(height ?? (map.getZoom() < NEAR ? 4 : 2)); else map.setTerrain(null);
  if (move) map.easeTo({ pitch: on ? 58 : 0, bearing: on ? -18 : 0, duration: time() });
}

/* ---------- wiring ---------- */

function wire() {
  const chip = (t, d = {}) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; Object.assign(b.dataset, d); return b; };
  $("presets").append(...PRESETS.map(([t, lo, hi]) => chip(t, { lo, hi })));
  $("presets").onclick = e => { const b = e.target.closest("button"); if (b) setRange(+b.dataset.lo, +b.dataset.hi); };
  $("ppresets").append(...LINES.map(l => chip(l[0])));
  $("ppresets").onclick = e => {
    const l = LINES.find(l => l[0] === e.target.textContent);
    if (!l) return;
    first = null; setProfile(...l);
    showLine(l, 9);
  };
  for (const e of [0, 50, 200, 500, 1000, 2000, 3000]) {
    const s = document.createElement("span"); s.style.left = toS(e) * 100 + "%"; if (e === 2000) s.className = "opt"; s.textContent = e ? nf.format(e) : "0 m"; $("ticks").append(s);
  }
  $("lo").oninput = e => { const v = snap(toE(e.target.value / 1000)); setRange(Math.min(v, S.hi - 1), S.hi); };
  $("hi").oninput = e => { const v = snap(toE(e.target.value / 1000)); setRange(S.lo, Math.max(v, S.lo + 1)); };
  const typed = () => { const a = Math.round(+$("nlo").value || 0), b = Math.round(+$("nhi").value || TOP); if (b > a) setRange(a, b); };
  for (const id of ["nlo", "nhi"]) { $(id).onchange = typed; $(id).onblur = refresh; }
  $("msmooth").onclick = () => { S.mode = "smooth"; refresh(); };
  $("mbands").onclick = () => { S.mode = "bands"; refresh(); };
  $("sort").onchange = e => { S.sort = e.target.value; refresh(); };
  $("list").onclick = e => { const b = e.target.closest("button"); if (b) select(+b.dataset.p); };
  $("hist").onpointermove = e => { const b = $("hist").getBoundingClientRect(); histHover = Math.floor((e.clientX - b.left - GUTTER) / (b.width - GUTTER) * BINS); drawHist(); };
  $("hist").onpointerleave = () => { histHover = -1; drawHist(); };
  $("pchart").onpointermove = e => drawProfile(e.clientX - $("pchart").getBoundingClientRect().left);
  $("pchart").onpointerleave = () => drawProfile();
  $("t3d").onclick = () => set3d(!on3d);
  $("exag").oninput = e => setExag(e.target.value);
  $("a34").onclick = () => setAdm(34); $("a63").onclick = () => setAdm(63);
  $("pick").onchange = e => { const v = e.target.value; if (v[0] === "z") openZone(ZONES[v[1]]); else if (+v !== S.prov) select(+v || S.prov); };
  $("files").append(...FILES.map(([t, f]) => { const a = document.createElement("a"); a.textContent = t; a.href = REPO + f; return a; }));
  $("tpeaks").onclick = () => { S.peaks = !S.peaks; refresh(); };
  $("tparks").onclick = () => { S.parks = !S.parks; refresh(); };
  $("tprofile").onclick = () => profileMode($("profile").hidden);
  $("pclose").onclick = () => profileMode(false);
  $("treset").onclick = () => {
    if (on3d) set3d(false);
    if (!$("profile").hidden) profileMode(false);
    S.prov = 0; S.mode = "smooth"; S.peaks = S.parks = true; zoneOpen = false; climb = null; if (!shown.endsWith("/0")) shown = ""; else showClimb(P.peaks[0]); setRange(0, TOP); setHash();
    map.fitBounds(HOME, { padding: HOMEPAD, pitch: 0, bearing: 0, duration: still ? 0 : 900 });
  };
  const sizes = new ResizeObserver(() => { drawHist(); if (!$("profile").hidden) drawProfile(); });
  sizes.observe($("hist")); sizes.observe($("pchart"));
  const themes = new MutationObserver(refresh);
  themes.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  const fromHash = () => {
    const h = location.hash.slice(1), adm = h.startsWith("old-") ? 63 : 34, p = G["names" + adm].findIndex(n => slug(n) === h.replace(/^old-/, "")) + 1;
    if (!h || !p) return;
    if (adm !== S.adm) { S.prov = 0; setAdm(adm); }
    if (p !== S.prov) select(p);
  };
  addEventListener("hashchange", fromHash);
  return fromHash;
}

async function start(saved = {}) {
  for (const k of Object.keys(S)) if (typeof saved?.[k] === typeof S[k]) S[k] = saved[k];
  const json = async u => { const r = await fetch(u); if (!r.ok) throw new Error(`${u} (${r.status})`); return r.json(); };
  try {
    let now, before, mask, islands, circles;
    [G, P, now, before, mask, islands, circles, useDetail] = await Promise.all([loadGrid(), ...["places.json", "provinces.geojson", "provinces63.geojson", "mask.geojson", "islands.geojson", "parks.geojson"].map(f => json("data/" + f)), probeDetail(), pack("4-6")]);
    json("data/fact_check_summary.json").then(c => {
      const other = c.total - (c.match ?? 0) - (c.close ?? 0) - (c.consistent ?? 0);
      $("checks").textContent = `${c.total} facts were checked against a second source or method, last on ${new Date(c.checked_on + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}. ${c.total - other} agree; the other ${other} are listed with the reason or the conflicting figure.`;
    }).catch(() => {});
    const blank = P.peaks.filter(p => !p.n).length;
    if (blank) $("unnamed").textContent = `${blank} peaks still have no name here. If you know one, pick it in the peaks chart and choose “suggest a name”.`;
    shapes = { 34: now, 63: before };
    sets = { 34: buildHistograms(34), 63: buildHistograms(63) };
    useSet(S.adm === 63 ? 63 : 34); fillPicker();
    const fromHash = wire();
    paint();
    if (useDetail) {
      const a = document.createElement("a"); [a.textContent, a.href] = DETAIL.credit;
      $("credits").append(" Close-up terrain: ", a, ".");
    }
    await makeMap(mask, islands, circles);
    paint(); fromHash();
    $("loading").remove();
    globalThis.__map = map;
  } catch (e) {
    console.error(e);
    $("loading").textContent = /webgl/i.test(String(e?.message ?? e)) ? "This map needs WebGL, which this browser has turned off. The figures beside it still work."
      : "The map could not be loaded. Reload the page to try again.";
  }
}
globalThis.claude?.hot?.snapshot?.(() => ({ ...S }));
globalThis.claude?.hot?.ready ? globalThis.claude.hot.ready(start) : start(globalThis.claude?.hot?.data);
}
