"""HC.gates.budget_breach — has a BUDGETED gate timed out under its budget, which CL-423's ruled rule says re-opens it?

F118 / CL-990 (session A7, 2026-12-01). `research/R-CL990-budget-timeout-trigger.md`.

THE GAP (R3), named before the build. Addendum 984 (CL-423 option C, ruled by Hussain 2026-10-29) gives each gate in
`release_gates.GATE_BUDGETS_S` a budget of THREE times one recorded measurement, and `release_gates.py` carries the
rule's own trigger: *"the first TIMEOUT under a three-times budget re-opens CL-423. A budget is never widened to pass
one run."* Nothing read a budgeted gate's TIMEOUT against that trigger. On the record (`gate_verdicts.jsonl`, rows
from each entry's recorded date through 2026-11-30) 10 of the 26 budgeted gates timed out UNDER THEIR BUDGETS 212
times, 363.2 gate-hours, while CL-423 read FIXED and no row named one of them. In its absence a budgeted gate's TIMEOUT reads FAIL in the
close and the promotion, its red cause reads ENV ("not a verdict on the code"), and it recurs in every run that
selects it.

WHAT THIS DOES. For each budget entry, from the verdict store, rows dated on or after the entry's RECORDED date and
not after `run_on`:
  BREACHED   at least one TIMEOUT UNDER THE BUDGET, a row whose seconds reached the entry's budget: the ruled
             trigger has fired. Reported with the count, the gate-hours, the first
             and last day, the sides and sources, and the evidence that separates a SLOWED gate from a LOADED machine:
             the fastest finished run before and after the first TIMEOUT, against the recorded measurement. A load
             spike stretches the slow runs; a fastest run that doubled says the gate's own work grew (Eck et al.
             2019: "the size of a single test grew over time without adjusting the max runtime value").
  HOLDS      no TIMEOUT under the budget since the recorded date.
  A TIMEOUT that stopped SHORT of the budget ran under a smaller limit: a base side or an older commit that did not
  carry the entry yet, or the default 900 s. It is no breach of this budget and is counted apart, per entry. Measured
  on the record: 12 of 224 timeouts in the window were short (900.3 s to 946.4 s), every other one ran 0.8 s to
  124.7 s past its budget, so `seconds >= budget` needs no tolerance.
  OFF_RULE   the budget is not ceil(3 x the recorded measurement): the 984 rule no longer describes the entry, which
             is how a budget widened "to pass one run" would show. Raised beside BREACHED or HOLDS.
  UNDATED    the entry's comment carries no "measured ... s, recorded YYYY-MM-DD": rows are read from
             `GATE_BUDGETS_MEASURED_ON`, the first measurement day, and the entry is named.
AMBER when any entry reads BREACHED or OFF_RULE; GREEN otherwise; SKIPPED with no verdict store.

THE CURE IS THE RULE'S, NOT THIS MODULE'S. A breach clears when its entry is re-measured (a new recorded date), or
re-budgeted, or removed, each by CL-423's route under addenda 950 and 984. A budget is a ruled number: this module
changes none, excuses no verdict and runs no gate. It reads rows the close, the promotion and the attribution
already wrote.

LIMITS, stated. (1) A row carries no machine load, so SLOWED and LOADED are reported as evidence, not decided: no
threshold is introduced. (2) The recorded date is read from the entry's source comment, because the dict carries
numbers only; an entry whose comment cannot be read is UNDATED, never dropped. (3) A row with no date is counted
apart (UNDATED ROWS) and never read as in the window.
"""
from __future__ import annotations

import json
import math
import os
import re
import statistics
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance.release_gates import BUDGET_MULTIPLE

from .ledger import CheckReceipt

QUESTION = "HC.gates.budget_breach"
COMPONENT = (50, "Harness itself")
RECORD_REL = "data/governance/gate_verdicts.jsonl"
GATES_REL = "adaptive_apex/governance/release_gates.py"
BREACHED, HOLDS = "BREACHED", "HOLDS"
FINISHED = ("GREEN", "RED")
TIMEOUT = "TIMEOUT"
#: addendum 984's multiple, read from its one owner
MULTIPLE = BUDGET_MULTIPLE

