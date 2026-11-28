"""The promotion's carried set follows the fault log (F118 / CL-753, session A7, 2026-11-16).

    py -3.14 tools/carried.py stale                                    # carries citing a FOLDED fault
    py -3.14 tools/carried.py retire CL-n --why TEXT --session S       # dry run: what would go
    py -3.14 tools/carried.py retire CL-n --why TEXT --session S --write
    py -3.14 tools/carried.py retire CL-n --to CL-m --why TEXT --session S --write   # re-point instead

`config/promotion_carried.json` lists failing nodes a promotion may carry, each citing an OPEN fault. Folding a
fault makes it not open, and `promotion.carried_problems` then refuses every entry still citing it, so the whole
promotion was refused on stale carries. A fold therefore RETIRES its fault's carries (the node is fixed: if it
still fails, the next promotion names it as a new failure, which is the honest signal) or RE-POINTS them to the
open fault that now names their failure. The set is shrink-only between promotions, and both acts keep it so: a
re-point changes a fault id, never adds a node.

Every act appends a dated sentence to the file's own `seeded` history. The file is written in its own format
(1-space indent, CRLF), and the bytes are proved to round-trip before anything is written. Nothing is committed
here: commit through tools/safe_commit.py.

(Dated correction, 2026-11-18, F118 / CL-842, session A7: "CRLF" above was the line ending of ONE checkout, not
the file's format. Git stores the file LF (`i/lf`); a worktree under `core.autocrlf=true` holds CRLF, the
promotion's export holds LF, and the live tree held a MIXED copy (one CRLF line among LF ones, measured
2026-11-18). Requiring CRLF refused in every checkout but one and kept the round-trip node red in every
promotion. The round trip is now proved on the line-normalised bytes, so a real format drift (indent, key order,
spacing) still refuses and a line ending alone never does, and a write emits LF, the bytes git stores.)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance.promotion import CARRIED_REL, stale_carries  # noqa: E402


def _dump(doc: dict) -> bytes:
    """The bytes git stores: 1-space indent, LF. Any checkout's line ending reads the same through `load`."""
    return (json.dumps(doc, indent=1) + "\n").encode("utf-8")


def load(root: Path = REPO):
    """(path, doc). Refuses a file whose LINE-NORMALISED bytes are not the tool's own dump (CL-842)."""
    p = root / CARRIED_REL
    raw = p.read_bytes()
    doc = json.loads(raw)
    if _dump(doc) != raw.replace(b"\r\n", b"\n"):
        raise SystemExit(f"REFUSED: {CARRIED_REL} does not round-trip in its own format; edit it by hand")
    return p, doc


def folded_ids():
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    return set(CL_DISPOSITION)


def retire(doc: dict, fault: str, *, why: str, session: str, on: str, to: str = None) -> tuple:
    """(new doc, nodes acted on). Pure: the caller writes."""
    fault = fault if fault.startswith("CL-") else f"CL-{fault}"
    hit = [e for e in doc["carried"] if e.get("fault") == fault]
    if not hit:
        return doc, []
    if to:
        to = to if to.startswith("CL-") else f"CL-{to}"
        carried = [dict(e, fault=to) if e.get("fault") == fault else e for e in doc["carried"]]
        act = f"Re-pointed {on}: {len(hit)} entr{'y' if len(hit) == 1 else 'ies'} from {fault} to {to} ({why}; session {session}, tools/carried.py)."
    else:
        carried = [e for e in doc["carried"] if e.get("fault") != fault]
        act = f"Removed {on}: {len(hit)} entr{'y' if len(hit) == 1 else 'ies'} citing {fault} ({why}; session {session}, tools/carried.py)."
    new = dict(doc, carried=carried)
    if "seeded" in new:
        new["seeded"] = new["seeded"].rstrip() + " " + act
    return new, [e["node"] for e in hit]


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("stale")
    r = sub.add_parser("retire")
    r.add_argument("fault")
    r.add_argument("--to")
    r.add_argument("--why", required=True)
    r.add_argument("--session", required=True)
    r.add_argument("--on", required=True, help="the act's date, threaded, never read from a clock")
    r.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    p, doc = load()
    if a.verb == "stale":
        st = stale_carries(doc["carried"], folded_ids())
        for e in st:
            print(f"  {e['fault']}  {e['node']}")
        print(f"{len(st)} carried entr{'y' if len(st) == 1 else 'ies'} cite a folded fault")
        return 1 if st else 0
    if a.to and a.to.replace("CL-", "") in folded_ids():
        print(f"REFUSED: {a.to} is folded; a carry may only cite an open fault")
        return 2
    new, nodes = retire(doc, a.fault, why=a.why, session=a.session, on=a.on, to=a.to)
    for n in nodes:
        print(f"  {'re-point' if a.to else 'retire'}  {n}")
    if not nodes:
        print(f"nothing cites {a.fault}")
        return 0
    if a.write:
        p.write_bytes(_dump(new))
        print(f"WROTE {CARRIED_REL}: {len(doc['carried'])} -> {len(new['carried'])} entries")
    else:
        print("dry run: add --write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
