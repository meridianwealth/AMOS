// tokens.js — the walker's tokeniser and the id allowlist (F40, R-F40 §3).
// A token is a number, money amount, percentage, ISO date/time or clock time in rendered text.
// The allowlist names identifiers that carry digits but are not figures (section refs, ids, versions).
"use strict";

const NUM_RE = /(?:£|\$|€)\s?\d[\d,]*(?:\.\d+)?|\b\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?\b|\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\d[\d,]*(?:\.\d+)?\s?%|\b\d[\d,]*(?:\.\d+)?\b/g;

// Identifiers that legitimately carry digits and never come from a key's VALUE.
const ID_CONTEXT = /(?:§|CR-|CA-|B-\d|F\d|MX-|\bv\d|PR\d|G\d{1,2}\b|H\d{1,3}\b|R-CL-|T-R\d|P-R\d|M-R\d|W-R\d|Q\d{1,2}\b|CMD-|WO-|S-BG-|BH-|ALV-D|KC\d|\bT[012]\b|ISO|sha256|run-|inp-|rcp:|addendum \d|Addendum \d|line \d|step \d|item \d|\bx\d|\d+px|\d+ms|\d+s\b|utf-?8|3-sigma|2x|\d+-row|\bp\d{2}\b|CHAPTER |Chapter |chapter |ARCH-|arch-|20\d\d-Q|\bQ[1-4]\b)/;

function tokens(text) {
  const out = [];
  const re = new RegExp(NUM_RE.source, "g");
  let m;
  while ((m = re.exec(text))) {
    const tok = m[0].trim();
    const ctx = text.slice(Math.max(0, m.index - 28), m.index + tok.length + 28).replace(/\s+/g, " ");
    out.push({ tok, at: m.index, ctx });
  }
  return out;
}

function isIdentifier(t) {
  // the 28 chars before the token decide: "CR-031" -> the token "031" sits after "CR-"
  const before = t.ctx.slice(0, t.ctx.indexOf(t.tok));
  return ID_CONTEXT.test(before.slice(-10) + t.tok) || ID_CONTEXT.test(t.ctx);
}

// The alphabetic skeleton of a token's context: what the perturbation CANNOT change (it changes digits,
// appends a marker and shifts dates). Two renders of the same site share a skeleton; a token that appears
// in both renders with the same value AND the same skeleton has not moved with its key.
function skeleton(ctx) {
  return String(ctx || "").replace(/[^A-Za-z]/g, "").toLowerCase().slice(-34);
}

module.exports = { tokens, isIdentifier, skeleton, NUM_RE };
