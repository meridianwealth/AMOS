"""R-F358 step 1 measurement: the THIRD Sharia store, the prospecting gate's buckets, read only.

py -3.14 research/data/R-F358/measure_buckets.py LIVE_ROOT AS_OF

Reads LIVE_ROOT/data/prospecting/screen_buckets.json through ScreeningBuckets.load
(never saves) and the screening register's standing fold; prints one JSON object:
the buckets' census by bucket, the validity windows (valid_until - screened_on) of
APPROVED rows, how many are past their window at AS_OF, and, for every instrument
both stores hold under one spelling, whether the two agree (APPROVED~PASS,
rejected_*~FAIL, pending~NEEDS_LOOKTHROUGH). No clock read (S8).
"""
from __future__ import annotations

import collections
import json
import sys
from datetime import date
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[3])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.prospecting.screening_gate import ScreeningBuckets, APPROVED  # noqa: E402
from adaptive_apex.compliance import instrument_screening as IS  # noqa: E402


def norm(b: str) -> str:
    b = str(b)
    if b == APPROVED:
        return "PASS"
    if b.startswith("rejected"):
        return "FAIL"
    return "PENDING"


def main(live: str, as_of: str) -> dict:
    lv = Path(live)
    bk = ScreeningBuckets.load(lv / "data" / "prospecting" / "screen_buckets.json")
    vs = bk.all_verdicts()
    buckets = collections.Counter(v.bucket for v in vs)
    windows = collections.Counter()
    past = 0
    for v in vs:
        if v.bucket == APPROVED and v.valid_until:
            windows[(date.fromisoformat(v.valid_until[:10]) - date.fromisoformat(v.screened_on[:10])).days] += 1
            if v.valid_until[:10] < as_of:
                past += 1
    reg = IS.standing(str(lv / "data" / "compliance" / "screening_register.jsonl"))
    both, agree, disagree = 0, 0, []
    for v in vs:
        k = str(v.instrument).strip().upper()
        r = reg.get(k)
        if not r:
            continue
        both += 1
        a, b = norm(v.bucket), {"PASS": "PASS", "FAIL": "FAIL"}.get(r["verdict"], "PENDING")
        if a == b:
            agree += 1
        else:
            disagree.append({"instrument": k, "venue": v.venue, "bucket": v.bucket,
                             "register": r["verdict"], "bucket_screened_on": v.screened_on,
                             "register_screened_on": r["screened_on"]})
    return {"as_of": as_of, "bucket_rows": len(vs), "by_bucket": dict(buckets),
            "approved_window_days": dict(sorted(windows.items())), "approved_past_window": past,
            "instruments_in_both_one_spelling": both, "agree": agree,
            "disagree_n": len(disagree), "disagree": disagree[:60]}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), indent=1, default=str))
