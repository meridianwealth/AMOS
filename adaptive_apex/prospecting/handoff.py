"""The hand-off rows — the fabric's record that a look became a strategy
(item 14 S2, 2026-09-18).

THE GAP, NAMED (R3). The fabric ledger's LOOK stages are
(sentinel, L1, L2, L3, hand_off), and the estate's ONE join between a
fabric decision and its consequence runs through `hand_off` rows keyed by
strategy id: the return router's `route()` refuses an outcome with no
hand_off row (P1), the data-gate fold reads 'gate: ready'/'gate:
not-ready' from hand_off findings (P6), and the latency fold joins the
creation ledger through them (P-R23). Measured on 2026-09-18: 25,725
ledger rows, ZERO with stage hand_off. Every one of those mechanisms was
therefore empty by construction, whatever the tester produced. What the
system did in the gap's absence: the creation loop consumed the targeting
table (attention_order, addendum 225) and the fabric never learned that
any row had become a strategy.

THE MECHANISM. At each fabric tick, every strategy the creation loop has
SPAWNED (the KC4 pool's REGISTERED episode rows carry strategy id,
instrument and date) on an instrument the targeting table carries is
written as ONE hand_off LOOK: patch from the universe snapshot, occurred
at the spawn date, findings carrying the creation loop's data-gate
verdict for that instrument (`data/loop_state/bg_data_gate.json`, edge
C10) or 'gate: unmeasured' when no record exists yet. Idempotent by
strategy id against the ledger itself. The fabric writes only its own
ledger (its ruled write authority); it reads the creation pool and never
writes it.

LIMIT, STATED: the join is on the CURRENT table. The fabric keeps no
history of past tables, so a strategy spawned on an instrument the table
carried then and dropped since is not credited here. That is a gap in the
table's own record, named, not papered over.

THE SPAWN DAY (F335 / CL-1415, 2026-12-11). A hand_off row is dated by
the day the strategy was BORN, read from the pool row's `registered_on`
(`trial_registry.registered_day`). It was dated by the pool row's `date`,
which in the creation loop's continuous mode is the cell's latest BAR date:
measured on the live ledger, 54 of 9,707 hand_off rows were dated 2022-2025
though recorded from 2026-09-18, and the latency fold showed a hand-off
years before the first sentinel. A pool row written before the field
existed says nothing about its birth day; its hand_off keeps the trial
date, a LOWER bound (data cannot postdate the run that read it; measured
within one day of the judge day for 294 of 297 judged strategies, and years
early on a stale series), and says so in its finding between
`SPAWN_DAY_MARK` and `SPAWN_DAY_END`. `ledger_folds.pipeline_latency`
trusts `occurred_at` only on a `SPAWN_RECORDED` row and reads every other
hand_off by the day the fabric recorded it, an upper bound.

DETERMINISM: dates are threaded; no clock. Read-only on every store but
the fabric ledger.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES, FabricEntry, FabricEvent, FabricLedger, LOOK_COST)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: F326 / CL-1406: a hand_off look's compute is UNMETERED (None), never 0.0.
_LOOK_COST = dict(LOOK_COST)

#: F335 / CL-1415: how a hand_off row's `occurred_at` was found, written into
#: its finding between these marks. `SPAWN_RECORDED`: the pool row's own
#: `registered_on`. `SPAWN_TRIAL_DATE`: the pool row recorded no birth day and
#: `occurred_at` is its trial date, a lower bound that is a BAR date in
#: continuous mode. A row with no mark predates this rule and is read as the
#: second kind (`ledger_folds.pipeline_latency`).
SPAWN_DAY_MARK = "[spawn day: "
SPAWN_DAY_END = "]"
SPAWN_RECORDED = "recorded"
SPAWN_TRIAL_DATE = ("unrecorded; occurred_at is the trial date, a lower "
                    "bound that is a bar date in continuous mode")


def spawned_strategies(pool_path) -> List[dict]:
    """(strategy_id, instrument, date) for every spawned strategy in the
    KC4 pool — REGISTERED rows of type 'episode' with a strategy id."""
    p = Path(pool_path)
    if not p.exists():
        return []
    out: Dict[str, dict] = {}
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if (r.get("event") != "REGISTERED" or r.get("trial_type") != "episode"
                or not r.get("strategy_id")):
            continue
        ib = str(r.get("instrument_bar_size") or "")
        inst = ib.split(" ")[0] if ib else ""
        if not inst:
            continue
        from adaptive_apex.research.trial_registry import registered_day
        out.setdefault(r["strategy_id"], {
            "strategy_id": r["strategy_id"], "instrument": inst,
            "bar": (ib.split(" ")[1] if " " in ib else "1d"),
            # the day the trial is ABOUT: a bar date in continuous mode
            "date": str(r.get("date") or ""),
            # F335 / CL-1415: the day it was BORN, None where unrecorded
            "registered_on": registered_day(r)})
    return list(out.values())


def gate_finding(gate_records: Mapping, instrument: str, bar: str) -> str:
    """'gate: ready' / 'gate: not-ready (...)' / 'gate: unmeasured ...' from
    the creation loop's data-gate record for this instrument."""
    # F03 (2026-10-12): the store keys `SYM@interval@vendor` since CP-VENDOR-4
    # and this lookup asked for `SYM` / `SYM@bar`, so every record written
    # since read "unmeasured" here (1,289 of 2,980 hand-off rows, measured).
    # The ONE resolver is the gate's own (`research/data_gate.record_key`).
    from adaptive_apex.research.data_gate import record_key
    key = record_key(instrument, bar, gate_records)
    rec = gate_records.get(key) if key is not None else None
    if not isinstance(rec, Mapping) or rec.get("ready") is None:
        return "gate: unmeasured (no data-gate record for this instrument yet)"
    if rec["ready"]:
        return ("gate: ready"
                + (f"; waivers {rec.get('waivers')}" if rec.get("waivers") else ""))
    return (f"gate: not-ready (hard {rec.get('hard_fails')}; "
            f"untestable cells {rec.get('untestable_cells')})")


