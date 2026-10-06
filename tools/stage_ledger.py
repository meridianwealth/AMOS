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
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.governance.ledger_stage import prove_stageable  # noqa: E402

LEDGER = "MILESTONE_LEDGER.md"


def _git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True,
                          check=True).stdout


def _report(v) -> None:
    print(f"  sanctioned corrections kept: {v.corrected}")
    print(f"  yours:      {list(v.mine) or '—'}")
    print(f"  TRAVELLING: {len(v.travelling)} other addend"
          f"{'um' if len(v.travelling) == 1 else 'a'}"
          + ("" if not v.travelling else " — NAME THESE in the commit message"))
    for n, title in v.travelling:
        print(f"      {title[:110]}")
    for r in v.reasons:
        print(f"  REFUSED: {r}")
    for line in v.lost[:10]:
        print(f"      lost: {line[:110]}")


def main(argv=None) -> int:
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
    ap.add_argument("paths", nargs="*", help="other explicit paths to stage")
    args = ap.parse_args(argv)

    head = _git_bytes("show", f"HEAD:{LEDGER}").decode("utf-8")
    wt = (REPO_ROOT / LEDGER).read_bytes().decode("utf-8")
    v = prove_stageable(head, wt, args.mine, args.allow_incomplete)
    print(f"LEDGER STAGE PROOF over HEAD — {'OK' if v.ok else 'REFUSED'}")
    _report(v)
    if not v.ok:
        print("Nothing staged.")
        return 1

    subprocess.run(["git", "add", "--", LEDGER, *args.paths], cwd=REPO_ROOT,
                   check=True)
    staged = _git_bytes("show", f":{LEDGER}").decode("utf-8")
    again = prove_stageable(head, staged, args.mine, args.allow_incomplete)
    if not again.ok or again.travelling != v.travelling:
        print("STAGED BLOB DIFFERS from what was proved — another session "
              "wrote between the proof and the add. Re-proved:")
        _report(again)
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
