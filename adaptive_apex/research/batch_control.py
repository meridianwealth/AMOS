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

~~KNOWN LIMIT, stated so it is checkable: a row dated into a week already
closed (the continuous mode's per-cell date can lag) cannot reopen it.
Such a row joins the earliest week that closes next and is counted once in
that week's m (`batch_late_from` names its own week). The closed decision
stands. Until such a week closes, `close_due` reports the row as `late`.~~
*(Struck 2026-11-17, session A3: provisional (b) of addendum 1251, SENT BACK
and replaced by the ruling below.)*

LATE ROWS: QUARANTINE (CL-697 condition (b) and CL-759; RATIFIED by Hussain,
"yes", ledger note 389323d5): *"A judgement dated into a closed week is never
evidence; the cell is judged once afresh as an ordinary on-time row in the
next live week."* `close_due` resolves every row judged into an already
closed week, pending or failed alike, at once:
  * a late PENDING row becomes `REFUSED_LATE` (`final_pass` False) and is
    never promoted;
  * no late row enters any week's m, so whether it passed cannot decide
    whether it is counted (CL-759: a late FAILED row was counted nowhere,
    while a late PENDING row joined the next family, a selection on p);
  * every late row is named once in a quarantine record (`quarantine_record`,
    written beside the week records), so each one is accounted for;
  * its cell goes on the re-judge list (`rejudge`), linked by the late row's
    `batch_id`, for one fresh judgement as an ordinary on-time row.
The measured live rate is 0: under the `judged_on` key only a one-shot rerun
with a past `--run-on` produces a late row (the research note, 2026-11-17).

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
REFUSED_LATE = "REFUSED_LATE"
#: R1 — BASIS: **ruled**, Hussain, ledger note 389323d5 (QUARANTINE).
QUARANTINE_RULING = "389323d5"
REJUDGE_BASENAME = "bg_rejudge.jsonl"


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


# ------------------------------------------------- door_p's measured tail error
#: F340 / CL-1346, session A1, 2026-12-14. R-CL1346-1, E3, PROVISIONAL (built under
#: the dispatcher's ruling-held route, ledger 0766b79b; for Hussain's ruling via
#: amos-assistant; overturn = revert). Research, pre-registration and gate:
#: `research/R-CL1346-1-door-p-tail.md` (session A2; prereg eebb71a0, gate
#: `scripts/mc_r_cl1346_1_door_tail.py` 200345c1, AMBER: E3 adopted on both seeds).
#:
#: THE GAP (R3): BY 2001 needs each null p super-uniform. door_p (1 - PSR, the
#: normal approximation) was measured on the estate's own door series to reject a
#: true null 27.7 times too often at 2e-5 on daily cells (5.5 intraday), BHY's
#: rank-1 bar in this estate's weeks; no measured p was both valid and powerful.
#: Today a closed week reads "BHY at q 0.05" and nothing says its level is not 0.05.
#:
#: THE MECHANISM: door_p and the decision are kept. Each week record carries
#: `door_p_tail`: the measured over-rejection of each frequency group present at the
#: week's rank-1 bar q / (m c(m)), the look-weighted factor and `effective_q` =
#: q x factor (the a-priori scaling of R-CL1346-1 section 3: a factor-c
#: anti-conservative null p inflates BY's bound by about c; NOT cited). A PROMOTED
#: row's block carries the same reading at its own p, so a reader of a pass sees how
#: far its discovery rests on the miscalibrated tail. Outside the measured alphas the
#: reading is UNMEASURED (R4 clause (c): no bound is implied) and names the nearest
#: measured point; the effective level is then None, never a number.
#:
#: R1 — BASIS: **derived from data**: the kept gate run
#: `research/cl1346_runs/mc_r_cl1346_1_run.txt`, door_p (row A), store null (CBB L 20,
#: 50,000 draws per cell; 121 daily and 136 intraday cells of the 274 judged rows of
#: 2026-11-19 to 2026-12-10). Each figure is the LARGER of the two seeds' readings
#: (1346 fixed, 20261210 fresh): (alpha, ratio, cell-bootstrap 97.5% upper). Pinned to
#: the run text by tests/test_cl1346_door_p_tail_record.py. Group: `interval` "1d" is
#: daily, any other interval intraday, as the gate split them; a row with no interval
#: is read as daily, the group with the larger measured error.
TAIL_RULING = "R-CL1346-1"
TAIL_CALIBRATION_RUN = "research/cl1346_runs/mc_r_cl1346_1_run.txt"
TAIL_CALIBRATION = {
    "daily": ((1e-2, 1.19, 1.41), (1e-3, 2.45, 3.93), (1e-4, 8.90, 19.30),
              (2e-5, 27.73, 68.67)),
    "intraday": ((1e-2, 0.99, 1.13), (1e-3, 1.54, 1.88), (1e-4, 3.10, 4.06),
                 (2e-5, 5.61, 7.48)),
}


def tail_group(row: Mapping) -> str:
    """'daily' or 'intraday', as the gate split its cells."""
    iv = row.get("interval")
    return "daily" if iv in (None, "", "1d") else "intraday"


def tail_reading(alpha: Optional[float], group: str) -> dict:
    """door_p's measured over-rejection (observed / nominal) at `alpha`.

    Log-log interpolation between the measured alphas (the measured ratios rise
    monotonically as alpha falls in every row of the run). Outside [2e-5, 1e-2] the
    reading is UNMEASURED: ratio and upper are None and the nearest measured point is
    named, which is not a bound on the error (R4 (c))."""
    pts = sorted(TAIL_CALIBRATION[group])                  # ascending alpha
    out = {"group": group, "alpha": alpha, "measured": False, "ratio": None,
           "upper": None, "ruling": TAIL_RULING, "basis": TAIL_CALIBRATION_RUN}
    if alpha is None or not alpha > 0:
        return out
    lo, hi = pts[0], pts[-1]
    if alpha < lo[0] or alpha > hi[0]:
        near = lo if alpha < lo[0] else hi
        out.update(nearest_alpha=near[0], nearest_ratio=near[1],
                   nearest_upper=near[2])
        return out
    for (a0, r0, u0), (a1, r1, u1) in zip(pts, pts[1:]):
        if a0 <= alpha <= a1:
            t = (math.log(alpha) - math.log(a0)) / (math.log(a1) - math.log(a0))
            lerp = lambda x, y: math.exp(math.log(x) + t * (math.log(y) - math.log(x)))  # noqa: E731
            out.update(measured=True, ratio=lerp(r0, r1), upper=lerp(u0, u1))
            return out
    return out                                             # unreachable


def week_tail(c: ll.PhaseControl, looks_by_group: Mapping[str, int]) -> dict:
    """The week's reading at its rank-1 bar, per group present and combined."""
    bar = ll.bhy_power_floor(c.m, q=c.q) if c.m else None
    groups = {}
    for g in sorted(looks_by_group):
        if looks_by_group[g]:
            groups[g] = {**tail_reading(bar, g), "looks": looks_by_group[g]}
    n = sum(x["looks"] for x in groups.values())
    measured = bool(groups) and all(x["measured"] for x in groups.values())
    factor = (sum(x["ratio"] * x["looks"] for x in groups.values()) / n
              if measured else None)
    factor_upper = max(x["upper"] for x in groups.values()) if measured else None
    if measured:
        reading = (f"door_p over-rejects a true null {factor:.1f}x at this week's rank-1 "
                   f"bar {bar:.2e} (measured; upper {factor_upper:.1f}x): the effective "
                   f"level is about {c.q * factor:.2f}, not q {c.q}")
    else:
        reading = (f"door_p's tail error at this week's rank-1 bar "
                   f"{'none' if bar is None else f'{bar:.2e}'} is UNMEASURED (outside "
                   f"the gate's alphas 2e-5 to 1e-2): no bound on the effective level "
                   f"is implied")
    return {"bar": bar, "groups": groups, "factor": factor,
            "factor_upper": factor_upper,
            "effective_q": None if factor is None else c.q * factor,
            "effective_q_upper": None if factor_upper is None else c.q * factor_upper,
            "scaling": "a priori: BY's bound scales by about the anti-conservative "
                       "factor (R-CL1346-1 section 3, not cited)",
            "reading": reading, "ruling": TAIL_RULING, "provisional": True,
            "basis": TAIL_CALIBRATION_RUN}


@dataclass(frozen=True)
class WeekClose:
    week: str
    control: ll.PhaseControl
    promoted: Tuple[Mapping, ...]
    refused: Tuple[Mapping, ...]
    #: door_p's measured tail error at the week's rank-1 bar (R-CL1346-1, E3)
    tail: Optional[dict] = None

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
                "door_p_tail": self.tail,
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
    by_group: dict = {}
    for r in list(pending) + list(judged):
        bid = r.get("batch_id")
        if not bid or bid in ids:
            continue          # a row without identity cannot be resolved
        ids.add(bid)
        g = tail_group(r)
        by_group[g] = by_group.get(g, 0) + 1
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
            p = r.get("door_p")
            row["batch_control"]["door_p_tail"] = tail_reading(
                None if p is None else float(p), tail_group(r))
            promoted.append(row)
        else:
            row["batch_control"] = _block("REFUSED", week, c, r.get("door_p"))
            row["final_pass_before_batch"] = row.get("final_pass")
            row["final_pass"] = False
            refused.append(row)
    return WeekClose(week, c, tuple(promoted), tuple(refused),
                     week_tail(c, by_group))


@dataclass(frozen=True)
class Due:
    closes: Tuple[WeekClose, ...]
    #: ~~pending rows dated into a week already closed~~ always empty since
    #: QUARANTINE (389323d5): a late row is resolved at once, never left open
    late: Tuple[Mapping, ...]
    #: late PENDING rows resolved REFUSED_LATE (copies, for the failures store)
    quarantined: Tuple[Mapping, ...] = ()
    #: one record naming every newly quarantined batch_id, or None
    quarantine_record: Optional[dict] = None
    #: the cells to judge once afresh, one per quarantined row
    rejudge: Tuple[Mapping, ...] = ()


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
    # QUARANTINE (389323d5): every row judged into a closed week, pending or
    # failed, is never evidence and joins no m; each is named once.
    already = set()
    for c in controls:
        already.update(c.get("quarantined") or ())
    late_fail = [f for f in failures
                 if (f.get("judged_on") or f.get("run_on"))
                 and judged_week(f) in closed_weeks
                 and not (f.get("batch_control") or {}).get("decision")
                 and f.get("batch_id")]
    quarantined, named, rejudge = [], [], []
    for r in late + late_fail:
        bid = r.get("batch_id")
        if not bid or bid in already or bid in named:
            continue
        named.append(bid)
        if r in late:
            row = dict(r)
            row["batch_control"] = {"decision": REFUSED_LATE, "week": judged_week(r),
                                    "procedure": PROCEDURE, "m": None,
                                    "p": r.get("door_p"),
                                    "ruling": QUARANTINE_RULING}
            row["final_pass_before_batch"] = row.get("final_pass")
            row["final_pass"] = False
            quarantined.append(row)
        rejudge.append({"late_batch_id": bid, "judged_week": judged_week(r),
                        "strategy_id": r.get("strategy_id"),
                        "instrument": r.get("instrument"),
                        "interval": r.get("interval"),
                        "family": r.get("family"), "requested_on": run_on,
                        "ruling": QUARANTINE_RULING})
    qrec = ({"kind": "quarantine", "closed_on": run_on, "quarantined": named,
             "ruling": QUARANTINE_RULING} if named else None)
    late = []
    closes = []
    for w in sorted(by_week):
        judged = [f for f in failures
                  if (f.get("judged_on") or f.get("run_on"))
                  and judged_week(f) == w
                  and not (f.get("batch_control") or {}).get("decision")]
        closes.append(close_week(w, by_week[w], judged))
    return Due(tuple(closes), tuple(late), tuple(quarantined), qrec,
               tuple(rejudge))


# ------------------------------------------- passes judged before the control
#: F176 / CL-1184, session A3, 2026-12-10. R-CL1184-1, PROVISIONAL (self-resolved under
#: addendum 718, for Hussain's confirm via amos-assistant; overturn = revert). Research and
#: gate: `research/R-CL1184-pre-control-passes.md` (pre-registration 59713b7c, gate
#: `scripts/mc_r_cl1184_1_retro.py`, GREEN on seeds 1184 and 20261210).
#:
#: THE GAP (R3): every pass written to the passes store before this module existed (all 57
#: rows on 2026-12-10, 14 of them in the paper registry) was never in any week `close_due`
#: closes, and nothing on the promotion path re-reads a pass after admission, so those passes
#: read as controlled everywhere. THE RULING APPLIED: f5c169cc's weekly BHY, closed
#: retroactively on the record as it stands; a pass that never recorded `door_p` enters at
#: p = 1 (the rule this module already applies to such failures), so it is REFUSED as
#: creation evidence. A recorded or replayed p is CARRIED (`p`) and never decides. The
#: refusal reaches T2 through `hold_reason` (`scripts/t2_live_run.py` `batch_control_hold`):
#: a hold at T1, the paper book kept. Leaving the paper book is a `config/void_evidence.yaml`
#: entry, Hussain's act, and is not made here.
#:
#: The key is the pass row's own block: only a `PROMOTED` decision (written by `close_week`)
#: is a controlled pass. Fail-closed: any other block, or none, is PRE_CONTROL.
PRE_CONTROL_RULING = "R-CL1184-1"
CONTROLLED = "CONTROLLED"
PRE_CONTROL = "PRE_CONTROL"


def pass_control_state(row: Mapping) -> dict:
    """The batch-control state of one creation pass row."""
    bc = row.get("batch_control") or {}
    if bc.get("decision") == "PROMOTED":
        return {"state": CONTROLLED, "week": bc.get("week"), "p": bc.get("p"),
                "ruling": bc.get("ruling")}
    return {"state": PRE_CONTROL, "decision": "REFUSED", "p": row.get("door_p"),
            "p_entered": 1.0, "week": judged_week(row) if row.get("run_on") else None,
            "procedure": PROCEDURE, "ruling": PRE_CONTROL_RULING}


def hold_reason(row: Mapping) -> Optional[str]:
    """Why a strategy standing on this pass is held at T1, or None when it is controlled."""
    st = pass_control_state(row)
    if st["state"] == CONTROLLED:
        return None
    return (f"holding at T1: its creation pass ({row.get('batch_id')}, judged week "
            f"{st['week']}) was never put through the weekly batch control (BHY q {Q}, "
            f"f5c169cc); closed retroactively with no door_p recorded, it enters at p = 1 and "
            f"is REFUSED as creation evidence (CL-1184, {PRE_CONTROL_RULING} PROVISIONAL)")


# ---------------------------------------------------------- the re-judge list
#: F176 / CL-697 part 2: the kind of the row that consumes a re-judge entry.
#: A listed row has no `kind`; an admission row says ADMITTED and names the
#: late batch_id it consumed, so each entry is admitted ONCE (389323d5).
ADMITTED = "admitted"


def open_rejudges(rows: Iterable[Mapping]) -> dict:
    """{(instrument, interval, family): late_batch_id} — the cells on the
    re-judge list (`REJUDGE_BASENAME`) not yet admitted, in list order.

    One entry per cell at a time: a cell listed twice (two late looks) is
    admitted for its first open entry, and for the next once that is
    consumed. Why the loop reads this and does not wait for the cell's data
    to advance: measured 2026-11-17 on the live stores, 1,061 of 3,964 cells
    were ever judged twice and 3,156 not in the 14 days before the newest
    judgement, so a natural re-judgement is not guaranteed (R-CL697)."""
    rows = list(rows)
    used = {r.get("late_batch_id") for r in rows if r.get("kind") == ADMITTED}
    out: dict = {}
    for r in rows:
        if r.get("kind") or not r.get("late_batch_id"):
            continue
        if r["late_batch_id"] in used:
            continue
        key = (r.get("instrument"), r.get("interval") or "1d", r.get("family"))
        out.setdefault(key, r["late_batch_id"])
    return out


def rejudge_cell_key(cell: str, late_batch_id: str) -> str:
    """The admission's own cell key: neither the late look's key nor the
    continuous re-ask gate's dated keys can be in the done set under it."""
    return f"{cell}|rejudge-{late_batch_id}"


REJUDGE_TOKEN = "|rejudge-"


def asked_date(key: str) -> Optional[str]:
    """The date a done cell key was ASKED on, or None when it carries none.

    CL-838 (K14, F176): the continuous re-ask gate read the LAST `|` token as
    the date, so an admission key `<cell>|rejudge-<id>` read "rejudge-<id>",
    which sorts above every bar date, and the base was never re-asked. The
    admission is "an ordinary on-time judgement" (389323d5), so it counts as an
    ask on its own cell's data date: the suffix is stripped first. Any token
    that is not date-shaped (four digits, a dash) is never read as a date."""
    k = str(key or "")
    i = k.find(REJUDGE_TOKEN)
    if i >= 0:
        k = k[:i]
    if "|" not in k:
        return None
    last = k.rsplit("|", 1)[1]
    if len(last) >= 10 and last[:4].isdigit() and last[4] == "-":
        return last
    return None


def admitted_row(*, late_batch_id: str, cell: str, run_on: str) -> dict:
    """The row that consumes a re-judge entry, written when the cell RUNS."""
    return {"kind": ADMITTED, "late_batch_id": late_batch_id, "cell": cell,
            "admitted_on": run_on, "ruling": QUARANTINE_RULING}
