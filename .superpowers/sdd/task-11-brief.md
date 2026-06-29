### Task 11: Frontend (vanilla HTML/JS/CSS)

**Files:**
- Create: `src/rank/web/index.html`
- Create: `src/rank/web/style.css`
- Create: `src/rank/web/app.js`
- Test: `tests/test_frontend_smoke.py`

**Interfaces:**
- Consumes: the server API (`/api/state`, `/api/rate`, `/api/pair`, `/api/export`, `/img/{id}`).
- Produces: a single-page app that renders the four mode views. No build step; plain ES modules / global script.

**Behaviour spec (implement all four modes):**
- On load, `GET /api/state`; read `mode`, `meta`, `items`.
- **swipe:** show one item's image (`/img/{id}`) + caption + progress `i/N`. Buttons + keys for each bucket in `meta.buckets` (`no`←/j, `maybe`↓/k, `yes`→/l). On choice `POST /api/rate {id,field:"bucket",value}` then advance. At end show "Done — Export" button.
- **score:** one item at a time; buttons `1..meta.scale_max` (keys `1..N`); a text input for a note (`POST field:"note"` on blur). On score `POST field:"score"` then advance.
- **pairwise:** `GET /api/pair`; if `{done}` show Done; else show two images side by side; click/key `←`=a wins, `→`=b wins, `=`/space=draw → `POST /api/pair {a,b,winner}` → fetch next pair.
- **listwise:** render all items as draggable thumbnails into tier rows from `meta.tiers` (+ an "unranked" row). On drop, compute the item's tier + its index within the tier and `POST /api/rate field:"tier"` and `POST field:"rank"`. Use the HTML5 drag-and-drop API.
- A persistent "Export report" button in the header → `POST /api/export`, then toast the returned path.

- [ ] **Step 1: Write `src/rank/web/index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>rank</title>
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body>
  <header>
    <span id="title">rank</span>
    <span id="progress"></span>
    <button id="export">Export report</button>
  </header>
  <main id="app">Loading…</main>
  <div id="toast" hidden></div>
  <script src="/static/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write `src/rank/web/style.css`**

```css
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; background: #14151a; color: #eee; }
header { display: flex; align-items: center; gap: 1rem; padding: .6rem 1rem; background: #1d1f27; position: sticky; top: 0; }
#title { font-weight: 700; }
#progress { color: #9aa; font-size: .9rem; }
header button { margin-left: auto; }
button { background: #2b2f3a; color: #eee; border: 1px solid #3a3f4d; border-radius: 8px; padding: .5rem .9rem; cursor: pointer; font-size: 1rem; }
button:hover { background: #353a47; }
main { padding: 1rem; max-width: 1100px; margin: 0 auto; }
img.shot { max-height: 70vh; max-width: 100%; border-radius: 12px; display: block; margin: 0 auto; }
.caption { text-align: center; color: #cdd; margin: .6rem 0; }
.controls { display: flex; gap: .5rem; justify-content: center; flex-wrap: wrap; margin-top: .8rem; }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.pair figure { margin: 0; cursor: pointer; border: 2px solid transparent; border-radius: 12px; padding: .4rem; }
.pair figure:hover { border-color: #5b8; }
.tier-row { display: flex; align-items: center; gap: .5rem; border: 1px solid #333; border-radius: 10px; margin: .4rem 0; padding: .4rem; min-height: 88px; }
.tier-label { width: 2.5rem; text-align: center; font-weight: 700; font-size: 1.2rem; }
.tier-items { display: flex; gap: .4rem; flex-wrap: wrap; flex: 1; min-height: 72px; }
.thumb { height: 72px; border-radius: 6px; cursor: grab; }
#toast { position: fixed; bottom: 1rem; left: 50%; transform: translateX(-50%); background: #2b6; color: #022; padding: .5rem 1rem; border-radius: 8px; }
```

- [ ] **Step 3: Write `src/rank/web/app.js`**

```javascript
const api = {
  state: () => fetch("/api/state").then((r) => r.json()),
  rate: (id, field, value) =>
    fetch("/api/rate", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ id, field, value }),
    }),
  pair: () => fetch("/api/pair").then((r) => r.json()),
  postPair: (a, b, winner) =>
    fetch("/api/pair", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ a, b, winner }),
    }),
  export: () => fetch("/api/export", { method: "POST" }).then((r) => r.json()),
};

