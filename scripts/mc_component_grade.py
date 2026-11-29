"""MC V-gate for C9 component grading. Seed 20260916. Synthetic parts +
a synthetic test-import index; assert the four break-test cases."""
from __future__ import annotations
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.reporting.l_emitter import _grade_component

#: R-24 (addendum 549): the two directions this gate tests, read from its
#: recorded run of 2026-10-03 (its plants are internal), not invented.
R24 = {
    "red": [
        "case `missing -> absent`: a component with no implementation must grade ABSENT, never present",
        "case `comment-only mention not tested -> watch`: a mention in a comment must not grade present"
    ],
    "green": [
        "case `present+tested -> ok`: a real implementation with a test grades present+tested"
    ],
    "same_path": "the same grader over four planted cases on a synthetic test-import index",
    "seeds": {
        "fixed": [
            20260916
        ],
        "fresh": "takes no --seed: fixed only (stated); the four cases are deterministic"
    },
    "derived_by": "read from the gate's four recorded cases of 2026-10-03 (artifacts/r24_gate_runs.json)"
}

SEED = 20260916


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    fails = []
    root = tempfile.mkdtemp(prefix="mc-c9-")
    # create real files for "present" refs
    os.makedirs(os.path.join(root, "pkg"), exist_ok=True)
    for f in ("a.py", "b.py"):
        open(os.path.join(root, "pkg", f), "w").close()

    imports = {"from pkg.a import thing", "import pkg.b"}

    cases = [
        ("present+tested -> ok",
         {"implementation_refs": ["pkg/a.py"]}, imports, "ok"),
        ("missing ref -> absent",
         {"implementation_refs": ["pkg/missing.py"]}, imports, "absent"),
        ("present+untested -> watch",
         {"implementation_refs": ["pkg/b.py"]},
         {"import os"}, "watch"),
        ("comment-only mention not tested -> watch",
         {"implementation_refs": ["pkg/a.py"]},
         {"# uses pkg.a somewhere"}, "watch"),
        ("no refs -> watch",
         {"implementation_refs": []}, imports, "watch"),
    ]
    for name, row, imps, expect in cases:
        g, basis = _grade_component(root, row, imps)
        ok = g == expect
        print(f"  {name}: {g} ({'ok' if ok else 'EXPECTED ' + expect})")
        if not ok:
            fails.append(f"{name}: got {g}, expected {expect}")

    print()
    if fails:
        print(f"MC COMPONENT-GRADE RED — {len(fails)}")
        for f in fails:
            print("  " + f)
        return 1
    print(f"MC COMPONENT-GRADE GREEN — seed {SEED}: present+tested ok, "
          "missing absent, untested watch, comment-only not tested")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
