import os
import json
import argparse
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import statistics


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


def day_str_utc(day: Optional[str] = None) -> str:
    if day:
        return day
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def detect_pnl_currency(trades: List[Dict[str, Any]]) -> str:
    """
    Heuristic:
    - If realized_pnl_gbp exists -> GBP
    - If symbol ends with -USD and net/gross/pnl_quote exists -> USD
    - Else if quote-based pnl exists -> QUOTE
    - Else UNKNOWN
    """
    for t in trades[:200]:
        if t.get("realized_pnl_gbp") is not None:
            return "GBP"

    for t in trades[:200]:
        sym = str(t.get("symbol") or "")
        if (
            t.get("net_pnl_quote") is not None
            or t.get("gross_pnl_quote") is not None
            or t.get("pnl_quote") is not None
        ):
            if sym.upper().endswith("-USD"):
                return "USD"
            return "QUOTE"

    return "UNKNOWN"


def summarize_trades(trades: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(trades)
    if n == 0:
        return {
            "count": 0,
            "pnl_currency": "UNKNOWN",
            "total_gross_pnl": 0.0,
            "total_net_pnl": 0.0,
            "gross_wins": 0.0,
            "gross_losses_abs": 0.0,
            "net_wins": 0.0,
            "net_losses_abs": 0.0,
            "win_rate": None,
            "avg_gross_pnl": None,
            "avg_net_pnl": None,
            "median_gross_pnl": None,
            "median_net_pnl": None,
            "best_net_pnl": None,
            "worst_net_pnl": None,
            "profit_factor": None,
            "by_symbol": {},
        }

    pnl_currency = detect_pnl_currency(trades)

    def trade_net_pnl(t: Dict[str, Any]) -> float:
        for k in ("net_pnl_quote", "pnl_quote", "realized_pnl", "pnl", "realized_pnl_gbp"):
            if t.get(k) is not None:
                return safe_float(t.get(k), 0.0)
        return 0.0

    def trade_gross_pnl(t: Dict[str, Any]) -> float:
        for k in ("gross_pnl_quote",):
            if t.get(k) is not None:
                return safe_float(t.get(k), 0.0)
        # fallback for older records with no explicit gross field
        return trade_net_pnl(t)

    total_gross_pnl = 0.0
    total_net_pnl = 0.0

    gross_wins = 0.0
    gross_losses_abs = 0.0
    net_wins = 0.0
    net_losses_abs = 0.0
    net_win_count = 0

    gross_pnls: List[float] = []
    net_pnls: List[float] = []

    best = None
    worst = None

    by_symbol: Dict[str, Dict[str, Any]] = {}

    for t in trades:
        sym = str(t.get("symbol") or t.get("asset") or "UNKNOWN")
        gross_pnl = trade_gross_pnl(t)
        net_pnl = trade_net_pnl(t)

        gross_pnls.append(gross_pnl)
        net_pnls.append(net_pnl)

        total_gross_pnl += gross_pnl
        total_net_pnl += net_pnl

        if gross_pnl > 0:
            gross_wins += gross_pnl
        elif gross_pnl < 0:
            gross_losses_abs += abs(gross_pnl)

        if net_pnl > 0:
            net_win_count += 1
            net_wins += net_pnl
        elif net_pnl < 0:
            net_losses_abs += abs(net_pnl)

        if best is None or net_pnl > trade_net_pnl(best):
            best = t
        if worst is None or net_pnl < trade_net_pnl(worst):
            worst = t

        if sym not in by_symbol:
            by_symbol[sym] = {
                "count": 0,
                "total_gross_pnl": 0.0,
                "total_net_pnl": 0.0,
                "gross_wins": 0.0,
                "gross_losses_abs": 0.0,
                "net_wins": 0.0,
                "net_losses_abs": 0.0,
                "net_win_count": 0,
            }

        s = by_symbol[sym]
        s["count"] += 1
        s["total_gross_pnl"] += gross_pnl
        s["total_net_pnl"] += net_pnl

        if gross_pnl > 0:
            s["gross_wins"] += gross_pnl
        elif gross_pnl < 0:
            s["gross_losses_abs"] += abs(gross_pnl)

        if net_pnl > 0:
            s["net_win_count"] += 1
            s["net_wins"] += net_pnl
        elif net_pnl < 0:
            s["net_losses_abs"] += abs(net_pnl)

    for sym, s in by_symbol.items():
        s["avg_gross_pnl"] = s["total_gross_pnl"] / max(1, s["count"])
        s["avg_net_pnl"] = s["total_net_pnl"] / max(1, s["count"])
        s["win_rate"] = s["net_win_count"] / max(1, s["count"])
        s["profit_factor"] = (s["net_wins"] / s["net_losses_abs"]) if s["net_losses_abs"] > 0 else None

    avg_gross_pnl = total_gross_pnl / max(1, n)
    avg_net_pnl = total_net_pnl / max(1, n)
    median_gross_pnl = statistics.median(gross_pnls) if gross_pnls else None
    median_net_pnl = statistics.median(net_pnls) if net_pnls else None
    best_net_pnl = max(net_pnls) if net_pnls else None
    worst_net_pnl = min(net_pnls) if net_pnls else None
    profit_factor = (net_wins / net_losses_abs) if net_losses_abs > 0 else None

    return {
        "count": n,
        "pnl_currency": pnl_currency,
        "total_gross_pnl": total_gross_pnl,
        "total_net_pnl": total_net_pnl,
        "gross_wins": gross_wins,
        "gross_losses_abs": gross_losses_abs,
        "net_wins": net_wins,
        "net_losses_abs": net_losses_abs,
        "win_rate": net_win_count / max(1, n),
        "avg_gross_pnl": avg_gross_pnl,
        "avg_net_pnl": avg_net_pnl,
        "median_gross_pnl": median_gross_pnl,
        "median_net_pnl": median_net_pnl,
        "best_net_pnl": best_net_pnl,
        "worst_net_pnl": worst_net_pnl,
        "profit_factor": profit_factor,
        "best_trade": best,
        "worst_trade": worst,
        "by_symbol": by_symbol,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", type=str, default=None, help="YYYY-MM-DD (UTC). Default: today UTC")
    ap.add_argument("--data_dir", type=str, default="data")
    ap.add_argument("--artifacts_dir", type=str, default="artifacts")
    args = ap.parse_args()

    day = day_str_utc(args.day)

    trades_path = os.path.join(args.data_dir, f"paper_trades_{day}.jsonl")
    trades = read_jsonl(trades_path)

    summary = summarize_trades(trades)

    out = {
        "ts": utc_now_iso(),
        "day_utc": day,
        "inputs": {"paper_trades_path": trades_path, "trades_found": len(trades)},
        "summary": summary,
    }

    os.makedirs(args.artifacts_dir, exist_ok=True)
    out_path = os.path.join(args.artifacts_dir, f"pnl_report_{day}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    cur = summary.get("pnl_currency") or "UNKNOWN"
    pf = summary.get("profit_factor")
    pf_str = f"{pf:.3f}" if isinstance(pf, (int, float)) else "None"

    gross_wins = float(summary.get("gross_wins", 0.0) or 0.0)
    gross_losses = float(summary.get("gross_losses_abs", 0.0) or 0.0)
    net_wins = float(summary.get("net_wins", 0.0) or 0.0)
    net_losses = float(summary.get("net_losses_abs", 0.0) or 0.0)

    print(f"Wrote {out_path}")
    print(
        f"Trades: {summary['count']} | "
        f"Gross PnL ({cur}): {summary['total_gross_pnl']:.6f} | "
        f"Net PnL ({cur}): {summary['total_net_pnl']:.6f} | "
        f"Gross Wins: {gross_wins:.6f} | Gross Losses: {gross_losses:.6f} | "
        f"Net Wins: {net_wins:.6f} | Net Losses: {net_losses:.6f} | "
        f"Net Win rate: {summary['win_rate']:.4f} | "
        f"Avg Net: {summary['avg_net_pnl']:.6f} | "
        f"Median Net: {summary['median_net_pnl']:.6f} | "
        f"Net Profit factor: {pf_str}"
    )


if __name__ == "__main__":
    main()