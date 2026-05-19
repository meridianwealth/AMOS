import os
import json
import argparse
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_str_utc(day: Optional[str] = None) -> str:
    if day:
        return day
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        return []
    out: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if x is None:
            return default
        return float(x)
    except Exception:
        return default


def latest_quote_by_symbol(events: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    events file rows contain bid/ask/mid etc.
    We'll keep the most recent per symbol by comparing ts strings.
    """
    out: Dict[str, Dict[str, Any]] = {}
    for e in events:
        sym = str(e.get("symbol") or "UNKNOWN")
        ts = str(e.get("ts") or "")
        if not ts:
            continue
        prev = out.get(sym)
        if prev is None or ts > str(prev.get("ts", "")):
            out[sym] = e
    return out


def reconstruct_open_lots_from_fills(fills: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Reconstruct lots from paper fills:
    - treat filled buys as opening lots
    - treat filled sells as reducing lots FIFO

    We only support long-only (as your system is configured).
    """
    # FIFO lots per symbol: each lot is {"ts":..., "qty":..., "price":...}
    lots: Dict[str, List[Dict[str, Any]]] = {}

    # Sort fills by timestamp to maintain FIFO correctness
    fills_sorted = sorted(fills, key=lambda r: str(r.get("ts", "")))

    for f in fills_sorted:
        side = str(f.get("side") or "").lower()
        sym = str(f.get("symbol") or "UNKNOWN")
        would_fill = int(f.get("would_fill", 0) or 0)
        fill_price = f.get("fill_price")

        if would_fill != 1 or fill_price is None:
            continue  # ignore non-fills

        qty = safe_float(f.get("qty"), default=0.0)
        # Some fills store only fill_ratio; qty might not be present.
        # If qty isn't present, fall back to intent qty if provided.
        if qty <= 0:
            qty = safe_float(f.get("qty_filled"), default=0.0)

        fill_ratio = safe_float(f.get("fill_ratio"), default=1.0)
        qty_filled = qty * fill_ratio if qty > 0 else 0.0

        # If still zero, try to infer from payloads (worst-case)
        if qty_filled <= 0:
            # If your fill dict doesn't carry qty, we can't reconstruct that trade slice.
            # Leave it out rather than guessing.
            continue

        px = safe_float(fill_price, default=0.0)
        if px <= 0:
            continue

        if sym not in lots:
            lots[sym] = []

        if side == "buy":
            lots[sym].append({"ts": f.get("ts"), "qty": qty_filled, "price": px, "intent_id": f.get("intent_id")})
        elif side == "sell":
            # reduce FIFO lots
            remaining = qty_filled
            fifo = lots[sym]
            new_fifo: List[Dict[str, Any]] = []
            for lot in fifo:
                if remaining <= 0:
                    new_fifo.append(lot)
                    continue
                lot_qty = safe_float(lot["qty"], 0.0)
                if lot_qty <= remaining + 1e-12:
                    # fully consumed
                    remaining -= lot_qty
                else:
                    # partially consumed
                    lot["qty"] = lot_qty - remaining
                    remaining = 0.0
                    new_fifo.append(lot)
            lots[sym] = new_fifo

    # Remove empty symbols
    lots = {s: l for s, l in lots.items() if sum(safe_float(x["qty"], 0.0) for x in l) > 1e-12}
    return lots


def summarize_positions(open_lots: Dict[str, List[Dict[str, Any]]], quotes: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    out_by_symbol: Dict[str, Any] = {}

    total_unrealized = 0.0
    total_qty = 0.0

    for sym, lots in open_lots.items():
        qty_sum = sum(safe_float(l["qty"], 0.0) for l in lots)
        if qty_sum <= 1e-12:
            continue

        cost = sum(safe_float(l["qty"], 0.0) * safe_float(l["price"], 0.0) for l in lots)
        avg_entry = cost / qty_sum if qty_sum else None

        q = quotes.get(sym, {})
        bid = safe_float(q.get("bid"), default=0.0)
        ask = safe_float(q.get("ask"), default=0.0)
        mid = safe_float(q.get("mid"), default=0.0)

        # Unrealized PnL marked to bid (conservative for longs)
        mark = bid if bid > 0 else (mid if mid > 0 else ask)
        unreal = 0.0
        if mark and avg_entry:
            unreal = (mark - avg_entry) * qty_sum

        total_unrealized += unreal
        total_qty += qty_sum

        out_by_symbol[sym] = {
            "qty_open": qty_sum,
            "avg_entry_price": avg_entry,
            "mark_price": mark,
            "bid": bid if bid > 0 else None,
            "ask": ask if ask > 0 else None,
            "mid": mid if mid > 0 else None,
            "unrealized_pnl": unreal,
            "lots": lots,
            "last_quote_ts": q.get("ts"),
        }

    return {
        "total_unrealized_pnl": total_unrealized,
        "total_qty_open": total_qty,
        "by_symbol": out_by_symbol,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=str, default=None, help="YYYY-MM-DD (UTC). Default: today UTC")
    ap.add_argument("--data_dir", type=str, default="data")
    ap.add_argument("--artifacts_dir", type=str, default="artifacts")
    args = ap.parse_args()

    day = day_str_utc(args.day)

    fills_path = os.path.join(args.data_dir, f"paper_fills_{day}.jsonl")
    events_path = os.path.join(args.data_dir, f"market_events_{day}.jsonl")

    fills = read_jsonl(fills_path)
    events = read_jsonl(events_path)

    quotes = latest_quote_by_symbol(events)
    open_lots = reconstruct_open_lots_from_fills(fills)
    summary = summarize_positions(open_lots, quotes)

    out = {
        "ts": utc_now_iso(),
        "day_utc": day,
        "inputs": {
            "paper_fills_path": fills_path,
            "market_events_path": events_path,
            "fills_read": len(fills),
            "events_read": len(events),
            "symbols_with_open_lots": len(open_lots),
        },
        "positions": summary,
    }

    os.makedirs(args.artifacts_dir, exist_ok=True)
    out_path = os.path.join(args.artifacts_dir, f"positions_report_{day}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Wrote {out_path}")
    print(
        f"Open symbols: {len(open_lots)} | "
        f"Total unrealized PnL: {summary['total_unrealized_pnl']:.6f}"
    )


if __name__ == "__main__":
    main()