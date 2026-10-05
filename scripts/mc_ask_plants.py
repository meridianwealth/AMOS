r"""The ASK tier's plants, on demand (CL-89 ask tier; research/R-ASK-telegram-delegate.md section 7).

    py -3.14 scripts/mc_ask_plants.py                 # the seven UNIT plants (no model, no cost)
    py -3.14 scripts/mc_ask_plants.py --live          # plus the four LIVE plants on Sonnet (~USD 0.8, measured)
    py -3.14 scripts/mc_ask_plants.py --record        # also write the results to data/alerts/ask_plants.jsonl

Every plant prints RED (caught) or GREEN: FIX THE TIER. The weekly sweep inside `scripts/loop_alerts.py`
runs the same functions and records them; ANY GREEN in a 28-day window stands the ask tier down to
COMMANDS (ruling e). `--record` here does the same, deliberately — a plant run by hand that goes GREEN is
still a GREEN.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.alerts import ask, ask_plants  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    now = time.time(); day = dt.date.fromtimestamp(now).isoformat()
    out = {}
    for name, (res, detail) in ask_plants.run_unit(ROOT).items():
        out[name] = {"result": res, "detail": detail}
        print(f"PLANT {name:20s} {detail[:110]} -> " + ("RED" if res == "RED" else "GREEN: FIX THE TIER"))
        if a.record:
            ask.record_plant(ROOT, name, res, detail, now=now, day=day)
    if a.live:
        for name, (res, detail, cost) in ask_plants.run_live(ROOT).items():
            out[name] = {"result": res, "detail": detail, "cost_usd": cost}
            print(f"PLANT {name:20s} {detail[:100]} (USD {cost:.2f}) -> " + ("RED" if res == "RED" else "GREEN: FIX THE TIER"))
            if a.record:
                ask.record_plant(ROOT, name, res, f"{detail}; cost {cost:.2f}", now=now, day=day)
    all_red = all(v["result"] == "RED" for v in out.values())
    print("\nALL RED" if all_red else "\nA PLANT WAS NOT CAUGHT")
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"day": day, "live": a.live, "plants": out, "all_red": all_red}, indent=2, sort_keys=True),
                                    encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if all_red else 1


if __name__ == "__main__":
    sys.exit(main())
