"""The blind read at close (F149 / CL-619): plan it, run it for a finished close, and read the record.

    py -3.14 tools/blind_read.py plan CLUSTER                 # what a close of CLUSTER could read blind; writes nothing
    py -3.14 tools/blind_read.py close JOB_ID                 # run by the close runner once a close finishes
    py -3.14 tools/blind_read.py status                       # the forward record per model, and any DIED read

`close` is started by `tools/close_queue.py`'s runner for every finished close (CLOSED or NOT_CLOSED), once.
It reads the hand's rows from the board, the register from the vault's committed HEAD and the classes from
`adaptive_apex/health/benchmark.py`, and hands them to `adaptive_apex/governance/blind_close.py`. While no
model is ruled it records each readable row as NOT RUN and spends nothing; R-CL619-1 ruled Opus.

`status` prints, per model, the forward reads that passed out of those graded, with the Wilson 95% lower bound
beside them. **It assigns nothing**: a running bound checked after every read is not a qualification
(research/R-CL619-close-blind-read.md section 8, I1). It also prints the RP-BLIND-3 block (R-CL619-2: the
first 100 forward reads of one model, looked at once) and its quick read, informational only.

Exit 0 done, 1 refused, 2 misuse.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import blind_close as BC          # noqa: E402


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _live() -> Path:
    from adaptive_apex.governance import live_root as LR
    return Path(LR.live_root(REPO))


def _git(args):
    from adaptive_apex.governance.git_env import scrubbed
    r = subprocess.run(["git"] + list(args), cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=scrubbed())
    return r.returncode, r.stdout


def _register() -> str:
    from adaptive_apex.governance.git_env import scrubbed
    from adaptive_apex.governance.vault_path import vault_root
    r = subprocess.run(["git", "-C", str(vault_root()), "show", "HEAD:05-build/open-items.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=scrubbed())
    if r.returncode != 0:
        raise SystemExit("the vault register could not be read at its committed HEAD")
    return r.stdout


def _hand(cluster: str, live: Path):
    from adaptive_apex.governance import assignments as AS
    hist = AS.load().get(cluster) or []
    return hist[-1] if hist else None


def entries_for(cluster: str, live: Path):
    from adaptive_apex.health.benchmark import FAULT_CLASS
    a = _hand(cluster, live)
    if a is None:
        return None, []
    return a, BC.plan(a.all_rows, _register(), FAULT_CLASS, _git)


def cmd_plan(a) -> int:
    hand, entries = entries_for(a.cluster, _live())
    if hand is None:
        print(f"REFUSED: the board has no hand of {a.cluster}")
        return 1
    print(f"{hand.key} ({hand.state}), {len(entries)} row(s); model ruled: {BC.READ_MODEL or 'NONE'} (R-CL619-1)")
    for e in entries:
        print(f"  {e['cl']}: {e['status']}" + (f" - {e['why']}" if e.get("why") else "")
              + (f" (fix {str(e.get('fix_commit'))[:10]})" if e.get("fix_commit") else ""))
    return 0


def cmd_close(a) -> int:
    from adaptive_apex.governance import close_queue as CQ
    live = _live()
    job = CQ.fold(CQ.read(live / CQ.RECORD_REL)).get(a.job)
    if job is None or job.state != CQ.DONE:
        print(f"REFUSED: {a.job} is not a finished close")
        return 1
    if job.outcome not in BC.OUTCOMES_READ:
        print(f"{a.job} finished {job.outcome}: nothing was closed, nothing to read")
        return 0
    hand, entries = entries_for(job.cluster, live)
    rows = BC.run_close({"id": job.id, "cluster": job.cluster, "hand": hand.key if hand else None}, entries,
                        record=live / BC.RECORD_REL, t=_now(), repo=str(REPO))
    print("\n".join(BC.report_lines(BC.read_record(live / BC.RECORD_REL), job.id)) or f"{a.job}: already planned")
    return 0


def cmd_status(a) -> int:
    from adaptive_apex.governance.role_cases import wilson_lower
    rows = BC.read_record(_live() / BC.RECORD_REL)
    t = BC.tally(rows)
    print(f"model ruled for the close's read: {BC.READ_MODEL or 'NONE'} (R-CL619-1)")
    if not t:
        print("no forward read graded yet")
    for m, (k, n) in sorted(t.items()):
        print(f"  {m}: {k}/{n} agree on the file; Wilson 95% lower {wilson_lower(k, n):.3f} "
              "(recorded, assigns nothing)")
    from adaptive_apex.governance import agent_roles as AR
    for m in sorted(set(t) | ({BC.READ_MODEL} if BC.READ_MODEL else set())):
        b = AR.forward_block(rows, m)
        line = f"  RP-BLIND-3 block, {m}: {b['status']} {b['n']}/{b['of']}"
        if b["status"] == "COMPLETE":
            line += f", {b['k']} agree, Wilson 95% lower {b['lower']:.3f}, {b['verdict']}"
        print(line)
        q = b["quick_read"]
        bits = [f"history RP-BLIND-2 {q['history']['k']}/{q['history']['n']} (lower {q['history']['lower']:.3f})"
                ] if "history" in q else []
        if "forward" in q:
            bits.append(f"first {q['forward']['n']} forward {q['forward']['k']}/{q['forward']['n']} "
                        f"(lower {q['forward']['lower']:.3f})")
        print("    quick read (informational only, decides nothing): " + ("; ".join(bits) or "none yet"))
    for d in BC.died(rows):
        print(f"  DIED: {d.get('job')} {d.get('cl')} on {d.get('model')} at {d.get('t')}")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("cluster")
    c = sub.add_parser("close")
    c.add_argument("job")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "close": cmd_close, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())
