"""I14 HC-DRILL-REAL — the mutation drill runs the REAL data gate and
reports per station.

THE GAP, NAMED BEFORE THE BUILD (R3). The nightly's CORRECT step drilled
`_toy_gate`, seven `if`s written into the runner on 2026-09-04 that catch
exactly the seven planted defects by their planted field names, and filed
the result as component 17's verdict — "Data gate: all planted defects
caught and attributed", every night, about a gate no loop runs. The real
gate, `adaptive_apex/research/data_gate.evaluate` (station 1 of the
creation loop, pure, no I/O), was never drilled.

WHAT THIS DOES. An adapter turns the drill's frame into the real gate's
arguments exactly as the creation loop builds them (the loop's own
provenance wording, bar size, turnover floor and the ruled 30-trade
minimum with its basis) and runs `mutation_drill` against it. The gate's
answer per planted defect is reported in the gate's own vocabulary:

  REFUSED   a HARD check failed — the gate said not-ready (caught)
  WAIVED    only a WAIVER check failed — the gate admits the series with
            a stated consequence; the drill counts this as NOT caught,
            because the defect entered
  PASSED    every check met — the defect was invisible to the gate

and names the check that fired. Three of the seven planted defects
(look-ahead field, survivor-only universe, smoothed labels) are things
the gate's own docstring says it does NOT infer — "point-in-time is
declared, not inferred" — so a PASSED there is the gate's design, printed
as such, and a REFUSED would be a surprise. Which is why the per-station
line matters more than the recall figure: the receipt carries both.

The toy gate is retired from the nightly; the self-test's blind-vs-seeing
control never used it.

New rule: none. Whether the gate SHOULD infer the three declared
properties is a ruling (the gate's docstring says no, with its reasons);
the drill reports, it does not decide.
"""

from __future__ import annotations

import datetime as _dt
from typing import Dict, List, Tuple

import numpy as np

from ..research import data_gate as dg
from .checkers.correct import DrillResult, PLANTED_DEFECTS, mutation_drill, plant_defect
from .ledger import CheckReceipt

#: The creation loop's own gate parameters (scripts/loop_background.py).
MIN_TRADES = 30
MIN_TRADES_BASIS = ("chosen a priori: the 30-trade CLT rule of thumb "
                    "(scripts/loop_background.py MIN_TRADES_BASIS)")
#: F254 / CL-937 (R-CL895-1 F1): ~~`TURNOVER_FLOOR = 0.0176  #:
#: min(TURNOVER.values()) — ts_momentum`~~ mirrored the wrong family (the
#: minimum is `log_corridor`'s 0.0024, in the table since 2026-09-01) and the
#: wrong unit (flips, against a minimum in completed round trips) from the day
#: it landed. The drill now reads the loop's own figure, never a copy.
BAR_SIZE = "1d"


def turnover_floor() -> float:
    """The creation loop's data-gate prior (`loop_background.
    GATE_TRIPS_PER_BAR`, completed round trips per bar), read where it is
    computed so the drill tests the figure the loop hands the gate."""
    import scripts.loop_background as lb
    return lb.GATE_TRIPS_PER_BAR

def family_reading_args() -> dict:
    """F258 / CL-949: the per-family reading's tables, the loop's OWN
    (`TURNOVER`, `TURNOVER_MEASURED_ON`, `TURNOVER_UNIT_IN_DISPUTE`), read
    where they are defined so the drill exercises what the loop records."""
    import scripts.loop_background as lb
    return dict(family_turnover=lb.TURNOVER,
                measured_on=lb.TURNOVER_MEASURED_ON,
                withheld=lb.TURNOVER_UNIT_IN_DISPUTE,
                minimum_trades_per_cell=MIN_TRADES)


def family_reading_line(frame: Dict[str, np.ndarray], run_on: str) -> str:
    """The per-family reading on the drill's clean frame, one line: how many
    families are marked, withheld and estimate-only, and which cells no
    marked family can test. Raises what the reading raises."""
    args = frame_to_gate_args(frame, run_on)
    r = dg.family_cell_reading(args["regime_labels"], bar_size=args["bar_size"],
                               **family_reading_args())
    fams = r["families"].values()
    withheld = sum(1 for f in fams if f["trips_per_bar"] is None)
    return (f"per-family reading at {args['bar_size']}: {r['families_marked']} "
            f"marked, {withheld} withheld, "
            f"{len(r['families']) - r['families_marked'] - withheld} estimate-only; "
            f"untestable for every marked family: {r['untestable_cells']}")


