// temporal.js — the perturbations for the temporal diff (F40, R-F40 §3). Served through the bridge, never
// applied in-page (the LIVE-ADAPTER copies keys at fetch time, so an in-page mutation leaves its copies
// behind - measured 2026-09-22 on the run room's durations).
//
// TWO modes, because one cannot do both jobs (measured 2026-09-22):
//   "clone" - every number scaled, every date shifted, every string suffixed, arrays grown by a PERTURBED
//             clone. No original value survives, so a token that still reads the same is a literal. But a
//             count of a SUB-CATEGORY (a filter over a state field) does not move: the perturbed clone forms
//             a new category and leaves every existing category's count alone.
//   "copy"  - the same, but arrays are grown with UNPERTURBED copies of three spread elements, so
//             sub-category counts DO move. The cost is that original values re-enter the page, which would
//             read as static on its own.
// The walker requires a token to be unchanged under BOTH to call it static: "clone" catches literals, "copy"
// clears legitimate derived counts, and neither one's blind spot survives the other.
"use strict";

function mulberry32(a) {
  return function () {
    let t = (a += 0x6D2B79F5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shiftDate(s, days) {
  return s.replace(/(\d{4})-(\d{2})-(\d{2})/g, (m, y, mo, d) => {
    const dt = new Date(Date.UTC(+y, +mo - 1, +d));
    dt.setUTCDate(dt.getUTCDate() + days);
    return dt.toISOString().slice(0, 10);
  });
}

// Keys whose value is identity, not measurement: perturbing them only breaks the page's own guards.
const FROZEN = new Set(["contract_version", "seq", "cadence_s"]);

function perturb(L, seed = 20260922, mode = "clone") {
  const rng = mulberry32(seed);
  const factor = 1.1 + rng() * 1.9;
  const days = (1 + Math.floor(rng() * 9)) * (rng() < 0.5 ? -1 : 1);
  const meta = { factor: Math.round(factor * 1000) / 1000, days, mode };

  function p(v, key) {
    if (Array.isArray(v)) {
      const a = v.map(x => p(x));
      if (v.length) {
        if (mode === "copy") {
          // Six spread members, not three: a category whose members sit between the sampled indices never
          // moved with three (the vault's "governed by register only" sections - measured 2026-09-22).
          const n = v.length, picks = [];
          for (let i = 0; i < 6; i++) picks.push(Math.min(n - 1, Math.floor((i * n) / 6)));
          for (const i of [...new Set(picks)]) a.push(JSON.parse(JSON.stringify(v[i])));
        } else {
          a.push(JSON.parse(JSON.stringify(a[a.length - 1])));
        }
      }
      return a;
    }
    if (v && typeof v === "object") {
      const o = {};
      for (const k in v) o[k] = FROZEN.has(k) ? v[k] : p(v[k], k);
      return o;
    }
    if (typeof v === "number") {
      if (FROZEN.has(key)) return v;
      return v === 0 ? 7 : Math.round(v * factor * 100) / 100;
    }
    if (typeof v === "string") {
      if (FROZEN.has(key)) return v;
      let s = shiftDate(v, days);
      s = s.replace(/\b(\d{1,2}):(\d{2})\b/g, (m, h, mi) => String((+h + 1) % 24).padStart(2, "0") + ":" + mi);
      s = s.replace(/(?<![\d.\-])(\d+)(?![\d\-])/g, m => String(+m + 1));
      return "~ " + s + " ~";
    }
    return v;
  }

  return { L: p(L), meta };
}

module.exports = { perturb, mulberry32 };
