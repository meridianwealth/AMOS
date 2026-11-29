"""L05 `CR-DOOR-SELF-STATING` — the production-path proof, on REAL cells.

WHY THIS EXISTS. `tests/test_door_record_self_stating.py` proves the mechanism
and `scripts/mc_door_record.py` proves it on 400 planted worlds, but both are
synthetic, and the wiring in `scripts/loop_background.py` was pinned only on its
SOURCE. L01 and L02 are the standing reminder that a mechanism can be built,
tested, and never actually called. This drives real cached series through the
three production calls the sweep makes — `rs.trades_for` ->
`kill_criteria.evaluate_kill_criteria` -> `robustness_gate.assemble` ->
`door_records` — and reads what comes out.

**IT WRITES NOTHING.** CL-85 is the logged fault for a harness that redirected
`lb.POOL` / `lb.STATE` into live loop state; this touches neither, and it reads
the series cache directly rather than through `market_data.get_daily`, which is
API-first and cache-through and would therefore fetch and write.

THE PART THAT TOOK THREE ATTEMPTS, recorded because it is the finding:

  1. Full-history cells on BTC, XRP, ISUS and the three ratified fx crosses ALL
     land on the RATIO arm — ten of ten. The arm is chosen by the COMPARATOR's
     sign, and buy-and-hold on every one of those instruments has a POSITIVE
     return-per-maxDD over its whole history. So a proof built from full history
     never touches the arm CL-79 is about, and would have read as a clean pass
     while testing nothing.
  2. The loop does not judge full history: it judges a DEVELOPMENT WINDOW. Inside
     a real sub-window the comparator can lose, which is where the 354 records
     came from. `losing_windows` finds those windows FROM THE DATA rather than
     choosing dates, so the cells are real and the arm is reached.
  3. A cell that errors or is skipped is a BREACH here, never a silent pass. The
     first version of this proof printed "BREACHES: none" with every cell dead
     on a TypeError.

Usage:
  py -3.14 scripts/prove_door_record_live.py [--json artifacts/...json]

Exit 0 only if every cell ran, every record declares its comparison, every
record with a pair replays, no reason is blank or contradicts its state, AND the
sign-crossed arm was actually reached.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # F200: never rebind; a dropped wrapper closes the shared buffer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.run_specifications as rs                                   # noqa: E402
from adaptive_apex.reporting.l_emitter import door_replay                  # noqa: E402
from adaptive_apex.research.robustness_gate import (                       # noqa: E402
    apply_comparison, assemble, door_records)
from adaptive_apex.strategy_testing import kill_criteria as kc             # noqa: E402

#: config/system.yaml's undated round-trip scalar, halved per side. It is the
#: loop's own input and is date-blind by construction (CLAUDE.md's cost section).
COST = 160.0 / 1e4 / 2.0

#: real instruments: the two ratified `traded_universe` members, the LSE ETF and
#: the three ratified fx crosses.
INSTRUMENTS = ("BTC-USD.CC", "XRP-USD.CC", "ISUS.LSE",
               "MXNZAR.FOREX", "CHFZAR.FOREX", "CHFSGD.FOREX")
#: real families from `loop_background.EFFECTS` at real candidates from
#: `run_specifications`' own GRID/SINGLE table (ts_momentum keys on "N").
FAMILIES = (("ts_momentum", {"N": 63}), ("ts_momentum", {"N": 252}),
            ("ma_cross", {"N": 200}))
WINDOW = 900


def series_for(inst_key: str):
    """The cached daily series, read directly. No fetch, no write."""
    path = os.path.join("data", "cache",
                        inst_key.replace(".", "_") + "_daily.csv")
    if not os.path.isfile(path):
        return None
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            d, v = row.get("date"), row.get("value")
            if d and v not in (None, ""):
                out.append((str(d), float(v)))
    return out or None


def losing_window(series, width: int = WINDOW):
    """The first contiguous window whose BUY-AND-HOLD return-per-maxDD is
    non-positive — the condition that selects KC1's sign-crossed arm.

    Found from the data, never chosen: picking dates would make the arm an
    author's decision rather than a property of the series.
    """
    for start in range(0, max(1, len(series) - width), 150):
        win = series[start:start + width]
        if len(win) < width - 200:
            break
        closes = [c for _, c in win]
        st = kc._curve_stats(kc.build_buy_and_hold_curve(closes),
                             len(closes) - 1)
        if st.return_over_max_dd is not None and st.return_over_max_dd <= 0:
            return start, win
    return None, None


def judge(inst_key, family, candidate, win):
    """The three production calls, in the sweep's own order."""
    trades, closes = rs.trades_for({inst_key: win}, inst_key, family,
                                   candidate, COST)
    r = kc.evaluate_kill_criteria(candidate=f"PROOF-{family}-{inst_key}",
                                  validator_asset=inst_key, trades=trades,
                                  closes=closes)
    g1 = assemble(
        observations=len(closes), min_track_record=2300.0, mintrl_reason="",
        plateau_passed=True, plateau_reason="", median_lag_bars=0.0,
        median_hold_bars=5.0, lag_reason="", resampled_p95_drawdown=0.19,
        drawdown_limit=0.19, drawdown_reason="", cost_sr_per_year=0.3,
        family_cost_ceiling=0.4, cost_reason="",
        kc1_pass=r.kc1_pass, kc1_ratio=r.kc1_ratio,
        kc2_pass=r.kc2_pass, kc2_ratio=r.kc2_ratio,
        kc3_pass=r.kc3_pass if r.kc3_evaluated else None,
        kc_reason="" if r.kc3_evaluated else "no closed-trade ledger",
        kc1_record=r.kc1_door.as_record() if r.kc1_door else None,
        kc2_record=r.kc2_door.as_record() if r.kc2_door else None,
        kc3_record=r.kc3_door.as_record() if r.kc3_door else None)
    return r, g1, door_records(g1.doors), len(trades), len(closes)


