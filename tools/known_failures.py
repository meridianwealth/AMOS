"""THE SUITE'S KNOWN FAILURES — an ATTRIBUTION that is declared, a STATE that is computed.

Fault CL-159 (cluster F27, 2026-10-08). `tools/fold_clusters.py --status`
printed five failing tests as "nobody's regression" from a literal list. One of
them, `test_one_register::test_the_fault_log_parses_as_an_issuance_site`, was
added to that list at 11:59 on 2026-10-07 (commit `8ef2016`) and REPAIRED at
16:56 the same day (commit `323739e`, addendum 630). The list was stale within
five hours of being written and stayed wrong for a day, telling every session
that resumed on it to expect a red that no longer existed.

WHY THE LIST CANNOT SIMPLY BE DELETED
======================================
"Which reds are not mine?" is a question every session asks of its baseline,
and part of the answer is JUDGEMENT that no run can derive: that a failure is
long-standing, which addendum attributed it, and what its cause is. That part
is declared here, once, with its provenance (R1).

WHY IT CANNOT BE A LIST EITHER
==============================
Whether each declared failure STILL fails is STATE, and state written down
drifts — R-002's shape. So it is never written down: `verify()` runs exactly
the declared tests and reports, per test,

    FAILS          still red, FOR THE DECLARED REASON — the attribution stands
    CHANGED        still red, but its failure message no longer carries the
                   entry's `signature` — a DIFFERENT failure is hiding under
                   a known id, which is a regression until someone reads it
    PASSES         green on every one of `RERUNS` runs — RETIRE the entry
    FLAKY          green on some runs and red on others — not retired, named
    NOT_COLLECTED  the test no longer exists under that id — the entry is dead
    UNVERIFIED     the run could not answer (timeout, crash) — said, never guessed

The PASSES state is the one that was missing. It is the same contract as
pytest's `xfail(strict=True)` and LLVM lit's XPASS — an expected failure that
passes is LOUD — kept OUTSIDE the test files, because marking a failing test
xfail changes the check (R3) and these tests are real alarms on real stores.

`tests/test_known_failures.py` runs `verify()` in the suite, so the session
whose change turns a declared failure green sees it in the same run and
retires the entry in the same act.

Usage:
    py -3.14 tools/known_failures.py           # verify and print
    py -3.14 tools/known_failures.py --json
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: Runs a declared failure must PASS on before it reads PASSES rather than
#: FLAKY. Chosen a priori: a test that fails with probability p reads PASSES
#: falsely with probability (1-p)^3 — 12.5% at p = 0.5 — and the cost of a
#: false PASSES is one session told to retire an entry that then comes back,
#: which the next run says. The four declared tests are deterministic reads of
#: stores (measured 2026-10-08: 0.64 s for all five, the same verdict on
#: repeat), so the reruns cost nothing in practice.
RERUNS = 3

#: Seconds before a verification run reads UNVERIFIED. Chosen a priori at ~100x
#: the measured 0.64 s, so only a hang trips it.
TIMEOUT_S = 120

#: Days after which an entry still FAILING is flagged AGED. **Chosen a priori,
#: PROVISIONAL** — no graded source sets a number. The shape is from
#: practice (B): Chromium moves expectation lines that sit for months to a
#: separate stale file, and the strongest argument AGAINST known-failure
#: lists — that quarantined tests are "thrown into quarantine and forgotten"
#: (Fowler 2011, grade C, so it shapes and does not decide) — is answered by
#: making age visible rather than by a cap. 14 days is two of this estate's
#: working weeks; it flags, it never fails anything.
AGED_AFTER_DAYS = 14


@dataclass(frozen=True)
class KnownFailure:
    """One failing test that is nobody's regression, and who said so."""

    nodeid: str
    #: The date the failure was attributed (ISO), for the age column.
    recorded: str
    #: Where the attribution is written — an addendum or a handover section.
    source: str
    cause: str
    #: The fault id that OWNS the fix, as `CL-n`. Required: Chromium's rule
    #: that every expectation line carries a bug (B), because an unowned
    #: known failure is the one that is forgotten. Checked against the live
    #: register by `tests/test_known_failures.py`.
    owner: str
    #: A substring the CURRENT failure message must carry for the entry to
    #: read FAILS. Without it the list masks by test id alone, and "ignoring
    #: the failure every time is equivalent to removing the test" (Luo et al.
    #: 2014, A): a known red that turns red for a new reason would hide the
    #: new reason. Chromium types its expectations (Failure / Crash / Timeout)
    #: for the same purpose (B). Taken from each test's own assertion message,
    #: measured 2026-10-08, and chosen to survive the store moving (a count
    #: may change; the shape of the failure may not).
    signature: str = ""


