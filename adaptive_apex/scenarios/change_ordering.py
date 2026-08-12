"""Was the prediction written before the change? Ask git, not a field.

**Why not a date field.** Every previous attempt to record "this was written
first" used one, and each failed identically: `predates` is asserted only for
truthiness, and `made_at_seq` is hardcoded to `0` in every registration that
carries it. A field that a writer fills in cannot establish the writer's own
ordering — it records a claim about it. Git already holds the ordering as a
fact, so it is derived rather than asserted.

**The three primitives.**

  * **A — where the prediction was introduced.** `git log -S "<change_id>"`
    over `scenario_changes.py`, first commit. This is why `change_id` must be
    a unique literal: without one there is no A.
  * **B — where the current builder came into being.** Walk the commits that
    touch the harness, extract the named symbol from each blob by AST, hash
    it, and take the first commit whose hash equals today's. The walk is
    bounded and cheap — 15 commits touch `apex_harness.py`, 18 touch
    `apex_harness_m11.py`.
  * **The assertion** — A is a strict ancestor of B. `A == B` FAILS: an entry
    that lands in the same commit as the change it predicts predicted nothing,
    and that is the shape every historical repair has.

**Committed history only.** An uncommitted builder edit has not landed and is
not yet subject to the rule; it reports PENDING with the requirement restated.
That is not a skip — the moment it is committed the rule applies, and if the
entry lands in the same commit the same-commit rule fires. A dirty tree cannot
be used to slip a repair past.

No clock is read anywhere here, and the repo root is a parameter.
"""

from __future__ import annotations

import ast
import hashlib
import subprocess
from pathlib import Path
from typing import Optional

_SCENARIOS_REL = "adaptive_apex/scenarios"
CHANGES_REL = f"{_SCENARIOS_REL}/scenario_changes.py"


class GitUnavailable(Exception):
    """Git or the history needed for the ordering check is not present.

    Raised rather than skipped. A check that passes because a tool is missing
    reports coverage it does not have, which this programme has hit repeatedly.
    """


def _git(args, root) -> str:
    try:
        # `encoding="utf-8"` is not optional. Without it `text=True` decodes
        # git's output in the system codepage, every em-dash in a docstring
        # becomes mojibake, and no blob ever hashes equal to the working tree.
        # The failure mode is silent: every symbol reports "not in committed
        # history", which reads identically to "nothing to check".
        proc = subprocess.run(
            ["git", "-C", str(root)] + list(args),
            capture_output=True, text=True, encoding="utf-8",
            errors="strict", check=False)
    except FileNotFoundError as exc:                        # no git on PATH
        raise GitUnavailable("git is not on PATH") from exc
    if proc.returncode != 0 and proc.stderr.strip():
        raise GitUnavailable(
            f"git {' '.join(args)} failed: {proc.stderr.strip()[:200]}")
    return proc.stdout


def _repo(root=None) -> Path:
    return Path(root) if root is not None else Path(__file__).resolve().parents[2]


def module_rel_path(symbol: str) -> str:
    module, _, _func = symbol.partition(":")
    return f"{_SCENARIOS_REL}/{module}.py"


def _sha_of_symbol_in_text(text: str, func: str) -> Optional[str]:
    # Line endings are normalised before hashing. The working tree carries
    # CRLF on this platform while `git show` yields LF, so without this every
    # comparison against history fails and the walk silently finds nothing —
    # a check that reports "no commit" for every symbol reads exactly like a
    # check that found no problem.
    text = text.replace("\r\n", "\n")
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == func:
            segment = ast.get_source_segment(text, node)
            if segment is None:
                return None
            return hashlib.sha256(segment.encode("utf-8")).hexdigest()
    return None


def introducing_commit(needle: str, rel_path: str = CHANGES_REL,
                       root=None) -> Optional[str]:
    """Commit A: the first commit whose diff adds `needle` to `rel_path`."""
    out = _git(["log", "-S", needle, "--reverse", "--format=%H", "--",
                rel_path], _repo(root))
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return lines[0] if lines else None


def symbol_landed_commit(symbol: str, root=None) -> Optional[str]:
    """Commit B: the first commit where the symbol reached its CURRENT form.

    Returns `None` when the symbol's current form is not in committed history
    at all — an uncommitted edit. The caller reports that as PENDING; it is
    never treated as satisfied.
    """
    repo = _repo(root)
    rel = module_rel_path(symbol)
    _module, _, func = symbol.partition(":")

    current = _sha_of_symbol_in_text(
        (repo / rel).read_text(encoding="utf-8"), func)
    if current is None:
        raise GitUnavailable(f"{symbol}: not found in the working tree")

    commits = [c.strip() for c in
               _git(["rev-list", "--reverse", "HEAD", "--", rel],
                    repo).splitlines() if c.strip()]
    for commit in commits:
        blob = _git(["show", f"{commit}:{rel}"], repo)
        if _sha_of_symbol_in_text(blob, func) == current:
            return commit
    return None


def is_strictly_earlier(a: str, b: str, root=None) -> bool:
    """A is an ancestor of B **and** is not B itself.

    The `a != b` half is the one that matters: a prediction committed in the
    same act as the change it predicts is not a prediction.
    """
    if not a or not b or a == b:
        return False
    repo = _repo(root)
    proc = subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b],
        capture_output=True, text=True, check=False)
    return proc.returncode == 0


def ordering_verdict(change, root=None, changes_rel: str = CHANGES_REL) -> dict:
    """Whether one entry's prediction precedes the change it predicts.

    `status` is one of:
      * `PENDING`  — the change has not landed in committed history yet;
      * `ORDERED`  — the entry precedes every symbol's landing commit;
      * `SAME_COMMIT` / `OUT_OF_ORDER` — it does not, and which way it failed.
    """
    a = introducing_commit(change.change_id, rel_path=changes_rel, root=root)
    if a is None:
        return {"status": "PENDING", "detail": (
            f"{change.change_id} is not in committed history yet. The rule "
            "applies the moment it is committed; landing it in the same "
            "commit as the change fires the same-commit rule.")}

    problems = []
    for symbol in change.symbols:
        b = symbol_landed_commit(symbol, root=root)
        if b is None:
            return {"status": "PENDING", "detail": (
                f"{symbol} has uncommitted edits — not yet subject to the "
                "ordering rule, and not satisfied by it either.")}
        if a == b:
            problems.append(
                f"{symbol}: prediction and change are the SAME commit "
                f"({a[:7]}). An entry written in the act of changing the "
                "builder predicted nothing.")
        elif not is_strictly_earlier(a, b, root=root):
            problems.append(
                f"{symbol}: prediction {a[:7]} is not an ancestor of the "
                f"change {b[:7]}.")

    if problems:
        return {"status": "SAME_COMMIT" if "SAME commit" in problems[0]
                else "OUT_OF_ORDER", "detail": "\n".join(problems)}
    return {"status": "ORDERED", "detail": f"prediction {a[:7]} precedes it"}
