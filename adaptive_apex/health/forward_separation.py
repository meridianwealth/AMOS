"""H45's LIVE half: does each creation door SEPARATE what it refuses from what it passes, on the bars
that came AFTER the judgement? (F230 / CL-880.)

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL880-rejected-cell-outcomes.md). No rejected creation
cell was ever followed forward. H45 (`gate_measurement.py`, ratified, addendum 222) names two truth
sources, the sealed plants and "matured passed-over counterfactuals", and only the plants existed, so
every H45 receipt measured synthetic instruments and said so. What the system did in the absence: the
doors' behaviour on REAL series was unmeasured, while 6,850 of 6,868 rows in the failures store read
FAILED at G1 and creation is the ruled trading constraint (R-CL683-1).

WHY NOT A FALSE-NEGATIVE RATE. A cell has a median of 42 forward bars today (max 81; measured at
976f85a5). At that depth one cell's annual Sharpe has a standard error near 2.4, and the pre-registered
gate (`scripts/mc_cl880_forward_label.py`, 5120f964 / 9c8f23c6) showed a per-cell forward label fed to
`measure_gate` reports a false-negative rate of about 0.97 in a world that has NO false negatives: it
returns the door's refusal rate. So this module never labels a cell. It reads, per door, the
cell-weighted per-date mean forward return of the REFUSED cells minus the PASSED cells, a date counting
only where each side holds `MEASUREMENT_FLOOR` (H45's ruled 20) cells, and UNMEASURED below that many
dates. That figure is a SEPARATION: in the gate's worlds it was honest under the null (2% to 4% false
claims at the 5% level) and grew in power with depth. It is never a false-negative rate, and every
receipt says so. The gate read NOT GREEN overall (its thin-side plant did not fire); what holds is cited
above and in the note, and nothing here rests on the part that failed.

WHAT IT DOES THAT NO CHECK REQUIRES. It makes the forward record of every judged daily cell a dated,
append-only record (`write_forward_record`), one per run, through the SHIPPED paper engine
(`pit_replay.replay_window`) with the candidate the intake would trade (`derived_params`) frozen at the
verdict of record (CL-140 (a)). The record only accrues forward: the earlier it starts, the sooner a door
can be read at depth.

WHAT IT DOES NOT DO. Decide anything. Every record row carries `decides: False`; no verdict, door, trial
registry or threshold reads it (H45: no code path from a measurement to a threshold; M-R1: never score
early; R-L02-2 untouched: these are bars AFTER the selection window and are not sizing evidence). It
never fetches: the series are read from the cache as files. It never alarms: a measurement is information.

DETERMINISM: `run_on` and `as_of` are parameters; no clock is read.
"""
from __future__ import annotations

import csv
import json
import math
import os
import pathlib
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .gate_measurement import G1_DOORS, MEASUREMENT_FLOOR
from .ledger import CheckReceipt

#: Gates read on the live record: the seven G1 doors, G1 as a whole and the final verdict. KC4 is
#: left out: its pass is on the row as a bool where written and absent on older rows, so its two sides
#: are not the same population of rows; it is named, not guessed.
LIVE_GATES = G1_DOORS + ("G1", "final")

#: The level a separation is reported against: section 43 G6-2's 95% (cited, not chosen).
Z_95 = 1.96

STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
RECORD_DIR = os.path.join("data", "health", "forward_follow")

SEPARATION_NOTE = ("a SEPARATION, not a false-negative rate: per date, the mean forward net return of "
                   "the cells this gate REFUSED minus those it PASSED, on bars after each verdict of "
                   "record; a forward record cannot label one cell at this depth (CL-880, gate "
                   "mc_cl880_forward_label)")


# ------------------------------------------------------------------ the reading (pure)

def gate_passed(row: Mapping, gate: str) -> Optional[bool]:
    """Whether `row` passed `gate`; None where the row does not say."""
    if gate == "G1":
        s = row.get("g1_state")
        return None if s is None else s == "PASSED"
    if gate == "final":
        v = row.get("final_pass")
        return None if v is None else bool(v)
    s = (row.get("g1_doors") or {}).get(gate)
    return None if s is None else s == "PASSED"      # CANNOT_EVALUATE refuses as FAILED does


