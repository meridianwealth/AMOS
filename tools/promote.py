r"""PROMOTE — move the LIVE-READY line to one commit whose gate passed on its
own bytes (ARCH-06 §28.A–28.C v1.7, ledger addenda 929 and 932; CL-426, F119).

    py -3.14 tools/promote.py run    [COMMIT=HEAD] --session NAME [--on DATE] [--dry-run]
                                     [--record FILE] [--workers 16] [--keep]
    py -3.14 tools/promote.py status

`run` builds the gate record for COMMIT and hands it to
`adaptive_apex/governance/promotion.py` `promote`, which writes ONE row on the
promotion chain (`data/governance/promotion_acts.jsonl`) — PROMOTE, FAIL or
REFUSED — and, only on PASS, the annotated tag `live/r<date>-<sha7>` and a
compare-and-swap fast-forward of `refs/heads/live-ready`. The gate (28.B):

  1. the SEALED suite on the commit, both lanes (`governance/sealed_suite.py`,
     F106): the hermetic lane on the commit's own fixtures, the live lane
     read-only on junctions onto the live stores;
  2. each CHANGED module's simulation gate (`governance/release_gates.py`), in a
     hermetic export over an estate copy, the base being the line's anchor —
     the live-ready tip, or the current release's commit while the line is
     ABSENT;
  3. the decision replay against the current release (`tools/release.py`'s
     own `replay_against_current`), on a candidate export linked to the live
     stores, which it only reads.

Every failing test or gate is ATTRIBUTED to the changed modules its file
reaches (28.D), so the FAIL row says which cluster owns it. A failing node is
excused only when the COMMITTED `config/promotion_carried.json` carries it by
name with an OPEN fault id, and that set may only shrink (R-GIT-3).

`--dry-run` builds the record and prints the verdict, and writes nothing.
`--record FILE` promotes on a record already built (a build's close); the
digest rule still refuses one for other bytes. The run reads the clock once,
here, unless `--on` gives the date. Adoption is NOT here: it stays
`tools/release.py adopt` under F109's authority.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR      # noqa: E402
from adaptive_apex.governance import promotion as P        # noqa: E402


def _tools_release():
    spec = importlib.util.spec_from_file_location("amos_tools_release", REPO / "tools" / "release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _modules_of(root: Path, index=None):
    """node -> the repo-relative files its test file or gate reaches.

    F139 / CL-560's leftover (`research/R-F139-selector-reach.md`): the reach is the closure
    that SELECTS the node, `test_select.Index.reach` (every import form, relative imports
    included; a test's own string edges and the harness). It was the level-0 reader
    `release_gates.gate_modules`, which saw 1 of the 326 gates reaching
    `adaptive_apex/execution/fee_ladder.py` through a package's relative import, so §28.D
    named no owner for the other 325."""
    from adaptive_apex.governance import test_select as TS
    idx = index if index is not None else TS.Index(root)

    def one(node: str):
        f = node[len(P.GATE_PREFIX):] if node.startswith(P.GATE_PREFIX) else node.split("::")[0]
        if not (root / f).is_file():
            return []
        return sorted(idx.reach(f) | {f})
    return one


#: F118 (2026-11-10, session adaptive-apex-oneclick-prod-21; fault CL-613): the sealed suite's
#: per-lane limit, passed explicitly. Without it the lane took `sealed_suite.run`'s default of
#: 3600 s. DERIVED FROM DATA: at 625d5818 the hermetic lane RAN alone in 1,627 s (12,085
#: collected), and inside the promotion of the same commit, with a peer's close and four gate
#: slots beside it, its last three workers were stopped at 3,606 s, so the lane read INCOMPLETE
#: and refused the promotion with no verdict (the dry-runs of 9bc9a793 and 625d5818). 7200 s is
#: chosen a priori as about 4.4x the measured alone time: a limit, never a pass mark.
SEALED_TIMEOUT_S = 7200


def build_record(live: Path, full: str, *, on: dt.date, python: str, workers: int, keep: bool,
                 sealed_timeout: float = SEALED_TIMEOUT_S) -> dict:
    from adaptive_apex.governance import release as R
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import sealed_suite as SS
    TR = _tools_release()
    tree = P.tree_of(live, full)
    anc, source = P.anchor(live, live)
    print(f"  anchor: {source} {str(anc)[:12]}")
    print("  1/3 sealed suite, both lanes ...", flush=True)
    sealed = SS.run(live, full, python=python, workers=workers, on=on, keep=keep,
                    timeout=sealed_timeout)
    sealed_digest = hashlib.sha256(P.canonical(json.loads(json.dumps(sealed, default=str)))).hexdigest()
    for lane, r in sealed["lanes"].items():
        print(f"      {lane}: {r['status']} {r.get('counts')}")
    print("  2/3 changed-module simulation gates ...", flush=True)
    if anc:
        where = TR._hermetic_release(full, on, with_artifacts=True)
        # F118 / CL-425 (ledger addenda 938 and 956), the PROMOTION half: the
        # gates run with the commit's own history carried, as the release
        # build's and the close's exports do. Without it, every gate that reads
        # history (`git show <old>:path`, ancestry, `git log`) read RED here for
        # the export's missing `.git` alone: 26 of the 65 failing gates of the
        # 2026-11-03 attempt. A carry that fails is recorded, and the gates run
        # as before: it can only remove a no-`.git` RED, never add one.
        try:
            history = SS.carry_history(live, where, full)
        except Exception as exc:                    # noqa: BLE001 - recorded, never swallowed silently
            history = {"error": f"{type(exc).__name__}: {exc}"}
        print(f"      history carried: {history.get('error') or ('clean' if history.get('clean') else 'DIRTY')}")
        mc = RG.gate_release(live, where, base_commit=anc, head_commit=full, python=python,
                             on=on.isoformat())
        mc["history"] = history
    else:
        where, mc = None, {"status": "NONE", "note": "no anchor: nothing to diff against"}
    print(f"      {mc.get('status')} failing {mc.get('failing') or 'none'}")
    print("  3/3 decision replay against the current release ...", flush=True)
    cand = Path(tempfile.mkdtemp(prefix="amos-promote-replay-")) / "releases" / R.release_id_for(full, on)
    R.export(live, full, cand, on=on, link_to=live)
    try:
        replay = TR.replay_against_current(live, cand, python=python, on=on)
    finally:
        for rel in R.JUNCTIONS:
            with contextlib.suppress(Exception):
                if R._is_junction(cand / rel):
                    R.remove_junction(cand / rel)
        if not keep:
            shutil.rmtree(cand.parent.parent, ignore_errors=True)
    print(f"      {replay.get('status')}")
    carried, problem = P.read_carried(live, full)
    if problem:
        print(f"  CARRIED SET UNREADABLE: {problem}")
    rec = P.gate_record(commit=full, tree=tree, base=anc, sealed=sealed, mc=mc, replay=replay,
                        carried=carried)
    failing = P.failing_nodes(rec)
    if failing and anc:
        root = where or cand
        rec["attributions"] = P.attribute(failing, RG.changed_paths(live, anc, full),
                                          _modules_of(root))
    rec["sealed_record_sha256"] = sealed_digest
    if problem:
        rec["carried_problem"] = problem
    return rec


def cmd_run(a) -> int:
    live = LR.live_root(REPO)
    on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    full = P.resolve_commit(live, a.commit)
    print(f"PROMOTE {full[:12]} ({a.commit}) on {on.isoformat()} — {P.CLAUSE}")
    if a.dry_run:
        return _run(a, live, on, full)
    # CL-427: one attempt at a time - the nightly's daily attempt and a
    # build's on-demand one never run their hour-long gates side by side
    try:
        with P.attempt_lock(live, full, on=on.isoformat(), session=a.session):
            return _run(a, live, on, full)
    except P.AttemptRunning as exc:
        print("  NOT STARTED: " + str(exc))
        return 3


def _run(a, live: Path, on: dt.date, full: str) -> int:
    anc, source = P.anchor(live, live)
    lp = P.lineage_problem(live, full, anc, source)
    if a.record:
        rec = json.loads(Path(a.record).read_text(encoding="utf-8"))
    elif lp:
        rec = {"commit": full, "tree": P.tree_of(live, full), "note": "not built: lineage refused first"}
    else:
        # F137 / CL-537: the gates' hermetic estate copy (about 2 GB, measured) lives exactly as long
        # as the record is built, the attribution's reads of it included; kept only with --keep, and
        # a killed promotion's copy is swept by the next make
        from adaptive_apex.governance import estate_copies as EC
        with EC.collected(keep=a.keep):
            rec = build_record(live, full, on=on, python=a.python, workers=a.workers, keep=a.keep,
                               sealed_timeout=a.sealed_timeout)
    from adaptive_apex.governance import handoff_check as HC
    try:
        open_faults = set(HC.open_fault_rows())
    except Exception as exc:                       # an unreadable register refuses nothing silently
        print(f"  open faults unreadable ({exc}); a carried entry's fault is checked for form only")
        open_faults = None
    if a.dry_run:
        if lp:
            print("  " + P.refusal(lp))
            return 2
        rows, _ = P.read_acts(live)
        last = P.last_promotion(rows)
        prev = None if last is None else [e.get("node") for e in last["event"].get("carried") or []]
        v = P.verdict(rec, commit=full, tree=P.tree_of(live, full), previous_carried=prev,
                      open_faults=open_faults,
                      previous_record=None if last is None else last["event"].get("record"))   # CL-474
        print(f"  DRY RUN verdict: {v.status}")
        for r in v.reasons:
            print("    " + P.refusal(r))
        print(f"  record digest {P.record_digest(rec)[:16]} (nothing written)")
        if a.out:
            Path(a.out).write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
        return 0 if v.ok else 1
    out = P.promote(live, live, full, rec, on=on.isoformat(), session=a.session, open_faults=open_faults)
    print(f"  {out.status}: chain seq {out.row['seq'] if out.row else '-'}"
          + (f", tag {out.tag}, live-ready -> {full[:12]}" if out.tag else ""))
    for r in out.reasons:
        print("    " + r)
    if out.verdict and out.verdict.stale_carried:
        print(f"  carried entries that now PASS (delete them from {P.CARRIED_REL}): {out.verdict.stale_carried}")
    for node, mods in sorted((rec.get("attributions") or {}).items()):
        print(f"    {node} <- {mods or 'NO CHANGED MODULE (the fault door owns it)'}")
    return {P.PROMOTE: 0, P.FAIL: 1, P.REFUSED: 2}[out.status]   # 3: another attempt is running


def cmd_status(a) -> int:
    live = LR.live_root(REPO)
    tip = P.live_ready_tip(live)
    print(f"live-ready: {tip or 'ABSENT'}")
    anc, source = P.anchor(live, live)
    print(f"anchor for the next promotion: {source} {str(anc)[:12]}")
    rows, post = P.read_acts(live)
    print(f"promotion chain {P.ACTS_REL}: {post['posture']}, {len(rows)} row(s)")
    for r in rows[-8:]:
        ev = r.get("event") or {}
        print(f"  {r['seq']:>4} {r['t']} {r['kind']:18s} {str(ev.get('commit'))[:12]} {ev.get('tag') or ''}")
    for name, c in sorted(P.tags(live).items()):
        print(f"  tag {name} -> {c[:12]}")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    sys.stdout.reconfigure(line_buffering=True)     # F118 / CL-535: never a silent file for hours
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("commit", nargs="?", default="HEAD")
    r.add_argument("--session", required=True, help="who is acting (recorded on the row)")
    r.add_argument("--on")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--record", help="promote on a gate record already built")
    r.add_argument("--out", help="with --dry-run: write the record here")
    r.add_argument("--workers", type=int, default=16)
    r.add_argument("--keep", action="store_true")
    r.add_argument("--sealed-timeout", type=float, default=SEALED_TIMEOUT_S,
                   help="seconds each sealed-suite lane may run (default %(default)s; CL-613)")
    r.add_argument("--python", default=sys.executable)
    r.set_defaults(fn=cmd_run)
    s = sub.add_parser("status")
    s.set_defaults(fn=cmd_status)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
