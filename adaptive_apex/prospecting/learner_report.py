"""The fabric's learners, RECORDED each tick and FED TO NOTHING (P-R14, P-R15,
C-L3, C-L13, C-G4, C-D11).

F327 / CL-1408, PROVISIONAL on R-CL1408-1 ("record every learner this phase,
feed none, calibrate the detector"; research/R-CL1408-1-fabric-learners.md
section 8 and its post-gate step 3 in section 10; gate
scripts/mc_r_cl1408_1_detector.py against pre-registration 8f49324c). Built
while the ruling is asked of Hussain.

THE GAP, NAMED (R3). Each learner was built with its own tests and none was
on the tick's path: the change detector never ran, so `derived_discount`
was never fed and the index never forgot while every basis said "SW-UCB
form"; the data-gate ready rate was written and entered nothing; the
screening yield was never computed; the tier grid was computed and
discarded. A boundary ruling on any feed had no phase of record to read.

WHAT IT RECORDS (each a figure with its basis; none enters the index):
1. FORGETTING. The Page-Hinkley detector on each patch's daily sentinel
   yield (quality-passed anomaly flags / looks), with lambda CALIBRATED: the
   smallest lambda on the gate's grid (0.05 x 2^k, k = 0..10, the shipped
   value and its doublings, pre-registered 8f49324c) at which the patches'
   yields, each SHUFFLED with a seeded generator (change removed, same
   values), alarm on at most ONE instant across the patch set over the
   horizon (Garivier-Moulines count instants; S6 calibrates to one false
   alarm in a stationary scenario). Breakpoints are the alarm INSTANTS on
   the real yields; gamma and the window come from `derived_discount` on
   them. The shipped lambda's figures are printed beside, so the record
   shows why it is not used (step 1: alarms on 95 of 102 days). The gate
   found the calibrated detector honest under no change and nearly blind to
   real jumps on yields this coarse: the record says so and decides nothing.
2. READY RATE. Per patch: ready, not-ready and P-R9 proposals counted
   APART (a proposal is unfetched data, not a refusal); the raw rate over
   verdicts; and the rate shrunk toward the pooled rate by a beta prior whose
   strength is derived each tick by the method of moments over the patch
   set (Efron 2010, S4: indirect evidence; derived from data, never
   chosen). Where the moments do not identify a prior, no shrinkage, said.
3. SCREENING YIELD. Per patch: verdicted nodes and the APPROVED share.
   Recorded only; feeding it would use a compliance screen as an attention
   signal (pre-mortem iii), which is his.
4. TIER GRID. One row per phase, the first allocating tick's grid, appended.

DETERMINISM: dates, the seed and every input are supplied; no clock (S8).
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import derived_discount
from adaptive_apex.prospecting.change_detector import PH_LAMBDA, page_hinkley_flags
from adaptive_apex.prospecting.fabric_ledger import FabricEntry, FabricEvent

#: The calibration grid, the gate's own (pre-registration 8f49324c): the
#: shipped lambda and its doublings.
LAMBDA_GRID = tuple(PH_LAMBDA * 2 ** k for k in range(11))
#: At most this many false-alarm INSTANTS across the patch set on the
#: shuffled yields (S6: "one false alarm in a stationary scenario").
FALSE_ALARM_INSTANTS = 1
REPORT_NAME = "learner_report.json"
TIER_HISTORY_NAME = "tier_grid_history.jsonl"
USE = ("RECORDED, FED TO NOTHING (R-CL1408-1, PROVISIONAL): each feed is "
       "a ruling at the phase boundary on these figures")


def sentinel_yields(entries: Sequence[FabricEntry]
                    ) -> Dict[str, Dict[str, float]]:
    """{patch: {day: share of that day's sentinel looks that are
    quality-passed anomaly flags}}, from the ledger."""
    counts: Dict[str, Dict[str, list]] = {}
    for e in entries:
        if (e.event is not FabricEvent.LOOK or e.stage != "sentinel"
                or not e.patch_id):
            continue
        f = e.findings or ""
        c = counts.setdefault(e.patch_id, {}).setdefault(e.recorded_on, [0, 0])
        c[0] += 1
        c[1] += 1 if ("quality=PASS" in f and "anomaly=True" in f) else 0
    return {p: {d: b / a for d, (a, b) in sorted(v.items())}
            for p, v in sorted(counts.items())}


def _flags(ys: Sequence[float], lam: float) -> Tuple[int, ...]:
    return page_hinkley_flags(list(ys), lam=lam)[0]


def alarm_instants(yields: Mapping[str, Mapping[str, float]], lam: float
                   ) -> set:
    """The distinct DAYS on which any patch alarms at `lam`."""
    out: set = set()
    for _p, by_day in sorted(yields.items()):
        days = sorted(by_day)
        for i in _flags([by_day[d] for d in days], lam):
            out.add(days[i])
    return out


def calibrated_lambda(yields: Mapping[str, Mapping[str, float]], *, seed: int
                      ) -> Tuple[float, str]:
    """The smallest grid lambda at which the SHUFFLED yields alarm on at most
    FALSE_ALARM_INSTANTS instants across the patch set."""
    rng = random.Random(seed)
    shuffled = {}
    for p, by_day in sorted(yields.items()):
        days = sorted(by_day)
        vals = [by_day[d] for d in days]
        rng.shuffle(vals)
        shuffled[p] = dict(zip(days, vals))
    for lam in LAMBDA_GRID:
        n = len(alarm_instants(shuffled, lam))
        if n <= FALSE_ALARM_INSTANTS:
            return lam, (f"calibrated on shuffled yields (seed {seed}): "
                         f"{n} false-alarm instant(s) at lambda {lam:g}, the "
                         f"smallest on the pre-registered grid with at most "
                         f"{FALSE_ALARM_INSTANTS}")
    lam = LAMBDA_GRID[-1]
    return lam, (f"grid exhausted: even lambda {lam:g} alarms on "
                 f"{len(alarm_instants(shuffled, lam))} shuffled instants; "
                 "the figure below is not calibrated")


def forgetting_record(entries: Sequence[FabricEntry], *, seed: int) -> dict:
    ys = sentinel_yields(entries)
    days = sorted({d for v in ys.values() for d in v})
    if len(days) < 2:
        return {"basis": "fewer than 2 sentinel days: nothing to detect",
                "horizon": len(days)}
    lam, lam_basis = calibrated_lambda(ys, seed=seed)
    cal = alarm_instants(ys, lam)
    ship = alarm_instants(ys, PH_LAMBDA)
    T = len(days)
    d_cal = derived_discount(breakpoints=len(cal), horizon=T)
    d_ship = derived_discount(breakpoints=len(ship), horizon=T)
    return {
        "horizon": T, "first_day": days[0], "last_day": days[-1],
        "patches": len(ys), "lambda": lam, "lambda_basis": lam_basis,
        "alarm_instants": len(cal), "last_alarm_days": sorted(cal)[-5:],
        "gamma": round(d_cal["gamma"], 6), "window": round(d_cal["window"], 3),
        "shipped": {"lambda": PH_LAMBDA, "alarm_instants": len(ship),
                    "gamma": round(d_ship["gamma"], 6),
                    "window": round(d_ship["window"], 3)},
        "basis": ("Page-Hinkley, breakpoints counted as instants; "
                  + d_cal["basis"] + ". The gate (R-CL1408-1 section 10) "
                  "found the calibrated detector honest under no change "
                  "and blind to most real jumps on yields this coarse"),
        "use": USE,
    }


def ready_record(entries: Sequence[FabricEntry]) -> dict:
    """The data-gate ready rate with proposals apart, raw and shrunk."""
    per: Dict[str, list] = {}   # patch -> [ready, not_ready, proposals]
    for e in entries:
        if not e.patch_id:
            continue
        if e.event is FabricEvent.ACQUISITION_PROPOSAL:
            per.setdefault(e.patch_id, [0, 0, 0])[2] += 1
        elif e.event is FabricEvent.LOOK and e.stage == "hand_off":
            t = (e.findings or "").lower()
            if "gate: ready" in t:
                per.setdefault(e.patch_id, [0, 0, 0])[0] += 1
            elif "gate: not-ready" in t:
                per.setdefault(e.patch_id, [0, 0, 0])[1] += 1
    rated = {p: (r, n) for p, (r, n, _q) in per.items() if r + n > 0}
    tot_r = sum(r for r, _n in rated.values())
    tot = sum(r + n for r, n in rated.values())
    pool = tot_r / tot if tot else None
    strength, s_basis = _moments_strength(rated, pool)
    patches = {}
    for p, (r, n, q) in sorted(per.items()):
        v = r + n
        raw = r / v if v else None
        shrunk = (None if raw is None or pool is None else
                  raw if strength is None else
                  (r + strength * pool) / (v + strength))
        patches[p] = {"ready": r, "not_ready": n, "proposals": q,
                      "raw": None if raw is None else round(raw, 6),
                      "shrunk": None if shrunk is None else round(shrunk, 6)}
    return {"pool": None if pool is None else round(pool, 6),
            "prior_strength": strength, "prior_basis": s_basis,
            "patches": patches,
            "basis": ("verdicts on hand_off looks; P-R9 proposals counted "
                      "APART, never as refusals (unfetched data is not a "
                      "not-ready verdict)"),
            "use": USE}


def _moments_strength(rated: Mapping[str, Tuple[int, int]],
                      pool: Optional[float]) -> Tuple[Optional[float], str]:
    """Beta prior strength a+b by the method of moments over the patches'
    raw rates, corrected for binomial noise (mean n). Derived from data each
    tick; None, said, when the moments do not identify one."""
    if pool is None or len(rated) < 3 or pool in (0.0, 1.0):
        return None, "not identified (fewer than 3 rated patches or a pooled rate of 0 or 1): no shrinkage"
    rates = [r / (r + n) for r, n in rated.values()]
    k = len(rates)
    var = sum((x - pool) ** 2 for x in rates) / (k - 1)
    inv_n = sum(1.0 / (r + n) for r, n in rated.values()) / k
    noise = pool * (1 - pool) * inv_n
    between = var - noise
    if between <= 0:
        return None, (f"not identified: between-patch variance {var:.5f} is "
                      f"within binomial noise {noise:.5f}: no shrinkage")
    s = pool * (1 - pool) / between - 1.0
    if s <= 0:
        return None, "not identified: method of moments gives a non-positive strength: no shrinkage"
    return round(s, 4), (f"derived from data: method of moments over {k} "
                         f"rated patches (between-patch variance "
                         f"{between:.5f} after binomial noise)")


def screening_record(nodes, get_verdict) -> dict:
    """Per patch: nodes with a verdict and the APPROVED share. `get_verdict`
    is (instrument, venue) -> verdict or None, the gate's bucket store."""
    from adaptive_apex.prospecting.screening_gate import APPROVED
    per: Dict[str, list] = {}
    for n in nodes:
        v = get_verdict(n.instrument, n.venue)
        c = per.setdefault(n.patch_id, [0, 0, 0])
        c[0] += 1
        if v is not None:
            c[1] += 1
            c[2] += 1 if v.bucket == APPROVED else 0
    return {"patches": {p: {"nodes": a, "verdicted": b, "approved": c,
                            "yield": round(c / b, 6) if b else None}
                        for p, (a, b, c) in sorted(per.items())},
            "basis": "the screen-on-touch bucket store's verdicts per node",
            "use": USE + "; feeding it would use a compliance screen as an "
                         "attention signal (pre-mortem iii), his"}


