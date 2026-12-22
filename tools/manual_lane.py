r"""MANUAL LANE — write a PIN, PARK or LIFT on the fabric's manual lane, on Hussain's recorded word.

    py -3.14 tools/manual_lane.py pin|park|lift PATCH --reason "one line" --by ADD-N|R-...-n --on YYYY-MM-DD
                                  [--at ISO-TIMESTAMP] [--ledger PATH] [--root PATH]

F327 / CL-1409, R-CL1409-1 — PROVISIONAL (option O2R, research/R-CL1409-1-lane-writer.md, gate
scripts/mc_r_cl1409_1_lane_writer.py GREEN against pre-registration 8cd8fa6b). Built while the ruling is
asked of Hussain; it is inert without him, because it writes nothing unless his ruling is on the record.

THE GAP, NAMED (R3). P-R29 / C-G12: "let Hussain PIN or PARK a patch at any time, logged with a one-line
reason and shown on the table". The reader existed (`emission.manual_lane_state`) and the table showed the
lane (a5c0b858), but nothing wrote a lane row (0 in 160,692 ledger rows); a hand-typed row refuses the
WHOLE ledger (measured), and every session and loop runs as one Windows account, so a tool alone cannot
tell his act from a session's.

WHAT IT DOES. A row is written only when ALL hold:
  1. `--by` resolves, through `adopt_authority.resolve` (the reader that decides who may adopt; no second
     reader), against the COMMITTED ledger of `--root` to a ruling by Hussain WITH his quoted words, whose
     addendum names PATCH (passed where `resolve` takes a release id);
  2. that addendum also names the ACT (pin / park / lift, or its past tense; unpin and unpark for lift);
  3. the authority has not already written a row for the same patch and act (one use: a bound approval
     can still be replayed later, in-toto spec 1.5.2);
  4. a LIFT has a PIN or PARK in force to lift;
  5. the reason is one non-blank line.
The row is a `FabricEntry` appended by `FabricLedger.append` (validation, locked append): the reason in
`reason`, the authority (token, addendum, his words, the act word) in `findings`, which the table's lane
block shows. Dates are supplied (`--on`, `--at`), never read from a clock.

WHAT IT DOES NOT DO. A session that writes a forged RULED addendum and commits it can authorise a row:
`adopt_authority`'s ruled known gap, detected, not prevented. The phone-ticket store (`RT-n`) is not read:
it does not exist on the live tree (step 1), so his word reaches this tool as a ledger addendum.
Exit 0 written, 2 refused.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance.adopt_authority import committed_ledger, resolve, ruled_index  # noqa: E402
from adaptive_apex.prospecting.emission import manual_lane_state  # noqa: E402
from adaptive_apex.prospecting.fabric_ledger import (FabricEntry, FabricEvent,  # noqa: E402
                                                     FabricLedger)

ACTS = {"pin": FabricEvent.PIN, "park": FabricEvent.PARK, "lift": FabricEvent.LIFT}
#: the words that name each act in a ruling (chosen a priori from the act names and their past tense)
ACT_WORDS = {"pin": r"\bpin(?:ned|s)?\b", "park": r"\bpark(?:ed|s)?\b",
             "lift": r"\b(?:lift(?:ed|s)?|unpin(?:ned)?|unpark(?:ed)?)\b"}
LEDGER_REL = Path("data") / "prospecting" / "fabric_ledger.jsonl"


@dataclass(frozen=True)
class Outcome:
    written: bool
    reason: str
    entry_id: str = ""


def _authority_tag(token: str) -> str:
    return f"authority {token} "


def write_lane(*, act: str, patch: str, reason: str, by: str, on: str, ledger_path,
               ledger_text, at: str = "") -> Outcome:
    """Write one lane row if, and only if, every condition in the module docstring holds."""
    act = (act or "").strip().lower()
    if act not in ACTS:
        return Outcome(False, f"act {act!r} is not one of {sorted(ACTS)}")
    patch = (patch or "").strip()
    if not patch:
        return Outcome(False, "no patch named")
    line = (reason or "").strip()
    if not line or "\n" in line:
        return Outcome(False, "the reason must be one non-blank line (P-R29)")
    token = (by or "").strip()
    auth = resolve(token, ledger_text=ledger_text, release_id=patch, commit="")
    if not auth.ok:
        why = auth.reason.replace("this release", "this patch").replace(f"release {patch}", f"patch {patch}")
        return Outcome(False, f"--by {token!r} is {auth.status}: {why}")
    blocks = ruled_index(ledger_text)[0] if ledger_text else {}
    block = blocks.get(auth.addendum, "") if auth.addendum is not None else ""
    m = re.search(ACT_WORDS[act], block, re.I)
    if not m:
        return Outcome(False, f"addendum {auth.addendum} names {patch} but not the act {act!r}: a ruling for "
                              "one act on a patch authorises no other")
    ledger_path = Path(ledger_path)
    tag = _authority_tag(token)
    for e in FabricLedger.read_all(ledger_path):
        if (e.event is ACTS[act] and e.patch_id == patch and (e.findings or "").startswith(tag)):
            return Outcome(False, f"{token} already wrote {e.entry_id} ({act} {patch}): one use per authority")
    if act == "lift" and patch not in manual_lane_state(ledger_path):
        return Outcome(False, f"nothing to lift: {patch} has no PIN or PARK in force")
    entry_id = f"lane-{on}-{act}-{patch}-{token}"
    entry = FabricEntry(
        entry_id=entry_id, event=ACTS[act], recorded_on=on, occurred_at=(at or on), patch_id=patch,
        reason=line,
        findings=(f"{tag}({auth.kind}, addendum {auth.addendum}, bound by {auth.bound_by} and the word "
                  f"'{m.group(0)}'): his words \"{auth.quote[:200]}\""))
    FabricLedger(ledger_path).append(entry)
    return Outcome(True, f"written {entry_id}", entry_id)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("act", choices=sorted(ACTS))
    ap.add_argument("patch")
    ap.add_argument("--reason", required=True)
    ap.add_argument("--by", required=True)
    ap.add_argument("--on", required=True, help="the date the row is recorded, ISO (never read from a clock)")
    ap.add_argument("--at", default="", help="the act's ISO timestamp; defaults to --on")
    ap.add_argument("--root", default=str(ROOT), help="the git root whose COMMITTED ledger is read")
    ap.add_argument("--ledger", default="", help="the fabric ledger; defaults to <root>/" + LEDGER_REL.as_posix())
    a = ap.parse_args(argv)
    text = committed_ledger(a.root)
    if text is None:
        print(f"REFUSED: the committed ledger of {a.root} could not be read (git did not answer)")
        return 2
    ledger = Path(a.ledger) if a.ledger else Path(a.root) / LEDGER_REL
    out = write_lane(act=a.act, patch=a.patch, reason=a.reason, by=a.by, on=a.on, ledger_path=ledger,
                     ledger_text=text, at=a.at)
    print(("WRITTEN: " if out.written else "REFUSED: ") + out.reason)
    return 0 if out.written else 2


if __name__ == "__main__":
    raise SystemExit(main())
