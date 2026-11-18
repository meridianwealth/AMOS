"""The receipt chain against its out-of-tree anchor (F58 / CL-404).

    py -3.14 tools/receipt_anchor.py status
    py -3.14 tools/receipt_anchor.py accept --reason "..." --on YYYY-MM-DD

`status` prints how the live chain stands against its mirror (SAME, BEHIND,
AHEAD, DIVERGED, FIRST or UNANCHORED), the chain's own verify posture, whether
the NEXT append would be taken (`receipts.append_readiness` — the reading the
P1 alert RECEIPT CHAIN REFUSING pages on, F116 / CL-405) and the anchor's
newest events. READS only.

`accept` is a PERSON's act: the chain as it now is becomes its anchor. Use it
after a deliberate repair, or to resolve DIVERGED once you know which rows are
the true ones — the anchor refuses every append until then. It refuses a chain
that does not verify. Logged with its reason in the anchor's event file.

A chain that is BEHIND heals itself at the next append (`HEAL_POLICY =
"heal"`); nothing here is needed for that. See `adaptive_apex/reporting/receipts.py`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.reporting import receipts  # noqa: E402


def main(argv=None, repo: str = REPO) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    a = sub.add_parser("accept")
    a.add_argument("--reason", required=True)
    a.add_argument("--on", required=True, help="the act's date, YYYY-MM-DD")
    args = ap.parse_args(argv)
    path = receipts.chain_path(repo)
    if args.cmd == "status":
        pos = receipts.anchor_posture(path)
        ver = receipts.verify(path)
        print(f"anchor: {pos['posture']} (chain {pos['rows_chain']} rows, "
              f"mirror {pos['rows_mirror']} rows); policy {receipts.HEAL_POLICY}")
        print(f"verify: {ver['posture']} ({ver['reason']})")
        rd = receipts.append_readiness(path)
        print("next append: " + ("TAKEN" if rd["ready"] else f"REFUSED ({rd['cause']}): {rd['reason']}")
              + (" (a heal is pending)" if rd["heal_pending"] else ""))
        adir = receipts.anchor_dir(path)
        ev = os.path.join(adir, receipts.ANCHOR_EVENTS) if adir else None
        if ev and os.path.exists(ev):
            with open(ev, encoding="utf-8") as fh:
                rows = [ln for ln in fh if ln.strip()]
            for ln in rows[-5:]:
                print("  " + json.dumps(json.loads(ln), sort_keys=True))
        return 0 if pos["posture"] in (receipts.SAME, receipts.FIRST, receipts.UNANCHORED) else 1
    row = receipts.accept(path, reason=args.reason, on=args.on)
    print(f"accepted: the mirror now holds {row['rows_chain']} rows "
          f"(was {row['rows_mirror_before']}); logged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
