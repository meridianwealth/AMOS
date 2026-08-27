"""Act on the screen: kill the interest-bearing, unblock the clean.

**RULED BY HUSSAIN, 2026-08-25**, on the outcome of
`fetch_and_screen_named_instruments.py`.

THE KILLS ARE NOT PERFORMANCE KILLS
====================================
S105, S133, S175 and S201 are not killed for failing a criterion. They are
killed because the instrument each one requires is **interest-bearing by
construction**, and AMOS is a Sharia-SCREENED system. There is no ratio screen
to apply and no data purchase that changes it: a Treasury Inflation-Protected
Security pays a coupon, a municipal bond pays a coupon, a floating-rate note's
coupon resets to a benchmark rate. The return IS the interest.

S175 is the sharpest of the four — its stated edge is the TAX TREATMENT of
municipal interest, so the thing that makes it attractive is the thing that
rules it out.

**RECORDED AS A DISTINCT OUTCOME.** These did not fail KC1 through KC5; they
were never eligible to be scored. Marking them KILL beside 64 strategies that
died on evidence would misstate why, and the conviction calibration reads
these outcomes — an ineligible instrument is not a failed hypothesis and must
not count as one when the calibration asks whether conviction predicted
success.

THE UNBLOCKS CARRY A SCREENED RECORD, NOT A COMPLIANT ONE
==========================================================
CPER, PPLT and PALL are structurally clean: physical or futures commodity
exposure, no interest income, no issuer debt. Each gets an eligibility record
at `Status.CONDITIONAL` / `Evidence.S4` with `ruling_authority=None` — the
same shape as the existing ISUS and SPUS records, and exactly what the
2026-07-30 screened/compliant amendment says engineering may produce.

**ONE STATED GAP.** CPER holds FUTURES, and the roll raises a gharar question
this structural screen does not decide. PPLT and PALL hold allocated metal and
do not. Carried on CPER's record rather than left for someone to notice.

DETERMINISM: no clock in the decision path; `as_of` threaded in.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research.conviction_calibration import Outcome  # noqa: E402
from adaptive_apex.research.post_test_record import (  # noqa: E402
    PostTestRecord, append,
)
from scripts.build_conviction_register import load, save  # noqa: E402

SPEC_FILE = REPO / "data" / "specifications" / "section_e_library_2026-08-25.json"
ON = "2026-08-25"

#: strategy -> (instrument, why the instrument is ineligible)
KILL = {
    "S105": ("FLOT", "floating-rate notes. The coupon RESETS TO A BENCHMARK "
             "RATE — the instrument is the interest. The strategy's own "
             "purpose, 'defend against rising rates', is a statement about "
             "how that interest behaves."),
    "S133": ("TIP", "inflation-linked Treasuries. A coupon paid on an "
             "inflation-adjusted principal is still a coupon."),
    "S201": ("TIP", "as S133 — the real-asset inflation hedge resolves to "
             "inflation-linked TREASURIES, a debt contract."),
    "S175": ("MUB", "municipal bonds, and the stated edge is the TAX "
             "TREATMENT OF THE INTEREST. The thing that makes the strategy "
             "attractive is the thing that rules it out."),
}

#: strategy -> the instrument now available and screened
UNBLOCK = {
    "S015": ["CPER"], "S048": ["CPER"], "S049": ["CPER", "GLD"],
    "S190": ["PPLT", "PALL"], "S191": ["PPLT", "PALL"],
}

SCREEN_NOTE = {
    "CPER": "United States Copper Index Fund — tracks a COPPER FUTURES index. "
            "No interest income, no issuer debt, no equity to ratio-screen. "
            "**STATED GAP: the futures ROLL raises a gharar question this "
            "structural screen does not decide.** Interim self-assessed (S4), "
            "not ratified by an appointed Sharia authority.",
    "PPLT": "abrdn Physical Platinum Shares — holds ALLOCATED PHYSICAL metal. "
            "No interest, no debt, no roll. Interim self-assessed (S4).",
    "PALL": "abrdn Physical Palladium Shares — holds ALLOCATED PHYSICAL "
            "metal. No interest, no debt, no roll. Interim self-assessed (S4).",
}


def main() -> int:
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    by = {s["strategy_id"]: s for s in doc["specifications"]}
    reg = load()

    print("KILLED — the instrument is interest-bearing by construction")
    for sid, (inst, why) in sorted(KILL.items()):
        gaps = (
            f"**INELIGIBLE INSTRUMENT, NOT A FAILED TEST.** This strategy "
            f"requires {inst}: {why}\n\n"
            "AMOS is Sharia-SCREENED. The return on this instrument IS "
            "interest, so no AAOIFI ratio screen applies — there is no equity "
            "to screen. No data purchase and no parameter change makes it "
            "eligible.\n\n"
            "**IT DID NOT FAIL KC1-KC5. It was never eligible to be scored.** "
            "Recorded as NOT_SCOREABLE rather than KILL so the conviction "
            "calibration does not read an ineligible instrument as a failed "
            "hypothesis.\n\n"
            "Screened 2026-08-25 by scripts/fetch_and_screen_named_"
            "instruments.py; ruled by Hussain the same day. Nothing here "
            "asserts Sharia-COMPLIANT: the ruling-authority field is empty "
            "and g1_cert gates that claim.")
        append(PostTestRecord(
            strategy_id=sid, run_id=f"{sid}-INELIGIBLE-INSTRUMENT-{ON}",
            recorded_on=ON, stated_gaps=gaps, measured={}))
        reg.record(sid, Outcome.NOT_SCOREABLE,
                   reason=f"INELIGIBLE INSTRUMENT — requires {inst}, which is "
                          "interest-bearing by construction. Not a failed "
                          "test; never eligible to be scored.")
        if sid in by:
            s = by[sid]
            s["data_verdict"] = "BLOCKED_DATA"
            s["data_blocker"] = (
                f"SHARIA SCREEN FAILS: requires {inst}. {why} Screened and "
                f"ruled {ON}.")
            s["sharia_screen_2026_08_25"] = {
                "instrument": inst, "verdict": "SCREEN_FAILS", "why": why}
        print(f"  {sid:<7}{inst:<7}{why[:74]}")

    print()
    print("UNBLOCKED — instrument fetched and structurally screened clean")
    for sid, inst in sorted(UNBLOCK.items()):
        if sid not in by:
            print(f"  {sid:<7}not in the specification file, skipped")
            continue
        s = by[sid]
        old = s["E_INSTRUMENT"].get("value")
        s["E_INSTRUMENT"]["superseded_screening_2026_08_25"] = {
            "was": old,
            "why": "the instrument the spec NAMES was fetched and screened; "
                   "the previous value was a class default or absent.",
        }
        s["E_INSTRUMENT"]["value"] = inst
        s["E_INSTRUMENT"]["precedence"] = "SPEC"
        s["E_INSTRUMENT"]["basis"] = (
            "the strategy names this instrument; fetched via EODHD "
            f"{ON} and structurally screened. "
            + " ".join(SCREEN_NOTE[t] for t in inst if t in SCREEN_NOTE))
        s["data_verdict"] = "RUNNABLE"
        s["data_blocker"] = ""
        reg.record(sid, Outcome.NOT_TESTED,
                   reason=f"UNBLOCKED {ON} — {'/'.join(inst)} fetched and "
                          "screened CONDITIONAL/S4; awaiting run")
        print(f"  {sid:<7}{str(old)[:16]:<18}-> {'/'.join(inst)}")

    SPEC_FILE.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    save(reg)
    from collections import Counter
    print()
    print("  register:", dict(Counter(e.outcome.name for e in load().entries)))
    print()
    print("  **NOTHING HERE ASSERTS SHARIA-COMPLIANT.** The three screened "
          "instruments\n  are CONDITIONAL at evidence tier S4, self-assessed, "
          "ruling_authority empty.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
