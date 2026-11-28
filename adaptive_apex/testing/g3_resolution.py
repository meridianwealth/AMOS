"""The g3 resolution seam — item 13 part C, absorbed into item 14 S2
(addendum 304), built 2026-09-18. Edge T2 of the audit: "post-test
outcomes feed judge g3 threshold evidence".

THE GAP, NAMED (R3; addendum 301: "Apex predicts, and never checks").
`g3` — predicted retention, out-of-sample over in-sample — is computed at
every creation judgement and written to a pass row. NOTHING had ever
compared it to what the strategy went on to do in paper. What the system
did in the gap's absence: carried a prediction column nobody scored, so
the g3 threshold ruling (v21 R-CL-13) could never receive its evidence.

THE MECHANISM. Every tester cycle rebuilds the EXISTING
`runtime.prediction_ledger.PredictionLedger` from the stores — it is
in-memory by design and the tester daemon restarts on any watched-code
change, so nothing is kept in a process — registers every pass row's g3
under the strategy id, and resolves each one whose horizon has arrived
against the paper outcome. The comparison is LIKE-FOR-LIKE on the
denominator item 13B persisted for exactly this purpose:

    predicted = g3 = g3_out_of_sample / g3_in_sample
    actual    = mean paper daily net return over the horizon / g3_in_sample

so both are a ratio of mean daily net returns to the SAME in-sample mean.
(Addendum 301 arm 4 refuted the naive seam — paper Sharpe x 0.5 over the
creation score — as comparing two different quantities; this is why 13B
persisted the denominator.) A pass row without `g3_in_sample` (the twelve
pre-13B rows) resolves at its horizon with `scored=False` and the reason
— a RECORDED failure to score, which the ledger distinguishes from a
prediction that never resolved.

THE TICK. The tester has no integer tick; the monotone quantity is the
count of that strategy's own T1 period rows since admission. A prediction
is due when that count reaches HORIZON_PERIODS. HORIZON_PERIODS = 63,
CHOSEN A PRIORI and UNRULED: one quarter of trading days, the same cadence
as the phase calendar, above `paper_running_score`'s 20-point floor and
g4's 60-shared-date floor.

THE RECORD. Ruling 1 of the ledger: the record shows resolutions only.
The durable record is `data/forward/g3_resolutions.jsonl`, append-only,
idempotent by prediction id. Addendum 301 said part C "builds no new
store — the ledger, the scorer, the router and the lesson ledger all
exist"; that was true of the ledger and false of its RECORD, which the
in-memory ledger cannot keep across a restart. Dated note carried here
and in the addendum.

SCORING. The ledger's scorer (`scenarios/prediction_scoring.score`) scores
K2 decision routes, not a scalar retention; it is passed as None, which
the ledger documents as "honest rather than a silent zero". The row
carries predicted, actual and their shortfall — the comparison v21's
`walk_forward_learning` node asks for — and no score value.

DETERMINISM: no clock; dates ride on the rows. No randomness.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.prediction_ledger import PredictionLedger
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

HORIZON_PERIODS = 63
HORIZON_BASIS = ("63 T1 periods, chosen a priori, UNRULED: one quarter of "
                 "trading days; above the 20-point score floor and g4's "
                 "60-date floor")


def _num(v) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def paper_daily_returns(state_rows: Sequence[Mapping], strategy_id: str
                        ) -> List[Tuple[str, float]]:
    """(date, return) from the paper equity path. Legs are averaged per
    date (R-CL-26's equal-weight aggregate), so a multi-leg strategy yields
    one path.

    [Dated correction, 2026-10-07, `L12 CR-FORWARD-EXPOSURE` (CL-08): this
    averaged every ROW of a date across legs, so a leg with more cycle
    snapshots on a date outweighed its sibling — "equal-weight" only when
    every leg ran the same number of cycles. Latent: every registered
    strategy has one leg. It now delegates to `forward_exposure.bar_returns`,
    which collapses each leg to one value per bar FIRST and reads the bars
    inside a multi-bar step; for a one-leg strategy whose steps each saw at
    most one bar the result is identical.]"""
    from adaptive_apex.testing.forward_exposure import bar_returns
    return bar_returns(state_rows, strategy_id)


def registers(row: Mapping) -> bool:
    """Does the ledger register this pass row's g3 prediction? A final pass
    carrying a numeric `g3` (the shape `judge.g3_persisted_fields` defines).

    F127 / CL-495: THE predicate, read by `build_ledger` and by
    `health.milestone_score.read_prl_trail`, which counted every pass row as
    due and so would have read NOT_MET for good once a hold-premium pass (no
    `g3`) reached the horizon. One owner, so "due" can never name a strategy
    this ledger cannot resolve."""
    return bool(row.get("final_pass")) and _num(row.get("g3")) is not None


def build_ledger(pass_rows: Sequence[Mapping], *, recorded_ids: set,
                 horizon: int = HORIZON_PERIODS) -> Tuple[PredictionLedger, dict]:
    """Register every final pass not already on the record."""
    ledger = PredictionLedger(CandidateLedger(), scorer=None)
    report = {"registered": 0, "already_recorded": 0, "no_g3": []}
    for r in pass_rows:
        if not r.get("final_pass"):
            continue
        sid = str(r.get("strategy_id"))
        if sid in recorded_ids:
            report["already_recorded"] += 1
            continue
        if not registers(r):            # final_pass held above: no g3
            report["no_g3"].append(sid)
            continue
        ledger.register(prediction_id=sid, instrument=str(r.get("instrument")),
                        registered_at=str(r.get("run_on")), horizon_tick=horizon)
        report["registered"] += 1
    return ledger, report


def resolve_due(ledger: PredictionLedger, *, pass_rows: Sequence[Mapping],
                period_counts: Mapping[str, int],
                state_rows: Sequence[Mapping], on: str) -> List[dict]:
    """Resolve every registered prediction whose period count has reached
    its horizon; return the rows for the record."""
    by_id = {str(r.get("strategy_id")): r for r in pass_rows}
    out: List[dict] = []
    for pid in ledger.registered_ids():
        cur = ledger.current(pid)
        tick = int(period_counts.get(pid, 0))
        if cur is None or cur.terminal or tick < cur.horizon_tick:
            continue
        row = by_id[pid]
        predicted = _num(row.get("g3"))
        denom = _num(row.get("g3_in_sample"))
        rets = paper_daily_returns(state_rows, pid)[:cur.horizon_tick]
        actual = None
        scored = False
        if denom is None:
            why = ("denominator g3_in_sample not persisted on the pass row "
                   "(pre-13B); the ratio cannot be formed like-for-like")
        elif denom == 0:
            why = "g3_in_sample is 0.0: a ratio over it is not a retention"
        elif len(rets) < cur.horizon_tick:
            why = (f"{len(rets)} paper daily returns < horizon "
                   f"{cur.horizon_tick} (periods counted {tick})")
        else:
            mean_paper = sum(r for _, r in rets) / len(rets)
            actual = mean_paper / denom
            scored = True
            why = ""
        ledger.resolve(pid, resolved_at=on, tick=tick, scored=scored,
                       prediction=predicted, actual=actual)
        out.append({
            "prediction_id": pid, "instrument": cur.instrument,
            "family": row.get("family"),
            "registered_at": cur.registered_at, "resolved_at": on,
            "tick": tick, "horizon_tick": cur.horizon_tick,
            "scored": scored, "predicted_retention": predicted,
            "actual_retention": actual,
            "shortfall": ((predicted - actual)
                          if (scored and predicted is not None) else None),
            "note": why,
            "basis": ("predicted = g3 (OOS mean / IS mean at judgement); "
                      "actual = mean paper daily net return over the horizon "
                      "/ the SAME g3_in_sample (13B); " + HORIZON_BASIS),
        })
    return out


def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    rows = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def step(repo, *, on: str, record_path=None) -> dict:
    """One tester cycle's act: rebuild, register, resolve what is due,
    append the resolutions to the record. Returns the report."""
    repo = Path(repo)
    record = Path(record_path or repo / "data" / "forward" / "g3_resolutions.jsonl")
    recorded = {r.get("prediction_id") for r in _jsonl(record)}
    passes = _jsonl(repo / "data" / "loop_state" / "bg_passes.jsonl")
    tel = _jsonl(repo / "data" / "tester" / "telemetry.jsonl")
    # DEFECT FOUND BY THE FIRST DRY RUN, KEPT AS A NOTE: the tick was first
    # the COUNT of period rows, and T1 appends one per hourly cycle — 7 of
    # 12 predictions read as due on a 15-data-day paper record. The tick is
    # the number of DISTINCT period_end dates, which is what "periods" means.
    ends: Dict[str, set] = {}
    for r in tel:
        if r.get("shape") == "period":
            ends.setdefault(str(r.get("strategy_id")), set()).add(str(r.get("period_end")))
    counts: Dict[str, int] = {k: len(v) for k, v in ends.items()}
    state = _jsonl(repo / "data" / "tester" / "t1_state.jsonl")
    ledger, report = build_ledger(passes, recorded_ids=recorded)
    rows = resolve_due(ledger, pass_rows=passes, period_counts=counts,
                       state_rows=state, on=on)
    if rows:
        record.parent.mkdir(parents=True, exist_ok=True)
        with open_append(record, "a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
    report["resolved_this_cycle"] = len(rows)
    report["outstanding"] = {p.prediction_id: {
        "periods": int(counts.get(p.prediction_id, 0)),
        "horizon": p.horizon_tick} for p in ledger.unresolved()}
    report["record_path"] = str(record)
    return report


def shortfalls_by_family(record_rows: Sequence[Mapping]) -> Dict[str, dict]:
    """Per family: n scored resolutions and the mean predicted-minus-actual.
    Edge C8's input (retention shortfall -> pilot sizing revisited)."""
    acc: Dict[str, List[float]] = {}
    unscored: Dict[str, int] = {}
    for r in record_rows:
        fam = str(r.get("family"))
        s = _num(r.get("shortfall"))
        if r.get("scored") and s is not None:
            acc.setdefault(fam, []).append(s)
        else:
            unscored[fam] = unscored.get(fam, 0) + 1
    out = {}
    for fam in set(acc) | set(unscored):
        xs = acc.get(fam, [])
        out[fam] = {"n_scored": len(xs),
                    "mean_shortfall": (sum(xs) / len(xs)) if xs else None,
                    "n_unscored": unscored.get(fam, 0)}
    return out
