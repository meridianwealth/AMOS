"""Break-test: how should the cost registry treat a measurement CORRECTION,
as against a genuine fee CHANGE? Four designs, measured before one is built.

Delegated by Hussain, 2026-10-09 (addendum 665, the last dated note:
*"whichever is most optimal and best for the estate"*). Research note:
`research/R-COST-CORRECTIONS.md`. Decides nothing; writes only under
`artifacts/cost_corrections_2026-10-09/`.

THE DESIGNS
  (a) today: a correction is a new NON-OVERLAPPING version, so every as-of
      inside the old range resolves the refuted figure, whatever is known.
  (b) bitemporal correction: the corrected terms are registered over the OLD
      valid range with a LATER `recorded_at`, declaring which version they
      correct. `resolve(as_of, known_by)` answers "what was true then, as best
      known by `known_by`"; `known_by` before the correction still answers
      "what did we believe then".
  (c) flat back-apply: the old version's figures are overwritten in place.
  (d) (b) plus a time-varying historical spread for periods before the
      measurement (per-year Roll-15m on the estate's own 15-minute cache,
      scaled to the measured level).

THREE PARTS
  P1  the registry's own rules under each design (rule 1 no default, rule 2
      dated, overlap refusal, audit answer, edge answer, Kraken unaffected,
      gaps carried, determinism, single source).
  P2  the REAL re-price: the 14 pass cells of data/loop_state/bg_passes.jsonl
      (MXNZAR VOID, addendum 665) at the judge's own as-of, and the joint
      replay (scripts/mc_joint_signal_replay.py, streams stage) under each
      design — run into this script's own folder, never the replay's.
  P3  a seeded Monte Carlo: false kills and false passes from mispriced
      history, for corrections AND for a genuine change misclassified.

PROVENANCE (R1)
  * Registry figures: adaptive_apex/execution/cost_registry.py (D/A per row).
  * Per-year Roll-15m: data/cache/<SYM>_FOREX_15m.csv via
    execution/spread_estimate.roll_spread_from_close_csv (D).
  * MC parameters: the artefact ratios 15.6x / 20.84x / 4.9x are the
    registry's own (G17, G18, G16); the year-to-year spread dispersion and the
    estimator noise are DERIVED from the per-year Roll-15m table P2 prints;
    the edge distribution and the 1.645 one-sided bar are CHOSEN A PRIORI (E)
    to put costs where they decide verdicts.

DETERMINISM: SEED fixed; no wall clock; every date is a constant.
"""
from __future__ import annotations

import dataclasses
import io
import json
import math
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.execution import cost_registry as cr  # noqa: E402
from adaptive_apex.execution.cost_registry import (  # noqa: E402
    CostRegistry, CostRegistryMisuse, CostScheduleAbsent, build_default_registry,
)
from adaptive_apex.execution.spread_estimate import roll_spread_from_close_csv  # noqa: E402

SEED = 20261009
KNOWN_BY = date(2026, 10, 9)

#: R-24 (addendum 549): the plant that MUST alarm and the twin that MUST stay
#: quiet, on the same path.
R24 = {
    "red": ["--plant-misclassify: the GENUINE Kraken change (40 -> 80, fills) is "
            "restated as if it were a correction; a June lookup known by today "
            "then reads 80 and the gate must go RED"],
    "green": ["no flag: the shipped VERSION_STEPS classification; June reads 40 "
              "known by any date, every point-in-time lookup is identical to the "
              "versions alone, and the build matches prototype (b) on every lookup"],
    "same_path": "the same build_default_registry rows and the same resolve(); "
                 "the plant adds one restated row built by cost_registry.restated",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "none needed: P1/P2 are "
              "deterministic lookups; the MC seed is fixed and a re-run is "
              "byte-identical"},
}
OUT = REPO / "artifacts" / "cost_corrections_2026-10-09"
FX = ("CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX")


