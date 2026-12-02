"""R-CL816-1 gate (F70 / CL-816 (ii)): would buying a second feed cure the parked vendor-defect series?

The pre-registration is `research/R-F70-CL784-CL816-data-gap-rows.md` section 4 (Step 4a), committed
before this script. It is a deterministic replay of the stores, not a Monte Carlo: no randomness, so
no seed (R24 says so).

    py -3.14 scripts/mc_rcl816_1_alternate_coverage.py [--root TREE] [--plant none|noalt|degen|flip]

It reads, read-only: the PARKED CLEAN_SERIES rows of `data/loop_state/bg_parked.jsonl` (through
`data_gaps.current`), `data/cache/kraken_reference_prices.json` `prices`, and the file names under
`data/cache/binance_ohlcv/`. Each distinct series gets one class: FREE_ALTERNATE, UNIVERSE_DEFECT,
DATED_RECORD or PURCHASE_ONLY. The verdict is NO-PURCHASE when PURCHASE_ONLY is at most SHARE of the
distinct series, else COST-A-FEED. Exit 0 when the run's own invariants hold (see `check`).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import data_gaps as g                 # noqa: E402

R24 = {
    "red": ["--plant noalt: a crypto series with no source must read PURCHASE_ONLY",
            "--plant degen: USDUSD.FOREX and TWD.US must read UNIVERSE_DEFECT",
            "--plant flip: thirty PURCHASE_ONLY series must flip the verdict to COST-A-FEED"],
    "green": ["--plant none: the store as read; the verdict is reported whichever way it goes"],
    "same_path": "classify() over data_gaps.current(bg_parked.jsonl), the Kraken snapshot and the binance_ohlcv names",
    "seeds": {"fixed": "none: a deterministic replay of the stores", "fresh": "not applicable"},
}

LIVE = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
#: Pre-registered (section 4): chosen a priori, not measured.
SHARE = 0.10
ISO = {"AUD", "BRL", "CAD", "CHF", "CNY", "EUR", "GBP", "HKD", "INR", "JPY", "KRW", "MXN", "MYR",
       "NOK", "NZD", "SEK", "SGD", "THB", "TWD", "USD", "ZAR"}
FREE, DEFECT, DATED, BUY = "FREE_ALTERNATE", "UNIVERSE_DEFECT", "DATED_RECORD", "PURCHASE_ONLY"


def read_parks(root: Path) -> dict:
    """symbol -> set of parked CLEAN_SERIES checks."""
    out: dict = {}
    for r in g.current(str(root / "data" / "loop_state" / "bg_parked.jsonl")).values():
        if r.get("state") == g.PARKED and r.get("kind") == g.CLEAN_SERIES:
            out.setdefault(r["instrument"], set()).add(r.get("check"))
    return out


def read_sources(root: Path):
    ref = json.loads((root / "data" / "cache" / "kraken_reference_prices.json").read_text(encoding="utf-8"))
    kraken = {str(k).split("-")[0].split("/")[0].upper() for k in (ref.get("prices") or {})}
    bdir = root / "data" / "cache" / "binance_ohlcv"
    binance = [n.upper() for n in os.listdir(bdir)] if bdir.is_dir() else []
    return kraken, binance


def classify(sym: str, checks, kraken, binance) -> str:
    if sym.endswith("-USD.CC"):
        base = sym[: -len("-USD.CC")].upper()
        on_b = any(n.startswith(base + "USDT") or n.startswith(base + "_") or n.startswith(base + "-")
                   for n in binance)
        return FREE if (base in kraken or on_b) else BUY
    if sym.endswith(".US") and sym[:-3].upper() in ISO:
        return DEFECT
    if sym.endswith(".FOREX"):
        pair = sym[: -len(".FOREX")].upper()
        if len(pair) == 6 and pair[:3] == pair[3:]:
            return DEFECT
    if checks and set(checks) == {"splice_seam"}:
        return DATED
    return BUY


def run(root: Path, plant: str = "none") -> dict:
    parks = read_parks(root)
    kraken, binance = read_sources(root)
    if plant == "noalt":
        parks["ZZPLANTNOALT-USD.CC"] = {"stale_age_days"}
    elif plant == "degen":
        parks["USDUSD.FOREX"] = {"frozen_feed"}
        parks["TWD.US"] = {"stale_age_days"}
    elif plant == "flip":
        for i in range(30):
            parks[f"ZZPLANT{i:02d}.US"] = {"stale_age_days"}
    cls = {s: classify(s, c, kraken, binance) for s, c in sorted(parks.items())}
    counts = {k: sum(1 for v in cls.values() if v == k) for k in (FREE, DEFECT, DATED, BUY)}
    total = len(cls)
    share = counts[BUY] / total if total else 0.0
    return {"plant": plant, "total": total, "counts": counts, "share_purchase_only": round(share, 4),
            "verdict": "NO-PURCHASE" if share <= SHARE else "COST-A-FEED",
            "purchase_only": sorted(s for s, v in cls.items() if v == BUY), "classes": cls}


def check(rep: dict) -> list:
    """The plant's own invariant; an empty list is a pass."""
    p, cls = rep["plant"], rep["classes"]
    if p == "noalt" and cls.get("ZZPLANTNOALT-USD.CC") != BUY:
        return ["P-NOALT: the sourceless crypto series did not read PURCHASE_ONLY"]
    if p == "degen" and not (cls.get("USDUSD.FOREX") == DEFECT and cls.get("TWD.US") == DEFECT):
        return ["P-DEGEN: a degenerate symbol did not read UNIVERSE_DEFECT"]
    if p == "flip" and rep["verdict"] != "COST-A-FEED":
        return ["P-FLIP: thirty PURCHASE_ONLY series did not flip the verdict"]
    return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LIVE))
    ap.add_argument("--plant", default="none", choices=("none", "noalt", "degen", "flip"))
    a = ap.parse_args(argv)
    rep = run(Path(a.root), a.plant)
    bad = check(rep)
    print(f"plant={rep['plant']} total={rep['total']} counts={rep['counts']} "
          f"share={rep['share_purchase_only']} verdict={rep['verdict']}")
    print("purchase_only:", ", ".join(rep["purchase_only"]) or "none")
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
