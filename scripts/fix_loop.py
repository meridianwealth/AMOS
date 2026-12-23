"""The fixing agent's side of the fault-to-fix loop (`adaptive_apex/health/fix_loop.py`).

    python scripts/fix_loop.py queue [--role engineering] [--top 8]
    python scripts/fix_loop.py take   ROW
    python scripts/fix_loop.py pack     ROW                 # the evidence pack — NO diagnosis in it
    python scripts/fix_loop.py diagnose ROW --klass K06 --locus PATH --gap TEXT --alt TEXT [--alt TEXT]
    python scripts/fix_loop.py contract ROW --quiet QID [--quiet QID] --unmoved QID [...] --by YYYY-MM-DD
    python scripts/fix_loop.py prove    ROW --plant TESTNODE --twin TESTNODE --note research/R-....md
    python scripts/fix_loop.py record   ROW --commit SHA [--addendum N]
    python scripts/fix_loop.py read     ROW --reader ID --perspective consumer|store|ruling --klass K.. --locus PATH --gap TEXT
    python scripts/fix_loop.py progress CLUSTER --step N --next TEXT [--file P ...] [--commit SHA ...] [--evidence TEXT] [--note research/R-....md ...]
    python scripts/fix_loop.py show     [CLUSTER]           # where this session's open hands are (or one cluster's)
    python scripts/fix_loop.py dead-holders                 # claims whose session the registry shows not running

`progress`, `show` and `dead-holders` are F148 / CL-615's: a board HAND's
progress in the same builder log (`fix_loop.hand_event`), opened by the board,
so a compaction, a restart or a re-hand resumes where the build was. The
session is `--session` or AMOS_SESSION; the stores are the LIVE tree's, read
from a linked worktree through `live_root`.

`read` is the BLIND READER's verb, not the builder's: a different session reads
`pack` (which carries no diagnosis), names the gap from one assigned
perspective, and writes its own log. The judgement audit (fix_judgement.py)
refuses `proved` until the diagnosis, the contract, a conforming note and —
where required — an agreeing blind read are on record.

The agent's verbs only. There is no `close`: a row closes when the checker's
detector has read GREEN for three run days (the checker's step, nightly). A
proof is not the agent's say-so: `prove` RUNS the plant and the twin with
pytest and appends `proved` only when both pass and they are two different
tests (R-24 (a) — the RED-on-the-fault side was the plant before the fix; the
twin is the healthy side that must stay quiet). `record` refuses a commit git
does not know. The date is read once, here at the edge.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import fix_loop as fl  # noqa: E402

HEALTH = os.path.join(REPO, "data", "health")


def _pytest(node: str) -> bool:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
                       cwd=REPO, capture_output=True, text=True)
    return r.returncode == 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("queue"); q.add_argument("--role", default="engineering"); q.add_argument("--top", type=int, default=fl.WIP_CAP)
    t = sub.add_parser("take"); t.add_argument("row")
    p = sub.add_parser("prove"); p.add_argument("row"); p.add_argument("--plant", required=True); p.add_argument("--twin", required=True)
    p.add_argument("--note", required=True)
    pk = sub.add_parser("pack"); pk.add_argument("row")
    dg = sub.add_parser("diagnose"); dg.add_argument("row"); dg.add_argument("--klass", required=True)
    dg.add_argument("--locus", required=True); dg.add_argument("--gap", required=True)
    dg.add_argument("--alt", action="append", default=[])
    ct = sub.add_parser("contract"); ct.add_argument("row"); ct.add_argument("--quiet", action="append", default=[])
    ct.add_argument("--unmoved", action="append", default=[]); ct.add_argument("--by", required=True)
    rd = sub.add_parser("read"); rd.add_argument("row"); rd.add_argument("--reader", required=True)
    rd.add_argument("--perspective", required=True); rd.add_argument("--klass", required=True)
    rd.add_argument("--locus", required=True); rd.add_argument("--gap", required=True)
    r = sub.add_parser("record"); r.add_argument("row"); r.add_argument("--commit", required=True); r.add_argument("--addendum")
    pg = sub.add_parser("progress"); pg.add_argument("cluster"); pg.add_argument("--step", type=int, required=True)
    pg.add_argument("--next", required=True); pg.add_argument("--file", action="append", default=[])
    pg.add_argument("--commit", action="append", default=[]); pg.add_argument("--evidence")
    pg.add_argument("--note", action="append", default=[],
                    help="F167 / CL-682: a research note under research/, COMMITTED at this tree's HEAD")
    pg.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    sh = sub.add_parser("show"); sh.add_argument("cluster", nargs="?")
    sh.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    sub.add_parser("dead-holders")
    a = ap.parse_args(argv)
    now = _dt.datetime.now(_dt.timezone.utc)      # THE ONE CLOCK READ
    today = now.date().isoformat()
    if a.cmd in ("progress", "show", "dead-holders"):
        return _spine(a, today, now.strftime("%H:%M:%SZ"))
    if a.cmd == "queue":
        rows = fl.load(HEALTH)
        items = [x for x in fl.queue(rows, today) if a.role in ("all", x["role"])][: a.top]
        for x in items:
            print(f"{x['exposure']:>8} {x['state']:24} {x['row']:60} {x['fix_class']} {x['opened_on']}")
        print(f"{len(items)} shown ({a.role})")
        return 0
    if a.cmd == "pack":
        a.row = fl.canon_row(a.row)
        r = fl.load(HEALTH).get(a.row)
        if r is None:
            print(f"REFUSED: no row {a.row}"); return 2
        m = r.get("meta") or {}
        from adaptive_apex.health.fix_judgement import ledger_detector
        det = ledger_detector(HEALTH, today)
        pack = {"row": a.row, "instance": r["instance"], "state": r["state"], "symptom": m.get("symptom"),
                "order_id": m.get("order_id"), "fix_class": m.get("fix_class"),
                "question_ids": m.get("question_ids"), "since": m.get("since"),
                "detector_days": det(m.get("question_ids") or [], fl.row_condition(a.row))}
        print(json.dumps(pack, indent=1, sort_keys=True))   # NO diagnosis, NO contract: the reader stays blind
        return 0
    try:
        if a.cmd == "read":
            from adaptive_apex.health.fix_judgement import reader_event
            e = reader_event(HEALTH, row=a.row, on=today, klass=a.klass, locus=a.locus, gap=a.gap,
                             perspective=a.perspective, reader_id=a.reader)
            print(json.dumps(e, sort_keys=True)); return 0
        if a.cmd == "diagnose":
            e = fl.agent_event(HEALTH, row=a.row, verb="diagnosed", on=today, klass=a.klass,
                               locus=a.locus, gap=a.gap, alternatives=a.alt)
            print(json.dumps(e, sort_keys=True)); return 0
        if a.cmd == "contract":
            e = fl.agent_event(HEALTH, row=a.row, verb="contracted", on=today, quiet=a.quiet,
                               unmoved=a.unmoved, by=a.by)
            print(json.dumps(e, sort_keys=True)); return 0
        if a.cmd == "take":
            e = fl.agent_event(HEALTH, row=a.row, verb="taken", on=today)
        elif a.cmd == "prove":
            if a.plant == a.twin:
                print("REFUSED: the plant and the twin must be two different tests"); return 2
            res = {n: _pytest(n) for n in (a.plant, a.twin)}
            if not all(res.values()):
                print(f"REFUSED: not proved — {res}"); return 2
            e = fl.agent_event(HEALTH, row=a.row, verb="proved", on=today, plant=a.plant, twin=a.twin,
                               note=a.note)
        else:
            ok = subprocess.run(["git", "cat-file", "-e", a.commit + "^{commit}"], cwd=REPO).returncode == 0
            if not ok:
                print(f"REFUSED: git does not know commit {a.commit}"); return 2
            e = fl.agent_event(HEALTH, row=a.row, verb="recorded", on=today, commit=a.commit,
                               addendum=a.addendum)
    except ValueError as exc:
        print(f"REFUSED: {exc}"); return 2
    print(json.dumps(e, sort_keys=True))
    return 0


def _committed_at_head(path: str) -> bool:
    """F167 / CL-682: is `path` in the commit this tree's HEAD names? A note in
    the working copy or a scratchpad is not, and a successor cannot read it."""
    import subprocess
    from adaptive_apex.governance import git_env as GE
    r = subprocess.run(["git", "cat-file", "-e", f"HEAD:{path}"], cwd=str(REPO),
                       env=GE.scrubbed(), capture_output=True)
    return r.returncode == 0


def _spine(a, today: str, at: str) -> int:
    """F148 / CL-615: the hand-progress verbs, on the LIVE tree's stores."""
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import build_progress as BP
    from adaptive_apex.governance import live_root as LR
    live = LR.live_root(REPO)
    health = os.path.join(str(live), "data", "health")
    board = AS._rows(AS.ledger_path())
    if a.cmd == "dead-holders":
        from adaptive_apex.governance import fold_claims as FC
        from adaptive_apex.governance import shell_law as SL
        st = FC.fold(FC.load(os.path.join(str(live), FC.LEDGER_REL)))
        # F247 / CL-1603: waiters are read too; a stopped waiter holds the queue behind it
        found = BP.dead_holders(st.active.values(), BP.registry_names(SL.SESSIONS_DIR, BP.pid_alive),
                                waiting=st.waiting)
        for d in found:
            print(f"{d['state']:6} {d['role']:7} {d['session']:40} {d['cluster']:34} {len(d['units'])} unit(s)")
        print(f"{len(found)} claim(s), held or waiting, whose session the session registry does not show running; "
              "nothing was released (a stopped WAITER is dropped by the next claim or release, or by "
              "py -3.14 tools/fold_claim.py drop-gone --by NAME, CL-1603)")
        return 0
    if not a.session:
        print("REFUSED: no session (pass --session or set AMOS_SESSION)"); return 2
    if a.cmd == "show":
        views = ([fl.hand_progress(fl._rows(fl.loop_paths(health)[1]), board, a.cluster)] if a.cluster
                 else fl.open_hand_progress(health, board, a.session))
        print(fl.progress_block(views, budget=10**6) if views else f"{a.session} holds no open hand")
        return 0
    try:
        e = fl.hand_event(health, board, cluster=a.cluster, session=a.session, verb="progressed",
                          on=today, at=at, step=a.step, next=a.next, files=a.file,
                          commits=a.commit, evidence=a.evidence, notes=a.note,
                          committed=_committed_at_head)
    except ValueError as exc:
        print(f"REFUSED: {exc}"); return 2
    try:                                    # the status line's cache; the record is already written
        BP.write_status(live, a.session, hand=f"{a.cluster}#{e['inst']}", step=e["step"],
                        next=e["next"], progress_on=f"{today} {at}")
    except Exception as exc:                # noqa: BLE001 - named, never silent
        print(f"(status cache not written: {type(exc).__name__}: {exc})")
    print(json.dumps(e, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
