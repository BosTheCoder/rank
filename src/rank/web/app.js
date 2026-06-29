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
  doExport();
}

function doExport() {
  api.export().then((r) => toast(`Wrote ${r.path}`));
}

function keys(e) {
  if (!STATE) return;
  if (STATE.mode === "swipe" && idx < STATE.items.length) {
    const b = STATE.meta.buckets;
    // digit keys 1..N select bucket by index
    const n = Number(e.key);
    if (n >= 1 && n <= b.length) { choose(STATE.items[idx].id, b[n - 1]); return; }
    const map = { ArrowLeft: b[0], j: b[0], ArrowRight: b[b.length - 1], l: b[b.length - 1] };
    if (b.length === 3) { map.ArrowDown = b[1]; map.k = b[1]; }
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