def separation(cells: Iterable[Mapping], gate: str, *, floor: int = MEASUREMENT_FLOOR) -> dict:
    """The pooled reading for one gate. `cells` carry `passed` (a {gate: bool|None} map) and `forward`
    ([[date, net return], ...]). Returns state UNMEASURED with its reason, or MEASURED with the mean
    per-date difference (refused minus passed), its t over dates, the dates and the cells used."""
    refused: Dict[str, List[float]] = {}
    passed: Dict[str, List[float]] = {}
    n_ref = n_pass = 0
    for c in cells:
        p = (c.get("passed") or {}).get(gate)
        if p is None:
            continue
        side = passed if p else refused
        if p:
            n_pass += 1
        else:
            n_ref += 1
        for d, x in c.get("forward") or ():
            if x is None or not math.isfinite(x):
                continue
            side.setdefault(str(d), []).append(float(x))
    diffs = [sum(refused[d]) / len(refused[d]) - sum(passed[d]) / len(passed[d])
             for d in sorted(set(refused) & set(passed))
             if len(refused[d]) >= floor and len(passed[d]) >= floor]
    base = {"gate": gate, "refused_cells": n_ref, "passed_cells": n_pass, "dates": len(diffs),
            "floor": floor}
    if len(diffs) < floor:
        return {**base, "state": "UNMEASURED",
                "reason": (f"{len(diffs)} dates hold {floor}+ forward returns on BOTH sides, below the "
                           f"floor of {floor} dates ({n_ref} refused / {n_pass} passed cells)")}
    m = sum(diffs) / len(diffs)
    var = sum((x - m) ** 2 for x in diffs) / (len(diffs) - 1)
    t = m / math.sqrt(var / len(diffs)) if var > 0 else None
    reading = ("no separation at the 95% level" if t is None or abs(t) <= Z_95 else
               "REFUSED cells did WORSE forward than passed ones" if t < 0 else
               "REFUSED cells did BETTER forward than passed ones")
    return {**base, "state": "MEASURED", "mean_diff_per_bar": m, "t": t, "reading": reading}


def live_receipt(run_on: str, sep: Mapping, *, record: str, depth: Mapping) -> CheckReceipt:
    if sep["state"] == "UNMEASURED":
        outcome, detail = "SKIPPED", f"gate {sep['gate']} (live): UNMEASURED - {sep['reason']}"
    else:
        t = sep["t"]
        detail = (f"gate {sep['gate']} (live): separation {sep['mean_diff_per_bar'] * 1e4:+.2f} bps a bar"
                  f" (t {t:+.2f}) over {sep['dates']} dates, {sep['refused_cells']} refused / "
                  f"{sep['passed_cells']} passed cells: {sep['reading']}" if t is not None else
                  f"gate {sep['gate']} (live): separation with zero variance over {sep['dates']} dates")
        outcome = "GREEN"                                   # information, never an alarm (H45)
    note = (f"{SEPARATION_NOTE}; record {record}; forward depth median {depth.get('median')} bars, "
            f"max {depth.get('max')}")
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=30,
                        component_label="Judge gates 1–5", question_id=f"H45.live.{sep['gate']}",
                        outcome=outcome, seed=None, inputs_note=note, detail=detail)


def newest_record(repo_root: str = ".") -> Optional[pathlib.Path]:
    d = pathlib.Path(repo_root) / RECORD_DIR
    runs = sorted(d.glob("run_*.json")) if d.is_dir() else []
    return runs[-1] if runs else None


def live_receipts(run_on: str, repo_root: str = ".") -> List[CheckReceipt]:
    """The nightly reading: one receipt per LIVE_GATES gate from the newest forward record, or one
    SKIPPED `H45.live` receipt when none exists. Never raises into the nightly."""
    def plain(outcome, detail):
        return [CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=30,
                             component_label="Judge gates 1–5", question_id="H45.live",
                             outcome=outcome, seed=None, inputs_note=SEPARATION_NOTE, detail=detail)]
    try:
        path = newest_record(repo_root)
        if path is None:
            return plain("SKIPPED", "UNMEASURED - no forward record of the judged cells exists yet "
                                    f"({RECORD_DIR}, written by scripts/forward_follow_record.py)")
        rec = json.loads(path.read_text(encoding="utf-8"))
        cells = rec.get("cells") or []
        return [live_receipt(run_on, separation(cells, g), record=path.name,
                             depth=rec.get("depth") or {}) for g in LIVE_GATES]
    except Exception as exc:                                          # noqa: BLE001
        return plain("ERROR", f"could not read the forward record: {type(exc).__name__}: {exc}"[:300])


# ------------------------------------------------------------------ the record (reads stores, writes one file)

def _rows(path: pathlib.Path) -> List[dict]:
    out: List[dict] = []
    if not path.is_file():
        return out
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            ln = ln.strip().strip("\x00")
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except ValueError:
                continue
    return out


def verdicts_of_record(rows: Sequence[Mapping]) -> List[Mapping]:
    """The first judged row per daily (family, instrument) cell: CL-140 (a)'s verdict of record."""
    first: Dict[Tuple[str, str], Mapping] = {}
    for r in sorted(rows, key=lambda r: str(r.get("run_on"))):
        if r.get("interval", "1d") not in ("1d", None):
            continue
        first.setdefault((str(r.get("family")), str(r.get("instrument"))), r)
    return list(first.values())


