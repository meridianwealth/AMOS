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

R-CL880-1, BUILT PROVISIONAL (F230, session A9, 2026-12-02; research/R-CL880-1-forward-reading-ask.md,
READY, ruling not yet given; the live act, the nightly writing the record, is what waits on it):
  * Part A (A5): every MEASURED reading also states its minimum detectable separation at 80% power
    (`mds_per_bar`, `mds_clause`), a bound on the reading, never on the door.
  * Part B (B7): `nightly_step` writes the record inside the nightly, LAST, after every receipt, under
    a budget capped by the nightly's own remaining time (`nightly_budget`); a cell of a census-adopted
    family is walked on the 500-bar window, every other on the full walk; a rotating re-check demotes a
    family on its first difference; a cell not reached tonight keeps its last forward. The record's
    time and progress ride on every H45.live receipt that reads it (`walk_clause`).
LIMITS, stated: a demotion is never undone in code (a human re-measures); the window is a property of
the engine's code as of the census, and the re-check reaches each family one cell a night; carried
cells stop at their own `walked_as_of`, so a stopped night pools shorter forwards with longer ones.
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

#: R-CL880-1 Part A (A5, PROVISIONAL; research/R-CL880-1-forward-reading-ask.md 3.2 and 3.8): every
#: MEASURED reading also states the smallest separation its own dates could detect at 80% power,
#: MDS = (z_0.975 + z_0.80) x se = 2.80 x se. The normal-approximation power formula (cited: Cohen 1988,
#: the two-sided 5% test at 80% power); calibrated on this reader by the gate's K2
#: (`scripts/mc_rcl880_1_reading_and_walk.py`, detection 0.785 at the MDS on both seeds, note section 9).
Z_80_POWER = 1.96 + 0.84

#: R-CL880-1 Part B (B7, PROVISIONAL; note sections 3.5, 7, 9 and 13). The 500-bar window: step 3's
#: recommendation, a cell walked from 500 bars before its last consumed bar instead of the whole series
#: (the engine's WARMUP is 252, so 250 never starts; derived from data, note 3.5).
WINDOW_BARS = 500

#: The families whose EVERY walked cell read the 500-bar walk EQUAL to the full walk in the census
#: (derived from data: `artifacts/mc_rcl880_1/live_round3_2026-11-29.json` `families_adopting_window`,
#: 20 of 22, the three aux-fed ones re-measured on live aux in `live_round5_2026-11-29.json`). A family
#: NOT named here (ma_crossover and rsi_reversion, which differed, and any family the census never saw)
#: takes the full walk: the window is adopted per family on evidence, never by default.
WINDOW_FAMILIES = frozenset({
    "abnormal_drop", "abnormal_fall_fx", "aux_extreme", "bollinger_squeeze", "breakout", "dead_cat",
    "divergence", "hull_ma", "lead_lag", "ma_cross", "macd", "martingale_dca", "opex_week", "rsi2_trend",
    "seasonality", "stoch_rsi", "stretch_reversion", "ts_momentum", "vcp", "volume_spike"})

#: The nightly step's own budget, seconds: chosen a priori, 20 minutes, the step-3 prediction for the
#: whole record's short walks (note 3.8; measured 17.5 to 22.1 minutes projected, rounds 2 and 3) so the
#: record is covered in one to two nights, and under the 36 minutes the nightly left on 2026-11-30 (note
#: 1.1). That slack is NOT reliable (the 2026-12-01 run was cut at its PT3H limit), so the budget is also
#: capped by what the nightly has left (`nightly_budget`), and the step runs LAST, after every receipt.
NIGHTLY_BUDGET_S = 1200.0

#: Kept clear of the nightly's own limit, seconds: chosen a priori, ten minutes, so the step stops, writes
#: its record whole and returns well before `nightly_task.arm_bound` ends the run.
LIMIT_RESERVE_S = 600.0

#: THE LIVE ACT, held for the ruling (R-CL880-1; feedback "a ruling never parks a build", 2026-12-01: the
#: build lands PROVISIONAL, only the live act waits). While False the nightly prints that the step is
#: built and held, and writes nothing. Hussain's yes is this one line set True, cited to the ruling.
NIGHTLY_WRITES = False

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
    se = math.sqrt(var / len(diffs))
    t = m / se if var > 0 else None
    reading = ("no separation at the 95% level" if t is None or abs(t) <= Z_95 else
               "REFUSED cells did WORSE forward than passed ones" if t < 0 else
               "REFUSED cells did BETTER forward than passed ones")
    return {**base, "state": "MEASURED", "mean_diff_per_bar": m, "t": t, "reading": reading,
            "se_per_bar": se, "mds_per_bar": Z_80_POWER * se if var > 0 else None}


