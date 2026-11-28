"""Was the prediction written before the change? Ask git, not a field.

**Why not a date field.** Every previous attempt to record "this was written
first" used one, and each failed identically: `predates` is asserted only for
truthiness, and `made_at_seq` is hardcoded to `0` in every registration that
carries it. A field that a writer fills in cannot establish the writer's own
ordering — it records a claim about it. Git already holds the ordering as a
fact, so it is derived rather than asserted.

**The three primitives.**

  * **A — where the prediction was introduced.** ~~`git log -S "<change_id>"`
    over `scenario_changes.py`, first commit.~~ **REPAIRED 2026-08-18 (ruled:
    option (b)):** `git log --diff-filter=A` over the PREDICTION ARTEFACT the
    entry names. The struck form timed the DECLARATION, and a declaration is
    not a prediction — `check_pending` requires the declaration, the re-pin
    and the builder edit in ONE commit, so every declared builder repair was
    reported SAME_COMMIT by construction while its real prediction sat
    correctly in an earlier commit. The rule was satisfied and the checker
    watched the wrong artefact. An exception would have worked and was
    deliberately refused: excepting every future repair is how an escape hatch
    becomes a habit.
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
    """The first commit whose diff adds `needle` to `rel_path`.

    **NO LONGER THE ORDERING SOURCE.** Until 2026-08-18 this located commit A
    by searching `scenario_changes.py` for the `change_id` — that is, it timed
    the DECLARATION. See `prediction_commit` and `ordering_verdict` for why
    that was the wrong artefact. Kept as a primitive because it is still the
    honest way to ask "when did this literal first appear in that file", and
    the same-commit control uses it to construct its case.
    """
    out = _git(["log", "-S", needle, "--reverse", "--format=%H", "--",
                rel_path], _repo(root))
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return lines[0] if lines else None


def prediction_commit(rel_path: str, root=None) -> Optional[str]:
    """Commit A: the commit that ADDED the prediction artefact at `rel_path`.

    **THIS IS THE REPAIR, 2026-08-18 (ruled: option (b)).** Ordering used to be
    measured from the `ScenarioChange` DECLARATION — the commit that first
    wrote the `change_id` into `scenario_changes.py`. That is not the
    prediction. Addendum 43 requires the PREDICTION to precede the change, and
    the prediction is a document.

    **The conflict this resolves was structural, not incidental.**
    `check_pending` requires the declaration and the re-pin to land in the
    SAME commit as the builder edit — a declaration in an earlier commit
    leaves the entry PENDING and the suite red. So every declared builder
    repair was forced into `SAME_COMMIT` by construction, while its actual
    prediction sat correctly in an earlier commit. The rule was satisfied and
    the checker was watching the wrong thing.

    **An exception was available and was deliberately not used.** Excepting
    every future repair would turn an escape hatch into a habit, and an
    exception that hides a measurement error records nothing.

    `--diff-filter=A` so this is the commit that CREATED the file. A later
    edit to a prediction does not re-date it; if it did, revising a prediction
    after the fact would move it forward and could make a violation look
    ordered.
    """
    out = _git(["log", "--diff-filter=A", "--reverse", "--format=%H", "--",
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
      * `PENDING`  — the prediction or the change is not committed yet;
      * `ORDERED`  — the PREDICTION precedes every symbol's landing commit;
      * `SAME_COMMIT` / `OUT_OF_ORDER` — it does not, and which way it failed;
      * `NO_PREDICTION` — a repair naming no prediction artefact at all;
      * `NOT_APPLICABLE` — a change outside repair, which needs none.

    **What is measured changed on 2026-08-18: the PREDICTION, not the
    declaration.** A `ScenarioChange` entry landing in the same commit as the
    builder edit is no longer a violation — `check_pending` requires exactly
    that. A PREDICTION landing in the same commit still is, and must be.
    """
    # ~~`a = introducing_commit(change.change_id, rel_path=changes_rel)`~~
    # REPAIRED 2026-08-18 (ruled: option (b)). That timed the DECLARATION —
    # the commit that first wrote `change_id` into `scenario_changes.py` — and
    # a declaration is not a prediction. `check_pending` requires the
    # declaration, the re-pin and the builder edit in ONE commit, so every
    # declared builder repair was forced into SAME_COMMIT by construction
    # while its real prediction sat correctly in an earlier commit. The rule
    # was satisfied; the checker watched the wrong artefact.
    prediction = getattr(change, "prediction", None)
    if not prediction:
        # §46.3 requires the prediction for a REPAIR. A change outside repair
        # carries none by design — the module docstring is explicit that it
        # needs "no verdict prediction" — so ordering does not apply to it.
        kind = getattr(change, "kind", None)
        if getattr(kind, "name", "") == "HARNESS_CHANGE_OUTSIDE_REPAIR":
            return {"status": "NOT_APPLICABLE", "detail": (
                f"{change.change_id} is a change outside repair and declares "
                "no prediction. §46.3's ordering rule governs repairs; this "
                "entry is recorded, not predicted.")}
        return {"status": "NO_PREDICTION", "detail": (
            f"{change.change_id} names no prediction artefact. §46.3 permits "
            "repair only where the verdict is PREDICTED BEFORE the change, so "
            "a repair with nothing to point at cannot be ordered against "
            "anything — which is the historical shape this mechanism exists "
            "to end, not a technicality.")}

    a = prediction_commit(prediction, root=root)
    if a is None:
        return {"status": "PENDING", "detail": (
            f"{prediction} is not in committed history yet. The rule applies "
            "the moment it is committed; landing the PREDICTION in the same "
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


# --------------------------------------------------------------- admission
#
# F219 / CL-882, 2026-11-20 (session A14). **THE ONE OWNER OF WHICH STATUSES
# THE RECORD ADMITS.** Until this date the rule lived only as a literal inside
# `test_every_declared_change_has_its_prediction_before_the_change`, which
# admitted ORDERED and PENDING, while `ordering_verdict` above returns
# NOT_APPLICABLE for a change outside repair with no prediction, as the
# 2026-08-18 ruling (option (b), commit 4c15a546) built it. Two owners, one
# stale: an entry written as the ruling permits failed the suite (CL-798,
# ledger addendum 1331). The rule is stated here once; the record test calls
# it; and `test_the_admission_table_is_the_ruling` pins this table literally
# against the ledger's text, so a change to it is a deliberate act and a test
# that only re-read this table could not catch it being wrong.

#: Clean statuses, by `ChangeKind` name. RULED: 2026-08-12 ("Ruling 1 — the
#: escape hatch": a change outside repair carries "no verdict, no ruling") and
#: 2026-08-18 (option (b): the prediction is "optional for
#: HARNESS_CHANGE_OUTSIDE_REPAIR which needs no verdict prediction and returns
#: NOT_APPLICABLE"). A REPAIR is never NOT_APPLICABLE: §46.3 permits repair
#: only where the verdict is predicted before the change.
CLEAN_STATUSES = {
    "REPAIR": ("ORDERED", "PENDING"),
    "HARNESS_CHANGE_OUTSIDE_REPAIR": ("ORDERED", "PENDING", "NOT_APPLICABLE"),
}

#: Every status `ordering_verdict` can return. A status outside this set is
#: refused by `ordering_admission` rather than guessed at.
ALL_STATUSES = ("ORDERED", "PENDING", "NOT_APPLICABLE", "NO_PREDICTION",
                "SAME_COMMIT", "OUT_OF_ORDER")


def ordering_admission(change, verdict: dict) -> dict:
    """Whether the record admits one entry's ordering `verdict`, and why.

    Returns `{"admitted": bool, "how": str, "detail": str}`, where `how` is
    `CLEAN` (the status is clean for the entry's kind), `EXCEPTED` (a declared,
    dated `ordering_exception` with a reason covers exactly this status, and
    the status is one `ORDERING_EXCEPTABLE` allows) or `REFUSED`.

    What it refuses that the record test alone never did: a REPAIR reading
    NOT_APPLICABLE (only a duck-typed caller can produce one), NO_PREDICTION
    under any exception, an exception naming a different status, and a status
    `ordering_verdict` does not return.
    """
    from adaptive_apex.scenarios.scenario_changes import ORDERING_EXCEPTABLE

    status = verdict.get("status")
    kind = getattr(getattr(change, "kind", None), "name", None)
    cid = getattr(change, "change_id", "?")
    if status not in ALL_STATUSES:
        return {"admitted": False, "how": "REFUSED", "detail": (
            f"{cid}: {status!r} is not a status ordering_verdict returns; "
            "an unknown status is refused, not guessed at.")}
    if kind not in CLEAN_STATUSES:
        return {"admitted": False, "how": "REFUSED", "detail": (
            f"{cid}: kind {kind!r} is not a ChangeKind this rule knows.")}
    if status in CLEAN_STATUSES[kind]:
        return {"admitted": True, "how": "CLEAN", "detail": verdict.get("detail", "")}
    exception = getattr(change, "ordering_exception", None)
    if exception is None:
        return {"admitted": False, "how": "REFUSED", "detail": (
            f"{cid}: {status} — {verdict.get('detail', '')}")}
    ex_status, ex_date, ex_reason = exception
    if ex_status != status or status not in ORDERING_EXCEPTABLE:
        return {"admitted": False, "how": "REFUSED", "detail": (
            f"{cid}: declares an exception to {ex_status}, but the verdict "
            f"is {status} — an exception to a different failure clears "
            "nothing, and only "
            f"{ORDERING_EXCEPTABLE} may be excepted.")}
    if not (str(ex_date or "").strip() and str(ex_reason or "").strip()):
        return {"admitted": False, "how": "REFUSED", "detail": (
            f"{cid}: an exception with no date or no reason is a parking "
            "space.")}
    return {"admitted": True, "how": "EXCEPTED", "detail": (
        f"{cid}: {status}, declared {ex_date}: {ex_reason}")}
