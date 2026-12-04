"""The shadow exit's door (F246 / CL-920 R-CL920-1 E-B, RULED ledger addendum 1591; CL-1054).

A shadowed health question whose would-be alarm fires on an unseen instance raises a line to the reader
(amos-assistant) at each session start. The reader judges it here:

    py -3.14 tools/shadow_exit.py lines [--on DAY]
    py -3.14 tools/shadow_exit.py answer QUESTION "KEY" caught|false --by SESSION --why TEXT [--on DAY]

"caught" passes the change's hand-typed prospective check at the detector gate, so the question leaves shadow
at the next nightly; "false" keeps it in shadow and is counted. A key that is not raised and unanswered on the
day is refused. The answer is appended to the live store `data/health/shadow_exit_answers.jsonl` under the live
root, whichever tree this runs from. `--on` defaults to today's UTC date, read here at the door, never inside
the rule.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ln = sub.add_parser("lines")
    ln.add_argument("--on")
    an = sub.add_parser("answer")
    an.add_argument("question")
    an.add_argument("key")
    an.add_argument("word", choices=("caught", "false"))
    an.add_argument("--by", required=True)
    an.add_argument("--why", required=True)
    an.add_argument("--on")
    a = ap.parse_args(argv)
    from adaptive_apex.governance import live_root
    from adaptive_apex.health import shadow_exit as SX
    on = a.on or datetime.now(timezone.utc).date().isoformat()
    live = live_root.live_root(ROOT)
    reg = SX.hand_shadowed()
    if a.cmd == "lines":
        out = SX.lines(SX.state(SX.read_rows(live, reg), SX.read_answers(live), on, reg))
        print("\n".join(out) if out else f"no shadow-exit line raised and unanswered on {on}")
        return 0
    try:
        row = SX.answer(live, a.question, a.key, a.word, by=a.by, why=a.why, today=on, registered=reg)
    except ValueError as e:
        print(f"REFUSED: {e}")
        return 2
    print("RECORDED " + json.dumps(row, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
