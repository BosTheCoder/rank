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
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );

const TIER_COLORS = ["#ffd166", "#06d6a0", "#4cc9f0", "#b8c0ff", "#ff6b6b", "#f4a261", "#a78bfa"];

function toast(msg) {
  const t = el("toast");
  t.textContent = msg;
  t.hidden = false;
  setTimeout(() => (t.hidden = true), 3000);
}

let STATE = null;
let idx = 0;
let focusIdx = 0; // listwise keyboard focus

function progress(i, n) {
  el("progress").textContent = `${i} / ${n}`;
}

function imgTag(id) {
  return `<img class="shot" src="/img/${encodeURIComponent(id)}" alt="${esc(id)}" />`;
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
    `<div class="caption">${esc(it.caption || it.id)}</div>` +
    `<div class="controls">` +
    buckets
      .map((b, i) => `<button data-b="${esc(b)}"><kbd>${i + 1}</kbd> ${esc(b)}</button>`)
      .join("") +
    `</div>`;
  app()
    .querySelectorAll("button[data-b]")
    .forEach((btn) => btn.addEventListener("click", () => choose(it.id, btn.dataset.b)));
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
    `<div class="caption">${esc(it.caption || it.id)}</div>` +
    `<div class="controls">${buttons}</div>` +
    `<div class="controls"><input id="note" placeholder="note… (optional)" value="${esc(it.note || "")}" /></div>`;
  app()
    .querySelectorAll("button[data-s]")
    .forEach((btn) => btn.addEventListener("click", () => scoreIt(it.id, Number(btn.dataset.s))));
  el("note").addEventListener("blur", (e) => api.rate(it.id, "note", e.target.value));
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
    if (p.done) {
      window._pairPick = null;
      return done();
    }
    app().innerHTML =
      `<div class="pair">` +
      `<figure data-side="a"><img class="shot" src="/img/${encodeURIComponent(p.a.id)}"/><figcaption class="caption"><kbd>←</kbd> ${esc(p.a.caption || p.a.id)}</figcaption></figure>` +
      `<figure data-side="b"><img class="shot" src="/img/${encodeURIComponent(p.b.id)}"/><figcaption class="caption"><kbd>→</kbd> ${esc(p.b.caption || p.b.id)}</figcaption></figure>` +
      `</div><div class="controls"><button data-w="="><kbd>=</kbd> draw</button></div>`;
    const pick = (winner) => api.postPair(p.a.id, p.b.id, winner).then(renderPair);
    app().querySelector('[data-side="a"]').addEventListener("click", () => pick("a"));
    app().querySelector('[data-side="b"]').addEventListener("click", () => pick("b"));
    app().querySelector('[data-w="="]').addEventListener("click", () => pick("="));
    window._pairPick = pick;
  });
}

// ---- listwise ----
function renderList() {
  const tiers = STATE.meta.tiers.concat(["—"]); // last row = unranked
  const focusedId = STATE.items[focusIdx] ? STATE.items[focusIdx].id : null;
  const byTier = {};
  tiers.forEach((t) => (byTier[t] = []));
  STATE.items.forEach((it) => {
    const t = it.tier && tiers.includes(it.tier) ? it.tier : "—";
    byTier[t].push(it);
  });
  app().innerHTML = tiers
    .map((t, ti) => {
      const color = t === "—" ? "rgba(255,255,255,0.18)" : TIER_COLORS[ti % TIER_COLORS.length];
      const thumbs = byTier[t]
        .slice()
        .sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9))
        .map(
          (it) =>
            `<img class="thumb${it.id === focusedId ? " focused" : ""}" draggable="true" data-id="${esc(it.id)}" src="/img/${encodeURIComponent(it.id)}" title="${esc(it.caption || it.id)}"/>`
        )
        .join("");
      return (
        `<div class="tier-row glass" data-tier="${esc(t)}">` +
        `<div class="tier-label" style="background:${color}">${esc(t)}</div>` +
        `<div class="tier-items">${thumbs}</div></div>`
      );
    })
    .join("");

  // mouse drag-and-drop
  let dragId = null;
  app().querySelectorAll(".thumb").forEach((img) => {
    img.addEventListener("dragstart", () => (dragId = img.dataset.id));
    img.addEventListener("click", () => {
      focusIdx = STATE.items.findIndex((it) => it.id === img.dataset.id);
      renderList();
    });
  });
  app().querySelectorAll(".tier-items").forEach((zone) => {
    zone.addEventListener("dragover", (e) => e.preventDefault());
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      const tier = zone.closest(".tier-row").dataset.tier;
      const moved = app().querySelector(`.thumb[data-id="${CSS.escape(dragId)}"]`);
      if (moved) zone.appendChild(moved);
      persistZone(zone, tier);
    });
  });

  const focused = app().querySelector(".thumb.focused");
  if (focused) focused.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function persistZone(zone, tier) {
  const realTier = tier === "—" ? null : tier;
  const ids = [...zone.querySelectorAll(".thumb")].map((t) => t.dataset.id);
  ids.forEach((id, i) => {
    const item = STATE.items.find((it) => it.id === id);
    if (item) {
      item.tier = realTier;
      item.rank = i + 1;
    }
    api.rate(id, "tier", realTier).catch(() => toast("Save failed"));
    api.rate(id, "rank", i + 1).catch(() => toast("Save failed"));
  });
}

