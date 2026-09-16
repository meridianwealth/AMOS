// liveness_overlay.js — injected by the bridge (never part of ui/).
// MACRO: a dot beside every nav entry (page-level live/partial/fixture).
// MICRO: a dot pinned to each SECTION whose data can be located on the
// rendered page, by fingerprinting the app's own L values — no curated
// DOM map, so it keeps itself correct as pages and keys evolve.
//
// Charter law 4 compliant: everything derives from emitted fields — the
// live-key set from GET /l.json (what the backend actually wrote), the
// page->keys map from generated design data (/page-keys.json), and the
// section location from the very values the page renders. Provenance
// labelling only; no truth is computed here.
(function () {
  "use strict";
  let liveKeys = null, pageKeys = null;
  const STYLE = document.createElement("style");
  STYLE.textContent =
    ".lvdot{display:inline-block;width:9px;height:9px;border-radius:50%;" +
    "margin-left:6px;vertical-align:middle;box-shadow:0 0 0 2px " +
    "rgba(255,255,255,.35)}" +
    ".lvdot.full{background:#37b24d}" +
    ".lvdot.part{background:#e0a63a}" +
    ".lvdot.stat{background:#8a8a8a;opacity:.7}" +
    ".lvsec{position:absolute;top:5px;right:5px;width:10px;height:10px;" +
    "border-radius:50%;z-index:40;pointer-events:auto;" +
    "box-shadow:0 0 0 2px rgba(255,255,255,.4)}" +
    ".lvsec.live{background:#37b24d}" +
    ".lvsec.sim{background:#8a8a8a}" +
    "#lvchip{position:fixed;right:10px;bottom:10px;z-index:9999;" +
    "font:600 11px/1 ui-monospace,Consolas,monospace;letter-spacing:.4px;" +
    "background:#1c1e24;color:#e8e4d8;border:1px solid #d4af37;" +
    "border-radius:12px;padding:6px 10px;opacity:.92;cursor:default}" +
    "#lvchip b.g{color:#5dbb77}#lvchip b.s{color:#9a978c}";
  document.head.appendChild(STYLE);

  const CHIP = document.createElement("div");
  CHIP.id = "lvchip";
  CHIP.textContent = "wiring overlay loading…";
  CHIP.title = "Injected by the bridge — page/section liveness derived " +
               "from /l.json. Green: live from the backend. Grey: " +
               "fixture [SIM].";
  (document.body || document.documentElement).appendChild(CHIP);

  function chip() {
    if (!liveKeys || typeof L === "undefined") return;
    const total = Object.keys(L).filter(k => k !== "meta").length;
    CHIP.innerHTML = "wiring <b class=\"g\">" + liveKeys.size +
      " live</b> · <b class=\"s\">" + (total - liveKeys.size) +
      " [SIM]</b> of " + total;
  }

  async function refresh() {
    try {
      const [l, pk] = await Promise.all([
        fetch("/l.json", { cache: "no-store" }).then(r => r.ok ? r.json() : null),
        pageKeys ? Promise.resolve(null)
                 : fetch("/page-keys.json", { cache: "no-store" })
                     .then(r => r.ok ? r.json() : null),
      ]);
      if (l) liveKeys = new Set(Object.keys(l).filter(k => k !== "meta"));
      if (pk) pageKeys = pk;
    } catch (e) { /* bridge down: dots simply stop updating */ }
  }

  // ---- macro: nav dots -------------------------------------------------
  // Audit 2026-09-16: pages with no design-mapped L key were UNLABELED
  // (no dot) exactly where content is most fictional. PAGEEXTRA closes
  // that: ops reads real keys overlay-side; document/synthetic pages
  // get a grey dot that says what they are instead of nothing.
  const PAGEEXTRA = { ops: ["runbooks", "workorders"],
                      const: "doc", shadow: "doc", chart: "sim" };
  function stateOf(page) {
    if (!liveKeys || !pageKeys) return null;
    const extra = PAGEEXTRA[page];
    if (extra === "doc") return ["stat",
      "ruled document page - static by design, no live keys"];
    if (extra === "sim") return ["stat",
      "synthetic surface [SIM] - live series land with witnessed feeds"];
    const keys = (pageKeys[page] || [])
      .concat(Array.isArray(extra) ? extra : [])
      .concat(pageKeys.all || []);
    if (!keys.length) return null;
    const live = keys.filter(k => liveKeys.has(k)).length;
    if (live === keys.length) return ["full", "all " + keys.length +
      " data keys live from the backend"];
    if (live > 0) return ["part", live + "/" + keys.length +
      " keys live · fixture [SIM]: " +
      keys.filter(k => !liveKeys.has(k)).join(", ")];
    return ["stat", "fixture [SIM] only: " + keys.join(", ")];
  }

  function decorateNav() {
    if (!liveKeys || !pageKeys) return;
    document.querySelectorAll("[onclick*=\"nav('\"]").forEach(el => {
      const m = /nav\('([a-z0-9_]+)'\)/.exec(el.getAttribute("onclick"));
      if (!m) return;
      const st = stateOf(m[1]);
      if (!st) return;
      let dot = el.querySelector(":scope > .lvdot");
      if (!dot) {
        dot = document.createElement("span");
        dot.className = "lvdot";
        el.appendChild(dot);
      }
      dot.className = "lvdot " + st[0];
      dot.title = st[1];
    });
  }

  // ---- micro: section dots by value fingerprint ------------------------
  function fingerprints(v, out) {
    // distinctive leaf strings of an L value — long enough to be unique
    // on the page, short enough to survive the UI's own truncation.
    if (out.length >= 8) return out;
    if (typeof v === "string") {
      const s = v.trim();
      if (s.length >= 12) out.push(s.slice(0, 24));
    } else if (Array.isArray(v)) {
      for (const x of v) { fingerprints(x, out); if (out.length >= 8) break; }
    } else if (v && typeof v === "object") {
      for (const k of Object.keys(v)) {
        fingerprints(v[k], out); if (out.length >= 8) break;
      }
    }
    return out;
  }

  function findByText(needle) {
    if (needle.includes('"')) needle = needle.split('"')[0];
    if (needle.length < 10) return null;
    try {
      // text() nodes directly: contains(text(),...) on elements only sees
      // the FIRST text-node child (XPath 1.0), which silently missed most
      // interpolated values.
      const r = document.evaluate(
        `//text()[contains(.,"${needle}")]`,
        document.body, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null);
      const node = r.singleNodeValue;
      if (!node) return null;
      const el = node.parentElement;
      return (el && el.tagName !== "SCRIPT" && el.tagName !== "STYLE")
        ? el : null;
    } catch (e) { return null; }
  }

  function cardOf(el) {
    let n = el;
    for (let i = 0; n && i < 8; i++) {
      if (n.classList && (n.classList.contains("grp")
          || /card|panel|tile|sheet/.test(n.className || ""))
          && n.offsetHeight > 30) return n;
      n = n.parentElement;
    }
    // fallback: nearest sizeable block
    n = el;
    for (let i = 0; n && i < 6; i++) {
      if (n.offsetHeight > 40 && n.offsetWidth > 120) return n;
      n = n.parentElement;
    }
    return null;
  }

  const placed = new Map();              // key -> its dot element
  function decorateSections() {
    if (!liveKeys || typeof L === "undefined") return;
    const seen = new Set();
    for (const key of Object.keys(L)) {
      if (key === "meta") continue;
      const prior = placed.get(key);
      if (prior && prior.isConnected) {  // still on the page: cheap skip
        seen.add(prior.parentElement);
        continue;
      }
      const fps = fingerprints(L[key], []);
      let hit = null;
      for (const fp of fps) { hit = findByText(fp); if (hit) break; }
      if (!hit) continue;                // section not on this page/render
      const card = cardOf(hit);
      if (!card || seen.has(card)) continue;
      seen.add(card);
      const isLive = liveKeys.has(key);
      const dot = document.createElement("span");
      dot.className = "lvsec " + (isLive ? "live" : "sim");
      dot.title = isLive
        ? `L.${key} — live from the backend emit`
        : `L.${key} — fixture [SIM]; not yet emitted`;
      if (getComputedStyle(card).position === "static")
        card.style.position = "relative";
      card.appendChild(dot);
      placed.set(key, dot);
    }
  }

  function decorate() { chip(); decorateNav(); decorateSections(); }
  document.addEventListener("click", () => setTimeout(decorateSections, 900),
                            true);
  refresh().then(decorate);
  setInterval(refresh, 15000);
  setInterval(decorate, 2000);           // cached hits make this cheap
})();
