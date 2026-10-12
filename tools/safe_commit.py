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


LEDGER = "MILESTONE_LEDGER.md"


def ledger_reasons(repo: str, p, a) -> list:
    """The ledger stager's proof, on the blob this plan would commit.

    `prove_stageable` (no HEAD line lost, no new duplicate heading, every
    travelling addendum has its seams) and `evidence_not_in_commit` (every
    file a carried addendum cites is in HEAD or in this commit). The commit's
    file set is HEAD's tree plus these paths — never the shared index, which
    is CL-173's defect in the stager and does not arise here.
    """
    pp = next((x for x in p.paths if x.path == LEDGER and x.blob), None)
    if pp is None:
        return []
    from adaptive_apex.governance.ledger_stage import (
        evidence_not_in_commit, prove_stageable)
    head = SC.show(repo, p.expected, LEDGER) or ""
    new = SC.blob_text(repo, pp.blob)
    v = prove_stageable(head, new, a.mine, a.allow_incomplete, a.note_under)
    in_head = SC.git(repo, "ls-tree", "-r", "--name-only",
                     p.expected).stdout.splitlines()
    e = evidence_not_in_commit(head, new, repo, a.mine, a.note_under,
                               a.allow_unstaged_evidence,
                               also_staged=[x.path for x in p.paths],
                               index=in_head)
    # F58 / CL-167: a carried citation of a live store must name an evidence
    # snapshot holding it (`ledger_stage.snapshot_citations`).
    from adaptive_apex.governance.ledger_stage import snapshot_citations
    snap_reasons, cites = snapshot_citations(head, new, repo, a.mine, a.note_under)
    for c in cites:
        if not c.mine and c.state in ("NO_TOKEN", "UNHELD"):
            print(f"  travelling addendum {c.number} cites live store {c.rel} "
                  f"with no evidence snapshot (named, not refused): {c.detail}")
    out = [f"{LEDGER}: {r}" for r in (*v.reasons, *e.reasons, *snap_reasons)]
    if not v.ok and not v.reasons:
        out.append(f"{LEDGER}: the ledger proof refused it")
    if not e.ok and not e.reasons:
        out.append(f"{LEDGER}: a carried addendum cites files neither HEAD nor "
                   "this commit holds")
    for n, title in v.travelling:
        print(f"  travelling (name it in the message): addendum {n} {title[:60]}")
    return out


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
    # 2026-10-09: the LEDGER through this route. When MILESTONE_LEDGER.md is
    # one of the paths, the stager's own proof (`ledger_stage`) is run on the
    # EXACT bytes being committed, so no shared-index staging step is needed.
    ap.add_argument("--mine", type=int, action="append", default=[],
                    help="ledger: an addendum number this session wrote")
    ap.add_argument("--note-under", type=int, action="append", default=[],
                    help="ledger: an EXISTING addendum you wrote a note inside")
    ap.add_argument("--allow-incomplete", type=int, action="append", default=[],
                    help="ledger: a travelling addendum known complete without a seam")
    ap.add_argument("--allow-unstaged-evidence", type=int, action="append",
                    default=[], help="ledger: ANOTHER session's addendum that may "
                    "travel without the files it cites, once its owner says so")
    # F58 / CL-167: take a tracked live store out of the tree, file kept on disk
    ap.add_argument("--untrack", action="append", default=[],
                    help="PATH: a tracked live store to remove from the tree "
                    "(the file stays on disk); only a class the CL-167 ruling "
                    "takes out of git")
    ap.add_argument("--untrack-file", help="a file listing --untrack paths, one per line")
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
        untrack = list(a.untrack)
        if a.untrack_file:
            untrack += [ln.strip() for ln in Path(a.untrack_file).read_text(
                encoding="utf-8").splitlines() if ln.strip()]
        p = SC.plan(repo, a.paths, blobs=blobs, base=base, session=a.session,
                    claims_ledger=ledger, untrack=untrack)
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
    p.reasons.extend(ledger_reasons(repo, p, a))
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
