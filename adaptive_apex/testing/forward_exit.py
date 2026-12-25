"""FORWARD EXIT — how a forward strategy leaves the Stage 1 evidence when no test can decide on it
(F50 / CL-1239, CL-1279, CL-1313; session A10, 2026-12-25).

Research: `research/R-CL1239-1-CL1279-1-forward-exit-four-steps.md` (READY on `tools/ask_readiness.py`,
pre-registration 544b3de3, results f6828786; gate `scripts/mc_cl1239_forward_exit.py`).

THE GAP (R3). The forward judge holds a strategy on which nothing can decide: T-R14's edge check read UNDECIDED
on 217 of 217 checks, T-R7 and T-R14 read NOT ASKABLE on 2,370 of 2,903 verdict rows (no F28 profile), and the
stop-out is unmeasured below its floor. A hold has no horizon, so a strategy nobody can judge counts as Stage 1
paper evidence for as long as it runs, and no record says it cannot be judged.

WHAT THIS RECORDS, on every verdict row, under `evidence.exit`:
  * ``state`` EVIDENCE (a channel can decide), PENDING (inside two months of its verdict of record) or FUTILE
    (two months passed and no channel can decide). FUTILE is "no claim either way" (the always-valid and trial
    literature's capped outcome: Johari, Pekelis & Walsh; Asikanius et al.), never "edge absent".
  * ``stage1_evidence`` False when FUTILE, with the reason; a re-validation is ``owed``: a fresh creation pass
    whose held-out window starts strictly after the verdict of record (addendum 643 (1): no reused holdout),
    which records a profile and a creation limit.
  * ``sequential`` (CL-1313): the strategy's own NET paper return per bar, in non-overlapping 5-bar blocks,
    against Robbins' normal-mixture boundary (`containment.uniform_half_width`, the mixture SPRT in
    confidence-sequence form): PRESENT / ABSENT / UNDECIDED against 0. It is the one reading that applies to a
    buy-and-hold leg. Its power is measured and LOW: ABSENT on a Sharpe -2 edge in 8-13% of one-year paths
    (gate I3, RED), never a false ABSENT on Sharpe 1-2 (I2), so it is a RECORD and decides nothing.

WHAT IT DOES NOT DO. It retires, demotes and promotes nothing; T1 paper keeps stepping (T-R15); no verdict and
no door reads it (``gates`` False). Whether a reader of the Stage 1 evidence honours ``stage1_evidence`` is that
reader's act, and the re-validation PASS is not built (no re-entry pass exists for a forward strategy).

PROVISIONAL (R-CL1239-1 and R-CL1279-1, self-resolved, routed to amos-assistant): the two-month horizon is
Hussain's figure for the maturation wait (ledger addendum 1994, R-CL1137-1, "i dont wanna wait more than 2
months"), applied here by analogy; the 5-bar block is chosen a priori (one trading week, against serial
dependence; the record says so).

DETERMINISM: pure functions of the record, the dates and the path given; no clock, no randomness.
"""
from __future__ import annotations

import datetime as _dt
import math
from typing import Mapping, Optional, Sequence

#: PROVISIONAL (R-CL1239-1): addendum 1994's two-month cap, by analogy.
FUTILE_AFTER_MONTHS = 2
#: A priori: one trading week of bars per block (record only).
BLOCK_BARS = 5
EVIDENCE, PENDING, FUTILE = "EVIDENCE", "PENDING", "FUTILE"
PROVISIONAL = ("R-CL1239-1 / R-CL1279-1 PROVISIONAL (self-resolved 2026-12-25, session A10): two months from "
               "the verdict of record, addendum 1994's figure by analogy; "
               "research/R-CL1239-1-CL1279-1-forward-exit-four-steps.md")


def futile_on(verdict_of_record: Optional[str]) -> Optional[str]:
    """The day two calendar months after the verdict of record (the day clamped to the month's length)."""
    try:
        d = _dt.date.fromisoformat(str(verdict_of_record)[:10])
    except (TypeError, ValueError):
        return None
    m = d.month - 1 + FUTILE_AFTER_MONTHS
    y, m = d.year + m // 12, m % 12 + 1
    last = (_dt.date(y + (m == 12), m % 12 + 1, 1) - _dt.timedelta(days=1)).day
    return _dt.date(y, m, min(d.day, last)).isoformat()