def cached_daily(root: pathlib.Path, symbol: str, as_of: str) -> Optional[list]:
    """The cached daily closes for `symbol` up to `as_of`, read as a file. Never fetches."""
    safe = symbol.replace("/", "-").replace(".", "_")
    p = root / "data" / "cache" / f"{safe}_daily.csv"
    if not p.is_file():
        return None
    out = []
    with open(p, encoding="utf-8", errors="replace", newline="") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            try:
                if r[0] <= as_of:
                    out.append((r[0], float(r[1])))
            except (ValueError, IndexError):
                continue
    return out


def follow(row: Mapping, series: Sequence) -> dict:
    """One cell's forward record: the shipped paper engine over the bars after the row's last consumed
    bar, with the candidate the intake would trade, frozen at the row's own date. Never raises: a cell
    that cannot be walked carries its reason, and is excluded AND counted by the reader."""
    import tempfile
    import scripts.run_specifications as rs
    from adaptive_apex.research import pit_replay as PR
    from adaptive_apex.testing.averaged_position import derived_params
    family, sym = str(row.get("family")), str(row.get("instrument"))
    on = str(row.get("run_on"))[:10]
    last = ((row.get("data") or {}).get("consumed") or {}).get("last") or on
    base = {"strategy_id": row.get("strategy_id"), "family": family, "instrument": sym,
            "verdict_on": on, "data_last": last, "decides": False,
            "passed": {g: gate_passed(row, g) for g in LIVE_GATES}}
    try:
        idx = max(i for i, b in enumerate(series) if b[0] <= last)
        dev_n = idx - rs.WARMUP + 1
        if dev_n < 1 or idx >= len(series) - 1:
            return {**base, "forward": [], "reason": "no forward bar yet"}
        params = derived_params({"family": family, "instrument": sym, "interval": "1d",
                                 "judged_object": row.get("judged_object")}, on=on)
        positions = ([1.0] * (len(series) - rs.WARMUP) if family == "buy_and_hold"
                     else PR.judged_positions(family, params, series))
        cost_side = float((row.get("cost") or {}).get("round_trip_bps") or 0.0) / 2e4
        adm = PR.admissibility(None, first_look_on=None, first_look_id=None)
        with tempfile.TemporaryDirectory(prefix="forward_follow_") as td:
            res = PR.replay_window(strategy_id=str(row.get("strategy_id")), family=family,
                                   instrument=sym, candidate=dict(params),
                                   candidate_basis="pre-registered", series=series, dev_n=dev_n,
                                   cost_side=cost_side, positions=positions, regime_labels={},
                                   admissibility=adm, replay_store_dir=td)
        eq, dates = res.equity_points, res.equity_dates
        fwd = [[dates[i], eq[i] / eq[i - 1] - 1.0] for i in range(1, len(eq)) if eq[i - 1]]
        return {**base, "forward": fwd,
                "candidate_from": "judged_object" if row.get("judged_object") else "derived",
                "cost_side": cost_side}
    except Exception as exc:                                          # noqa: BLE001
        return {**base, "forward": [], "reason": f"{type(exc).__name__}: {exc}"[:200]}


def build_record(root: pathlib.Path, *, as_of: str, run_on: str) -> dict:
    """The forward record of every daily verdict of record, as of `as_of`."""
    rows: List[dict] = []
    for s in STORES:
        rows.extend(_rows(root / s))
    cells, skipped, cache = [], {}, {}
    for r in verdicts_of_record(rows):
        sym = str(r.get("instrument"))
        if sym not in cache:
            cache[sym] = cached_daily(root, sym, as_of)
        if not cache[sym]:
            skipped["no cached daily series"] = skipped.get("no cached daily series", 0) + 1
            continue
        c = follow(r, cache[sym])
        if c.get("reason") and not c["forward"]:
            skipped[c["reason"][:60]] = skipped.get(c["reason"][:60], 0) + 1
        cells.append(c)
    depth = sorted(len(c["forward"]) for c in cells)
    return {"kind": "forward_follow", "decides": False, "run_on": run_on, "as_of": as_of,
            "note": SEPARATION_NOTE, "cells_total": len(cells), "excluded_and_counted": skipped,
            "depth": {"median": depth[len(depth) // 2] if depth else None,
                      "max": depth[-1] if depth else None},
            "cells": cells}


def write_forward_record(record: Mapping, root: pathlib.Path) -> pathlib.Path:
    """One dated record per run, never over another run's (gate_report.write_record's rule)."""
    from adaptive_apex.governance.gate_report import write_record
    path = root / RECORD_DIR / f"run_{record['as_of']}.json"
    return write_record(json.dumps(record, sort_keys=True) + "\n", path)
