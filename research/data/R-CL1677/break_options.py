"""R-CL1677-1 step 1: H1's options measured on the committed probe record (read-only).

Reads artifacts/mc_f139_selector_reach/probe_test-select-5_r1.json and this tree's Index (test_select.boot).
Prints, per configuration and option, which loaded modules the scored set misses."""
import json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import test_select as TS  # noqa: E402

rec = json.loads((REPO / "artifacts/mc_f139_selector_reach/probe_test-select-5_r1.json").read_text(encoding="utf-8"))
idx = TS.Index(REPO, TS.ARM)
boot = set(idx.boot)
print("boot:", sorted(boot))
for cfg, c in rec["configs"].items():
    loaded = set(c["loaded"])
    for arm, s in rec["arms"].items():
        s = set(s)
        a = sorted(loaded - s)
        b = sorted(loaded - (s | boot))
        print(f"{cfg:9s} {arm:12s} A harness alone misses {len(a)} {a[:3]} | B harness+boot misses {len(b)} {b[:3]}")
