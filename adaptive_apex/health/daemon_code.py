"""I05 HC-CLOSURE-SCRIPTS, the checker's half — is each running loop on the
code that is now on disk?

THE GAP, NAMED BEFORE THE BUILD (R3). The daemon manager restarts a loop when
the code it runs changes, and it decides that from a fingerprint over a watch
set. Nothing asked afterwards whether it had worked. The creation loop ran
for weeks on a rule engine the watch set did not contain (fault log CL-86):
the manager compared two fingerprints of the wrong set, found them equal and
printed *"source unchanged"*, and the nightly had no question about it.

WHAT THIS DOES. For every loop with a start record it asks the manager's OWN
function for the fingerprint of the code on disk and compares it with the one
the loop was started on — one implementation, the manager's, never a second
here. Where they differ it names the files in the loop's watch set that were
written after the loop started.

The walker's half of I05 is `adaptive_apex/governance/import_closure.py`:
first-party scripts are followed, so the watch set now holds what a loop
runs. This is the question that would have shown the walker was wrong —
provided the set is right, which is why both halves are one step.

WHAT IT DOES NOT DO. It does not look at configuration a loop loads: whether
a loop re-reads a config file each cycle or holds it from start is not
derivable from the record, and guessing would raise an alarm on every file a
loop rewrites for itself. It does not ask whether the process is alive; the
watcher's heartbeat does. A mismatch within one ensure cycle of a commit is
real and brief, and an AMBER files only when it persists.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import datetime as _dt
import os
from typing import List, Optional

from .ledger import CheckReceipt

QUESTION_ID = "HC.daemon_code"


def _manager():
    from scripts import daemon_manager
    return daemon_manager


#: CL-288 (F22 third fold, 2026-10-16): the deploy gate's decisions a HOLD is.
_HOLDS = ("DEFER_UNCOMMITTED", "REFUSE_PREFLIGHT")


def _held_since(dm, name: str, rec: dict, fp_disk: str) -> Optional[str]:
    """The day the deploy gate began DELIBERATELY holding this loop on its
    loaded code, or None. A hold is the gate's newest decision for the loop
    being DEFER_UNCOMMITTED or REFUSE_PREFLIGHT about exactly this pair of
    fingerprints (`scripts/daemon_manager.py` `ensure`, CL-244). Read from the
    gate's own record, never re-derived here."""
    path = os.path.join(dm.ROOT, "data", "daemon", "deploy_decisions.jsonl")
    try:
        with open(path, encoding="utf-8") as fh:
            rows = [r for r in (_json_row(l) for l in fh) if r and r.get("loop") == name]
    except OSError:
        return None
    if not rows:
        return None
    last = rows[-1]
    if (last.get("action") not in _HOLDS or last.get("fp_disk") != fp_disk
            or last.get("fp_running") != rec.get("source_fp")):
        return None
    start = last
    for r in reversed(rows):
        if r.get("action") in _HOLDS and r.get("fp_running") == rec.get("source_fp"):
            start = r
        else:
            break
    return str(start.get("at") or "")[:10] or None


def _json_row(line: str):
    import json
    try:
        r = json.loads(line)
    except ValueError:
        return None
    return r if isinstance(r, dict) else None


def _norm(path) -> str:
    return os.path.normcase(os.path.realpath(str(path)))


#: F22 / CL-1297: the code a subprocess runs to ask ANOTHER root's own manager
#: for its loops' fingerprints. `-I -B`: isolated (only that root on the path)
#: and no bytecode written, because a release folder is frozen and its
#: manifest is re-hashed by `tools/release.py verify`.
_FOREIGN = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from scripts import daemon_manager as dm\n"
    "out = {}\n"
    "for n in sys.argv[2:]:\n"
    "    try:\n"
    "        out[n] = dm._source_fingerprint(n) if n in dm.LOOPS else None\n"
    "    except Exception as exc:\n"
    "        out[n] = {'error': type(exc).__name__ + ': ' + str(exc)[:300]}\n"
    "print(json.dumps(out))\n")


