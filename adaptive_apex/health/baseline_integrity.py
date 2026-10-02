"""I04 HC-BASELINE-PURGE — is every sample in the liveness baselines an
observation of the estate?

THE GAP, NAMED BEFORE THE BUILD (R3). The ALIVE deadlines are control limits
over `alive_baselines.json` (H16: measured, never invented). Nothing checked
that what was measured was the estate. Found 2026-10-02 (ledger addendum 496),
in the live file:

* a whole stage, `drill.stage`, 681 samples — the self-test's own synthetic
  baseline, recorded into the live root every night;
* in `c48.lineage.jsonl`, 27 of 56 samples between 93 and 117 DAYS, written
  by a test that opened a context on the live root with a 2027 clock. The
  store's first row is dated 2026-09-03, so on the day they were found it had
  existed for 29 days. The truth layer's deadline read 321.66 days.

In the absence of a check the checker treated both as measurements, and a
stage whose deadline is 321 days cannot alarm.

WHAT THIS DOES. Two rules, both about what a sample can be, neither a
threshold on what it should be:

1. FOREIGN STAGE. The nightly records three kinds of stage and no other: a
   component's store (`c<NN>.<store file>`), a standing loop (`<loop>.loop`)
   and, since I33, a store no component is wired to (`store:data/...`). A
   stage named anything else was not recorded by the nightly.
2. IMPOSSIBLE AGE. An age is how long ago a store was last written. It cannot
   exceed how long the store has existed, and the store says when it began:
   the date on its own first row. A sample above that lifetime is not an
   observation of that store. A store whose first row carries no date is not
   judged, and is counted as not judged.

`audit` returns what breaks either rule; `purged` returns the samples without
them; `integrity_receipt` is the nightly's question, so a recurrence from any
source — not only a test, which the write boundary (I02) now stops — is
reported the night it happens. The one-time removal is
`scripts/purge_baseline_nonobservations.py`.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The check was "remove the 708
samples found". The rules name them without a list, so they also name the
next ones.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
from typing import Callable, Dict, List, Optional, Sequence

from .checkers.alive import BASELINE_BASENAME
from .ledger import CheckReceipt

QUESTION_ID = "HC.baseline_integrity"

#: The two stage forms the nightly records (`alive_monitor` in monitors.py;
#: `LOOP_LEDGERS` in scripts/run_health_checker.py).
_COMPONENT_STAGE = re.compile(r"^c(\d{2})\.(.+)$")
_LOOP_STAGE = re.compile(r"^[a-z_]+\.loop$|^store:data/.+$")

_ISO = re.compile(r"(?<!\d)(20\d{2})-(\d{2})-(\d{2})(?!\d)")
_TICK = re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)")

#: Slack on the lifetime bound, in days: a first row is dated by day, and a
#: run on the same day can read an age a fraction past it.
LIFETIME_SLACK_DAYS = 1.0


def first_row_day(path: str) -> Optional[str]:
    """The earliest calendar date on a store's FIRST row, or None when the
    row carries none (or the store is not a row store)."""
    if not path.endswith(".jsonl") or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
    except OSError:
        return None
    days = []
    for pat in (_ISO, _TICK):
        for y, m, d in pat.findall(first):
            try:
                days.append(_dt.date(int(y), int(m), int(d)).isoformat())
            except ValueError:
                pass
    return min(days) if days else None


def audit(samples: Dict[str, Sequence[float]], run_on: str,
          store_of: Callable[[str], Optional[str]]) -> List[dict]:
    """What in ``samples`` is not an observation of the estate.

    ``store_of(stage)`` gives the path of the store a component stage
    watches, or None when it cannot be resolved (then the stage is not
    judged on age)."""
    out: List[dict] = []
    today = _dt.date.fromisoformat(run_on)
    for stage in sorted(samples):
        xs = list(samples[stage])
        m = _COMPONENT_STAGE.match(stage)
        if not m and not _LOOP_STAGE.match(stage):
            out.append({"stage": stage, "kind": "foreign-stage",
                        "count": len(xs), "indexes": list(range(len(xs))),
                        "why": "not a stage name the nightly records "
                               "(c<NN>.<store>, <loop>.loop or store:data/...)"})
            continue
        if not m:
            continue
        path = store_of(stage)
        began = first_row_day(path) if path else None
        if began is None:
            continue
        lifetime = (today - _dt.date.fromisoformat(began)).days + LIFETIME_SLACK_DAYS
        bad = [i for i, x in enumerate(xs) if x > lifetime]
        if bad:
            out.append({"stage": stage, "kind": "impossible-age",
                        "count": len(bad), "indexes": bad,
                        "lifetime_days": lifetime, "store_began": began,
                        "min": min(xs[i] for i in bad),
                        "max": max(xs[i] for i in bad),
                        "why": f"an age above {lifetime:.0f} days: the store's "
                               f"first row is dated {began}"})
    return out


def judged_stages(samples: Dict[str, Sequence[float]],
                  store_of: Callable[[str], Optional[str]]) -> int:
    """How many component stages have a dated first row to be judged by."""
    n = 0
    for stage in samples:
        if _COMPONENT_STAGE.match(stage):
            path = store_of(stage)
            if path and first_row_day(path):
                n += 1
    return n


def purged(samples: Dict[str, Sequence[float]],
           problems: Sequence[dict]) -> Dict[str, List[float]]:
    drop: Dict[str, set] = {}
    for p in problems:
        drop.setdefault(p["stage"], set()).update(p["indexes"])
    out = {}
    for stage, xs in samples.items():
        keep = [x for i, x in enumerate(xs) if i not in drop.get(stage, ())]
        if keep:
            out[stage] = keep
    return out


def wiring_store_of(root: str = ".") -> Callable[[str], Optional[str]]:
    """Stage -> store path, from the monitors' own wiring table (derived,
    not listed here)."""
    from .monitors import WIRINGS, MonitorContext

    ctx = MonitorContext("1970-01-01", 0.0, root=root, read_only=True)

    def store_of(stage: str) -> Optional[str]:
        m = _COMPONENT_STAGE.match(stage)
        if not m:
            return None
        w = WIRINGS.get(int(m.group(1)))
        if w is None or not w.artifact:
            return None
        if os.path.basename(w.artifact) != m.group(2):
            return None
        return ctx.path(w.artifact)
    return store_of


def integrity_receipt(run_on: str, root: str = ".",
                      health_root: Optional[str] = None) -> CheckReceipt:
    health_root = health_root or os.path.join(root, "data", "health")
    path = os.path.join(health_root, BASELINE_BASENAME)
    if not os.path.exists(path):
        return CheckReceipt(
            run_on=run_on, checker="ALIVE", component_no=50,
            component_label="Harness itself", question_id=QUESTION_ID,
            outcome="SKIPPED", seed=None, inputs_note=f"artifact={path}",
            detail="UNMEASURED — no liveness baselines on disk yet")
    with open(path, encoding="utf-8") as fh:
        samples = json.load(fh)
    store_of = wiring_store_of(root)
    problems = audit(samples, run_on, store_of)
    total = sum(len(v) for v in samples.values())
    judged = judged_stages(samples, store_of)
    if problems:
        shown = "; ".join(f"{p['stage']}: {p['count']} sample(s), {p['why']}"
                          for p in problems[:6])
        outcome, detail = "AMBER", (
            f"{sum(p['count'] for p in problems)} of {total} baseline samples "
            f"are not observations of the estate — {shown}")
    else:
        outcome, detail = "GREEN", (
            f"{len(samples)} stages, {total} samples: no foreign stage, no "
            f"age above its store's lifetime ({judged} stages have a dated "
            "first row to be judged by)")
    return CheckReceipt(
        run_on=run_on, checker="ALIVE", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"artifact={path}; lifetime from each store's first row",
        detail=detail)