def mds_clause(sep: Mapping) -> str:
    """A5: the smallest separation this reading's own dates could detect, worded as a bound on the
    READING, never on the door (Cohen's caution against a power statement read as a finding)."""
    mds = sep.get("mds_per_bar")
    if mds is None:
        return ""
    return (f"; the smallest separation these {sep['dates']} dates could detect at 80% power is "
            f"{mds * 1e4:.1f} bps a bar (a bound on this reading, not a claim about the door)")


def walk_clause(walk: Optional[Mapping]) -> str:
    """B7: the record's own walk, on every receipt that reads it (the 2.1 lesson: a step whose time
    grows with the record states its time where it is read)."""
    if not walk:
        return ""
    dem = walk.get("window_demoted") or {}
    return (f"; record written by the nightly on {walk.get('run_on')} (read the night after): walked "
            f"{walk.get('walked')} ({walk.get('walked_window')} on the {walk.get('window_bars')}-bar "
            f"window, {walk.get('walked_full')} full), carried {walk.get('carried')}, never walked "
            f"{walk.get('never_walked')}, re-checked {walk.get('rechecked')}, in {walk.get('seconds')} s "
            f"of a {walk.get('budget_s')} s budget{'' if walk.get('complete') else ' (STOPPED AT BUDGET)'}"
            f"; families on the full walk by re-check: {sorted(dem) or 'none'}")


def live_receipt(run_on: str, sep: Mapping, *, record: str, depth: Mapping,
                 walk: Optional[Mapping] = None) -> CheckReceipt:
    if sep["state"] == "UNMEASURED":
        outcome, detail = "SKIPPED", f"gate {sep['gate']} (live): UNMEASURED - {sep['reason']}"
    else:
        t = sep["t"]
        detail = (f"gate {sep['gate']} (live): separation {sep['mean_diff_per_bar'] * 1e4:+.2f} bps a bar"
                  f" (t {t:+.2f}) over {sep['dates']} dates, {sep['refused_cells']} refused / "
                  f"{sep['passed_cells']} passed cells: {sep['reading']}{mds_clause(sep)}"
                  if t is not None else
                  f"gate {sep['gate']} (live): separation with zero variance over {sep['dates']} dates")
        outcome = "GREEN"                                   # information, never an alarm (H45)
    note = (f"{SEPARATION_NOTE}; record {record}; forward depth median {depth.get('median')} bars, "
            f"max {depth.get('max')}{walk_clause(walk)}")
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
                             depth=rec.get("depth") or {}, walk=rec.get("walk")) for g in LIVE_GATES]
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


#: F230 / CL-1003: where a cell's charge came from. A row judged since the F10 fold (2026-10-12) records
#: the charge creation put on it; one judged before records none, and is RE-PRICED through creation's own
#: chain (`scripts/loop_background.py` `price_cell`) AS OF its own day. A reconstruction, never the day's
#: record: every cell says which it is, so a reading can be taken on recorded charges alone.
CHARGE_ROW = "row"
CHARGE_REPRICED = "repriced_at_verdict"
NO_CHARGE_REASON = "no charge at the verdict's day"

_SPECS: Dict[str, Dict[str, Tuple[dict, str]]] = {}


def universe_specs(root: pathlib.Path) -> Dict[str, Tuple[dict, str]]:
    """`symbol -> (universe entry, bucket)` as the creation loop merges it in `main`: the hand file wins,
    then the fabric's synced file, then the discovered one (`creation_universe_sync.merge_universes`, the
    library's own merge; machine files under data/, R-CL244-5). Read once per root. The entry is read as it
    stands: only its `trade_via` reaches a charge (R-CL1003 Pre-mortem (ii))."""
    key = str(pathlib.Path(root).resolve())
    if key in _SPECS:
        return _SPECS[key]
    import yaml
    from adaptive_apex.prospecting import universe_files as UF
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    root = pathlib.Path(root)
    hand = root / "config" / "instrument_universe.yaml"
    # A root with no universe file prices nothing: each cost-less cell then carries "no universe entry"
    # as its own reason, excluded AND counted, never a crash of the whole record.
    uni = (yaml.safe_load(hand.read_text(encoding="utf-8")) if hand.is_file() else None) or {}
    for name in (UF.SYNCED, UF.DISCOVERED):
        p = UF.machine_path(name, root)
        if p.exists():
            extra = yaml.safe_load(p.read_text(encoding="utf-8"))
            if extra:
                uni = merge_universes(uni, extra)
    out: Dict[str, Tuple[dict, str]] = {}
    for cls, entries in (uni or {}).items():
        for e in entries if isinstance(entries, list) else ():
            if isinstance(e, dict) and e.get("symbol"):
                out.setdefault(str(e["symbol"]), (e, str(cls)))
    _SPECS[key] = out
    return out


