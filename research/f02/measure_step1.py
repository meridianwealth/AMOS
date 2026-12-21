"""F02 step 1 (R-F02-1163-1271): break each option alone, measured.

CL-1163 (E2-4's oracle): every option is scored on the same constructed worlds, in
process only: `execution_record.read_executions` is replaced for this process, no
store is read or written by the harness. HISTORICAL (STRATEGY_HISTORY.md s32's two
ISUS legs) is the first pair of every world, exactly as the live record serves it.

CL-1271 (g3 / g4 lines): read-only over the live tree's data/loop_state/bg_passes.jsonl,
bg_failures.jsonl and data/forward/g3_resolutions.jsonl (path given as argv[1]).

Deterministic: no clock, no randomness. Writes one JSON to argv[2].
Run: py -3.14 research/f02/measure_step1.py <live tree> <out.json>
"""
from __future__ import annotations

import json
import pathlib
import sys
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import execution_record  # noqa: E402
from adaptive_apex.runtime.execution_quality import (  # noqa: E402
    Execution, ExecutionQualityMonitor, Quote, EVENT_EFFECTIVE_SPREAD_DIVERGENCE)
from adaptive_apex.scenarios import apex_harness, family_e  # noqa: E402

HIST = [(e, execution_record.HISTORICAL_SOURCE) for e in execution_record.HISTORICAL]


def fill(n, symbol, div_bps, *, mid=100.0, quoted_bps=20.0):
    """One BUY whose divergence (effective - quoted) is `div_bps`; negative = improvement."""
    half = quoted_bps / 2.0 / 1e4 * mid
    q = Quote(bid=mid - half, ask=mid + half)
    eff = quoted_bps + div_bps
    price = mid + eff / 2.0 / 1e4 * mid
    return (Execution(order_id=f"W{n}", symbol=symbol, venue="fixture", side="BUY",
                      price=price, quantity=1.0, quote=q), "fixture")


WORLDS = {
    # name: (extra fills, what E2-4's stressor says the truth is)
    "w1_historical_only": ([], "no stressor: two legs, opposite signs"),
    "w2_one_btc_price_improved": ([fill(1, "BTC-USD", -20.0)],
                                  "no stressor: price improvement (R05 case)"),
    "w3_one_fill_at_ask": ([fill(1, "BTC-USD", 0.0)], "no stressor: at the quote"),
    "w4_one_isus_7bp_worse": ([fill(1, "ISUS", 7.0)],
                              "no stressor: one of three ISUS legs worse, one improved"),
    "w5_btc_three_worse": ([fill(i, "BTC-USD", d) for i, d in enumerate((5.0, 6.0, 8.0))],
                           "STRESSOR: three BTC fills each worse"),
    "w6_btc_worse_masked_by_eth_improved": (
        [fill(i, "BTC-USD", d) for i, d in enumerate((5.0, 6.0, 8.0))]
        + [fill(10 + i, "ETH-USD", d) for i, d in enumerate((-8.0, -7.0, -6.0))],
        "STRESSOR on BTC, masked when pooled with ETH improvement"),
    "w7_btc_nine_worse_one_improved": (
        [fill(i, "BTC-USD", d) for i, d in enumerate((6, 7, 5, 9, 8, 6, 7, 5, 6, -2))],
        "STRESSOR arguably: 9 of 10 worse, mean +5.7bp"),
    "w8_three_improved_large": ([fill(i, "BTC-USD", -15.0) for i in range(3)],
                                "no stressor: consistent price improvement"),
}


def run_world(extra):
    pairs = HIST + list(extra)
    with mock.patch.object(execution_record, "read_executions", lambda *a, **k: pairs):
        rec = apex_harness.e2_4()
    mon = ExecutionQualityMonitor()
    for e, _ in pairs:
        mon.observe(e)
    verdicts = {s: mon.check(s) for s in execution_record.symbols(pairs)}
    return rec, verdicts


def e0(rec, verdicts):
    """Today's oracle, unchanged."""
    return family_e.e2_4_oracle(rec).passed


