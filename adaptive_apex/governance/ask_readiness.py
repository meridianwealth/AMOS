r"""ASK READINESS — did the research behind a ruling ask run the ruled four steps, in order?
F197 / CL-769 (session A6, 2026-11-19). Research note `research/R-CL769-ask-readiness.md`.

THE GAP, NAMED (R3). Hussain's four-step method (ruled 2026-11-14, tightened 2026-11-17 and
2026-11-18, and again 2026-11-19 on R-CL79-1's send-back) says an ask reaches him only after:
(1) every option is broken ALONE on our stores, (2) the sources are fetched and QUOTED from full
text, (3) the options are refined and the RECOMMENDATION is stated with its reason, (4) a
pre-registration is committed BEFORE any code, the gate script is committed ALONE after it, and
the results cite the pre-registration's commit. Each step is its own commit. Before this module
nothing read that order: amos-assistant read the commit times by hand, and on 2026-11-17 an ask
whose break-test landed three minutes AFTER its results (CL-758) was presented as ready.

WHAT THIS READS. A research note's own git history: for every commit that touched the note, the
headings it INTRODUCED, each classed by its words ("Step 1", "Step 2", "Step 3", a
pre-registration, results). Then it judges the NEWEST results against the pre-registration they
cite:
  O1  steps 1, 2 and 3 each landed before that pre-registration;
  O2  the newest step 3 (the recommendation) landed after the newest step 1 and step 2, so a
      late-broken option or a late source is followed by a restated recommendation;
  O3  steps 1, 2, 3 and the pre-registration each landed in their own commit;
  O4  no step 1, 2 or 3 landed between the pre-registration and the results;
  Q1  step 2 carries at least one verbatim quote, and every source marked abstract-only is also
      marked NOT USED;
  Q2  step 3 states a recommendation;
  G1  the pre-registration names its gate (`scripts/mc_*.py`), and each gate was first committed
      strictly after the pre-registration and strictly before the results, in a commit carrying
      nothing but gate scripts, and was not edited again before the results;
      *(F249 / CL-1060, 2026-12-04: except an EXISTING gate the test runs, which the pre-registration pins
      by its git blob and which is that blob at the results commit: it is the gate under test, fixed
      before the pre-registration, and the test's own gate (the wrapper that runs it) is held to G1;)*
      *(F249 / CL-1602, CL-1079, 2026-12-23: "nothing but gate scripts" admits, by an ALLOW-LIST, two classes
      of path proven unable to change what the gate runs, each shown in the verdict as `admitted`: the
      commit's own message file (its text is the commit message less a closing trailer block, it is not code
      and the gate's source does not name it), and the gate's own NON_RECORD_SITES entry in gate_report.py,
      which the commit guard requires in that same commit (only that table changed, only by entries keyed to
      a gate the commit carries, and the gate's source does not read the table). Anything else stays a G1
      finding; research/R-CL1602-g1-inert-admission.md;)*
  C1  the results cite the pre-registration's commit (seven hex characters or more).
READY means no finding. A step whose heading carries none of those words is UNREADABLE, and an
unreadable note is NOT READY: a false NOT READY costs the builder a heading rename, a false READY
costs Hussain a decision he must later revisit. That asymmetry is the reason it fails closed.
*(F249 / CL-922, 2026-11-20: as built on 2026-11-19 that sentence was not true after the results
landed, because a heading was dated by the commit that first carried its WORDS, so a rename re-dated
the step after the results. A step is now dated by the words it heads: a rename in place, in a commit
that changes headings only, keeps the landing of the heading it replaces (`_renames`), and the verdict
names every such re-dating (`renamed`). The rename is now a cure at any time.)*
*(F249 / CL-923, CL-938: the reading also reaches the builder at the commit that lands a step:
`reading` is printed by `tools/safe_commit.py` for a research note whose headings the commit changes,
and a note with no results is told "IN PROGRESS" with what is read, or "no heading opens any step".)*

WHAT THE CHECK DOES NOT REQUIRE, and this does. The row asks for "a readiness check an ask passes
before amos-assistant presents it". This reads the ORDER from git, not from the note's own claims
(a note may say "committed before any code" and be wrong; CL-762's pre-registration carried the
module it evaluated), names every failing obligation with the commits that fail it, and is run
where a provisional reaches the assistant (`tools/assignments.py report`) as well as by hand.

LIMITS, stated.
  * It reads FORM and ORDER, never substance: a step-1 section that breaks nothing, a quote that
    does not bear on the question, or a recommendation that does not follow from its steps all
    pass. The assistant's reading is still owed; this removes the part a tool can do.
  * No time gap is a criterion (a minimum minutes-between-steps would be a new number in a
    decision path). The order and the separate gate commit carry what the gap was evidence of.
  * Ancestry is read from the commit graph when a reader is given one (`is_before`); otherwise
    from the order in which the note's history lists the commits.
  * The verdict is printed, not stored, and refuses nothing: whether an unready ask is held is the
    assistant's act, by the route already ruled.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

S1, S2, S3, PREREG, RESULTS = "step 1", "step 2", "step 3", "pre-registration", "results"
STEPS = (S1, S2, S3)

# F249 / CL-923, CL-938: levels 1 to 4 are read (a note headed "# STEP 2 —" was skipped without a word);
# a fenced code block's "# comment" is never a heading
_HEADING = re.compile(r"^(#{1,4})\s+(.*\S)\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")
_NUM = r"[^A-Za-z0-9]*(?:\d+(?:\.\d+)*[a-z]?[.)]?\s+[^A-Za-z0-9]*)?"
# F249 / CL-922: a row or ask id may stand before the step ("CL-741, step 1 of the four steps"): an id
# begins with a capital and carries a digit (CL-741, F85, R-CL803-1); up to three, joined by / , or and
_ID = r"[A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)*?\d[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*"
_IDS = rf"(?:{_ID}(?:\s*(?:/|,|\band\b)\s*{_ID}){{0,2}}[\s,:;.—–-]+)?"
_STEP_N = re.compile(rf"^{_NUM}{_IDS}(?i:step)\s*-?\s*([1-4])(?![0-9])")
# a heading that NAMES a step as its label: "step k" followed by a separator, "of", or the end
# ("... STEP 1: each option", "Return to step 1 —"), never a step named in passing ("What step 1 leaves")
_STEP_ANY = re.compile(r"\bstep\s*-?\s*([1-4])(?![0-9])\s*(?=[:—–.,()-]|of\b|$)", re.I)
_PREREG = re.compile(r"pre-?regist", re.I)
_RESULT = re.compile(r"\bresults?\b", re.I)
# F249 / CL-923: without "Step 4", a level-2 heading is the pre-registration or the results only where
# the word stands OUTSIDE its parentheses ("Sources for R-CL99-1 (... what an underpowered result may
# do)" is a part of step 2), and a level-1 heading only where it BEGINS with the word (a title is level 1)
_PARENS = re.compile(r"\([^()]*\)")
_LEAD = re.compile(rf"^{_NUM}(?:the\s+)?(pre-?regist|results?\b)", re.I)
_GATE = re.compile(r"scripts/(mc_[A-Za-z0-9_]+\.py)")
# F249 / CL-1060: a pre-registration PINS an existing gate under test by naming it and its git blob on one
# line ("`scripts/mc_f12_station.py` at blob `16ec6346...`"); a hex that does not follow "blob" is a commit
_PIN_BLOB = re.compile(r"\bblob\b[\s`*:]*([0-9a-f]{7,40})\b")
_QUOTE = re.compile(r'\*"[^"\n]{12,}"\*|“[^”\n]{12,}”|^\s*>\s*\S.{11,}|"[^"\n]{20,}"', re.M)
_ABSTRACT = re.compile(r"abstract[- ]only", re.I)
_SOURCE_ROW = re.compile(r"^\s*(\||[-*]\s|\d+[.)]\s)")   # a table row or a list item names a source
_NOT_USED = re.compile(r"not used", re.I)
_RECOMMEND = re.compile(r"recommend", re.I)
_SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
_RECORD = re.compile(r"artifacts/[A-Za-z0-9_./\-]+?\.json")
# F259 / CL-951, R-CL951-1: F2's obligation date. HELD OFF (None) until R-CL951-1's four steps read
# READY (amos-assistant, 2026-12-02): F2 is built and tested, and enforces nothing while None. Built as
# "2026-12-03" in da97856b, chosen a priori as the day after the build, as refetch_record.OBLIGATION_FROM was.
# RATIFIED by Hussain, ledger addendum 1542 item 11 (2026-12-02): o4e replaces F2, and FEASIBILITY_FROM is
# the day after the o4e build lands. e0ffbe10 reached the live head on 2026-12-02 (e0d69d46, 17:03Z), so
# the date is 2026-12-03 (primary source: that ruling; the day derived from the git record).
FEASIBILITY_FROM: Optional[str] = "2026-12-03"


def classify(heading: str, level: int) -> Optional[str]:
    """The step a heading opens, or None. "Step k" opens step k only where the heading BEGINS with it
    (after any section number, and any row or ask id: "CL-741, step 1 of the four steps"): "What the
    full texts change against step 1" is a part of step 2. Without "Step 4", a pre-registration or
    results heading is read at level 2 where the word stands outside its parentheses ("Sources for
    R-CL99-1 (... an underpowered result ...)" is a source list), at level 1 only where it BEGINS
    with the word, and never deeper (a "### Results" inside step 1 is a measurement); with "Step 4", at any
    level, and where it names both the first word decides ("Results ... against the
    pre-registration at 7dc858f4" is results)."""
    m = _STEP_N.search(heading)
    k = m.group(1) if m else None
    if k in ("1", "2", "3"):
        return {"1": S1, "2": S2, "3": S3}[k]
    if k == "4":
        pre, res = _PREREG.search(heading), _RESULT.search(heading)
        if pre and (not res or pre.start() < res.start()):
            return PREREG
        if res:
            return RESULTS
        return None
    if level == 1:                    # a title is level 1: only a heading BEGINNING with the word
        lead = _LEAD.search(heading)
        if lead:
            return PREREG if _PREREG.match(lead.group(1)) else RESULTS
    if level == 2:                    # the word in the heading's own words, never in its parentheses
        main = _PARENS.sub(" ", heading)
        pre, res = _PREREG.search(main), _RESULT.search(main)
        if pre and (not res or pre.start() < res.start()):
            return PREREG
        if res:
            return RESULTS
    return None


def _heading_lines(lines: Sequence[str]) -> List[Tuple[int, int, str]]:
    """(line index, level, words) of every heading outside a fenced code block."""
    out, fenced = [], False
    for i, line in enumerate(lines):
        if _FENCE.match(line):
            fenced = not fenced
            continue
        m = None if fenced else _HEADING.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def headings(text: str) -> List[Tuple[int, str]]:
    return [(lv, h) for _, lv, h in _heading_lines(text.splitlines())]


def section(text: str, heading: str) -> str:
    """The text under the LAST heading whose words are `heading`, to the next heading at its level
    or above."""
    lines = text.splitlines()
    hl = _heading_lines(lines)
    mine = [(i, lv) for i, lv, h in hl if h == heading]
    if not mine:
        return ""
    start, level = mine[-1]
    end = next((i for i, lv, _ in hl if i > start and lv <= level), len(lines))
    return "\n".join(lines[start + 1:end])


def prereg_text(text: str, heading: str) -> str:
    """The pre-registration as G1 reads it: its HEADING's words and the text under it (F249 /
    CL-1042). `section` returns the lines under a heading only, so a gate named in the heading
    (R-CL810's bd5adaff: '## 5. Step 4 — pre-registration of the R-F28-1 gate
    (`scripts/mc_rf28_1_short_entry.py`)') read as 'names no gate script', with no cure once the
    results had landed. The results are read the same way (`r_text` in `judge`)."""
    return "\n".join((heading, section(text, heading)))


def pins(text: str) -> Dict[str, str]:
    """The gates `text` pins by blob: {"scripts/mc_x.py": blob}, read line by line (F249 / CL-1060). A line
    pins a gate only when it names exactly ONE gate and a blob id after the word "blob"; a line naming two
    gates does not say which one the blob is, so it pins neither (fails closed)."""
    out: Dict[str, str] = {}
    for ln in text.splitlines():
        g = set(_GATE.findall(ln))
        b = _PIN_BLOB.findall(ln)
        if len(g) == 1 and len(set(b)) == 1:
            out["scripts/" + g.pop()] = b[0]
    return out


def near_misses(text: str) -> List[Tuple[str, str]]:
    """(step, heading) for every heading that NAMES a step but is not read as one: the words a
    builder meant as a step heading, which the reader would skip (F249 / CL-938)."""
    out = []
    for lv, h in headings(text):
        m = _STEP_ANY.search(h)
        if m and classify(h, lv) is None and m.group(1) in "123":
            if not re.search(r"\b(against|after|before|of|in|from|to|by|than|under)\s+step\b", h[:m.end()], re.I):
                out.append(({"1": S1, "2": S2, "3": S3}[m.group(1)], h))
    return out


def reading(text: str) -> List[str]:
    """What the reader makes of one note's headings as they stand, with no history: the lines a
    builder needs at the FIRST step's commit, while a heading is still cheap to write readably
    (F249 / CL-923). Empty when no heading opens or names a step."""
    read = [(classify(h, lv), h) for lv, h in headings(text)]
    read = [(c, h) for c, h in read if c]
    miss = near_misses(text)
    if not read and not miss:
        return []
    out = []
    for cls in STEPS + (PREREG, RESULTS):
        hs = [h for c, h in read if c == cls]
        if hs:
            out.append(f"{cls}: read ({'; '.join(repr(h[:60]) for h in hs)})")
    for cls, h in miss:
        out.append(f"NOT READ as {cls}: {h[:70]!r}: begin the heading with 'Step {cls[-1]}' (after any "
                   f"section number or row id) in THIS commit; the step is dated by the commit its "
                   f"heading lands in")
    return out


@dataclass(frozen=True)
class Commit:
    sha: str
    message: str
    text: str                          # the note's text at this commit
    changed: Tuple[str, ...] = ()      # every path this commit changed
    date: str = ""                     # the commit's own date (ISO), read from git, never the wall clock


@dataclass(frozen=True)
class GateCommit:
    path: str
    commits: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()   # (sha, every path it changed), oldest first


@dataclass
class Verdict:
    note: str
    ready: bool
    findings: List[str] = field(default_factory=list)
    facts: Dict[str, object] = field(default_factory=dict)

    def lines(self) -> List[str]:
        head = f"{'READY' if self.ready else 'NOT READY'}  {self.note}"
        fx = ", ".join(f"{k} {v}" for k, v in self.facts.items() if v)
        return [head] + ([f"  read: {fx}"] if fx else []) + [f"  - {f}" for f in self.findings]


def _renames(prev: Sequence[str], cur: Sequence[str]) -> Dict[int, int]:
    """{line in cur: line in prev} for each heading a commit RENAMED: a run of heading lines replaced,
    one for one, by the same number of heading lines, with nothing else in the run. The words under a
    renamed heading landed when the heading it replaces did (F249 / CL-922)."""
    hp = {i for i, _, _ in _heading_lines(prev)}
    hc = {i for i, _, _ in _heading_lines(cur)}
    out = {}
    sm = difflib.SequenceMatcher(None, list(prev), list(cur), autojunk=False)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if (op == "replace" and a1 - a0 == b1 - b0 and all(x in hp for x in range(a0, a1))
                and all(y in hc for y in range(b0, b1))):
            out.update({b0 + k: a0 + k for k in range(b1 - b0)})
    return out


def introductions(commits: Sequence[Commit], renamed: Optional[Dict[int, int]] = None
                  ) -> List[Tuple[int, str, str]]:
    """(commit index, class, heading) for every classed heading, at the commit whose words it heads
    first landed. A heading whose words an earlier commit already carried is that heading (a move or
    a count kept); a heading a commit RENAMED in place (`_renames`) keeps the landing of the heading
    it replaces, so a rename that changes headings only cures an unreadable step at any time, and a
    rename never moves a step EARLIER than its words. Every other heading lands with its commit.
    `renamed`, when given, is filled {commit index of the rename: commit index the step keeps}."""
    out, emitted, words = [], set(), {}
    prev_lines: List[str] = []
    prev_occ: List[Tuple[int, Tuple[int, str], int, int]] = []    # (line, (level, words), born, occurrence id)
    next_id = 0
    for i, c in enumerate(commits):
        lines = c.text.splitlines()
        hl = _heading_lines(lines)
        free: Dict[Tuple[int, str], List[Tuple[int, int, int]]] = {}
        for ln, key, born, oid in prev_occ:
            free.setdefault(key, []).append((ln, born, oid))
        taken = set()
        cur: List[Optional[Tuple[int, Tuple[int, str], int, int]]] = []
        for ln, lv, h in hl:                                   # the same words: the same heading
            pool = free.get((lv, h))
            if pool:
                _, born, oid = pool.pop(0)
                taken.add(oid)
                cur.append((ln, (lv, h), born, oid))
            else:
                cur.append(None)
        by_line = {ln: (born, oid) for ln, _, born, oid in prev_occ}
        ren = _renames(prev_lines, lines) if any(x is None for x in cur) else {}
        for k, (ln, lv, h) in enumerate(hl):
            if cur[k] is not None:
                continue
            was = by_line.get(ren.get(ln, -1))
            if was and was[1] not in taken:                      # renamed in place
                taken.add(was[1])
                cur[k] = (ln, (lv, h), was[0], was[1])
                if renamed is not None and classify(h, lv) and was[0] < i:
                    renamed[i] = renamed.get(i, was[0])
            else:
                cur[k] = (ln, (lv, h), i, next_id)
                next_id += 1
        for ln, (lv, h), born, oid in cur:
            words[oid] = h
            cls = classify(h, lv)
            if cls and (oid, cls) not in emitted:
                emitted.add((oid, cls))
                out.append((born, cls, oid))
        prev_lines, prev_occ = lines, cur
    out.sort(key=lambda t: t[0])
    return [(born, cls, words[oid]) for born, cls, oid in out]    # each heading's newest words


def _short(sha: str) -> str:
    return sha[:8]


def _miss_text(miss: Sequence[Tuple[str, str]]) -> str:
    if not miss:
        return ("; a heading may be renamed to begin 'Step k' in a commit that changes headings only, and "
                "keeps the landing of the words under it")
    return "".join(f"; {h[:60]!r} names {cls} but is not read as it: rename it to begin 'Step "
                   f"{cls[-1]}' in a commit that changes headings only (it keeps the landing of the "
                   f"words under it)" for cls, h in miss[:4])


def judge(note: str, commits: Sequence[Commit], gates: Callable[[str], GateCommit],
          is_before: Optional[Callable[[str, str], bool]] = None,
          refetch: Optional[Callable[[], Optional[dict]]] = None,
          verify: Optional[Callable[[], Optional[dict]]] = None,
          records: Optional[Callable[[str, str], Dict[str, object]]] = None,
          blob_at: Optional[Callable[[str, str], Optional[str]]] = None,
          admit: Optional[Callable[[str, str, str], Optional[str]]] = None) -> Verdict:
    """The verdict on `note`, its history `commits` oldest first. `gates(path)` reads a gate's
    commits; `is_before(a, b)` is True when commit a is a strict ancestor of b; `refetch()` reads the
    note's re-fetch record (`refetch_record`), or None when it has none; `verify()` reads its verify
    record (`verify_record`), or None; `records(results_sha, results_text)` reads the gate records the
    results stand on ({path: parsed JSON}), for F1 and F2 (F259 / CL-951); `blob_at(path, sha)` reads a
    file's git blob id at a commit, or None, for G1's gate under test (F249 / CL-1060; without it no gate
    is read as under test, which is G1 as it was); `admit(gate, sha, path)` returns the reason a path in the
    gate's commit is proven unable to change what the gate runs, or None (F249 / CL-1602, CL-1079; without
    it every other path is a G1 finding, which is G1 as it was).

    G1's gate UNDER TEST (F249 / CL-1060): a gate the pre-registration pins by blob (`pins`), whose blob at
    the results commit IS that blob, is the existing gate the test runs, not a gate of the test: it was
    fixed before the pre-registration was written, so the order and gate-alone checks are not asked of it.
    Every other gate named is held to them as before, and at least one must remain (the test's own).

    R1 (F149 / CL-616 role 4 decision 2, D2-g, PROVISIONAL): a note first committed on or after
    `refetch_record.OBLIGATION_FROM` owes a current, clean re-fetch verdict for every external source
    row of its newest step 2 (`refetch_record.owed`).

    V1 (F149 / CL-616 role 6 decision 1, V3'', PROVISIONAL; session A14, 2026-12-02): a note first
    committed on or after `verify_record.OBLIGATION_FROM` owes a current verifier verdict, none WRONG
    or STALE, for every internal claim of its newest step 3 and results (`verify_record.owed`)."""
    v = Verdict(note=note, ready=False)
    if not commits:
        v.findings.append("the note has no committed history: an uncommitted note has no order to read")
        return v
    idx = {c.sha: i for i, c in enumerate(commits)}
    before = is_before or (lambda a, b: a in idx and b in idx and idx[a] < idx[b])
    head_text = commits[-1].text
    renamed: Dict[int, int] = {}
    intro = introductions(commits, renamed)
    at = {cls: [i for i, c, _ in intro if c == cls] for cls in STEPS + (PREREG, RESULTS)}
    named = {cls: [h for _, c, h in intro if c == cls] for cls in STEPS + (PREREG, RESULTS)}
    if renamed:                       # shown, so the reader of the verdict sees every re-dating
        v.facts["renamed"] = ", ".join(f"{_short(commits[i].sha)} keeps {_short(commits[b].sha)}"
                                       for i, b in sorted(renamed.items()))
    miss = near_misses(head_text)

    if not at[RESULTS]:
        # F249 / CL-938: say WHICH state this is; "step 4 not reached" is true of a readable note only
        got = [f"{cls} at {_short(commits[at[cls][-1]].sha)}" for cls in STEPS + (PREREG,) if at[cls]]
        if not got:
            v.findings.append("UNREADABLE: no heading opens any step (a heading BEGINS 'Step k', after any "
                              "section number or row id, at levels 1 to 4)" + _miss_text(miss))
        else:
            unread = [cls for cls in STEPS if not at[cls]]
            v.findings.append(f"IN PROGRESS: read so far {', '.join(got)}"
                              + (f"; NOT READ: {', '.join(unread)}" if unread else "")
                              + "; no results heading yet (step 4 not reached)" + _miss_text(miss))
        return v
    r = at[RESULTS][-1]
    r_sha = commits[r].sha
    r_text = "\n".join((named[RESULTS][-1], section(head_text, named[RESULTS][-1]), commits[r].message))
    cited = set(_SHA.findall(r_text))
    p_cands = [i for i in at[PREREG] if i <= r]
    p = next((i for i in reversed(p_cands) if any(commits[i].sha.startswith(s) for s in cited)), None)
    if p is None:
        v.findings.append(f"C1: the results ({_short(r_sha)}) cite no pre-registration commit; pre-registrations "
                          f"on record: {', '.join(_short(commits[i].sha) for i in p_cands) or 'none'}")
        p = p_cands[-1] if p_cands else None
    if p is None:
        v.findings.append("UNREADABLE: no pre-registration heading before the results")
        v.facts.update(results=_short(r_sha))
        return v
    p_sha = commits[p].sha
    p_head = named[PREREG][at[PREREG].index(p)]
    v.facts.update(prereg=_short(p_sha), results=_short(r_sha))
    if p == r:
        v.findings.append(f"O3: the pre-registration and the results landed in one commit ({_short(p_sha)})")

    last = {}
    for cls in STEPS:
        pre = [i for i in at[cls] if i < p]
        if not pre:
            # F249 / CL-922: the cure named is one that works at any time: a rename in place, in a
            # commit that changes headings only, keeps the landing of the words it heads
            v.findings.append(f"O1: no '{cls.capitalize()}' heading landed before the pre-registration "
                              f"{_short(p_sha)}" + (" (UNREADABLE: no heading opens it" + _miss_text(
                                  [m for m in miss if m[0] == cls]) + ")" if not at[cls]
                                  else " (it landed after)"))
        else:
            last[cls] = pre[-1]
        late = [i for i in at[cls] if p < i <= r]
        if late:
            v.findings.append(f"O4: {cls} landed between the pre-registration {_short(p_sha)} and the results "
                              f"{_short(r_sha)} (at {', '.join(_short(commits[i].sha) for i in late)}): the "
                              f"simulation ran before that step")
    if S3 in last:
        for cls in (S1, S2):
            if cls in last and last[cls] > last[S3]:
                v.findings.append(f"O2: the newest {cls} ({_short(commits[last[cls]].sha)}) landed after the "
                                  f"newest step 3 ({_short(commits[last[S3]].sha)}): restate the recommendation "
                                  f"in a step 3 after it")
    if S1 in last and S2 in last and not any(i > min(at[S1]) for i in at[S2] if i < p):
        v.findings.append("O1: no step 2 landed after a step 1")
    groups: Dict[int, List[str]] = {}
    for cls, i in list(last.items()) + [(PREREG, p)]:
        groups.setdefault(i, []).append(cls)
    for i, cl in sorted(groups.items()):
        if len(cl) > 1:
            v.findings.append(f"O3: {' and '.join(cl)} share one commit ({_short(commits[i].sha)}); each step "
                              f"is its own commit")

    if S2 in last:
        body = "\n".join(section(head_text, h) for h in named[S2])
        if not _QUOTE.search(body):
            v.findings.append("Q1: step 2 carries no verbatim quote from a source")
        from adaptive_apex.governance import refetch_record as RR
        begun = (commits[0].date or "")[:10]
        if begun >= RR.OBLIGATION_FROM:
            rec = refetch() if refetch else None
            # CL-1077: the reader reads EVERY step-2 section, as Q1 does (a second leg adds sources, it does
            # not retire the first leg's), and recognises scheme-less URLs, arXiv ids, DOIs and graded rows
            # with no locator. It HOLDS a note begun on or after RR.WIDEN_FROM; a note begun earlier keeps the
            # reader it was begun under, and what the CL-1077 reader would hold is shown as a fact.
            if begun >= RR.WIDEN_FROM:
                from adaptive_apex.governance import verify_record as _VR
                found, facts = RR.owed(body, rec, strict=begun >= _VR.HONEST_FROM)
            else:
                found, facts = RR.owed("\n".join(section(head_text, named[S2][-1]).splitlines()), rec,
                                       http_only=True)
                wide, _ = RR.owed(body, rec)
                extra = [f for f in wide if f not in found]
                if extra:
                    facts = dict(facts)
                    facts["refetch_not_held"] = (f"{len(extra)} finding(s) the CL-1077 reader holds from "
                                                 f"{RR.WIDEN_FROM}, shown not held: {extra[0][:200]}")
            v.findings.extend(found)
            v.facts.update(facts)
        bad = [ln.strip()[:90] for ln in body.splitlines()
               if _SOURCE_ROW.match(ln) and _ABSTRACT.search(ln) and not _NOT_USED.search(ln)]
        for ln in bad:
            v.findings.append(f"Q1: a source read at abstract depth is neither read in full nor marked NOT "
                              f"USED: {ln}")
    if S3 in last:
        body = "\n".join(section(head_text, h) for h in named[S3])
        if not _RECOMMEND.search(body):
            v.findings.append("Q2: step 3 states no recommendation")
    from adaptive_apex.governance import verify_record as VR
    if (commits[0].date or "")[:10] >= VR.OBLIGATION_FROM:
        # F149 / CL-1373, CL-1327: a note begun on or after VR.HONEST_FROM is read STRICT (the record's own
        # faults, and verdicts re-derived under the root-form source rule); a note begun earlier keeps its
        # reader, and what the strict reader would hold is shown as a fact, never held
        strict = (commits[0].date or "")[:10] >= VR.HONEST_FROM
        vrec = verify() if verify else None
        found, facts = VR.owed(VR.ask_text(head_text), vrec, strict=strict)
        if not strict and vrec is not None:
            extra = [f for f in VR.owed(VR.ask_text(head_text), vrec, strict=True)[0] if f not in found]
            if extra:
                facts = dict(facts)
                facts["verify_not_held"] = (f"{len(extra)} finding(s) the CL-1373/CL-1327 reader holds from "
                                            f"{VR.HONEST_FROM}, shown not held: {extra[0][:200]}")
        v.findings.extend(found)
        v.facts.update(facts)

    p_text = section(head_text, p_head)
    # G1 reads the pre-registration WITH its heading (F249 / CL-1042), as the results are read;
    # the feasibility read below keeps the body, unchanged by this fix
    named_p = {"scripts/" + g for g in _GATE.findall(prereg_text(head_text, p_head))}
    named_r = {"scripts/" + g for g in _GATE.findall(r_text)}
    # the gate under test is the one the pre-registration AND the results name; a gate the
    # pre-registration cites only as context (F168 names CL-683's) is not this run's
    paths = sorted(named_p & named_r or named_p)
    # F249 / CL-1060: a gate the pre-registration pins by blob, and that is that blob as run, is the gate
    # UNDER TEST; it existed before the pre-registration and is not a gate of this test
    under: List[str] = []
    if paths and blob_at is not None:
        # the pin is read from the pre-registration AS COMMITTED at its own commit: a blob named later
        # (in the results, or under a level-1 pre-registration heading whose section runs on) is not a pin
        pinned = pins(prereg_text(commits[p].text, p_head))
        for path in [x for x in paths if x in pinned]:
            as_run = blob_at(path, r_sha)
            if as_run and as_run.startswith(pinned[path]):
                under.append(path)
            else:
                v.findings.append(f"G1: the gate {path} is pinned at blob {pinned[path][:8]} by the "
                                  f"pre-registration {_short(p_sha)}, but as run by the results {_short(r_sha)} "
                                  f"it is blob {(as_run or 'absent')[:8]}: it is not the gate under test, "
                                  f"and is held to the order")
        if under:
            v.facts["under_test"] = ", ".join(f"{x} @{pinned[x][:8]}" for x in under)
            paths = [x for x in paths if x not in under]
            if not paths:
                v.findings.append(f"G1: the pre-registration ({_short(p_sha)}) pins every gate it names as under "
                                  f"test ({', '.join(under)}); the test has no gate of its own committed alone "
                                  f"after it")
    v.facts["gates"] = ", ".join(paths)
    if not paths and not under:
        v.findings.append(f"G1: the pre-registration ({_short(p_sha)}) names no gate script (scripts/mc_*.py)")
    alone = re.compile(r"scripts/mc_[A-Za-z0-9_]+\.py")
    for path in paths:
        g = gates(path)
        run = [(sha, ch) for sha, ch in g.commits if sha == r_sha or before(sha, r_sha)]
        if not run:
            v.findings.append(f"G1: the gate {path} was not committed by the results {_short(r_sha)}")
            continue
        sha, ch = run[-1]                     # the gate AS RUN: its newest commit by the results
        if sha == r_sha:
            v.findings.append(f"G1: the gate {path} landed in the results commit {_short(r_sha)}; it is "
                              f"committed alone, after the pre-registration and before any scored run")
            continue
        if sha == p_sha or not before(p_sha, sha):
            v.findings.append(f"G1: the gate {path} as run ({_short(sha)}) was not committed after the "
                              f"pre-registration {_short(p_sha)}")
        other = [x for x in ch if not alone.fullmatch(x)]
        # F249 / CL-1602, CL-1079: a path PROVEN unable to change what the gate runs is admitted and shown;
        # the proof is the reader's (`admission_reader`), by an allow-list of two classes; without it, none
        if other and admit is not None:
            kept = []
            for x in other:
                why = admit(path, sha, x)
                if why:
                    v.facts["admitted"] = "; ".join(filter(None, [str(v.facts.get("admitted") or ""),
                                                                  f"{x} @{_short(sha)} ({why})"]))
                else:
                    kept.append(x)
            other = kept
        if other:
            v.findings.append(f"G1: the gate {path}'s commit {_short(sha)} also carries "
                              f"{', '.join(other[:4])}{' ...' if len(other) > 4 else ''}; the gate is "
                              f"committed alone")
    _feasibility(v, records(r_sha, r_text) if records else None, commits[p].date or "", p_text)
    v.ready = not v.findings
    return v


def _feasibility(v: Verdict, recs: Optional[Dict[str, object]], p_date: str, p_text: str = "") -> None:
    """F1 and F2 (F259 / CL-951) on the gate records the results stand on.
      F1  no gate record the results stand on shows a DECIDING input that held no decisions (or fewer
          than its declared floor): such a verdict was foregone, whatever the data said
          (`prereg_feasibility.empty_deciding`; R-CL803-2's R2 is the instance);
      F2  RATIFIED (R-CL951-1, o4e, built 2026-12-02 from the READY four steps, results 0a05f3bf; addendum 1542):
          for a pre-registration landing on or after FEASIBILITY_FROM, `prereg_feasibility.scope_findings`.
          One that DECLARES its deciding inputs has its results carry a block read before scoring that
          names the same inputs, each counted from its extent or its decision times; one that declares
          none carries no deciding keys. Live from FEASIBILITY_FROM (2026-12-03); None would enforce nothing.
    Both are read only when the reader is given `records`; this module's docstring lists O1-C1."""
    from adaptive_apex.governance import prereg_feasibility as PF
    if recs is None:
        return
    blocks = []
    for path in sorted(recs):
        empty = PF.empty_deciding(recs[path])
        if empty:
            v.findings.append(f"F1: the record {path} shows a deciding input with no decisions "
                              f"({'; '.join(empty[:3])}{' ...' if len(empty) > 3 else ''}): the verdict was "
                              f"foregone whatever the data said; amend the pre-registration on a feasible "
                              f"input and run again (`prereg_feasibility.require`, before scoring)")
        b = PF.declared(recs[path])
        if b is not None:
            blocks.append(b)
    v.facts["feasibility"] = ("read before scoring" if any(b.get("read_before_scoring") is True for b in blocks)
                              else "not declared")
    v.facts["deciding inputs"] = ", ".join(PF.declared_inputs(p_text)) or "none declared"
    if FEASIBILITY_FROM and p_date[:10] >= FEASIBILITY_FROM:
        for f in PF.scope_findings(p_text, recs):
            v.findings.append(f"F2: {f} (R-CL951-1 o4e, ratified in addendum 1542)")


# ---------------------------------------------------------------------- the git reader
def _git(root, *args: str) -> str:
    from adaptive_apex.governance.git_env import scrubbed
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=scrubbed(),
                         encoding="utf-8", errors="replace")
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {out.stderr.strip()[:200]}")
    return out.stdout


def _changed(root, sha: str) -> Tuple[str, ...]:
    return tuple(x for x in _git(root, "show", "--no-renames", "--format=", "--name-only", sha).splitlines() if x)


def history(root, note: str, rev: str = "HEAD") -> List[Commit]:
    shas = _git(root, "log", "--reverse", "--format=%H", rev, "--", note).split()
    out = []
    for sha in shas:
        try:
            text = _git(root, "show", f"{sha}:{note}")
        except RuntimeError:
            text = ""                                        # the commit deleted it
        msg = _git(root, "show", "-s", "--format=%B", sha)
        date = _git(root, "show", "-s", "--format=%cI", sha).strip()
        out.append(Commit(sha=sha, message=msg, text=text, changed=_changed(root, sha), date=date))
    return out


def refetch_reader(root, note: str, rev: str = "HEAD") -> Callable[[], Optional[dict]]:
    """Reads the note's re-fetch record (`refetch_record.record_path`) as committed at `rev`, or None."""
    def read() -> Optional[dict]:
        from adaptive_apex.governance import refetch_record as RR
        try:
            return json.loads(_git(root, "show", f"{rev}:{RR.record_path(note)}"))
        except (RuntimeError, ValueError):
            return None
    return read


def verify_reader(root, note: str, rev: str = "HEAD") -> Callable[[], Optional[dict]]:
    """Reads the note's verify record (`verify_record.record_path`) as committed at `rev`, or None."""
    def read() -> Optional[dict]:
        from adaptive_apex.governance import verify_record as VR
        try:
            return json.loads(_git(root, "show", f"{rev}:{VR.record_path(note)}"))
        except (RuntimeError, ValueError):
            return None
    return read


def gate_reader(root, rev: str = "HEAD") -> Callable[[str], GateCommit]:
    def read(path: str) -> GateCommit:
        shas = _git(root, "log", "--reverse", "--format=%H", rev, "--", path).split()
        return GateCommit(path=path, commits=tuple((x, _changed(root, x)) for x in shas))
    return read


def record_reader(root) -> Callable[[str, str], Dict[str, object]]:
    """The gate records the results stand on, read AT the results commit: every `artifacts/*.json` the
    results commit changed, and every one the results section or its message names (F259 / CL-951).
    A path that does not parse as JSON at that commit is skipped; it is not a gate record."""
    def read(r_sha: str, r_text: str) -> Dict[str, object]:
        paths = {x for x in _changed(root, r_sha) if x.startswith("artifacts/") and x.endswith(".json")}
        paths |= set(_RECORD.findall(r_text))
        out: Dict[str, object] = {}
        for path in sorted(paths):
            try:
                out[path] = json.loads(_git(root, "show", f"{r_sha}:{path}"))
            except (RuntimeError, ValueError):
                continue
        return out
    return read


def blob_reader(root) -> Callable[[str, str], Optional[str]]:
    """A file's git blob id at a commit (`git rev-parse SHA:PATH`), or None where the commit has no such
    file (F249 / CL-1060)."""
    def read(path: str, sha: str) -> Optional[str]:
        try:
            return _git(root, "rev-parse", f"{sha}:{path}").strip() or None
        except RuntimeError:
            return None
    return read


_TRAILER_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*: \S.*$")
_CODE_ROOTS = ("adaptive_apex/", "scripts/", "tools/", "tests/", "config/")
_GATE_REPORT = "adaptive_apex/governance/gate_report.py"
_TABLE = "NON_RECORD_SITES"


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def is_message_file(text: str, message: str) -> bool:
    """True when `text` is the commit `message` less trailer lines ("Key: value") that the commit route added
    to the message's FINAL paragraph, git's trailer block (F249 / CL-1602). tools/safe_commit.py inserts
    "Commit-Route: safe_commit" inside that paragraph, before a closing "Tests: ..." line, and appends its
    session trailers after it; so every line of the file must stand in the message in order, and every line
    the message adds must be a trailer line (or blank) within its last paragraph. Line endings are not read."""
    body, msg = _lf(text).strip(), _lf(message).strip()
    if not body:
        return False
    f_lines, m_lines = body.split("\n"), msg.split("\n")
    blanks = [i for i, ln in enumerate(m_lines) if not ln.strip()]
    last_para = blanks[-1] + 1 if blanks else 0
    ops = difflib.SequenceMatcher(None, f_lines, m_lines, autojunk=False).get_opcodes()
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            continue
        if tag != "insert":
            return False
        if j1 < last_para - 1 or not all(_TRAILER_LINE.match(ln) for ln in m_lines[j1:j2]):
            return False
    return True


def _table(src: str):
    """(the module text with the NON_RECORD_SITES assignment cut out, the table's value), or None where the
    module has no such literal assignment or does not parse."""
    import ast
    try:
        tree = ast.parse(src)
        for node in tree.body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == _TABLE):
                lines = src.splitlines()
                rest = "\n".join(lines[:node.lineno - 1] + lines[node.end_lineno:])
                return rest, ast.literal_eval(node.value)
    except (SyntaxError, ValueError):
        return None
    return None


