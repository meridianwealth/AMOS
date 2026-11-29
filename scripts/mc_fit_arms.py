r"""MC gate for `adaptive_apex/research/fit_arms.py` — CL-60's second and third
unreproduced figures (CL-45's four arms and CL-51's fifth), reproduced.

    py -3.14 scripts/mc_fit_arms.py --all-plants      # clean GREEN + every plant RED
    py -3.14 scripts/mc_fit_arms.py --real            # also re-run the arms on data/cache
    py -3.14 scripts/mc_fit_arms.py --plant-select-on-holdout
    py -3.14 scripts/mc_fit_arms.py --plant-shared-dev-and-holdout
    py -3.14 scripts/mc_fit_arms.py --plant-no-reservation

WHY A CALIBRATED BAR AND NOT A CHOSEN ONE
==========================================
CL-45 scores each arm by *"P(>0.5)"* — the share of cells whose holdout
annualised Sharpe clears 0.5. **That bar means nothing without the holdout
LENGTH.** For an edge-free stream the holdout Sharpe is noise with standard
deviation sqrt(periods / n_holdout): at n_holdout = 2250 that is 0.335, so an
edge-free arm clears 0.5 about 6.8% of the time, and at n_holdout = 100 it
clears it about 38% of the time. A gate asserting "the null pass rate is
below 5%" would therefore be a statement about the window, not about the
arms, and it would be false at short windows for no defect at all.

So J1 compares every arm's null pass rate against the ANALYTIC rate for an
UNSELECTED stream at that exact window, with a binomial allowance. An arm
that leaks selection into the holdout reads ABOVE it; an arm that cannot find
anything reads at it. That is one half of a discrimination check and it is
useless alone — the L09 lesson, where a tilted coin "separated" and the
invariant was false — so J2 requires the same arms to FIND a planted edge on
worlds where one exists. Size and power, both conditions, or neither claim.

THE FIVE INVARIANTS
====================
  J1  THE NULL IS CALIBRATED. On edge-free worlds every arm's pass rate is
      within 3 binomial standard errors of the analytic unselected rate at
      the same holdout length.
  J2  A PLANTED EDGE IS FOUND. On worlds where exactly one grid member
      carries a real edge, the `pooled` arm's mean holdout Sharpe is clearly
      positive and it selects the planted member in most cells. Without this
      J1 is satisfied by an arm table that reports noise.
  J3  THE HOLDOUT IS NOT PART OF THE CHOICE. Every arm's chosen member is
      ranked on the development span only; the plant that ranks on the whole
      series must break J1.
  J4  THE LOOK IS RECORDED. The real run writes a holdout reservation
      through `research/holdout.reserve_dated` and a SECOND reservation at a
      different boundary for the same key is refused. A measurement on a
      reserved window that leaves no record of having looked is the CL-59
      defect, and re-running this gate is itself a look.
  J5  ONE RESERVED HOLDOUT PER CELL. No cell's grid members split at
      different boundary dates — CL-45's design is *"same reserved
      holdout"*, and members with different warmups would score the arms on
      different windows, which is not a paired comparison.

WHAT `--real` REPORTS AND NEVER ASSERTS
========================================
The five arms on the cached series, at TWO cost levels (gross, and the
registry's current round-trip), with the drift against CL-45's and CL-51's
figures. Reported, never asserted: the cache grows daily and an invariant on
its level would fail for the one reason that is not a defect. **The row's
instrument set is not recorded** — CL-45 says *"4 instruments"* and CL-18
names five — so `--real` runs all five and prints every four-of-five subset's
ordering, which answers whether the reading depends on a choice the record
does not state.

R1 — PROVENANCE: every figure below is derived from data by this gate; the
planted worlds' truth is construction; the analytic null rate is the normal
tail; the arms' literature is in the module's own docstring, both sides
quoted.

DETERMINISM: one seed, threaded; no clock; nothing seeded from a string hash.
`--twice` runs the invariants twice and diffs them.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import pathlib
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import fit_arms as fa          # noqa: E402
from adaptive_apex.research import holdout as ho           # noqa: E402

R24 = {
    "red": [
        "--plant-select-on-holdout: every selection arm ranks grid members "
        "on the WHOLE series instead of the development span, so the "
        "holdout is part of the choice. J1 RED — the edge-free pass rate "
        "rises above the analytic unselected rate.",
        "--plant-shared-dev-and-holdout: the holdout slice is the whole "
        "series, so development and holdout overlap completely. J1 RED on "
        "the edge-free worlds for every selection arm.",
        "--plant-no-reservation: the real run's holdout look is taken "
        "without writing a reservation and a moved boundary is accepted. "
        "J4 RED.",
    ],
    "green": [
        "the same worlds, the same seed, no flag: J1-J5 OK and exit 0.",
    ],
    "same_path": (
        "`fit_arms.arm_table` is the shipped function and `select_on` is its "
        "own declared parameter; `fit_arms.split_variant` and "
        "`holdout.reserve_dated` are the shipped splitters. A plant rebinds "
        "exactly one of them at the module and restores it in a finally "
        "block, and plant and twin consume the identical worlds at the "
        "identical seed."
    ),
    "seeds": {"fixed": [20261008], "fresh": "--seed, run on the day"},
}

WORLDS = 80
INSTRUMENTS = ("A", "B", "C", "D")
FAMILIES = ("fam1", "fam2")
VARIANTS = 5
BARS = 3000                      # holdout = 750 at the ruled 25%
EDGE_PER_BAR = 0.0006            # about Sharpe 0.95 annualised on sd 0.01
SD = 0.01

#: CL-45's and CL-51's figures as the rows state them (the 2026-09-29
#: five-arm run), quoted so the drift is against the record.
CITED = {
    "static":   {"mean": 0.150, "median": 0.251, "pass_rate": 0.306},
    "fitted":   {"mean": 0.187, "median": 0.196, "pass_rate": 0.365},
    "shrunk":   {"mean": 0.194, "median": 0.226, "pass_rate": 0.365},
    "pooled":   {"mean": 0.214, "median": 0.289, "pass_rate": 0.397},
    "ensemble": {"mean": 0.177, "median": 0.344, "pass_rate": 0.333},
}
CL18_STEMS = {"AMD": "AMD_US", "BTC": "BTC-USD_CC", "EURUSD": "EURUSD_FOREX",
              "SPY": "SPY_US", "XAUUSD": "XAUUSD_FOREX"}
#: `config/system.yaml`'s round_trip_cost_bps, read not chosen — see the Cost
#: section of CLAUDE.md. Kept as a LABELLED UNIFORM WORST CASE and never as a
#: cost model: see `registered_round_trip` for why a uniform figure cannot
#: rank the arms.
ROUND_TRIP_COST = 0.0160

#: The venue each of CL-18's five instruments would actually trade on. Stated
#: because the registry is keyed on (instrument, venue, account_class) and a
#: lookup on the wrong venue returns `CostScheduleAbsent`, which would read as
#: "no schedule" when the real answer is "asked the wrong question".
VENUE_FOR = {"AMD": ("AMD.US", "ibkr"), "SPY": ("SPY.US", "ibkr"),
             "EURUSD": ("EURUSD.FOREX", "ibkr"),
             "XAUUSD": ("XAUUSD.FOREX", "ibkr"),
             "BTC": ("BTC-USD", "kraken")}
ACCOUNT_CLASS = "retail_spot"
#: A per-share schedule needs the share price at lookup (CLAUDE.md, the
#: 2026-09-22 addition). Stated a priori and recorded with every figure it
#: produces: this is a COST LOOKUP for a policy comparison, not a trade, so
#: one representative notional and price is enough and the sensitivity of the
#: lookup to them is reported rather than hidden.
LOOKUP_SIZE_USD = 10_000.0
LOOKUP_SHARE_PRICE_USD = 100.0


def registered_round_trip(run_on: str) -> dict:
    """Each instrument's REGISTERED round-trip cost, or why it has none.

    **WHY THIS REPLACED A UNIFORM FIGURE, MEASURED 2026-10-08.** The first
    version of this gate ran the arms at `ROUND_TRIP_COST` (160 bps) on all
    five instruments. The registry's own answers are **AMD.US / ibkr 0.750
    bps a side** and **BTC-USD / kraken 80.000 bps a side** — a factor of
    107 — and **SPY.US, EURUSD.FOREX and XAUUSD.FOREX raise
    `CostScheduleAbsent`.** A uniform 160 bps round trip therefore charges
    AMD about 213 times its registered cost, and any ranking of the arms
    under it is an artefact of the uniform assumption rather than a reading
    about fitting policy.

    So the arms run at each instrument's OWN registered cost, the instruments
    without a schedule are named and EXCLUDED rather than given a default,
    and the uniform figure stays only as a labelled worst case. That is
    §29's rule applied to a measurement instead of to a trade: no default, no
    nearest match, no silent zero.
    """
    import datetime as _dt
    from adaptive_apex.execution import cost_registry as _cr

    registry = _cr.build_default_registry()
    as_of = _dt.date.fromisoformat(run_on)
    out = {}
    for label, (instrument_id, venue_id) in sorted(VENUE_FOR.items()):
        per_side = {}
        for side in ("BUY", "SELL_TO_CLOSE"):
            try:
                estimate = registry.resolve(
                    instrument_id=instrument_id, venue_id=venue_id,
                    account_class=ACCOUNT_CLASS, side=side,
                    size_usd=LOOKUP_SIZE_USD, as_of_timestamp=as_of,
                    share_price_usd=LOOKUP_SHARE_PRICE_USD)
            except Exception as exc:                        # noqa: BLE001
                out[label] = {"state": "ABSENT",
                              "instrument_id": instrument_id,
                              "venue_id": venue_id,
                              "reason": f"{type(exc).__name__}: {exc}"}
                break
            per_side[side] = estimate.total_bps
        else:
            total = sum(per_side.values())
            out[label] = {"state": "REGISTERED",
                          "instrument_id": instrument_id,
                          "venue_id": venue_id,
                          "per_side_bps": {k: round(v, 4)
                                           for k, v in per_side.items()},
                          "round_trip_bps": round(total, 4),
                          "round_trip": total / 10_000.0}
    return out

_ORIG_SPLIT = fa.split_variant
_ORIG_RESERVE = ho.reserve_dated


# ---- the analytic null ---------------------------------------------------
def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def unselected_pass_rate(n_holdout: int, bar: float = fa.PASS_BAR,
                         periods: int = fa.PERIODS_PER_YEAR) -> float:
    """P(annualised Sharpe > bar) for an edge-free iid stream at this window.

    The bar CL-45 scores on is a level; what it means is a tail probability
    that depends entirely on the window, which is why this gate computes it
    rather than assuming the null rate is near zero.
    """
    sd = math.sqrt(periods / n_holdout)
    return 1.0 - _phi(bar / sd)


def _binomial_se(p: float, n: int) -> float:
    return math.sqrt(max(p * (1.0 - p), 1e-12) / max(n, 1))


# ---- the plants ----------------------------------------------------------
def _split_whole_series(dated, fraction=ho.HOLDOUT_FRACTION,
                        periods=fa.PERIODS_PER_YEAR):
    """The plant: the holdout slice is the whole series, so it overlaps dev."""
    boundary = ho.boundary_for_dated(dated, fraction=fraction)
    dev = [r for _d, r in dated[:boundary.index]]
    whole = [r for _d, r in dated]
    return fa.Split(dev=fa.annualised_sharpe(dev, periods),
                    holdout=fa.annualised_sharpe(whole, periods),
                    n_dev=len(dev), n_holdout=len(whole),
                    boundary_date=boundary.boundary_label)


def _reserve_without_record(reservation_path, rows, **kw):
    """The plant: compute the boundary and record nothing."""
    return ho.boundary_for_dated(rows, fraction=kw.get("fraction",
                                                       ho.HOLDOUT_FRACTION)), None


# ---- worlds ---------------------------------------------------------------
def world(rng: random.Random, edge: bool) -> list:
    """Edge-free, or with exactly ONE grid member carrying a real edge.

    The edge sits on the SAME member in every instrument, which is what makes
    the pooled arm the right arm to test J2 on: pooling across instruments is
    only an advantage when the best member is shared.
    """
    planted = "v2"
    cells = []
    for inst in INSTRUMENTS:
        for fam in FAMILIES:
            variants = {}
            for v in range(VARIANTS):
                key = f"v{v}"
                mu = EDGE_PER_BAR if (edge and key == planted) else 0.0
                variants[key] = [(f"d{i:06d}", rng.gauss(mu, SD))
                                 for i in range(BARS)]
            cells.append(fa.GridStreams(instrument=inst, family=fam,
                                        candidate_key="v0", variants=variants))
    return cells


def run_invariants(seed: int, worlds: int, select_on: str) -> dict:
    notes: dict = {}
    failed: list = []

    # ---- J1 and J3: the edge-free worlds
    rng = random.Random(seed)
    null_hits = {arm: 0 for arm in fa.ARMS}
    null_cells = {arm: 0 for arm in fa.ARMS}
    conflicts: list = []
    n_holdout_seen = set()
    for _ in range(worlds):
        table = fa.arm_table(world(rng, edge=False), cost=0.0,
                             select_on=select_on)
        conflicts += list(table.boundary_conflicts)
        for s in table.scores:
            null_cells[s.arm] += 1
            n_holdout_seen.add(s.n_holdout)
            if s.holdout > fa.PASS_BAR:
                null_hits[s.arm] += 1

    n_h = max(n_holdout_seen)
    analytic = unselected_pass_rate(n_h)
    j1_rows = []
    for arm in fa.ARMS:
        n = null_cells[arm]
        if not n:
            continue
        observed = null_hits[arm] / n
        allowance = 3.0 * _binomial_se(analytic, n)
        ok = observed <= analytic + allowance
        j1_rows.append(f"{arm} {observed:.3f}")
        if not ok:
            failed.append(f"J1/{arm}")
    notes["J1"] = (f"edge-free, holdout {n_h} bars: the analytic unselected "
                   f"rate is {analytic:.3f}, allowance "
                   f"+{3.0 * _binomial_se(analytic, max(null_cells.values())):.3f}; "
                   f"observed {', '.join(j1_rows)}")

    notes["J5"] = (f"{len(conflicts)} cell(s) whose members split at "
                   f"different boundary dates")
    if conflicts:
        failed.append("J5")

    # ---- J2: the planted edge
    rng = random.Random(seed + 1)
    edge_means = {arm: [] for arm in fa.ARMS}
    picked_planted = 0
    picked_total = 0
    for _ in range(max(worlds // 4, 5)):
        table = fa.arm_table(world(rng, edge=True), cost=0.0,
                             select_on=select_on)
        for s in table.scores:
            edge_means[s.arm].append(s.holdout)
            if s.arm == "pooled":
                picked_total += 1
                if s.chosen_key == "v2":
                    picked_planted += 1
    pooled_mean = (sum(edge_means["pooled"]) / len(edge_means["pooled"])
                   if edge_means["pooled"] else 0.0)
    hit_rate = picked_planted / picked_total if picked_total else 0.0
    notes["J2"] = (f"planted edge on v2: pooled mean holdout Sharpe "
                   f"{pooled_mean:.3f}, pooled selected the planted member "
                   f"in {hit_rate:.1%} of cells")
    if not (pooled_mean > 0.3 and hit_rate > 0.6):
        failed.append("J2")

    notes["J3"] = (f"the arms rank on select_on={select_on!r}; J1 is the "
                   f"check that the ranking span is the development span, "
                   f"and the --plant-select-on-holdout twin is the proof")
    if select_on != "dev":
        # the plant is in: J3 is stated RED so the record names why, but J1
        # is what actually carries the detection.
        failed.append("J3")

    return {"ok": not failed, "failed": failed, "notes": notes,
            "analytic_null_rate": round(analytic, 5),
            "n_holdout": n_h, "worlds": worlds,
            "null_pass_rates": {a: round(null_hits[a] / null_cells[a], 5)
                                for a in fa.ARMS if null_cells[a]},
            "edge_means": {a: round(sum(v) / len(v), 5)
                           for a, v in edge_means.items() if v},
            "pooled_planted_hit_rate": round(hit_rate, 5)}


# ---- J4: the look is recorded --------------------------------------------
def reservation_check(run_on: str = "2026-10-08") -> dict:
    """A reservation is written, is idempotent, and a MOVED boundary is
    refused. The second half is the one that matters: resizing the split
    after the result is the overfitting mechanism §46.9's split exists to
    prevent, and this gate is itself a repeated look at that window."""
    # ISO dates, because `reserve_dated` refuses a key it cannot read as one
    # — a reservation keyed on an unknown series end could later be read as a
    # different series'. The gate's first run proved that refusal works.
    import datetime as _dt
    start = _dt.date(2020, 1, 1)
    rows = [((start + _dt.timedelta(days=i)).isoformat(), float(i))
            for i in range(400)]
    out = {"wrote": False, "idempotent": False, "refused_a_moved_boundary": False,
           "detail": ""}
    with tempfile.TemporaryDirectory() as root:
        path = os.path.join(root, "holdout_reservations.jsonl")
        try:
            _b, r = ho.reserve_dated(path, rows, instrument="MC-FIT-ARMS",
                                     bar_size="1d", reserved_on=run_on)
            out["wrote"] = r is not None
            _b2, r2 = ho.reserve_dated(path, rows, instrument="MC-FIT-ARMS",
                                       bar_size="1d", reserved_on=run_on)
            out["idempotent"] = r2 is not None
        except Exception as exc:                            # noqa: BLE001
            out["detail"] = f"the honest reservation raised: {type(exc).__name__}: {exc}"
            return out
        try:
            ho.reserve_dated(path, rows, instrument="MC-FIT-ARMS",
                             bar_size="1d", reserved_on=run_on, fraction=0.40)
            out["detail"] = "a MOVED boundary was accepted"
        except Exception as exc:                            # noqa: BLE001
            out["refused_a_moved_boundary"] = True
            out["detail"] = f"a moved boundary raised {type(exc).__name__}"
    return out


# ---- the real measurement, reported --------------------------------------
def _cached_series(stem: str, cache_dir: str):
    cache = pathlib.Path(cache_dir)
    out = []
    ohlcv = cache / f"{stem}_ohlcv.csv"
    if ohlcv.exists():
        with ohlcv.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                value = row.get("adjusted_close") or row.get("close")
                try:
                    out.append((row["date"], float(value)))
                except (KeyError, TypeError, ValueError):
                    continue
        if out:
            return sorted(out)
    daily = cache / f"{stem}_daily.csv"
    if daily.exists():
        with daily.open(encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                try:
                    out.append((row["date"], float(row["value"])))
                except (KeyError, TypeError, ValueError):
                    continue
    return sorted(out)


def real_cells(cost, cache_dir: str = "data/cache",
               labels=None, station: bool = False) -> tuple:
    """Every grid member of the 16 EFFECTS families on each cached series.

    `cost` is a float applied to every instrument, or a {label: cost} mapping
    so each instrument carries its OWN registered charge. A label absent from
    a mapping is SKIPPED by name, never defaulted to zero - the registry's
    no-silent-zero rule applied to a measurement.

    `station` (F12, CL-326 ruled in addendum 814): also build each cell's
    STATION stream - `spec_ensemble.ensemble` over the members' positions at
    the same cost - so the ensemble arm is the averaged position and not the
    average of net streams. Off by default so the 2026-10-08/16 records
    reproduce.
    """
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS

    per_label = isinstance(cost, dict)
    cells = []
    skipped = []
    for label in sorted(labels or CL18_STEMS):
        if per_label:
            if label not in cost:
                skipped.append((label, "no registered cost schedule"))
                continue
            cost_here = cost[label]
        else:
            cost_here = cost
        stem = CL18_STEMS[label]
        series = _cached_series(stem, cache_dir)
        if len(series) < rs.WARMUP + 400:
            skipped.append((label, f"{len(series)} bars"))
            continue
        for _family, rule in EFFECTS:
            grid, candidate = rs.GRIDS[rule]
            variants = {}
            candidate_key = None
            for params in grid:
                key = "-".join(f"{k}{v}" for k, v in sorted(params.items()))
                try:
                    net = rs.single_returns({stem: series}, rule, params,
                                            cost_here)
                except Exception:                           # noqa: BLE001
                    continue
                dated = [(series[i][0], net[i - rs.WARMUP])
                         for i in range(rs.WARMUP, rs.WARMUP + len(net))]
                variants[key] = dated
                if params == candidate:
                    candidate_key = key
            if candidate_key is None or len(variants) < 2:
                skipped.append((f"{rule}|{label}", "no candidate or <2 members"))
                continue
            st_dated = None
            if station:
                from adaptive_apex.research import spec_ensemble as _se
                from adaptive_apex.research import station_doors as _sd
                fn = rs.SINGLE[rule]
                pos = {"-".join(f"{k}{v}" for k, v in sorted(p.items())):
                       _sd.member_positions(series, fn, p, rs.WARMUP)
                       for p in grid}
                pos = {k: v for k, v in pos.items() if k in variants}
                dates = [series[i][0] for i in range(rs.WARMUP, len(series))]
                st = _se.ensemble(pos, dates=dates,
                                  logret=_sd.bar_logrets(series, rs.WARMUP),
                                  cost=cost_here)
                st_dated = list(zip(st.dates, st.net))
            cells.append(fa.GridStreams(instrument=label, family=rule,
                                        candidate_key=candidate_key,
                                        variants=variants, station=st_dated))
    return cells, skipped


def real_measurement(run_on: str, cache_dir: str = "data/cache",
                     station: bool = False) -> dict:
    registered = registered_round_trip(run_on)
    per_label = {k: v["round_trip"] for k, v in registered.items()
                 if v["state"] == "REGISTERED"}
    out = {"run_on": run_on, "cache_dir": cache_dir, "station": station,
           "registered_costs": registered, "by_cost": {}}
    reservations = []
    levels = [("gross", 0.0),
              ("registered-per-instrument", per_label),
              ("uniform-worst-case", ROUND_TRIP_COST)]
    for level_name, cost in levels:
        cells, skipped = real_cells(cost, cache_dir, station=station)
        if not cells:
            out["by_cost"][level_name] = {"state": "NO CELLS",
                                          "cost": str(cost),
                                          "skipped": skipped}
            continue
        table = fa.arm_table(cells, cost=cost)
        subsets = {}
        labels = sorted({c.instrument for c in cells})
        for drop in labels:
            keep = [c for c in cells if c.instrument != drop]
            sub = fa.arm_table(keep, cost=cost)
            order = sorted((s.arm for s in sub.summaries),
                           key=lambda a: -sub.summary_for(a).mean)
            subsets[f"without {drop}"] = order
        out["by_cost"][level_name] = {
            "state": "MEASURED",
            "cost": (cost if not isinstance(cost, dict)
                     else dict(sorted(cost.items()))),
            "instruments": labels, "skipped": skipped,
            "table": table.as_dict(),
            "drift_vs_cited": {
                s.arm: {k: round(getattr(s, k) - CITED[s.arm][k], 4)
                        for k in ("mean", "median", "pass_rate")}
                for s in table.summaries if s.arm in CITED},
            "four_of_five_orderings": subsets,
        }
        if level_name == "gross":
            store = os.path.join(REPO, "data", "trials",
                                 "holdout_reservations.jsonl")
            for label in labels:
                series = _cached_series(CL18_STEMS[label], cache_dir)
                try:
                    _b, r = ho.reserve_dated(store, series, instrument=label,
                                             bar_size="1d", reserved_on=run_on)
                    reservations.append({"instrument": label,
                                         "recorded": r is not None})
                except Exception as exc:                    # noqa: BLE001
                    reservations.append({"instrument": label,
                                         "recorded": False,
                                         "reason": f"{type(exc).__name__}: {exc}"})
    out["reservations"] = reservations
    return out


LEVEL_NOTE = {
    "gross": "cost 0 - the collinearity convention, and the only level every "
             "instrument can be measured at",
    "registered-per-instrument": "each instrument's OWN registered round "
                                 "trip; instruments with no schedule are "
                                 "EXCLUDED and named, never defaulted",
    "uniform-worst-case": "config/system.yaml's undated 160 bps on every "
                          "instrument - a LABELLED WORST CASE, not a cost "
                          "model: it charges AMD about 93x its registered "
                          "round trip, so the arms' ordering under it is an "
                          "artefact of the uniform assumption",
}


def print_real(rec: dict) -> None:
    print("\nREGISTERED ROUND-TRIP COSTS (the registry's own answer; no "
          "default, no nearest match, no silent zero)")
    for label, row in sorted(rec["registered_costs"].items()):
        if row["state"] == "REGISTERED":
            print(f"  {label:8s} {row['instrument_id']:14s}"
                  f"{row['venue_id']:8s} {row['round_trip_bps']:9.4f} bps "
                  f"round trip")
        else:
            print(f"  {label:8s} {row['instrument_id']:14s}"
                  f"{row['venue_id']:8s}    ABSENT - no schedule; excluded by "
                  f"name rather than defaulted")
    for level in ("gross", "registered-per-instrument", "uniform-worst-case"):
        block = rec["by_cost"].get(level)
        if block is None:
            continue
        if block["state"] != "MEASURED":
            print(f"\n  {level}: {block['state']}")
            continue
        table = block["table"]
        print(f"\nTHE FIVE ARMS - {level}: {LEVEL_NOTE[level]}")
        print(f"  instruments: {', '.join(block['instruments'])}")
        print(f"  {'arm':10s}{'cells':>7s}{'mean':>8s}{'cited':>8s}"
              f"{'median':>8s}{'P(>0.5)':>9s}{'cited':>8s}")
        for s in table["summaries"]:
            c = CITED.get(s["arm"], {})
            print(f"  {s['arm']:10s}{s['n_cells']:7d}{s['mean']:+8.3f}"
                  f"{c.get('mean', float('nan')):+8.3f}{s['median']:+8.3f}"
                  f"{100 * s['pass_rate']:8.1f}%"
                  f"{100 * c.get('pass_rate', float('nan')):7.1f}%")
        weights = table["shrink_weights"]
        collapsed = sum(1 for v in weights.values() if v == 0.0)
        print(f"  James-Stein weight 0.00 (fully pooled) on "
              f"{collapsed} of {len(weights)} families — CL-45 says it "
              f"\"collapsed to 0.00 on the printed cells\"")
        if table["boundary_conflicts"]:
            print(f"  {len(table['boundary_conflicts'])} cell(s) without one "
                  f"shared boundary")
        for name, order in sorted(block["four_of_five_orderings"].items()):
            print(f"  {name:16s} by mean: {' > '.join(order)}")


# ---- main ----------------------------------------------------------------
def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--run-on", default="2026-10-08")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--station", action="store_true",
                    help="F12: the ensemble arm is the station (CL-326)")
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--artifact", default="artifacts/mc_fit_arms.json")
    ap.add_argument("--plant-select-on-holdout", action="store_true")
    ap.add_argument("--plant-shared-dev-and-holdout", action="store_true")
    ap.add_argument("--plant-no-reservation", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    a = ap.parse_args()

    if a.all_plants:
        import subprocess
        # CL-898: the children carry every option the caller gave (the
        # artifact path, the run date, the station arm), not the seed and the
        # world count alone.
        from scripts.mc_family_collinearity import plant_proof_argv
        base = plant_proof_argv(__file__, sys.argv[1:]) + [
            "--seed", str(a.seed), "--worlds", str(a.worlds)]
        results = {"clean": subprocess.run(base + ["--twice"],
                                           cwd=REPO).returncode}
        for flag in ("--plant-select-on-holdout",
                     "--plant-shared-dev-and-holdout",
                     "--plant-no-reservation"):
            results[flag] = subprocess.run(base + [flag], cwd=REPO).returncode
        bad = [k for k, v in results.items()
               if (v != 0 if k == "clean" else v == 0)]
        print(f"\nALL PLANTS — clean exit {results['clean']} (want 0); "
              + "; ".join(f"{k} exit {v} (want non-zero)"
                          for k, v in results.items() if k != "clean"))
        if bad:
            print(f"  NOT PROVED: {bad}")
            return 1
        print("  the clean run is GREEN and all 3 plants are RED")
        return 0

    planted = []
    select_on = "dev"
    try:
        if a.plant_select_on_holdout:
            select_on = "full"
            planted.append("select-on-holdout")
        if a.plant_shared_dev_and_holdout:
            fa.split_variant = _split_whole_series
            planted.append("shared-dev-and-holdout")
        if a.plant_no_reservation:
            ho.reserve_dated = _reserve_without_record
            planted.append("no-reservation")

        rec = run_invariants(a.seed, a.worlds, select_on)
        again = (run_invariants(a.seed, a.worlds, select_on) if a.twice
                 else None)
        res = reservation_check(a.run_on)
        real = (real_measurement(a.run_on, station=a.station)
                if a.real else None)
    finally:
        fa.split_variant = _ORIG_SPLIT
        ho.reserve_dated = _ORIG_RESERVE

    j4_ok = (res["wrote"] and res["idempotent"]
             and res["refused_a_moved_boundary"])
    rec["notes"]["J4"] = (
        f"reservation written={res['wrote']}, idempotent on the same "
        f"boundary={res['idempotent']}, a moved boundary refused="
        f"{res['refused_a_moved_boundary']} ({res['detail']})")
    if not j4_ok:
        rec["failed"].append("J4")

    deterministic = None
    if again is not None:
        deterministic = (json.dumps(rec["null_pass_rates"], sort_keys=True)
                         == json.dumps(again["null_pass_rates"],
                                       sort_keys=True)
                         and rec["edge_means"] == again["edge_means"])

    payload = {"seed": a.seed, "worlds": a.worlds, "planted": planted,
               "select_on": select_on, "invariants": rec,
               "reservation_check": res,
               "deterministic_on_a_repeat": deterministic, "R24": R24}
    if real is not None:
        payload["real"] = real

    os.makedirs(os.path.join(REPO, os.path.dirname(a.artifact)), exist_ok=True)
    name = a.artifact
    if planted:
        name = a.artifact.replace(".json", f".planted-{'-'.join(planted)}.json")
    from scripts.mc_family_collinearity import keep_measured
    payload = keep_measured(os.path.join(REPO, name), payload)   # CL-898
    with open(os.path.join(REPO, name), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)

    tag = "PLANTED " if planted else ""
    print(f"MC {tag}fit-arms — seed {a.seed}, {a.worlds} edge-free worlds + "
          f"{max(a.worlds // 4, 5)} planted, artifact {name}")
    for key in sorted(rec["notes"]):
        red = any(f.startswith(key) for f in rec["failed"])
        print(f"  {'RED ' if red else 'ok  '}{key}: {rec['notes'][key]}")
    if real is not None:
        print_real(real)
    if deterministic is False:
        print("  RED determinism: two runs at one seed differ")
    if rec["failed"] or deterministic is False:
        print(f"MC {tag}RED — {sorted(set(rec['failed']))}")
        return 1
    print(f"MC {tag}GREEN — J1 null calibrated against the analytic rate, "
          f"J2 the planted edge found, J3 ranked on development only, "
          f"J4 the look recorded and a moved boundary refused, J5 one "
          f"reserved holdout per cell"
          + ("; identical on a repeat" if deterministic else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
