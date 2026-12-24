"""MC gate for F139 / CL-1677 (R-CL1677-1 section 4, pre-registered at 92f7de9d before this file).

H1's scored set, option B': each harness rule TOGETHER WITH the shipped Index's `boot`, against the modules a pytest
session loaded, read from the committed probe record. No pytest session is run and no live store is read.

    py -3.14 scripts/mc_cl1677_h1_scope.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import test_select as TS  # noqa: E402

R24 = {
    "red": ["plant: boot emptied (G3)", "plant: adaptive_apex/__init__.py dropped from boot (G4)"],
    "green": ["B': each harness rule with the shipped Index's boot"],
    "same_path": "test_select.Index(...).boot over the committed probe record",
    "seeds": {"fixed": [], "fresh": "none (deterministic: a committed record)"},
}
RECORD = REPO / "artifacts" / "mc_f139_selector_reach" / "probe_test-select-5_r1.json"
DROPPED = "adaptive_apex/__init__.py"


def score(rec, boot):
    """{config: {rule: sorted missed modules}} under B'."""
    return {cfg: {rule: sorted(set(c["loaded"]) - (set(arm) | boot)) for rule, arm in rec["arms"].items()}
            for cfg, c in rec["configs"].items()}


def main() -> int:
    rec = json.loads(RECORD.read_text(encoding="utf-8"))
    boot = set(TS.Index(REPO, TS.ARM).boot)
    print(f"record {RECORD.relative_to(REPO).as_posix()} ({rec.get('selector_version')}); boot {sorted(boot)}")
    fails = []
    shipped = score(rec, boot)
    for cfg, rules in shipped.items():
        print(f"  B' {cfg}: " + "; ".join(f"{r} misses {len(m)}" for r, m in rules.items()))
        for r in ("one-hop", "static"):
            if rules[r]:
                fails.append(f"G1 {cfg}: {r} misses {rules[r]}")
        if not rules["import-time"]:
            fails.append(f"G2 {cfg}: import-time admissible, B' does not discriminate")
    empty = score(rec, set())
    for cfg, rules in empty.items():
        if not rules["one-hop"]:
            fails.append(f"G3 {cfg}: one-hop admissible with boot emptied; the plant does not fire")
    print("  G3 plant (boot emptied): one-hop misses " +
          ", ".join(f"{cfg} {len(r['one-hop'])}" for cfg, r in empty.items()))
    loaded_somewhere = [cfg for cfg, c in rec["configs"].items() if DROPPED in c["loaded"]]
    drop = score(rec, boot - {DROPPED})
    fired = [cfg for cfg in loaded_somewhere if drop[cfg]["one-hop"]]
    one_hop = set(rec["arms"]["one-hop"])
    print(f"  G4 plant ({DROPPED} dropped): loaded in {loaded_somewhere or 'no configuration'}; "
          f"in the one-hop harness itself: {DROPPED in one_hop}; one-hop then misses it in {fired or 'none'}")
    if loaded_somewhere and not fired:                 # as registered (92f7de9d section 4, G4)
        fails.append(f"G4: dropping {DROPPED}, loaded in {loaded_somewhere}, leaves one-hop admissible")
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
