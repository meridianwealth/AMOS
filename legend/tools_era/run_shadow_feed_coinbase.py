import argparse
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict

from adaptive_apex.connectors.factory import build_connector
from adaptive_apex.features.config import FeatureEngineConfig
from adaptive_apex.features.engine import FeatureEngine
from adaptive_apex.runtime.io import append_jsonl, daily_path
from adaptive_apex.runtime.kernel import Kernel
from adaptive_apex.runtime.paper_portfolio import FIFOPortfolio
from adaptive_apex.runtime.state_bootstrap import bootstrap_portfolio_from_fills
from adaptive_apex.state.simple_state import load_state, save_state
from adaptive_apex.strategy.base import StrategyConfig
from adaptive_apex.strategy.simple_v0 import SimpleV0Strategy
from adaptive_apex.execution.factory import build_executor


def _normalize_event_for_features(raw_event: Dict[str, Any]) -> Dict[str, Any]:
    quote = raw_event.get("quote", {}) or {}

    bid = float(quote["bid"])
    ask = float(quote["ask"])
    mid = float(quote.get("mid", (bid + ask) / 2.0))

    ts = raw_event.get("ts", time.time())
    if isinstance(ts, str):
        ts = time.time()

    return {
        "event_id": raw_event.get("event_id"),
        "symbol": raw_event["symbol"],
        "ts": ts,
        "source": raw_event.get("source", "coinbase"),
        "bid": bid,
        "ask": ask,
        "mid": mid,
        "last": float(quote.get("last", mid)),
        "raw_event": raw_event,
    }


def _build_quote(enriched_event: Dict[str, Any]) -> Dict[str, Any]:
    bid = float(enriched_event["bid"])
    ask = float(enriched_event["ask"])
    mid = float(enriched_event.get("mid", (bid + ask) / 2.0))
    return {
        "bid": bid,
        "ask": ask,
        "mid": mid,
        "last": float(enriched_event.get("last", mid)),
    }


def _build_kernel_inputs(
    enriched_event: Dict[str, Any],
    strategy: SimpleV0Strategy,
) -> Dict[str, Any]:
    return {
        "event_id": enriched_event.get("event_id"),
        "pwc_dir": 0.63,
        "pwc_time": 0.61,
        "pwc_avoid": 0.59,
        "stability": 0.66,
        "consensus": 0.45,
        "overfit_risk": 0.10,
        "entropy": float(enriched_event.get("entropy", 0.0) or 0.0),
        "spread_bps": float(enriched_event.get("spread_bps", 0.0) or 0.0),
        "eqs": float(enriched_event.get("eqs", 0.0) or 0.0),
        "edgescore_min": 0.50,
        "labels": strategy.shadow_labels(),
    }