def table_entry_only(before: str, after: str, gates: Sequence[str]) -> bool:
    """True when gate_report.py changed ONLY in its NON_RECORD_SITES table, and only by entries keyed to one
    of `gates`: entries added or changed for those keys, none removed or changed for any other key, and the
    module text outside the table byte-identical (F249 / CL-1079)."""
    a, b = _table(_lf(before)), _table(_lf(after))
    if a is None or b is None or a[0] != b[0] or not isinstance(a[1], dict) or not isinstance(b[1], dict):
        return False
    moved = {k for k in set(a[1]) | set(b[1]) if a[1].get(k) != b[1].get(k)}
    return bool(moved) and moved <= set(gates) and set(a[1]) <= set(b[1])


def admission_reader(root) -> Callable[[str, str, str], Optional[str]]:
    """`admit(gate, sha, path)`: why `path`, committed beside `gate` in `sha`, cannot change what the gate
    runs, or None (F249 / CL-1602, CL-1079). An ALLOW-LIST of two classes, each proven from git, never a
    rule by extension or directory:
      * the commit's OWN MESSAGE FILE: `is_message_file` against `sha`'s message; not under a code root and
        not a .py; the gate's source at `sha` names neither its path nor its file name;
      * the gate's OWN NON_RECORD_SITES ENTRY, which commit_guard requires in this same commit:
        `table_entry_only` between `sha`'s first parent and `sha`, keyed only to gates this commit carries;
        the gate's source at `sha` does not name NON_RECORD_SITES (a gate that reads the table could be
        changed by its entry).
    Anything unreadable is not admitted: the reader fails closed."""
    def show(spec: str) -> Optional[str]:
        try:
            return _git(root, "show", spec)
        except RuntimeError:
            return None

    def admit(gate: str, sha: str, path: str) -> Optional[str]:
        src = show(f"{sha}:{gate}")
        if src is None:
            return None
        if path == _GATE_REPORT:
            if _TABLE in src:
                return None
            gates_here = [x for x in _changed(root, sha) if re.fullmatch(r"scripts/mc_[A-Za-z0-9_]+\.py", x)]
            before, after = show(f"{sha}^:{path}"), show(f"{sha}:{path}")
            if before is None or after is None or not table_entry_only(before, after, gates_here):
                return None
            return f"only its {_TABLE} entry, which the commit guard requires in the gate's commit"
        if path.endswith(".py") or path.startswith(_CODE_ROOTS):
            return None
        text = show(f"{sha}:{path}")
        if text is None or path in src or path.rsplit("/", 1)[-1] in src:
            return None
        message = _git(root, "show", "-s", "--format=%B", sha)
        if not is_message_file(text, message):
            return None
        return "the commit's own message file"
    return admit


def ancestry(root) -> Callable[[str, str], bool]:
    from adaptive_apex.governance.git_env import scrubbed

    def is_before(a: str, b: str) -> bool:
        if a == b:
            return False
        return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", a, b],
                              capture_output=True, env=scrubbed()).returncode == 0
    return is_before


def check(root, note: str, rev: str = "HEAD") -> Verdict:
    """The verdict on one research note, read from the repository at `root` as of `rev`."""
    note = Path(note).as_posix()
    if Path(note).is_absolute():
        note = Path(note).resolve().relative_to(Path(root).resolve()).as_posix()
    return judge(note, history(root, note, rev), gate_reader(root, rev), ancestry(root),
                 refetch_reader(root, note, rev), verify_reader(root, note, rev), record_reader(root),
                 blob_reader(root), admission_reader(root))


_NOTE_REF = re.compile(r"research/R-[A-Za-z0-9_.\-]+?\.md")


def cited_notes(*texts: str) -> List[str]:
    """The research notes a hand-off report's sections cite, in first-cited order."""
    seen: List[str] = []
    for t in texts:
        for m in _NOTE_REF.findall(t or ""):
            if m not in seen:
                seen.append(m)
    return seen
