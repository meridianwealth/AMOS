"""CL-917's first act, READ ONLY: how many departed S&P 500 members' cached
series cannot be the departed company's?

For every ticker the cached change log REMOVES, compare its cached bars with
its removal day(s). A series that BEGINS after the ticker's last removal is
another listing under a reused symbol. A series that runs on for more than
`--grace` days after the last removal, with the ticker not a member again, is
either the same company still trading outside the index (the common, honest
case) or a reused symbol: the two cannot be told apart from the cache alone,
so they are counted apart and named, never merged into the first class.

    py -3.14 research/measure_cl917_reused_tickers.py --cache PATH [--grace 30]

`--cache` is required: no tree is guessed. Nothing is written.
"""
import argparse
import json
import pathlib
import sys
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.data_vendors import breadth_pit_feed as B  # noqa: E402
from adaptive_apex.data_vendors import index_membership as im  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--grace", type=int, default=30)
    a = ap.parse_args()
    m = im.load(B._held_opener(a.cache))
    removed, added = {}, {}
    for c in m._changes:
        if c.removed:
            removed.setdefault(c.removed, []).append(c.effective)
        if c.added:
            added.setdefault(c.added, []).append(c.effective)
    out = {"begins_after_removal": [], "runs_on_after_removal": [], "ends_by_removal": 0,
           "no_prices": 0, "member_again": 0}
    for t in sorted(removed):
        if removed[t][-1] < B.WINDOW_START:
            continue
        last_removed = max(removed[t])
        if t in m._current or any(d > last_removed for d in added.get(t, ())):
            out["member_again"] += 1
            continue
        held = B._read_name(a.cache, t)
        if held is None:
            out["no_prices"] += 1
            continue
        first, last = min(held), max(held)
        if first > last_removed:
            out["begins_after_removal"].append((t, last_removed, first, last, len(held)))
        elif (date.fromisoformat(last) - date.fromisoformat(last_removed)).days > a.grace:
            out["runs_on_after_removal"].append((t, last_removed, first, last, len(held)))
        else:
            out["ends_by_removal"] += 1
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in out.items()}))
    for k in ("begins_after_removal",):
        for row in out[k]:
            print(k, *row)
    print("runs_on_after_removal, first 15:", out["runs_on_after_removal"][:15])
    return 0


if __name__ == "__main__":
    sys.exit(main())
