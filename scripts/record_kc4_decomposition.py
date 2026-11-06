"""Store WHY each KC4 verdict came out as it did, not just the p-value.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `post_test.jsonl` records KC4 as a
p-value inside a prose string. Across 244 strategies, 47 cleared KC1 and 0
cleared KC4, and the record could not say which configuration beat the
candidate, by how much, or how far short the sweep fell. *"Everything failed"*
and *"the bar is unreachable"* are different findings and a p-value cannot
distinguish them.

**What Apex does in its absence:** a future session reading this ledger to
avoid repeating the current batch's mistakes learns only that everything died
at KC4 — not that on 13 of 19 the candidate was beaten by a configuration from
its own grid, nor that seven scored a flat zero because no configuration in
the sweep beat buy-and-hold at all.

WHAT THIS RECORDS THAT THE P-VALUE CANNOT
==========================================
`statistic`        — the studentised max the test actually used
`critical_value_95`— **THE BAR.** How far short, not merely that it fell short
`argmax`           — WHICH model achieved the maximum
`candidate_rank`   — where the traded configuration placed in its own sweep

**THE FINDING THIS EXISTS TO PERSIST.** Hansen's statistic is a maximum over
the whole model set, candidate and pool together, so the null is *"no model in
this sweep beats the benchmark"* — NOT *"the candidate beats it"*. Where the
argmax is a pool member, rejecting the null would not have validated the
candidate. Sound as a KILL gate; not a validation. Nothing in the record said
so.

WHY IT RECOMPUTES
=================
The verdicts already exist and the intermediates do not. The runner is
deterministic — same spec, prices, rule code and seed give the same series —
so the decomposition is re-derived rather than guessed.

**AND THAT IS ONLY SAFE TODAY.** `code_hash` is populated on all 667 rows;
`data_snapshot_hash`, `window_start` and `window_end` are populated on NONE.
Twenty-six tickers were fetched and every basket shortened by 138 bars during
2026-08-25, so two rows carrying the same `code_hash` can describe different
worlds. This run therefore stamps the data hash it used, and the limitation is
written onto every row it produces.

DETERMINISM
===========
Fixed seed. `recorded_on` threaded in.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import scripts.run_specifications as R  # noqa: E402
from adaptive_apex.research.backtest_costs import price_window  # noqa: E402
from adaptive_apex.research.hansen_spa import (  # noqa: E402
    KC4_BLOCK_LENGTH, KC4_SEED, spa_decompose,
)
from adaptive_apex.research.post_test_record import (  # noqa: E402
    PostTestRecord, append,
)

RESAMPLES = 2000


def data_hash() -> str:
    """A hash over every price file the run reads. **The field the records
    left empty on all 667 rows**, which is why 'recompute from the record'
    was an assumption rather than a guarantee."""
    h = hashlib.sha256()
    for path in sorted(R.PRICES) + sorted(R.AUX_FILES):
        if path.exists():
            h.update(path.name.encode())
            h.update(str(path.stat().st_size).encode())
            h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()[:16]


def main() -> int:
    from adaptive_apex.research.library_retired import refuse
    refuse("scripts/record_kc4_decomposition.py")  # CL-575
    on = sys.argv[1] if len(sys.argv) > 1 else "2026-08-26"
    specs = json.loads((REPO / "data" / "specifications"
                        / "section_e_library_2026-08-25.json")
                       .read_text(encoding="utf-8"))["specifications"]
    by = {s["strategy_id"]: s for s in specs}
    pr = R.load_prices()
    dates = sorted({d for s in pr.values() for d in s})
    R._COST = price_window(instrument_id="SPY", venue_id="ibkr",
                           account_class="retail_spot", dates=dates,
                           size_usd=10_000.0,
                           interim_per_side_bps=R.INTERIM_PER_SIDE_BPS,
                           interim_basis=R.INTERIM_BASIS,
                           known_by=on)                   # CL-222
    cost = R._COST.round_trip_bps / 10_000
    dhash = data_hash()
    print(f"  data_snapshot_hash {dhash}")

    LIMIT = (
        "**RECOMPUTED, NOT CAPTURED AT RUN TIME.** The original runs recorded "
        "only a p-value; these intermediates are re-derived from the same "
        "spec, prices, rule code and seed. The runner is deterministic so the "
        "series reproduce — but the original rows carry NO data_snapshot_hash, "
        "window_start or window_end (empty on all 667), and 26 tickers were "
        "fetched and every basket shortened by 138 bars during 2026-08-25. "
        "This row stamps the data hash it used; the rows it describes do not.")

    done, skipped = 0, {}
    for sid in sorted(by):
        s = by[sid]
        if s["data_verdict"] == "BLOCKED_DATA":
            continue
        if any(s[f]["precedence"] == "SPEC_SILENT"
               for f in ("E9_entry", "E10_exit", "E_INSTRUMENT")):
            continue
        if s["family"] not in R.GRIDS:
            continue
        try:
            grid, cand = R.candidate_for(s)
            inst = s["E_INSTRUMENT"]["value"]
            inst = inst if isinstance(inst, list) else [inst]
            per = R.series_for(pr, tuple(inst))
            per = {t: x for t, x in per.items() if len(x) > R.WARMUP + 60}
            if not per or (s["family"] == "xs_momentum" and len(per) < 3):
                skipped[sid] = "universe too small for the family"
                continue
            ev = {f"g{i}": R.evaluate(per, s["family"], p, cost)
                  for i, p in enumerate(grid)}
            base = R.evaluate(per, s["family"], cand, cost)
            common = (sorted(set.intersection(*[{d for d, _ in x}
                                                for x in per.values()]))
                      if len(per) > 1
                      else sorted(d for d, _ in next(iter(per.values()))))
            at = {t: {d: i for i, (d, _) in enumerate(x)}
                  for t, x in per.items()}
            bh = []
            for j in range(R.WARMUP, len(common)):
                d, prev = common[j], common[j - 1]
                day, k = 0.0, 0
                for t, x in per.items():
                    i0, i1 = at[t].get(prev), at[t].get(d)
                    if i0 is not None and i1 is not None and x[i0][1] > 0:
                        day += math.log(x[i1][1] / x[i0][1])
                        k += 1
                if k:
                    bh.append(day / k)
            n = min(len(base), len(bh), min(len(v) for v in ev.values()))
            if n < 100:
                skipped[sid] = f"only {n} aligned periods"
                continue
            d = spa_decompose(
                candidate=sid, candidate_returns=base[-n:],
                pool_returns={k: v[-n:] for k, v in ev.items()},
                benchmark_returns=bh[-n:], block_length=KC4_BLOCK_LENGTH,
                resamples=RESAMPLES, seed=KC4_SEED)
        except Exception as exc:  # noqa: BLE001
            skipped[sid] = f"{type(exc).__name__}: {str(exc)[:70]}"
            continue

        payload = (
            f"KC4 DECOMPOSED — statistic {d.statistic:.4f} vs the 95% "
            f"critical value {d.critical_value_95:.4f} "
            f"(shortfall {d.shortfall:+.4f}). "
            f"The maximum was achieved by "
            f"{'the CANDIDATE' if d.candidate_is_argmax else d.argmax}; "
            f"the traded configuration ranks {d.candidate_rank} of "
            f"{len(d.studentised)} in its own sweep. "
            + ("**THE CANDIDATE WAS NOT THE BEST MODEL IN ITS OWN SWEEP.** "
               "Hansen's statistic is a maximum over the whole model set, so "
               "rejecting the null here would not have validated the "
               "candidate — only the sweep. Sound as a kill gate; not a "
               "validation. "
               if not d.candidate_is_argmax else "")
            + ("**STATISTIC IS EXACTLY ZERO**, the floor: every model in the "
               "sweep had a negative mean excess return over the benchmark. "
               "Not one configuration beat buy-and-hold on average, however "
               "the ratio criteria read. "
               if d.statistic == 0.0 else "")
            + f"seed={KC4_SEED} resamples={RESAMPLES} "
              f"block={KC4_BLOCK_LENGTH} k={len(d.studentised)}.")

        append(PostTestRecord(
            strategy_id=sid, run_id=f"{sid}-KC4-DECOMPOSITION-{on}",
            recorded_on=on, data_snapshot_hash=dhash,
            code_hash=R.code_hash(),
            cost_model_version=f"{R._COST.round_trip_bps:.1f}bps round-trip",
            stated_gaps=f"{payload} {LIMIT}",
            measured={"spa_decomposition": payload}))
        flag = "" if d.candidate_is_argmax else "  <- beaten by its own pool"
        print(f"  {sid:<7}stat {d.statistic:>7.3f}  bar {d.critical_value_95:>6.3f}"
              f"  short {d.shortfall:>+7.3f}  rank {d.candidate_rank:>2}{flag}")
        done += 1

    print(f"\n  {done} decompositions recorded, {len(skipped)} skipped")
    for k, v in sorted(skipped.items())[:8]:
        print(f"    {k:<7}{v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