#: Defects the gate's docstring declares it does not infer.
DECLARED_NOT_INFERRED = ("look_ahead_field", "survivor_only_universe", "smoothed_labels")
#: The one planted defect inside the gate's own declared scope, and the
#: check that owns it ("the checks read length, gaps, fields and
#: declarations, never discontinuity scale" — then the splice seam, 2026-09-02).
IN_SCOPE = {"mixed_price_basis": "splice_seam"}
#: Planted defects no check of the gate claims (one bar size is an argument,
#: the embargo is a standing rule elsewhere, a duplicate column is a field).
OUTSIDE_SCOPE = ("duplicated_series", "missing_embargo", "mixed_bar_sizes")


def frame_to_gate_args(frame: Dict[str, np.ndarray], run_on: str) -> dict:
    """The drill frame as the creation loop would hand the series to the
    gate. Dates are consecutive business days ending the run day."""
    close = np.asarray(frame["close"], dtype=float)
    end = _dt.date.fromisoformat(run_on[:10])
    days: List[_dt.date] = []
    d = end
    while len(days) < len(close):
        if d.weekday() < 5:
            days.append(d)
        d -= _dt.timedelta(days=1)
    days.reverse()
    dated = {dd.isoformat(): float(c) for dd, c in zip(days, close)}
    fields = ["close"] + sorted(k for k in frame if k not in ("close", "regime")
                                and k.startswith("close_"))
    lab = np.asarray(frame.get("regime", np.zeros(len(close))))
    # the gate counts FILTERED labels only (hindsight labels are refused):
    # the drill's labels are marked as the loop marks its own
    labels = {dd.isoformat(): (float(v), "FILTERED") for dd, v in zip(days, lab)}
    bar = BAR_SIZE
    if "bar_size_d" in frame and "bar_size_4h" in frame:
        bar = "1d+4h"          # the mix, as the frame declares it
    return dict(instrument="DRILL", dated_closes=dated, fields_present=fields,
                bar_size=bar, provenance=(f"vendor cache via get_bars(interval={bar}, "
                                          f"fetched_on={run_on}); adjusted closes"),
                tradeable=True, regime_labels=labels,
                family_trips_per_bar=turnover_floor(),
                minimum_trades_per_cell=MIN_TRADES,
                minimum_trades_provenance=MIN_TRADES_BASIS)


def real_gate(run_on: str, baseline_waivers: Tuple[str, ...] = ()):
    """gate_fn for mutation_drill: (passed, station). A WAIVER is passed —
    the series entered — and the station names the check anyway, so the
    per-station report can tell WAIVED from PASSED. Waivers the CLEAN frame
    already carries (a close-only panel waives ohlc_fields on every frame)
    are the panel's, not the defect's, and are not attributed to it."""
    def gate_fn(frame: Dict[str, np.ndarray]) -> Tuple[bool, str]:
        try:
            v = dg.evaluate(**frame_to_gate_args(frame, run_on))
        except dg.DataGateMisuse as exc:
            return False, f"data_gate.misuse:{str(exc)[:60]}"
        hard = [c.name for c in v.checks if not c.met and not c.waiver]
        waived = [c.name for c in v.checks if not c.met and c.waiver
                  and c.name not in baseline_waivers]
        if hard:
            return False, "data_gate." + hard[0]
        if waived:
            return True, "data_gate.waived:" + ",".join(waived)
        return True, ""
    return gate_fn


def clean_waivers(frame: Dict[str, np.ndarray], run_on: str) -> Tuple[str, ...]:
    v = dg.evaluate(**frame_to_gate_args(frame, run_on))
    return tuple(c.name for c in v.checks if not c.met and c.waiver)


