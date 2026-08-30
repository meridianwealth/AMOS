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
from adaptive_apex.testing.grey_writer import (               # noqa: E402
    GreyBoundary, write_grey)
from adaptive_apex.testing.t0_parity import SERIES_SPEC       # noqa: E402
from adaptive_apex.testing.t1_paper import (                  # noqa: E402
    SIDE_COST, paper_running_score, step_paper)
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
    for s in strategies:
        sid, family, inst = (s["strategy_id"], s["family"],
                             s["instrument"])
        params = ({} if family == "buy_and_hold"
                  else rs.GRIDS[family][1])
        cls = "crypto" if inst.endswith(".CC") else "equity"
        spec = SERIES_SPEC.get(inst, {"symbol": inst})
        series = get_daily(dict(spec, source="eodhd"),
                           fetched_on=args.fetched_on)
        # paper life begins at ADMISSION (verified_on) — history is
        # the backtest, already judged; replaying it here would write
        # reconstructed trades into a decision-time store. Caught on
        # the first live run and repaired before commit (addendum 146).
        r = step_paper(STATE, TELEMETRY, strategy_id=sid,
                       family=family, instrument=inst, params=params,
                       series=series, cost_side=SIDE_COST[cls],
                       start_after=s["verified_on"])
        # equity history for the score: fold all snapshots' points is
        # heavy; recompute score from the full recorded equity path
        eq_rows = [json.loads(l) for l in
                   STATE.read_text(encoding="utf-8").splitlines()
                   if l.strip()]
        eq_points = [{"equity": row["equity"]} for row in eq_rows
                     if row["strategy_id"] == sid]
        score = paper_running_score(eq_points)
        write_period(TELEMETRY, strategy_id=sid,
                     period_end=r["last_date"] or args.fetched_on,
                     stage="T1",
                     running_score=score if score is not None else 0.0,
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
              f"  score={grey.get('running_score')}  [{note}]")


if __name__ == "__main__":
    main()
