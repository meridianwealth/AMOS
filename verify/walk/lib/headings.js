// headings.js — the heading-versus-keys check (F40, R-F40 §3 row 6; the fifth class mechanised against the
// WRITTEN purpose). A section is a .gh heading plus the DOM up to the next heading; each details.grow inside
// is a sub-section with its summary .t as title. The heading's SUBJECT is looked up in a lexicon of domains,
// each domain naming the L keys that could answer it. A section whose heading has a subject and whose text
// carries no leaf value of any key of that domain is FLAGGED: it asks a question its own reads cannot answer.
// (B-015: "does the machine still match its constitution?" over six rows and no vault key.)
"use strict";

// domain -> {match: /heading words/, keys: [L keys that carry that domain]}
const LEXICON = [
  { domain: "constitution", match: /constitution|clause|amendment|vault|§\s?\d|section graph|architecture/i, keys: ["vault", "arch", "drift", "changes", "authority"] },
  { domain: "receipts", match: /receipt|chain|attest|hallmark|integrity/i, keys: ["receipts", "attest", "learned"] },
  { domain: "crew", match: /crew|watchdog|health|probe|incident|drill|quarantine|heartbeat|guard|joint|hand-?off|loop/i, keys: ["probes", "posts", "crewActivity", "heartbeats", "parts", "alive", "checkers", "joints", "loops", "harmony"] },
  { domain: "money", match: /money|pot|road|balance|deposit|appetite|pounds|£|cost|fee/i, keys: ["money", "envelopes", "gaps", "alloc", "stopouts", "plan"] },
  { domain: "strategies", match: /strateg|databank|variant|family|portfolio|edge|trial|exam/i, keys: ["strategies", "trials", "exams", "edge", "tiers", "gaps", "nearmiss", "verdicts"] },
  { domain: "learners", match: /learner|report card|is it getting smarter|learning/i, keys: ["learnerCards", "learners", "lq", "loops", "failureLearning", "lessons"] },
  { domain: "runs", match: /run room|command|execut|operation|\bops\b/i, keys: ["runs", "runbooks", "sched", "schedules"] },
  { domain: "components", match: /component|registry|part\b|parts\b|module|tool/i, keys: ["components", "partCoverage", "probes", "parts"] },
  { domain: "work", match: /work order|finding|escalat|wip|queue|inbox|decision/i, keys: ["workorders", "wip", "escal", "inbox", "inboxState", "tasks", "latency", "joints"] },
  { domain: "universe", match: /universe|instrument|screen|sharia|compliance|admission/i, keys: ["universe", "sharia", "compliance", "buckets", "targeting", "fabric", "dataNeeds"] },
  { domain: "market", match: /positions|orders|fills|book|ticket|tape|chart/i, keys: ["positions", "orders", "fills", "perf", "recon", "stress"] },
];

// Given a heading string, the domains it claims (may be none).
function subjects(heading) {
  return LEXICON.filter(d => d.match.test(heading)).map(d => d.domain);
}

// A leaf counts as evidence that a section reads a domain only when it is DISTINCTIVE: long enough to be
// that domain's own words, and not a bare date or number (every domain carries today's date, so a shared
// date "answered" every heading - measured 2026-09-22).
const MIN_LEAF = 20;
const BARE = /^[\s\d.,:%£$€\/-]*$/;

function distinctive(v) {
  return typeof v === "string" && v.length >= MIN_LEAF && !BARE.test(v);
}

// Leaf values of the given keys, as strings, for presence testing in a section's text.
function domainLeaves(L, keys) {
  const out = [];
  for (const k of keys) {
    if (!(k in L)) continue;
    (function walk(v) {
      if (Array.isArray(v)) return v.forEach(walk);
      if (v && typeof v === "object") { for (const kk in v) walk(v[kk]); return; }
      if (distinctive(v)) out.push(v);
    })(L[k]);
  }
  return out;
}

// sections: [{heading, text}] from the page; -> [{heading, subject, keysExpected, why}]
function unanswered(sections, L) {
  const flagged = [];
  for (const s of sections) {
    const subs = subjects(s.heading);
    if (!subs.length) continue;
    // A section answers its heading when ANY of its subjects has a served value present. A crew row whose
    // sub-title says "builds strategies" is not a strategies section; flagging per-subject was a false
    // positive (measured 2026-09-22, the walker's first run).
    const answered = [];
    for (const sub of subs) {
      const entry = LEXICON.find(d => d.domain === sub);
      const leaves = domainLeaves(L, entry.keys);
      if (leaves.some(v => s.text.includes(v.slice(0, Math.min(40, v.length))))) answered.push(sub);
    }
    if (!answered.length) {
      flagged.push({ heading: s.heading.slice(0, 90), subject: subs.join("/"),
                     keysExpected: [...new Set(subs.flatMap(x => LEXICON.find(d => d.domain === x).keys))],
                     why: "the heading's subject has no served value of its own domain in the section" });
    }
  }
  return flagged;
}

module.exports = { LEXICON, subjects, domainLeaves, unanswered, distinctive, MIN_LEAF };
