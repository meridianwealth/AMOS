"""CL-259 — the newest ADJUSTED source wins, a raw one never does, and every
read names what it stood on (F13, `adaptive_apex/series/adjusted_source.py`).

    py -3.14 scripts/mc_cl259_adjusted_source.py [--seed N] [--worlds N] [--out PATH]
    py -3.14 scripts/mc_cl259_adjusted_source.py --plant-legacy-order    # must go RED
    py -3.14 scripts/mc_cl259_adjusted_source.py --plant-newest-any      # must go RED
    py -3.14 scripts/mc_cl259_adjusted_source.py --plant-silent-raw      # must go RED

THE WORLDS. Each is one cached stem under a temporary cache: a synthetic price
path with corporate actions (splits) at drawn dates, written twice the way the
data layer writes them — an `_ohlcv.csv` FROZEN at a drawn date (adjusted for
the actions known then, the vendor's retroactive adjustment), and a `_daily.csv`
current to the world's end, whose sidecar `field` is drawn: `adjusted_close`
(what `market_data.get_daily` writes for `.US`), `close` on an equity (a raw
file — the one R-A1's basis described and this cache does not hold), or
`close` on a non-equity (where raw IS adjusted). Dates are the world's, never
the clock.

THE INVARIANTS, fixed before the first run:
  I1  the chosen series ends where the newest ADJUSTED candidate ends (the
      world's last bar, or the frozen file's when the daily is a raw equity
      file) — read against the world, never against the legacy reader
  I2  while an adjusted candidate exists, a raw equity file is never chosen
  I3  a chosen series carries NO fake return at any split: its log return
      at every split date equals the fully adjusted path's (FAKE_TOL)
  I4  on a tie in last-bar date the chosen rows equal the legacy rows exactly
  I5  a raw-only equity reads RAW_ONLY and `adjusted` False — never silent
  I6  a non-equity daily `close` file is eligible (raw is adjusted)
  I7  resolve twice -> identical records (determinism)
  I8  every record names chosen, superseded and ineligible with their dates

THE PLANTS, each an alternative rule that a reasonable session might have
built, run through the same worlds:
  --plant-legacy-order     the old order: `_ohlcv` whenever it exists    (I1)
  --plant-newest-any       the newest file regardless of adjustedness    (I2, I3)
  (a fourth plant, adjustedness read from the FILE NAME, was dropped on
  2026-10-16: on these worlds the `_ohlcv` file always has rows, so it was
  the legacy order under another name — the control twice, which R-24
  forbids; 139 / 73 identical fails on seed 11)
  --plant-silent-raw       a raw-only stem returned as if adjusted       (I5)

THE REAL LEG (this tree's cache, read-only): the five CL-18 reference stems
under both readers; every paired stem's state; the non-equity identity
(`adjusted_close == close` on every bar of every non-equity `_ohlcv`); and the
breadth effect on AMD and BTC — the effective rank on the frozen window against
the current window, and on the SAME window through both files.

R24: the literal below. The report goes through `gate_report.write_record`
(never over a committed record).
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import math
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.series import adjusted_source as asrc  # noqa: E402

R24 = {
    "red": ["--plant-legacy-order: the frozen adjusted file wins over the current one (I1)",
            "--plant-newest-any: the newest file wins though raw, a fake split return (I2, I3)",
            "--plant-silent-raw: a raw-only stem returned as adjusted (I5)"],
    "green": ["the newest-adjusted rule on the same worlds: I1-I8 hold on every world"],
    "same_path": "the same drawn worlds, written to the same two files with the same sidecars, "
                 "read through the same resolver with one rule substituted",
    "seeds": {"fixed": [11, 7], "fresh": "the run day"},
}

FAKE_TOL = 1e-6         # a chosen return at a split date must equal the adjusted truth's
OUT = os.path.join(REPO, "artifacts", "mc_cl259_adjusted_source.json")
CL18_STEMS = {"AMD": "AMD_US", "BTC": "BTC-USD_CC", "EURUSD": "EURUSD_FOREX",
              "SPY": "SPY_US", "XAUUSD": "XAUUSD_FOREX"}


# ---- worlds ----------------------------------------------------------------
def _dates(n, start=_dt.date(2015, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += _dt.timedelta(1)
    return out


def draw_world(rng: random.Random, i: int) -> dict:
    """One stem: raw closes with splits; frozen ohlcv; current daily."""
    n = rng.randint(600, 1400)
    dates = _dates(n)
    kind = rng.choice(["US_adj", "US_adj", "US_raw", "CC", "FOREX"])
    stem = {"US_adj": f"W{i}_US", "US_raw": f"W{i}_US", "CC": f"W{i}-USD_CC",
            "FOREX": f"W{i}_FOREX"}[kind]
    symbol = asrc.symbol_from_stem(stem)
    equity = kind.startswith("US")
    freeze = rng.randint(int(n * 0.5), n - 2)          # the ohlcv stops here
    tie = rng.random() < 0.15
    if tie:
        freeze = n - 1
    # splits only on equities; at least one AFTER the freeze on 60% of equity worlds
    splits = {}
    if equity:
        k = rng.randint(0, 2)
        for _ in range(k):
            splits[rng.randint(50, n - 2)] = rng.choice([2.0, 3.0, 4.0, 0.5])
        if rng.random() < 0.6 and not tie:
            splits[rng.randint(freeze + 1, n - 1)] = rng.choice([2.0, 4.0, 10.0])
    # the raw path: a random walk in adjusted terms, then UN-adjusted by splits
    adj = [100.0]
    for _ in range(n - 1):
        adj.append(adj[-1] * math.exp(rng.gauss(0.0003, 0.015)))
    # raw close: adjusted * cumulative factor of splits AFTER that bar
    raw = []
    for t in range(n):
        f = 1.0
        for s, r in splits.items():
            if s > t:
                f *= r
        raw.append(adj[t] * f)
    # the vendor's adjusted close as of a vintage: only splits known then
    def vendor_adjusted(upto):
        out = []
        for t in range(upto):
            f = 1.0
            for s, r in splits.items():
                if t < s <= upto - 1:
                    f /= r
            out.append(raw[t] * f)
        return out
    return {"i": i, "stem": stem, "symbol": symbol, "kind": kind, "n": n, "dates": dates,
            "freeze": freeze, "tie": tie, "splits": {dates[s]: r for s, r in splits.items()},
            "raw": raw, "ohlcv_adj": vendor_adjusted(freeze + 1),
            "daily_adj": vendor_adjusted(n)}


def write_world(w: dict, cache: str, *, daily_field=None, drop_daily_sidecar=False) -> None:
    stem = w["stem"]
    with open(os.path.join(cache, f"{stem}_ohlcv.csv"), "w", encoding="utf-8", newline="") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for t in range(w["freeze"] + 1):
            fh.write(f"{w['dates'][t]},{w['raw'][t]},{w['raw'][t]},{w['raw'][t]},"
                     f"{w['raw'][t]},{w['ohlcv_adj'][t]},1000\n")
    with open(os.path.join(cache, f"{stem}_ohlcv.provenance.json"), "w", encoding="utf-8") as fh:
        json.dump({"symbol": w["symbol"], "vendor": "EODHD", "fields": "ohlcv+adj",
                   "fetched_on": w["dates"][w["freeze"]], "bars": w["freeze"] + 1}, fh)
    field = daily_field or {"US_adj": "adjusted_close", "US_raw": "close",
                            "CC": "close", "FOREX": "close"}[w["kind"]]
    vals = w["daily_adj"] if field == "adjusted_close" else w["raw"]
    with open(os.path.join(cache, f"{stem}_daily.csv"), "w", encoding="utf-8", newline="") as fh:
        fh.write("date,value\n")
        for t in range(w["n"]):
            fh.write(f"{w['dates'][t]},{vals[t]}\n")
    if not drop_daily_sidecar:
        with open(os.path.join(cache, f"{stem}_daily.provenance.json"), "w", encoding="utf-8") as fh:
            json.dump({"symbol": w["symbol"], "vendor": "EODHD", "field": field,
                       "interval": "1d", "fetched_on": w["dates"][-1], "bars": w["n"]}, fh)


# ---- the rules under test ----------------------------------------------------
def rule_newest_adjusted(stem, cache):
    r = asrc.resolve(stem, cache)
    return r.rows, r.as_record(), r.state, r.adjusted


def rule_legacy_order(stem, cache):
    rows = asrc.legacy_load(stem, cache)
    return rows, {"state": "LEGACY"}, "LEGACY", True


def rule_newest_any(stem, cache):
    cands = asrc.candidates(stem, cache)
    c = max(cands, key=lambda c: (c.data_through or ""))
    return asrc._rows(__import__("pathlib").Path(c.path), c.column), {"state": "NEWEST_ANY"}, "NEWEST_ANY", True


def rule_silent_raw(stem, cache):
    r = asrc.resolve(stem, cache)
    return r.rows, r.as_record(), asrc.ADJUSTED_NEWEST, True      # never says RAW_ONLY


RULES = {"newest_adjusted": rule_newest_adjusted, "legacy_order": rule_legacy_order,
         "newest_any": rule_newest_any, "silent_raw": rule_silent_raw}


def fake_split_returns(rows, splits, truth) -> int:
    """Split dates at which the chosen series' log return differs from the
    ADJUSTED truth's by more than FAKE_TOL. The first form of this check read
    any move over 5% at a split date as the split, and a genuine 3.3-sigma
    day landing on a split date tripped it once in 1,200 worlds
    (`artifacts/mc_cl259_adjusted_source_2026-10-16.json`, seed 11, RED on
    I3 with the rule correct) — a check that compares to a threshold instead
    of to the truth it has in hand."""
    px = dict(rows)
    dates = sorted(px)
    prev = {d: dates[i - 1] for i, d in enumerate(dates) if i}
    n = 0
    for d in splits:
        if d in px and d in prev and px[prev[d]] > 0 and px[d] > 0 and d in truth and prev[d] in truth:
            got = math.log(px[d] / px[prev[d]])
            want = math.log(truth[d] / truth[prev[d]])
            if abs(got - want) > FAKE_TOL:
                n += 1
    return n


def run_worlds(rule, seed: int, n_worlds: int) -> dict:
    rng = random.Random(seed)
    fails = {k: [] for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8")}
    counts = {"worlds": 0, "ties": 0, "raw_equity": 0, "non_equity": 0, "split_after_freeze": 0}
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n_worlds):
            w = draw_world(rng, i)
            cache = os.path.join(tmp, f"w{i}")
            os.makedirs(cache)
            write_world(w, cache)
            counts["worlds"] += 1
            counts["ties"] += w["tie"]
            counts["raw_equity"] += w["kind"] == "US_raw"
            counts["non_equity"] += w["kind"] in ("CC", "FOREX")
            after = [d for d in w["splits"] if d > w["dates"][w["freeze"]]]
            counts["split_after_freeze"] += bool(after)
            rows, rec, state, adjusted = rule(w["stem"], cache)
            legacy = asrc.legacy_load(w["stem"], cache)
            through = rows[-1][0] if rows else ""
            # I1 is read against the WORLD, never against the legacy reader
            # (a check defined relative to the plant cannot fail the plant —
            # the first form of this line read 0 fails on --plant-legacy-order
            # and the plant went RED through I6 alone): the newest adjusted
            # candidate is the daily file unless it is a raw equity file, in
            # which case it is the frozen ohlcv.
            expected = w["dates"][-1] if w["kind"] != "US_raw" else w["dates"][w["freeze"]]
            if through != expected:
                fails["I1"].append(i)
            raw_chosen = (w["kind"] == "US_raw" and rows and
                          abs(rows[-1][1] - w["raw"][-1]) < 1e-9 and through > w["dates"][w["freeze"]])
            if raw_chosen:
                fails["I2"].append(i)
            truth = dict(zip(w["dates"], w["daily_adj"]))     # the fully adjusted path
            if fake_split_returns(rows, w["splits"], truth):
                fails["I3"].append(i)
            if w["tie"] and rows != legacy:
                fails["I4"].append(i)
            # I5: a raw-only equity (remove the ohlcv) must read RAW_ONLY and not adjusted
            if w["kind"] == "US_raw":
                os.remove(os.path.join(cache, f"{w['stem']}_ohlcv.csv"))
                r2, rec2, st2, adj2 = rule(w["stem"], cache)
                if not (st2 == asrc.RAW_ONLY and adj2 is False) and rule is rule_newest_adjusted:
                    fails["I5"].append(i)
                if rule is rule_silent_raw and not (st2 == asrc.RAW_ONLY and adj2 is False):
                    fails["I5"].append(i)
                write_world(w, cache)
            if w["kind"] in ("CC", "FOREX") and not w["tie"]:
                if through != w["dates"][-1]:
                    fails["I6"].append(i)
            rows_b, rec_b, _s, _a = rule(w["stem"], cache)
            if rows_b != rows or rec_b != rec:
                fails["I7"].append(i)
            if rule is rule_newest_adjusted:
                need = ("state", "reason", "chosen", "superseded", "ineligible")
                if (not all(k in rec for k in need) or rec["chosen"] is None
                        or rec["chosen"]["data_through"] != through):
                    fails["I8"].append(i)
                if w["kind"] == "US_raw" and not rec["ineligible"]:
                    fails["I8"].append(i)
    return {"seed": seed, "counts": counts,
            "fails": {k: v[:8] for k, v in fails.items()},
            "n_fails": {k: len(v) for k, v in fails.items()}}


# ---- the real leg -------------------------------------------------------------
def real_leg(cache_dir: str) -> dict:
    out = {"cache_dir": cache_dir, "cl18": {}, "states": {}, "non_equity_identity": {},
           "breadth_effect": {}}
    for label, stem in sorted(CL18_STEMS.items()):
        r = asrc.resolve(stem, cache_dir)
        legacy = asrc.legacy_load(stem, cache_dir)
        out["cl18"][label] = {"legacy_through": legacy[-1][0] if legacy else None,
                              "new_through": r.data_through, "state": r.state,
                              "record": r.as_record()}
    # every paired stem
    import pathlib
    cache = pathlib.Path(cache_dir)
    states, moved, identity_bad, identity_n = {}, 0, [], 0
    for o in sorted(cache.glob("*_ohlcv.csv")):
        stem = o.name[:-len("_ohlcv.csv")]
        r = asrc.resolve(stem, cache_dir)
        key = r.state + ("" if r.chosen is None else f":{r.chosen.suffix}")
        states[key] = states.get(key, 0) + 1
        legacy = asrc.legacy_load(stem, cache_dir)
        if r.rows and legacy and r.rows[-1][0] > legacy[-1][0]:
            moved += 1
        from adaptive_apex.data_vendors import split_records as sr
        sym = asrc.symbol_from_stem(stem)
        if not sr.applies_to(sym):
            identity_n += 1
            with o.open(encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    try:
                        if abs(float(row["adjusted_close"]) - float(row["close"])) > 1e-9:
                            identity_bad.append(stem)
                            break
                    except (KeyError, ValueError):
                        continue
    out["states"] = states
    out["stems_moved_to_a_newer_source"] = moved
    out["non_equity_identity"] = {"files": identity_n, "adjusted_close != close": sorted(set(identity_bad))}
    # the breadth effect on the two frozen reference series
    try:
        import scripts.run_specifications as rs
        from scripts.loop_background import EFFECTS
        from adaptive_apex.research import breadth_admission as ba
        for label in ("AMD", "BTC"):
            stem = CL18_STEMS[label]
            new = asrc.resolve(stem, cache_dir)
            legacy = asrc.legacy_load(stem, cache_dir)
            if new.chosen is None or not legacy:
                continue
            fams = [f for _e, f in EFFECTS]

            def er(series):
                st = {}
                for f in fams:
                    try:
                        _g, cand = rs.GRIDS[f]
                        st[f] = rs.single_returns({stem: series}, f, cand, 0.0)
                    except Exception:               # noqa: BLE001
                        continue
                prep = ba.prepare(st)
                return round(ba.effective_rank(prep.streams), 4), prep.bars

            frozen_end = legacy[-1][0]
            same_window_new = [r for r in new.rows if r[0] <= frozen_end]
            out["breadth_effect"][label] = {
                "frozen_file_window_end": frozen_end, "current_window_end": new.data_through,
                "er_frozen_file": er(legacy), "er_current_file_current_window": er(new.rows),
                "er_current_file_same_window": er(same_window_new),
            }
    except Exception as exc:                        # noqa: BLE001
        out["breadth_effect"]["error"] = f"{type(exc).__name__}: {exc}"[:200]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out", default=None)
    ap.add_argument("--cache", default=os.path.join(REPO, "data", "cache"))
    ap.add_argument("--no-real", action="store_true")
    for p in ("legacy-order", "newest-any", "silent-raw"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    plant = next((p for p in ("legacy_order", "newest_any", "silent_raw")
                  if getattr(a, f"plant_{p}")), None)
    rule = RULES[plant or "newest_adjusted"]
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [
        int(_dt.date.today().strftime("%Y%m%d"))]
    runs = [run_worlds(rule, s, a.worlds) for s in seeds]
    ok = all(sum(r["n_fails"].values()) == 0 for r in runs)
    report = {"gate": "mc_cl259_adjusted_source", "rule": plant or "newest_adjusted",
              "plant": plant, "seeds": seeds, "runs": runs, "R24": R24,
              "verdict": ("GREEN" if ok else "RED") + (f" (plant {plant})" if plant else "")}
    if not plant and not a.no_real:
        report["real"] = real_leg(a.cache)
    text = json.dumps(report, indent=1, default=str)
    path = gate_report.write_record(text, os.path.abspath(a.out)) if a.out else \
        gate_report.write_report(report, "mc_cl259_adjusted_source")
    print(report["verdict"], "->", path)
    for r in runs:
        print(json.dumps({"seed": r["seed"], "counts": r["counts"], "n_fails": r["n_fails"]}))
    if "real" in report:
        print(json.dumps({k: report["real"][k] for k in ("states", "stems_moved_to_a_newer_source",
                                                         "non_equity_identity", "breadth_effect")},
                         indent=1, default=str))
        for label, v in report["real"]["cl18"].items():
            print(f"  {label:7s} legacy through {v['legacy_through']}  new through {v['new_through']}  {v['state']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
