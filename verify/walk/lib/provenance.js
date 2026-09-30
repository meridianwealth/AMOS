// provenance.js — every number/date token in rendered text traced to a served LEAF value (F40, R-F40 §3 row 1).
// Sourced when: equal to a leaf value (as string or number), equal to a formatted form of a leaf number
// (thousands separators, 0-2 fixed decimals, £/%, rounded), contained in a leaf string, equal to an array
// length (a count of a list is a legitimate derived figure), or an identifier (allowlist). Never a substring
// of the whole JSON — that was the prototype's defect.
"use strict";
const { tokens, isIdentifier } = require("./tokens");

function leafIndex(L) {
  const strings = new Set(), numbers = new Set(), lengths = new Set(), stringBlob = [];
  (function walk(v) {
    if (Array.isArray(v)) { lengths.add(String(v.length)); v.forEach(walk); return; }
    if (v && typeof v === "object") { for (const k in v) walk(v[k]); return; }
    if (typeof v === "number") { numbers.add(v); return; }
    if (typeof v === "string") { strings.add(v); stringBlob.push(v); return; }
  })(L);
  const forms = new Set();
  for (const n of numbers) {
    forms.add(String(n));
    forms.add(n.toLocaleString("en-GB"));
    forms.add(n.toFixed(0)); forms.add(n.toFixed(1)); forms.add(n.toFixed(2));
    forms.add(Math.round(n).toLocaleString("en-GB"));
    forms.add((n * 100).toFixed(0)); forms.add((n * 100).toFixed(1));      // ratios rendered as %
    forms.add(Math.abs(n).toLocaleString("en-GB"));
  }
  const blob = stringBlob.join("");
  return { strings, forms, lengths, blob };
}

function bare(tok) { return tok.replace(/^[£$€]\s?/, "").replace(/\s?%$/, ""); }

function isSourced(t, idx) {
  if (isIdentifier(t)) return true;
  const b = bare(t.tok);
  if (idx.forms.has(b) || idx.forms.has(b.replace(/,/g, ""))) return true;
  if (idx.lengths.has(b.replace(/,/g, ""))) return true;
  if (idx.blob.includes(t.tok) || idx.blob.includes(b)) return true;
  const n = Number(b.replace(/,/g, ""));
  if (!isNaN(n) && (idx.forms.has(String(n)) || idx.forms.has(n.toFixed(1)) || idx.forms.has(n.toFixed(2)))) return true;
  return false;
}

// -> [{tok, ctx}] of unsourced tokens in the rendered text
function unsourced(text, L) {
  const idx = leafIndex(L);
  // `skel` travels with the token: it is the site's identity (tokens.js), and dropping it here is what
  // forced mc_walk to re-derive an identity from the DISPLAY string, which it cannot do digit-proof.
  return tokens(text).filter(t => !isSourced(t, idx))
                     .map(t => ({ tok: t.tok, ctx: t.ctx, skel: t.skel }));
}

module.exports = { leafIndex, isSourced, unsourced };
