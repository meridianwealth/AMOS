"""T's three-point reading of an unexcused red (F347 / CL-1463, R-CL1463-1 RULED W3, ledger addendum 1905).

THE GAP (R3), named before the build. `handoff_check._check_tests` read one point in time, the tip a close runs at
(CL-861), and failed the close on every red there that no exact-node OPEN row owns (R-F91-7), whoever caused it.
Nothing read WHEN a red began relative to the fold: before the hand, inside the fold, or after the submit.
`red_cause` measured who did, and is barred from the verdict. Since 2026-12-14, 0 of 40 closes passed
(`research/R-CL1463-close-t-base-reading-four-steps.md` step 1).

THE RULING, as built (Hussain, 2026-12-23, "yes", addendum 1905):
  (1) each unexcused red (R-F91-7 applied first, unchanged) is re-run at the BASE, the code at the fold's hand with
      the vault at that commit, in a clean unlinked worktree; red there with the SAME failure reason is named as
      older than the fold, never blocking;
  (2) otherwise it is re-run at the SUBMITTED HEAD, and red there blocks;
  (3) green there is re-run once more; red blocks, and green twice is named as arrived after the submit, never
      blocking;
  (4) more reds than red_cause's MAX_REDS = 4 blocks, failing closed, as today;
  (5) every named red is carried on the verdict to CL-1457's draft route.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE. It names, on the close's own verdict, when each red began, with the
reading that says so, and prints each named red as one parseable line the close queue keeps on its record, where
CL-1457's drafter counts it as a close's reading of a standing red. Nothing is excused silently.

FAILS CLOSED. A point that cannot be read (no base commit, no submitted head, a probe that could not run) is never
read as green: at the base it only means "not older than the fold", and at the submitted head it blocks.

PURE: no clock, no git, no store. The probes are passed in (`red_cause_probe.reason_probe`).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance.red_cause import ABSENT, MAX_REDS

#: the two readings a named red carries (`handoff_check.READING_WORDS` words them)
OLDER = "OLDER_THAN_FOLD"
AFTER = "AFTER_SUBMIT"
NAMED_PREFIX = "NAMED RED "

#: a probe's answer: (state, pytest's reason). state is True (red), False (green), None (could not run) or ABSENT.
Reading = Tuple[object, str]


@dataclass
class Verdict:
    blocking: List[str] = field(default_factory=list)
    #: node -> {"reading": OLDER | AFTER, "detail": words}
    named: Dict[str, dict] = field(default_factory=dict)
    #: node -> why it blocks, in words
    why: Dict[str, str] = field(default_factory=dict)
    over_cap: bool = False


_HEX = re.compile(r"0x[0-9a-fA-F]+")
_SPACE = re.compile(r"\s+")


def normalise(reason: Optional[str], roots: Sequence[str] = ()) -> str:
    """A failure reason with only what differs between two trees of one commit masked: each tree root given (both
    slash forms, any case), object addresses, and runs of whitespace. Nothing else is masked, so a different
    assertion, exception or message stays different (Chromium's "a different status, don't ignore it")."""
    s = str(reason or "")
    for r in sorted({str(x) for x in roots if x}, key=len, reverse=True):
        for form in {r, r.replace("\\", "/"), r.replace("/", "\\")}:
            s = re.sub(re.escape(form), "<tree>", s, flags=re.IGNORECASE)
    s = _HEX.sub("0x?", s)
    return _SPACE.sub(" ", s).strip()


def same_reason(a: Optional[str], b: Optional[str]) -> bool:
    """Both reasons recorded and equal once normalised. An unrecorded reason is never the same as anything."""
    na, nb = normalise(a), normalise(b)
    return bool(na) and bool(nb) and na == nb


def judge(reds: Sequence[str], *, reasons: Mapping[str, str],
          at_base: Optional[Callable[[str], Reading]],
          at_submit: Optional[Callable[[str], Reading]],
          cap: int = MAX_REDS) -> Verdict:
    """W3 over the unexcused reds of one close. `reasons` are the reds' reasons at the run, already normalised by
    the caller; the probes return reasons normalised the same way. `at_base` None: the base cannot be read (step 1
    names nothing). `at_submit` None: the submitted head is unknown, so every red not older than the fold blocks."""
    v = Verdict()
    reds = list(reds)
    if len(reds) > cap:
        v.over_cap = True
        v.blocking = reds
        for n in reds:
            v.why[n] = f"more than {cap} unexcused reds (red_cause's MAX_REDS): not read at three points, fails closed"
        return v
    for n in reds:
        base_state, base_reason = at_base(n) if at_base is not None else (None, "")
        if base_state is True and same_reason(base_reason, reasons.get(n)):
            v.named[n] = {"reading": OLDER,
                          "detail": "red at the fold's base with the same failure reason"}
            continue
        if at_submit is None:
            v.blocking.append(n)
            v.why[n] = "the submitted head is not known, so it is not read there: fails closed"
            continue
        s1, _r1 = at_submit(n)
        if s1 == ABSENT:
            v.named[n] = {"reading": AFTER, "detail": "the test does not exist at the submitted head"}
            continue
        if s1 is not False:
            v.blocking.append(n)
            v.why[n] = ("red at the submitted head" if s1 is True
                        else "could not be run at the submitted head: fails closed")
            continue
        s2, _r2 = at_submit(n)
        if s2 is False:
            v.named[n] = {"reading": AFTER, "detail": "green twice at the submitted head"}
            continue
        v.blocking.append(n)
        v.why[n] = ("green, then red on the second run at the submitted head" if s2 is True
                    else "green, then could not be run again at the submitted head: fails closed")
    return v


def line(node: str, reading: str, detail: str) -> str:
    """One named red, as the close prints it for the queue's record (CL-1457's drafter reads it there)."""
    return NAMED_PREFIX + json.dumps({"red": node, "reading": reading, "detail": detail}, sort_keys=True)


def parse(text: str) -> List[dict]:
    """Every named red a close printed, in order; a torn line is skipped, never guessed."""
    out = []
    for ln in (text or "").splitlines():
        if ln.startswith(NAMED_PREFIX):
            try:
                d = json.loads(ln[len(NAMED_PREFIX):])
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("red"):
                out.append(d)
    return out
