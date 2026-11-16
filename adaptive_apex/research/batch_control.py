"""Weekly batch control of the creation judge's passes: BHY at q 0.05.

F176 / CL-697, session A3, 2026-11-16. RULED by Hussain (ledger note
f5c169cc under addendum 1231, *"yes with two conditions"*): *"each weekly
judged batch is controlled with BHY at q 0.05 (the procedure he ruled for
screen looks under addendum 481, positive dependence not being
established)"*. Research and simulation: `research/R-CL697-sample-size-and-
basket.md` §9. On planted worlds, an uncontrolled batch of 613 cells had
55-87% of its passes false. With WFR under BHY the batch FDR was at most 0.033.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
Each cell was judged alone at its own 5%, and a pass went to `bg_passes.jsonl`
at once, where about twenty readers act on it (paper intake, the holdout
discipline, the reports). Nothing controlled the false discoveries across
the week's judgements, which are one multiplicity family.

THE MECHANISM
=============
* **The judge.** A judgement whose doors all pass is written PENDING, to
  `PENDING_BASENAME`, not to the passes store. Every judged row carries
  `door_p`, the sample-size door's one-sided p = 1 - PSR(SR, 0) on the series
  the door read (`door_p`).
* **The week key** is `judged_on`, the date the judgement was made (the
  pass's own `run_on`); a row's own `run_on` is the cell's DATA date in
  continuous mode (`judged_week`).
* **The closer.** Once `run_on` is in a later ISO week, `close_due` closes
  every earlier week that holds a pending row, over ALL of that week's judged
  rows: pending and failed alike, each one a test of the same family. It uses
  `look_ledger.phase_end_control` (BHY, q 0.05). A row without `door_p` (a
  failure written before this build, or a door that could not be computed)
  enters m at p = 1 and is never a discovery. A pending row that is a BHY
  discovery is PROMOTED to the passes store. Otherwise it is REFUSED to the
  failures store, with `final_pass` False and the batch block saying why.
  The pending row stays where it is; its resolution names it by `batch_id`.
* **Until its week closes,** a pending row is read as a PASS by the holdout
  discipline (643 (1): no re-read), which is the conservative reading.
  `unresolved_pending` gives the readers the rows still open.

LEVEL: q = `look_ledger.PHASE_FDR_LEVEL` (0.05), the level Hussain ruled for
this batch in f5c169cc. ISO week: Monday to Sunday, by the judgement's own
`run_on` (S8: never the wall clock).

KNOWN LIMIT, stated so it is checkable: a row dated into a week already
closed (the continuous mode's per-cell date can lag) cannot reopen it.
Such a row joins the earliest week that closes next and is counted once in
that week's m (`batch_late_from` names its own week). The closed decision
stands. Until such a week closes, `close_due` reports the row as `late`.

Pure: the stores are passed in as rows and the writes are the caller's.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import look_ledger as ll

PENDING_BASENAME = "bg_pending.jsonl"
CONTROL_BASENAME = "bg_batch_control.jsonl"
#: R1 — BASIS: **ruled**, Hussain, ledger note f5c169cc ("BHY at q 0.05").
Q = ll.PHASE_FDR_LEVEL
PROCEDURE = "BHY (Benjamini & Yekutieli 2001, Thm 1.3), q 0.05, weekly"


class BatchControlMisuse(Exception):
    pass


def week_of(run_on: str) -> str:
    """ISO week of a YYYY-MM-DD date, as 'YYYY-Www'."""
    y, w, _ = dt.date.fromisoformat(str(run_on)[:10]).isocalendar()
    return f"{y}-W{w:02d}"


def door_p(*, sharpe: float, observations: int, skewness: float,
           kurtosis: float) -> Optional[float]:
    """One-sided p of the sample-size door: 1 - PSR(SR, 0). `sharpe` per
    observation and NON-excess kurtosis, as the judge's `sharpe`/`moments`
    give them. MinTRL <= n is identically p <= 0.05 at the door's 95%."""
    from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe
    if observations < 2:
        return None
    try:
        psr = probabilistic_sharpe(sharpe=sharpe, threshold=0.0,
                                   observations=observations,
                                   skewness=skewness, kurtosis=kurtosis)
    except Exception:                                   # noqa: BLE001
        return None
    if psr is None or math.isnan(psr):
        return None
    return min(1.0, max(0.0, 1.0 - float(psr)))


