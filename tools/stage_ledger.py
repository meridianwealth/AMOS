r"""Stage `MILESTONE_LEDGER.md` WHOLE, after proving nothing in HEAD is lost.

    py -3.14 tools/stage_ledger.py --mine 612 [--allow-incomplete 613] [paths...]

F21 / CL-103: this REPLACES `tools/fold_pending/stage_slice.py`, which staged
HEAD plus the caller's own addendum and so dropped every other session's
uncommitted addendum from the commit (eleven, for three days, recovered in
`05a29b9`). The proof is `adaptive_apex/governance/ledger_stage.py`; read its
docstring for what it checks and what it does not.

It REFUSES — exit 1, nothing staged — on a lost HEAD line, a new duplicate
heading, a `--mine` addendum that is not there, or a travelling addendum
missing its RULINGS/FILES seam. On success it stages the ledger and any
explicit paths, re-proves the STAGED blob (another session may append between
the proof and the add; an append keeps the proof true, anything else is
caught), and prints whose addenda travel so the commit message can name them.
It never commits.

F36 / CL-133: it also names text added INSIDE existing addenda — another
session's dated note or struck correction under a closed block, which no new
heading announces — per block, with a line to paste into the commit message.
Name a block you wrote a note under with `--note-under N`; it is then
reported as yours, and refused if it gained nothing. The re-proof after the
add compares these too, so a peer's note landing between proof and add is
caught. It names the BLOCK, never the author: read that block's diff.

F44 / CL-144: it REFUSES a correction carried in both forms — an added line
nearly duplicating the HEAD line beside it — and, where a lost HEAD line was
in fact replaced in place, prints what replaced it and says to STRIKE rather
than restore: restoring a line beside its replacement is how CL-144 was made.

F48 / CL-148: it REFUSES a commit that would carry an addendum without the
files it cites — every backticked repo-relative path in a new addendum or a
note, on disk, not git-ignored, and neither in the index nor among the paths
given here. Your own (`--mine`, `--note-under`): pass the files as paths.
Another session's: its owner commits them first, or you name the addendum
with `--allow-unstaged-evidence N` once its owner says so, and the stager
prints a line saying so for the commit message. It also names, as advice,
the files HEAD's ledger ALREADY cites that no commit holds. The re-proof
after the add judges the real index.

F48 / CL-173: this tool's index IS the next plain commit, so a cited file
HEAD holds and the index lacks is a staged DELETION the commit would make. It
is refused as that — `WOULD DELETE COMMITTED EVIDENCE` — with the restore
(`git reset -q -- <file>`, HEAD unchanged) as its remedy, whoever wrote the
addendum; `--allow-unstaged-evidence` cannot excuse it. Every OTHER staged
deletion of a committed file that you did not pass as a path is named too
(`STAGED DELETIONS YOU DID NOT PASS`, advice): on 2026-10-09 a stale shared
index held twenty, and any plain commit from it would have deleted them all.
The commit route, `tools/safe_commit.py`, commits HEAD plus its own paths and
never meets either.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.governance.ledger_stage import (  # noqa: E402
    PREAMBLE, evidence_not_in_commit, prove_stageable)

LEDGER = "MILESTONE_LEDGER.md"


def _git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True,
                          check=True).stdout


def _block_line(b) -> str:
    where = "the preamble" if b.number == PREAMBLE else f"addendum {b.number}"
    fix = f", {b.corrections} a struck correction" if b.corrections else ""
    return f"under {where}: {b.lines} line{'' if b.lines == 1 else 's'}{fix}"


def _report_notes(v) -> None:
    for b in v.mine_notes:
        print(f"  yours, inside a block: {_block_line(b)} — a peer's lines in "
              f"the same block cannot be told apart; read its diff")
    n = len(v.travelling_notes)
    print(f"  TRAVELLING INSIDE EXISTING BLOCKS: {n} block"
          f"{'' if n == 1 else 's'}"
          + ("" if not n else " — NAME THESE in the commit message"))
    for b in v.travelling_notes:
        print(f"      {_block_line(b)} — {b.title[:80]}")
    if n:
        print("  paste: Other sessions' text travels inside existing blocks: "
              + "; ".join(_block_line(b) for b in v.travelling_notes) + ".")


def _report(v) -> None:
    print(f"  sanctioned corrections kept: {v.corrected}")
    print(f"  yours:      {list(v.mine) or '—'}")
    print(f"  TRAVELLING: {len(v.travelling)} other addend"
          f"{'um' if len(v.travelling) == 1 else 'a'}"
          + ("" if not v.travelling else " — NAME THESE in the commit message"))
    for n, title in v.travelling:
        print(f"      {title[:110]}")
    _report_notes(v)
    for r in v.reasons:
        print(f"  REFUSED: {r}")
    replaced = dict(v.replaced)
    for line in v.lost[:10]:
        print(f"      lost: {line[:110]}")
        if line in replaced:
            print(f"        replaced in place by: {replaced[line][:96]}")
    # F44 / CL-144: a correction carried in both forms
    for m in v.merged[:10]:
        where = "the preamble" if m.number == PREAMBLE else f"addendum {m.number}"
        print(f"      both forms, under {where} (similarity {m.score}):")
        print(f"        kept : {m.kept[:100]}")
        print(f"        added: {m.added[:100]}")


def _where(n: int) -> str:
    return "the preamble" if n == PREAMBLE else f"addendum {n}"


def _report_evidence(e) -> None:
    """F48 / CL-148: what the commit would carry without its files."""
    deleted = getattr(e, "deleted", ())
    if deleted:
        print(f"  WOULD DELETE COMMITTED EVIDENCE: {len(deleted)} (CL-173 — "
              f"HEAD holds it, the index has a staged deletion; restore with "
              f"git reset -q -- <file>, HEAD unchanged)")
        for c in deleted:
            print(f"      {'yours' if c.mine else 'peer '} {_where(c.number)}: "
                  f"{c.rel}")
    print(f"  CITED EVIDENCE NOT IN THIS COMMIT: {len(e.refused)} refused, "
          f"{len(e.allowed)} named as travelling without it")
    for c in e.refused:
        print(f"      {'yours' if c.mine else 'peer '} {_where(c.number)}: "
              f"{c.rel}")
    if e.allowed:
        by = {}
        for c in e.allowed:
            by.setdefault(c.number, []).append(c.rel)
        print("  paste: Travels WITHOUT its cited files, named by the "
              "committer: " + "; ".join(
                  f"{_where(n)} ({', '.join(sorted(set(r)))})"
                  for n, r in sorted(by.items())) + ".")
    for c in e.recited:
        print(f"      re-cites an orphan HEAD already owes (not refused): "
              f"{_where(c.number)}: {c.rel}")
    if e.head_debt:
        by = {}
        for c in e.head_debt:
            by.setdefault(c.number, set()).add(c.rel)
        print(f"  ALREADY COMMITTED WITHOUT ITS EVIDENCE (advice — HEAD's "
              f"ledger cites {len({c.rel for c in e.head_debt})} file(s) on "
              f"disk that no commit holds):")
        for n, rels in sorted(by.items()):
            print(f"      {_where(n)}: {', '.join(sorted(rels))}")
    for r in e.reasons:
        print(f"  REFUSED: {r}")


def _report_foreign_deletions(paths) -> None:
    """F48 / CL-173: every staged deletion of a committed file the caller
    did not pass. Advice, not a refusal: the stager proves the LEDGER, and a
    deletion a peer staged on purpose is theirs to commit — but a plain
    commit from this index carries it, so it is named before that commit."""
    out = subprocess.run(["git", "diff", "--cached", "--name-only",
                          "--diff-filter=D", "-z"], cwd=REPO_ROOT,
                         capture_output=True)
    if out.returncode != 0:
        print("  STAGED DELETIONS: git could not list them — read "
              "git diff --cached --diff-filter=D before committing")
        return
    given = {Path(p).as_posix().removeprefix("./") for p in paths}
    gone = [p for p in out.stdout.decode("utf-8", "replace").split("\0")
            if p and p not in given]
    if gone:
        print(f"  STAGED DELETIONS YOU DID NOT PASS: {len(gone)} — a plain "
              f"commit from this index DELETES each (restore one with "
              f"git reset -q -- <file>):")
        for p in gone:
            print(f"      {p}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mine", type=int, action="append", default=[],
                    help="an addendum number this session wrote (repeatable)")
    ap.add_argument("--allow-incomplete", type=int, action="append",
                    default=[], help="a travelling addendum known complete "
                    "though it lacks a seam (repeatable; never wholesale)")
    ap.add_argument("--note-under", type=int, action="append", default=[],
                    help="an EXISTING addendum this session wrote a note "
                    "inside (repeatable; refused if it gained no text)")
    ap.add_argument("--allow-unstaged-evidence", type=int, action="append",
                    default=[], help="ANOTHER session's addendum that may "
                    "travel without the files it cites, once its owner says "
                    "so (repeatable; never wholesale; never your own)")
    ap.add_argument("paths", nargs="*", help="other explicit paths to stage")
    args = ap.parse_args(argv)

    head = _git_bytes("show", f"HEAD:{LEDGER}").decode("utf-8")
    wt = (REPO_ROOT / LEDGER).read_bytes().decode("utf-8")
    v = prove_stageable(head, wt, args.mine, args.allow_incomplete,
                        args.note_under)
    e = evidence_not_in_commit(head, wt, REPO_ROOT, args.mine, args.note_under,
                               args.allow_unstaged_evidence,
                               also_staged=args.paths)
    ok = v.ok and e.ok
    print(f"LEDGER STAGE PROOF over HEAD — {'OK' if ok else 'REFUSED'}")
    _report(v)
    _report_evidence(e)
    _report_foreign_deletions(args.paths)
    if not ok:
        print("Nothing staged.")
        return 1

    subprocess.run(["git", "add", "--", LEDGER, *args.paths], cwd=REPO_ROOT,
                   check=True)
    staged = _git_bytes("show", f":{LEDGER}").decode("utf-8")
    again = prove_stageable(head, staged, args.mine, args.allow_incomplete,
                            args.note_under)
    # F48: judged now against the REAL index, the paths no longer assumed
    e_again = evidence_not_in_commit(head, staged, REPO_ROOT, args.mine,
                                     args.note_under,
                                     args.allow_unstaged_evidence)
    if (not again.ok or again.travelling != v.travelling
            or again.travelling_notes != v.travelling_notes
            or again.mine_notes != v.mine_notes
            or not e_again.ok or e_again.allowed != e.allowed
            or e_again.deleted != e.deleted):
        print("STAGED BLOB DIFFERS from what was proved — another session "
              "wrote between the proof and the add, or a path did not "
              "stage. Re-proved:")
        _report(again)
        _report_evidence(e_again)
        subprocess.run(["git", "reset", "-q", "--", LEDGER], cwd=REPO_ROOT,
                       check=True)
        print("The ledger was UNSTAGED. Run again.")
        return 1
    print(f"STAGED {LEDGER} whole" + (f" and {len(args.paths)} path(s)"
                                      if args.paths else "") +
          ". Read `git diff --cached` before committing.")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
