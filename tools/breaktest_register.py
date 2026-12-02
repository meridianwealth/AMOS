r"""Register a build's break test in the lens record (F231 / CL-881, R-CL881-1, PROVISIONAL).

    py -3.14 tools/breaktest_register.py prescribe CLUSTER --claim-type BUILD --claim "TEXT" --session ID
    py -3.14 tools/breaktest_register.py perform TEST_ID --note research/R-....md --session ID
    py -3.14 tools/breaktest_register.py caught TEST_ID --by "ITEM" --found later|in_test [--fault CL-N] --session ID
    py -3.14 tools/breaktest_register.py status CLUSTER

THE GAP, NAMED (R3). X24's break-test lens (ratified, addendum 602) is measured from
`data/research/break_tests.jsonl` through `adaptive_apex/research/breaktest_record.py`, and
nothing wrote it after 2026-10-06: FIX_DRILL step 14 runs the seven pre-adoption items and
never named the lens or the record (R-CL881-1 step 1: 0 of 487 break tests named two lens
items). This is the one writer, used at step 14.

  * `prescribe` writes PRESCRIBED from the claim type BEFORE the break test (ARCH-06 §25), and
    prints the section the note must carry: one line per prescribed item.
  * `perform` does NOT take the builder's word. It reads the note's `### Break test <id>`
    section and counts an item performed only where its line carries an artefact
    (`breaktest_record.performed_from_note`); the rest are SKIPPED, and that gap is the skim.
  * `caught` records a fault and what caught it. `--found in_test` for a catch the break test
    made itself (reported, never counted: it cannot fall outside the prescription); `later`
    for a fault found afterwards by anyone, which is what the misclassification rate counts.

Every row goes through `breaktest_record.record` (the §25 order check, under the store's
lock), into the LIVE tree's store (`live_root`), so a worktree writes the one record. The
date is read once here at the edge and stored as `on`; no rate reads it.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import breaktest_record as BR     # noqa: E402


def store_path(root=None) -> str:
    from adaptive_apex.governance.live_root import live_root
    return os.path.join(str(live_root(root)), BR.STORE_REL)


def next_seq(rows) -> int:
    return max([r.get("seq") for r in rows if isinstance(r.get("seq"), int)] or [0]) + 1


def tests_for(rows, cluster: str):
    return [r for r in rows if r.get("kind") == BR.PRESCRIBED
            and str(r.get("test_id", "")).startswith(cluster + "#")]


def prescribe(path, cluster, claim_type, claim, session, on):
    rows = BR._read(path)
    tid = f"{cluster}#{len(tests_for(rows, cluster)) + 1}"
    p = BR.prescribe(tid, claim=claim, claim_type=claim_type, seq=next_seq(rows))
    row = dict(p.row(), cluster=cluster, session=session, on=on)
    BR.record(path, row)
    return row


def perform(path, test_id, note_text, session, on):
    rows = BR._read(path)
    pres = next((r for r in rows if r.get("kind") == BR.PRESCRIBED and r.get("test_id") == test_id), None)
    if pres is None:
        raise BR.BreakTestRecordMisuse(f"{test_id!r} has no prescription: prescribe it before the break test")
    items = tuple(pres.get("items") or ())
    done = BR.performed_from_note(note_text, test_id, items)
    row = {"kind": BR.PERFORMED, "test_id": test_id, "items": list(done), "seq": next_seq(rows),
           "read_from": "note artefacts", "session": session, "on": on}
    BR.record(path, row)
    return row, [i for i in items if i not in done]


def caught(path, test_id, by, found, fault, session, on):
    if found not in (BR.FOUND_IN_TEST, BR.FOUND_LATER):
        raise BR.BreakTestRecordMisuse(f"--found must be {BR.FOUND_IN_TEST} or {BR.FOUND_LATER}")
    rows = BR._read(path)
    row = {"kind": BR.CAUGHT, "test_id": test_id, "caught_by": by, "found": found,
           "seq": next_seq(rows), "fault": fault, "session": session, "on": on}
    BR.record(path, row)
    return row


def status_line(rows, cluster: str) -> str:
    """One advisory line for the hand-off check: did this cluster register a break test?"""
    ts = tests_for(rows, cluster)
    if not ts:
        return (f"BREAK TEST (R-CL881-1, PROVISIONAL, advisory): {cluster} registered NO break test in the "
                f"lens record; FIX_DRILL step 14 asks for one (tools/breaktest_register.py prescribe)")
    perf = {r.get("test_id") for r in rows if r.get("kind") == BR.PERFORMED}
    open_ = [t["test_id"] for t in ts if t["test_id"] not in perf]
    return (f"BREAK TEST (R-CL881-1, PROVISIONAL, advisory): {cluster} registered {len(ts)} test(s)"
            + (f"; not yet performed: {', '.join(open_)}" if open_ else ", each performed"))


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prescribe"); p.add_argument("cluster"); p.add_argument("--claim-type", required=True)
    p.add_argument("--claim", required=True); p.add_argument("--session", required=True)
    f = sub.add_parser("perform"); f.add_argument("test_id"); f.add_argument("--note", required=True)
    f.add_argument("--session", required=True)
    c = sub.add_parser("caught"); c.add_argument("test_id"); c.add_argument("--by", required=True)
    c.add_argument("--found", required=True); c.add_argument("--fault"); c.add_argument("--session", required=True)
    s = sub.add_parser("status"); s.add_argument("cluster")
    ap.add_argument("--store", help="a store other than the live record (tests)")
    a = ap.parse_args(argv)
    path = a.store or store_path()
    on = _dt.date.today().isoformat()
    try:
        if a.cmd == "prescribe":
            row = prescribe(path, a.cluster, a.claim_type, a.claim, a.session, on)
            print(f"PRESCRIBED {row['test_id']} ({row['claim_type']}) in {path}")
            print(f"\nWrite this section in the research note, one artefact per line, then run perform:\n")
            print(f"### Break test {row['test_id']}")
            for item in row["items"]:
                print(f"- {item} :: <a backticked command or path, a file:line, or a commit; or NOT PERFORMED>")
        elif a.cmd == "perform":
            text = open(a.note, encoding="utf-8").read()
            row, skipped = perform(path, a.test_id, text, a.session, on)
            print(f"PERFORMED {a.test_id}: {len(row['items'])} evidenced, {len(skipped)} skipped"
                  + (f" ({'; '.join(skipped)})" if skipped else ""))
        elif a.cmd == "caught":
            row = caught(path, a.test_id, a.by, a.found, a.fault, a.session, on)
            print(f"CAUGHT {a.test_id} by {a.by!r} ({a.found})")
        else:
            print(status_line(BR._read(path), a.cluster))
    except BR.BreakTestRecordMisuse as exc:
        print(f"REFUSED: {exc}")
        return 2
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