def judged_week(row: Mapping) -> str:
    """The ISO week a row was JUDGED in: `judged_on` (the pass's own date,
    stamped since this build), else `run_on` for a row written before it.
    `run_on` alone is the cell's DATA date in continuous mode and is not the
    batch's key (measured: 427 of 6,601 rows dated into an earlier week)."""
    return week_of(row.get("judged_on") or row["run_on"])


def resolved_ids(rows: Iterable[Mapping]) -> set:
    """`batch_id`s that already carry a batch resolution in a store."""
    return {r.get("batch_id") for r in rows
            if (r.get("batch_control") or {}).get("decision")}


def unresolved_pending(pending: Iterable[Mapping],
                       resolved: set) -> List[Mapping]:
    return [r for r in pending if r.get("batch_id") not in resolved]


@dataclass(frozen=True)
class WeekClose:
    week: str
    control: ll.PhaseControl
    promoted: Tuple[Mapping, ...]
    refused: Tuple[Mapping, ...]

    def record(self, *, closed_on: str) -> dict:
        c = self.control
        return {"week": self.week, "closed_on": closed_on,
                "procedure": PROCEDURE, "q": c.q, "m": c.m,
                "m_unscored": c.m_unscored, "c_m": c.c_m,
                "p_threshold": c.threshold,
                "promoted": [r["batch_id"] for r in self.promoted],
                "refused": [r["batch_id"] for r in self.refused],
                "bh_reading": list(c.bh_discoveries),
                "per_look_passes": c.per_look_passes,
                "ruling": "f5c169cc", "summary": c.summary()}


def _block(decision: str, week: str, c: ll.PhaseControl, p) -> dict:
    return {"decision": decision, "week": week, "procedure": PROCEDURE,
            "q": c.q, "m": c.m, "p": p, "p_threshold": c.threshold,
            "ruling": "f5c169cc"}


def close_week(week: str, pending: Sequence[Mapping],
               judged: Sequence[Mapping]) -> WeekClose:
    """BHY over one week. `pending` are its unresolved pending rows; `judged`
    are its other judged rows (the failures). Returns resolved COPIES:
    promoted rows keep `final_pass` True; refused rows get it False."""
    ids = set()
    looks = []
    for r in list(pending) + list(judged):
        bid = r.get("batch_id")
        if not bid or bid in ids:
            continue          # a row without identity cannot be resolved
        ids.add(bid)
        p = r.get("door_p")
        looks.append(ll.Look(trial_id=bid,
                             p_value=(None if p is None else float(p))))
    c = ll.phase_end_control(looks, phase=week, q=Q)
    disc = set(c.discoveries)
    promoted, refused = [], []
    for r in pending:
        row = dict(r)
        if r.get("batch_id") in disc:
            row["batch_control"] = _block("PROMOTED", week, c, r.get("door_p"))
            promoted.append(row)
        else:
            row["batch_control"] = _block("REFUSED", week, c, r.get("door_p"))
            row["final_pass_before_batch"] = row.get("final_pass")
            row["final_pass"] = False
            refused.append(row)
    return WeekClose(week, c, tuple(promoted), tuple(refused))


@dataclass(frozen=True)
class Due:
    closes: Tuple[WeekClose, ...]
    #: pending rows dated into a week already closed (cannot reopen it)
    late: Tuple[Mapping, ...]


def close_due(*, run_on: str, pending: Sequence[Mapping],
              passes: Sequence[Mapping], failures: Sequence[Mapping],
              controls: Sequence[Mapping]) -> Due:
    """Every week before `run_on`'s that holds an unresolved pending row,
    closed. `controls` are the earlier week records (`CONTROL_BASENAME`)."""
    resolved = resolved_ids(list(passes) + list(failures))
    open_rows = unresolved_pending(pending, resolved)
    closed_weeks = {c.get("week") for c in controls}
    now = week_of(run_on)
    by_week: dict = {}
    late = []
    for r in open_rows:
        w = judged_week(r)
        if w in closed_weeks:
            late.append(r)
        elif w < now:
            by_week.setdefault(w, []).append(r)
    closes = []
    if late and by_week:
        # a late row joins the earliest week now closing: tested once, in a
        # family it was judged beside, never left open and never dropped
        first = min(by_week)
        by_week[first] = by_week[first] + [dict(r, batch_late_from=judged_week(
            r)) for r in late]
        late = []
    for w in sorted(by_week):
        judged = [f for f in failures
                  if (f.get("judged_on") or f.get("run_on"))
                  and judged_week(f) == w
                  and not (f.get("batch_control") or {}).get("decision")]
        closes.append(close_week(w, by_week[w], judged))
    return Due(tuple(closes), tuple(late))
