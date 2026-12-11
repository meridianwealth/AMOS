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

RETIRED ON PURPOSE (CL-723, F34, 2026-11-16, session A5; research note
`research/R-CL723-store-retirement.md`). THE GAP, NAMED: a store whose writer
a commit stopped ON PURPOSE was judged against the cadence it learned while
it was written, so it read as stalled forever, with nothing on the record to
say the stop was meant. Measured on the live estate the day it was built: the
in-tree `data/health/append_only_snapshots.json` (a one-time migration seed
since CL-167 moved the live copy out of tree) was named stalled in every
receipt from 2026-10-14 to 2026-11-12 (data/health/harness_ledger.jsonl,
read-only, in shadow, so never raised), and CL-719 had just stopped
`bg_regime_lag_live.json`, which carried a learned 2.1-day limit. One
standing alarm makes the receipt read the same on the night a real store
stops — the alarm-fatigue failure the check exists to avoid.

`RETIRED` is the record: one row per store, naming the commit that stopped
its writer and the ruling or build that did it. It is in git, so a
retirement is reviewed like the code that caused it. A row is IN FORCE only
from the first adopted release whose commit contains `by` — before that the
loops still run the old code and the store is judged as before, so a real
stall in the gap is still seen. Once in force the store is not judged and not
learned from, and is COUNTED in the receipt, never dropped silently. A
retired store written on a later day than its retirement took force is
named AMBER: the record says the writer stopped, the disk says it did not
(R4 clause (a)). Where no release record can be read, a retirement is
pending and the store is judged — the receipt says so.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The check needed two stores
quiet. This names each retirement's basis, takes effect only when the code
does, contradicts itself when the writer has not in fact stopped, and keeps
the retired stores in the count.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

from .checkers.alive import PROVISIONAL_FLOOR, AliveBaselines
from .ledger import CheckReceipt
from .loop_stages import census_excludes, census_walks  # CL-414: the one exclusion

QUESTION_ID = "HC.store_liveness"
STAGE_PREFIX = "store:"
_DATED = re.compile(r"^(?P<pre>.*?)\d{4}-\d{2}-\d{2}(?P<post>.*)$")


@dataclass(frozen=True)
class Retirement:
    """A store whose writer was stopped on purpose. `by` is the commit that
    stopped it; `basis` names the ruling or build that did; `reason` says
    why the store is kept on disk rather than removed."""
    by: str
    basis: str
    reason: str


#: CL-723: repo-relative store path (as `stores` keys it, without the
#: `store:` prefix) -> its retirement. Every row names a commit git knows and
#: a basis on the record (`tests/test_cl723_store_retirement.py` checks both).
RETIRED: Dict[str, Retirement] = {
    "data/loop_state/bg_regime_lag_live.json": Retirement(
        by="9e5049c7",
        basis="CL-719, ruled option (A) by Hussain, ledger 37c72257",
        reason="judge_survivor no longer calls class_dial, the store's only "
               "writer; the file is kept as the record of what the retired "
               "regime_lag door once read"),
    "data/loop_state/bg_regime_dials.json": Retirement(
        by="9e5049c7",
        basis="CL-719, ruled option (A) by Hussain, ledger 37c72257; CL-715 "
              "resolved by retirement",
        reason="_class_dial_measure, the only writer, is reached only through "
               "the retired class_dial; kept as the record of the class dials "
               "the retired door read (CL-724, f9f3313c, retired the "
               "re-judge's seed, which was its last reader)"),
    "data/health/append_only_snapshots.json": Retirement(
        by="5e303035",
        basis="F58 / CL-167, ruled 2026-10-12: the append-only monitor's "
              "baseline moved out of the tree",
        reason="AppendOnlyMonitor writes <git common dir>/amos-live-stores/"
               "<tree>/append_only; the in-tree file is read once, as the "
               "migration seed, and never written again"),
    # F130 / CL-1385: F28's hand-made regime-lag dial. It never had a writer;
    # its one code reader was the session class's seed in
    # `_class_dial_measure`, reached only through the class_dial 9e5049c7
    # retired. Health component 19 reads this row (monitors.c19 and Q19.P1)
    # so the dial is counted and not judged as a live input.
    "data/forward/regime_lag_dial.json": Retirement(
        by="9e5049c7",
        basis="CL-719, ruled option (A) by Hussain, ledger 37c72257: the "
              "regime-lag door scoped to regime-label consumers and the class "
              "dial retired with it",
        reason="hand-made 2026-08-28 under FILTERED-1 as F28's dial and the "
               "session class's seed; kept as the record of what the retired "
               "door assumed (research/R-CL1385-c19-retired-lag-dial.md)"),
}


