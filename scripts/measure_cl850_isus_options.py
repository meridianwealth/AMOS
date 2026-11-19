"""F03 / CL-850, CL-854, STEP 1 of four: each option for the ISUS screen record,
broken ALONE on the live stores.

For each option the live screening register is read through its one fold
(`instrument_screening.fold`, CL-846), with the option's ratification row (if
any) appended IN MEMORY; nothing is written. Against that register:

* the forward pool (`data/tester/registry.jsonl`): each strategy's screening
  status per instrument (the `instruments` members too), through the same
  `screening_stage.resolve` the intake hold uses;
* the rejected bucket (FAIL instruments);
* contradictions with the eligibility registry (`build_default_registry`, the
  deployment authority): an asset the registry carries APPROVED or CONDITIONAL
  whose screen does not allow testing, or one it carries REJECTED/BLOCK_NEW
  whose screen PASSes.

Usage: py -3.14 scripts/measure_cl850_isus_options.py --root <live tree>
Read-only; no clock (the option rows carry a fixed date), no randomness.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.compliance import instrument_screening as ins  # noqa: E402
from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.research import screening_stage as ss  # noqa: E402
from adaptive_apex.testing import forward_holds as fh  # noqa: E402

RULED_ON = "2026-11-19"   # the option rows' date; a fixed literal, never the clock

OPTIONS = {
    "A_ratify_pass": {"instrument": "ISUS", "verdict": "PASS",
                      "basis": "option A: same fund as ISDU (IE00B296QM64)",
                      "screened_on": RULED_ON, "equivalent": None,
                      "kind": "ratification"},
    "B_ratify_lookthrough": {"instrument": "ISUS",
                             "verdict": "NEEDS_LOOKTHROUGH",
                             "basis": "option B: held until DR02",
                             "screened_on": RULED_ON, "equivalent": None,
                             "kind": "ratification"},
    "C_status_quo": None,
}


def _members(row: dict) -> list:
    got = [str(m) for m in (row.get("instruments") or []) if m]
    one = str(row.get("instrument") or "")
    return got or ([one] if one else [])


def measure(root: str) -> dict:
    reg_path = os.path.join(root, ss.REGISTER)
    rows = jsonl_rows.rows(reg_path)
    # CL-395: the pool through its one reader; void rows are counted too,
    # since this measures the whole pool, void included.
    from adaptive_apex.testing.forward_registry import read as _read_pool
    _view = _read_pool(root)
    pool = _view.live + _view.void
    uni = fh._universe(root)
    from adaptive_apex.compliance.eligibility_registry import (
        build_default_registry)
    elig = build_default_registry()
    elig_rows = [(r.asset_id, r.venue, r.status.value)
                 for r in getattr(elig, "_records", {}).values()] \
        if hasattr(elig, "_records") else []
    out = {"register_rows": len(rows), "pool": len(pool), "options": {}}
    for name, extra in OPTIONS.items():
        register = ins.fold(rows + ([extra] if extra else []))
        statuses, held = {}, []
        for r in pool:
            worst = None
            for m in _members(r):
                spec = uni.get(m, {})
                s = ss.resolve(m, spec, register=register,
                               research_only=spec.get("_class") == "research_only")
                if s.status != ss.PASS:
                    worst = (m, s.status, s.source)
            key = worst[1] if worst else ss.PASS
            statuses[key] = statuses.get(key, 0) + 1
            if worst:
                held.append([r.get("strategy_id"), *worst])
        contradictions = []
        for asset, venue, est in elig_rows:
            # the eligibility registry spells crypto "BTC-USD"; the universe
            # spells it "BTC-USD.CC" (measured 2026-11-19); try both
            sym = next((k for k in (asset, f"{asset}.CC") if k in uni), asset)
            s = ss.resolve(sym, uni.get(sym, {}), register=register)
            if est in ("APPROVED", "CONDITIONAL") and not s.testing_allowed:
                contradictions.append([asset, venue, est, s.status])
            if est in ("REJECTED", "BLOCK_NEW") and s.status == ss.PASS:
                contradictions.append([asset, venue, est, s.status])
        out["options"][name] = {
            "pool_status_counts": statuses,
            "pool_not_pass": held,
            "fail_instruments": sum(1 for v in register.values()
                                    if v.get("verdict") == "FAIL"),
            "isus_verdict": (register.get("ISUS") or {}).get("verdict"),
            "eligibility_records": len(elig_rows),
            "contradictions_with_eligibility": contradictions,
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    print(json.dumps(measure(ap.parse_args().root), indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
