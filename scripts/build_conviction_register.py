"""Build the conviction test order over ALL 244 strategies, and freeze it.

Ruled by Hussain, 2026-08-24: every strategy in the library is tested in
descending conviction order, and the exercise is recorded so conviction can be
checked against outcome.

**THE ORDER IS WRITTEN ONCE AND COMMITTED.** Rebuilding it after outcomes are
known would let the ranking be re-derived to fit them, which is the failure
the register exists to prevent. `--rebuild` refuses unless the file is absent.

Usage:
    python scripts/build_conviction_register.py --registered-on 2026-08-24
    python scripts/build_conviction_register.py --status
    python scripts/build_conviction_register.py --next 15
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from adaptive_apex.research import strategy_library as sl  # noqa: E402
from adaptive_apex.research.conviction_calibration import (  # noqa: E402
    CalibrationRegister, Entry, Outcome, parse_conviction,
)

REGISTER = REPO_ROOT / "data" / "conviction_register.json"

RULING = ("Hussain, 2026-08-24: every strategy in the library is tested in "
          "descending conviction order, and the whole exercise is recorded so "
          "that conviction can be checked against outcome.")

#: **THE SEVEN ALREADY KNOWN, and why each is flagged.** These were tested
#: before the register existed, so they cannot test a prediction the register
#: had not yet made. They are also not a random seven: they are the ones that
#: happened to carry a ruled instrument cell.
ALREADY_KNOWN = {
    "S076":  (Outcome.KILL, "KC1 0.456 vs 1.25x floor, per-asset all fail"),
    "S096":  (Outcome.KILL, "KC1 0.946 vs 1.25x floor"),
    "MAF04": (Outcome.KILL, "KC1 0.116 vs 1.25x floor"),
    "S023":  (Outcome.KILL, "KC1 0.273, KC2/KC3/KC4 all fail"),
    "S207":  (Outcome.PASS, "KC1 1.536x PASS, SPA p=0.0112, PBO 17.9% — "
                            "KC2/KC3/KC5 unevaluated, no trade ledger"),
    "S054":  (Outcome.NOT_SCOREABLE,
              "3 crisis episodes in 13.9 years against a floor of 5"),
    "MAF05": (Outcome.RETRACTED,
              "ran S096's rule; byte-identical results for two strategies"),
}


def reason_for(strategy) -> str:
    """Why this one is not tested YET. Never blank — see `Entry`."""
    verdict = str(strategy.verdict or "").strip().lower()
    if verdict.startswith("reject"):
        return "panel verdict REJECT"
    if not strategy.instruments_ruled:
        return ("no ruled instrument cell"
                if verdict.startswith("slot")
                else "verdict is `review`; no ruled instrument cell")
    return "queued, not yet run"


def build(registered_on: str) -> CalibrationRegister:
    entries = []
    for s in sl.strategies():
        shown, raw = parse_conviction(s.conviction)
        known = s.strategy_id in ALREADY_KNOWN
        outcome, note = ALREADY_KNOWN.get(
            s.strategy_id, (Outcome.NOT_TESTED, ""))
        entries.append(Entry(
            strategy_id=s.strategy_id, conviction=shown, conviction_raw=raw,
            outcome=outcome, note=note,
            reason="" if known else reason_for(s),
            known_at_registration=known))
    return CalibrationRegister(entries, registered_on=registered_on,
                               ruling=RULING)


def save(reg: CalibrationRegister) -> None:
    REGISTER.parent.mkdir(parents=True, exist_ok=True)
    REGISTER.write_text(json.dumps({
        "registered_on": reg.registered_on,
        "ruling": reg.ruling,
        "entries": [{
            "strategy_id": e.strategy_id, "test_rank": e.test_rank,
            "conviction": e.conviction, "conviction_raw": e.conviction_raw,
            "outcome": e.outcome.value, "reason": e.reason, "note": e.note,
            "known_at_registration": e.known_at_registration,
        } for e in reg.entries],
    }, indent=1), encoding="utf-8")


def load() -> CalibrationRegister:
    d = json.loads(REGISTER.read_text(encoding="utf-8"))
    entries = [Entry(strategy_id=r["strategy_id"], conviction=r["conviction"],
                     conviction_raw=r["conviction_raw"],
                     outcome=Outcome(r["outcome"]), reason=r["reason"],
                     note=r["note"],
                     known_at_registration=r["known_at_registration"])
               for r in d["entries"]]
    return CalibrationRegister(entries, registered_on=d["registered_on"],
                               ruling=d["ruling"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registered-on")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--next", type=int, default=0)
    args = ap.parse_args()

    if args.registered_on:
        if REGISTER.exists():
            print(f"REFUSED: {REGISTER.name} already exists. Rebuilding the "
                  "order after outcomes are known would let the ranking be "
                  "re-derived to fit them — the exact failure this register "
                  "prevents. Delete it deliberately if that is intended.")
            return 1
        reg = build(args.registered_on)
        save(reg)
        print(f"registered {len(reg)} strategies on {args.registered_on}")
    else:
        reg = load()

    s = reg.summary()
    print(f"\nCONVICTION REGISTER — registered {s['registered_on']}")
    print(f"  strategies            {s['strategies']}")
    print(f"  by outcome            {s['by_outcome']}")
    print(f"  counting toward the calibration  "
          f"{s['counting_toward_calibration']}  "
          f"(needs 20 before a coefficient is reported)")
    b = s["selection_bias"]
    print(f"\n  SELECTION-BIAS CHECK — report this beside any calibration")
    print(f"    tested {b['tested_n']}  untested {b['untested_n']}  "
          f"known before registration {b['known_at_registration_n']}")
    print(f"    mean conviction, tested   {b['tested_mean_conviction']}")
    print(f"    mean conviction, untested {b['untested_mean_conviction']}")
    print(f"    why untested: {b['reasons']}")
    print(f"\n  spearman(displayed) {s['spearman_displayed']}   "
          f"spearman(raw) {s['spearman_raw']}")

    if args.next:
        print(f"\n  NEXT {args.next} IN THE RULED ORDER:")
        for e in reg.next_to_test(args.next):
            print(f"    #{e.test_rank:<4} {e.strategy_id:6} "
                  f"conv {e.conviction}  raw {e.conviction_raw}   "
                  f"[{e.reason}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
