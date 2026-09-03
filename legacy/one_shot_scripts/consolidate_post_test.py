"""Merge each strategy's measurements into ONE current row.

**THE DEFECT.** `record_kc4_decomposition.py` appended a row carrying only
`spa_decomposition`, and because the file is append-only and readers take the
LAST row, that row became the strategy's current record — with every other
measurement reading as unmeasured. A completeness check run immediately after
reported `spa_decomposition: 0/132` and `return_over_maxdd` unchanged, which
is the same defect twice over: the decomposition invisible where it was
wanted, and the KC figures hidden behind it.

**THE SHAPE IS FAMILIAR.** A measurement taken and then lost between the
runner and the record — the sixth instance found on 2026-08-25, now a seventh
on 2026-08-26. The previous six were fields dropped in a mapping; this one is
a field written to the wrong ROW. Same consequence: a null that cannot be
distinguished from an unrun measurement.

**WHY A CONSOLIDATED ROW RATHER THAN EDITING IN PLACE.** The file is
append-only and every earlier row is evidence. Rewriting history would destroy
the record of how the fields arrived — which is the only reason any of today's
defects were diagnosable. So this APPENDS one row per strategy carrying the
union of what was measured, with each field's source row named in
`stated_gaps` so nothing is silently merged.

**WHAT IT REFUSES TO DO.** It never invents a value and never carries one
across a RETRACTION. A field measured only in a retracted run stays absent:
retracted rows are evidence of a defect, not measurements.

DETERMINISM
===========
No clock. `recorded_on` threaded in. Reads and appends; nothing is rewritten.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research.post_test_record import (  # noqa: E402
    MEASURED_FIELDS, PostTestRecord, append,
)

BACKTESTS = REPO / "data" / "backtests"


def main() -> int:
    on = sys.argv[1] if len(sys.argv) > 1 else "2026-08-26"
    done, skipped = 0, {}

    for path in sorted(BACKTESTS.glob("*/post_test.jsonl")):
        rows = [json.loads(l) for l in
                path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not rows:
            continue
        sid = rows[-1]["strategy_id"]
        # **A CONSOLIDATED ROW IS RE-CONSOLIDATED ONLY ON A NEW DATE.** Same
        # date means the run is repeating and there is nothing new to merge;
        # a LATER date means the consolidator itself was corrected — as it was
        # on 2026-08-27, when the first version was found to carry only the
        # last row's `stated_gaps` and to have silently dropped the coverage
        # statement with it.
        prior = str(rows[-1].get("run_id", ""))
        if "CONSOLIDATED" in prior:
            if prior.endswith(on):
                skipped[sid] = "already consolidated on this date"
                continue

        # **A RETRACTION IS A WALL.** Nothing measured before it carries
        # forward: those runs were declared invalid, and merging their figures
        # into a current record would revive exactly what the retraction
        # removed.
        last_retraction = -1
        for i, r in enumerate(rows):
            if "RETRACTION" in str(r.get("run_id", "")):
                last_retraction = i
        live = rows[last_retraction + 1:]
        if not live:
            skipped[sid] = "no live rows since the last retraction"
            continue

        merged, source = {}, {}
        stamps = {}
        for r in live:
            for f in MEASURED_FIELDS:
                v = (r.get("measured") or {}).get(f)
                if v is not None:
                    merged[f] = v
                    source[f] = str(r.get("run_id"))
            for k in ("code_hash", "data_snapshot_hash", "cost_model_version",
                      "window_start", "window_end", "benchmark_version"):
                if r.get(k):
                    stamps[k] = r[k]

        if len(merged) <= 1:
            skipped[sid] = f"only {len(merged)} measured field(s); nothing to merge"
            continue

        provenance = "; ".join(f"{f} <- {source[f]}" for f in sorted(source))
        # **THE GAPS LEAD, THE EXPLANATION FOLLOWS.** `backtest_evidence`
        # truncates `stated_gaps` to 120 characters when it builds a note, so
        # whatever comes first is the only part a reader sees. The first
        # version led with an explanation of what a consolidated row IS, which
        # pushed "NOT MEASURED — ..." past the cut and made a record with
        # stated gaps read as one without any.
        carried = "\n\n".join(
            g for g in dict.fromkeys(
                (r.get("stated_gaps") or "").strip() for r in live) if g)
        gaps = (
            carried[:400] + "\n\n"
            + "**CONSOLIDATED ROW.** The union of every measurement recorded "
            "since this strategy's last retraction, merged into one current "
            "record.\n\n"
            "WHY IT EXISTS. post_test.jsonl is append-only and readers take "
            "the LAST row. A run that measured one field — the KC4 "
            "decomposition appended 2026-08-26 — therefore became the "
            "strategy's current record, and every other measurement read as "
            "unmeasured. Nothing was lost from the file; it was invisible to "
            "anyone reading the current state.\n\n"
            "NOTHING IS INVENTED AND NOTHING CROSSES A RETRACTION. Fields "
            "measured only in a retracted run are absent here, because a "
            "retracted row is evidence of a defect rather than a "
            "measurement.\n\n"
            f"FIELD PROVENANCE — {provenance}.\n\n"
            # **THE GAPS TRAVEL, AND THE FIRST VERSION LOST THEM.** It carried
            # only the LAST live row's `stated_gaps`, so a single-field row
            # appended later replaced the coverage statement — "NOT MEASURED:
            # implementation_shortfall (...)" simply vanished, and a
            # consolidated record read as though nothing had been left
            # unmeasured. That is the same failure the whole field exists to
            # prevent: a run whose limitations are not stated reads as a
            # validated one.
            #
            # Caught by `test_backtested_is_not_one_thing`, which asserts
            # S023's notes still say what was NOT measured.
            + "PRIOR STATED GAPS, CARRIED FORWARD:\n"
            + "\n\n".join(
                g for g in dict.fromkeys(
                    (r.get("stated_gaps") or "").strip() for r in live) if g)
        )
        append(PostTestRecord(
            strategy_id=sid, run_id=f"{sid}-CONSOLIDATED-{on}",
            recorded_on=on, stated_gaps=gaps, measured=merged, **stamps))
        done += 1
        if done <= 6:
            print(f"  {sid:<7}{len(merged):>2} fields merged from "
                  f"{len(live)} live rows")

    print(f"\n  {done} strategies consolidated, {len(skipped)} skipped")
    from collections import Counter
    for why, n in Counter(skipped.values()).most_common():
        print(f"    {n:>4}  {why}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
