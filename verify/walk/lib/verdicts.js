// verdicts.js — the eighth walker check (F55, B-090). Two blind spots the six text checks could not see,
// both measured: the walker reported IDENTICAL findings before and after F13 removed a family lens that
// called the estate okay while `L.status` read `attention`, and five invented ruling rows dated `12 Jun`,
// `3 May`, `yesterday` and `today`.
//
// WHY THE EXISTING CHECKS MISS THEM.
//   provenance reads NUMBERS. "yesterday" has no digits; "12 Jun" has no year and is not a figure.
//   claims reads POPULATIONS — a ratio or a ruled state word said of a whole set. "Everything is okay."
//     names no population and sits beside no ratio.
//   contradictions reads a containment word beside a ratio that breaches. There is no ratio here.
//
// SO THIS CHECK READS TWO THINGS OF ITS OWN.
//
//   1 CONDITION — a sentence asserting the estate's overall condition, checked against the SERVED status
//     word. The page may say the machine is fine only when the ledger says so. This is not a lexicon of
//     nice words: it is a narrow list of sentences that assert a whole-estate verdict, and the verdict is
//     compared with `L.status`, which the emitter writes from the harness ledger's own outcomes.
//
//   2 STAMP — a date the page renders that no served value carries. A relative stamp ("yesterday") and a
//     yearless date ("12 Jun") are dates to a reader and invisible to a number scan. A stamp is a finding
//     only when no served string contains it, which is provenance's rule applied to dates.
"use strict";

// ---------------------------------------------------------------- 1. the condition
// Narrow on purpose. Each alternative is a sentence that says something about the WHOLE estate, not about
// one record. "on track" is excluded: it is the emitter's own status word and appears legitimately.
const GOOD_CONDITION = /\b(everything is (?:okay|ok|fine|good|healthy|working)|nothing is wrong|nothing needs (?:you|your attention|attention)|nothing is broken|nothing broken|all is well|no problems|the machine is working)\b/i;
const BAD_CONDITION = /\b(everything is (?:broken|down|failing)|something is (?:wrong|broken)|the machine is (?:down|stopped|broken))\b/i;

// The served status vocabulary, as `l_emitter._status` writes it: "attention", "watch", "on-track", or a
// not-reporting sentence. Only one of those is a good state.
function statusIsGood(L) {
  const s = String((L && L.status) || "").toLowerCase();
  if (!s) return null;                                  // no status served: neither supported nor refuted
  return /\bon[-\s]?track\b/.test(s);
}

// ---------------------------------------------------------------- 2. the stamp
const RELATIVE = /\b(yesterday|tomorrow|last night|this morning|tonight)\b/gi;
const MONTH = "(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)";
const YEARLESS = new RegExp("\\b(?:\\d{1,2}\\s+" + MONTH + "|" + MONTH + "\\s+\\d{1,2})\\b(?!\\s*,?\\s*\\d{4})", "g");

// Every string anywhere in the served ledger, lower-cased, joined once. A stamp that appears in any of
// them is a rendered value, not an invention.
function servedText(L) {
  const parts = [];
  (function walk(v) {
    if (v === null || v === undefined) return;
    if (typeof v === "string") { parts.push(v); return; }
    if (Array.isArray(v)) { v.forEach(walk); return; }
    if (typeof v === "object") { for (const k in v) walk(v[k]); return; }
    parts.push(String(v));
  })(L);
  return parts.join("\n").toLowerCase();
}

// -> [{item, why}]
function verdicts(text, L) {
  const out = [];
  const ctxOf = (i, len) => text.slice(Math.max(0, i - 50), i + len + 50).replace(/\s+/g, " ").trim();

  const good = statusIsGood(L);
  if (good === false) {
    const m = GOOD_CONDITION.exec(text);
    if (m) out.push({ item: m[0] + "  ·  " + ctxOf(m.index, m[0].length),
                      why: "the page calls the estate well while the served status reads \"" + L.status + "\"" });
  }
  if (good === true) {
    const m = BAD_CONDITION.exec(text);
    if (m) out.push({ item: m[0] + "  ·  " + ctxOf(m.index, m[0].length),
                      why: "the page calls the estate unwell while the served status reads \"" + L.status + "\"" });
  }

  const served = servedText(L);
  const seen = new Set();
  for (const re of [new RegExp(RELATIVE.source, "gi"), new RegExp(YEARLESS.source, "g")]) {
    let m;
    while ((m = re.exec(text))) {
      const tok = m[0];
      const key = tok.toLowerCase();
      if (seen.has(key)) continue;
      if (served.includes(key)) continue;               // a served value rendered as itself
      seen.add(key);
      out.push({ item: tok + "  ·  " + ctxOf(m.index, tok.length),
                 why: "a date the page states that no served value carries" });
    }
  }
  return out;
}

module.exports = { verdicts, statusIsGood };
