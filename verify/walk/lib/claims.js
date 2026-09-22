// claims.js — the total-claim scan (F40, R-F40 §3 row 4). A "total claim" is a NUMERIC total (N/N, 100%)
// or one of the ruled state words said of a whole population (all live / all fine / all calm / every one).
// Prose that merely contains "every" is NOT a claim (the prototype's defect: it matched copy).
// A claim is UNPOPULATED when its denominator matches no served count (an array length or a served number).
"use strict";

const RATIO_RE = /\b(\d[\d,]*)\s*\/\s*(\d[\d,]*)\b/g;
const PERCENT_RE = /\b100\s?%/g;
const STATE_RE = /\b(all live|all fine|all calm|all green|all clear|all passed|every one|none missed|nothing broken)\b/gi;

function servedCounts(L) {
  const counts = new Set();
  (function walk(v) {
    if (Array.isArray(v)) { counts.add(v.length); v.forEach(walk); return; }
    if (v && typeof v === "object") { for (const k in v) { walk(v[k]); } if (!Array.isArray(v)) counts.add(Object.keys(v).length); return; }
    if (typeof v === "number" && Number.isInteger(v)) counts.add(v);
  })(L);
  return counts;
}

// -> [{claim, ctx, why}] for claims whose population is not served
function unpopulated(text, L) {
  const counts = servedCounts(L);
  const out = [];
  const ctxOf = (i, len) => text.slice(Math.max(0, i - 40), i + len + 40).replace(/\s+/g, " ");
  let m;
  const r = new RegExp(RATIO_RE.source, "g");
  while ((m = r.exec(text))) {
    const den = Number(m[2].replace(/,/g, ""));
    const num = Number(m[1].replace(/,/g, ""));
    if (!counts.has(den) && !counts.has(num)) out.push({ claim: m[0], ctx: ctxOf(m.index, m[0].length), why: "neither side of the ratio is a served count" });
  }
  // The bare "100%" rule is DROPPED (measured 2026-09-22): a zoom control reads "- 100% +" and a rate read
  // from a record reads "vindication 100%", so it found no defect and produced seven false positives. A
  // fabricated 100% is still caught by provenance, which is the check that owns it.
  const s = new RegExp(STATE_RE.source, "gi");
  while ((m = s.exec(text))) {
    const ctx = ctxOf(m.index, m[0].length);
    if (!/\d/.test(ctx)) out.push({ claim: m[0], ctx, why: "a whole-population state word with no count beside it" });
  }
  return out;
}

module.exports = { unpopulated, servedCounts };