// assign the keyboard-focused item to a tier (by tiers index, or null = unranked)
function assignFocusToTier(tierIdx) {
  const it = STATE.items[focusIdx];
  if (!it) return;
  const tiers = STATE.meta.tiers;
  const realTier = tierIdx === null ? null : tiers[tierIdx];
  if (tierIdx !== null && realTier === undefined) return; // out of range
  const inTier = STATE.items.filter((x) => x.id !== it.id && (x.tier || null) === realTier).length;
  it.tier = realTier;
  it.rank = inTier + 1;
  api.rate(it.id, "tier", realTier).catch(() => toast("Save failed"));
  api.rate(it.id, "rank", it.rank).catch(() => toast("Save failed"));
  focusIdx = Math.min(focusIdx + 1, STATE.items.length - 1);
  renderList();
}

function moveFocus(delta) {
  if (!STATE.items.length) return;
  focusIdx = (focusIdx + delta + STATE.items.length) % STATE.items.length;
  renderList();
}

// ---- done / export ----
function done() {
  app().innerHTML = `<div class="done"><h2>✓ Done</h2><div class="caption">All items rated.</div><button class="primary" id="exp2">Export report <kbd>e</kbd></button></div>`;
  el("exp2").addEventListener("click", doExport);
  doExport();
}
function doExport() {
  api.export().then((r) => toast(`Wrote ${r.path}`));
}

// ---- help overlay + hints ----
const SHORTCUTS = {
  swipe: () => {
    const b = STATE.meta.buckets;
    return [
      [`1–${b.length}`, `pick bucket (${b.join(" / ")})`],
      ["← ↓ →  /  j k l", "pick bucket (when 3 buckets)"],
    ];
  },
  score: () => [
    [`1–${STATE.meta.scale_max}`, "set score"],
    ["n", "focus the note field (Esc to leave)"],
  ],
  pairwise: () => [
    ["←", "left image wins"],
    ["→", "right image wins"],
    ["=  /  space", "draw"],
  ],
  listwise: () => [
    ["← →  /  j k", "move focus between items"],
    [`1–${STATE.meta.tiers.length}`, `assign tier (${STATE.meta.tiers.join(" ")})`],
    ["0  /  \\`", "send to unranked"],
    ["drag", "or drag thumbnails with the mouse"],
  ],
};

function renderHints() {
  const rows = (SHORTCUTS[STATE.mode] || (() => []))();
  const inline = rows
    .map(([k, d]) => `<span><kbd>${esc(k)}</kbd> ${esc(d.split(" (")[0])}</span>`)
    .slice(0, 3)
    .join(" · ");
  el("hints").innerHTML = `${inline} · <kbd>e</kbd> export · <kbd>?</kbd> help`;

  const body = rows
    .concat([["e", "export report"], ["?", "toggle this help"]])
    .map(([k, d]) => `<tr><td><kbd>${esc(k)}</kbd></td><td>${esc(d)}</td></tr>`)
    .join("");
  el("help-body").innerHTML = `<table>${body}</table>`;
}

function toggleHelp(force) {
  const h = el("help");
  h.hidden = force === undefined ? !h.hidden : !force;
}

// ---- keyboard ----
function keys(e) {
  if (!STATE) return;
  // typing in a field: only Escape (blur) is handled, nothing else fires
  const typing = e.target && (e.target.tagName === "INPUT" || e.target.isContentEditable);
  if (typing) {
    if (e.key === "Escape") e.target.blur();
    return;
  }
  // global
  if (e.key === "?") return toggleHelp();
  if (e.key === "Escape") return toggleHelp(false);
  if (!el("help").hidden) return; // swallow other keys while help is open
  if (e.key === "e" || e.key === "E") return doExport();

  if (STATE.mode === "swipe" && idx < STATE.items.length) {
    const b = STATE.meta.buckets;
    const n = Number(e.key);
    if (n >= 1 && n <= b.length) return choose(STATE.items[idx].id, b[n - 1]);
    const map = { ArrowLeft: b[0], j: b[0], ArrowRight: b[b.length - 1], l: b[b.length - 1] };
    if (b.length === 3) { map.ArrowDown = b[1]; map.k = b[1]; }
    if (map[e.key]) choose(STATE.items[idx].id, map[e.key]);
  } else if (STATE.mode === "score" && idx < STATE.items.length) {
    if (e.key === "n") { e.preventDefault(); const note = el("note"); if (note) note.focus(); return; }
    const n = Number(e.key);
    if (n >= 1 && n <= STATE.meta.scale_max) scoreIt(STATE.items[idx].id, n);
  } else if (STATE.mode === "pairwise" && window._pairPick) {
    if (e.key === "ArrowLeft") window._pairPick("a");
    else if (e.key === "ArrowRight") window._pairPick("b");
    else if (e.key === "=" || e.key === " ") window._pairPick("=");
  } else if (STATE.mode === "listwise") {
    if (e.key === "ArrowRight" || e.key === "l" || e.key === "j") return moveFocus(1);
    if (e.key === "ArrowLeft" || e.key === "h" || e.key === "k") return moveFocus(-1);
    if (e.key === "0" || e.key === "`") return assignFocusToTier(null);
    const n = Number(e.key);
    if (n >= 1 && n <= STATE.meta.tiers.length) assignFocusToTier(n - 1);
  }
}

async function boot() {
  STATE = await api.state();
  el("title").textContent = `rank · ${STATE.mode}`;
  el("export").addEventListener("click", doExport);
  el("help-btn").addEventListener("click", () => toggleHelp());
  el("help").addEventListener("click", (e) => {
    if (e.target.id === "help") toggleHelp(false);
  });
  document.addEventListener("keydown", keys);
  renderHints();
  ({ swipe: renderSwipe, score: renderScore, pairwise: renderPair, listwise: renderList }[
    STATE.mode
  ] || renderSwipe)();
}

boot();