# --------------------------------------------------------------- prototypes
def _fx_pairs(reg):
    """(v1, v2) per fx cross, read off the registry rather than re-typed."""
    out = {}
    for inst in FX:
        rows = sorted((s for s in reg.schedules if s.instrument_id == inst
                       and not getattr(s, "corrects", ())),
                      key=lambda s: s.effective_from)
        out[inst] = (rows[0], rows[1])
    return out


RESTATED_ON = date(2026, 10, 9)   # the day the registry carries the restatement


def _restated(old, new):
    """New's terms over old's valid range, recorded the day it is restated."""
    kw = dict(version=f"{old.version}c", effective_from=old.effective_from,
              effective_to=old.effective_to, recorded_at=RESTATED_ON)
    # The prototype carries its own map (`ProtoB.corrects_map`) and never the
    # built field, so it stays independent of the build it is checked against.
    return dataclasses.replace(new, **kw)


class ProtoB(CostRegistry):
    """Design (b) as a PROTOTYPE, independent of whatever is built: a schedule
    named in `self.corrects_map` is set aside for any lookup whose `known_by`
    has reached the correcting row's `recorded_at`. Everything else is the
    shipped `resolve`, unchanged."""

    def __init__(self):
        super().__init__()
        self.corrects_map = {}            # id(correcting row) -> {(id, ver)}

    def resolve(self, **kw):
        as_of = kw["as_of_timestamp"]
        kb = kw.get("known_by") or as_of
        gone = set()
        for s in self._schedules:
            if s.recorded_at <= kb:
                gone |= self.corrects_map.get(id(s), set())
        tmp = CostRegistry()
        tmp._schedules = [s for s in self._schedules
                          if (s.schedule_id, s.version) not in gone]
        est = tmp.resolve(**kw)
        self._lookups.extend(tmp.lookup_trail)
        return est


def design_a():
    """Today's rows: every version, no restatement. (Run after the build, the
    ladder gate found by this break-test is in `resolve` for every design; the
    pre-build run is kept as result_prebuild.json, where (a) read Kraken June
    known-by-today at 80.)"""
    return _base_without_corrections()


def _base_without_corrections():
    """The registry with any BUILT correction rows removed — design (a)'s rows.
    Lets the prototypes be measured after the build lands, unchanged."""
    reg = CostRegistry()
    for s in build_default_registry().schedules:
        if not getattr(s, "corrects", ()):
            reg.register(s)
    return reg


def design_b():
    base = _base_without_corrections()
    reg = ProtoB()
    for s in base.schedules:
        reg.register(s)
    for inst, (v1, v2) in _fx_pairs(base).items():
        row = _restated(v1, v2)
        reg.register(row)
        reg.corrects_map[id(row)] = {(v1.schedule_id, v1.version)}
    return reg


def design_c():
    base = _base_without_corrections()
    pairs = _fx_pairs(base)
    olds = {id(v1): v2 for v1, v2 in pairs.values()}
    reg = CostRegistry()
    for s in base.schedules:
        if id(s) in olds:   # overwrite in place: keep the OLD dates, take the new terms
            v2 = olds[id(s)]
            s = dataclasses.replace(v2, version=s.version, effective_from=s.effective_from,
                                    effective_to=s.effective_to, recorded_at=s.recorded_at)
        reg.register(s)
    return reg


def roll_by_year(sym, years=range(2021, 2027)):
    p = REPO / "data" / "cache" / f"{sym.split('.')[0]}_FOREX_15m.csv"
    out = {}
    for y in years:
        try:
            out[y] = roll_spread_from_close_csv(str(p), start=f"{y - 1}-09-29",
                                                end=f"{y}-09-28")["spread_bps"]
        except Exception:                                       # noqa: BLE001
            out[y] = None
    return out


