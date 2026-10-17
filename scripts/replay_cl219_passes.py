r"""CL-219 before-and-after: the cross-rule door replayed over every RECORDED final pass. Read-only.

    py -3.14 scripts/replay_cl219_passes.py [--resamples 2000] [--write]

The door changes what spawns, so it owes a before-and-after on real cells, not only simulation. This replays the
SHIPPED door (`cross_rule_door.evaluate` through the loop's own `cross_rule_pool`) over each row of
`data/loop_state/bg_passes.jsonl` whose `final_pass` is true, and says which of them it would have refused.

READ-ONLY BY CONSTRUCTION. Every writer the loop module owns that could be reached (`mark`, the trial pool's
`register`, `judge_survivor`) is replaced with a function that RAISES, so a replay that tried to write fails loudly
instead of touching a live ledger. Bars are read from the vendor cache with `refresh=False`.

WHAT IS RECONSTRUCTED, AND THEREFORE APPROXIMATE (stated on every row of the record):
  * the series: the cache as it stands, truncated at the row's `run_on` — not the data gate's trusted prefix of
    that day, which no row records;
  * the regime labels: `filtered_labels` on that series, as `prepare_instrument` computes them;
  * the cost: the registry's all-in round trip as of `run_on` (`cell_cost.registry_cost`), the loop's senior
    source; where the pass PREDATES the instrument's schedule, the schedule as of `CURRENT_SCHEDULE_AS_OF` (said on
    the row: the day itself charged a per-class interim that no row recorded); where the registry has no schedule
    for the instrument at all the row is SKIPPED and named, never charged a guess;
  * the candidate and its grid: `GRIDS[family]` as the loop holds it today, with the F04 scope applied.
A replay whose own KC4 (`spa_test` over the rebuilt grid) does not reproduce the recorded `kc4_pass` is reported as
NOT REPRODUCED and is not counted either way: its inputs differ from the day's.

Resamples default to 2,000 (R-KILL-4 rules 10,000 for the live door); stated in the record.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))
os.chdir(REPO)

OUT = os.path.join(REPO, "artifacts", "cl219_cross_rule_kc4_2026-10-14")
#: R1 - chosen a priori: the date this replay was built; a schedule registered after a pass is the
#: nearest MEASURED cost the registry has, and a fixed date keeps the replay reproducible.
CURRENT_SCHEDULE_AS_OF = "2026-10-14"


def _refuse(name):
    def f(*a, **k):
        raise RuntimeError(f"replay is read-only: {name} was called")
    return f


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--resamples", type=int, default=2000)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)

    import yaml
    import loop_background as L
    from adaptive_apex.research import cross_rule_door as X
    from adaptive_apex.research import cell_cost as CC
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research.hansen_spa import spa_test

    L.mark = _refuse("mark")
    L.register = _refuse("register")
    L.judge_survivor = _refuse("judge_survivor")

    universe = yaml.safe_load(open("config/instrument_universe.yaml", encoding="utf-8"))
    for extra in ("data/prospecting/instrument_universe_synced.yaml",     # R-CL244-5: under data/
                  "data/prospecting/instrument_universe_discovered.yaml"):
        if os.path.exists(extra):
            from adaptive_apex.prospecting.creation_universe_sync import merge_universes
            more = yaml.safe_load(open(extra, encoding="utf-8"))
            if more:
                universe = merge_universes(universe, more)
    specs = {s["symbol"]: s for c in universe.values() for s in (c or [])}
    L._F04_UNIVERSE = universe

    rows = [json.loads(x) for x in open("data/loop_state/bg_passes.jsonl", encoding="utf-8") if x.strip()]
    rows = [r for r in rows if r.get("final_pass")]
    out = []
    for r in rows:
        sym, fam, run_on, iv = r["instrument"], r["family"], r["run_on"], r.get("interval", "1d")
        rec = {"strategy_id": r["strategy_id"], "instrument": sym, "family": fam, "run_on": run_on,
               "recorded_kc4_p": r.get("kc4_spa_p")}
        try:
            spec = specs[sym]
            series = [b for b in L.get_bars(spec, interval=iv, fetched_on=run_on, refresh=False)
                      if b[0][:10] <= run_on]
            labels = L.filtered_labels([{"ts": d, "close": p} for d, p in series])
            px = series[-1][1]
            reg = CC.registry_cost(sym, as_of=run_on, share_price_usd=px)
            rec["cost_as_of"] = run_on
            if not reg.priced and "none covers" in reg.reason:
                # the pass predates the instrument's registration: price it at
                # the CURRENT schedule, said on the row (the day itself charged
                # a per-class interim no row recorded)
                reg = CC.registry_cost(sym, as_of=CURRENT_SCHEDULE_AS_OF, share_price_usd=px)
                rec["cost_as_of"] = CURRENT_SCHEDULE_AS_OF + " (the pass predates the schedule)"
            if not getattr(reg, "priced", False):
                rec.update(state="SKIPPED", reason=f"registry cannot price it: {getattr(reg, 'reason', reg)}")
                out.append(rec)
                print(rec["strategy_id"], sym, fam, "SKIPPED", rec["reason"][:160])
                continue
            cost = reg.round_trip
            data_date = series[-1][0][:10]
            st = L._f04_state(run_on)
            params = None
            if fam in fs.F04_FAMILIES and not st.get("error"):
                scope = st["ctx"].decide(fam, sym, iv, data_date)
                params = scope.params if scope.applies else None
            grid = ([{**g, **params} for g in L.rs.GRIDS[fam][0]] if params else L.rs.GRIDS[fam][0])
            cand = fs.scoped_candidate(L.rs, fam, params) if fam in fs.F04_FAMILIES else dict(L.rs.GRIDS[fam][1])
            variants = []
            for p in grid:
                net = L.rs.single_returns({sym: series}, fam, p, cost)
                dated = [(series[i][0], net[i - L.rs.WARMUP]) for i in range(L.rs.WARMUP, len(series))]
                dated = [(d, x) for d, x in dated if d in labels]
                variants.append((p, dated, L.boundary_for_dated(dated).index))
            _, dated, dev_n = next(v for v in variants if v[0] == cand)
            dev = [x for _, x in dated[:dev_n]]
            pool = {",".join(f"{k}={v}" for k, v in sorted(p.items())): [x for _, x in d[:n]]
                    for p, d, n in variants if p != cand}
            kc4 = spa_test(candidate="c", candidate_returns=dev, pool_returns=pool, block_length=5.0,
                           resamples=a.resamples, seed=L.rs.KC4_SEED)
            rec["replayed_kc4_p"] = kc4.p_consistent
            if kc4.p_consistent > 0.05:
                rec.update(state="NOT REPRODUCED",
                           reason="the rebuilt KC4 does not pass: the replay's inputs differ from the day's")
                out.append(rec)
                print(rec["strategy_id"], sym, fam, "NOT REPRODUCED", kc4.p_consistent)
                continue
            xr = L.cross_rule_pool(run_on=run_on, sym=sym, interval=iv, data_date=data_date,
                                   series=series, labels=labels, cost=cost, family=fam)
            dev_dates = [d for d, _ in dated[:dev_n]]
            ser, uns = {}, list(xr.unseen)
            for k, dl in xr.series.items():
                if [d for d, _ in dl[:dev_n]] == dev_dates:
                    ser[k] = [x for _, x in dl[:dev_n]]
                else:
                    uns.append((k, "dates do not align"))
            v = X.evaluate(candidate=r["strategy_id"], candidate_dev=dev, own_grid_dev=pool,
                           rules=X.RulePool(ser, tuple(uns), xr.prior_looks, xr.admitted),
                           alpha=0.05, block_length=5.0, resamples=a.resamples, seed=L.rs.KC4_SEED)
            rec.update(state=v.state, would_pass=X.apply(v, True)[0], door=v.as_record())
        except Exception as exc:                                    # noqa: BLE001
            rec.update(state="ERROR", reason=f"{type(exc).__name__}: {str(exc)[:200]}")
        out.append(rec)
        print(rec["strategy_id"], sym, fam, rec.get("state"), rec.get("would_pass"),
              (rec.get("door") or {}).get("p_candidate"), (rec.get("door") or {}).get("level"),
              (rec.get("door") or {}).get("pool_size"), rec.get("reason", ""))
    tally = {}
    for rec in out:
        k = rec["state"] if rec["state"] not in (X.PASSED, X.FAILED, X.NOT_CONSULTED) else (
            "WOULD PASS" if rec.get("would_pass") else "WOULD BE REFUSED")
        tally[k] = tally.get(k, 0) + 1
    print("TALLY", json.dumps(tally))
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        print("wrote", GR.write_record(json.dumps(
            {"resamples": a.resamples, "rows": out, "tally": tally,
             "approximations": ["cache truncated at run_on, not the day's trusted prefix",
                                "registry cost as of run_on; unpriced rows skipped",
                                "GRIDS and F04 scope as held today"]},
            indent=1, default=str), os.path.join(OUT, f"replay_passes_resamples{a.resamples}.json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
