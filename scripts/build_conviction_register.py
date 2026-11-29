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


def save(reg: CalibrationRegister, *, touched: set | None = None) -> None:
    """Write the register, MERGING over whatever is on disk now.

    **THE DEFECT THIS FIXES — a lost update, observed 2026-08-25.** A
    `run_specifications` pass loads the register at start, runs for forty
    minutes, and saves at the end. Anything recorded by another process in
    between was silently overwritten by the runner's stale snapshot. Six
    Sharia screening dispositions — S105, S133, S175, S201 and two more —
    reverted to NOT_TESTED with their pre-screening reasons, and the only
    reason it was caught is that a count came out at 3 where 7 was expected.

    A count that comes out wrong is luck. The next one might not.

    **THE MERGE RULE.** An entry the caller did not touch is taken from DISK,
    not from the caller's snapshot. `touched` names what this caller actually
    changed; where it is None, every entry whose outcome differs from the
    on-disk value is treated as touched, which is the conservative reading for
    callers that have not been updated yet.
    """
    REGISTER.parent.mkdir(parents=True, exist_ok=True)
    on_disk = {}
    if REGISTER.exists():
        try:
            on_disk = {r["strategy_id"]: r for r in
                       json.loads(REGISTER.read_text(encoding="utf-8"))["entries"]}
        except Exception:  # noqa: BLE001 — a corrupt file must not lose the run
            on_disk = {}

    merged = []
    for e in reg.entries:
        disk = on_disk.get(e.strategy_id)
        mine = {
            "strategy_id": e.strategy_id, "test_rank": e.test_rank,
            "conviction": e.conviction, "conviction_raw": e.conviction_raw,
            "outcome": e.outcome.value, "reason": e.reason, "note": e.note,
            "known_at_registration": e.known_at_registration,
        }
        if disk is None:
            merged.append(mine)
            continue
        if touched is not None:
            merged.append(mine if e.strategy_id in touched else disk)
            continue
        # **NO `touched` SUPPLIED: COMPARE AGAINST WHAT THIS CALLER LOADED.**
        #
        # The first attempt compared `mine` against DISK and wrote `mine`
        # wherever they differed. That is backwards, and its own test caught
        # it: a difference between my snapshot and disk means EITHER I changed
        # the entry OR somebody else did, and comparing the two cannot tell
        # those apart. It reverted exactly the concurrent write it was built
        # to protect.
        #
        # `load()` stamps the snapshot on the register, so "did I change
        # this?" is answerable without asking the caller to track it.
        loaded = getattr(reg, "_loaded_snapshot", None)
        was = (loaded or {}).get(e.strategy_id)
        if was is None:
            merged.append(mine)
        elif (mine["outcome"], mine["note"], mine["reason"]) != was:
            merged.append(mine)          # I changed it — mine wins
        else:
            merged.append(disk)          # I did not — whatever is on disk wins

    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(REGISTER, json.dumps({
        "registered_on": reg.registered_on,
        "ruling": reg.ruling,
        "entries": merged,
    }, indent=1), encoding="utf-8")


def _save_wholesale(reg: CalibrationRegister) -> None:
    """The old unconditional write. Kept only so the merge above can be
    compared against it in a test."""
    REGISTER.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(REGISTER, json.dumps({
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
    reg = CalibrationRegister(entries, registered_on=d["registered_on"],
                              ruling=d["ruling"])
    # **THE SNAPSHOT AT LOAD TIME**, so `save` can answer "did THIS caller
    # change this entry?" without the caller having to track it. Without it,
    # save can only compare its own state against disk, and that cannot
    # distinguish a change this process made from one another process made —
    # which is how the first version of the merge reverted the very writes it
    # existed to protect.
    reg._loaded_snapshot = {r["strategy_id"]:
                            (r["outcome"], r["note"], r["reason"])
                            for r in d["entries"]}
    return reg


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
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
