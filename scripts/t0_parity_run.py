"""Run T0 shadow parity over every admitted tester strategy — the daily
incubation pass (build order P2; R-CL-19: no capital, no learning
weight).

Cadence note (operational, traced): run once per data day — manually,
by scheduler, or appended to the creation daemon's sweep cycle. Re-runs
on the same data are harmless: a bar already recorded is not
re-appended, and the streak counts PARITY_OK days once each.

Params provenance at first freeze: the family convention candidate the
daemon spawned with (rs.GRIDS[family][1]); buy-and-hold has none. The
freeze is what the strategy IS from then on — a later convention edit
becomes a refusal here, not a silent re-parameterisation.

Usage:
    python scripts/t0_parity_run.py --fetched-on 2026-08-30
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
from adaptive_apex.testing.t0_parity import (                 # noqa: E402
    SERIES_SPEC, ParityDefect, run_parity)

REG = REPO / "data" / "tester" / "registry.jsonl"
PARITY = REPO / "data" / "tester" / "t0_parity.jsonl"
FROZEN = REPO / "data" / "tester" / "t0_frozen.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"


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
        spec = SERIES_SPEC.get(inst, {"symbol": inst})
        series = get_daily(dict(spec, source="eodhd"),
                           fetched_on=args.fetched_on)
        try:
            r = run_parity(PARITY, FROZEN, strategy_id=sid,
                           family=family, instrument=inst,
                           params=params, spec_hash=s["spec_hash"],
                           series=series, lessons_path=LESSONS)
            print(f"{sid:<14} {r['data_date']}  signal={r['signal']}  "
                  f"{r['verdict']}  streak={r['parity_streak']}")
        except ParityDefect as exc:
            print(f"{sid:<14} DEFECT: {str(exc)[:120]}")


if __name__ == "__main__":
    main()
