"""R-CL1186-1 step 1: what suite_compare.compare says of a partial base, on HEAD's own function."""
import sys
sys.path.insert(0, ".")
from adaptive_apex.governance import suite_compare as SC
cand = {f"t{i}::x": "passed" for i in range(18505)}
cand["t3::x"] = "failed"          # a real regression on an item the base never reached
cases = {
    "full base, regression on t3": {f"t{i}::x": "passed" for i in range(18505)},
    "10-item base, none GREEN (0ba5bb7's shape)": {f"t{i}::x": "failed" for i in range(10)} | {"t3::x": "failed"},
    "10-item base, 9 GREEN, t3 unreached": {f"t{i}::x": "passed" for i in range(10) if i != 3} | {"t99::x": "failed"},
}
for name, base in cases.items():
    r = SC.compare(base, cand)
    print(f"{name}: status {r['status']}, collected {r['collected']}, regressions {len(r['regressions'])}, note {r['note']}")