def deciding_channel(rec: Mapping) -> Optional[str]:
    """The channel that can decide on this strategy today, or None.

    T-R7 decides when a dial lesson is open (its `asked` reading counts them); T-R14 when the edge check read
    PRESENT or ABSENT; the stop-out when it is measured against a recorded or re-fitted limit. A verdict that
    already acted (demote or retire) decided."""
    if rec.get("verdict") in ("demote", "retire"):
        return f"verdict {rec.get('verdict')}"
    t_r7 = str((rec.get("asked") or {}).get("t_r7", ""))
    if t_r7[:1].isdigit() and not t_r7.startswith("0 "):
        return "T-R7: a dial lesson is open"
    edge = rec.get("edge_check") or {}
    if edge.get("state") in ("PRESENT", "ABSENT"):
        return f"T-R14: edge check {edge.get('state')}"
    so = rec.get("stopout") or {}
    if so.get("status") == "measured" and isinstance(so.get("limit"), (int, float)):
        return "stop-out: measured against a limit"
    return None


def sequential_reading(equity: Sequence[float], *, block: int = BLOCK_BARS) -> dict:
    """CL-1313: an anytime-valid reading of the net paper return per bar. Record only."""
    from adaptive_apex.testing.containment import ALPHA, RHO_TUNE_N, uniform_half_width
    eq = [float(x) for x in equity if isinstance(x, (int, float)) and not isinstance(x, bool)]
    rets = [eq[i] / eq[i - 1] - 1.0 for i in range(1, len(eq)) if eq[i - 1] > 0]
    k = len(rets) // block
    base = {"blocks": k, "block_bars": block, "gates": False,
            "basis": (f"non-overlapping {block}-bar block means of the net paper return against Robbins' "
                      f"normal-mixture boundary, rho 1/{RHO_TUNE_N}, alpha {ALPHA} (containment."
                      "uniform_half_width; Howard et al. 2021, the mixture SPRT of Johari et al.); record only: "
                      "measured power ABSENT on Sharpe -2 in 8-13% of one-year paths (gate I3)")}
    if k < 2:
        return dict(base, state="UNDECIDED", mean=None, half_width=None,
                    reason=f"{k} block(s) of {block} bars: no variance")
    means = [sum(rets[i * block:(i + 1) * block]) / block for i in range(k)]
    m = sum(means) / k
    var = sum((x - m) ** 2 for x in means) / (k - 1)
    hw = uniform_half_width(var, k)
    state = "PRESENT" if m - hw > 0 else ("ABSENT" if m + hw < 0 else "UNDECIDED")
    return dict(base, state=state, mean=m, half_width=hw if math.isfinite(hw) else None, reason="")


def exit_record(rec: Mapping, *, verdict_of_record: Optional[str], on: str,
                equity: Sequence[float] = ()) -> dict:
    """The `evidence.exit` block for one strategy's verdict row. Pure; gates nothing."""
    channel = deciding_channel(rec)
    due = futile_on(verdict_of_record)
    out = {"verdict_of_record": verdict_of_record, "futile_on": due, "decided_by": channel,
           "sequential": sequential_reading(equity), "gates": False, "provisional": PROVISIONAL}
    if channel is not None:
        return dict(out, state=EVIDENCE, stage1_evidence=True, owed=None,
                    reason=f"a channel can decide ({channel})")
    if due is not None and str(on) < due:
        return dict(out, state=PENDING, stage1_evidence=True, owed=None,
                    reason=f"no channel can decide yet; inside two months of the verdict of record (until {due})")
    why = ("no verdict of record on the passes ledger, so no window can be counted"
           if due is None else f"no channel could decide by {due}, two months after the verdict of record")
    return dict(out, state=FUTILE, stage1_evidence=False,
                owed=("re-validation: a fresh creation pass whose held-out window starts strictly after "
                      f"{verdict_of_record or 'the verdict of record'} (addendum 643 (1)), recording an F28 "
                      "profile and an R-CL-16 creation limit; a counted trial of that pass"),
                reason=f"FUTILE, no claim either way: {why}; never retired on it (R-F50-3)")
