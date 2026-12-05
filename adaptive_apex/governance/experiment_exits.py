r"""THE EXPERIMENT-EXIT REGISTER: every experiment Hussain rules for a fixed window, with the exit decision its ruling
reserved, raised as DUE from the day the window ends until a ruling on that exit is on the ledger.
F263 / CL-989 (session A15, 2026-12-02). PROVISIONAL R-CL989-2, built under batch B-2026-12-02b ("all 14 with the
four research ones built provisionally"); research note `research/R-CL989-experiment-exit.md` (pre-registered
48226413, gate `scripts/mc_cl989_experiment_exit.py` GREEN on seeds 989 and 20261202).

THE GAP, NAMED (R3). A ruled trial's exit ("after the week, ... presented to him for keep or drop"; "the switch to
blocking is presented to him with the measured rate") lived only in a ledger sentence. When the window ended the
figure check stopped (`window_closed`, 17 skipped presentations to 2026-12-02) and the coordinator's Stop hook
carried on in report mode (135 rows), and nothing told anyone that a decision was due. Two of two reserved-exit
weeks lapsed; the one week whose exit was decided in its ruling (R-LAW-2, `ENFORCE_FROM`) did not.

WHAT THIS DOES.
  * `EXPERIMENTS` declares each ruled experiment: its id, the ruling's commit and its own exit sentence, its
    store, its window (from the store's first row, as both rulings say "from the day it is wired"), and a
    summary computed from that store alone.
  * `due(run_on, live, ledger_text)` returns each experiment whose window has ended and whose exit has no
    disposition. A DISPOSITION is the experiment's id immediately followed by `RULED` ("<id> RULED by Hussain:
    <verdict>"); a session's own mention of the id, or a note describing this rule, does not clear it (gate
    plants P2 and P4).
  * `lines(...)` renders ONE line per due experiment, with the summary and the question; nothing when none is due
    (Ancker et al. 2017: reminders are ignored with their number and repetition, not their age).
  * `receipt(...)` is `HC.governance.experiment_exit` for the nightly, AMBER while any exit is due.
  * `census(repo)` lists modules under `tools/hooks/` and `adaptive_apex/governance/` that carry a module-level
    `WINDOW_DAYS` or a report/block mode pair and are neither declared nor exempted by name.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It covers every declared experiment, not the figure check; the ask
carries counts computed from the store, not a session's recollection; and a new windowed hook cannot land
undeclared without the census test failing.

WHAT IT NEVER DOES. It decides no exit and acts on no experiment: no resumed spend, no switch to blocking, no
settings write. Both rulings reserved the exit for Hussain; auto-exit would re-open them (step 1, E3).

LIMITS, stated:
  * The census sees only the two markers. A trial with neither (a prose-only window) is invisible to it.
  * A disposition is read by a token (the id followed by RULED). A ruling written without the id does not
    clear the line; the coordinator then names the id in its dated note. Over-raising is the chosen failure side.
  * The line reaches the coordinator only once `tools/hooks/session_start.py` calls `lines` (held by another
    build at this build's time; the addendum carries it as owed). Until then the nightly receipt is the reader.
  * TRIALS (R-CL989-1 RULED, addendum 1542 item 6; session A15, 2026-12-03): an experiment kept "as a new ask
    with its own window" is declared again with its `trial`, and each entry reads only its own trial's rows
    (a row without `trial` is trial 1). EX-FIGURE-CHECK is trial 1 (disposed by 1542); EX-FIGURE-CHECK-2 is
    trial 2, its 7 days RULED (Hussain, "yes", ledger addendum 1609 item 9; built PROVISIONAL, as the first
    ruling names no length). Its window opens at its own first row.

Pure apart from `read_store`; the run day is passed in (S8).
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

QUESTION = "HC.governance.experiment_exit"


# ---- the candidate, moved verbatim from the gate (scripts/mc_cl989_experiment_exit.py) ---------------------
def disposed(ledger_text: str, ex_id: str) -> bool:
    """A disposition is the id IMMEDIATELY followed by RULED ("<id> RULED by Hussain: <verdict>"). Amended
    2026-12-02 (trial 2): the first rule, id and RULED anywhere in one paragraph, was cleared by addendum 1526's
    own description of the rule (found at the live replay; plant P4)."""
    return re.search(r"(?<![\w-])" + re.escape(ex_id) + r"\s+RULED\b", ledger_text or "") is not None


def end_day(start: str, window_days: int) -> str:
    return (_dt.date.fromisoformat(start) + _dt.timedelta(days=window_days)).isoformat()


def is_due(start, window_days: int, run_on: str, ledger_text: str, ex_id: str) -> bool:
    if not start:
        return False
    return run_on >= end_day(start, window_days) and not disposed(ledger_text, ex_id)


def spend(rows, expected: float) -> float:
    """Each run once: its finished cost, else the reservation (coordinator_figure_check.spent's rule)."""
    runs = {}
    for r in rows:
        rid = r.get("run_id")
        if not rid:
            continue
        if r.get("act") == "reserved":
            runs.setdefault(rid, None)
        elif r.get("act") in ("checked", "failed"):
            c = r.get("cost_usd")
            runs[rid] = float(c) if isinstance(c, (int, float)) else expected
    return round(sum(expected if c is None else c for c in runs.values()), 6)


# ---- stores and summaries -----------------------------------------------------------------------------------
def read_store(live, rel: str, kind: str) -> List[dict]:
    try:
        text = (Path(live) / rel).read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") == kind:
            out.append(r)
    return out


def first_day(rows: Sequence[dict]) -> Optional[str]:
    days = sorted(str(r["on"]) for r in rows if r.get("on"))
    return days[0] if days else None


def figure_check_summary(rows: Sequence[dict], run_on: str) -> str:
    from adaptive_apex.governance import coordinator_figure_check as FC
    counts = {v: 0 for v in FC.VERDICTS}
    checked = 0
    for r in rows:
        if r.get("act") == "checked":
            checked += 1
            for k, n in (r.get("counts") or {}).items():
                if k in counts and isinstance(n, int):
                    counts[k] += n
    closed = sum(1 for r in rows if str(r.get("reason") or "").startswith("window_closed"))
    lead = sum(int((r.get("read_counts") or {}).get(FC.LEAD) or 0) for r in rows if r.get("act") == "checked")
    return (f"{checked} checked runs, USD {spend(rows, FC.EXPECTED_RUN_USD):.6f}; "
            f"{counts['WRONG']} WRONG, {counts['STALE']} STALE, {counts['VERIFIED']} VERIFIED, "
            f"{counts['UNVERIFIABLE']} UNVERIFIABLE as the checker gave them, {lead} of them LEAD as read "
            f"(R-CL989-1); {closed} presentation(s) skipped as window_closed since")


def stop_report_summary(rows: Sequence[dict], run_on: str) -> str:
    acts: Dict[str, int] = {}
    for r in rows:
        acts[str(r.get("act"))] = acts.get(str(r.get("act")), 0) + 1
    modes = sorted({str(r.get("mode")) for r in rows})
    newest = max((str(r.get("at") or "") for r in rows), default="")
    return (f"{acts.get('would_block', 0)} would-block and {acts.get('would_note', 0)} would-note rows, "
            f"mode(s) {', '.join(modes) or 'none'}, newest {newest[:16] or 'none'}; none labelled")


@dataclass(frozen=True)
class Experiment:
    ex_id: str
    ruling: str              #: the ledger commit and place of the ruling
    exit_quote: str          #: the ruling's own exit sentence, verbatim
    store: str               #: the store's path under the live root
    kind: str                #: the store rows' `kind`
    window_days: int
    question: str            #: what Hussain is asked at the exit
    summary: Callable[[Sequence[dict], str], str]
    source: str              #: the module that runs it, for the census
    trial: Optional[int] = None  #: read only rows of this trial (a row without `trial` is 1); None reads all


EXPERIMENTS = (
    Experiment(
        "EX-FIGURE-CHECK", "dated note under addendum 1182, 2026-11-13 (F149 ROLE 2 FIGURE CHECK)",
        "After the week, its WRONG and STALE count and its cost are presented to him for keep or drop.",
        "data/governance/figure_checks.jsonl", "figure_check", 7,
        "keep or drop the coordinator's figure check (a spend; any wider use is a new ask; R-CL989-1)",
        figure_check_summary, "tools/hooks/coordinator_figure_check.py", trial=1),
    Experiment(
        "EX-FIGURE-CHECK-2", "MILESTONE_LEDGER.md addendum 1542 item 6, R-CL989-1 (2026-12-02)",
        "EX-FIGURE-CHECK RULED by Hussain: keep the coordinator's figure check only as a new ask with its own "
        "window and the two repairs",
        "data/governance/figure_checks.jsonl", "figure_check", 7,
        "keep or drop the coordinator's figure check after trial 2 (a spend), read with its LEAD count and "
        "whether the coordinator's next turns corrected the WRONG and STALE lines it was shown",
        figure_check_summary, "tools/hooks/coordinator_figure_check.py", trial=2),
    Experiment(
        "EX-COORD-STOP-REPORT", "dated note under addendum 1182, 2026-11-13 (F149 ROLE 2 HOOKS), ledger c86eda07",
        "After seven days the week's flags are labelled and the switch to blocking is presented to him with the "
        "measured rate; it is not taken by this ruling.",
        "data/governance/coordinator_checks.jsonl", "coordinator_check", 7,
        "label the week's flags, then switch the coordinator Stop hook to blocking or keep it reporting",
        stop_report_summary, "tools/hooks/coordinator_stop.py"),
)

#: Modules carrying a census marker that are NOT ruled trials, each with its reason.
EXEMPT = {
    "adaptive_apex/governance/coordinator_figure_check.py": "the figure check's caps; declared as EX-FIGURE-CHECK by its hook",
    "adaptive_apex/governance/sanction_ladder.py": "R-LAW-4's 14-day sanction window (addendum 943), a ruled standing rule, not a trial",
}


@dataclass(frozen=True)
class Due:
    ex_id: str
    started: str
    ended: str
    days_over: int
    summary: str
    question: str


def due(run_on: str, live, ledger_text: str, experiments: Sequence[Experiment] = EXPERIMENTS) -> List[Due]:
    out = []
    for e in experiments:
        rows = read_store(live, e.store, e.kind)
        if e.trial is not None:
            rows = [r for r in rows if (r.get("trial") if isinstance(r.get("trial"), int) else 1) == e.trial]
        start = first_day(rows)
        if not is_due(start, e.window_days, run_on, ledger_text, e.ex_id):
            continue
        end = end_day(start, e.window_days)
        over = (_dt.date.fromisoformat(run_on[:10]) - _dt.date.fromisoformat(end)).days
        out.append(Due(e.ex_id, start, end, over, e.summary(rows, run_on), e.question))
    return out


def lines(dues: Sequence[Due]) -> List[str]:
    """ONE line per due exit; none when nothing is due."""
    return [f"EXPERIMENT EXIT DUE {d.ex_id}: its window ran {d.started} to {d.ended}, {d.days_over} day(s) ago, and "
            f"no ruling names it. Measured: {d.summary}. For Hussain: {d.question}. A ruling clears this line "
            f"when its ledger note writes the id followed by RULED, then the verdict." for d in dues]


_MARKERS = (re.compile(r"^WINDOW_DAYS\s*=", re.M), re.compile(r"^REPORT\s*,\s*BLOCK\s*=", re.M))


def census(repo: str) -> List[str]:
    """Modules with a window or a report/block mode pair, neither declared nor exempted."""
    root = Path(repo)
    declared = {e.source for e in EXPERIMENTS}
    found = []
    for d in ("tools/hooks", "adaptive_apex/governance"):
        for p in sorted((root / d).glob("*.py")):
            rel = p.relative_to(root).as_posix()
            try:
                text = p.read_text(encoding="utf-8")
            except OSError:
                continue
            if any(m.search(text) for m in _MARKERS) and rel not in declared and rel not in EXEMPT:
                found.append(rel)
    return found


def receipt(run_on: str, live, ledger_text: str, shadow: bool = True):
    from adaptive_apex.health.ledger import CheckReceipt
    dues = due(run_on, live, ledger_text)
    outcome = "AMBER" if dues else "GREEN"
    detail = ("; ".join(f"{d.ex_id} exit due since {d.ended} ({d.days_over} day(s)), no ruling names it" for d in dues)
              or f"no declared experiment's exit is due ({len(EXPERIMENTS)} declared)")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                        component_label="Shared truth layer", question_id=QUESTION, outcome=outcome, seed=None,
                        inputs_note="; ".join(e.store for e in EXPERIMENTS) + "; MILESTONE_LEDGER.md",
                        detail=detail)
