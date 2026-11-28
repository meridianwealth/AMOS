"""F08-HUNT-BY-SHAPE (CL-22, CL-76, CL-77), research station 3: what wiring
`screen_core` into the sweep would meet, measured on the live KC4 pool.

READ-ONLY. Reads the live store `data/trials/kc4_pool.jsonl` (path given, the
live tree's by default) and writes one new JSON record under
`artifacts/f08_screen_wiring/` only when `--out` is given.

Per shape it counts the screen looks (`SCREEN-...` trials), how many were
resolved, how many the on/off mean passed ("edge present"), and whether
`screen_core.SHAPE_STATISTIC` declares a statistic for that shape. A shape
with none is refused by `screen_core.statistic_for` (SpecSilent), so its share
of looks is the share the wired screen could not screen today.

The shape is read from the trial id, built by `edge_screen.open_screen` as
`SCREEN-{instrument}-{SHAPE}-{date}-NN`. An id whose shape token is not in
`shape_family_map.SHAPE_TO_FAMILY` is counted as UNPARSED, never guessed.

Usage: py -3.14 research/measure_f08_screen_wiring.py [POOL] [--out PATH]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.screen_core import SHAPE_STATISTIC  # noqa: E402
from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY  # noqa: E402

LIVE_POOL = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\trials\kc4_pool.jsonl")
#: Two id forms are on the store: `SCREEN-{inst}-{SHAPE}-{date}-NN` (before
#: CL-113) and `SCREEN-{inst}-{SHAPE}-{RULE}-{date}-NN` (CL-113's rule-carrying
#: id); an intraday cell's date carries ` HH:MM`. Both are tried, the
#: rule-carrying form first, and the shape token must be in the vocabulary.
DATE = r"(\d{4}-\d{2}-\d{2})(?: \d{2}:\d{2})?"
ID_RULE_RE = re.compile(r"-([A-Z_]+)-([A-Z0-9_]+)-" + DATE + r"-\d+$")
ID_RE = re.compile(r"-([A-Z_]+)-" + DATE + r"-\d+$")


def measure(pool: Path) -> dict:
    shapes = {s.upper(): s for s in SHAPE_TO_FAMILY}
    reg = {}                      # trial_id -> (shape, date)
    result = {}                   # trial_id -> last result_summary
    unparsed = Counter()
    rule_ids = Counter()          # shape -> looks under CL-113's rule-carrying id
    with pool.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"SCREEN-' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                unparsed["bad_json"] += 1
                continue
            tid = row.get("trial_id") or ""
            if not tid.startswith("SCREEN-"):
                continue
            if tid not in reg:
                m2 = ID_RULE_RE.search(tid)
                m1 = ID_RE.search(tid)
                if m2 and m2.group(1) in shapes:
                    reg[tid] = (shapes[m2.group(1)], m2.group(3))
                    rule_ids[shapes[m2.group(1)]] += 1
                elif m1 and m1.group(1) in shapes:
                    reg[tid] = (shapes[m1.group(1)], m1.group(2))
                else:
                    tok = (m1.group(1) if m1 else None)
                    unparsed[tok or "no_match"] += 1
                    reg[tid] = (None, m1.group(2) if m1 else (m2.group(3) if m2 else None))
            if row.get("result_summary"):
                result[tid] = row["result_summary"]
    per = defaultdict(lambda: Counter())
    for tid, (shape, date) in reg.items():
        key = shape or "UNPARSED"
        c = per[key]
        c["looks"] += 1
        r = result.get(tid)
        if r is None:
            c["unresolved"] += 1
        elif r.startswith("edge present"):
            c["passed"] += 1
        elif r.startswith("edge absent"):
            c["absent"] += 1
        else:
            c["other"] += 1
        if date and date >= "2026-10-21":
            c["looks_last_30d"] += 1
    total = sum(c["looks"] for c in per.values())
    rows = []
    for shape in sorted(per, key=lambda s: -per[s]["looks"]):
        c = per[shape]
        decided = c["passed"] + c["absent"]
        rows.append({
            "shape": shape,
            "statistic": SHAPE_STATISTIC.get(shape, "NONE (SpecSilent)") if shape != "UNPARSED" else None,
            "looks": c["looks"], "share": round(c["looks"] / total, 4) if total else None,
            "looks_last_30d": c["looks_last_30d"],
            "passed": c["passed"], "absent": c["absent"], "other": c["other"],
            "unresolved": c["unresolved"],
            "pass_rate": round(c["passed"] / decided, 4) if decided else None,
        })
    uncovered = sum(r["looks"] for r in rows if r["shape"] != "UNPARSED" and r["shape"] not in SHAPE_STATISTIC)
    uncovered_30 = sum(r["looks_last_30d"] for r in rows if r["shape"] != "UNPARSED" and r["shape"] not in SHAPE_STATISTIC)
    total_30 = sum(r["looks_last_30d"] for r in rows)
    return {
        "pool": str(pool), "pool_bytes": pool.stat().st_size,
        "screen_looks": total, "screen_looks_last_30d": total_30,
        "shapes_declared": sorted(SHAPE_STATISTIC), "shapes_in_vocabulary": sorted(SHAPE_TO_FAMILY),
        "looks_on_uncovered_shapes": uncovered,
        "looks_on_uncovered_shapes_last_30d": uncovered_30,
        "unparsed_tokens": dict(unparsed), "rule_carrying_ids": dict(rule_ids),
        "per_shape": rows,
    }


def main(argv):
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    pool = Path(argv[0]) if argv else LIVE_POOL
    rec = measure(pool)
    print(json.dumps(rec, indent=1))
    if out is not None:
        from adaptive_apex.governance.gate_report import write_record
        out.parent.mkdir(parents=True, exist_ok=True)
        write_record(json.dumps(rec, indent=1) + "\n", out)


if __name__ == "__main__":
    main(sys.argv[1:])
