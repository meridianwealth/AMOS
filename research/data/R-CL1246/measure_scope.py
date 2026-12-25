"""F293 / CL-1246 step-1 measurement (session A15, 2026-12-25). Read-only over the LIVE tree's stores.
Credentials: NAMES and LENGTHS only, through secret_env.present (S11); no value is printed."""
import collections, json, sys
from pathlib import Path
LIVE = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(LIVE))
from adaptive_apex import secret_env  # noqa: E402

runs = [json.loads(l) for l in (LIVE / "data/forward/fill_capture_runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
kr = [r for r in runs if r.get("venue") == "kraken"]
by_status = collections.Counter(r.get("status") for r in kr)
days = sorted({r.get("captured_on") for r in kr})
last14 = [d for d in days][-14:]
per_day = collections.Counter(r.get("captured_on") for r in kr if r.get("captured_on") in last14)
print(f"fill_capture kraken runs: {len(kr)} over {len(days)} days ({days[0]}..{days[-1]}); status {dict(by_status)}")
print(f"  runs/day, last 14 days: min {min(per_day.values())} max {max(per_day.values())}")
print(f"  runs reading >=1 fill: {sum(1 for r in kr if (r.get('n_read') or 0) > 0)}; new fills held: {sum(r.get('n_held_new') or 0 for r in kr)}")
fee = [json.loads(l) for l in (LIVE / "data/health/venue_fee_measurements.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
tv = [r for r in fee if r.get("source") == "TradeVolume"]
print(f"venue_fee TradeVolume rows: {len(tv)} measured {sum(1 for r in tv if r.get('fee_bps') is not None)}; days {len({r.get('run_on') for r in tv})}, last {max(r.get('run_on') for r in tv)}")
pic = [json.loads(l) for l in (LIVE / "data/health/per_instrument_cost.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print(f"per_instrument_cost rows: {len(pic)}; keys {sorted(pic[-1].keys())[:12]}")
names = ("KRAKEN_API_KEY", "KRAKEN_API_SECRET", "KRAKEN_QUERY_API_KEY", "KRAKEN_QUERY_API_SECRET")
print("credential names resolvable (name: length):", secret_env.present(names, path=LIVE / ".env"))
envnames = [k for k in secret_env.from_env_file(LIVE / ".env") if "KRAKEN" in k.upper()]
print("Kraken-named keys in the live .env (names only):", envnames)
