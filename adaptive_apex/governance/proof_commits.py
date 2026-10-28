"""Proof commits: what declares one, and where it is kept so git does not delete it.

A PROOF commit is built through a private index (`git commit-tree`) to prove a
fold - in the sealed runner or a throwaway copy - before the fold lands. It is
on no branch by design. Two faults, one owner:

- CL-420: the hand-off check read every cited commit off HEAD's history as a
  lost landing. A proof now declares itself in its OWN message, so an
  addendum's prose can never exempt a lost code commit.
- CL-431: an unreachable commit is garbage to git. `git gc` prunes it after
  `gc.pruneExpire` (two weeks by default), and a citation of it then silently
  resolves to nothing. A proof is therefore PINNED at `refs/proofs/<sha>`,
  created once and never moved, and the hand-off check requires the pin while
  the proof still exists to be pinned.

`adaptive_apex/governance/handoff_check.py` reads `is_proof`; the repository
watcher reads `declares_proof` and `PROOF_REF_PREFIX` for a created pin;
`tools/pin_proof.py` writes the pin.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from adaptive_apex.governance import git_env

#: git-interpret-trailers' `key: value` form, in the commit's own message
PROOF_TRAILER = "Proof-Commit"
PROOF_REF_PREFIX = "refs/proofs/"
_TRAILER = re.compile(rf"^{PROOF_TRAILER}[ \t]*:", re.M)
#: the legacy form: the words in the SUBJECT line (addendum 925's three proofs)
_SUBJECT = re.compile(r"\bproof commit\b", re.I)


def declares_proof(message: str) -> bool:
    """True when a commit message declares a proof: the trailer anywhere, or
    the legacy words in the subject line only."""
    subject = message.split("\n", 1)[0]
    return bool(_TRAILER.search(message) or _SUBJECT.search(subject))


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed())


def full_sha(tok: str, repo: Path) -> Optional[str]:
    r = _git(repo, "rev-parse", "--verify", "--quiet", f"{tok}^{{commit}}")
    return r.stdout.strip() if r.returncode == 0 else None


def pin_ref(sha: str) -> str:
    return PROOF_REF_PREFIX + sha


def is_pinned(tok: str, repo: Path) -> bool:
    sha = full_sha(tok, repo)
    if not sha:
        return False
    r = _git(repo, "rev-parse", "--verify", "--quiet", pin_ref(sha))
    return r.returncode == 0 and r.stdout.strip() == sha


def reading(tok: str, repo: Path) -> Tuple[Optional[str], str]:
    """(full sha or None, verdict) where the verdict is one of NOT_A_COMMIT,
    NOT_DECLARED, OFF_LINE (first parent not in HEAD's history), UNPINNED,
    PINNED."""
    sha = full_sha(tok, repo)
    if not sha:
        return None, "NOT_A_COMMIT"
    r = _git(repo, "log", "-1", "--format=%P%n%B", sha)
    parents, _, body = r.stdout.partition("\n")
    if not declares_proof(body):
        return sha, "NOT_DECLARED"
    first = (parents.split() or [None])[0]
    if not first or _git(repo, "merge-base", "--is-ancestor", first, "HEAD").returncode != 0:
        return sha, "OFF_LINE"
    return sha, ("PINNED" if is_pinned(sha, repo) else "UNPINNED")


def pin(tok: str, repo: Path) -> Tuple[Optional[str], str]:
    """Create `refs/proofs/<sha>` for a declared, on-line proof. Create-only:
    an existing pin is left as it is, and nothing else is ever written."""
    sha, verdict = reading(tok, repo)
    if verdict == "PINNED":
        return sha, "ALREADY_PINNED"
    if verdict != "UNPINNED":
        return sha, verdict
    # the empty old value makes update-ref refuse if the ref already exists
    r = _git(repo, "update-ref", "-m", "pin proof commit (CL-431)", pin_ref(sha), sha, "")
    return sha, ("PINNED" if r.returncode == 0 else f"REFUSED: {r.stderr.strip()}")


def pins(repo: Path) -> List[str]:
    r = _git(repo, "for-each-ref", "--format=%(refname)", PROOF_REF_PREFIX)
    return [line[len(PROOF_REF_PREFIX):] for line in r.stdout.splitlines() if line]