def record_tier_grid(path, *, phase: str, on: str, tick_id: str,
                     grid: Mapping) -> bool:
    """Append the phase's tier grid once (the first allocating tick of the
    phase); True if a row was written."""
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    from adaptive_apex.governance.locked_append import open_append
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8") as fh:
            for line in _jsonl_rows.lines(fh, str(p)):  # CL-544 NUL tail
                try:
                    if json.loads(line).get("phase") == phase:
                        return False
                except ValueError:
                    continue
    row = {"phase": phase, "on": on, "tick": tick_id,
           "grid": {t: dict(v) for t, v in sorted(grid.items())},
           "basis": "allocate_attention's tier grid (R-CL-14's split), first allocating tick of the phase",
           "use": USE}
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return True


def build_report(*, entries: Sequence[FabricEntry], on: str, seed: int,
                 nodes=(), get_verdict=None) -> dict:
    return {"on": on, "use": USE,
            "forgetting": forgetting_record(entries, seed=seed),
            "ready_rate": ready_record(entries),
            "screening_yield": (screening_record(nodes, get_verdict)
                                if get_verdict is not None else
                                {"basis": "no gate supplied: not recorded"})}


def summary(report: Mapping) -> str:
    f = report.get("forgetting", {})
    r = report.get("ready_rate", {})
    s = report.get("screening_yield", {}).get("patches", {})
    if "gamma" in f:
        fx = (f"forgetting gamma {f['gamma']} window {f['window']} on "
              f"{f['alarm_instants']} instant(s) at lambda {f['lambda']:g} "
              f"(shipped lambda: {f['shipped']['alarm_instants']} instants, "
              f"gamma {f['shipped']['gamma']})")
    else:
        fx = f"forgetting: {f.get('basis')}"
    return (f"learners (recorded, fed to nothing): {fx}; ready rate pool "
            f"{r.get('pool')} prior {r.get('prior_strength')} over "
            f"{len(r.get('patches', {}))} patch(es); screening yield on "
            f"{sum(1 for v in s.values() if v['verdicted'])} patch(es)")