@dataclass(frozen=True)
class Retired:
    """A former entry, kept so the reason it left is on the record."""

    nodeid: str
    retired: str
    why: str


#: Each of the four was named individually in
#: `HANDOVER_2026-10-06_fault_fold_L10.md` section 1, which is the
#: ATTRIBUTION; the addendum named beside it is where the test was
#: INTRODUCED, not where it was attributed (an earlier draft of this module
#: cited addendum 609 for all four, and 609 names none of them). Each was
#: re-measured FAILING on 2026-10-08 by this module's own `verify()` before
#: being written here, and each `cause` is that run's own assertion message.
KNOWN_FAILURES = (
)

RETIRED = (
    Retired(
        "tests/test_addendum_citations_are_quote_verified.py::"
        "test_the_addendum_number_space_gains_no_new_duplicates",
        "2026-10-17",
        "repaired 2026-10-17 in commit 1dca09d (F21 second fold, addendum 776): "
        "535 is one block appended twice, not a number issued twice, and is held "
        "by REAPPENDED_ADDENDUM_NUMBERS and its identity test (exactly two copies, "
        "the first a prefix of the second); measured passing in the full suite "
        "at f45fa1b (fault CL-155)"),
    Retired(
        "tests/test_opportunity_disposition.py::"
        "test_the_live_replay_shows_fifteen_at_detection_not_twenty_two",
        "2026-10-08",
        "re-pointed by F54 (addendum 656), by function identity, as "
        "test_the_replay_g03_measured_shows_fifteen_at_detection_not_twenty_two: "
        "the same 15/6/1 on the frozen 2026-09-26 night G03 measured; the live "
        "re-read is now nightly (REPLAY.moves, REPLAY.bottleneck), and the "
        "moved pair fell out of the targeting table at K 120 to 82 (fault CL-157)"),
    Retired(
        "tests/test_supersede_duplicate_orders.py::"
        "test_the_live_store_holds_one_open_order_per_condition",
        "2026-10-08",
        "repaired 2026-10-08 by F55 (addendum 655): the I25 act read OPEN only, "
        "and the 90 BLOCKED orders it skipped came back as 80 duplicates when "
        "I24 re-opened them; the queue now admits one live order per "
        "condition, and 80 were superseded on the record (fault CL-158)"),
    Retired(
        "tests/test_one_register.py::"
        "test_the_fault_log_parses_as_an_issuance_site",
        "2026-10-08",
        "repaired 2026-10-07 16:56 in commit 323739e (addendum 630), five "
        "hours after it was listed in commit 8ef2016; measured passing "
        "2026-10-08 (fault CL-159)"),
    Retired(
        "tests/test_fx_per_pair_cost.py::"
        "test_an_fx_failure_does_not_cost_the_crypto_blocks",
        "2026-10-09",
        "repaired by F22 (CL-156): the pinned count `>= 100` of a live store "
        "(82 today) became the relation it protected — the non-fx blocks with "
        "the fx loader failing equal them with it healthy, key and value; "
        "right on 4 of 4 planted worlds where the count was right on 1"),
)


# --------------------------------------------------------------------------

def _split(nodeid: str):
    path, _, rest = nodeid.partition("::")
    parts = rest.split("::")
    func = parts[-1].split("[", 1)[0]
    return path, parts[:-1], func


def exists(nodeid: str, root: Path = REPO) -> bool:
    """Whether the test the id names is DEFINED — read by AST, never imported.

    Class-qualified ids are honoured; a parametrised id is judged by its
    function. This is collection without pytest, so a missing id can be told
    apart from a failing one before anything runs (a missing id makes pytest
    abort the WHOLE run, which would hide every other entry's state).
    """
    path, classes, func = _split(nodeid)
    f = root / path
    if not f.is_file():
        return False
    try:
        tree = ast.parse(f.read_text(encoding="utf-8"))
    except SyntaxError:
        return False
    body = tree.body
    for cls in classes:
        nxt = [n for n in body if isinstance(n, ast.ClassDef) and n.name == cls]
        if not nxt:
            return False
        body = nxt[0].body
    return any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
               and n.name == func for n in body)