def charge_for(row: Mapping, series: Sequence, *, specs: Optional[Mapping] = None,
               pricer=None) -> Tuple[Optional[float], str, str]:
    """(cost per side as a fraction, its source, its basis) for one verdict of record, or
    (None, "", reason) when no charge can be given. The row's own charge where it carries one; else creation's
    chain asked AS OF the verdict's day, on the bars up to that day only. Raises nothing."""
    rt = (row.get("cost") or {}).get("round_trip_bps") if isinstance(row.get("cost"), Mapping) else None
    try:
        if rt is not None and float(rt) > 0:
            return float(rt) / 2e4, CHARGE_ROW, ""
    except (TypeError, ValueError):
        pass
    sym, on = str(row.get("instrument")), str(row.get("run_on"))[:10]
    try:
        if specs is None:
            import scripts.run_specifications as rs
            specs = universe_specs(rs.REPO)
        if sym not in specs:
            return None, "", f"{NO_CHARGE_REASON}: {sym} has no universe entry to price it by"
        spec, cls = specs[sym]
        if pricer is None:
            import scripts.loop_background as lb
            pricer = lb.price_cell
        bars = [b for b in series if str(b[0])[:10] <= on]
        p = pricer(sym, spec, cls=cls, run_on=on, series=bars)
        if not p.cost or float(p.cost) <= 0:
            return None, "", f"{NO_CHARGE_REASON}: the chain returned {p.cost!r} ({p.source})"
        return float(p.cost) / 2.0, CHARGE_REPRICED, f"{p.source}: {p.basis}"[:400]
    except Exception as exc:                                          # noqa: BLE001
        return None, "", f"{NO_CHARGE_REASON}: {type(exc).__name__}: {exc}"[:200]


def follow(row: Mapping, series: Sequence, *, specs: Optional[Mapping] = None, pricer=None) -> dict:
    """One cell's forward record: the shipped paper engine over the bars after the row's last consumed
    bar, with the candidate the intake would trade, frozen at the row's own date, charged by `charge_for`
    (CL-1003). Never raises: a cell that cannot be walked carries its reason, and is excluded AND counted
    by the reader."""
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
        cost_side, charge_source, charge_basis = charge_for(row, series, specs=specs, pricer=pricer)
        if cost_side is None:
            return {**base, "forward": [], "reason": charge_basis}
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
                "cost_side": cost_side, "charge_source": charge_source,
                **({"charge_basis": charge_basis} if charge_basis else {})}
    except Exception as exc:                                          # noqa: BLE001
        return {**base, "forward": [], "reason": f"{type(exc).__name__}: {exc}"[:200]}


def build_record(root: pathlib.Path, *, as_of: str, run_on: str) -> dict:
    """The forward record of every daily verdict of record, as of `as_of`."""
    rows: List[dict] = []
    for s in STORES:
        rows.extend(_rows(root / s))
    cells, skipped, cache = [], {}, {}
    specs = universe_specs(root)          # CL-1003: the root's own universe prices a cost-less verdict
    for r in verdicts_of_record(rows):
        sym = str(r.get("instrument"))
        if sym not in cache:
            cache[sym] = cached_daily(root, sym, as_of)
        if not cache[sym]:
            skipped["no cached daily series"] = skipped.get("no cached daily series", 0) + 1
            continue
        c = follow(r, cache[sym], specs=specs)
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


# ------------------------------------------------------------------ B7: the nightly writer (PROVISIONAL)

def follow_windowed(row: Mapping, series: Sequence, window: int = WINDOW_BARS, **kw) -> dict:
    """`follow` on the series cut to start `window` bars before the row's last consumed bar: the walk
    the census measured (the gate's `short_walk`, the same three lines). Equal to the full walk for the
    families in WINDOW_FAMILIES on every cell the census walked; nowhere else is it assumed."""
    last = ((row.get("data") or {}).get("consumed") or {}).get("last") or str(row.get("run_on"))[:10]
    idx = [i for i, b in enumerate(series) if b[0] <= last]
    return follow(row, series[max(0, idx[-1] - window):] if idx else series, **kw)


def _same_forward(a: Sequence, b: Sequence, tol: float = 1e-12) -> bool:
    """The census's comparison (gate `compare`): EQUAL, or empty on both walks."""
    fa, fb = dict((str(d), x) for d, x in a or ()), dict((str(d), x) for d, x in b or ())
    if set(fa) != set(fb):
        return False
    return all(abs(fa[d] - fb[d]) <= tol for d in fa)