def head_would_have(door: str, r) -> tuple:
    """HEAD's pair for this door, and what it replays to.

    HEAD recorded `(kc1_ratio, 1.0)` and `(kc2_ratio, 0.50)` whichever arm
    decided. This is the counterfactual the fault row is about, computed rather
    than described.
    """
    if door == "kc1_risk_gate":
        v, t, op = r.kc1_ratio, 1.0, ">"
    else:
        v, t, op = r.kc2_ratio, 0.50, ">="
    if v is None:
        return None, None, None
    return v, t, ("PASSED" if apply_comparison(op, float(v), t) else "FAILED")


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    bad, ran, arms, recs, rows_out = [], 0, {}, [], []
    for inst in INSTRUMENTS:
        series = series_for(inst)
        if series is None:
            bad.append(f"{inst}: no cached daily series")
            continue
        for label, win in (("full", series),
                           ("losing", losing_window(series)[1])):
            if win is None:
                print(f"\n### {inst} [{label}]: no window with a losing "
                      f"comparator in this series — stated, not skipped")
                continue
            if len(win) < rs.WARMUP + 60:
                bad.append(f"{inst} [{label}]: window too short")
                continue
            for family, candidate in FAMILIES:
                try:
                    r, g1, rec, n_tr, n_cl = judge(inst, family, candidate, win)
                except Exception as exc:
                    # A CELL THAT NEVER RAN MAY NOT READ AS CLEAN (R4 clause b).
                    bad.append(f"{family}@{inst} [{label}]: did not run "
                               f"({type(exc).__name__}: {exc})")
                    continue
                ran += 1
                recs.append(rec)
                arm = rec["kc1_risk_gate"]["branch"]
                arms[arm] = arms.get(arm, 0) + 1
                row = {"instrument": inst, "window": label,
                       "from": win[0][0], "to": win[-1][0],
                       "family": family, "candidate": candidate,
                       "bars": n_cl, "trades": n_tr,
                       "gate": g1.state.value, "arm": arm,
                       "bh_rmdd": r.buy_and_hold.return_over_max_dd,
                       "strategy_rmdd": r.strategy.return_over_max_dd,
                       "doors": {}}
                if not a.quiet:
                    print(f"\n--- {family}{candidate}@{inst} [{label} "
                          f"{win[0][0]}..{win[-1][0]}] arm={arm} "
                          f"gate={g1.state.value}")
                for door in ("kc1_risk_gate", "kc2_return_floor",
                             "kc3_fragility", "regime_lag",
                             "sample_sufficiency", "parameter_plateau"):
                    d = rec[door]
                    row["doors"][door] = d
                    if door in ("kc1_risk_gate", "kc2_return_floor"):
                        hv, ht, hrep = head_would_have(door, r)
                        row["doors"][door] = dict(
                            d, head_value=hv, head_threshold=ht,
                            head_replays_to=hrep,
                            head_disagrees=(hrep is not None
                                            and hrep != d["state"]))
                        if not a.quiet:
                            print(f"    {door:<20} {d['state']:<7} "
                                  f"branch={d['branch']:<13} "
                                  f"cmp={str(d['comparison']):<4} "
                                  f"scale={d['scale']:<18} "
                                  f"replays={d['replays']}")
                            print(f"      now  value={d['value']!r} "
                                  f"threshold={d['threshold']!r}")
                            print(f"      HEAD value={hv!r} threshold={ht!r} "
                                  f"-> replays {hrep} vs stored {d['state']}"
                                  + ("   << UNREADABLE UNDER HEAD"
                                     if hrep is not None
                                     and hrep != d["state"] else ""))
                    if "comparison" not in d:
                        bad.append(f"{family}@{inst} [{label}]/{door}: no comparison field")
                    if d["replays"] is False:
                        bad.append(f"{family}@{inst} [{label}]/{door}: DOES NOT REPLAY")
                    if not str(d["reason"]).strip():
                        bad.append(f"{family}@{inst} [{label}]/{door}: blank reason")
                    if ("not evaluated" in str(d["reason"]).lower()
                            and d["state"] != "CANNOT_EVALUATE"):
                        bad.append(f"{family}@{inst} [{label}]/{door}: "
                                   f"reason contradicts state")
                rows_out.append(row)

    # the counterfactual, totalled: how many of these real records would have
    # been unreadable under HEAD's pair.
    unreadable = sum(1 for r_ in rows_out
                     for door in ("kc1_risk_gate", "kc2_return_floor")
                     if r_["doors"][door].get("head_disagrees"))
    pairs = sum(1 for r_ in rows_out for _ in ("kc1_risk_gate", "kc2_return_floor"))

    print("\n=== THE PUBLISHER, over every record produced here ===")
    pub = {}
    rows = [{"run_on": "2026-10-05", "g1_door_values": x} for x in recs]
    for door in ("kc1_risk_gate", "kc2_return_floor"):
        rp = door_replay(rows, door)["replay"]
        pub[door] = rp
        print(f"  {door}: with_values={rp['with_values']} "
              f"step_absent={rp['step_absent']} legacy={rp['legacy']} "
              f"step_scale={rp['step_scale']} pass_now={rp['pass_now']}")

    if "sign_crossed" not in arms:
        bad.append("THE SIGN-CROSSED ARM WAS NEVER REACHED: this proof does "
                   "not touch the arm CL-79 is about, so it asserts nothing "
                   "about it")
    if not ran:
        bad.append("NO CELL RAN: this proof asserts nothing")

    print("\n" + "=" * 70)
    print(f"REAL CELLS RUN: {ran}   KC1 ARMS REACHED: {arms}")
    print(f"KC1/KC2 RECORDS THAT WOULD BE UNREADABLE UNDER HEAD: "
          f"{unreadable} of {pairs}")
    print("BREACHES:", bad or "none")
    if a.json:
        os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"cells": rows_out, "arms": arms, "publisher": pub,
                       "cells_run": ran, "unreadable_under_head": unreadable,
                       "kc_pairs": pairs, "breaches": bad,
                       "verdict": "GREEN" if not bad else "FAILED"},
                      fh, indent=1, default=str)
        print("wrote", a.json)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
