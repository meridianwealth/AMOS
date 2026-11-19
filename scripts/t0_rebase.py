"""Re-base one strategy's T0 parity record on one data date — the D-class
act (owner route) for a DEFECT_DATA_REVISION. Build order line 15,
WO-2026-09-13-0005 (finding F-MECH-CORRECT-Q34.C1: "6/68 parity rows not
PARITY_OK", all S-BG-7685, recorded signal 1 on 2026-09-11 recomputed 0
since 2026-09-12 at an unchanged spec hash — the input series changed
after the 11th; the recipe did not).

WHAT A RE-BASE IS: `t0_parity.run_parity` compares today's recomputed
signal for every date in the revision window against `prior[date]`, the
LAST recorded row for that date (the ledger is append-only, the dict
takes the last row). A re-base APPENDS a row for the revised date
carrying the recomputed signal, verdict PARITY_OK, and a `rebased` block
naming the recorded value, the reason and who decided — so from the next
run the flip is gone and the history of the defect stays on the ledger.
Nothing is edited or deleted. The decision that a vendor revision is
ACCEPTED as the new basis is Hussain's (fix class D lands via
owner_page_D); this script is the mechanism, the act is the run.

KNOWN LIMIT, STATED: the CORRECT monitor c34 grades every row in the
ledger's history, so the six DEFECT rows keep it RED after a re-base;
whether c34 should grade the latest row per strategy is a §46.3 repair
question raised in addendum 323, not taken here (R3).

Usage: python scripts/t0_rebase.py --strategy S-BG-7685 --date 2026-09-11
       --recomputed 0 --reason "..." --by Hussain --on 2026-09-19
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = os.path.join(REPO, "data", "tester", "t0_parity.jsonl")


def rebase(path: str, *, strategy_id: str, date: str, recomputed: int,
           reason: str, by: str, on: str) -> dict:
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
    mine = [r for r in rows if r.get("strategy_id") == strategy_id]
    if not mine:
        raise SystemExit(f"{strategy_id}: no parity rows — nothing to re-base")
    prior = [r for r in mine if r.get("data_date") == date]
    if not prior:
        raise SystemExit(f"{strategy_id}: no recorded row on {date} — a re-base "
                         "needs a recorded value to re-base FROM")
    recorded = prior[-1].get("signal")
    if recorded == recomputed:
        raise SystemExit(f"{strategy_id} {date}: recorded {recorded} already equals "
                         f"{recomputed}; nothing to re-base")
    flips = [r for r in mine if any(f.get("date") == date for f in (r.get("flips") or []))]
    if not flips:
        raise SystemExit(f"{strategy_id} {date}: no DEFECT row names this date as a flip — "
                         "a re-base without a recorded flip is a rewrite, refused")
    row = {"strategy_id": strategy_id, "data_date": date, "signal": _signal(recomputed),
           "spec_hash": prior[-1].get("spec_hash"), "verdict": "PARITY_OK", "flips": [],
           "rebased": {"from_recorded": recorded, "to": _signal(recomputed), "reason": reason,
                       "by": by, "on": on, "defect_rows_seen": len(flips),
                       "route": "owner_page_D (H38a)"}}
    from adaptive_apex.governance.locked_append import open_append
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def _signal(v):
    """A recorded signal: an int for a 0/1 rule, as before; a float for an
    averaged rule's p̄ (F102, fault CL-348), never truncated to a bit."""
    f = float(v)
    return int(f) if f.is_integer() else f


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--recomputed", type=_signal, required=True)
    ap.add_argument("--reason", required=True)
    ap.add_argument("--by", required=True)
    ap.add_argument("--on", required=True)
    ap.add_argument("--path", default=DEFAULT)
    args = ap.parse_args(argv)
    row = rebase(args.path, strategy_id=args.strategy, date=args.date,
                 recomputed=args.recomputed, reason=args.reason, by=args.by, on=args.on)
    print(json.dumps(row, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