def _git_ok(live: str, *args: str) -> bool:
    from adaptive_apex.governance.git_env import scrubbed
    try:
        return subprocess.run(["git", "-C", live, *args], env=scrubbed(),
                              capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def in_force_from(by: str, live: Optional[str] = None) -> Optional[str]:
    """The day (ISO) of the first adopted release whose commit contains
    `by`, or None: no release record, no such adoption yet, or git cannot
    say. None keeps the store judged, never silenced."""
    from adaptive_apex.governance import live_root as LR
    try:
        live = str(live or LR.live_root())
        history = LR.release_state(live).get("history", [])
    except Exception:                                   # noqa: BLE001
        return None
    for h in sorted((h for h in history if h.get("act") == "adopt"),
                    key=lambda h: h.get("on", "")):
        commit = h.get("commit")
        if commit and _git_ok(live, "merge-base", "--is-ancestor", by, commit):
            return h.get("on")
    return None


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


#: F211 / CL-780 (b), session A6, 2026-12-03 (research/R-CL780-2-panel-alarm-four-steps.md,
#: B4): stores judged by the ADOPTED ALIVE pass (`scripts/run_health_checker.py`
#: `alive_step`), not by this shadow pass. repo-relative path -> (component number, label).
#: THE GAP: the cross-asset panel was looked at only here, and this question is refused by
#: the detector gate (SHADOW, never raised), so a panel that stopped advancing under a live
#: loop alarmed nowhere. The stage key stays `store:<path>`, so the spacings this pass
#: learned carry over to the adopted one. One table, two readers: a store listed here is
#: left out below and judged there, so it never raises two alarms. Component 19 is CHOSEN A
#: PRIORI (the component the panel feeds; no component owns the regime loops); it labels
#: the receipt and decides nothing.
ADOPTED_STORES: Dict[str, Tuple[int, str]] = {
    "data/loop_state/cross_asset_panel.json": (19, "Regime detection"),
}


def _wired(root: str) -> set:
    """Stores a component's own liveness question already covers, and the
    stores the adopted ALIVE pass judges (`ADOPTED_STORES`)."""
    from .monitors import WIRINGS

    out = set()
    for w in WIRINGS.values():
        if w.artifact:
            out.add(STAGE_PREFIX + w.artifact.replace("\\", "/"))
    out.update(STAGE_PREFIX + rel for rel in ADOPTED_STORES)
    return out


def store_liveness_receipt(run_on: str, now: float, root: str = ".",
                           health_root: Optional[str] = None,
                           read_only: bool = False, shadow: bool = False,
                           retired: Optional[Dict[str, Retirement]] = None,
                           in_force: Optional[Callable[[str], Optional[str]]] = None,
                           ) -> Tuple[CheckReceipt, List[dict]]:
    """``shadow``: the detector gate has not adopted this question (see
    `detector_changes.py`). It still looks and still learns, and what would
    have been an alarm is reported as a measurement, not raised.

    ``retired`` (default `RETIRED`) and ``in_force`` (default
    `in_force_from`, a commit -> the day its retirement took force) are the
    CL-723 record and its clock; a test passes its own."""
    health_root = health_root or os.path.join(root, "data", "health")
    alive = AliveBaselines(root=health_root, read_only=read_only)
    wired = _wired(root)
    retired = RETIRED if retired is None else retired
    in_force = in_force or in_force_from
    forced: Dict[str, Optional[str]] = {}
    late: List[dict] = []
    rewritten: List[dict] = []
    judged = unmeasured = looked = 0
    held = pending = 0
    for stage, files in sorted(stores(root).items()):
        if stage in wired:
            continue
        try:
            newest = max(os.path.getmtime(f) for f in files)
        except OSError:
            continue
        looked += 1
        rel = stage[len(STAGE_PREFIX):]
        r = retired.get(rel)
        if r is not None:
            if r.by not in forced:
                forced[r.by] = in_force(r.by)
            since = forced[r.by]
            if since is not None:
                held += 1
                written_on = datetime.fromtimestamp(
                    newest, tz=timezone.utc).date().isoformat()
                if written_on > since:
                    rewritten.append({"store": rel, "written_on": written_on,
                                      "since": since, "by": r.by})
                continue
            pending += 1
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
    contradicted = "; ".join(
        f"{s['store']}: retired by {s['by']} (in force {s['since']}) and "
        f"written on {s['written_on']} — its writer has not stopped"
        for s in rewritten)
    if late or rewritten:
        parts = []
        if late:
            shown = "; ".join(
                f"{s['store']}: {s['age']:.1f}d since it was last written, "
                f"against a limit of {s['deadline']:.1f}d from its own "
                f"{s['rewrites']} rewrites" for s in late[:6])
            more = f" (+{len(late) - 6} more)" if len(late) > 6 else ""
            parts.append(f"{len(late)} store(s) have stopped being "
                         f"rewritten: {shown}{more}")
        if rewritten:
            parts.append(f"{len(rewritten)} retired store(s) still written: "
                         f"{contradicted}")
        outcome, detail = "AMBER", " | ".join(parts)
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
                    + (f"; {held} retired on record, not judged" if held else "")
                    + (f"; {pending} retired on record but not yet in force "
                       "(no adopted release carries the retiring commit), "
                       "judged" if pending else "")
                    + ("; shadow" if shadow else ""),
        detail=detail), late + [dict(s, retired_but_written=True)
                                for s in rewritten]
