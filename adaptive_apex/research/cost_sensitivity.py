"""Cost sensitivity as a STANDING MEASUREMENT — build order line 12
(item 10), built 2026-09-19. Ledger addendum 293's item-10 text is the
specification; Hussain's origin question, verbatim there: "if we have a
range for crypto from different vendors from 33 to 200 bps, we need to
understand at what points the strategies' pass ratio goes down
proportionally higher".

THE GAP, NAMED (R3). scripts/counterfactual_cost_rejudge.py answered the
question ONCE (rt33_full: 2,048 crypto cells, 1,240 judged, 1 pass at 33
bps, 10,656 s on 32 workers) and stopped. Nothing re-asks it; nothing
turns its rows into a curve; the allocator (item 9) has no elasticity
input and a venue-tier decision has nothing measured to read. What the
estate did in the gap's absence: argued the venue question from the
toll-gate leg alone, or not at all.

WHAT THIS DOES THAT THE SPEC'S CHECK DOES NOT REQUIRE
======================================================
- TWO LEGS, EACH LABELLED BY WHAT IT IS. The TOLL leg is EXACT and
  instant: every toll row on bg_progress records the cell's gross
  capture per trip, which is cost-independent, so "cells clearing the
  toll at cost x" is a count, not an estimate — for EVERY class, not
  only crypto. The JUDGED leg is SAMPLED: the runner re-judges a seeded
  sample per cost point inside a time budget, and its pass rate carries
  a score interval. The summary never lets a sampled figure read as an
  exact one.
- CENSORING IS DECLARED, NEVER READ AS ZERO. At the loop's own pass rate
  (rt33_full: 1 in 1,240 judged) a weekly budget of ~100 judged cells per
  point sees no pass at ANY cost. A point whose interval's upper bound,
  scaled to the class's candidate cells, is still below one pass is
  CENSORED — "the sample cannot resolve a pass here" — and the half-cost
  on that leg is reported as not computable with that reason. A curve of
  zeros with no such flag would be a fabricated "nothing passes".
- THE ELASTICITY IS A HALF-COST PER LEG. The cost at which the count
  halves relative to the cheapest grid point, by linear interpolation on
  the exact toll curve (always computable) and on the judged curve
  (where not censored). Two numbers, each with its basis, because the
  question "which venue tier is worth paying for" is answered by both:
  the toll leg says how many cells can even be TRIED, the judged leg how
  many SURVIVE.
- THE PER-CLASS COST IS THE REGISTRY'S, WITH THE LOOP'S DISAGREEMENT
  MEASURED. The grid for crypto is RULED (item 10's text: 20/33/50/66/
  80/100/120/140/160/200); for fx and equity it is the registry round
  trip at the cycle day times a tier ladder (0.5/0.75/1/1.5/2, CHOSEN A
  PRIORI, UNRULED — "the next venue tier" is unmeasured for those
  classes). The toll rows on record show what the LOOP priced each class
  at (crypto 160; fx 11 AND 4; equity 11 — measured 2026-09-19 over
  110,203 rows); the summary carries that beside the registry figure so
  the disagreement (addendum 318, loose end 3) is on the page.
- THE COUNTED-TRIALS LEDGER IS PROVED UNTOUCHED, PER RUN. The weekly
  script hashes data/trials/kc4_pool.jsonl before and after and writes
  both digests into the summary; a run that changed it is a RED summary,
  not a silent one.
  *Dated correction, 2026-10-07 (CL-88):* the whole-file digest could not
  do this — the creation loop appends to the pool every cycle, so the digest
  changed on a normal night and a leak read the same. The proof is now `adaptive_apex/research/pool_witness.py` — the pre-run
  prefix proved byte-identical, each appended row attributed (the run's
  marker, an unmarked kind, or the loop's), and the re-judge workers'
  isolation proof (an audit hook refusing every write-capable open of the
  live pool). `untouched` keeps its meaning to its reader: THIS run wrote
  nothing into the pool and its history is intact. The two digests stay on
  the summary as the prefix digest before and the whole file after.

DETERMINISM: no clock (run_on is threaded); the judged sample is drawn
with a seed carried on the summary; the toll leg is a pure fold.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The crypto grid, RULED — addendum 293's item-10 text, verbatim:
#: "crypto: 20/33/50/66/80/100/120/140/160/200 bps rt".
CRYPTO_GRID_BPS: Tuple[float, ...] = (20, 33, 50, 66, 80, 100, 120, 140, 160, 200)
#: The tier ladder for classes whose grid is "the registry figure ± the
#: next venue tier" (item 10's text) — the next tier is UNMEASURED for
#: fx and equity, so a symmetric ladder stands in. CHOSEN A PRIORI,
#: UNRULED; the summary carries the label.
TIER_LADDER: Tuple[float, ...] = (0.5, 0.75, 1.0, 1.5, 2.0)
#: The toll multiple the loop applies (hunt_config.min_capture_toll_
#: multiple, 1.0 by its R1 basis); threaded, this is only the default.
DEFAULT_TOLL_MULTIPLE = 1.0
#: z for the binomial score interval on the sampled leg (Newcombe 1998's
#: recommended interval). Conventional 95%, a priori.
SCORE_Z = 1.96

TOLL = re.compile(r"toll gate: (-?[\d.]+)bps/trip < ([\d.]+)x cost (\d+)bps")

CENSORED = "CENSORED"
RESOLVED = "RESOLVED"


class CostSensitivityMisuse(Exception):
    """Asked in a way the measurement cannot answer honestly."""


def class_of(sym: str) -> str:
    s = (sym or "").upper()
    if s.endswith(".CC"):
        return "crypto"
    if s.endswith(".FOREX"):
        return "fx"
    if s.endswith(".COMM"):
        return "commodity"
    if "." in s:
        return "equity"
    return "other"


def sha256_of(path) -> Optional[str]:
    p = Path(path)
    if not p.exists():
        return None
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------- toll leg

def fold_toll_rows(progress_lines: Iterable[str]) -> dict:
    """One pass over bg_progress: per class, the best recorded capture per
    cell (cost-independent) and the cost figure the LOOP priced the cell
    at (what the row says, counted so a disagreement is visible)."""
    best: Dict[str, Dict[Tuple[str, str, str], float]] = {}
    priced_at: Dict[str, Dict[str, int]] = {}
    for line in _jsonl_rows.lines(progress_lines):
        try:
            r = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        m = TOLL.match(str(r.get("outcome", "")))
        if not m:
            continue
        parts = str(r.get("cell", "")).split("|")
        if len(parts) < 2:
            continue
        head = parts[0]
        sym = head.split("@")[0]
        iv = "1d"
        if len(parts) >= 3 and parts[2].startswith("@"):
            iv = parts[2][1:]
        elif "@" in head:
            iv = head.split("@", 1)[1]
        cls = class_of(sym)
        key = (sym, parts[1], iv)
        cap = float(m.group(1))
        best.setdefault(cls, {})
        best[cls][key] = max(best[cls].get(key, -1e9), cap)
        priced_at.setdefault(cls, {})
        priced_at[cls][m.group(3)] = priced_at[cls].get(m.group(3), 0) + 1
    return {"best_capture": best, "loop_priced_at_bps": priced_at}


def fold_judged_rows(lines: Iterable[str], *, cleared_at_by_class: Mapping[str, float]
                     ) -> Dict[str, Dict[Tuple[str, str, str], Tuple[Optional[float], float]]]:
    """Cells that CLEARED the toll (they leave no toll row) and reached the
    judge — bg_failures + bg_passes rows. Per class: key -> (capture per
    trip where the row's F28 block carries it, else None; the cost the
    loop priced the class at when the cell cleared). Found by this
    build's break-test: without these the curve undercounts at every
    cost below the recorded one, and fx / equity read zero."""
    out: Dict[str, Dict[Tuple[str, str, str], Tuple[Optional[float], float]]] = {}
    for line in _jsonl_rows.lines(lines):
        try:
            r = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        inst = str(r.get("instrument") or "")
        if not inst:
            continue
        cls = class_of(inst)
        key = (inst, str(r.get("family") or ""), str(r.get("interval") or "1d"))
        cap = ((r.get("f28") or {}).get("cost_dial_bps"))
        cap = float(cap) if isinstance(cap, (int, float)) else None
        cleared = float(cleared_at_by_class.get(cls, 0.0))
        prev = out.setdefault(cls, {}).get(key)
        if prev is None or (cap is not None and (prev[0] is None or cap > prev[0])):
            out[cls][key] = (cap, cleared)
    return out


def dominant_loop_cost(priced_at: Mapping[str, int]) -> Optional[float]:
    """The cost figure most toll rows of a class were priced at."""
    if not priced_at:
        return None
    return float(max(priced_at, key=lambda k: (priced_at[k], -float(k))))


def toll_curve(best_capture: Mapping[Tuple[str, str, str], float],
               grid: Sequence[float], *, multiple: float = DEFAULT_TOLL_MULTIPLE,
               judged: Optional[Mapping[Tuple[str, str, str], Tuple[Optional[float], float]]] = None
               ) -> List[dict]:
    """Cells clearing the toll at each cost: capture >= multiple x cost.
    EXACT for every cell whose capture is on the record (toll rows; judged
    rows with an F28 block). A judged cell WITHOUT a recorded capture is
    known only to have cleared the cost it was priced at: it counts at
    every cost <= that, and above it sits in `unknown_above_recorded` —
    a declared band, never a guess either way."""
    judged = judged or {}
    caps = dict(best_capture)
    unknown: List[float] = []
    for key, (cap, cleared) in judged.items():
        if cap is not None:
            caps[key] = max(caps.get(key, -1e9), cap)
        elif key not in caps:
            unknown.append(cleared)
    out = []
    for x in grid:
        x = float(x)
        n = sum(1 for c in caps.values() if c >= multiple * x)
        n_unknown_in = sum(1 for cl in unknown if x <= cl)
        n_unknown_above = len(unknown) - n_unknown_in
        out.append({"cost_rt_bps": x, "cells_clearing_toll": n + n_unknown_in,
                    "exact_cells": n, "cleared_unknown_capture": n_unknown_in,
                    "unknown_above_recorded": n_unknown_above,
                    "of_cells": len(caps) + len(unknown)})
    return out


# ------------------------------------------------------------- judged leg

def score_interval(k: int, n: int, z: float = SCORE_Z) -> Tuple[float, float, float]:
    if n <= 0:
        return (0.0, 0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, centre - half), min(1.0, centre + half))


#: The rule of three: to see at least one event with ~95% probability at
#: rate p you need n >= 3/p. Conventional (Hanley & Lippman-Hand 1983);
#: a priori as a threshold, the rate it is applied to is DERIVED.
RULE_OF_THREE = 3.0


def judged_point(*, cost_rt_bps: float, judged: int, final_pass: int,
                 candidate_cells: int, reference_pass_rate: float,
                 rows: Sequence[Mapping] = ()) -> dict:
    """One sampled grid point. `candidate_cells` is the toll-clearing count
    at this cost (the population the sample stands for). CENSORED when no
    pass was seen AND the sample is smaller than the rule of three
    demands at the REFERENCE pass rate (the loop's own judged pass rate,
    threaded in with its basis): such a sample was never likely to see
    one, so its zero says nothing. HARNESS DEFECT, found by this build's
    break-test: the first rule ("score-interval upper bound x population < 1")
    read a zero at n = 100 as RESOLVED, because an upper bound scaled to
    a population of hundreds is almost never below one pass."""
    if reference_pass_rate is None or reference_pass_rate <= 0:
        raise CostSensitivityMisuse(
            "a reference pass rate > 0 is required to say whether a zero is "
            "a finding or a small sample; None would read every zero as resolved")
    p, lo, hi = score_interval(final_pass, judged)
    expected_hi = hi * candidate_cells
    needed = RULE_OF_THREE / float(reference_pass_rate)
    status = RESOLVED if (final_pass > 0 or judged >= needed) else CENSORED
    if judged == 0:
        status = CENSORED
    doors: Dict[str, Dict[str, int]] = {}
    kc4_pass = 0
    for r in rows:
        for d, v in (r.get("g1_doors") or {}).items():
            doors.setdefault(d, {"PASSED": 0, "other": 0})
            doors[d]["PASSED" if v == "PASSED" else "other"] += 1
        if r.get("kc4_pass"):
            kc4_pass += 1
    door_rates = {d: (c["PASSED"] / (c["PASSED"] + c["other"]))
                  for d, c in doors.items() if (c["PASSED"] + c["other"])}
    return {"cost_rt_bps": float(cost_rt_bps), "judged": judged,
            "final_pass": final_pass, "pass_rate": p,
            "pass_rate_ci95": [lo, hi], "candidate_cells": candidate_cells,
            "passes_expected_ci95": [lo * candidate_cells, expected_hi],
            "status": status,
            "reference_pass_rate": float(reference_pass_rate),
            "judged_needed_rule_of_three": math.ceil(needed),
            "why": ("" if status == RESOLVED else
                    f"a sample of {judged} judged cell(s) with no pass cannot "
                    f"resolve a pass at this cost: at the reference rate "
                    f"{reference_pass_rate:.2e} the rule of three needs "
                    f"{math.ceil(needed)} judged to expect to see one"),
            "door_pass_rates": door_rates,
            "kc4_pass_rate": (kc4_pass / len(rows)) if rows else None}


#: F287 / CL-1232 (2026-12-24): the judged leg was censored BY CONSTRUCTION.
#: Measured on the live tree's stores (research/R-CL1232-judged-leg-by-
#: construction.md): the reference rate was every class's (57 / 7,220, mostly
#: equity) while the leg judges crypto, whose own record is 1 in 2,228, so a
#: zero at the all-class need (~375) read RESOLVED with P(0 | crypto) ~ 0.85;
#: one fixed seed re-judged the same cells each week (3,704 judged rows over
#: 36 runs, ~1,450 distinct); ascending order skipped the registry's own 160
#: bps in 8 of the last 9 runs; and each run read only its own ~10 cells a
#: point. The four helpers below are the mechanism: the class's own rate, a
#: seed per run and point, the registry point first, and the pooled count.

def class_judged_counts(pass_lines: Iterable[str], fail_lines: Iterable[str]
                        ) -> Dict[str, Dict[str, int]]:
    """Per class, the loop's own judged record: {cls: {passes, judged}}.
    A pass is a bg_passes row, a judged cell any bg_passes or bg_failures
    row; the class is the row's instrument's (`class_of`)."""
    out: Dict[str, Dict[str, int]] = {}
    for lines, is_pass in ((pass_lines, True), (fail_lines, False)):
        for line in _jsonl_rows.lines(lines):
            try:
                r = json.loads(line)
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(r, dict):
                continue
            c = out.setdefault(class_of(str(r.get("instrument") or "")),
                               {"passes": 0, "judged": 0})
            c["judged"] += 1
            c["passes"] += 1 if is_pass else 0
    return out


def judging_order(grid: Sequence[float], registry_rt_bps: Optional[float]) -> List[float]:
    """The order the budget judges the grid in: the point nearest the
    registry's own round trip FIRST, then outward by distance, a tie to the
    dearer point (it is nearer the venue tiers above the registry the
    question is about). Without a registry figure the ruled ascending order
    stands. CHOSEN A PRIORI: a budget that runs out must run out FAR from
    the cost the loop actually pays, not at it."""
    g = list(grid)
    if registry_rt_bps is None:
        return g
    r = float(registry_rt_bps)
    return sorted(g, key=lambda x: (abs(float(x) - r), -float(x)))


def point_seed(base_seed: int, run_on: str, cost_rt_bps: float) -> int:
    """A seed per (run day, grid point), derived from the base seed: two
    runs draw (almost) disjoint samples, a same-day restart the same one.
    Deterministic (S8): the run day is threaded, never read."""
    key = f"{int(base_seed)}|{run_on}|{float(cost_rt_bps)}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(key).digest()[:4], "big") & 0x7FFFFFFF


_RUN_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _cell_key(row: Mapping) -> Optional[str]:
    c = row.get("cell")
    return json.dumps(c, sort_keys=True) if c not in (None, "", []) else None


def pooled_judged(root, *, cost_rt_bps: float, through: str) -> dict:
    """One grid point's judged count POOLED over every dated run folder up to
    and including `through` (artifacts/counterfactual/<YYYY-MM-DD>/rt<cost>/).
    A cell judged in two runs counts once, its newest judgement standing; a
    run's judged cells without a cell key (an older runner) count as they
    are, never merged. Folders that are not a run day (rt33_full, a
    "-partial-rerun") are not runs and are left out, named in `ignored`.

    Pooling spans releases: the judge a cell met is the one its run carried,
    and `releases` names them. That is the declared cost of pooling; the
    alternative (one run's ~10 cells a point) can never resolve."""
    base = Path(root) / "artifacts" / "counterfactual"
    sub = f"rt{int(float(cost_rt_bps))}"
    by_cell: Dict[str, Tuple[bool, Mapping]] = {}
    unkeyed_judged = unkeyed_pass = 0
    runs: List[str] = []
    releases = set()
    ignored: List[str] = []
    for d in (sorted(base.iterdir()) if base.is_dir() else ()):
        if not (d / sub / "summary.json").is_file():
            continue
        if not _RUN_DAY.match(d.name):
            ignored.append(d.name)
            continue
        if d.name > str(through):
            continue
        try:
            summ = json.loads((d / sub / "summary.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ignored.append(f"{d.name} (summary unreadable)")
            continue
        t = summ.get("tally") or {}
        rows = []
        rp = d / sub / "rows.jsonl"
        if rp.is_file():
            for line in _jsonl_rows.lines(rp.read_text(encoding="utf-8").splitlines()):
                try:
                    r = json.loads(line)
                except (json.JSONDecodeError, TypeError):
                    continue
                if isinstance(r, dict):
                    rows.append(r)
        keyed = [(k, r) for r in rows for k in (_cell_key(r),) if k]
        for k, r in keyed:
            by_cell[k] = (bool(r.get("final_pass")), r)
        unkeyed_judged += max(0, int(t.get("judged") or 0) - len(keyed))
        unkeyed_pass += max(0, int(t.get("final_pass") or 0)
                            - sum(1 for _k, r in keyed if r.get("final_pass")))
        runs.append(d.name)
        day = d / "summary.json"
        if day.is_file():
            try:
                rel = json.loads(day.read_text(encoding="utf-8")).get("release")
            except (OSError, ValueError):
                rel = None
            if rel:
                releases.add(str(rel))
    return {"cost_rt_bps": float(cost_rt_bps),
            "judged": len(by_cell) + unkeyed_judged,
            "final_pass": sum(1 for v in by_cell.values() if v[0]) + unkeyed_pass,
            "distinct_cells": len(by_cell), "unkeyed_judged": unkeyed_judged,
            "runs": runs, "releases": sorted(releases), "ignored": ignored,
            "rows": [v[1] for v in by_cell.values()]}


def read_judged_artifacts(root, *, run_on: str) -> Dict[str, dict]:
    """The runner's per-cost outputs for one run day, keyed by cost:
    artifacts/counterfactual/<run_on>/rt<cost>/{summary.json,rows.jsonl}."""
    base = Path(root) / "artifacts" / "counterfactual" / run_on
    out = {}
    if not base.exists():
        return out
    for d in sorted(base.iterdir()):
        s = d / "summary.json"
        if not s.exists():
            continue
        try:
            summ = json.loads(s.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        rows = []
        rp = d / "rows.jsonl"
        if rp.exists():
            for line in _jsonl_rows.lines(rp.read_text(encoding="utf-8").splitlines()):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        out[str(float(summ.get("cost_rt_bps")))] = {"summary": summ, "rows": rows}
    return out


# -------------------------------------------------------------- half-cost

def half_cost(curve: Sequence[Mapping], *, value_key: str,
              cost_key: str = "cost_rt_bps") -> dict:
    """The cost at which `value_key` first falls to half its value at the
    cheapest grid point, by linear interpolation between grid points.
    None with a reason where the curve cannot answer: fewer than two
    points, a zero at the cheapest point, or never halving on the grid."""
    pts = sorted(((float(c[cost_key]), float(c[value_key])) for c in curve
                  if c.get(value_key) is not None), key=lambda t: t[0])
    if len(pts) < 2:
        return {"half_cost_bps": None, "why": "fewer than two grid points"}
    x0, y0 = pts[0]
    if y0 <= 0:
        return {"half_cost_bps": None,
                "why": f"nothing clears at the cheapest point ({x0} bps)"}
    target = y0 / 2.0
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if ya >= target > yb:
            frac = (ya - target) / (ya - yb) if ya != yb else 0.0
            return {"half_cost_bps": round(xa + frac * (xb - xa), 2),
                    "from_value": y0, "at_cheapest_bps": x0,
                    "why": "", "basis": "linear interpolation between grid points"}
        if yb == target:
            return {"half_cost_bps": xb, "from_value": y0, "at_cheapest_bps": x0,
                    "why": "", "basis": "grid point exactly at half"}
    return {"half_cost_bps": None, "from_value": y0, "at_cheapest_bps": x0,
            "why": f"does not halve on the grid ({pts[-1][1]} of {y0} at {pts[-1][0]} bps)"}


# ------------------------------------------------------------------ grid

def class_grid(cls: str, registry_round_trip_bps: Optional[float]) -> dict:
    if cls == "crypto":
        return {"grid_bps": list(CRYPTO_GRID_BPS),
                "basis": "RULED — addendum 293 item 10: 20/33/50/66/80/100/120/140/160/200"}
    if registry_round_trip_bps is None:
        return {"grid_bps": [], "basis": f"{cls}: no registry round trip to ladder from"}
    return {"grid_bps": [round(registry_round_trip_bps * t, 2) for t in TIER_LADDER],
            "basis": (f"registry round trip {registry_round_trip_bps:.2f} bps x "
                      f"{list(TIER_LADDER)} (tier ladder CHOSEN A PRIORI, UNRULED; "
                      "the next venue tier is unmeasured for this class)")}


# --------------------------------------------------------------- summary

def summarise(*, run_on: str, fold: Mapping, registry_rt_by_class: Mapping[str, Optional[float]],
              judged_by_cost: Mapping[str, dict], toll_multiple: float,
              pool_sha_before: Optional[str], pool_sha_after: Optional[str],
              sample: Mapping, judged_fold: Optional[Mapping] = None,
              reference_pass_rate: Optional[float] = None,
              reference_basis: str = "",
              pool_witness: Optional[Mapping] = None,
              pooled_by_cost: Optional[Mapping[str, dict]] = None) -> dict:
    """ONE summary: per class the grid, the exact toll curve (with its
    declared unknown band), the sampled judged curve (crypto only today —
    the runner re-judges crypto cells; other classes say so), the
    half-cost per leg, the loop-vs-registry cost disagreement, the pool
    digests, and the sampling record.

    F287 / CL-1232: with `pooled_by_cost` (`pooled_judged` per point, keyed
    like `judged_by_cost`) each point is read on its POOLED count, this run's
    own count beside it, and carries how many more judged cells the rule of
    three needs and how many runs that is at this run's pace."""
    classes = {}
    judged_fold = judged_fold or {}
    pooled_by_cost = pooled_by_cost or {}
    all_classes = sorted(set(fold["best_capture"]) | set(judged_fold))
    for cls in all_classes:
        best = fold["best_capture"].get(cls, {})
        g = class_grid(cls, registry_rt_by_class.get(cls))
        toll = toll_curve(best, g["grid_bps"], multiple=toll_multiple,
                          judged=judged_fold.get(cls))
        judged = []
        if cls == "crypto" and reference_pass_rate:
            for pt in toll:
                key = str(float(pt["cost_rt_bps"]))
                art = judged_by_cost.get(key)
                pool = pooled_by_cost.get(key)
                if not art and not (pool and pool.get("judged")):
                    continue
                t = (art or {}).get("summary", {}).get("tally") or {}
                mine = {"judged": int(t.get("judged") or 0),
                        "final_pass": int(t.get("final_pass") or 0)}
                src = pool if pool else mine
                jp = judged_point(
                    cost_rt_bps=pt["cost_rt_bps"],
                    judged=int(src["judged"]), final_pass=int(src["final_pass"]),
                    candidate_cells=pt["cells_clearing_toll"],
                    reference_pass_rate=reference_pass_rate,
                    rows=pool["rows"] if pool else (art or {}).get("rows", ()))
                if pool:
                    short = max(0, jp["judged_needed_rule_of_three"] - jp["judged"])
                    jp.update({
                        "this_run": mine, "pooled_runs": list(pool.get("runs") or []),
                        "pooled_releases": list(pool.get("releases") or []),
                        "judged_short_of_need": (0 if jp["status"] == RESOLVED else short),
                        "runs_to_resolve_at_this_pace": (
                            0 if jp["status"] == RESOLVED else
                            math.ceil(short / mine["judged"]) if mine["judged"] else None),
                        "pace_basis": "this run's judged count at the point, derived; "
                                      "None when this run judged none there"})
                judged.append(jp)
        classes[cls] = {
            "grid": g,
            "toll_leg": {"curve": toll, "exact": True,
                         "half_cost": half_cost(toll, value_key="cells_clearing_toll"),
                         "unknown_capture_cells": sum(
                             1 for v in (judged_fold.get(cls) or {}).values()
                             if v[0] is None and True),
                         "basis": "count of recorded cells whose best capture per trip "
                                  f">= {toll_multiple} x cost (bg_progress toll rows + "
                                  "judged rows' F28 capture); a judged cell without a "
                                  "capture figure counts up to the cost it cleared and "
                                  "is banded above it"},
            "judged_leg": {
                "curve": judged, "exact": False,
                "half_cost": (half_cost([{"cost_rt_bps": j["cost_rt_bps"],
                                          "final_pass": j["final_pass"]}
                                         for j in judged if j["status"] == RESOLVED],
                                        value_key="final_pass")
                              if judged and any(j["status"] == RESOLVED for j in judged)
                              else {"half_cost_bps": None,
                                    "why": ("no judged point resolves a pass at this "
                                            "sample size" if judged else
                                            # F287 / CL-1232: a class whose own record
                                            # holds no pass has no reference a zero
                                            # could be resolved against
                                            "no pass on the class's own judged record, so "
                                            "no reference rate to resolve a zero against"
                                            if (cls == "crypto" and not reference_pass_rate
                                                and (judged_by_cost or pooled_by_cost)) else
                                            "no judged artifacts for this class on this "
                                            "run day" + ("" if cls == "crypto" else
                                            " — the runner re-judges crypto cells only "
                                            "(extending it is its own act)"))}),
                "censored_points": [j["cost_rt_bps"] for j in judged if j["status"] == CENSORED],
            },
            "loop_priced_at_bps": fold["loop_priced_at_bps"].get(cls, {}),
            "registry_round_trip_bps": registry_rt_by_class.get(cls),
        }
    return {
        "kind": "cost_sensitivity", "run_on": run_on, "toll_multiple": toll_multiple,
        "classes": classes,
        # CL-88: with a witness, `untouched` is its verdict; without one (a
        # caller on the old contract) the digest equality stands, as before.
        "kc4_pool": {"sha256_before": pool_sha_before, "sha256_after": pool_sha_after,
                     "untouched": (bool(pool_witness["untouched"]) if pool_witness
                                   else (pool_sha_before == pool_sha_after)),
                     "witness": dict(pool_witness) if pool_witness else None},
        "sample": dict(sample),
        "reference_pass_rate": {"value": reference_pass_rate, "basis": reference_basis},
        "not_measured": [
            "the judged leg for fx / equity / commodity: the runner re-judges crypto "
            "cells only",
            "the next venue tier for fx and equity: a ladder stands in (UNRULED)",
            "impact at size: the runner's pilot is impact-free by the envelope's own label",
        ],
    }


def one_line(summary: Mapping) -> str:
    """Words on top for the nightly."""
    bits = []
    for cls, c in summary.get("classes", {}).items():
        th = c["toll_leg"]["half_cost"].get("half_cost_bps")
        jh = c["judged_leg"]["half_cost"].get("half_cost_bps")
        cens = c["judged_leg"].get("censored_points") or []
        reg = c.get("registry_round_trip_bps")
        at_reg = [j for j in c["judged_leg"].get("curve") or []
                  if reg is not None and float(j["cost_rt_bps"]) == float(reg)]
        bits.append(f"{cls}: toll half-cost {th if th is not None else 'n/a'} bps"
                    + (f", judged half-cost {jh} bps" if jh is not None else
                       (f", judged leg censored at {len(cens)} point(s)" if cens else
                        ", judged leg not measured"))
                    # F287 / CL-1232: the registry's own point, on its pooled count
                    + (f", registry {reg:g} bps {at_reg[0]['status']} on "
                       f"{at_reg[0]['judged']} of {at_reg[0]['judged_needed_rule_of_three']} "
                       "judged" if at_reg else ""))
    pool = summary.get("kc4_pool", {})
    why = ((pool.get("witness") or {}).get("reason") or "") if not pool.get("untouched") else ""
    return ("; ".join(bits) + f"; kc4_pool untouched={pool.get('untouched')}"
            + (f" ({why})" if why else "") + f"; run_on {summary.get('run_on')}")
