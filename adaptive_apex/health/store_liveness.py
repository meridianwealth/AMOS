"""I33 HC-SNAPSHOT-FRESH — has a store that is normally rewritten stopped
being rewritten?

THE GAP, NAMED BEFORE THE BUILD (R3). Liveness was asked of the stores the
component table is wired to, and of those only the row ledgers: a snapshot
store answered *"cadence not applicable to a versioned snapshot"* whatever
its age. The benchmark's first reading (ledger addendum 501) planted an
undated store that had not been refreshed for 35 days, three times, and the
nightly said nothing. In the absence of a check, every store no component
names — and every snapshot — could go stale unseen.

WHAT THIS DOES. Every `.json` and `.jsonl` under the data folders the loops
fill is looked at each night (the list is DERIVED; a store added tomorrow is
looked at tomorrow). A dated family — one file per day — is one store, as old
as its newest member. Each look goes through `AliveBaselines.observe`, so a
store earns a deadline the same way a wired ledger does: from the measured
spacing between its own rewrites, never from a number written here. A store
is judged only once it has been seen rewritten six times; until then, and for
a store that never changes (a signed record, a one-off probe), nothing is
claimed. One receipt names every store whose age is past its own limit.

Stores a component is already wired to are left to that component's own
question, so one stale store does not raise two alarms.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark planted into
three stores. This covers every store, by derivation.

LIMIT, STATED. A store first seen tonight needs six rewrites before it can be
judged — a week for a daily store. Until then a stall in it is not seen, and
the receipt counts how many stores are in that state.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import os
import re
from typing import Dict, List, Optional, Tuple

from .checkers.alive import PROVISIONAL_FLOOR, AliveBaselines
from .ledger import CheckReceipt
from .loop_stages import census_excludes, census_walks  # CL-414: the one exclusion

QUESTION_ID = "HC.store_liveness"
STAGE_PREFIX = "store:"
_DATED = re.compile(r"^(?P<pre>.*?)\d{4}-\d{2}-\d{2}(?P<post>.*)$")


def stores(root: str = ".") -> Dict[str, List[str]]:
    """stage -> the files that make it up (one, or a dated family's)."""
    data = os.path.join(root, "data")
    out: Dict[str, List[str]] = {}
    if not os.path.isdir(data):
        return out
    for folder in sorted(os.listdir(data)):
        base = os.path.join(data, folder)
        if not census_walks(folder) or not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if not name.endswith((".json", ".jsonl")):
                continue
            if census_excludes(f"data/{folder}/{name}"):
                continue
            m = _DATED.match(name)
            key = f"{m.group('pre')}*{m.group('post')}" if m else name
            out.setdefault(f"{STAGE_PREFIX}data/{folder}/{key}", []).append(
                os.path.join(base, name))
    return out


def _wired(root: str) -> set:
    """Stores a component's own liveness question already covers."""
    from .monitors import WIRINGS

    out = set()
    for w in WIRINGS.values():
        if w.artifact:
            out.add(STAGE_PREFIX + w.artifact.replace("\\", "/"))
    return out


def store_liveness_receipt(run_on: str, now: float, root: str = ".",
                           health_root: Optional[str] = None,
                           read_only: bool = False, shadow: bool = False
                           ) -> Tuple[CheckReceipt, List[dict]]:
    """``shadow``: the detector gate has not adopted this question (see
    `detector_changes.py`). It still looks and still learns, and what would
    have been an alarm is reported as a measurement, not raised."""
    health_root = health_root or os.path.join(root, "data", "health")
    alive = AliveBaselines(root=health_root, read_only=read_only)
    wired = _wired(root)
    late: List[dict] = []
    judged = unmeasured = looked = 0
    for stage, files in sorted(stores(root).items()):
        if stage in wired:
            continue
        try:
            newest = max(os.path.getmtime(f) for f in files)
        except OSError:
            continue
        looked += 1
        age = (now - newest) / 86400.0
        alive.observe(stage, age, now, on=run_on, persist=False)
        deadline = alive.deadline(stage)
        if deadline is None:
            unmeasured += 1
            continue
        judged += 1
        if age > deadline:
            late.append({"store": stage[len(STAGE_PREFIX):], "age": age,
                         "deadline": deadline,
                         "rewrites": len(alive.samples.get(stage, []))})
    alive.flush()
    if late:
        shown = "; ".join(
            f"{s['store']}: {s['age']:.1f}d since it was last written, against "
            f"a limit of {s['deadline']:.1f}d from its own {s['rewrites']} "
            "rewrites" for s in late[:6])
        more = f" (+{len(late) - 6} more)" if len(late) > 6 else ""
        outcome, detail = "AMBER", (
            f"{len(late)} store(s) have stopped being rewritten: {shown}{more}")
    elif looked == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no store found under data/"
    elif judged == 0:
        outcome, detail = "SKIPPED", (
            f"UNMEASURED — {unmeasured} stores looked at and none has been "
            f"seen rewritten {PROVISIONAL_FLOOR} times yet; measuring, not "
            "passing")
    else:
        outcome, detail = "GREEN", (
            f"{judged} stores judged on their own refresh spacing, none late; "
            f"{unmeasured} not judged (fewer than {PROVISIONAL_FLOOR} rewrites "
            "seen — new tonight, or a store that does not change)")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="ALIVE", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{looked} stores under data/ no component is wired to"
                    + ("; shadow" if shadow else ""),
        detail=detail), late