_ENTRY = re.compile(r'"(scripts/[^"]+\.py)":\s*(\d+),\s*#\s*measured ([\d.]+) s, recorded (\d{4}-\d\d-\d\d)')


@dataclass(frozen=True)
class Entry:
    gate: str
    budget: int
    measured: Optional[float]     # None when the entry's comment carries no measurement (UNDATED)
    recorded_on: str              # the entry's recorded date, else the first measurement day

    @property
    def undated(self) -> bool:
        return self.measured is None

    @property
    def on_rule(self) -> Optional[bool]:
        """budget == ceil(multiple x measured), addendum 984; None when there is no measurement to test."""
        if self.measured is None:
            return None
        return self.budget == math.ceil(round(self.measured * MULTIPLE, 6))


@dataclass
class Reading:
    entry: Entry
    state: str                                   # BREACHED or HOLDS
    timeouts: int = 0
    short: int = 0                               # TIMEOUTs that stopped before the budget: a smaller limit
    hours: float = 0.0
    first: str = ""
    last: str = ""
    where: Dict[str, int] = field(default_factory=dict)   # "source/side" -> timeouts
    finished_before: int = 0
    min_before: Optional[float] = None
    finished_after: int = 0
    min_after: Optional[float] = None

    def line(self) -> str:
        e = self.entry
        bits = [f"{e.gate}: {self.state}"]
        if self.state == BREACHED:
            bits.append(f"{self.timeouts} TIMEOUT(s), {self.hours:.1f} gate-h, first {self.first}, last {self.last}, "
                        f"budget {e.budget} s on {e.measured} s recorded {e.recorded_on}")
            bits.append("by " + ", ".join(f"{k} {v}" for k, v in sorted(self.where.items())))
            bits.append(f"fastest finished run before/after the first TIMEOUT: {_s(self.min_before)} "
                        f"({self.finished_before} runs) / {_s(self.min_after)} ({self.finished_after} runs)"
                        + (f", after = {self.min_after / e.measured:.2f} x the recorded measurement"
                           if self.min_after is not None and e.measured else ""))
        if self.short:
            bits.append(f"{self.short} short TIMEOUT(s) under a smaller limit, not read as a breach")
        if e.on_rule is False:
            bits.append(f"OFF_RULE: budget {e.budget} s is not ceil({MULTIPLE} x {e.measured} s) = "
                        f"{math.ceil(round(e.measured * MULTIPLE, 6))} s")
        if e.undated:
            bits.append("UNDATED entry: read from the first measurement day")
        return "; ".join(bits)


def _s(x: Optional[float]) -> str:
    return "-" if x is None else f"{x:.0f} s"


def entries(budgets: Mapping[str, int], source: str, first_day: str) -> List[Entry]:
    """One Entry per budget, its measurement and date read from the entry's own comment in `source`."""
    rec = {m.group(1): (float(m.group(3)), m.group(4)) for m in _ENTRY.finditer(source or "")}
    out = []
    for gate in sorted(budgets):
        meas, on = rec.get(gate, (None, first_day))
        out.append(Entry(gate, int(budgets[gate]), meas, on))
    return out


def _day(row: Mapping) -> str:
    return str(row.get("on") or row.get("date") or "")