def foreign_fingerprints(root: str, names: List[str], timeout: float = 900.0) -> dict:
    """{loop: fingerprint} as the manager IN `root` computes them over `root`'s
    own files (F22 / CL-1297). One implementation, still the manager's: the
    release's own, which is the code that recorded the start fingerprint, so
    a walker changed in the working tree since cannot make every loop differ.
    A loop that root's manager does not know maps to None; a failure of the
    whole read raises, and the caller says it could not check."""
    import json
    import subprocess
    import sys
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-I", "-B", "-c", _FOREIGN, str(root)] + list(names),
                       cwd=str(root), capture_output=True, text=True, timeout=timeout, env=env)
    if p.returncode != 0:
        tail = (p.stderr or p.stdout or "").strip().splitlines()[-1:] or ["no output"]
        raise RuntimeError(f"exit {p.returncode}: {tail[0][:300]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def daemon_code_receipt(run_on: str, manager=None, fingerprints_at=None) -> CheckReceipt:
    """CL-288 (F22 third fold, 2026-10-16). Since CL-244 the manager keeps a
    loop on the code it loaded while any watched file is uncommitted (or the
    preflight refuses the new code), so "not on the code on disk" became the
    DESIGNED state of every deferral and this question ambered on it. A loop
    the deploy gate's own record says it is holding, with the hold begun on
    THIS run day, is named and not counted stale; a hold begun on an EARLIER
    day has survived a nightly and stays AMBER, worded as the hold it is. A
    mismatch the gate does not account for is AMBER as before.

    F22 / CL-1297 (2026-12-21): a loop whose start record names another root
    (a release folder) is compared with THAT root's code, fingerprinted by
    that root's own manager (`foreign_fingerprints`), not with the tree this
    checker runs in; and where the live tree names a current release, a loop
    running any other root is AMBER as not on the current release. CL-1336:
    a PARTIAL fingerprint on either side is AMBER as an incomplete identity,
    never compared. `fingerprints_at` replaces the subprocess in tests."""
    dm = manager or _manager()
    ask_at = fingerprints_at or foreign_fingerprints
    # CL-1336: the manager's own mark; a manager without one never marks
    _partial = getattr(dm, "fingerprint_is_partial", None) or (lambda fp: False)
    stale: List[str] = []
    held: List[str] = []
    running = 0
    here = _norm(dm.ROOT)
    current_fn = getattr(dm, "_current_release", None)
    current = current_fn() if callable(current_fn) else None
    recs = {}
    for name in sorted(dm.LOOPS):
        rec = dm._read_pid(name)
        if rec and rec.get("source_fp"):
            recs[name] = rec
    # F22 / CL-1297: a loop launched from ANOTHER root (a release folder) is
    # fingerprinted over THAT root's files by THAT root's manager, one
    # subprocess per root. Before this every release-run loop was compared
    # with the working tree and all 15 read AMBER, healthy or not.
    foreign: dict = {}
    for name, rec in recs.items():
        root = rec.get("root")
        if root and _norm(root) != here:
            foreign.setdefault(str(root), []).append(name)
    foreign_fp: dict = {}
    for root, names in foreign.items():
        try:
            got = ask_at(root, names)
        except Exception as exc:
            got = {n: {"error": f"{type(exc).__name__}: {exc}"} for n in names}
        for n in names:
            foreign_fp[n] = got.get(n) if isinstance(got, dict) else None
    for name, rec in recs.items():
        running += 1
        root = rec.get("root")
        mine = not root or _norm(root) == here
        if current and _norm(root or dm.ROOT) != _norm(current):
            stale.append(f"`{name}` runs {rec.get('release') or 'the working tree'} "
                         f"({root or dm.ROOT}) while the current release is "
                         f"{os.path.basename(str(current))}: `ensure` from the current "
                         "release replaces it, and it has not")
            continue
        if mine:
            fp_disk = dm._source_fingerprint(name)
        else:
            fp_disk = foreign_fp.get(name)
            if not isinstance(fp_disk, str):
                why = (fp_disk or {}).get("error") if isinstance(fp_disk, dict) else (
                    "that root's manager does not name this loop")
                stale.append(f"`{name}` (started from {root}) could not be checked against "
                             f"its own root's code: {why}")
                continue
        if _partial(rec["source_fp"]) or _partial(fp_disk):
            side = ("its start record" if _partial(rec["source_fp"]) else "the code on disk")
            stale.append(f"`{name}` has an INCOMPLETE identity ({side} reads a partial "
                         "fingerprint: the import resolver could not derive its watch set"
                         + (f": {rec['watch_failure']}" if rec.get("watch_failure") else "")
                         + "), so whether it runs the code on disk cannot be said (CL-1336)")
            continue
        if rec["source_fp"] == fp_disk:
            continue
        if not mine:
            stale.append(f"`{name}` was started from {root} on fingerprint "
                         f"{rec['source_fp']}, and that root's own files now read {fp_disk}: "
                         "a frozen release folder changed on disk (run `tools/release.py verify`)")
            continue
        since = _held_since(dm, name, rec, fp_disk)
        if since and since >= str(run_on)[:10]:
            held.append(f"`{name}` held by the deploy gate since {since} (uncommitted or "
                        "refused code; it keeps the code it loaded)")
            continue
        if since:
            stale.append(f"`{name}` has been held by the deploy gate since {since}, past a "
                         "nightly: a watched file has stayed uncommitted, or the new code "
                         "keeps failing the preflight (`data/daemon/deploy_decisions.jsonl`)")
            continue
        started = float(rec.get("started_at") or 0)
        changed = []
        for rel in dm._watched(name):
            p = os.path.join(dm.ROOT, rel)
            try:
                if os.path.getmtime(p) > started:
                    changed.append(rel)
            except OSError:
                changed.append(f"{rel} (now missing)")
        when = _dt.datetime.fromtimestamp(started).strftime("%Y-%m-%d %H:%M")
        if changed:
            shown = ", ".join(sorted(changed)[:4])
            more = f" (+{len(changed) - 4} more)" if len(changed) > 4 else ""
            stale.append(f"`{name}`, started {when}, has not been restarted "
                         f"since {len(changed)} file(s) it runs were written: "
                         f"{shown}{more}")
        else:
            stale.append(f"`{name}`, started {when}, was started on a "
                         "different set of files than it is now watched for")
    if running == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no loop has a start record"
    elif stale:
        outcome, detail = "AMBER", (
            f"{len(stale)} of {running} running loop(s) are not on the code "
            "now on disk: " + "; ".join(stale))
    else:
        outcome, detail = "GREEN", (
            f"{running} running loops, each on the code now on disk "
            "(start fingerprint equals the manager's own, recomputed)")
        if held:
            detail = (f"{running} running loops: {running - len(held)} on the code now on "
                      f"disk, and {len(held)} deliberately held today: " + "; ".join(held))
    if stale and held:
        detail += "; also deliberately held today: " + "; ".join(held)
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{running} start records under data/daemon; fingerprint "
                    "by scripts/daemon_manager.py",
        detail=detail)
