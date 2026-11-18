r"""Which fault describes this health condition? Candidates for a person to DECLARE.

    py -3.14 tools/order_keys.py                      # every live order: condition, class, candidates
    py -3.14 tools/order_keys.py --condition F-MECH-CORRECT-Q34.C1
    py -3.14 tools/order_keys.py --unkeyed-only --json

F86 / CL-291 (2026-10-19). The key from a work order's CONDITION
(`fix_loop.condition_key`) to the fault(s) that would retire it lives in
`adaptive_apex/governance/id_registry.py` `CONDITION_FAULTS`, DECLARED by the
session that logs or folds the fault and joined by exact equality. This tool
never declares one: it prints, per live order, the condition, its question
ids and symptom, the class the checker would read tonight under the register
as it stands (`order_retirement.classify`), and the fault rows whose text
contains the condition's question id, finding id or module path — a
CANDIDATE list, narrowed and never chosen, exactly as the fault door prints
cluster proposals. On 2026-10-16, 33 of 40 such matches were the class
string CAP.G8 inside CL-108's prose; that is why nothing here is a key.

It emits; it never writes (HC-39d's posture for the register, and
`id_registry.py` is code a session edits by hand with the declaring addendum
named beside each key).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.health import fix_loop as fl                 # noqa: E402
from adaptive_apex.health import order_retirement as orr        # noqa: E402

_MODULE = re.compile(r"adaptive_apex/[\w/]+\.py")


def _fault_rows(vault: Path) -> dict:
    """CL id -> its row's cells, from the fault log table (by header name)."""
    from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells
    path = vault / "05-build" / "open-items.md"
    if not path.is_file():
        return {}
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("| ID | Fault")), None)
    if start is None:
        return {}
    out = {}
    for l in lines[start + 2:]:
        if not l.startswith("|"):
            break
        c = [x.strip() for x in _cells(l)]
        if c and c[0].strip("*").startswith("CL-") and len(c) == len(FAULT_LOG_HEADER):
            c[0] = c[0].strip("*")
            out[c[0]] = dict(zip(FAULT_LOG_HEADER, c))
    return out


def candidates(health: Path, vault: Path, run_on: str | None = None,
               view: orr.RegisterView | None = None) -> list:
    from adaptive_apex.health.closure_chain import latest_findings, latest_orders
    orders = latest_orders(str(health))
    findings = latest_findings(str(health))
    by_cond = {}
    for fid in sorted(findings, key=lambda k: str(findings[k].get("run_on", ""))):
        by_cond[fl.condition_key(fid)] = findings[fid]
    ledger = fl._rows(str(health / "harness_ledger.jsonl"))
    run_on = run_on or max((str(r.get("run_on", "")) for r in ledger), default="")
    view = view or orr.load_register_view(vault)
    faults = _fault_rows(vault)
    blob = {k: " ".join(v.values()) for k, v in faults.items()}
    out = []
    for o in sorted(orders.values(), key=lambda o: o["order_id"]):
        if o.get("status") not in ("OPEN", "BLOCKED_STALE_LOCATOR"):
            continue
        cond = fl.condition_key(sorted(o["finding_ids"])[0])
        f = by_cond.get(cond) or {}
        qids = list(f.get("question_ids") or [])
        days = fl.detector_days(ledger, qids, run_on, cond) if qids else {}
        cls, info = orr.classify(cond, days, view)
        keys = [cond] + [q for q in qids if len(q) > 5] + _MODULE.findall(str(f.get("symptom") or ""))
        named = sorted({cl for cl, b in blob.items() for k in keys if k and k in b})
        out.append({"order_id": o["order_id"], "condition": cond, "question_ids": qids,
                    "symptom": (f.get("symptom") or "")[:120], "class": cls,
                    "declared": list(view.cls_for(cond)),
                    "tonight": days.get(run_on, "NO_RECEIPT"),
                    "candidates": [{"cl": cl, "status": faults[cl]["Status"][:60],
                                    "matched_on": sorted(k for k in keys if k and k in blob[cl])[:3]}
                                   for cl in named]})
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--health", default=str(REPO_ROOT / "data" / "health"))
    from adaptive_apex.governance.vault_path import vault_root
    ap.add_argument("--vault", default=str(vault_root()))
    ap.add_argument("--condition", help="one condition key")
    ap.add_argument("--unkeyed-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = candidates(Path(a.health), Path(a.vault))
    if a.condition:
        rows = [r for r in rows if r["condition"] == a.condition]
    if a.unkeyed_only:
        rows = [r for r in rows if r["class"] == orr.UNKEYED]
    if a.json:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"{len(rows)} live order(s); keys declared: "
          f"{sum(1 for r in rows if r['declared'])}; with candidates: "
          f"{sum(1 for r in rows if r['candidates'])}  (a candidate is a name match, never a key)")
    for r in rows:
        print(f"{r['order_id']}  {r['class']:17s} tonight={r['tonight']:10s} {r['condition']}")
        print(f"    {', '.join(r['question_ids'][:3])} | {r['symptom'][:90]}")
        if r["declared"]:
            print(f"    DECLARED: {', '.join(r['declared'])}")
        for c in r["candidates"][:4]:
            print(f"    candidate {c['cl']} [{c['status']}] matched on {c['matched_on']}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