def read(entries_: Sequence[Entry], rows: Iterable[Mapping], run_on: str) -> Tuple[List[Reading], int]:
    """(one Reading per entry, rows of budgeted gates that carry no date). Rows after `run_on` are not read."""
    by = {e.gate: e for e in entries_}
    got: Dict[str, List[Mapping]] = {g: [] for g in by}
    undated = 0
    for r in rows:
        g = r.get("gate")
        if g not in by:
            continue
        d = _day(r)
        if not d:
            undated += 1
            continue
        if by[g].recorded_on <= d <= run_on:
            got[g].append(r)
    out = []
    for e in entries_:
        rs = got[e.gate]
        tos = [r for r in rs if r.get("verdict") == TIMEOUT]
        to = [r for r in tos if float(r.get("seconds") or 0) >= e.budget]
        short = len(tos) - len(to)
        if not to:
            out.append(Reading(e, HOLDS, short=short))
            continue
        days = sorted(_day(r) for r in to)
        first = days[0]
        where: Dict[str, int] = {}
        for r in to:
            k = f"{r.get('source') or '?'}/{r.get('side') or '?'}"
            where[k] = where.get(k, 0) + 1
        fin = [r for r in rs if r.get("verdict") in FINISHED and r.get("seconds") is not None]
        before = [float(r["seconds"]) for r in fin if _day(r) < first]
        after = [float(r["seconds"]) for r in fin if _day(r) >= first]
        out.append(Reading(e, BREACHED, timeouts=len(to), short=short,
                           hours=sum(float(r.get("seconds") or 0) for r in to) / 3600.0,
                           first=first, last=days[-1], where=where,
                           finished_before=len(before), min_before=min(before) if before else None,
                           finished_after=len(after), min_after=min(after) if after else None))
    return out, undated


def load_rows(path: str) -> List[dict]:
    rows = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                rows.append(r)
    return rows


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def receipt_from(run_on: str, readings: Sequence[Reading], undated_rows: int, shadow: bool = False) -> CheckReceipt:
    note = (f"{RECORD_REL} rows dated from each GATE_BUDGETS_S entry's recorded date to {run_on}, "
            f"read against CL-423 (C)'s trigger (addendum 984)")
    bad = [r for r in readings if r.state == BREACHED or r.entry.on_rule is False]
    undated_e = [r.entry.gate for r in readings if r.entry.undated]
    tail = (f" || {len(readings)} budgeted entries; {sum(1 for r in readings if r.state == BREACHED)} BREACHED, "
            f"{sum(1 for r in readings if r.entry.on_rule is False)} OFF_RULE, {len(undated_e)} UNDATED entries"
            + (f" ({', '.join(undated_e)})" if undated_e else "")
            + f"; {sum(r.short for r in readings)} short TIMEOUT(s) under a smaller limit, not breaches"
            + f"; {undated_rows} budgeted row(s) carry no date and were not read")
    if bad:
        bad.sort(key=lambda r: (-r.hours, r.entry.gate))
        detail = ("CL-423's ruled trigger has fired (\"the first TIMEOUT under a three-times budget re-opens "
                  "CL-423\"), its cure is a fresh measurement, a ruled re-budget, or removal: "
                  + " | ".join(r.line() for r in bad) + tail)
        outcome = "AMBER"
    else:
        detail = "every budgeted gate holds its budget: no TIMEOUT since its recorded date" + tail
        outcome = "GREEN"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)


def budget_breach_receipt(run_on: str, repo_root: str = ".", shadow: bool = False,
                          budgets: Optional[Mapping[str, int]] = None,
                          source: Optional[str] = None) -> Tuple[CheckReceipt, List[Reading]]:
    """The nightly's question. `budgets` and `source` default to `release_gates` as it is at `repo_root`."""
    path = os.path.join(repo_root, RECORD_REL)
    if not os.path.exists(path):
        return _receipt(run_on, "SKIPPED", RECORD_REL, f"no verdict store at {RECORD_REL}: nothing to read"), []
    try:
        if budgets is None:
            from adaptive_apex.governance import release_gates as rg
            budgets = rg.GATE_BUDGETS_S
            first_day = rg.GATE_BUDGETS_MEASURED_ON
        else:
            first_day = "0000-00-00"
        if source is None:
            with open(os.path.join(repo_root, GATES_REL), encoding="utf-8") as fh:
                source = fh.read()
        rows = load_rows(path)
        readings, undated = read(entries(budgets, source, first_day), rows, run_on)
    except (OSError, ValueError, KeyError, TypeError) as e:
        return _receipt(run_on, "ERROR", RECORD_REL, f"the budgets or the verdict store could not be read: {e}"), []
    import dataclasses
    rec = receipt_from(run_on, readings, undated, shadow)
    rec = dataclasses.replace(rec, detail=rec.detail + machine_vote_tail(readings, repo_root, rows, run_on))
    return rec, readings


