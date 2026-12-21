r"""RECORD AN ASK — the day an item was put to Hussain, for S1-5's time to decide (F53 / CL-1124, R-CL1227-1).

    py -3.14 tools/record_ask.py --item R-CL1123-1 --class rulings --asked-on 2026-12-21 --by amos-assistant
    py -3.14 tools/record_ask.py --item CL-59 --class rulings --asked-on 2026-11-17 --witness 698c4bc7 --by A1

The one caller of `adaptive_apex.health.s42_instruments.record_ask` outside tests. Before it, nothing wrote
`data/health/s42_asks.jsonl`, so S1-5 could only read NOT_MET or UNMEASURED (CL-1124). Run it in the same
turn an item is put to him (amos-assistant, at the sitting). The recording day is read HERE, at the edge,
once (S8); `--asked-on` before it is a back-filled ask and is refused without `--witness`, the commit that
first carried the ask (R-CL1227-1, PROVISIONAL: research/R-F53-7-stage1-asks.md §3.6). Writes the LIVE
root's store (`--root`, default: this checkout).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.health import s42_instruments as S  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap =argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--item", required=True)
    ap.add_argument("--class", dest="klass", required=True, choices=S.CLASSES)
    ap.add_argument("--asked-on", required=True)
    ap.add_argument("--by", required=True)
    ap.add_argument("--witness")
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args(argv)
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        row = S.record_ask(a.root, item=a.item, klass=a.klass, asked_on=a.asked_on, recorded_on=today,
                           by=a.by, witness=a.witness)
    except ValueError as exc:
        print(f"REFUSED: {exc}")
        return 2
    print("RECORDED " + json.dumps(row, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
