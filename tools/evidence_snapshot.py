"""The live stores' evidence record and their residual guard — one command
(F58 / CL-167, ruled 2026-10-12 under ledger addendum 665).

    take      snapshot the D and E stores onto evidence/live-stores
              --addendum N   at an addendum: the ruled cadence; prints the
                             evidence@<commit> token to put in it
              --path P       only these stores (repeatable); the rest carried.
                             A named store that does not exist is RECORDED
                             absent with the date, so an addendum whose
                             evidence is the absence cites the printed token
                             (CL-1071)
              --on DATE      the snapshot's date (default: today, read HERE,
                             at the edge — never inside the library)
    list      the snapshots, newest first
    show C    one snapshot's manifest (C may be short)
    restore C PATH --to OUT
              write snapshot C's copy of PATH beside the live store; never
              onto it — putting it back is a person's act
    status    every guarded loop's floor readings and the newest snapshot,
              and the newest guards that could not judge (R-CL240-1)
    accept PATH --reason R
              a person's act: take the store as it now is as its floor;
              for a store that is GONE, also retire it from drift's `lost`
    worklist  tracked files the ruling takes out of git (the untrack act's
              list before it lands; a regression after it)
    gitignore print the generated .gitignore block — the stores already in
              it, tracked ones leaving, and ones born after the act that no
              rule ignores (CL-237); --write splices it into .gitignore,
              every line outside the block kept byte for byte
    exclude   print what the nightly writes into git's LOCAL exclude file
              (untracked, shared by every worktree, CL-636); --write writes
              it now, from the live tree only

Library: `adaptive_apex/governance/evidence_snapshot.py`,
`adaptive_apex/governance/store_floor.py`,
`adaptive_apex/governance/live_stores.py`.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402


def _today() -> str:
    return _dt.date.today().isoformat()           # the edge: a CLI default only


def main(argv=None, repo: str = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    repo = repo or REPO
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take")
    t.add_argument("--addendum", type=int)
    t.add_argument("--path", action="append")
    t.add_argument("--on")
    sub.add_parser("list")
    s = sub.add_parser("show")
    s.add_argument("commit")
    r = sub.add_parser("restore")
    r.add_argument("commit")
    r.add_argument("path")
    r.add_argument("--to", required=True)
    sub.add_parser("status")
    a = sub.add_parser("accept")
    a.add_argument("path")
    a.add_argument("--reason", required=True)
    a.add_argument("--on")
    sub.add_parser("worklist")
    g = sub.add_parser("gitignore")
    g.add_argument("--write", action="store_true")
    x = sub.add_parser("exclude")
    x.add_argument("--write", action="store_true")
    a_ = ap.parse_args(argv)

    if a_.cmd == "take":
        on = a_.on or _today()
        reason = f"addendum {a_.addendum}" if a_.addendum else "manual"
        snap = ES.take(repo, on, paths=a_.path, reason=reason)
        tip = snap.commit or ES.newest(repo)
        print(f"{'SNAPSHOT ' + snap.commit[:12] if snap.commit else 'UNCHANGED — newest is ' + (tip or '')[:12]}"
              f" on {ES.BRANCH}: {len(snap.captured)} captured, {len(snap.carried)} carried")
        for p in sorted(snap.absent):
            # CL-1071: the absence is recorded, so the token below cites it
            print(f"  ABSENT {p}: looked for on {on} and not there; recorded")
        for p, why in sorted(snap.not_captured.items()):
            if p not in snap.absent:
                print(f"  NOT captured {p}: {why}")
            else:
                print(f"  LOST {p}: the branch held it and it is gone; the held copy is carried")
        for p, why in sorted(snap.notes.items()):
            print(f"  note {p}: {why}")
        if tip:
            print(f"cite it as: evidence@{tip[:12]}   (one store: evidence@{tip[:12]}:data/...)")
        return 0
    if a_.cmd == "list":
        tip = ES.newest(repo)
        if not tip:
            print("no evidence snapshot yet")
            return 0
        log = ES._git(repo, "log", "--format=%H %s", ES.REF).stdout.decode()
        print(log.strip())
        return 0
    if a_.cmd == "show":
        meta = ES.manifest_meta(repo, a_.commit)
        if not meta:
            print(f"{a_.commit}: no manifest — not an evidence snapshot")
            return 1
        print(json.dumps({k: v for k, v in meta.items() if k not in ("stores", "absent")}, indent=1))
        for p, e in sorted(meta["stores"].items()):
            print(f"  {p}: {e['rows']} rows, {e['bytes']} bytes, captured {e['captured_on']}")
        for p, e in sorted((meta.get("absent") or {}).items()):
            print(f"  {p}: ABSENT, checked {e['checked_on']} (first {e['first_checked_on']})")
        print(f"reachable from {ES.BRANCH}: {ES.reachable(repo, a_.commit)}")
        return 0
    if a_.cmd == "restore":
        e = ES.restore_to(repo, a_.commit, a_.path, a_.to)
        print(f"wrote {a_.to}: {e['rows']} rows captured {e['captured_on']}; the live "
              f"store was NOT touched — compare, then move it yourself, then "
              f"`accept {a_.path} --reason ...`")
        return 0
    if a_.cmd == "status":
        tip = ES.newest(repo)
        meta = ES.manifest_meta(repo, tip) if tip else {}
        print(f"newest snapshot: {(tip or 'none')[:12]} taken {meta.get('taken_on', '-')}")
        bad = 0
        for loop in LS.GUARDED:
            v = SF.restart_guard(repo, loop)
            bad += not v.ok
            word = "REFUSE" if not v.ok else ("NOT JUDGED" if not v.judged else "OK")
            print(f"  {loop:9s} {word}  {v.reason() or v.note}")
            for rd in v.readings:
                print(f"      {rd.path}: {rd.state} {rd.detail}")
        # R-CL240-1: what a guard that could not judge led the manager to do
        nj = SF.not_judged_rows(repo)
        if nj:
            print(f"not judged: {len(nj)} row(s) on record; newest:")
            for r in nj[-5:]:
                print(f"  {r.get('on', '?')} {r.get('loop', '?')} {r.get('action', '?')}: "
                      f"{r.get('outcome', '?')} - {r.get('note', r.get('unreadable', ''))}")
        return 1 if bad else 0
    if a_.cmd == "accept":
        row = SF.Floors(repo).accept(a_.path, a_.reason, a_.on or _today())
        print(f"floor for {a_.path} set: {row['new']} (was {row['old']}); logged")
        if row["new"] is None:
            # gone on purpose: the drift receipt stops reading it as `lost`
            LS.retire(repo, a_.path, a_.reason, a_.on or _today())
            print(f"{a_.path} retired from the drift receipt's `lost` list")
        return 0
    if a_.cmd == "worklist":
        for p in LS.tracked_leaving(repo):
            print(p)
        return 0
    if a_.cmd == "gitignore":
        gi = os.path.join(repo, ".gitignore")
        # newline="" both ways: the file carries mixed line endings (62 CRLF of
        # 84 lines on 2026-10-12) and every byte outside the block must survive
        text = open(gi, encoding="utf-8", newline="").read() if os.path.exists(gi) else ""
        # CL-237: the block also takes stores born AFTER the act — a class
        # that leaves git, untracked and not ignored (`drift`'s `exposed`).
        # Before, only stores leaving the index entered it, so a store born
        # later stayed deletable by `clean -fd` and `stash -u`.
        d = LS.drift(repo)
        paths = sorted(set(LS.ignored_block_paths(text)) | set(d["tracked_leaving"])
                       | set(d["exposed"]))
        if not a_.write:
            print(LS.gitignore_block(paths), end="")
            return 0
        new = LS.splice_gitignore(text, paths)
        if LS.GITIGNORE_BEGIN not in text and not new.startswith(text):
            print("REFUSED: appending the block would change bytes outside it")
            return 1
        old_lines = [ln for ln in text.splitlines() if ln not in new.splitlines()]
        if old_lines:
            print(f"REFUSED: the splice would drop {len(old_lines)} line(s) outside the block")
            return 1
        # CL-637: a line-membership check cannot see an ADDED line; the bytes
        # before and after the block must be the bytes that were there
        if LS.GITIGNORE_BEGIN in text and LS.outside_block(new) != LS.outside_block(text):
            print("REFUSED: the splice would change bytes outside the block")
            return 1
        with open(gi, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        print(f".gitignore: block of {len(paths)} path(s) written")
        return 0
    if a_.cmd == "exclude":
        if not a_.write:
            d = LS.drift(repo)
            print(f"exposed now: {len(d['exposed'])}; the nightly would take each into "
                  f"{LS.exclude_path(repo)}")
            for p in d["exposed"]:
                print(f"  {p}")
            return 0
        try:
            w = LS.write_local_exclude(repo)
        except RuntimeError as exc:
            print(f"REFUSED: {exc}")
            return 1
        print(f"{w['exclude']}: block of {w['paths']} path(s); added {len(w['added'])}, "
              f"dropped {len(w['dropped'])}")
        for p in w["added"]:
            print(f"  + {p}")
        for p in w["dropped"]:
            print(f"  - {p}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
