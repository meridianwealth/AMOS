import os, json
from typing import Dict
from adaptive_apex.runtime.paper_portfolio import FIFOPortfolio

def bootstrap_portfolio_from_fills(portfolio: FIFOPortfolio, fills_path: str) -> Dict[str, int]:
    """
    Rebuild FIFO portfolio lots from a fills jsonl file.
    Expected fill fields:
      symbol, side, would_fill, fill_price, fill_ratio, qty, ts, intent_id, event_id, decision_id
    """
    rebuilt = {"buy": 0, "sell": 0, "ignored": 0}

    if not os.path.exists(fills_path):
        return rebuilt

    with open(fills_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                rebuilt["ignored"] += 1
                continue

            if int(r.get("would_fill", 0)) != 1:
                continue

            sym = r.get("symbol")
            side = str(r.get("side", "")).lower()
            px = r.get("fill_price")
            ts = r.get("ts")
            intent_id = r.get("intent_id")
            event_id = r.get("event_id")
            decision_id = r.get("decision_id")

            qty = float(r.get("qty", 0.0) or 0.0)
            fill_ratio = float(r.get("fill_ratio", 1.0) or 1.0)
            filled_qty = qty * fill_ratio

            if not sym or px is None or filled_qty <= 0:
                continue

            if side == "buy":
                portfolio.add_buy_fill(
                    symbol=sym,
                    qty=float(filled_qty),
                    price=float(px),
                    ts=ts,
                    event_id=event_id,
                    decision_id=decision_id,
                    intent_id=intent_id,
                )
                rebuilt["buy"] += 1

            elif side == "sell":
                portfolio.close_with_sell_fill(
                    symbol=sym,
                    qty_to_sell=float(filled_qty),
                    exit_price=float(px),
                    ts_close=ts,
                    exit_event_id=event_id,
                    exit_intent_id=intent_id,
                )
                rebuilt["sell"] += 1

    return rebuilt