r"""Name, archive and retire cache pairs below the provenance schema - F353 / CL-1477.

The mechanism is `adaptive_apex/data_vendors/legacy_pairs.py`; this is how it is invoked.

    py -3.14 scripts/retire_legacy_pairs.py census  --cache DIR
    py -3.14 scripts/retire_legacy_pairs.py archive --cache DIR --dest NEW_DIR --taken-on YYYY-MM-DD
    py -3.14 scripts/retire_legacy_pairs.py remove  --cache DIR --dest ARCHIVE_DIR

ORDER. `census` reads only. `archive` writes the NEW folder and removes nothing. Commit the
archive (through `tools/safe_commit.py`) BEFORE `remove`: the bytes then live in the
repository's object store, out of reach of a wholesale cache delete, and off this disk once the
commit is pushed; and
`remove` proves the archive restores and that every pair still equals it before it removes one.
`--taken-on` is the caller's date (S8); nothing here reads the wall clock.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import legacy_pairs as lp  # noqa: E402
from adaptive_apex.governance.console import utf8_stdio  # noqa: E402


def main(argv=None) -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--cache", required=True)
    a = sub.add_parser("archive")
    a.add_argument("--cache", required=True)
    a.add_argument("--dest", required=True)
    a.add_argument("--taken-on", required=True)
    r = sub.add_parser("remove")
    r.add_argument("--cache", required=True)
    r.add_argument("--dest", required=True)
    args = ap.parse_args(argv)

    if args.cmd == "census":
        pairs = lp.census(args.cache)
        print(json.dumps({"legacy_pairs": len(pairs),
                          "pairs": [{"stem": p.stem, "csv": p.csv, "reason": p.reason[:160]}
                                    for p in pairs]}, indent=1))
        return 0
    if args.cmd == "archive":
        res = lp.retire(args.cache, args.dest, taken_on=args.taken_on, apply=True)
        print(json.dumps(res.as_dict(), indent=1))
        return 0
    res = lp.remove_retired(args.cache, args.dest)
    print(json.dumps(res.as_dict(), indent=1))
    return 1 if res.refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
