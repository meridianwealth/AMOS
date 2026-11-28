"""Pin proof commits so git gc cannot delete the evidence an addendum cites (CL-431).

    py -3.14 tools/pin_proof.py <commit> [<commit> ...]
    py -3.14 tools/pin_proof.py --list

Each commit must declare itself a proof in its own message (a `Proof-Commit:`
trailer, or the legacy subject words "proof commit") and have its first parent
in HEAD's history. The pin is `refs/proofs/<full sha>`, created once and never
moved; a commit that is not a proof is refused by name. The owner is
`adaptive_apex/governance/proof_commits.py`.

Exit 0 when every commit named is pinned (or already was), 1 otherwise.
"""
import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import proof_commits as PC  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("commits", nargs="*")
    ap.add_argument("--list", action="store_true", help="print every pinned proof")
    ap.add_argument("--repo", type=Path, default=REPO)
    args = ap.parse_args(argv)
    if args.list:
        for sha in PC.pins(args.repo):
            print(sha)
        return 0
    if not args.commits:
        ap.error("name one or more proof commits, or --list")
    ok = True
    for tok in args.commits:
        sha, verdict = PC.pin(tok, args.repo)
        print(f"  {tok:12s} {verdict:16s} {PC.pin_ref(sha) if sha else ''}")
        ok &= verdict in ("PINNED", "ALREADY_PINNED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
