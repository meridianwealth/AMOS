r"""The nightly backup — one run (F104 / CL-368, option (A) ruled in ledger
addendum 863). The library is `adaptive_apex/governance/backup.py`.

    py -3.14 scripts/run_backup.py --dry-run                 # guard + plan, writes nothing
    py -3.14 scripts/run_backup.py --dest D:\AMOS-backup     # copy, drill when due, record
    py -3.14 scripts/run_backup.py --dest D:\AMOS-backup --push --ssh-key PATH
    py -3.14 scripts/run_backup.py --status                  # the record's reading

OUTWARD ACTS ARE OFF UNLESS NAMED. `--push` sends the two declared refs to
GitLab; without it nothing leaves the machine. The copy goes where `--dest`
says. Registering the scheduled task that runs this with `--push`, creating the
deploy key and the first run are Hussain's acts (addenda 859 and 863):
`scripts/register_backup_task.ps1` is the task, written and NOT run.

ORDER, and why. The copy runs FIRST, so a push refused or failed never costs the
night's copy. The guard runs on every target whether or not an earlier one was
refused. The record row is appended LAST and always, success or not: a night on
which something failed must not look like a night on which nothing ran.

The clock is read once, here.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import backup as B  # noqa: E402

DEFAULT_DEST = r"D:\AMOS-backup"


def targets(live: str, vault: str):
    """The two declared destinations (addendum 863: "pushes only the repo trunk
    and the vault master"). The URLs are the ones configured on 2026-10-23."""
    return [B.Target("repo", live, "origin", "git@gitlab.com:meridian-wealth-group/amos.git",
                     "refs/heads/m14/kc4-spa-and-library-backtesting"),
            B.Target("vault", vault, "origin", "git@gitlab.com:meridian-wealth-group/amos-vault.git",
                     "refs/heads/master")]


def code_registry(ts, name: str):
    """The (repository, ref) whose committed `tools/fold_clusters.py` supplies G4's registered ids for target
    `name` (F104 / CL-1105, Hussain 2026-12-08, option (a)). The repo target reads its own pushed head (None, as
    CL-1073 built); every other target (the vault, which has no table) reads the CODE repo at the ref the repo
    target pushes. No repo target declared: None, and the vault's own absent table skips nothing (fails closed)."""
    if name == "repo":
        return None
    code = next((t for t in ts if t.name == "repo"), None)
    return (code.path, code.ref) if code is not None else None


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", default=DEFAULT_DEST)
    ap.add_argument("--push", action="store_true", help="push the declared refs (an outward act)")
    ap.add_argument("--ssh-key", default=os.environ.get("AMOS_BACKUP_SSH_KEY"),
                    help="the deploy key (default: AMOS_BACKUP_SSH_KEY, else the ssh default)")
    ap.add_argument("--no-copy", action="store_true")
    ap.add_argument("--drill", choices=("due", "always", "never"), default="due")
    ap.add_argument("--drill-every-days", type=int, default=B.DRILL_EVERY_DAYS)
    ap.add_argument("--store-drill", choices=("due", "always", "never"), default="due",
                    help="the quarterly store-restore drill against the live tree (CL-974)")
    ap.add_argument("--keep-daily", type=int, default=B.KEEP_DAILY)
    ap.add_argument("--keep-weekly", type=int, default=B.KEEP_WEEKLY)
    ap.add_argument("--keep-monthly", type=int, default=B.KEEP_MONTHLY)
    ap.add_argument("--dry-run", action="store_true", help="guard and plan only; nothing written or sent")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)

    from adaptive_apex.governance import live_root, vault_path
    now = time.time()                                     # the one clock read
    stamp = _dt.date.fromtimestamp(now).isoformat()
    live = live_root.live_root()
    vault = str(vault_path.vault_root())
    rec_path = B.record_path(live)
    rows = B.read_records(rec_path)

    if a.status:
        print(json.dumps(B.reading(rows, now, drill_every_days=a.drill_every_days), indent=1))
        return 0

    ts = targets(live, vault)
    ssh = B.ssh_command(a.ssh_key)
    row = {"kind": "run", "stamp": stamp, "epoch": now, "dest": a.dest, "push_enabled": a.push,
           "pushes": [], "refusals": {}, "copy_ok": None, "drill_ok": None}

    # 1. the guard, on every target, before anything is written or sent
    guards = {}
    for t in (ts if (a.push or a.dry_run) else []):          # a copy-only night reads no remote
        rh, err = B.remote_head(t.path, t.remote, t.ref, ssh=ssh)
        if err:
            guards[t.name] = (None, err)
            continue
        guards[t.name] = (B.guard(t.path, t, rh, allowed=ts, registry=code_registry(ts, t.name)), None)
    if a.dry_run:
        for t in ts:
            g, err = guards[t.name]
            print(f"{t.name}: " + (f"remote unreadable: {err}" if err else
                                   f"{g.outgoing} outgoing, " + ("PASS" if g.ok else
                                   "REFUSED " + "; ".join(f"{f.code} {f.why}" for f in g.findings))))
        print(f"copy: would write {os.path.join(a.dest, stamp)}; drill "
              + ("due" if B.drill_due(rows, stamp, a.drill_every_days) else "not due"))
        return 0

    # 2. the copy, then the drill when due, then retention
    if not a.no_copy:
        c = B.copy_estate(live, {"repo": live, "vault": vault}, a.dest, stamp)
        row.update(copy_ok=c.ok, copy_path=c.path, copy_files=c.files, copy_bytes=c.bytes,
                   manifest_sha256=c.manifest_sha256, copy_error=c.error, torn=len(c.torn), skipped=c.skipped[:20])
        due = a.drill == "always" or (a.drill == "due" and B.drill_due(rows, stamp, a.drill_every_days))
        if c.ok and due:
            with tempfile.TemporaryDirectory(prefix="amos_drill_") as scratch:
                d = B.restore_drill(c.path, scratch)
            row.update(drill_ok=d.ok, drill_s=d.seconds, drill_checked=d.checked, drill_problems=d.problems[:10])
        # CL-974: the quarterly store-restore drill, the night's own copy diffed
        # against the live tree minutes after it was taken ("now" is its start)
        sdue = a.store_drill == "always" or (a.store_drill == "due" and B.drill_due(
            rows, stamp, B.STORE_DRILL_EVERY_DAYS, key="store_drill_ok"))
        if c.ok and sdue:
            with tempfile.TemporaryDirectory(prefix="amos_sdrill_") as scratch:
                s = B.store_restore_drill(c.path, live, scratch, copy_started_epoch=now)
            row.update(store_drill_ok=s.ok, store_drill_s=s.seconds, store_drill_problems=s.problems[:10],
                       store_drill_problem_count=len(s.problems),
                       store_drill={k: getattr(s, k) for k in ("stores", "restored", "held", "grown_rows",
                                                               "unchanged", "changed_since", "born_since",
                                                               "gone_since")})
        if c.ok:
            verified = [r["stamp"] for r in rows if r.get("copy_ok") and r.get("drill_ok") is not False]
            verified.append(stamp)
            pr = B.prune(a.dest, verified=verified, daily=a.keep_daily, weekly=a.keep_weekly,
                         monthly=a.keep_monthly)
            # F104 / CL-1038: a copy or partial the prune could not remove is recorded, never dropped
            row.update(pruned=pr["deleted"], partials_cleared=pr["partials_cleared"],
                       not_cleared=pr.get("not_cleared", []))
    else:
        row["copy_ok"] = None

    # 3. the pushes
    for t in (ts if a.push else []):
        g, err = guards[t.name]
        entry = {"target": t.name, "ref": t.ref}
        if g is not None and g.acknowledged:
            # CL-727: the reviewed G4 findings this run skipped, by commit, path, line and kind (no value)
            entry["acknowledged"] = list(g.acknowledged)
        if g is not None:
            # F280 / CL-1129: how many private values armed G4's private_id rule (a count, never a value)
            entry["private_ids_armed"] = g.private_ids_armed
        if err:
            entry.update(attempted=False, pushed=False, error=err)
        elif not g.ok:
            entry.update(refused=True, secret=g.secret, attempted=False, pushed=False)
            row["refusals"][t.name] = [f"{f.code} {f.why}" for f in g.findings]
        else:
            p = B.push(t.path, t, g, ssh=ssh)
            entry.update(attempted=True, pushed=p.pushed, matches=p.matches, local_head=p.local_head,
                         remote_head_after=p.remote_head_after, error=p.error, outgoing=g.outgoing)
        row["pushes"].append(entry)

    # 3b. the remote restore drill (CL-749), on the copy drill's ruled monthly
    # cadence (863): each remote the record says acknowledged a head is cloned
    # back and that head found in it. A read, never a send; push nights only.
    rdue = a.drill == "always" or (a.drill == "due" and B.drill_due(rows, stamp, a.drill_every_days,
                                                                     key="remote_drill_ok"))
    expect = B.remote_expectations(row["pushes"], rows) if a.push and rdue else {}
    if expect:
        with tempfile.TemporaryDirectory(prefix="amos_rdrill_") as scratch:
            res = [B.remote_drill(t, expect[t.name], scratch, ssh=ssh) for t in ts if t.name in expect]
        row["remote_drill"] = [{"target": d.target, "ok": d.ok, "s": d.seconds, "head": d.head,
                                "problems": d.problems[:5]} for d in res]
        row["remote_drill_ok"] = all(d.ok for d in res)

    # 4. the record, always
    B.append_record(row, rec_path)
    print(json.dumps(B.reading(B.read_records(rec_path), now, drill_every_days=a.drill_every_days), indent=1))
    bad = (row["copy_ok"] is False or row.get("drill_ok") is False or row.get("remote_drill_ok") is False
           or row.get("store_drill_ok") is False
           or any(p.get("refused") or (p.get("attempted") and not p.get("matches")) for p in row["pushes"]))
    return 1 if bad else 0


if __name__ == "__main__":
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("backup")
    except Exception:
        pass
    sys.exit(main())
