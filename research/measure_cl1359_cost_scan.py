"""CL-1359 (F310) — what section 39's T1 scan sees, before and after the build.

Reads source files only (no store, no clock in any decision). For each tier
of T1's scope it counts cost-rate declarations under the OLD stem (no plain
`cost`, adaptive_apex only in the test) and under the conformance test's
widened scan, and counts the lines the ratio exclusion removes, with the
lines themselves, so a reader can label them.

    PYTHONPATH=. py -3.14 research/measure_cl1359_cost_scan.py OUT.json
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

OLD_STEM = (r"(?:commission|fees?|slippage|spread|taker|maker|transaction_tax"
            r"|round_trip_cost|entry_cost|exit_cost)")
OLD_DECL = re.compile(r"(?i)(?<![\w.])\w*" + OLD_STEM + r"\w*\s*(?::\s*[\w\[\], .|]+?\s*)?"
                      r"=\s*[-+]?\d+(?:\.\d+)?\s*(?:[,)\]]|$)")


def _conf():
    spec = importlib.util.spec_from_file_location(
        "_cl1359_measure_conf", REPO / "tests" / "test_cost_registry_conformance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(out: str) -> dict:
    c = _conf()
    tiers = c._t1_scope_files(REPO)
    result = {"tiers": {}, "ratio_excluded": [], "new_in_library": []}
    for tier, files in tiers.items():
        old = new = 0
        for rel in files:
            for line, suffix in c._lines_of(REPO / rel):
                if line.strip().startswith("#"):
                    continue
                o = suffix == ".py" and bool(OLD_DECL.search(line))
                n = c._declares_cost_rate(line, suffix)
                old += o
                new += n
                if n and not o and tier == "library":
                    result["new_in_library"].append(f"{rel}: {line.strip()[:100]}")
                m = c._COST_RATE_DECL.search(line) if suffix == ".py" else None
                if m and c._COST_RATIO_NAME.search(m.group("name")):
                    result["ratio_excluded"].append(f"{rel}: {line.strip()[:100]}")
        result["tiers"][tier] = {"files": len(files), "old_scan": old, "widened": new}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    r = main(sys.argv[1])
    print(json.dumps(r["tiers"], indent=1))
    print("ratio-excluded lines:", len(r["ratio_excluded"]),
          "| newly seen library lines:", len(r["new_in_library"]))
