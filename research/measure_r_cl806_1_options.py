r"""R-CL806-1, step 1: what XRP-USD's place in `compliance.traded_universe` does today, read on the
live stores and this tree, so each option (keep, drop, route, split, bound) can be broken on it.
Read-only; prints, writes nothing.

    py -3.14 research/measure_r_cl806_1_options.py

READS (live root, read-only): data/trials/kc4_pool.jsonl, data/loop_state/{bg_progress,bg_parked,
regime_loop_calls}.jsonl, data/trials/holdout_reservations.jsonl, data/alerts/{outbox,asks}.jsonl,
data/cache sidecars (freshness), data/forward/fills_unattributed.jsonl. And this tree's code: G1's
scope (`eligibility_registry.build_default_registry`), the eligibility record, the cost registry,
the Kraken order edge.

LIMIT, STATED: a row "mentions XRP" by its text; a store's own schema is read only where named.
"""
from __future__ import annotations

import collections
import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
D = LIVE / "data"
TODAY = date(2026, 11, 20)


def rows(p: Path):
    if not p.exists():
        return
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                yield json.loads(ln)
            except ValueError:
                continue


def mentions(p: Path, word="XRP"):
    n = tot = 0
    for r in rows(p):
        tot += 1
        n += word in json.dumps(r)
    return n, tot


def main() -> int:
    print("STORES THAT USE XRP (rows mentioning XRP / all rows)")
    for rel in ("trials/kc4_pool.jsonl", "loop_state/bg_progress.jsonl", "loop_state/bg_parked.jsonl",
                "loop_state/regime_loop_calls.jsonl", "trials/holdout_reservations.jsonl",
                "alerts/asks.jsonl", "forward/fills_unattributed.jsonl", "loop_state/bg_passes.jsonl"):
        n, t = mentions(D / rel)
        print(f"  {rel}: {n} / {t}")

    ev = collections.Counter()
    first = last = None
    for r in rows(D / "trials" / "kc4_pool.jsonl"):
        if "XRP" in json.dumps(r):
            ev[r.get("event")] += 1
            d = r.get("date")
            if d:
                first = min(first or d, d)
                last = max(last or d, d)
    print(f"  kc4_pool XRP events: {dict(ev)}; dates {first} .. {last}")
    kinds = collections.Counter()
    for r in rows(D / "trials" / "kc4_pool.jsonl"):
        if "XRP" in json.dumps(r) and r.get("event") == "REGISTERED":
            kinds[(str(r.get("trial_id", "")).split("-")[0], r.get("trial_type"),
                   "strategy" if r.get("strategy_id") else "no strategy")] += 1
    print(f"  kc4_pool XRP registrations by id prefix, type, strategy: {dict(kinds)}")
    paper = [p.name for p in (D / "paper_test").glob("*") if p.is_file() and p.suffix in (".json", ".jsonl")
             and "XRP" in p.read_text(encoding="utf-8", errors="replace")] if (D / "paper_test").is_dir() else []
    print(f"  data/paper_test files mentioning XRP: {paper}")

    al = collections.Counter()
    days = set()
    for r in rows(D / "alerts" / "outbox.jsonl"):
        if str(r.get("key", "")).startswith("stale:XRP"):
            al[(r.get("key"), r.get("kind"))] += 1
            days.add(r.get("day"))
    print("\nTHE STALE-SERIES ALARM ON XRP (data/alerts/outbox.jsonl, keys stale:XRP*)")
    for k, v in sorted(al.items()):
        print(f"  {k}: {v}")
    print(f"  days: {sorted(d for d in days if d)}")
    from adaptive_apex.data_vendors import freshness as fr
    for f in fr.scan(str(D / "cache"), as_of=TODAY.isoformat()):
        if "XRP" in f.symbol:
            print(f"  now: {f.symbol} {f.interval} last bar {f.last_bar} stale {f.stale} missing {f.missing_bars}")

    print("\nG1's SCOPE (eligibility_registry.build_default_registry, this tree)")
    from adaptive_apex.compliance import eligibility_registry as ER
    for scope in (frozenset({"BTC-USD", "XRP-USD"}), frozenset({"BTC-USD"})):
        reg = ER.build_default_registry(traded_universe=scope)
        print(f"  {sorted(scope)}: g1_ready = {reg.g1_ready()}")
    try:
        a = ER.build_default_registry().resolve(asset_id="XRP-USD", venue="kraken", as_of=TODAY)
        print(f"  XRP-USD/kraken record: {a}")
    except Exception as e:
        print(f"  XRP-USD/kraken record: {type(e).__name__}: {e}")

    print("\nTHE ORDER EDGE AND THE COST")
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    print(f"  LiveKrakenAdapter._ALLOWED_SYMBOLS = {sorted(LiveKrakenAdapter._ALLOWED_SYMBOLS)}")
    from adaptive_apex.execution import cost_registry as CR
    try:
        est = CR.build_default_registry().resolve(instrument_id="XRP-USD", venue_id="kraken", account_class="retail_spot",
                                                  side="BUY", size_usd=1000.0, as_of_timestamp=TODAY)
        print(f"  XRP-USD/kraken cost, buy 1000 USD: {est}")
    except Exception as e:
        print(f"  XRP-USD/kraken cost: {type(e).__name__}: {str(e)[:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