def sync(*, ledger: FabricLedger, on: str, tick: str, pool_path,
         table_rows: Sequence[Mapping], snapshot_nodes: Iterable,
         gate_records: Optional[Mapping] = None) -> dict:
    """Write the missing hand_off rows. Returns the report."""
    # Idempotent by (strategy, gate state). DEFECT FOUND BY THE FIRST
    # PROBE, KEPT AS A NOTE: keyed by strategy alone, a row written before
    # the creation loop's gate record existed would carry 'gate:
    # unmeasured' forever. A measured verdict now earns ONE further row;
    # a measured row is final. The router joins on any hand_off row.
    existing: Dict[str, set] = {}
    for e in FabricLedger.read_all(ledger.path):
        if e.event is FabricEvent.LOOK and e.stage == "hand_off":
            f = e.findings or ""
            state = ("ready" if "gate: ready" in f else
                     "not-ready" if "gate: not-ready" in f else "unmeasured")
            existing.setdefault(e.strategy_id, set()).add(state)
    # F336 / CL-1432: every join below keys a fabric row by
    # creation_universe_sync.row_symbols and looks a spawn up through
    # spawn_symbols, exactly; a base cut made "ASML.US" and "ASML.AS" one
    # key, handing one listing down on the other's row, class and patch.
    from adaptive_apex.prospecting.creation_universe_sync import (
        lookup, row_symbols)
    table = {k: True for r in table_rows if r.get("instrument")
             for k in row_symbols(str(r.get("instrument")), r.get("venue"))}
    # F331 / CL-1412: the row's P-R40 stamp class, written onto the hand_off
    # finding so the boundary reads the class the row had when it was handed
    # down (the fabric keeps no table history). The key is
    # vindication_arms.stamp_class, the one boundary_learning weights by.
    from adaptive_apex.prospecting.vindication_arms import (
        CLASS_END, CLASS_MARK, stamp_class)
    class_of: Dict[str, str] = {}
    for r in table_rows:
        if r.get("instrument"):
            for k in row_symbols(str(r.get("instrument")), r.get("venue")):
                class_of.setdefault(k, stamp_class(r.get("stamps")))
    patch_of: Dict[str, str] = {}
    for n in snapshot_nodes:
        inst = getattr(n, "instrument", None) or (n.get("instrument") if isinstance(n, Mapping) else None)
        patch = getattr(n, "patch_id", None) or (n.get("patch_id") if isinstance(n, Mapping) else None)
        venue = getattr(n, "venue", None) or (n.get("venue") if isinstance(n, Mapping) else None)
        if inst and patch:
            for k in row_symbols(str(inst), venue):
                patch_of.setdefault(k, str(patch))
    gate_records = gate_records or {}
    rep = {"written": 0, "already_recorded": 0, "not_on_table": 0,
           "no_patch": 0, "findings": {}}
    for s in spawned_strategies(pool_path):
        sid, inst = s["strategy_id"], s["instrument"]
        if lookup(table, inst) is None:
            rep["not_on_table"] += 1
            continue
        patch = lookup(patch_of, inst)
        if patch is None:
            rep["no_patch"] += 1
            continue
        finding = gate_finding(gate_records, inst, s["bar"])
        state = ("ready" if finding.startswith("gate: ready") else
                 "not-ready" if finding.startswith("gate: not-ready")
                 else "unmeasured")
        states = existing.get(sid, set())
        if states & {"ready", "not-ready"} or state in states:
            rep["already_recorded"] += 1
            continue
        born = s.get("registered_on")
        how = SPAWN_RECORDED if born else SPAWN_TRIAL_DATE
        ledger.append(FabricEntry(
            entry_id=f"{tick}-handoff-{sid}-{state}", event=FabricEvent.LOOK,
            recorded_on=on, occurred_at=born or s["date"] or on, patch_id=patch,
            stage="hand_off", cost_vector=dict(_LOOK_COST),
            strategy_id=sid,
            findings=(f"{inst} {s['bar']}: spawned {born or 'on a day the pool did not record'} "
                      f"by the creation loop from a table row (its trial date "
                      f"{s['date'] or 'blank'} is the day the trial is about); "
                      f"{SPAWN_DAY_MARK}{how}{SPAWN_DAY_END}; {finding}; "
                      f"{CLASS_MARK}{lookup(class_of, inst)}{CLASS_END}; "
                      "join on the CURRENT table (no table history kept)")))
        rep["written"] += 1
        head = finding.split(" (")[0]
        rep["findings"][head] = rep["findings"].get(head, 0) + 1
    return rep