def design_d(index):
    """(b) plus per-year rows BEFORE each cross's first schedule, the measured
    spread scaled by the Roll-15m year index. Where the 15-minute cache does
    not reach (before its first year) there is NO row — the alternative is a
    nearest match, which rule 1 forbids."""
    reg = design_b()
    base = _base_without_corrections()
    for inst, (v1, v2) in _fx_pairs(base).items():
        idx = index[inst]
        ref = idx[2026]
        for y, val in sorted(idx.items()):
            if val is None:
                continue
            lo, hi = date(y - 1, 9, 29), date(y, 9, 29)
            hi = min(hi, v1.effective_from)
            if lo >= hi:
                continue
            reg.register(dataclasses.replace(
                v2, version=f"est{y}", effective_from=lo, effective_to=hi,
                recorded_at=KNOWN_BY, spread_bps=v2.spread_bps * val / ref,
                stated_gaps=v2.stated_gaps + (f"ESTIMATED: Roll-15m year index {val}/{ref}",)))
    return reg


# ---------------------------------------------------------------------- P1
def spread_of(reg, inst, as_of, kb):
    try:
        e = reg.resolve(instrument_id=inst, venue_id="ibkr", account_class="retail_spot",
                        side="BUY", size_usd=100_000.0, as_of_timestamp=as_of, known_by=kb)
        return round(e.spread_cost.bps, 4)
    except CostScheduleAbsent:
        return "ABSENT"
    except CostRegistryMisuse as exc:
        return f"MISUSE: {str(exc)[:60]}"


def btc_total(reg, as_of, kb):
    e = reg.resolve(instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
                    side="BUY", size_usd=1000.0, as_of_timestamp=as_of, known_by=kb)
    return round(e.commission.bps, 4)


def p1(designs):
    rows = {}
    for name, mk in designs.items():
        reg = mk()
        r = {}
        r["rule1_2018_absent"] = spread_of(reg, "CHFZAR.FOREX", date(2018, 1, 2), KNOWN_BY) == "ABSENT"
        r["audit_belief_on_0920"] = spread_of(reg, "CHFZAR.FOREX", date(2026, 9, 20), date(2026, 9, 20))
        r["edge_best_known_0920"] = spread_of(reg, "CHFZAR.FOREX", date(2026, 9, 20), KNOWN_BY)
        # `G22`: the registry charges HALF the registered spread per side.
        r["audit_is_20.37"] = r["audit_belief_on_0920"] == round(20.37 / 2, 4)
        r["edge_is_1.309"] = r["edge_best_known_0920"] == round(1.309 / 2, 4)
        r["chfsgd_edge_0915"] = spread_of(reg, "CHFSGD.FOREX", date(2026, 9, 15), KNOWN_BY)
        r["kraken_june_known_today"] = btc_total(reg, date(2026, 6, 15), KNOWN_BY)
        r["kraken_aug_known_today"] = btc_total(reg, date(2026, 8, 15), KNOWN_BY)
        r["kraken_unaffected"] = (r["kraken_june_known_today"] == 40.0
                                  and r["kraken_aug_known_today"] == 80.0)
        # undeclared overlap still refused
        dup = mk()
        v2 = [s for s in dup.schedules if s.instrument_id == "CHFZAR.FOREX"
              and s.effective_to is None][0]
        dup.register(dataclasses.replace(v2, version="dup", effective_from=date(2026, 9, 11),
                                         **({"corrects": ()} if hasattr(v2, "corrects") else {})))
        got = spread_of(dup, "CHFZAR.FOREX", date(2026, 9, 20), KNOWN_BY)
        r["undeclared_overlap_refused"] = isinstance(got, str) and got.startswith("MISUSE")
        # gaps carried: the corrected answer's exclusions are v2's
        try:
            e = reg.resolve(instrument_id="CHFZAR.FOREX", venue_id="ibkr",
                            account_class="retail_spot", side="BUY", size_usd=1e5,
                            as_of_timestamp=date(2026, 9, 20), known_by=KNOWN_BY)
            r["gaps_name_measured_figure"] = any("1.309" in g for g in e.stated_gaps)
        except Exception:                                       # noqa: BLE001
            r["gaps_name_measured_figure"] = None
        # determinism
        a1 = [spread_of(mk(), i, d, k) for i in FX for d in (date(2026, 9, 12), date(2026, 9, 30))
              for k in (date(2026, 9, 12), KNOWN_BY)]
        a2 = [spread_of(mk(), i, d, k) for i in FX for d in (date(2026, 9, 12), date(2026, 9, 30))
              for k in (date(2026, 9, 12), KNOWN_BY)]
        r["deterministic"] = a1 == a2
        # how many rows are not a venue measurement or a published tariff
        r["estimated_rows_added"] = sum(1 for s in reg.schedules if s.version.startswith("est"))
        rows[name] = r
    return rows


