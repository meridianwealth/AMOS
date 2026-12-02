"""R-CL875-1 step 1 measurement: each option's GICS map, read on our own store.

    py -3.14 research/measure_r_cl875_1_options.py [--live-root PATH]

Reads every `data/cache/fundamentals/*.json` under the live root (read-only),
takes the vendor's four GICS names per instrument, and asks the shipped
`ratio_screen.gic_exclusion` and each option's candidate map what it returns.
Also runs the named probe rows (the three CL-875 misses, the payment
processors' 2023 home, and pre-2023 names) through each map. Writes nothing;
prints JSON. No vendor call, no clock read.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from adaptive_apex.compliance.ratio_screen import GIC_EXCLUSIONS, gic_exclusion  # noqa: E402

FIN = "Financials"
#: Probe rows (sector, industry, sub-industry). The 2023 names are those the
#: row CL-875 measured and S1 (step 2) states; the pre-2023 names are the ones
#: the shipped map was written against.
PROBES = {
    "2023 mortgage finance": (FIN, "Financial Services", "Commercial & Residential Mortgage Finance"),
    "2023 specialized finance": (FIN, "Financial Services", "Specialized Finance"),
    "2023 multi-sector holdings": (FIN, "Financial Services", "Multi-Sector Holdings"),
    "2023 diversified fin. services": (FIN, "Financial Services", "Diversified Financial Services"),
    "2023 payment processing (V, MA)": (FIN, "Financial Services", "Transaction & Payment Processing Services"),
    "pre-2023 thrifts": (FIN, "Thrifts & Mortgage Finance", "Thrifts & Mortgage Finance"),
    "pre-2023 other diversified": (FIN, "Diversified Financial Services", "Other Diversified Financial Services"),
    "pre-2023 multi-sector": (FIN, "Diversified Financial Services", "Multi-Sector Holdings"),
    "pre-2023 data processing (V, MA)": ("Information Technology", "IT Services", "Data Processing & Outsourced Services"),
    "an unknown future name": (FIN, "Financial Services", "Some Renamed Sub-Industry"),
}

O2_KEYS = ("Commercial & Residential Mortgage Finance", "Specialized Finance",
           "Multi-Sector Holdings")


def as_general(t):
    return {"GicSector": t[0], "GicIndustry": t[1], "GicSubIndustry": t[2]}


def option_maps():
    o1 = dict(GIC_EXCLUSIONS, **{"Financial Services": "conventional finance"})
    o2 = dict(GIC_EXCLUSIONS, **{k: "conventional finance" for k in O2_KEYS})
    return {"o0": dict(GIC_EXCLUSIONS), "o1": o1, "o2": o2}


def run_map(m, t):
    for key in (t[2], t[1]):
        if key in m:
            return True
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", default=os.path.join(os.path.dirname(ROOT), "Adaptive_Apex_OneClick_Prod"))
    a = ap.parse_args(argv)
    files = sorted(glob.glob(os.path.join(a.live_root, "data", "cache", "fundamentals", "*.json")))
    tuples, nogics = Counter(), 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        if "fundamentals" not in d:
            continue
        g = (d["fundamentals"] or {}).get("General") or {}
        t = (g.get("GicSector"), g.get("GicIndustry"), g.get("GicSubIndustry"))
        if not any(t):
            nogics += 1
            continue
        tuples[t] += 1
    maps = option_maps()
    out = {
        "store": os.path.join("data", "cache", "fundamentals"),
        "files": len(files),
        "with_gics": sum(tuples.values()),
        "without_gics": nogics,
        "distinct_tuples": len(tuples),
        "financials_in_store": sum(v for t, v in tuples.items() if t[0] == FIN),
        "store_excluded_by_option": {
            k: sum(v for t, v in tuples.items() if run_map(m, t)) for k, m in maps.items()},
        "shipped_matches_o0_on_store": all(
            (gic_exclusion(as_general(t))["excluded"] is True) == run_map(maps["o0"], t)
            for t in tuples),
        "probes": {name: {k: run_map(m, t) for k, m in maps.items()}
                   for name, t in PROBES.items()},
    }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
