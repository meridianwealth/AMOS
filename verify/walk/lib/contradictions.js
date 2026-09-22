// contradictions.js — the rendered-text contradiction scan (F40, R-F40 §3; B-008's class: "WIP cap holding"
// printed over 335-of-8). check_invariants tests identities on L; this tests the WORDS the page prints beside
// its own numbers.
//
// Lexicon note, measured 2026-09-22 on the walker's own first run: "above" and "below" are POSITIONAL in this
// page's prose ("not the vault walk above"), and "over"/"past"/"beyond" are ordinary prepositions ("over the
// last 7 days"). A breach word is therefore only an explicit breach phrase; a containment word only an
// explicit containment. A scan that fires on prepositions is theatre.
"use strict";

const WITHIN = /\b(holding|within (?:the )?(?:cap|limit|budget|envelope)|under (?:the )?(?:cap|limit|budget)|inside (?:the )?(?:cap|limit|budget|envelope)|clear of (?:the )?(?:cap|limit)|no breach|not breached)\b/i;
const BREACH = /\b(over (?:the )?(?:cap|limit|budget)|over cap|exceeded|exceeds|breached|saturated|blown|past (?:the )?(?:cap|limit))\b/i;
const RATIO = /\b(\d[\d,]*)\s*(?:\/|of|vs\.?|against)\s*(\d[\d,]*)\b/gi;

function contradictions(text) {
  const out = [];
  let m;
  const r = new RegExp(RATIO.source, "gi");
  while ((m = r.exec(text))) {
    const num = Number(m[1].replace(/,/g, "")), den = Number(m[2].replace(/,/g, ""));
    if (!isFinite(num) || !isFinite(den) || den === 0) continue;
    const ctx = text.slice(Math.max(0, m.index - 70), m.index + m[0].length + 70).replace(/\s+/g, " ");
    const within = WITHIN.test(ctx), breach = BREACH.test(ctx);
    if (num > den && within && !breach) out.push({ ctx, why: `a containment word beside ${num} of ${den}` });
    if (num <= den && breach && !within) out.push({ ctx, why: `a breach word beside ${num} of ${den}` });
  }
  return out;
}

module.exports = { contradictions };
