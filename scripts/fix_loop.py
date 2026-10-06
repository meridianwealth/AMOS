"""The fixing agent's side of the fault-to-fix loop (`adaptive_apex/health/fix_loop.py`).

    python scripts/fix_loop.py queue [--role engineering] [--top 8]
    python scripts/fix_loop.py take   ROW
    python scripts/fix_loop.py pack     ROW                 # the evidence pack — NO diagnosis in it
    python scripts/fix_loop.py diagnose ROW --klass K06 --locus PATH --gap TEXT --alt TEXT [--alt TEXT]
    python scripts/fix_loop.py contract ROW --quiet QID [--quiet QID] --unmoved QID [...] --by YYYY-MM-DD
    python scripts/fix_loop.py prove    ROW --plant TESTNODE --twin TESTNODE --note research/R-....md
    python scripts/fix_loop.py record   ROW --commit SHA [--addendum N]
    python scripts/fix_loop.py read     ROW --reader ID --perspective consumer|store|ruling --klass K.. --locus PATH --gap TEXT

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
    a = ap.parse_args(argv)
    today = _dt.date.today().isoformat()          # THE ONE CLOCK READ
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


if __name__ == "__main__":
    raise SystemExit(main())