def machine_vote_tail(readings: Sequence[Reading], repo_root: str = ".", rows: Optional[Sequence[Mapping]] = None,
                      run_on: Optional[str] = None) -> str:
    """F257 / CL-1087 (PROVISIONAL R-CL1087-1), corrected by R-F257-V-1 (PROVISIONAL): the machine probe's latest
    reading against its baseline and, per BREACHED gate, `window_vote_line`. A reading for a person: it changes no
    outcome, budget or alarm, and a probe that cannot be read says so and is never an error of this question.
    Without `rows` (the verdict store) a breached gate reads NO VOTE by count. The old vote, a probe ratio against
    an overrun on the budget's own measurement, compared two machine states
    (research/R-F257-vote-reference-four-steps.md section 1) and is no longer printed."""
    try:
        from adaptive_apex.health import machine_probe as MP
        probe = MP.read(os.path.join(repo_root, MP.RECORD_REL))
        tail = " || " + MP.summary_line(probe)
        for x in readings:
            if x.state == BREACHED:
                tail += "; " + window_vote_line(x.entry.gate, rows or [], probe, x.entry.measured,
                                                x.entry.recorded_on, run_on or "9999-12-31")
        return tail
    except Exception as exc:                                    # noqa: BLE001 - a vote never breaks the question
        return f" || machine probe: not read ({type(exc).__name__})"


def window_vote_line(gate: str, rows: Sequence[Mapping], probe: Sequence[Mapping], measured: Optional[float],
                     measured_on: str, run_on: str, breached: bool = True) -> str:
    """F257 / R-F257-V-1 (PROVISIONAL): one breached gate's line, both operands on the probe's baseline window.

    `since baseline`: the gate's GREEN median after the window against its GREEN median inside it, with n per
    side, beside the probe's CPU and FILE ratios; the word is `machine_probe.window_vote`'s. A RED never enters a
    median. `vs measured`: the gate's GREEN median against the budget's recorded measurement, with its date and NO
    vote word, because no probe reading exists on the machine that measurement was taken on. "" when not breached."""
    from adaptive_apex.health import machine_probe as MP
    if not breached:
        return ""
    same = [p for p in probe if p.get("work") == MP.WORK_VERSION and p.get("cpu_s") and p.get("file_s")
            and str(p.get("run_on", "")) <= run_on]
    base = MP.baseline(same)
    green = [(_day(r), float(r["seconds"])) for r in rows if r.get("gate") == gate and r.get("verdict") == "GREEN"
             and r.get("seconds") is not None and _day(r) and _day(r) <= run_on]
    allg = [s for _, s in green]
    vs = (f"vs measured {statistics.median(allg) / measured:.2f}x ({measured:.0f} s, recorded {measured_on})"
          if allg and measured else "vs measured n/a")
    if base is None:
        return f"{gate}: {MP.FORMING}; {vs}"
    lo, hi = str(same[0].get("run_on")), str(base["through"])
    g_in = [s for d, s in green if lo <= d <= hi]
    g_after = [s for d, s in green if d > hi]
    last = same[-1]
    r = MP.ratios(last, base)
    slots = lambda p: int((p.get("load") or {}).get("slots_held") or 0)          # noqa: E731
    file_counts = slots(last) == statistics.median(slots(p) for p in same[:MP.BASELINE_N])
    word, g = MP.window_vote(g_in, g_after, r, file_counts)
    fpart = f"FILE {r['file']:.2f}x" if file_counts else f"FILE n/a (load {slots(last)} slots)"
    gpart = f"gate {g:.2f}x" if g is not None else "gate n/a"
    return (f"{gate}: {word} (since baseline {lo}..{hi}: {gpart}, GREEN n {len(g_in)}/{len(g_after)}; "
            f"CPU {r['cpu']:.2f}x, {fpart}); {vs}")


def vote_word(line: str) -> str:
    """The vote word of a `window_vote_line` ("" for no line)."""
    if not line or ": " not in line:
        return ""
    head = line.split(": ", 1)[1]
    for w in ("BASELINE FORMING", "NO VOTE", "STEADY", "MACHINE", "GATE"):
        if head.startswith(w):
            return w
    return ""