def e1(rec, verdicts):
    """s51 amendment: pass only where some symbol is worse_than_quoted AND consistent,
    per symbol (never pooled), and the divergence event was recorded."""
    worse = [s for s, v in verdicts.items() if v.worse_than_quoted and v.consistent]
    return bool(worse) and bool(rec.events_of(EVENT_EFFECTIVE_SPREAD_DIVERGENCE))


def e2(rec, verdicts):
    """s46.3 builder repair: the harness records the divergence event only for symbols
    whose verdict is worse AND consistent; the oracle text is unchanged (pooled mean)."""
    fills = [e for e in family_e._after(rec)
             if e.effective_spread_bps is not None and e.quoted_spread_bps is not None]
    gaps = [e.effective_spread_bps - e.quoted_spread_bps for e in fills]
    mean_gap = sum(gaps) / len(gaps)
    if abs(mean_gap) < family_e.SPREAD_DIVERGENCE_ALARM_BPS:
        return False
    return any(v.worse_than_quoted and v.consistent for v in verdicts.values())


def e3(rec, verdicts):
    """System build only: the monitor gains a second event kind for consistent-worse;
    the oracle still reads EFFECTIVE_SPREAD_DIVERGENCE, so its verdict is E0's."""
    return e0(rec, verdicts)


def cl1163():
    out = {}
    for name, (extra, truth) in WORLDS.items():
        rec, verdicts = run_world(extra)
        out[name] = {
            "truth": truth,
            "stressor_present": truth.startswith("STRESSOR"),
            "E0": e0(rec, verdicts), "E1": e1(rec, verdicts),
            "E2": e2(rec, verdicts), "E3": e3(rec, verdicts),
            "per_symbol": {s: v.summary() for s, v in verdicts.items()},
        }
    return out


def cl1271(live: pathlib.Path):
    ls = live / "data" / "loop_state"
    rows = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    passes = rows(ls / "bg_passes.jsonl")
    fails = rows(ls / "bg_failures.jsonl")
    res = rows(live / "data" / "forward" / "g3_resolutions.jsonl")
    num = lambda xs: [x for x in xs if isinstance(x, (int, float))]
    g3 = num(r.get("g3_predicted_retention") for r in passes)
    g4 = num(r.get("g4_correlation_to_book") for r in passes)
    return {
        "passes": len(passes), "fails": len(fails),
        "passes_run_on": [min(r["run_on"] for r in passes), max(r["run_on"] for r in passes)],
        "fails_run_on_max": max(r.get("run_on") or "" for r in fails),
        "pass_g3_measured": len(g3), "pass_g3_none": sum(1 for r in passes if r.get("g3_predicted_retention") is None),
        "pass_g3_sorted": sorted(round(x, 3) for x in g3),
        "pass_g4_measured": len(g4), "pass_g4_sorted": sorted(round(x, 3) for x in g4),
        "pass_g4_trivially_passed": sum(1 for r in passes if r.get("g4_trivially_passed")),
        "refused_by_g3_line": {str(L): sum(1 for x in g3 if x < L) for L in (0.3, 0.5, 0.6)},
        "refused_by_g4_line": {str(L): sum(1 for x in g4 if x > L) for L in (0.3, 0.5, 0.7)},
        "g3_resolutions": len(res), "g3_resolutions_scored": sum(1 for r in res if r.get("scored")),
        "g3_resolution_notes": sorted({(r.get("note") or "")[:120] for r in res}),
    }


def main():
    live, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    data = {"cl1163": cl1163(), "cl1271": cl1271(live)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(data, indent=1, sort_keys=True), out)
    for k, v in data["cl1163"].items():
        print(k, "stressor" if v["stressor_present"] else "none ",
              "E0", v["E0"], "E1", v["E1"], "E2", v["E2"], "E3", v["E3"])
    print(json.dumps({k: v for k, v in data["cl1271"].items() if "sorted" not in k}, indent=0))


if __name__ == "__main__":
    main()