def drill_the_real_gate(run_on: str, seed: int, length: int = 600) -> Tuple[List[DrillResult], dict]:
    """Run the drill on a clean frame long enough to clear the history
    floor (504 bars). Returns the results and the per-station reading."""
    rng = np.random.default_rng(seed)
    frame = {"close": 100 + np.cumsum(rng.standard_normal(length) * 0.004),
             "regime": (np.arange(length) // max(length // 4, 1)) % 2.0}
    try:
        panel = clean_waivers(frame, run_on)
    except dg.DataGateMisuse as exc:
        return ([DrillResult("CLEAN_FRAME_REFUSED", False, None)],
                {"CLEAN_FRAME_REFUSED": f"the clean frame itself was refused: {str(exc)[:90]}",
                 "_panel_waivers": "unmeasured"})
    gate = real_gate(run_on, panel)
    results = mutation_drill(gate, frame, seed=seed)
    stations_note = {"_panel_waivers": ", ".join(panel) or "none"}
    # F258 / CL-949: exercise the per-family reading the loop records
    try:
        stations_note["_family_reading"] = family_reading_line(frame, run_on)
    except Exception as exc:
        stations_note["_family_reading"] = (
            f"FAILED: the per-family reading raised {type(exc).__name__}: {str(exc)[:90]}")
    stations: Dict[str, str] = {}
    for r in results:
        if r.defect == "CLEAN_FRAME_REFUSED":
            stations[r.defect] = "the clean frame itself was refused"
            continue
        st = r.attributed_station or ""
        if r.caught:
            stations[r.defect] = f"REFUSED by {st}"
        elif st.startswith("data_gate.waived:"):
            stations[r.defect] = f"WAIVED ({st.split(':', 1)[1]})"
        elif r.defect in DECLARED_NOT_INFERRED:
            stations[r.defect] = "PASSED — declared, not inferred (gate design)"
        elif r.defect in IN_SCOPE:
            stations[r.defect] = f"PASSED — inside the gate's scope ({IN_SCOPE[r.defect]}) and not seen"
        else:
            stations[r.defect] = "PASSED — no check of the gate claims it"
    stations.update(stations_note)
    return results, stations


def real_drill_receipt(run_on: str, seed: int) -> CheckReceipt:
    results, stations = drill_the_real_gate(run_on, seed)
    if results and results[0].defect == "CLEAN_FRAME_REFUSED":
        return CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=17, component_label="Data gate",
            question_id="Q17.C1.drill", outcome="RED", seed=seed,
            inputs_note="real data_gate.evaluate on a 600-bar clean frame",
            detail="the real gate refused the CLEAN frame — it cannot be drilled: "
                   + stations["CLEAN_FRAME_REFUSED"])
    caught = [r.defect for r in results if r.caught]
    missed = [r.defect for r in results if not r.caught]
    by_design = [d for d in missed if d in DECLARED_NOT_INFERRED]
    unclaimed = [d for d in missed if d in OUTSIDE_SCOPE]
    gaps = [d for d in missed if d in IN_SCOPE]
    recall = len(caught) / len(results)
    line = "; ".join(f"{d}: {stations[d]}" for d in PLANTED_DEFECTS if d in stations)
    line += f" || panel waivers on the clean frame: {stations['_panel_waivers']}"
    fam_line = stations.get("_family_reading", "FAILED: not run")
    line += f" || {fam_line}"
    if fam_line.startswith("FAILED"):
        outcome, head = "RED", ("the per-family reading the loop records cannot be "
                                "computed on the clean frame (F258 / CL-949)")
    elif not missed:
        outcome, head = "GREEN", "the real data gate refuses every planted defect"
    elif gaps:
        outcome, head = "RED", (f"the real data gate lets {len(gaps)} planted defect(s) "
                                f"through INSIDE its own scope: {gaps}; outside its scope "
                                f"{len(unclaimed)}, declared-not-inferred {len(by_design)}")
    else:
        outcome, head = "AMBER", (f"the real data gate refuses everything in its scope; "
                                  f"{len(unclaimed)} planted defect(s) no check claims and "
                                  f"{len(by_design)} declared-not-inferred pass by design")
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=17, component_label="Data gate",
        question_id="Q17.C1.drill", outcome=outcome, seed=seed,
        inputs_note=(f"real data_gate.evaluate, the creation loop's parameters; "
                     f"defects={len(results)} recall={recall:.2f}"),
        detail=f"{head} || {line}")