# ---------------------------------------------------------------------- P2
def pass_cells():
    rows = [json.loads(l) for l in (REPO / "data/loop_state/bg_passes.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    cells = {}
    for r in rows:
        cells.setdefault((r["instrument"], r["family"]), []).append(r["run_on"])
    return {k: sorted(v) for k, v in cells.items()}


def p2_passes(designs):
    out = []
    regs = {n: mk() for n, mk in designs.items()}
    for (inst, fam), runs in sorted(pass_cells().items()):
        row = {"cell": f"{inst} {fam}", "void": "MXNZAR" in inst, "run_on": runs}
        for n, reg in regs.items():
            vals = []
            for ro in runs:
                d = date.fromisoformat(ro)
                vals.append(spread_of(reg, inst, d, d))
            row[n] = vals
        row["differs"] = len({json.dumps(row[n]) for n in regs}) > 1
        out.append(row)
    return out


def p2_replay(reg_factory, tag, scale=None):
    """The replay's streams stage, its registry swapped and its output folder
    moved here. `scale` multiplies a cross's resolved spread (design d's
    year-index average over the cell's own holdout)."""
    import mc_joint_signal_replay as m
    m.OUT = OUT / f"replay_{tag}"
    orig_factory = m.build_default_registry
    orig_direct = m.CostGrid.direct
    m.build_default_registry = reg_factory
    if scale:
        def direct(self, reg, side, size_usd, price):
            e = reg.resolve(instrument_id=self.sym, venue_id="ibkr", account_class="retail_spot",
                            side=side, size_usd=size_usd, as_of_timestamp=self.as_of,
                            known_by=m.KNOWN_BY,
                            share_price_usd=price if self.per_share else None)
            return e.total_bps + e.spread_cost.bps * (scale.get(self.sym, 1.0) - 1.0)
        m.CostGrid.direct = direct
    argv, sys.argv = sys.argv, ["x", "--stage", "streams"]
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            m.main()
    finally:
        sys.argv = argv
        m.build_default_registry = orig_factory
        m.CostGrid.direct = orig_direct
    res = json.loads((m.OUT / "streams_check.json").read_text(encoding="utf-8"))
    cells = {}
    for k, v in res["strategy_stats"].items():
        h = v["holdout"]
        cells[k] = {"net_sr": None if h.get("net_sharpe_ann") is None else round(h["net_sharpe_ann"], 3),
                    "cost_rt_bps": round(h.get("cost_rt_bps_at_size", 0.0), 3)}
    w30 = res["sizing"]["0.3"]["weights_gbp"]
    return {"cells": cells, "weights_L30": w30}


# ---------------------------------------------------------------------- P3
def p3(rng, *, sigma_year, sigma_est, n=40_000):
    """One world = one cell over a 5-year holdout, ~7 trades a year (CHFZAR's
    37 in 5.5 years). True round-trip cost per trade = 2 x (spread_true(year)
    + 0.2 commission). Verdict = one-sided t of net per-trade return > 1.645.
    TRUTH uses the true path; each design prices the SAME gross draws."""
    Y, K = 5, 7
    mu = rng.uniform(-10.0, 40.0, n)                 # gross bps per trade (E)
    sd = 140.0                                       # bps per trade (CHFZAR avgW/avgL)
    g = mu[:, None] + sd * rng.standard_normal((n, Y * K))
    s_now = rng.uniform(0.5, 6.0, n)                 # measured-day true spread
    # year path, ending at the measurement year: log random walk
    steps = sigma_year * rng.standard_normal((n, Y))
    logs = np.zeros((n, Y))
    for j in range(Y - 2, -1, -1):
        logs[:, j] = logs[:, j + 1] + steps[:, j]
    path = s_now[:, None] * np.exp(logs)
    true_c = 2 * (np.repeat(path, K, axis=1) + 0.2)
    k = rng.choice([15.6, 20.84, 4.9], n)
    c_a = np.repeat((2 * (k * s_now + 0.2))[:, None], Y * K, axis=1)
    meas = s_now * np.exp(0.14 * rng.standard_normal(n))
    c_b = np.repeat((2 * (meas + 0.2))[:, None], Y * K, axis=1)
    est = path * np.exp(sigma_est * rng.standard_normal((n, Y)))
    c_d = 2 * (np.repeat(est / est[:, -1:] * meas[:, None], K, axis=1) + 0.2)

    def verdict(c):
        x = g - c
        t = x.mean(1) / (x.std(1, ddof=1) / math.sqrt(x.shape[1]))
        return t > 1.645

    truth = verdict(true_c)
    res = {}
    for name, c in (("a_pit_artefact", c_a), ("b_c_measured_flat", c_b), ("d_year_index", c_d)):
        v = verdict(c)
        res[name] = {"false_kill": int((truth & ~v).sum()), "false_pass": int((~truth & v).sum()),
                     "agree": round(float((truth == v).mean()), 5),
                     "mean_abs_cost_err_bps": round(float(np.abs(c - true_c).mean()), 3)}
    res["truth_passes"] = int(truth.sum())
    return res


def p3_change(rng, n=40_000):
    """A GENUINE change misclassified. Kraken-shaped: 40 bps/side before the
    change, 80 after, the change two thirds through the holdout. Correctly
    classified (any design that resolves the dated schedule) vs. back-applied
    as if it were a correction."""
    T = 60
    mu = rng.uniform(100.0, 260.0, n)
    g = mu[:, None] + 400.0 * rng.standard_normal((n, T))
    true_c = np.where(np.arange(T) < 40, 80.0, 160.0)[None, :]
    back = np.full((1, T), 160.0)

    def verdict(c):
        x = g - c
        return x.mean(1) / (x.std(1, ddof=1) / math.sqrt(T)) > 1.645

    truth, v = verdict(true_c), verdict(back)
    return {"truth_passes": int(truth.sum()), "false_kill_if_back_applied": int((truth & ~v).sum()),
            "false_pass_if_back_applied": int((~truth & v).sum())}


def built_matches_prototype():
    """After the build: the shipped registry must answer exactly as prototype (b)
    over every fx cross and ISUS, every as-of from 2026-09-01 to 2026-10-08 and
    known-by dates either side of the restatement. None if nothing is built."""
    built = build_default_registry()
    if not built.corrections:
        return None
    proto = design_b()
    isus_old = [s for s in _base_without_corrections().schedules if s.instrument_id == "ISUS"]
    v2 = next(s for s in isus_old if s.version == "2")
    v3 = next(s for s in isus_old if s.version == "3")
    row = _restated(v2, v3)
    proto.register(row)
    proto.corrects_map[id(row)] = {(v2.schedule_id, v2.version)}
    diffs, n = [], 0
    for inst in FX + ("ISUS",):
        for k in (date(2026, 9, 30), date(2026, 10, 8), KNOWN_BY):
            for off in range(0, 38):
                a = date.fromordinal(date(2026, 9, 1).toordinal() + off)
                n += 1
                x = spread_of(built, inst, a, k), _total(built, inst, a, k)
                y = spread_of(proto, inst, a, k), _total(proto, inst, a, k)
                if x != y:
                    diffs.append((inst, str(a), str(k), x, y))
    return {"lookups": n, "differences": diffs[:10], "n_differences": len(diffs)}


def _total(reg, inst, as_of, kb):
    try:
        return round(reg.resolve(instrument_id=inst, venue_id="ibkr", account_class="retail_spot",
                                 side="BUY", size_usd=5000.0, as_of_timestamp=as_of,
                                 known_by=kb).total_bps, 6)
    except (CostScheduleAbsent, CostRegistryMisuse) as exc:
        return type(exc).__name__


def plant_misclassified():
    """The RED plant: Kraken's genuine change restated as a correction."""
    reg = build_default_registry()
    rows = sorted((s for s in reg.schedules if s.instrument_id == "BTC-USD"),
                  key=lambda s: s.version)
    step = dataclasses.replace(
        next(v for v in cr.VERSION_STEPS if v.instrument_id == "BTC-USD"),
        kind=cr.CORRECTION, restated_on=KNOWN_BY)
    reg.register(cr.restated(rows[0], rows[1], step=step))
    return reg


def gate(plant: bool) -> dict:
    """RED or GREEN on the three things the build must never break."""
    reg = plant_misclassified() if plant else build_default_registry()
    june = btc_total(reg, date(2026, 6, 15), KNOWN_BY)
    base = _base_without_corrections()
    pit_diffs = 0
    for s in {(x.instrument_id, x.venue) for x in base.schedules}:
        px = 100.0 if s[0].endswith(".US") else None
        for off in range(0, 175):
            d = date.fromordinal(date(2026, 5, 1).toordinal() + off)
            out = []
            for r in (reg, base):
                try:
                    e = r.resolve(instrument_id=s[0], venue_id=s[1], account_class="retail_spot",
                                  side="BUY", size_usd=5000.0, as_of_timestamp=d,
                                  share_price_usd=px)
                    out.append((e.schedule_version, e.total_bps))
                except CostScheduleAbsent:
                    out.append("ABSENT")
            pit_diffs += out[0] != out[1]
    red = []
    if june != 40.0:
        red.append(f"Kraken June known by {KNOWN_BY} reads {june}, not 40: a genuine change "
                   "applied backwards")
    if pit_diffs:
        red.append(f"{pit_diffs} point-in-time lookups differ from the versions alone")
    return {"verdict": "RED" if red else "GREEN", "why": red, "pit_lookups_differing": pit_diffs}


def main():
    if "--plant-misclassify" in sys.argv:
        g = gate(plant=True)
        print(json.dumps(g, indent=1))
        return 1 if g["verdict"] == "RED" else 0
    OUT.mkdir(parents=True, exist_ok=True)
    index = {i: roll_by_year(i) for i in FX}
    designs = {"a": design_a, "b": design_b, "c": design_c, "d": lambda: design_d(index)}
    out = {"seed": SEED, "known_by": str(KNOWN_BY), "roll15m_by_year": index}
    out["P1_rules"] = p1(designs)
    out["P2_pass_cells"] = p2_passes(designs)

    def yr_mult(inst, start_year):
        idx = index[inst]
        vals = [idx[y] / idx[2026] for y in idx if y >= start_year and idx[y]]
        return round(float(np.mean(vals)), 3)
    d_scale = {"CHFZAR.FOREX": yr_mult("CHFZAR.FOREX", 2021),
               "CHFSGD.FOREX": yr_mult("CHFSGD.FOREX", 2021)}
    out["P2_replay"] = {"a": p2_replay(design_a, "a"), "b": p2_replay(design_b, "b"),
                        "c": p2_replay(design_c, "c"),
                        "d_approx": p2_replay(design_b, "d", scale=d_scale),
                        "d_scale": d_scale}
    logs = {i: [math.log(v) for v in index[i].values() if v] for i in FX}
    sig_y = float(np.mean([np.std(np.diff(v), ddof=1) / math.sqrt(2) for v in logs.values()]))
    out["P3_sigma_year_derived"] = round(sig_y, 3)
    rng = np.random.default_rng(SEED)
    out["P3_corrections"] = {f"sigma_est={se}": p3(rng, sigma_year=sig_y, sigma_est=se)
                             for se in (0.1, 0.3, 0.5)}
    out["P3_genuine_change"] = p3_change(np.random.default_rng(SEED + 1))
    out["built_matches_prototype_b"] = built_matches_prototype()
    out["gate"] = gate(plant=False)
    blob = json.dumps(out, indent=1, default=str)
    (OUT / "result.json").write_text(blob, encoding="utf-8")
    print(blob)
    bm = out["built_matches_prototype_b"]
    return 1 if out["gate"]["verdict"] == "RED" or (bm and bm["n_differences"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
