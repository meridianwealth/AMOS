from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from typing import Dict, Any, List


def utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def read_jsonl(path: str, max_rows: int = 0) -> List[Dict[str, Any]]:
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
            if max_rows and len(rows) >= max_rows:
                break
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", default="data")
    ap.add_argument("--day", default=utc_day())
    args = ap.parse_args()

    trades_path = os.path.join(args.data_dir, f"paper_trades_{args.day}.jsonl")
    out_path = os.path.join(args.data_dir, f"paper_pnl_{args.day}.json")

    trades = read_jsonl(trades_path)

    # aggregate
    total_pnl = 0.0
    by_symbol: Dict[str, Dict[str, Any]] = {}

    for t in trades:
        sym = t.get("symbol", "UNKNOWN")
        pnl = float(t.get("pnl_quote", 0.0) or 0.0)
        qty = float(t.get("qty", 0.0) or 0.0)

        total_pnl += pnl
        if sym not in by_symbol:
            by_symbol[sym] = {"realized_pnl_quote": 0.0, "n_slices": 0, "qty_closed": 0.0}
        by_symbol[sym]["realized_pnl_quote"] += pnl
        by_symbol[sym]["n_slices"] += 1
        by_symbol[sym]["qty_closed"] += qty

    report = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "day": args.day,
        "paths": {"paper_trades": trades_path, "paper_pnl": out_path},
        "summary": {
            "n_realized_slices": len(trades),
            "total_realized_pnl_quote": total_pnl,
        },
        "by_symbol": by_symbol,
        "note": "This report is realized PnL only. Unrealized PnL requires marking open lots to current mid/bid/ask.",
    }

    os.makedirs(args.data_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Wrote {out_path}")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()