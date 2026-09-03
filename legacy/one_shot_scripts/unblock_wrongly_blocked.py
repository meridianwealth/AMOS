"""Unblock four strategies whose blocker names data their rule never reads.

**WHY ONLY FOUR, WHEN THE AUDIT FLAGGED 25.**
`audit_data_blockers.py` tested whether a strategy's RESOLVED E9 reads only
prices. It does — for 25 of them. But E15a fills E9 from a family convention
where the spec is silent, so that test measured THE CONVENTION, not the
strategy. S193 is post-earnings drift; its E9 reads `rank on trailing return`
because the convention supplied that, and PEAD still needs earnings dates the
estate does not hold. Its blocker was right.

That is the same trap three audits have now fallen into on the same day:
reading a field that records what the framework filled in rather than what the
strategy asked for. Recorded here rather than quietly corrected, because the
next audit will be tempted the same way.

**THE FOUR THAT SURVIVE INSPECTION.** For each, the convention-filled rule is
a FAIR REPRESENTATION of what the strategy describes, not a substitute for it:

    MAF02  'require MA slope/direction up before entering'
           -> close > SMA(N). That IS the rule; nothing is approximated.
    MAF03  'MA envelope/band breakout — price clears MA +/- band'
           -> Donchian channel breakout. Band and channel are different
              constructions of one idea: price clearing a recent boundary.
              An APPROXIMATION, and stated as one.
    S064   'Darvas box breakout — buy as price clears the top of a
            consolidation box'
           -> Donchian. A Darvas box IS a consolidation range; clearing its
              top IS an N-bar high.
    S169   '52-week-high momentum — long names near their highs'
           -> rank on trailing return, skipping the most recent month.
              An APPROXIMATION: proximity-to-high and trailing return are
              correlated but not the same statistic. Stated.

**EXCLUDED DELIBERATELY.** S208, 'rounding-bottom (saucer) accumulation', maps
to Donchian in its E9. A saucer is a SHAPE — a gradual curved base — and a
channel breakout detects no shape at all. Testing it as Donchian would test
something else, which is MAF05's ruling. It stays blocked.

DETERMINISM: no clock, no randomness.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"

UNBLOCK = {
    "MAF02": ("EXACT. The strategy is 'require MA slope/direction up before "
              "entering' and the resolved rule is `close > SMA(N)`, which is "
              "that rule. The blocker said 'fundamentals'; no fundamental "
              "datum appears anywhere in the specification.", None),
    "MAF03": ("APPROXIMATION, STATED. 'MA envelope/band breakout' resolves to "
              "a Donchian channel breakout. Both are 'price clears a recent "
              "boundary'; an envelope is built from a moving average plus a "
              "band and a channel from an N-bar extreme, so the boundary is "
              "computed differently. The blocker said 'fundamentals' and the "
              "rule reads no fundamentals.",
              "tested as a Donchian channel breakout, not as an MA envelope; "
              "the boundary is computed from an N-bar extreme rather than "
              "from a moving average plus a band"),
    "S064": ("FAIR. A Darvas box is a consolidation range and the entry is "
             "price clearing its top, which is an N-bar high — the Donchian "
             "rule. The blocker said 'on-chain / crypto-alt'; the strategy is "
             "a 1950s equity chart technique and reads no chain data.",
             "box boundaries are taken as an N-bar extreme rather than by "
             "Darvas's own box-formation rules, which require a volume "
             "confirmation the estate does not hold"),
    "S169": ("APPROXIMATION, STATED. '52-week-high momentum, long names near "
             "their highs' resolves to ranking on trailing return with the "
             "one-month skip. Proximity-to-high and trailing return are "
             "correlated and are not the same statistic. The blocker said "
             "'options'; no option datum appears in the specification.",
             "ranked on trailing return rather than on distance from the "
             "52-week high; the two are correlated but a name can rank high "
             "on one and not the other"),
}


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}
    missing = sorted(set(UNBLOCK) - set(by))
    if missing:
        print(f"ABORT: {missing} not in the specification file")
        return 1

    for sid, (why, approximation) in sorted(UNBLOCK.items()):
        s = by[sid]
        old = s.get("data_blocker")
        s["unblocked_2026_08_25"] = {
            "was_blocked_on": old,
            "why": why,
            "tested_as_approximation": approximation,
        }
        s["data_verdict"] = "RUNNABLE"
        s["data_blocker"] = ""
        mark = "EXACT" if approximation is None else "APPROXIMATION"
        print(f"  {sid:<7}{mark:<15}was blocked on {old!r}")
        if approximation:
            print(f"          stated gap: {approximation[:96]}")

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"\n  {len(UNBLOCK)} unblocked. S208 stays blocked: a rounding "
          "bottom is a SHAPE and\n  a channel breakout detects no shape, so "
          "testing it as Donchian would test\n  something else.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
