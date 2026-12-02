r"""CL-1003 (F230), drill step 10: what charge can a verdict of record be given when its row carries none? Read-only.

    py -3.14 research/measure_cl1003_charge.py --root C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod --as-of 2026-12-01

Reads the two judged-row stores and the daily cache under --root as files; writes nothing except the JSON it
prints. For every verdict of record (forward_separation.verdicts_of_record):
  * WITH a row cost: does the registry, asked as of the row's own run_on (cell_cost.registry_cost, the loop's
    senior source), reproduce the row's round_trip_bps where the row says cost.source == "registry"?
    (the equivalence any re-pricer owes on the rows that DO carry the charge);
  * WITHOUT one: is the instrument priced by the registry as of run_on, only as of --as-of (its schedule
    postdates the verdict), or not at all; and the schedule's known_by against run_on (a schedule known only
    after the verdict is a restated past, named, never hidden).
No clock is read: --as-of is a parameter.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.health import forward_separation as FS  # noqa: E402
from adaptive_apex.research import cell_cost as CC  # noqa: E402


def _known_by(basis: str) -> str:
    m = re.search(r"known by (\S+)", basis or "")
    return m.group(1)[:10] if m else ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--as-of", required=True)
    a = ap.parse_args()
    root = pathlib.Path(a.root)
    rows = []
    for s in FS.STORES:
        rows.extend(FS._rows(root / s))
    vor = FS.verdicts_of_record(rows)
    out = collections.Counter()
    eq = {"n": 0, "exact": 0, "max_abs_bps": 0.0, "examples_off": []}
    by_source = collections.Counter()
    restated = collections.Counter()
    cache = {}
    for r in vor:
        sym, on = str(r.get("instrument")), str(r.get("run_on"))[:10]
        if sym not in cache:
            cache[sym] = FS.cached_daily(root, sym, a.as_of)
        ser = [b for b in (cache[sym] or []) if b[0] <= on]
        px = ser[-1][1] if ser else None
        cost = r.get("cost") if isinstance(r.get("cost"), dict) else None
        has = bool(cost and cost.get("round_trip_bps") is not None)
        if has:
            by_source[str(cost.get("source"))] += 1
            if cost.get("source") == CC.REGISTRY:
                reg = CC.registry_cost(sym, as_of=on, share_price_usd=px)
                eq["n"] += 1
                if reg.priced:
                    d = abs(reg.round_trip * 1e4 - float(cost["round_trip_bps"]))
                    eq["max_abs_bps"] = max(eq["max_abs_bps"], d)
                    if d <= 1e-6:
                        eq["exact"] += 1
                    elif len(eq["examples_off"]) < 8:
                        eq["examples_off"].append([sym, on, cost["round_trip_bps"], reg.round_trip * 1e4])
                elif len(eq["examples_off"]) < 8:
                    eq["examples_off"].append([sym, on, cost["round_trip_bps"], "UNPRICED " + reg.reason[:80]])
            out["with_cost"] += 1
            continue
        if not cache[sym]:
            out["without_cost: no cached daily series"] += 1
            continue
        reg = CC.registry_cost(sym, as_of=on, share_price_usd=px)
        if reg.priced:
            out["without_cost: registry prices it as of run_on"] += 1
            kb = _known_by(reg.basis)
            restated["known_by after run_on" if kb and kb > on else "known_by on or before run_on"] += 1
            continue
        reg2 = CC.registry_cost(sym, as_of=a.as_of, share_price_usd=px)
        if reg2.priced:
            out["without_cost: registry prices it only as of --as-of (schedule postdates the verdict)"] += 1
        else:
            out["without_cost: registry cannot price it on either date"] += 1
    print(json.dumps({"root": str(root), "as_of": a.as_of, "verdicts_of_record": len(vor),
                      "counts": dict(out), "row_cost_sources": dict(by_source),
                      "registry_equivalence_on_rows_with_registry_cost": eq,
                      "known_by_of_run_on_priced": dict(restated)}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