def main() -> None:
    print("[shadow-feed] start")

    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", type=str, default="coinbase")
    ap.add_argument("--products", nargs="+", default=["BTC-USD", "ETH-USD", "SOL-USD"])
    ap.add_argument("--poll", type=int, default=2)
    ap.add_argument("--entropy_refresh", type=int, default=60)
    ap.add_argument("--bars_to_expiry", type=int, default=12)
    ap.add_argument("--hold_seconds", type=int, default=20)
    ap.add_argument("--exit_mode", type=str, default="fast", choices=["fast", "none"])
    ap.add_argument(
        "--force_trade",
        action="store_true",
        help="FOR TESTING ONLY: treat NO_TRADE as TRADE for entry.",
    )
    args = ap.parse_args()

    provider = args.provider
    products = args.products
    poll_seconds = args.poll

    connector = build_connector(provider)
    executor = build_executor("coinbase")
    feature_cfg = FeatureEngineConfig(
        entropy_refresh_seconds=args.entropy_refresh,
    )
    feature_engine = FeatureEngine(feature_cfg)

    kernel = Kernel()
    strategy = SimpleV0Strategy()
    strategy_cfg = StrategyConfig(
        qty=0.01,
        notional=1000.0,
        entry_offset_bps=3.5,
        exit_mode=args.exit_mode,
        hold_seconds=args.hold_seconds,
        bars_to_expiry=args.bars_to_expiry,
    )

    paper_orders_path = daily_path("paper_orders", "data")
    paper_fills_path = daily_path("paper_fills", "data")
    paper_trades_path = daily_path("paper_trades", "data")
    events_file = daily_path("market_events", "data")

    portfolio = FIFOPortfolio()

    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fills_path = os.path.join("data", f"paper_fills_{day}.jsonl")
    rebuilt = bootstrap_portfolio_from_fills(portfolio, fills_path)
    print(f"[bootstrap] rebuilt portfolio from fills: {rebuilt}")
    for symbol in products:
        print(f"[bootstrap] pos {symbol} = {portfolio.position_qty(symbol):.6f}")

    state = load_state()
    open_ts_by_symbol: Dict[str, float] = state.get("open_ts_by_symbol", {})

    now_s = time.time()
    for symbol in products:
        pos_qty = portfolio.position_qty(symbol)
        if pos_qty > 1e-12 and symbol not in open_ts_by_symbol:
            open_ts_by_symbol[symbol] = now_s
            print(f"[bootstrap] seeded missing open timer for {symbol} at {open_ts_by_symbol[symbol]:.3f}")
        elif pos_qty <= 1e-12 and symbol in open_ts_by_symbol:
            open_ts_by_symbol.pop(symbol, None)
            print(f"[bootstrap] cleared stale open timer for flat symbol {symbol}")

    state["open_ts_by_symbol"] = open_ts_by_symbol
    save_state(state)

    print(f"[shadow-feed] provider     -> {provider}")
    print(f"[shadow-feed] paper_orders -> {paper_orders_path}")
    print(f"[shadow-feed] paper_fills  -> {paper_fills_path}")
    print(f"[shadow-feed] paper_trades -> {paper_trades_path}")
    print(f"[shadow-feed] market events-> {events_file}")
    print(f"[shadow-feed] polling      -> {products}")
    print(f"[shadow-feed] interval     -> {poll_seconds}s (Ctrl+C to stop)\n")

    while True:
        for product_id in products:
            try:
                raw_event = connector.get_market_event(product_id)
                normalized_event = _normalize_event_for_features(raw_event)
                enriched_event = feature_engine.enrich(normalized_event)
                quote = _build_quote(enriched_event)
                ts = enriched_event.get("ts", time.time())
                event_id = enriched_event.get("event_id")

                append_jsonl(events_file, enriched_event)

                kernel_inputs = _build_kernel_inputs(enriched_event, strategy)
                decision = kernel.decide(kernel_inputs)

                if args.force_trade and decision.get("action") != "TRADE":
                    decision = dict(decision)
                    decision["action"] = "TRADE"
                    decision["reasons"] = (decision.get("reasons") or []) + ["FORCE_TRADE_TEST_MODE"]

                entry_intents = strategy.generate_entry_intents(
                    symbol=product_id,
                    ts=ts,
                    event_id=event_id,
                    quote=quote,
                    decision=decision,
                    cfg=strategy_cfg,
                )

                for intent in entry_intents:
                    append_jsonl(paper_orders_path, intent.__dict__)
                    fill = executor.execute_intent(intent, quote)
                    append_jsonl(paper_fills_path, fill)

                    if int(fill.get("would_fill", 0)) == 1 and fill.get("fill_price") is not None:
                        filled_qty = float(intent.qty) * float(fill.get("fill_ratio", 1.0) or 1.0)
                        portfolio.add_buy_fill(
                            symbol=product_id,
                            qty=filled_qty,
                            price=float(fill["fill_price"]),
                            ts=ts,
                            event_id=event_id,
                            decision_id=decision.get("decision_id"),
                            intent_id=intent.intent_id,
                        )
                        if product_id not in open_ts_by_symbol:
                            open_ts_by_symbol[product_id] = time.time()

                exit_intents = strategy.generate_exit_intents(
                    symbol=product_id,
                    ts=ts,
                    event_id=event_id,
                    quote=quote,
                    portfolio=portfolio,
                    open_ts_by_symbol=open_ts_by_symbol,
                    now_s=time.time(),
                    cfg=strategy_cfg,
                )

                for sell_intent in exit_intents:
                    append_jsonl(paper_orders_path, sell_intent.__dict__)
                    sell_fill = executor.execute_intent(sell_intent, quote)
                    append_jsonl(paper_fills_path, sell_fill)

                    if int(sell_fill.get("would_fill", 0)) == 1 and sell_fill.get("fill_price") is not None:
                        exit_px = float(sell_fill["fill_price"])
                        exit_qty = float(sell_intent.qty) * float(sell_fill.get("fill_ratio", 1.0) or 1.0)

                        realized_slices = portfolio.close_with_sell_fill(
                            symbol=product_id,
                            qty_to_sell=exit_qty,
                            exit_price=exit_px,
                            ts_close=ts,
                            exit_event_id=event_id,
                            exit_intent_id=sell_intent.intent_id,
                        )
                        for rs in realized_slices:
                            append_jsonl(paper_trades_path, rs.__dict__)

                        if portfolio.position_qty(product_id) <= 1e-12:
                            open_ts_by_symbol.pop(product_id, None)

                last = quote.get("last")
                spread_bps = enriched_event.get("spread_bps")
                eqs = float(enriched_event.get("eqs", 0.0) or 0.0)
                entropy = float(enriched_event.get("entropy", 0.0) or 0.0)
                pos = portfolio.position_qty(product_id)

                last_str = f"{last:.2f}" if isinstance(last, (int, float)) else str(last)
                sp_str = f"{spread_bps:.2f}" if isinstance(spread_bps, (int, float)) else "None"

                print(
                    f"{ts} {product_id} last={last_str} spread_bps={sp_str} "
                    f"eqs={eqs:.2f} ent={entropy:.3f} pos={pos:.4f} -> "
                    f"{decision.get('action')} {decision.get('reasons')}"
                )

            except Exception as e:
                print(f"[shadow-feed] {product_id} ERROR: {e}")

        state["open_ts_by_symbol"] = open_ts_by_symbol
        save_state(state)
        time.sleep(poll_seconds)


if __name__ == "__main__":
    main()