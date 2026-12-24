"""F119 / CL-1302 and CL-1303: the RELEASE PAIR and the ROLLBACK DRILL.

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL1302-CL1303-release-pair-and-rollback-drill.md).
Adoption moves every standing loop onto the new release at once (`tools/release.py` adopt, then the manager's
`release_action`). Each release's loops were only ever run alone (`tools/release.py inventory`), so a loop the
current release runs and another release fails was never NAMED as a difference (CL-1302). A rollback swaps
`current` and `previous`, and nothing proved, before the night it is needed, that the previous release still
verifies, still has its interpreter, can be swapped to on the record, and runs every loop on the stores as they
stand now (CL-1303). The one rollback on record (2026-11-19) was an accident.

WHAT THIS DOES.
  * `compare(base, other)`: two inventory records (one pass per loop, `path_inventory`), loop by loop. A loop
    that ENDS WELL ("exit 0", or "terminated at budget": a standing loop cut at the budget was still running)
    under one release and badly under the other is named; a loop failing under BOTH is SAME_FAIL, never a
    finding about either release (a vendor or load flake hits both). The same comparison serves both rows:
    before an adoption the candidate is read against the current release (the shadow, CL-1302), after it the
    previous release is read against the current one (the drill, CL-1303).
  * `pair_reading`: the newest inventory record of each release's COMMIT, dated on or after the day the current
    release was adopted (the event key: no day count is chosen; a record from before the adoption is of
    another pair or of older stores).
  * `static_legs`: the cheap legs, cheap enough for every night (about 7 s measured 2026-12-18): the state
    names a previous; the previous folder verifies against its stamp; its release interpreter is present and
    verifies; the swap REHEARSED on a COPY of the state and the release-acts chain (`rehearse_swap`).
  * `reading`: the static legs and the pair, as findings with a level: RED when a rollback could not be taken
    tonight, AMBER when it could but is unproved on today's stores or the pair differs.

THE REHEARSAL MAKES NO JUNCTION. A crashed rehearsal that left junctions in a temp folder would let a cleaner
delete through them into `releases/` (the S17 hazard, research/R-GIT-4 E6). It runs
`release.rollback` on a scratch live root holding only copies of `releases.json` and `release_acts.jsonl`,
with the junction step recorded instead of taken (`release.rollback`'s `point` seam).

WHAT IT DOES NOT DO. It never rolls back, adopts, starts or stops a loop, and gates nothing. A hermetic copy is
not production (S5 and S6 of the note argue a copy gives false assurance): a pass reads "starts and runs one
pass on an estate copy", never "rollback proven". It runs no loop itself: `tools/rollback_drill.py run
--with-loops` asks `tools/release.py inventory` for the records. It reads no clock: `on` is threaded in.
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

INVENTORY_DIR = os.path.join("artifacts", "release_inventory")
RED, AMBER, NOTE = "RED", "AMBER", "NOTE"

SAME_OK, SAME_FAIL = "SAME_OK", "SAME_FAIL"
OTHER_FAILS, BASE_FAILS = "OTHER_FAILS", "BASE_FAILS"
MISSING_IN_OTHER, MISSING_IN_BASE = "MISSING_IN_OTHER", "MISSING_IN_BASE"

#: F119 / CL-1302 (R-CL1302-1 RULED by Hussain, addendum 1863, "ys": O3 kept
#: only as WORDING, research/R-CL1302-1-staged-adoption.md section 3, B3a).
#: What a shadow pair (`tools/rollback_drill.py run --candidate`) compares and
#: what it does not read, printed beside its verdict and written in its record,
#: so an all-clear is never read as evidence it cannot carry: the one adoption
#: fault on record (M5) exited 0 and would have read SAME_OK on every loop.
SHADOW_SCOPE = ("exit codes of one pass on a copy; recorded errors and "
                "cross-loop vocabulary are not read")


def ends_well(ended: Optional[str]) -> bool:
    """`path_inventory.InventoryResult.ended`: "exit <code>" or "terminated at budget"."""
    return ended in ("exit 0", "terminated at budget")


def endings(record: dict) -> Dict[str, str]:
    return {r.get("loop") or r.get("name"): r.get("ended") for r in (record.get("loops") or [])}


def compare(base: dict, other: dict) -> Dict[str, Tuple[str, Optional[str], Optional[str]]]:
    """Per loop (verdict, base ending, other ending)."""
    b, o = endings(base), endings(other)
    out = {}
    for n in sorted(set(b) | set(o)):
        if n not in o:
            out[n] = (MISSING_IN_OTHER, b[n], None)
        elif n not in b:
            out[n] = (MISSING_IN_BASE, None, o[n])
        else:
            gb, go = ends_well(b[n]), ends_well(o[n])
            v = SAME_OK if gb and go else SAME_FAIL if not gb and not go else OTHER_FAILS if gb else BASE_FAILS
            out[n] = (v, b[n], o[n])
    return out


@dataclass(frozen=True)
class Finding:
    level: str
    text: str


def records_of(live, commit: str, since: str) -> List[Tuple[str, dict]]:
    """Inventory records of `commit` (full or abbreviated, either way round) dated on or after `since`,
    oldest first by (on, file name)."""
    out = []
    for p in glob.glob(os.path.join(str(live), INVENTORY_DIR, "*", "*.json")):
        try:
            with open(p, encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        c = str(rec.get("commit") or "")
        if not c or not commit or not (c.startswith(commit) or commit.startswith(c)):
            continue
        if str(rec.get("on") or "") >= since:
            out.append((p, rec))
    return sorted(out, key=lambda x: (str(x[1].get("on")), os.path.basename(x[0])))


def adopted_on(state: dict) -> Optional[str]:
    """The day the current release became current: the newest adopt or rollback act naming it."""
    cur = state.get("current")
    for act in reversed(state.get("history") or []):
        if act.get("act") in ("adopt", "rollback") and act.get("release_id") == cur:
            return act.get("on")
    return None


def pair_reading(live, state: dict, stamps: Dict[str, dict]) -> List[Finding]:
    cur, prev = state.get("current"), state.get("previous")
    since = adopted_on(state) or ""
    cc = (stamps.get(cur) or {}).get("commit") or ""
    pc = (stamps.get(prev) or {}).get("commit") or ""
    rc, rp = records_of(live, cc, since), records_of(live, pc, since)
    if not rp:
        return [Finding(AMBER, f"UNDRILLED: no one-pass run of the previous release {prev} ({pc[:12]}) on the "
                               f"stores since {cur} was adopted on {since}: a rollback is unproved on today's "
                               "stores (tools/rollback_drill.py run --with-loops)")]
    if not rc:
        return [Finding(AMBER, f"UNPAIRED: the previous release {prev} ran on {rp[-1][1].get('on')}, but the "
                               f"current release {cur} has no one-pass run since {since} to compare it with")]
    (pcp, prec), (ccp, crec) = rp[-1], rc[-1]
    where = (f"(one pass per loop on {'an estate copy' if prec.get('hermetic') else 'the live root'}, "
             f"{prec.get('on')} against {crec.get('on')}; a copy is not production)")
    out = []
    for n, (v, eb, eo) in compare(crec, prec).items():
        if v == OTHER_FAILS:
            out.append(Finding(AMBER, f"a rollback would not restore loop {n}: the current release ends "
                                      f"'{eb}', the previous '{eo}' {where}"))
        elif v == MISSING_IN_OTHER:
            out.append(Finding(AMBER, f"a rollback would stop loop {n}: the previous release's run has no such "
                                      f"loop {where}"))
        elif v == BASE_FAILS:
            out.append(Finding(AMBER, f"the current release fails loop {n} that the previous runs: current "
                                      f"'{eb}', previous '{eo}' {where} (CL-1302: a defect that reached "
                                      "every loop in one act)"))
    if not out:
        out.append(Finding(NOTE, f"the pair agrees on every loop {where}: records {os.path.basename(ccp)} and "
                                 f"{os.path.basename(pcp)}"))
    return out


def rehearse_swap(live, *, on: str, scratch_base=None,
                  verify: Optional[Callable] = None) -> Tuple[bool, str]:
    """`release.rollback` run on a scratch live root holding COPIES of the state and the chain; the junction
    step is recorded, never taken. (ok, what happened). The scratch root is removed after; it never holds a
    junction, so removing it cannot reach a release."""
    import datetime as _dt
    from adaptive_apex.governance import adopt_authority as AA
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import release as R
    live = Path(live)
    state = LR.release_state(live)
    scratch = Path(tempfile.mkdtemp(prefix="rollback_rehearsal_", dir=scratch_base))
    try:
        for rel in (LR.STATE_REL, AA.ACTS_REL):
            src = live / rel
            if src.is_file():
                dst = scratch / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                # bytes read whole first, then one durable write (CL-1104): the scratch copy is never torn
                from adaptive_apex.runtime.durable_replace import write_bytes as _wb
                _wb(str(dst), src.read_bytes())
        st = LR.release_state(scratch)
        st["releases_dir"] = str(LR.releases_dir(live))      # read the real folders, write nothing there
        LR.write_release_state(scratch, st)
        pointed: List[Tuple[str, str]] = []
        rows_before = len(AA.read_acts(scratch)[0])
        new = R.rollback(scratch, on=_dt.date.fromisoformat(on), by="rollback-drill",
                         why="REHEARSAL on a copy of the state and chain (CL-1303); nothing live changed",
                         session="rollback-drill", point=lambda rd, t: pointed.append((str(rd), str(t))),
                         verify=verify)
        rows, post = AA.read_acts(scratch)
        problems = []
        if new.get("current") != state.get("previous") or new.get("previous") != state.get("current"):
            problems.append(f"the swap wrote current {new.get('current')}, previous {new.get('previous')}")
        if new["history"][-1].get("chain_error"):
            problems.append(f"the act did not chain: {new['history'][-1]['chain_error']}")
        elif len(rows) != rows_before + 1 or rows[-1].get("kind") != AA.ROLLBACK:
            problems.append(f"the chain holds {len(rows)} row(s) after, {rows_before} before")
        if not pointed or Path(pointed[-1][1]).name != state.get("previous"):
            problems.append(f"the junction step would point at {pointed[-1][1] if pointed else 'nothing'}")
        if problems:
            return False, "; ".join(problems)
        return True, (f"rehearsed on a copy: current {state.get('current')} -> {new['current']}, the act "
                      f"chained as row {len(rows) - 1} ({post.get('posture')}), the junction step named "
                      f"{Path(pointed[-1][1]).name}")
    except Exception as exc:                       # a refused rollback is the finding
        return False, f"{type(exc).__name__}: {str(exc)[:240]}"
    finally:
        _remove_scratch(scratch)


def _remove_scratch(scratch: Path) -> None:
    """Remove the rehearsal folder only if nothing in it is a junction or link (it never should be)."""
    for dirpath, dirnames, filenames in os.walk(scratch):
        for d in dirnames:
            p = Path(dirpath) / d
            if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
                return                              # leave it whole rather than delete through a link
    shutil.rmtree(scratch, ignore_errors=True)


def static_legs(live, *, on: str, scratch_base=None, verify: Optional[Callable] = None,
                env_check: Optional[Callable] = None) -> Tuple[List[Finding], List[str]]:
    """(findings, legs read). RED when a rollback could not be taken tonight."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import release as R
    from adaptive_apex.governance import release_env as RE
    live = Path(live)
    state = LR.release_state(live)
    cur, prev = state.get("current"), state.get("previous")
    legs: List[str] = []
    if not prev:
        return [Finding(RED, f"no previous release is named (current {cur}): a rollback is refused")], legs
    rd = LR.releases_dir(live)
    v = (verify or R.verify)(rd / prev)
    legs.append(f"previous {prev} verifies: {v.ok}")
    if not v.ok:
        return [Finding(RED, f"the previous release {prev} fails verification: " + "; ".join(v.reasons))], legs
    out: List[Finding] = []
    if env_check is not None:
        env_ok, env_why = env_check(rd / prev)
    else:
        ln = RE.launch_python(rd / prev, "shared")
        if ln.source == "refused":
            env_ok, env_why = False, ln.reason
        elif ln.source == "release_env":
            r = RE.verify(Path(ln.python).parent.parent)
            env_ok, env_why = r.status == "OK", f"{r.status}: moved {len(r.moved)}, missing {len(r.missing)}"
        else:
            env_ok, env_why = True, ln.reason
    legs.append(f"previous interpreter: {env_why}")
    if not env_ok:
        out.append(Finding(RED, f"the previous release {prev}'s interpreter would not launch its loops: {env_why}"))
    ok, why = rehearse_swap(live, on=on, scratch_base=scratch_base, verify=verify)
    legs.append(f"swap rehearsal: {why}")
    if not ok:
        out.append(Finding(RED, f"the rollback swap fails when rehearsed on a copy: {why}"))
    return out, legs


def reading(live, *, on: str, scratch_base=None, verify: Optional[Callable] = None,
            env_check: Optional[Callable] = None) -> dict:
    from adaptive_apex.governance import live_root as LR
    live = Path(live)
    state = LR.release_state(live)
    if not state.get("current"):
        return {"findings": [], "legs": ["no release is current: the loops run from the tree"], "state": state}
    findings, legs = static_legs(live, on=on, scratch_base=scratch_base, verify=verify, env_check=env_check)
    if state.get("previous"):
        rd = LR.releases_dir(live)
        stamps = {r: (LR.stamp(rd / r) or {}) for r in (state.get("current"), state.get("previous"))}
        findings += pair_reading(live, state, stamps)
    return {"findings": findings, "legs": legs, "state": state}
