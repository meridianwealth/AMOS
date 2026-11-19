"""F03 / CL-814: what the T2 data gate's two owed conditions would hold TODAY.

Measured on the live stores, read-only:

(g) MEASURED SPREAD (addendum 665, "proposal 1 is ratified": *"Any instrument
    with a strategy that passes or nearly passes needs a measured spread before
    promotion; until then it waits"*). Per admitted strategy and instrument:
    is there a dated MEASURED spread? Sources: the venue-fee measurements ledger
    (Kraken public quotes; rows with `measured` true and a median spread) and
    the IBKR quote sampler's store (REALTIME-graded samples only, as that
    sampler's own basis says).

(h) THE FIRST TRADABLE PRICE (addendum 665: *"a strategy that passes at the
    decision price but fails at the first price we could really have traded is
    never passed on bars"*). Since R-CL476-1 (addendum 1019) new judgements are
    priced at the venue's executable fill (`research/fill_convention`). Per
    admitted strategy: does its row carry a `fill_convention` block (judged at
    an executable fill), or is it a legacy row judged at the decision close?

Usage: py -3.14 scripts/measure_cl814_t2_data_gate.py --root <live tree>
No clock, no randomness.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402


def _members(row):
    got = [str(m) for m in (row.get("instruments") or []) if m]
    one = str(row.get("instrument") or "")
    return got or ([one] if one else [])


def _norm(sym: str) -> str:
    return sym.upper().replace(".CC", "").replace(".FOREX", "").replace(
        ".US", "").replace(".LSE", "").replace("-", "").replace("/", "")


def measured_spreads(root):
    out = {}
    p = os.path.join(root, "data", "health", "venue_fee_measurements.jsonl")
    if os.path.exists(p):
        for r in jsonl_rows.rows(p, strict=False):
            if r.get("measured") and r.get("median_spread_bps") is not None:
                out.setdefault(_norm(str(r.get("instrument"))), []).append(
                    ("kraken", r.get("run_on"), r.get("median_spread_bps")))
    p = os.path.join(root, "data", "health", "ibkr_quote_spreads.jsonl")
    if os.path.exists(p):
        for r in jsonl_rows.rows(p, strict=False):
            sym = str(r.get("symbol") or r.get("instrument") or "")
            # the sampler's own fields: `counted` = REALTIME-graded samples
            # (delayed and frozen quotes are recorded, never counted)
            med = r.get("median_spread_bps")
            if sym and med is not None and int(r.get("counted") or 0) > 0:
                out.setdefault(_norm(sym), []).append(
                    ("ibkr", r.get("run_on") or r.get("on"), med))
    return out


def measure(root):
    # CL-395: the pool through its one reader; void rows are counted too,
    # since this measures the whole pool, void included.
    from adaptive_apex.testing.forward_registry import read as _read_pool
    _view = _read_pool(root)
    pool = _view.live + _view.void
    spreads = measured_spreads(root)
    rows = []
    for r in pool:
        mem = _members(r)
        unmeasured = [m for m in mem if _norm(m) not in spreads]
        conv = "executable" if isinstance(r.get("fill_convention"), dict) \
            else "legacy_decision_close"
        rows.append({"strategy_id": r.get("strategy_id"), "members": mem,
                     "unmeasured_spread": unmeasured,
                     "judged_at": conv,
                     "venue": fc.venue_of_symbol(mem[0]) if mem else None})
    return {
        "pool": len(pool),
        "instruments_with_measured_spread": sorted(spreads),
        "g_would_hold": sum(1 for x in rows if x["unmeasured_spread"]),
        "h_legacy_rows": sum(1 for x in rows
                             if x["judged_at"] == "legacy_decision_close"),
        "by_venue": dict(collections.Counter(str(x["venue"]) for x in rows)),
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    print(json.dumps(measure(ap.parse_args().root), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