const el = (id) => document.getElementById(id);
const app = () => el("app");

function toast(msg) {
  const t = el("toast");
  t.textContent = msg;
  t.hidden = false;
  setTimeout(() => (t.hidden = true), 3000);
}

let STATE = null;
let idx = 0;

function progress(i, n) {
  el("progress").textContent = `${i}/${n}`;
}

function imgTag(id) {
  return `<img class="shot" src="/img/${encodeURIComponent(id)}" alt="${id}" />`;
}

// ---- swipe ----
function renderSwipe() {
  const items = STATE.items;
  if (idx >= items.length) return done();
  const it = items[idx];
  progress(idx + 1, items.length);
  const buckets = STATE.meta.buckets;
  app().innerHTML =
    imgTag(it.id) +
    `<div class="caption">${it.caption || it.id}</div>` +
    `<div class="controls">` +
    buckets.map((b) => `<button data-b="${b}">${b}</button>`).join("") +
    `</div>`;
  app()
    .querySelectorAll("button[data-b]")
    .forEach((btn) =>
      btn.addEventListener("click", () => choose(it.id, btn.dataset.b))
    );
}
function choose(id, bucket) {
  api.rate(id, "bucket", bucket).then(() => {
    idx++;
    renderSwipe();
  });
}

// ---- score ----
function renderScore() {
  const items = STATE.items;
  if (idx >= items.length) return done();
  const it = items[idx];
  progress(idx + 1, items.length);
  const max = STATE.meta.scale_max;
  let buttons = "";
  for (let i = 1; i <= max; i++) buttons += `<button data-s="${i}">${i}</button>`;
  app().innerHTML =
    imgTag(it.id) +
    `<div class="caption">${it.caption || it.id}</div>` +
    `<div class="controls">${buttons}</div>` +
    `<div class="controls"><input id="note" placeholder="note…" value="${it.note || ""}" /></div>`;
  app()
    .querySelectorAll("button[data-s]")
    .forEach((btn) =>
      btn.addEventListener("click", () => scoreIt(it.id, Number(btn.dataset.s)))
    );
  el("note").addEventListener("blur", (e) =>
    api.rate(it.id, "note", e.target.value)
  );
}
function scoreIt(id, s) {
  api.rate(id, "score", s).then(() => {
    idx++;
    renderScore();
  });
}

// ---- pairwise ----
function renderPair() {
  api.pair().then((p) => {
    if (p.done) return done();
    app().innerHTML =
      `<div class="pair">` +
      `<figure data-side="a"><img class="shot" src="/img/${encodeURIComponent(p.a.id)}"/><figcaption class="caption">${p.a.caption || p.a.id}</figcaption></figure>` +
      `<figure data-side="b"><img class="shot" src="/img/${encodeURIComponent(p.b.id)}"/><figcaption class="caption">${p.b.caption || p.b.id}</figcaption></figure>` +
      `</div><div class="controls"><button data-w="=">draw (=)</button></div>`;
    const pick = (winner) =>
      api.postPair(p.a.id, p.b.id, winner).then(renderPair);
    app().querySelector('[data-side="a"]').addEventListener("click", () => pick("a"));
    app().querySelector('[data-side="b"]').addEventListener("click", () => pick("b"));
    app().querySelector('[data-w="="]').addEventListener("click", () => pick("="));
    window._pairPick = pick;
  });
}

