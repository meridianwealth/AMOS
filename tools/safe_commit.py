r"""Commit explicit paths as HEAD-plus-mine; a moved HEAD REFUSES, never reverts.

    py -3.14 tools/safe_commit.py -m "message" [--session ID] [--base SHA]
        [--blob PATH=HEAD_PLUS_MINE_FILE ...] [--dry-run] PATH [PATH ...]

The proof and the landing are `adaptive_apex/governance/safe_commit.py`; read
its docstring. In short: content comes from the working tree, or — for a file
another session also has uncommitted lines in — from an explicit
HEAD-plus-mine blob you built (`--blob`, which REQUIRES `--base`, the commit
you built it on). Each `.py` change is mapped to top-level functions and
checked against the claims ledger (`tools/fold_claim.py`): an edit outside
your claim, or inside another session's, is refused. The commit lands through
a private index and `git update-ref <new> <old>`, so a HEAD that moved since
the plan refuses. Only the committed paths are re-synced in the shared index.

`--session` defaults to the env var AMOS_SESSION. `--base` defaults to the
HEAD your active claim recorded, when you hold one — so a commit made since
you claimed cannot be reverted by your working-tree copy.

Exit 0 committed (or --dry-run clean), 1 refused, nothing written.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402


def main(argv=None, repo: str = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-m", "--message")
    ap.add_argument("-F", "--message-file")
    ap.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    ap.add_argument("--base")
    ap.add_argument("--blob", action="append", default=[],
                    help="PATH=FILE: commit FILE's content as PATH")
    ap.add_argument("--claims", help="claims ledger (default: the estate's)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args(argv)
    repo = str(repo or REPO)
    if not (a.message or a.message_file) and not a.dry_run:
        print("REFUSED: a message is required (-m or -F)")
        return 1
    message = a.message
    if a.message_file:
        message = Path(a.message_file).read_text(encoding="utf-8")
    blobs = {}
    for b in a.blob:
        if "=" not in b:
            print(f"REFUSED: --blob {b!r} is not PATH=FILE")
            return 1
        k, v = b.split("=", 1)
        blobs[k] = v
    ledger = a.claims or os.path.join(repo, FCL.LEDGER_REL)
    base = a.base
    if base is None and a.session:
        st = FCL.fold(FCL.load(ledger))
        heads = [h.head for h in st.active.values()
                 if h.session == a.session and h.head]
        if heads:
            base = heads[0]
            print(f"base: {base[:9]} (the HEAD your claim recorded)")
    try:
        p = SC.plan(repo, a.paths, blobs=blobs, base=base, session=a.session,
                    claims_ledger=ledger)
    except SC.Refused as exc:
        print(f"REFUSED: {exc}")
        return 1
    print(f"SAFE COMMIT on {p.branch} over {p.expected[:9]}"
          f"{' (dry run)' if a.dry_run else ''}")
    for pp in p.paths:
        fn = ""
        if pp.touched is not None:
            fn = f"  touches {', '.join(pp.touched) or '(nothing named)'}"
            if pp.new:
                fn += f"  [new: {', '.join(pp.new)}]"
        print(f"  {pp.path}  +{pp.added} -{pp.removed}  from {pp.source}{fn}")
    for r in p.reasons:
        print(f"  REFUSED: {r}")
    if p.reasons:
        print("Nothing committed.")
        return 1
    if a.dry_run:
        return 0
    try:
        new = SC.land(repo, p, message)
    except SC.Refused as exc:
        print(f"REFUSED: {exc}")
        print("Nothing committed.")
        return 1
    err = SC.sync_index(repo, [pp.path for pp in p.paths])
    print(f"COMMITTED {new} on {p.branch}")
    if err:
        print(f"  the shared index was NOT re-synced ({err}); run: git reset -q "
              f"-- {' '.join(pp.path for pp in p.paths)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
