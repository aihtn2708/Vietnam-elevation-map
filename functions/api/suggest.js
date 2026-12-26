// Turns the form on the map into an issue in the repository, so that visitors need no GitHub account.
// Cloudflare Pages runs this file at /api/suggest. It stays off until the project has the secret
// GITHUB_TOKEN (see "Suggestions from the map" in docs/GUIDE.md). While it is off, the form opens GitHub instead.
//
// It keeps nothing about the sender: no address, no cookie, no ID.
const REPO = "aihtn2708/vietnam-elevation-map", LABELS = ["data", "from the map"];
const PLACE = /^(new|[PN]\d{3,4})$/, A_DAY = 40;
const WHAT = { name: "Name / Tên", height: "Height / Độ cao", position: "Position / Vị trí", trail: "Start of the trail / Điểm bắt đầu leo", nature: "Terrain or vegetation / Địa hình, thực vật", other: "Something else / Khác" };

const answer = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const github = (env, path, options = {}) => fetch(`https://api.github.com/repos/${REPO}/${path}`, {
  ...options, headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "vietnam-elevation-map" } });

/** Plain text of limited length, without control or invisible characters. */
const plain = (v, most) => (typeof v === "string" ? v : "").normalize("NFC").replace(/[^\P{C}\n]/gu, " ").trim().slice(0, most);
/** In a code block, so that nothing in it can mention people, link elsewhere or show pictures. */
const quoted = text => "```text\n" + text.replace(/`/g, "'") + "\n```";
const oneLine = text => text.replace(/\s+/g, " ").replace(/[`@#<>[\]()!*_|\\]/g, " ").replace(/ +/g, " ").trim();

export const onRequestGet = ({ env }) => answer(200, { open: Boolean(env.GITHUB_TOKEN) });

export async function onRequestPost({ request, env }) {
  if (!env.GITHUB_TOKEN) return answer(503, { error: "off" });
  if (request.headers.get("Origin") !== new URL(request.url).origin) return answer(403, { error: "origin" });
  const raw = await request.text();
  if (raw.length > 8000) return answer(413, { error: "long" });
  let form;
  try { form = JSON.parse(raw) ?? {}; } catch { return answer(400, { error: "form" }); }
  if (form.website) return answer(200, { number: 0 });                       // a field people cannot see: only robots fill it in
  const place = plain(form.place, 5), now = plain(form.now, 200), text = plain(form.text, 1500), source = plain(form.source, 800), thanks = plain(form.thanks, 60);
  if (!PLACE.test(place) || !Object.hasOwn(WHAT, form.what) || text.length < 2 || source.length < 3) return answer(400, { error: "form" });

  const since = new Date(Date.now() - 864e5).toISOString();
  const recent = await github(env, `issues?state=all&labels=${encodeURIComponent(LABELS[1])}&since=${since}&per_page=100`);
  if (!recent.ok) return answer(502, { error: "github" });
  if ((await recent.json()).filter(i => i.created_at > since).length >= A_DAY) return answer(429, { error: "busy" });

  const body = ["Sent from the form on the map.", "### Place number", place, ...now ? ["### What the map says now", quoted(now)] : [], "### What to change", WHAT[form.what],
    "### What it should say", quoted(text), "### Source", quoted(source), "### Name to thank on the public map", thanks ? quoted(thanks) : "Nobody"].join("\n\n");
  const made = await github(env, "issues", { method: "POST", body: JSON.stringify({ title: `${place}: ${oneLine(text).slice(0, 70) || WHAT[form.what]}`, body, labels: LABELS }) });
  if (!made.ok) return answer(502, { error: "github" });
  const { number, html_url: url } = await made.json();
  return answer(201, { number, url });
}