// ---- listwise ----
function renderList() {
  const tiers = STATE.meta.tiers.concat(["—"]); // last = unranked
  const byTier = {};
  tiers.forEach((t) => (byTier[t] = []));
  STATE.items.forEach((it) => {
    const t = it.tier && tiers.includes(it.tier) ? it.tier : "—";
    byTier[t].push(it);
  });
  app().innerHTML = tiers
    .map(
      (t) =>
        `<div class="tier-row" data-tier="${t}"><div class="tier-label">${t}</div><div class="tier-items">` +
        byTier[t]
          .sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9))
          .map(
            (it) =>
              `<img class="thumb" draggable="true" data-id="${it.id}" src="/img/${encodeURIComponent(it.id)}" title="${it.caption || it.id}"/>`
          )
          .join("") +
        `</div></div>`
    )
    .join("");
  let dragId = null;
  app().querySelectorAll(".thumb").forEach((img) => {
    img.addEventListener("dragstart", () => (dragId = img.dataset.id));
  });
  app().querySelectorAll(".tier-items").forEach((zone) => {
    zone.addEventListener("dragover", (e) => e.preventDefault());
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      const tier = zone.closest(".tier-row").dataset.tier;
      const moved = app().querySelector(`.thumb[data-id="${dragId}"]`);
      zone.appendChild(moved);
      // persist tier + rank for everything in this zone
      const ids = [...zone.querySelectorAll(".thumb")].map((t) => t.dataset.id);
      const realTier = tier === "—" ? null : tier;
      ids.forEach((id, i) => {
        api.rate(id, "tier", realTier);
        api.rate(id, "rank", i + 1);
      });
    });
  });
}

function done() {
  app().innerHTML = `<div class="caption">Done. <button id="exp2">Export report</button></div>`;
  el("exp2").addEventListener("click", doExport);
}

function doExport() {
  api.export().then((r) => toast(`Wrote ${r.path}`));
}

function keys(e) {
  if (!STATE) return;
  if (STATE.mode === "swipe" && idx < STATE.items.length) {
    const b = STATE.meta.buckets;
    const map = { ArrowLeft: b[0], j: b[0], ArrowDown: b[1], k: b[1], ArrowRight: b[2], l: b[2] };
    if (map[e.key]) choose(STATE.items[idx].id, map[e.key]);
  } else if (STATE.mode === "score" && idx < STATE.items.length) {
    const n = Number(e.key);
    if (n >= 1 && n <= STATE.meta.scale_max) scoreIt(STATE.items[idx].id, n);
  } else if (STATE.mode === "pairwise" && window._pairPick) {
    if (e.key === "ArrowLeft") window._pairPick("a");
    else if (e.key === "ArrowRight") window._pairPick("b");
    else if (e.key === "=" || e.key === " ") window._pairPick("=");
  }
}

async function boot() {
  STATE = await api.state();
  el("title").textContent = `rank · ${STATE.mode}`;
  el("export").addEventListener("click", doExport);
  document.addEventListener("keydown", keys);
  ({ swipe: renderSwipe, score: renderScore, pairwise: renderPair, listwise: renderList }[
    STATE.mode
  ] || renderSwipe)();
}

boot();
```

- [ ] **Step 4: Write the smoke test** — `tests/test_frontend_smoke.py`

```python
from pathlib import Path

from fastapi.testclient import TestClient

from rank.store import Store, DEFAULTS
from rank.server import create_app


def _clock():
    return "2026-06-29T00:00:00Z"


def test_index_and_assets_served(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png"], {})
    client = TestClient(create_app(store, tmp_path, "swipe", ["a.png"]))

    assert client.get("/").status_code == 200
    assert "rank" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_end_to_end_rate_persists(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png"], {})
    client = TestClient(create_app(store, tmp_path, "swipe", ["a.png"]))
    client.post("/api/rate", json={"id": "a.png", "field": "bucket", "value": "yes"})
    reloaded = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert reloaded.data["items"]["a.png"]["bucket"] == "yes"
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_frontend_smoke.py -v`
Expected: PASS (2 tests).

- [ ] **Step 6: Run the full suite**

Run: `uv run pytest -q`
Expected: PASS (all).

- [ ] **Step 7: Commit**

```bash
git add -A && git commit -m "feat: vanilla web frontend for all four modes + smoke tests

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

