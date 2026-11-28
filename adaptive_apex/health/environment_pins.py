"""F108 CR-ENVIRONMENT-PINS, the checker's half — is the CURRENT release
still running on the environment it was gated on, and does the interpreter
still hold the committed lock? (CL-379)

THE GAP, NAMED BEFORE THE BUILD (R3). The release tool now records the
interpreter and every installed distribution on the stamp at build and
refuses a plain adopt onto a moved environment (`tools/release.py`). That
reads the environment at TWO instants. Between adoptions the loops run for
days on one shared system interpreter, and a `pip install -U` by any session
on any of those days changes what they compute with no commit, no release and
no act the release tool sees. Without a standing question that change is
invisible until the next adopt, which may be weeks away.

WHAT THIS DOES. One receipt a night, `HC.release.environment`: the current
release's recorded environment against what its recorded interpreter reports
NOW (`release.environment_reading`, the release tool's own reader — one
implementation), and the same interpreter against the committed
`requirements.lock` the RELEASE carries (`environment.lock_reading`). AMBER when the release
recorded nothing (the live loops run on an environment nobody wrote down), or
when the interpreter or a LOCKED distribution moved, or when the lock is
broken; GREEN otherwise, naming any drift outside the lock; SKIPPED when no
release is current; ERROR when the interpreter cannot be asked.

WHAT IT DOES NOT DO. It refuses and restarts nothing and installs nothing. It
cannot see a native library a wheel loads from the system, or a file edited
inside site-packages under an unchanged version (the research note names both).
Born in SHADOW (H68): it measures and may not alarm until the detector gate
adopts it.
"""
from __future__ import annotations

import os
from typing import Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.release.environment"
COMPONENT = (50, "Harness itself")      # the estate's governance of its own build


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def reading_for(live: str, *, python: Optional[str] = None, now: Optional[dict] = None,
                lock_path: Optional[str] = None) -> Tuple[str, str, str]:
    """(outcome, inputs note, detail) for the live tree `live`. `python`,
    `now` (a snapshot) and `lock_path` are injectable for tests and gates."""
    from adaptive_apex.governance import environment as E
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import release as R
    state = LR.release_state(live) or {}
    cur = state.get("current")
    note = f"release state of {live}"
    if not cur:
        return "SKIPPED", note, "no release is current: nothing runs from a release to compare"
    root = LR.releases_dir(live) / cur
    # the RELEASE's own lock: the pins committed with the code the loops run
    lock_path = lock_path or os.path.join(str(root), E.LOCK_NAME)
    note += f"; the lock {lock_path}"
    st = LR.stamp(root)
    if st is None:
        # an estate copy carries the release STATE but not the release folders
        return "SKIPPED", note, f"the current release {cur} has no stamp at {root}: nothing to compare"
    rec = st.get(R.ENVIRONMENT_KEY)
    exe = python or ((rec or {}).get("interpreter") or {}).get("executable")
    try:
        snap = now if now is not None else E.snapshot(exe)
    except E.EnvironmentUnreadable as exc:
        return "ERROR", note, f"the interpreter {exe or '(this one)'} could not be asked: {str(exc)[:200]}"
    lock = E.read_lock(lock_path)
    lr = E.lock_reading(lock, snap)
    er = R.environment_reading(root, now=snap)
    it = snap.get("interpreter") or {}
    who = f"{it.get('implementation')} {it.get('version')} at {it.get('executable')}"
    parts = [f"release {cur}: {er.status} — {er.summary()}", f"lock: {lr.status} — {lr.summary()}",
             f"interpreter asked: {who}"]
    bad = []
    if er.status == E.UNRECORDED:
        bad.append("the current release recorded no environment")
    elif er.status == E.DRIFT and (er.interpreter_changed or er.in_lock()):
        bad.append("the interpreter or a locked distribution moved since the release was gated")
    if lr.status != E.HELD:
        bad.append(f"the lock reads {lr.status}")
    outcome = "AMBER" if bad else "GREEN"
    detail = ("; ".join(bad) + " || " if bad else "") + " || ".join(parts)
    return outcome, note, detail


def environment_receipt(run_on: str, live: str = ".", shadow: bool = False, **kw) -> CheckReceipt:
    try:
        outcome, note, detail = reading_for(os.path.abspath(live), **kw)
    except Exception as exc:                     # a question never takes the nightly down
        return _receipt(run_on, "ERROR", "release state", f"{type(exc).__name__}: {str(exc)[:200]}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)