def _run_once(nodeids, root: Path, timeout: int):
    """({nodeid: True passed | False failed | None no answer},
        {nodeid: failure message}) for one run."""
    with tempfile.TemporaryDirectory() as td:
        xml = Path(td) / "r.xml"
        # F241 / CL-899: the node ids go to pytest by file, whatever their number
        if str(REPO) not in sys.path:
            sys.path.insert(0, str(REPO))
        from adaptive_apex.governance import pytest_launch as PL
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "--no-header", f"--junitxml={xml}", *PL.selection_args(nodeids, td)]
        try:
            subprocess.run(cmd, cwd=str(root), capture_output=True,
                           timeout=timeout)
        except subprocess.TimeoutExpired:
            return {n: None for n in nodeids}, {}
        if not xml.is_file():
            return {n: None for n in nodeids}, {}
        out, msgs = {n: None for n in nodeids}, {}
        for tc in ET.parse(xml).getroot().iter("testcase"):
            name = tc.get("name", "")
            cls = tc.get("classname", "")
            failed = any(ch.tag in ("failure", "error") for ch in tc)
            skipped = any(ch.tag == "skipped" for ch in tc)
            for n in nodeids:
                path, classes, func = _split(n)
                want = n.partition("::")[2].split("::")[-1]
                mod = path[:-3].replace("/", ".")
                if name == want and cls == ".".join([mod, *classes]):
                    out[n] = None if skipped else (not failed)
                    if failed:
                        ch = next(ch for ch in tc
                                  if ch.tag in ("failure", "error"))
                        msgs[n] = (ch.get("message") or "") + "\n" + (ch.text or "")
        return out, msgs


def verify(entries=KNOWN_FAILURES, root: Path = REPO, reruns: int = RERUNS,
           timeout: int = TIMEOUT_S) -> list:
    """[(entry, state, detail)] — the CURRENT state of each declared failure."""
    states = {}
    live = [e.nodeid for e in entries if exists(e.nodeid, root)]
    runs, msgs = [], {}
    pending = list(live)
    for _ in range(max(1, reruns)):
        if not pending:
            break
        r, m = _run_once(pending, root, timeout)
        runs.append(r)
        for n, text in m.items():
            msgs.setdefault(n, text)
        # Only a test that passed is worth running again: one red is enough
        # to say FAILS or FLAKY, and re-running reds costs time for nothing.
        pending = [n for n in pending if r.get(n) is True]
    for e in entries:
        if e.nodeid not in live:
            states[e.nodeid] = ("NOT_COLLECTED", "no such test in that file")
            continue
        seen = [r[e.nodeid] for r in runs if e.nodeid in r]
        if any(v is None for v in seen):
            states[e.nodeid] = ("UNVERIFIED", "the run gave no answer")
        elif all(v is False for v in seen):
            if e.signature and e.signature not in msgs.get(e.nodeid, ""):
                first = msgs.get(e.nodeid, "").strip().splitlines()[:1]
                states[e.nodeid] = (
                    "CHANGED", f"message lacks {e.signature!r}: "
                               f"{(first[0] if first else '')[:120]}")
            else:
                states[e.nodeid] = ("FAILS", "")
        elif all(v is True for v in seen) and len(seen) >= max(1, reruns):
            states[e.nodeid] = ("PASSES", f"green on {len(seen)} of {len(seen)} runs")
        else:
            n_pass = sum(1 for v in seen if v)
            states[e.nodeid] = ("FLAKY", f"green on {n_pass} of {len(seen)} runs")
    return [(e, *states[e.nodeid]) for e in entries]


def age_days(entry: KnownFailure, today: _dt.date) -> int:
    return (today - _dt.date.fromisoformat(entry.recorded)).days


def render(results, today: _dt.date) -> list:
    """Lines for a human. `today` is threaded, never read here."""
    lines = []
    for e, state, detail in results:
        short = e.nodeid.replace("tests/", "").replace(".py::", "::")
        age = age_days(e, today)
        aged = (state == "FAILS" and age > AGED_AFTER_DAYS)
        lines.append(f"  {state:13s} {short}")
        lines.append(f"  {'':13s} owned by {e.owner}; attributed {e.recorded} "
                     f"({age} days{', AGED' if aged else ''}) by {e.source}"
                     + (f" — {detail}" if detail else ""))
    if any(s == "CHANGED" for _, s, _ in results):
        lines.append("  !! an entry above fails for a DIFFERENT reason than "
                     "the one declared — read it as a possible regression "
                     "before anything else")
    bad = [s for _, s, _ in results if s in ("PASSES", "NOT_COLLECTED")]
    if bad:
        lines.append("  !! an entry above is no longer a failure: RETIRE it in "
                     "tools/known_failures.py (move it to RETIRED, dated) in "
                     "the same act as the change that turned it")
    return lines


def main(argv=None) -> int:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    res = verify()
    if args.json:
        print(json.dumps([{"nodeid": e.nodeid, "state": s, "detail": d,
                           "recorded": e.recorded, "source": e.source}
                          for e, s, d in res], indent=2))
    else:
        print("KNOWN FAILURES — declared attribution, VERIFIED NOW:")
        for line in render(res, _dt.date.today()):
            print(line)
    return 0 if all(s == "FAILS" for _, s, _ in res) else 1


if __name__ == "__main__":
    sys.exit(main())
