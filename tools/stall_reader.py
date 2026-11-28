"""The coordinator's stall reader (F149 / CL-616 role 2, duty 2: CATCH STALLS FIRST). Read-only.

    py -3.14 tools/stall_reader.py                 # every reading, its thresholds and n
    py -3.14 tools/stall_reader.py --since 2026-10-15 --json

Reads the board, the builder progress log, the close queue and the route's commits (Commit-Session
trailer) once, and prints SILENT_HAND, LATE_CLOSE and BOUND_NO_HAND. Thresholds are the p90 of each
record's own history (`adaptive_apex/governance/stall_reader.py`). It writes nothing. The clock is read
once, here, at the edge.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import build_progress as BP  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import stall_reader as SR  # noqa: E402

#: the default history window, chosen a priori: the coordinator role's record since its start (addendum 718,
#: 2026-10-15), the same window section 10.5's baseline was measured on
DEFAULT_SINCE = "2026-10-15"


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", default=DEFAULT_SINCE, help="history from this date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-registry", action="store_true", help="do not read the session registry")
    a = ap.parse_args(argv)
    live = Path(LR.live_root(None))
    registry = None
    if not a.no_registry:
        from adaptive_apex.governance import shell_law as SL
        registry = BP.registry_names(SL.SESSIONS_DIR, BP.pid_alive) if os.path.isdir(SL.SESSIONS_DIR) else None
    now = time.time()
    res = SR.read_all(now=now, **SR.load(live, live, since=a.since, registry=registry))
    if a.json:
        print(json.dumps({"now": now, "open_hands": res["open_hands"],
                          "hand_threshold": res["hand_threshold"].text(),
                          "close_threshold": res["close_threshold"].text(),
                          "stalls": [dict(kind=s.kind, session=s.session, cluster=s.cluster,
                                          hours=round(s.silent_s / 3600, 2), detail=s.detail, **s.extra)
                                     for s in res["stalls"]]}, indent=1))
        return 0
    print(f"open hands: {res['open_hands']}; hand silence threshold {res['hand_threshold'].text()}; "
          f"close threshold {res['close_threshold'].text()}")
    for s in res["stalls"]:
        print(s.line())
        if s.extra.get("next"):
            print(f"    newest progress next: {s.extra['next'][:200]}")
    if not res["stalls"]:
        print("no stall")
    return 0


if __name__ == "__main__":
    sys.exit(main())
