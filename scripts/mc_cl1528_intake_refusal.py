"""R-CL1528 step 4 gate (F360 / CL-1528, session A13, 2026-12-23): replay O3's creation-intake refusal of a name
its route's venue does not list, over the live hunt stores. Pre-registered in
research/R-CL1528-delisted-names-hunt-four-steps.md section 4 (b90fd45a), committed alone before its results.

    py -3.14 scripts/mc_cl1528_intake_refusal.py [--seed N] [--live-root DIR] [--out PATH]

Read-only. The candidate rule lives here only; it is not the build.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "red": ["P1: ACX-USD.CC (Kraken July 2026 notice) REFUSED"],
    "green": ["P2: EOS-USD.CC reads MIGRATED to A, not refused", "T1: BTC-USD.CC admitted",
              "T2: a .US or .FOREX cell is never refused by this rule"],
    "same_path": "data/cache/kraken_asset_pairs.json (the listing adaptive_apex/prospecting/departures.py reads); "
                 "data/loop_state/bg_progress.jsonl, bg_parked.jsonl, bg_passes.jsonl; data/tester/registry.jsonl",
    "seeds": {"fixed": [1528, 15281], "fresh": "--seed, a value the operator chooses at run time"},
}
RENAMES = {"EOS": "A"}
GONE21 = ("ACX AI3 CKB CLV EOS ESX HOUSE IOTA KEY KIN KOBAN KP3R NTRN OMNI SIDEKICK SLAY THETA U2U "
          "VELODROME XION YALA").split()
CELL = re.compile(r'"(?:cell|instrument)"\s*:\s*"([A-Z0-9]+)-([A-Z]+)\.(CC|US|FOREX)')
DAY = re.compile(r'"(?:t|at|ts|run_on|recorded_on|date)"\s*:\s*"(\d{4}-\d{2}-\d{2})')


def listed_bases(pairs: dict) -> set:
    """Run 2 (pre-registered in section 5): every base goes through production's own normaliser,
    `kraken_listing_feed.KRAKEN_ALIASES` (XBT reads BTC, XDG reads DOGE), never a rule of this gate's own."""
    from adaptive_apex.prospecting.kraken_listing_feed import KRAKEN_ALIASES
    raw = _listed_raw(pairs)
    return raw | {KRAKEN_ALIASES.get(b, b) for b in raw}


def _listed_raw(pairs: dict) -> set:
    out = set()
    for v in pairs.values():
        if isinstance(v, dict):
            b = str(v.get("base", "")).upper()
            out.add(b)
            if len(b) == 4 and b[0] in "XZ":
                out.add(b[1:])
            alt = str(v.get("altname", "")).upper()
            for q in ("USD", "EUR", "USDT", "USDC", "GBP", "XBT", "ETH", "CAD", "AUD", "JPY", "CHF"):
                if alt.endswith(q) and len(alt) > len(q):
                    out.add(alt[: -len(q)])
    return out


def rule(sym: str, kind: str, listed: set) -> str:
    if kind != "CC":
        return "ADMIT"
    if sym in listed:
        return "ADMIT"
    if sym in RENAMES and RENAMES[sym] in listed:
        return "MIGRATED"
    return "REFUSE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--live-root", default=r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    L = lambda p: os.path.join(a.live_root, p)
    pairs = json.load(open(L("data/cache/kraken_asset_pairs.json"), encoding="utf-8"))
    pairs = pairs.get("result", pairs)
    listed = listed_bases(pairs)
    plants = {"P1": rule("ACX", "CC", listed), "P2": rule("EOS", "CC", listed),
              "P2_without_map": "REFUSE" if "EOS" not in listed else "ADMIT",
              "T1": rule("BTC", "CC", listed), "T2": [rule("ACX", "US", listed), rule("ACX", "FOREX", listed)]}
    pv = {"P1": plants["P1"] == "REFUSE", "P2": plants["P2"] == "MIGRATED", "T1": plants["T1"] == "ADMIT",
          "T2": plants["T2"] == ["ADMIT", "ADMIT"]}
    k1_rows, k1_bad, symbols_seen = [], [], set()
    for store in ("data/loop_state/bg_progress.jsonl", "data/loop_state/bg_parked.jsonl"):
        for line in open(L(store), encoding="utf-8", errors="replace"):
            m = CELL.search(line)
            if not m:
                continue
            d = DAY.search(line)
            if not d or d.group(1) < "2026-12-10":
                continue
            sym, kind = m.group(1), m.group(3)
            if kind == "CC":
                symbols_seen.add(sym)
            if sym in GONE21 and kind == "CC":
                v = rule(sym, kind, listed)
                k1_rows.append(v)
                want = "MIGRATED" if sym == "EOS" else "REFUSE"
                if v != want:
                    k1_bad.append((store, sym, v))
    k2 = []
    for store in ("data/loop_state/bg_passes.jsonl", "data/tester/registry.jsonl"):
        for line in open(L(store), encoding="utf-8", errors="replace"):
            for m in CELL.finditer(line):
                if rule(m.group(1), m.group(3), listed) == "REFUSE":
                    k2.append((store, m.group(1)))
    k3 = sorted(s for s in symbols_seen if rule(s, "CC", listed) == "REFUSE")
    boot = {}
    seeds = R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None and a.seed not in R24["seeds"]["fixed"] else [])
    for sd in seeds:
        rng = random.Random(sd)
        vals = sorted(sum(1 for _ in k1_rows if rng.choice(k1_rows) != "ADMIT") / max(1, len(k1_rows))
                      for _ in range(2000)) if k1_rows else [0.0] * 2000
        boot[str(sd)] = [round(vals[50], 4), round(vals[1949], 4)]
    if a.seed is not None and a.seed in R24["seeds"]["fixed"]:
        boot["fresh_collapsed"] = f"--seed {a.seed} equals a fixed seed: the fresh leg did not run"
    verdicts = {**pv, "K1": bool(k1_rows) and not k1_bad, "K2": not k2}
    # K3 is read BY HAND against the AssetPairs list (pre-registration section 4): the gate reports, never scores it
    rep = {"R24": R24, "pairs": len(pairs), "plants": plants,
           "K1": {"rows": len(k1_rows), "refused": k1_rows.count("REFUSE"), "migrated": k1_rows.count("MIGRATED"),
                  "wrong": k1_bad[:20]},
           "K2_lost": k2[:20], "K3": {"cc_symbols_seen": len(symbols_seen), "refused": k3,
                                     "refused_outside_the_21": sorted(set(k3) - set(GONE21))},
           "K1_bootstrap_95": boot, "verdicts": verdicts,
           "VERDICT": "GREEN" if all(verdicts.values()) else "RED"}
    text = json.dumps(rep, indent=1, default=str)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if rep["VERDICT"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
