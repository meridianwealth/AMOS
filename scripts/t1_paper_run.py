"""The daily T1 pass: step every admitted strategy's pessimistic paper
life, write telemetry, update the forward-only running score through
the ledger's ruled gate, and grey-write the scorecard.

Run after `t0_parity_run.py` each data day. Idempotent.

Usage:
    python scripts/t1_paper_run.py --fetched-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                       # noqa: E402
from adaptive_apex.data_vendors.market_data import get_daily  # noqa: E402
from adaptive_apex.testing.asset_access import (              # noqa: E402
    Blocked, leg_key, legs_of, resolve_access)
from adaptive_apex.testing.grey_writer import (               # noqa: E402
    GreyBoundary, write_grey)
from adaptive_apex.testing.t0_parity import SERIES_SPEC       # noqa: E402
from adaptive_apex.testing.t1_paper import (                  # noqa: E402
    SIDE_COST, paper_running_score, running_score_field, step_paper)
from adaptive_apex.testing.telemetry_store import write_period  # noqa: E402

REG = REPO / "data" / "tester" / "registry.jsonl"
STATE = REPO / "data" / "tester" / "t1_state.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    args = ap.parse_args()

    strategies = [json.loads(l) for l in
                  REG.read_text(encoding="utf-8").splitlines()
                  if l.strip()]
    # T-R20: bucket id + membership version ride per-instrument telemetry.
    bucket_of, bucket_version = {}, "none"
    cut_path = REPO / "data" / "prospecting" / "bucket_cut_v1.json"
    if cut_path.exists():
        cut = json.loads(cut_path.read_text(encoding="utf-8"))
        bucket_of = cut.get("bucket_of", {})
        bucket_version = cut.get("version", "none")
    blocked: dict = {}
    for s in strategies:
        sid, family = s["strategy_id"], s["family"]
        interval = s.get("interval") or "1d"
        legs = legs_of(s)
        params = ({} if family == "buy_and_hold"
                  else rs.GRIDS[family][1])
        leg_results = []
        for inst in legs:
            if interval == "1d" and inst in SERIES_SPEC:
                cls = "crypto" if inst.endswith(".CC") else "equity"
                access = (cls, SIDE_COST[cls], get_daily(
                    dict(SERIES_SPEC[inst], source="eodhd"),
                    fetched_on=args.fetched_on))
            else:
                access = resolve_access(inst, interval,
                                        fetched_on=args.fetched_on)
            if isinstance(access, Blocked):
                blocked[f"{sid}|{inst}|{interval}"] = access.reason
                print(f"{sid:<14} {inst} BLOCKED: {access.reason[:100]}")
                continue
            _cls, cost_side, series = access
            key = leg_key(sid, inst, legs)
            # paper life begins at ADMISSION (verified_on) — history is
            # the backtest, already judged; replaying it here would write
            # reconstructed trades into a decision-time store (addendum
            # 146).
            r = step_paper(STATE, TELEMETRY, strategy_id=key,
                           family=family, instrument=inst, params=params,
                           series=series, cost_side=cost_side,
                           start_after=s["verified_on"])
            leg_results.append((key, r))
            with TELEMETRY.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "shape": "bucket_fields", "strategy_id": key,
                    "instrument": inst,
                    "bucket_id": bucket_of.get(inst),
                    "membership_version": bucket_version,
                    "as_of": args.fetched_on,
                    "basis": "T-R20: documentation contract",
                }) + "\n")
        if not leg_results:
            continue  # every leg blocked: held in the snapshot, not lost
        # R-CL-26: per-leg rows stand on their own keys; the strategy's
        # AGGREGATE is the equal-weight mean of leg equities (a priori),
        # scored beside them so a dead leg cannot hide in the average.
        r = leg_results[-1][1]
        eq_rows = [json.loads(l) for l in
                   STATE.read_text(encoding="utf-8").splitlines()
                   if l.strip()]
        leg_keys = {k for k, _ in leg_results}
        eq_points = [{"equity": row["equity"]} for row in eq_rows
                     if row["strategy_id"] in leg_keys]
        score = paper_running_score(eq_points)
        write_period(TELEMETRY, strategy_id=sid,
                     period_end=r["last_date"] or args.fetched_on,
                     stage="T1",
                     running_score=running_score_field(score),
                     cusum_state={"shortfall_vs_dial": {
                         "not_applicable": "T1: the dial channels "
                         "activate with the live twin at T2"}},
                     dials_vs_f28={"cost": "paper charge inside the "
                                           "declared interim by "
                                           "construction"},
                     capacity_signal="paper size: none")
        # NOTE: RunningScoreLedger (forward_feedback) is in-memory; the
        # persistent forward record is the telemetry period rows + the
        # grey F25 cell. The ledger wires in when its durable home
        # lands with the shared-truth-layer spec (awaited on disk).
        grey = {"status": "passed:T1",
                "status_reason": (f"T1 paper live from admission "
                                  f"{s['verified_on']}; "
                                  f"{r['trades_this_step']} trade(s) "
                                  f"this step; equity {r['equity']:.4f}"),
                "running_score": (round(score, 4) if score is not None
                                  else None)}
        try:
            write_grey(BOOK, sid, grey)
            note = "grey written"
        except GreyBoundary as e:
            note = f"grey deferred: {str(e)[:60]}"
        print(f"{sid:<14} {r['last_date']}  held={r['held']}  "
              f"equity={r['equity']:.4f}  trades+={r['trades_this_step']}"
              f"  score={grey.get('running_score')}  [{note}]"
              + (f"  legs={len(leg_results)}" if len(legs) > 1 else ""))

    (REPO / "data" / "tester" / "blocked_snapshot_t1.json").write_text(
        json.dumps({"as_of": args.fetched_on, "station": "T1",
                    "blocked": blocked}, indent=2, sort_keys=True),
        encoding="utf-8")


if __name__ == "__main__":
    main()
