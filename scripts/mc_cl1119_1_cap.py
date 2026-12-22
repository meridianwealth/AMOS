"""R-CL1119-1's gate (F268 / CL-1119, session A3), pre-registered in
research/R-CL1119-1-kraken-cap.md section 7 (the dated re-registration naming this gate,
committed before it). Kraken's defensive cap `MAX_QUANTITY_BTC = 0.001` is read through
the REAL adapter's `submit_order` up to its cap, with no connection and no network.

H1  the ruled GBP 25 pilot passes the cap at the year's lowest cached close (43,020)
H2  the GBP 10 weekly probe passes the cap at that close
H3  the GBP 25 pilot is refused at 24,000 (the trigger the recommendation names)

Each plant shifts ONE input so exactly its own hypothesis must read RED:
P-H1 a GBP 50 pilot (0.00116 BTC at 43,020); P-H2 a GBP 50 probe; P-H3 a price of 26,000.
The check is arithmetic on a fixed constant: there is no draw, so the seeds are recorded
for form only and every seed gives the same verdict.
Usage: py -3.14 scripts/mc_cl1119_1_cap.py [--seed N] [--out PATH]. No clock (S8)."""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

R24 = {"plants": ["P-H1 pilot GBP 50", "P-H2 probe GBP 50", "P-H3 price 26,000"],
       "twin": "the ruled inputs: pilot GBP 25, probe GBP 10, year's low 43,020, trigger 24,000",
       "red": ["P-H1 reds H1", "P-H2 reds H2", "P-H3 reds H3"],
       "green": ["H1, H2 and H3 all hold on the ruled inputs"],
       "same_path": "LiveKrakenAdapter.submit_order up to its defensive cap, no connection",
       "seeds": {"fixed": [1119, 21119], "fresh": "passed as --seed; no draw, so it cannot move"}}

PILOT_GBP, PROBE_GBP, YEAR_LOW, TRIGGER = 25.0, 10.0, 43020.0, 24000.0
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1119_1_cap.json")


def _refused(qty: float) -> bool:
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    a = object.__new__(LiveKrakenAdapter)
    try:
        a.submit_order({"symbol": "BTC-USD", "side": "BUY", "quantity": qty,
                        "order_type": "MKT", "validate": True})
    except ValueError as exc:
        return "defensive cap" in str(exc)
    except Exception:                        # past the cap (no connection): admitted
        return False
    return False


def verdict(pilot=PILOT_GBP, probe=PROBE_GBP, low=YEAR_LOW, trigger=TRIGGER) -> dict:
    return {"H1": not _refused(pilot / low), "H2": not _refused(probe / low),
            "H3": _refused(pilot / trigger)}


def run() -> dict:
    healthy = verdict()
    plants = {"P-H1": verdict(pilot=50.0), "P-H2": verdict(probe=50.0),
              "P-H3": verdict(trigger=26000.0)}
    reds = {"P-H1": not plants["P-H1"]["H1"], "P-H2": not plants["P-H2"]["H2"],
            "P-H3": not plants["P-H3"]["H3"]}
    green = all(healthy.values()) and all(reds.values())
    return {"gate": "mc_cl1119_1_cap", "healthy": healthy, "plants": plants,
            "plant_reds_its_hypothesis": reds, "verdict": "GREEN" if green else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    rec = run()
    rec["seed"] = a.seed
    text = json.dumps(rec, indent=2, sort_keys=True) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
