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
    out.push({ tok, at: m.index, ctx, skel: skelAt(text, m.index, tok.length) });
  }
  return out;
}

function isIdentifier(t) {
  // the 28 chars before the token decide: "CR-031" -> the token "031" sits after "CR-"
  const before = t.ctx.slice(0, t.ctx.indexOf(t.tok));
  return ID_CONTEXT.test(before.slice(-10) + t.tok) || ID_CONTEXT.test(t.ctx);
}

// ~~The alphabetic skeleton of a token's context: what the perturbation CANNOT change (it changes digits,
// appends a marker and shifts dates). Two renders of the same site share a skeleton; a token that appears
// in both renders with the same value AND the same skeleton has not moved with its key.~~
//
// STRUCK 2026-09-30. The comment was false and the check paid for it. `ctx` (line 17) is a CHARACTER
// window — 28 either side — cut from the rendered text with digits still in it; `skeleton` strips the
// non-alphabetic characters only AFTERWARDS. So digits inside the window DISPLACE letters, and a
// neighbouring number whose digit-width changes moves the skeleton of the token beside it. A perturbation
// changes digits, which is exactly what it is for, so the one thing this key had to survive is the one
// thing it did not.
//
// Measured, and isolated to width rather than to value (research/R-F17-walker-sitekey.md §2):
//     base            "screened 214 of 340  instruments today"  -> hecrewscreenedofinstrumentstodayac
//     perturbed +1 digit "screened 214 of 9999 instruments today"  -> thecrewscreenedofinstrumentstodaya
//     perturbed same width "screened 214 of 999  instruments today"  -> hecrewscreenedofinstrumentstodayac
// The consequence is a FALSE NEGATIVE, not drift: mc_walk's `keyOf` matches a base token to the perturbed
// renders by this key, so a token whose key moved is read as "it moved under one of them: bound" and is
// never listed. The hard literal 214, which no render changed, was excused by the shipped check.
//
// `skeleton` is retained because it is the identity of the BASELINE's older entries and of the non-numeric
// kinds, which are keyed on their own text and not on a window. Nothing numeric should read it: use `skel`.
function skeleton(ctx) {
  return String(ctx || "").replace(/[^A-Za-z]/g, "").toLowerCase().slice(-34);
}

//: A token's site, digit-proof BY CONSTRUCTION: the non-letters are removed from the text BEFORE the
//: window is cut, so no number's width can displace a letter, and the two sides are kept apart by a
//: separator so a site cannot borrow its neighbour's tail. `span` letters either side (a priori 24: the
//: character window was 28 and letters are the majority of rendered text; it is an identity, not a
//: measurement, and nothing is tuned against the finding count).
const SKEL_SPAN = 24;
function skelAt(text, index, len, span) {
  const n = span || SKEL_SPAN;
  const s = String(text);
  const left = s.slice(0, index).replace(/[^A-Za-z]/g, "").toLowerCase();
  const right = s.slice(index + len).replace(/[^A-Za-z]/g, "").toLowerCase();
  return left.slice(-n) + "|" + right.slice(0, n);
}

module.exports = { tokens, isIdentifier, skeleton, skelAt, SKEL_SPAN, NUM_RE };
