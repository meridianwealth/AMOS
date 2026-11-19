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
  C1  the results cite the pre-registration's commit (seven hex characters or more).
READY means no finding. A step whose heading carries none of those words is UNREADABLE, and an
unreadable note is NOT READY: a false NOT READY costs the builder a heading rename, a false READY
costs Hussain a decision he must later revisit. That asymmetry is the reason it fails closed.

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

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

S1, S2, S3, PREREG, RESULTS = "step 1", "step 2", "step 3", "pre-registration", "results"
STEPS = (S1, S2, S3)

_HEADING = re.compile(r"^(#{2,4})\s+(.*\S)\s*$")
_STEP_N = re.compile(r"^[^A-Za-z0-9]*(?:\d+(?:\.\d+)*[a-z]?[.)]?\s+[^A-Za-z0-9]*)?step\s*-?\s*([1-4])(?![0-9])",
                     re.I)
_PREREG = re.compile(r"pre-?regist", re.I)
_RESULT = re.compile(r"\bresults?\b", re.I)
_GATE = re.compile(r"scripts/(mc_[A-Za-z0-9_]+\.py)")
_QUOTE = re.compile(r'\*"[^"\n]{12,}"\*|“[^”\n]{12,}”|^\s*>\s*\S.{11,}|"[^"\n]{20,}"', re.M)
_ABSTRACT = re.compile(r"abstract[- ]only", re.I)
_SOURCE_ROW = re.compile(r"^\s*(\||[-*]\s|\d+[.)]\s)")   # a table row or a list item names a source
_NOT_USED = re.compile(r"not used", re.I)
_RECOMMEND = re.compile(r"recommend", re.I)
_SHA = re.compile(r"\b[0-9a-f]{7,40}\b")


def classify(heading: str, level: int) -> Optional[str]:
    """The step a heading opens, or None. "Step k" opens step k only where the heading BEGINS with it
    (after any section number): "What the full texts change against step 1" is a part of step 2. A
    pre-registration or results heading is read at level 2, or at any level when it begins "Step 4"
    (a "### Results" inside step 1 is a measurement); where it names both, the first word decides
    ("Results ... against the pre-registration at 7dc858f4" is results)."""
    m = _STEP_N.search(heading)
    k = m.group(1) if m else None
    if k in ("1", "2", "3"):
        return {"1": S1, "2": S2, "3": S3}[k]
    if k == "4" or level == 2:
        pre, res = _PREREG.search(heading), _RESULT.search(heading)
        if pre and (not res or pre.start() < res.start()):
            return PREREG
        if res:
            return RESULTS
    return None


def headings(text: str) -> List[Tuple[int, str]]:
    out = []
    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            out.append((len(m.group(1)), m.group(2)))
    return out


def section(text: str, heading: str) -> str:
    """The text under the LAST heading whose words are `heading`, to the next heading at its level
    or above."""
    lines = text.splitlines()
    start = level = None
    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m and m.group(2) == heading:
            start, level = i, len(m.group(1))
    if start is None:
        return ""
    body = []
    for line in lines[start + 1:]:
        m = _HEADING.match(line)
        if m and len(m.group(1)) <= level:
            break
        body.append(line)
    return "\n".join(body)


@dataclass(frozen=True)
class Commit:
    sha: str
    message: str
    text: str                          # the note's text at this commit
    changed: Tuple[str, ...] = ()      # every path this commit changed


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


def introductions(commits: Sequence[Commit]) -> List[Tuple[int, str, str]]:
    """(commit index, class, heading) for every classed heading, at the commit that introduced it."""
    out, seen = [], {}
    for i, c in enumerate(commits):
        now: Dict[Tuple[int, str], int] = {}
        for h in headings(c.text):
            now[h] = now.get(h, 0) + 1
        for h, n in now.items():
            for _ in range(n - seen.get(h, 0)):
                cls = classify(h[1], h[0])
                if cls:
                    out.append((i, cls, h[1]))
        seen = now
    return out


def _short(sha: str) -> str:
    return sha[:8]


def judge(note: str, commits: Sequence[Commit], gates: Callable[[str], GateCommit],
          is_before: Optional[Callable[[str, str], bool]] = None) -> Verdict:
    """The verdict on `note`, its history `commits` oldest first. `gates(path)` reads a gate's
    commits; `is_before(a, b)` is True when commit a is a strict ancestor of b."""
    v = Verdict(note=note, ready=False)
    if not commits:
        v.findings.append("the note has no committed history: an uncommitted note has no order to read")
        return v
    idx = {c.sha: i for i, c in enumerate(commits)}
    before = is_before or (lambda a, b: a in idx and b in idx and idx[a] < idx[b])
    head_text = commits[-1].text
    intro = introductions(commits)
    at = {cls: [i for i, c, _ in intro if c == cls] for cls in STEPS + (PREREG, RESULTS)}
    named = {cls: [h for _, c, h in intro if c == cls] for cls in STEPS + (PREREG, RESULTS)}

    if not at[RESULTS]:
        v.findings.append("UNREADABLE: no results heading (a level-2 heading with 'results', or 'Step 4 ... "
                          "results'); a note with no results has not reached step 4")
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
            v.findings.append(f"O1: no '{cls.capitalize()}' heading landed before the pre-registration "
                              f"{_short(p_sha)}" + (" (UNREADABLE: name the step in its heading)"
                                                   if not at[cls] else " (it landed after)"))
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
        bad = [ln.strip()[:90] for ln in body.splitlines()
               if _SOURCE_ROW.match(ln) and _ABSTRACT.search(ln) and not _NOT_USED.search(ln)]
        for ln in bad:
            v.findings.append(f"Q1: a source read at abstract depth is neither read in full nor marked NOT "
                              f"USED: {ln}")
    if S3 in last:
        body = "\n".join(section(head_text, h) for h in named[S3])
        if not _RECOMMEND.search(body):
            v.findings.append("Q2: step 3 states no recommendation")

    p_text = section(head_text, p_head)
    named_p = {"scripts/" + g for g in _GATE.findall(p_text)}
    named_r = {"scripts/" + g for g in _GATE.findall(r_text)}
    # the gate under test is the one the pre-registration AND the results name; a gate the
    # pre-registration cites only as context (F168 names CL-683's) is not this run's
    paths = sorted(named_p & named_r or named_p)
    v.facts["gates"] = ", ".join(paths)
    if not paths:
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
        if other:
            v.findings.append(f"G1: the gate {path}'s commit {_short(sha)} also carries "
                              f"{', '.join(other[:4])}{' ...' if len(other) > 4 else ''}; the gate is "
                              f"committed alone")
    v.ready = not v.findings
    return v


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
        out.append(Commit(sha=sha, message=msg, text=text, changed=_changed(root, sha)))
    return out


def gate_reader(root, rev: str = "HEAD") -> Callable[[str], GateCommit]:
    def read(path: str) -> GateCommit:
        shas = _git(root, "log", "--reverse", "--format=%H", rev, "--", path).split()
        return GateCommit(path=path, commits=tuple((x, _changed(root, x)) for x in shas))
    return read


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
    return judge(note, history(root, note, rev), gate_reader(root, rev), ancestry(root))


_NOTE_REF = re.compile(r"research/R-[A-Za-z0-9_.\-]+?\.md")


def cited_notes(*texts: str) -> List[str]:
    """The research notes a hand-off report's sections cite, in first-cited order."""
    seen: List[str] = []
    for t in texts:
        for m in _NOTE_REF.findall(t or ""):
            if m not in seen:
                seen.append(m)
    return seen
