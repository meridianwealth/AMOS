"""CL-787's own-store measurement, READ ONLY: what the vendor SLO counting
would write tonight, computed from the live tree's two source stores by the
SHIPPED functions of `adaptive_apex/health/vendor_slo_counts.py`. It writes
nothing: `record` is never called, only its readers and `count_day`.

    py -3.14 research/measure_cl787_slo_sources.py --as-of 2026-11-20 --root PATH_TO_THE_LIVE_TREE

Both arguments are required: no clock is read and no tree is guessed.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.health import vendor_slo_counts as vsc  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--root", required=True)
    a = ap.parse_args()
    root = a.root
    first, failures = vsc.read_failures(root)
    days = vsc.owed_days(root, a.as_of, first)
    print(f"root {root}; failure store's first day {first}; "
          f"{len(days)} complete day(s) owed, {days[0] if days else None} "
          f"to {days[-1] if days else None}")
    if not days:
        return 0
    successes = vsc.read_successes(root, days[0], days[-1])
    rows = {}
    for d in days:
        rows[d] = vsc.count_day(d, list(successes.get(d, ()))
                                + list(failures.get(d, ())), as_of=a.as_of)
        cells = {k: (v.get("requests"), v.get("faults"), v.get("buckets"))
                 for k, v in rows[d]["slis"].items()
                 if v["state"] != vsc.UNCOUNTED}
        print(d, json.dumps(cells), "undeclared", json.dumps(rows[d]["undeclared"]))
    print(vsc.line(rows, a.as_of))
    return 0


if __name__ == "__main__":
    sys.exit(main())