def _key(c: Mapping) -> Tuple[str, str]:
    return (str(c.get("strategy_id")), str(c.get("instrument")))


def nightly_budget(*, elapsed_s: float, limit_s: Optional[float], budget_s: float = NIGHTLY_BUDGET_S,
                   reserve_s: float = LIMIT_RESERVE_S) -> float:
    """The seconds the step may walk tonight: its own budget, capped by what the nightly has left of its
    task's limit less the reserve. Never negative. No limit (an unbounded run): the budget alone."""
    if limit_s is None:
        return max(0.0, float(budget_s))
    return max(0.0, min(float(budget_s), float(limit_s) - float(elapsed_s) - float(reserve_s)))


def build_record_nightly(root: pathlib.Path, *, as_of: str, run_on: str, budget_s: float,
                         clock, prior: Optional[Mapping] = None) -> dict:
    """B7 (R-CL880-1 Part B, PROVISIONAL): the forward record, written a slice a night.

    Every verdict of record is a cell, as in `build_record`. Tonight's walk, in this order, until
    `clock()` (a seconds counter the CALLER owns; no clock is read here) passes `budget_s`:
      1. THE RE-CHECK: one cell of every window family not yet demoted, rotated by the date, walked
         BOTH ways; any difference demotes that family to the full walk from tonight on (carried in
         the record, never undone by this code: the census becomes the guard, note 7's limit);
      2. the cells never walked, then the stalest (`walked_as_of`, oldest first; key order breaks ties):
         a window family on the WINDOW_BARS window, every other family on the full walk.
    A cell not reached tonight keeps the forward of `prior` (the newest record) with its own
    `walked_as_of`; a cell no record ever walked is kept with an empty forward and its reason, and
    counted. The record says how far it got (`walk`), and `complete` is False when it stopped."""
    t0 = clock()
    rows: List[dict] = []
    for s in STORES:
        rows.extend(_rows(root / s))
    prior = prior or {}
    prior_as_of = str(prior.get("as_of") or "")
    prev = {_key(c): c for c in prior.get("cells") or ()}
    demoted: Dict[str, Mapping] = dict((prior.get("walk") or {}).get("window_demoted") or {})
    verdicts = sorted(verdicts_of_record(rows), key=_key)
    cache: Dict[str, Optional[list]] = {}
    skipped: Dict[str, int] = {}
    todo: List[Mapping] = []
    for r in verdicts:
        sym = str(r.get("instrument"))
        if sym not in cache:
            cache[sym] = cached_daily(root, sym, as_of)
        if not cache[sym]:
            skipped["no cached daily series"] = skipped.get("no cached daily series", 0) + 1
            continue
        todo.append(r)

    def stale(r):
        p = prev.get(_key(r))
        return (0, "", _key(r)) if p is None else (1, str(p.get("walked_as_of") or prior_as_of), _key(r))

    done: Dict[Tuple[str, str], dict] = {}
    stats = {"walked": 0, "walked_window": 0, "walked_full": 0, "rechecked": 0}
    out_of_time = False

    def over():
        return clock() - t0 >= budget_s

    # 1. the rotating re-check, one cell per window family still on the window
    try:
        day = __import__("datetime").date.fromisoformat(as_of).toordinal()
    except ValueError:
        day = 0
    by_fam: Dict[str, List[Mapping]] = {}
    for r in todo:
        by_fam.setdefault(str(r.get("family")), []).append(r)
    for fam in sorted(WINDOW_FAMILIES & set(by_fam)):
        if fam in demoted:
            continue
        if over():
            out_of_time = True
            break
        # a cell with a forward on the last record, where there is one: an empty pair proves nothing
        pool = [x for x in by_fam[fam] if (prev.get(_key(x)) or {}).get("forward")] or by_fam[fam]
        r = pool[day % len(pool)]
        ser = cache[str(r.get("instrument"))]
        full, short = follow(r, ser), follow_windowed(r, ser)
        stats["rechecked"] += 1
        if not _same_forward(full.get("forward"), short.get("forward")):
            demoted[fam] = {"on": as_of, "strategy_id": r.get("strategy_id"),
                            "instrument": r.get("instrument")}
        done[_key(r)] = dict(full, walked_as_of=as_of, walk="full (re-check)")
        stats["walked"] += 1
        stats["walked_full"] += 1

    # 2. the never-walked, then the stalest
    if not out_of_time:
        for r in sorted(todo, key=stale):
            if _key(r) in done:
                continue
            if over():
                out_of_time = True
                break
            fam = str(r.get("family"))
            ser = cache[str(r.get("instrument"))]
            if fam in WINDOW_FAMILIES and fam not in demoted:
                c = dict(follow_windowed(r, ser), walk=f"window {WINDOW_BARS}")
                stats["walked_window"] += 1
            else:
                c = dict(follow(r, ser), walk="full")
                stats["walked_full"] += 1
            done[_key(r)] = dict(c, walked_as_of=as_of)
            stats["walked"] += 1

    cells, carried, never = [], 0, 0
    for r in todo:
        k = _key(r)
        if k in done:
            c = done[k]
        elif k in prev:
            c = dict(prev[k])
            c.setdefault("walked_as_of", prior_as_of or None)
            carried += 1
        else:
            c = {"strategy_id": r.get("strategy_id"), "family": r.get("family"),
                 "instrument": r.get("instrument"), "verdict_on": str(r.get("run_on"))[:10],
                 "decides": False, "passed": {g: gate_passed(r, g) for g in LIVE_GATES},
                 "forward": [], "reason": "not walked yet: the nightly's budget ran out first",
                 "walked_as_of": None}
            never += 1
        if c.get("reason") and not c.get("forward"):
            skipped[c["reason"][:60]] = skipped.get(c["reason"][:60], 0) + 1
        cells.append(c)
    depth = sorted(len(c.get("forward") or ()) for c in cells)
    walk = {"run_on": run_on, "budget_s": round(float(budget_s), 1),
            "seconds": round(clock() - t0, 1), "complete": not out_of_time and never == 0,
            "window_bars": WINDOW_BARS, "carried": carried, "never_walked": never,
            "window_demoted": demoted, "prior_as_of": prior_as_of or None, **stats}
    return {"kind": "forward_follow", "decides": False, "run_on": run_on, "as_of": as_of,
            "note": SEPARATION_NOTE, "cells_total": len(cells), "excluded_and_counted": skipped,
            "depth": {"median": depth[len(depth) // 2] if depth else None,
                      "max": depth[-1] if depth else None},
            "walk": walk, "cells": cells}


def write_record_whole(record: Mapping, root: pathlib.Path) -> pathlib.Path:
    """The nightly's write, through the estate's one record writer (`write_forward_record`,
    `gate_report.write_record`). One file per `as_of`; a second run the same day replaces its own day's
    file and no other. A file torn by a run cut mid-write is never trusted as a prior: `readable_prior`
    passes over it to the newest record that parses."""
    return write_forward_record(record, root)


def readable_prior(root: pathlib.Path) -> Optional[dict]:
    """The newest forward record that parses, or None. A torn or unreadable file is passed over, so one
    bad night cannot wedge every later one."""
    d = pathlib.Path(root) / RECORD_DIR
    for p in sorted(d.glob("run_*.json"), reverse=True) if d.is_dir() else ():
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and isinstance(rec.get("cells"), list):
            return rec
    return None


def nightly_step(root, *, run_on: str, budget_s: float, clock) -> str:
    """The nightly's B7 step: read the newest record, walk tonight's slice on `root`'s own aux
    (`t0_parity.bound_aux`, CL-1016: correct in a release and in a worktree alike), write the record
    whole, and return the one line the runner prints. Never raises."""
    root = pathlib.Path(root)
    try:
        if budget_s <= 0:
            return (f"FORWARD RECORD ({run_on}): not walked tonight - no time left before the nightly's "
                    f"limit less its {LIMIT_RESERVE_S:.0f} s reserve; the newest record stands")
        from adaptive_apex.testing.t0_parity import bound_aux
        prior = readable_prior(root)
        with bound_aux(root):
            rec = build_record_nightly(root, as_of=run_on, run_on=run_on, budget_s=budget_s,
                                       clock=clock, prior=prior)
        out = write_record_whole(rec, root)
        w = rec["walk"]
        return (f"FORWARD RECORD ({run_on}): {out.name}, {rec['cells_total']} cells; walked {w['walked']} "
                f"({w['walked_window']} window, {w['walked_full']} full, {w['rechecked']} re-checked), "
                f"carried {w['carried']}, never walked {w['never_walked']}; {w['seconds']} s of "
                f"{w['budget_s']} s{'' if w['complete'] else ', STOPPED AT BUDGET (resumes tomorrow)'}; "
                f"families on the full walk by re-check: {sorted(w['window_demoted']) or 'none'}")
    except Exception as exc:                                          # noqa: BLE001
        return f"FORWARD RECORD ({run_on}): could not run - {type(exc).__name__}: {str(exc)[:200]}"
