"""P-R40's two arms, measured at a phase boundary — the input the passing
vindication step reads and no code wrote (F331 / CL-1412).

THE GAP, NAMED BEFORE THE BUILD (R3). `boundary_learning.step_weights`
compares the targeting table's handed-down rows against the shadow slice
(P-R40: "passes + matured shortfall-adjusted live contribution per row
handed down, vs the shadow slice counterfactual, per stamp class and per
level"). It read an `arms` key from `exploration_slice.json`; the file never
carried one and nothing wrote one (measured 2026-12-10, A6's fabric contract
step 3). So every boundary recorded "table arm 0 attempts < N_FLOOR",
which reads as a throughput deferral, while the truth was that the inputs
did not exist: the stamp-class weights were fixed at 1.0 for good.

WHAT THIS MEASURES, FROM STORES THAT ALREADY EXIST (no new count is made)
  * an ATTEMPT is one timing-judge held-out batch (`BG-<strategy id>`) of a
    strategy SPAWNED in the phase, read through the ONE judged-count reader,
    `research.judgement_record.reconcile`; a PASS is its `final_pass`. Rule B
    (Q4, 2026-12-10): a result handed back after the judge ruled. An OPEN
    batch is not an attempt yet: it is counted beside the arms, never as a
    fail.
  * the TABLE arm: attempts whose strategy has a fabric `hand_off` LOOK —
    the fabric's own record that a table row became a strategy.
  * the SHADOW arm: attempts NOT handed down whose instrument's patch was in
    the shadow slice (a `SHADOW_CHALLENGE` row, P-R5) ON THE SPAWN DATE, the
    patch read from that day's universe snapshot (the nearest earlier one
    when that day has none). Same-day membership is what makes it the slice's
    counterfactual and not "everything off the table".
  * the STAMP CLASS of a table attempt: the class its hand_off row recorded at
    hand-down (`stamp class <c> at hand-down`, written by `handoff.sync` from
    CL-1412 on); before that, the boundary table's class for the instrument,
    and the provenance of every class is counted on the record. An instrument
    on neither is `class unrecorded` and steps no weight.

STATED LIMITS, each on the record it writes:
  * the LIVE-CONTRIBUTION half of P-R40's metric is absent: no shortfall-
    adjusted contribution is attributed to any fabric decision (X1; the
    router's maturity legs are F283). It is written as absent, never 0.
  * PER LEVEL is degenerate: the table carries no attention level and every
    row is placed by the L0 sentinel (`rank_basis`), the attention ladder
    being unwired (fabric contract step 3, defect 7).

DETERMINISM: no clock; the boundary and phase dates are threaded. Read-only
on every store; the one write is `write_arms`, into the slice report the
step reads (a store in the fabric's named write set, C-G15).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence

from adaptive_apex.prospecting.creation_universe_sync import lookup, row_symbols
from adaptive_apex.prospecting.fabric_ledger import FabricEvent

#: The marker `handoff.sync` writes into a hand_off finding (CL-1412).
CLASS_MARK = "stamp class "
CLASS_END = " at hand-down"
UNRECORDED = "class unrecorded"
LIVE_ABSENT = ("absent: no matured shortfall-adjusted live contribution is "
               "attributed to any fabric decision (X1; the router's maturity "
               "legs, F283) — the arm is passes only, never a zero "
               "contribution")
LEVEL_NOTE = ("per level: degenerate — the table carries no attention level "
              "and every row is placed by the L0 sentinel (rank_basis); the "
              "attention ladder is unwired (fabric contract step 3, defect 7)")


def stamp_class(stamps: Optional[Mapping]) -> str:
    """The P-R40 class key — the same key `boundary_learning.stamp_classes`
    gives a table row, so a measured class and a weighted class match."""
    st = stamps or {}
    return f"{st.get('liquidity_tier', '?')}|{st.get('spread_tier', '?')}"


def class_at_handdown(findings: str) -> Optional[str]:
    f = findings or ""
    i = f.find(CLASS_MARK)
    if i < 0:
        return None
    j = f.find(CLASS_END, i)
    return f[i + len(CLASS_MARK):j] if j > i else None


class _Patches:
    """instrument -> patch on a given day, from the daily universe snapshots
    (`universe_u-YYYY-MM-DD.json`); the nearest earlier snapshot stands in
    for a day without one. Loaded lazily, once per snapshot."""

    def __init__(self, prospecting_dir: Path):
        self._paths = {p.name[len("universe_u-"):-len(".json")]: p
                       for p in Path(prospecting_dir).glob("universe_u-*.json")}
        self._days = sorted(self._paths)
        self._cache: Dict[str, Dict[str, str]] = {}

    def _map(self, day: str) -> Dict[str, str]:
        if day not in self._cache:
            out: Dict[str, str] = {}
            try:
                nodes = json.loads(self._paths[day].read_text(
                    encoding="utf-8")).get("nodes", [])
            except (OSError, ValueError):
                nodes = []
            for n in nodes:
                try:
                    p = f"{n['asset_class']}/{n['market']}/{n['segment']}"
                except (KeyError, TypeError):
                    continue
                # F336 / CL-1432: keyed by row_symbols, never a base cut,
                # so "ASML.AS" never reads "ASML.US"'s patch.
                for k in row_symbols(str(n.get("instrument")), n.get("venue")):
                    out.setdefault(k, p)
            self._cache[day] = out
        return self._cache[day]

    def of(self, instrument: str, on: str) -> Optional[str]:
        earlier = [d for d in self._days if d <= on]
        if not earlier:
            return None
        return lookup(self._map(earlier[-1]), instrument)


def _side() -> dict:
    return {"passes": 0, "attempts": 0}


def measure(*, repo, phase_start: str, phase_end: str,
            ledger_entries: Sequence, table_rows: Sequence[Mapping]) -> dict:
    """The two arms over strategies spawned in [phase_start, phase_end]."""
    from adaptive_apex.prospecting.handoff import spawned_strategies
    from adaptive_apex.research import judgement_record as JR
    from adaptive_apex.research import loop_record as LR

    repo = Path(repo)
    state = repo / "data" / "loop_state"
    pool = repo / "data" / "trials" / "kc4_pool.jsonl"
    record = JR.reconcile(pool=pool, passes=state / "bg_passes.jsonl",
                          failures=state / "bg_failures.jsonl",
                          events=state / LR.EVENTS_BASENAME)
    spawned = {s["strategy_id"]: s for s in spawned_strategies(pool)}

    handed: Dict[str, Optional[str]] = {}
    shadow_on: Dict[str, set] = {}
    for e in ledger_entries:
        if e.event is FabricEvent.LOOK and e.stage == "hand_off" and e.strategy_id:
            c = class_at_handdown(e.findings)
            if c is not None or e.strategy_id not in handed:
                handed[e.strategy_id] = c
        elif e.event is FabricEvent.SHADOW_CHALLENGE and e.patch_id:
            shadow_on.setdefault(str(e.occurred_at), set()).add(e.patch_id)
    table_class: Dict[str, str] = {}
    for r in table_rows:
        if r.get("instrument"):
            for k in row_symbols(str(r.get("instrument")), r.get("venue")):
                table_class.setdefault(k, stamp_class(r.get("stamps")))
    patches = _Patches(repo / "data" / "prospecting")

    table, shadow = _side(), _side()
    by_class: Dict[str, dict] = {}
    provenance = {"at hand-down": 0, "boundary table": 0, UNRECORDED: 0}
    other = {"off both arms": 0, "no patch that day": 0, "open batch": 0,
             "verdict unreadable": 0}
    for batch, r in sorted(record.items()):
        if r.get("judge") != JR.TIMING or not batch.startswith(JR.PREFIX):
            continue
        sid = batch[len(JR.PREFIX):]
        s = spawned.get(sid)
        if s is None or not (phase_start <= s["date"] <= phase_end):
            continue
        if r.get("status") not in (JR.ROW, JR.SUMMARY_ONLY):
            other["open batch"] += 1
            continue
        if r.get("final_pass") is None:
            other["verdict unreadable"] += 1
            continue
        ok = 1 if r["final_pass"] else 0
        if sid in handed:
            table["attempts"] += 1
            table["passes"] += ok
            cls = handed[sid]
            if cls is not None:
                provenance["at hand-down"] += 1
            else:
                cls = lookup(table_class, s["instrument"])
                if cls is not None:
                    provenance["boundary table"] += 1
                else:
                    cls = UNRECORDED
                    provenance[UNRECORDED] += 1
            c = by_class.setdefault(cls, _side())
            c["attempts"] += 1
            c["passes"] += ok
            continue
        patch = patches.of(s["instrument"], s["date"])
        if patch is None:
            other["no patch that day"] += 1
        elif patch in shadow_on.get(s["date"], ()):
            shadow["attempts"] += 1
            shadow["passes"] += ok
        else:
            other["off both arms"] += 1

    def _y(side):
        return side["passes"] / side["attempts"] if side["attempts"] else None

    return {
        "phase": [phase_start, phase_end],
        "table": table, "shadow": shadow, "by_class": by_class,
        "class_provenance": provenance, "not_in_either_arm": other,
        # the keys the step read before CL-1412, kept so the record answers
        # the same question in the same words
        "table_yield": _y(table), "shadow_yield": _y(shadow),
        "table_attempts": table["attempts"],
        "live_contribution": None, "live_contribution_basis": LIVE_ABSENT,
        "level": LEVEL_NOTE,
        "basis": ("P-R40 arms (CL-1412): attempt = an answered timing-judge "
                  "batch of a strategy spawned in the phase "
                  "(judgement_record.reconcile), pass = its final_pass (Rule "
                  "B, Q4); table = handed down (fabric hand_off LOOK); shadow "
                  "= not handed down, its patch in the shadow slice on the "
                  "spawn date (SHADOW_CHALLENGE, P-R5; that day's universe "
                  "snapshot)"),
    }


def write_arms(slice_path, arms: Mapping, *, on: str) -> dict:
    """Write the arms into the slice report the step reads, keeping every
    field the ratified slice formula wrote (2026-09-04)."""
    from adaptive_apex.runtime import durable_replace as _dr
    p = Path(slice_path)
    try:
        report = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        report = {}
    report["arms"] = dict(arms)
    report["arms_measured_on"] = on
    _dr.write_text(p, json.dumps(report, indent=2, sort_keys=True),
                   encoding="utf-8")
    return report
