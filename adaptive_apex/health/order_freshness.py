"""I24 HC-WORK-ORDERS — locator freshness against the real HEAD; the WIP
cap over the OPEN set; escalation receipts reach the inlet.

THE GAP, NAMED BEFORE THE BUILD (R3), three times:

1. `full_assurance` built every order and every queue with
   ``head_commit="full-assurance"`` — a literal string. `WorkOrder.freshness`
   compares the locator's commit to it, so an order whose finding carried a
   REAL locator (a file and line pinned at a real commit, 90 of them)
   compared `403e8d1 != "full-assurance"` and was BLOCKED_STALE_LOCATOR for
   ever, while the 1,256 orders with no locator at all compared the literal
   to itself and read FRESH. The rule meant to block stale locators blocked
   exactly the orders that had one.
2. The queue — "at most WIP_CAP open, severity-ordered; the rest wait
   visibly" (H28) — was built over TONIGHT's new orders only, so the cap
   held against the handful cut tonight and never against the hundred
   standing open.
3. The H41 escalation receipts (L3 architectural review, L4
   meta-capability) ride the CAPABILITY lens, and the finding inlet drops
   every CAPABILITY receipt; "a review is a work order" never became one —
   seven L3/L4 receipts on the ledger, zero orders.

WHAT THIS DOES.

  FRESHNESS   `head_commit(root)` is the repo's real HEAD. A locator is FRESH
              when it was generated at HEAD, or when every file it names is
              UNCHANGED between its commit and HEAD (`git diff --quiet`):
              code that has not moved has not made the locator stale. STALE
              only when a named file changed. An order with no locator
              (the "full-assurance" sentinel, or MIXED) has nothing to be
              stale and is never blocked by this rule; the receipt says so.
  THE CAP     the queue is built over the OPEN set — the standing open
              orders (latest row per id, superseded excluded) plus
              tonight's — and only orders whose STATUS changed (or are new)
              are persisted, so the stream stays one row per change.
  ESCALATION  the inlet keeps CAPABILITY receipts whose question is an
              `H41.` escalation; nothing else about the CAPABILITY exclusion
              moves (the 700-finding disclaimer storm it prevents stays
              prevented).
  HC ON CAPABILITY  (F246 / CL-1382, 2026-12-11) the inlet also keeps an
              `HC.` question's CAPABILITY receipt reading RED, AMBER or
              ERROR; see `mechanical_receipt_keeps`. The `CAP.` gap-class
              receipts stay excluded.

New rule: none. H28's freshness and cap are the spec's; "unchanged files
are fresh" is H28's own reason ("predates the code it points to") read
literally.
"""

from __future__ import annotations

import os
import subprocess
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

NO_LOCATOR = ("full-assurance", "MIXED")


def _git(args, repo_root: str, timeout: int):
    """(completed process | None, why). CL-644 (F22, 2026-11-11): the reason
    git could not answer is KEPT. Before, an OSError (a process the machine
    could not start), a timeout or a non-zero exit all became a bare None,
    so a red caused by the machine read as a wrong freshness verdict. And the
    call runs in `git_env.scrubbed()`, the estate's one git environment
    (CL-358): an inherited GIT_DIR overrides `cwd` and named another
    repository's HEAD."""
    from adaptive_apex.governance import git_env
    try:
        out = subprocess.run(["git", *args], cwd=repo_root, capture_output=True,
                             text=True, timeout=timeout, env=git_env.scrubbed())
    except subprocess.TimeoutExpired:
        return None, f"git {args[0]} timed out after {timeout} s"
    except OSError as exc:
        return None, f"git {args[0]} could not start: {exc}"
    return out, ""


def _git_said(out) -> str:
    tail = (out.stderr or "").strip().splitlines()
    return f"exit {out.returncode}" + (f": {tail[-1][:200]}" if tail else "")


def head_reading(repo_root: str = ".") -> Tuple[Optional[str], str]:
    """(short HEAD, "") or (None, the reason git could not answer)."""
    out, why = _git(["rev-parse", "--short", "HEAD"], repo_root, 20)
    if out is None:
        return None, why
    if out.returncode != 0:
        return None, f"git rev-parse {_git_said(out)}"
    head = out.stdout.strip()
    return (head, "") if head else (None, "git rev-parse printed nothing")


def head_commit(repo_root: str = ".") -> Optional[str]:
    """The repo's short HEAD, or None when git cannot answer (then nothing
    is blocked and the receipt says freshness was unmeasured)."""
    return head_reading(repo_root)[0]


def files_changed_reading(commit: str, files: Sequence[str], repo_root: str = ".",
                          ) -> Tuple[Optional[bool], str]:
    """(True/False, "") when git compared, or (None, the reason it could not)."""
    paths = sorted({f.split(":")[0] for f in files if f})
    if not paths:
        return None, "the locator names no file"
    out, why = _git(["diff", "--quiet", commit, "HEAD", "--", *paths], repo_root, 30)
    if out is None:
        return None, why
    if out.returncode == 0:
        return False, ""
    if out.returncode == 1:
        return True, ""
    return None, f"git diff {_git_said(out)}"          # bad revision or other git error


def files_changed_since(commit: str, files: Sequence[str], repo_root: str = ".",
                        ) -> Optional[bool]:
    """True when any named file changed between ``commit`` and HEAD; False
    when none did; None when git cannot say (unknown commit)."""
    return files_changed_reading(commit, files, repo_root)[0]


def freshness_of(locator_commit: str, files: Sequence[str], head: Optional[str],
                 repo_root: str = ".") -> Tuple[str, str]:
    """(state, reason): FRESH | STALE | NO_LOCATOR | UNMEASURED."""
    if locator_commit in NO_LOCATOR or not locator_commit or not any(files):
        return "NO_LOCATOR", "the order carries no locator; nothing to be stale"
    if head is None:
        return "UNMEASURED", "git could not answer for HEAD"
    if locator_commit == head:
        return "FRESH", f"generated at HEAD {head}"
    changed, why = files_changed_reading(locator_commit, files, repo_root)
    if changed is None:
        return "UNMEASURED", (f"git could not compare {locator_commit}..{head} for "
                              f"{list(files)[:3]}: {why}")
    if changed:
        return "STALE", f"a named file changed between {locator_commit} and {head}"
    return "FRESH", f"no named file changed between {locator_commit} and {head}"


def locator_files(order_finding_ids: Iterable[str], findings_by_id: Dict[str, dict]) -> List[str]:
    out: List[str] = []
    for fid in order_finding_ids:
        loc = (findings_by_id.get(fid) or {}).get("locator") or {}
        out.extend(loc.get("files") or [])
    return out


#: F246 / CL-1382: the outcomes on which an HC.* question riding the
#: CAPABILITY checker reaches the inlet. A SKIPPED one (unmeasured, or capped
#: in SHADOW by the detector gate) does not: its exit is the shadow exit.
HC_CAPABILITY_FILES_ON = ("RED", "AMBER", "ERROR")


def mechanical_receipt_keeps(receipt) -> bool:
    """The inlet's rule for a receipt: every non-CAPABILITY receipt, the
    CAPABILITY receipts that are H41 escalations (a review is a work order),
    and — F246 / CL-1382, 2026-12-11 — the CAPABILITY receipts of an `HC.`
    question reading RED, AMBER or ERROR.

    Why the third. The exclusion was written against the capability pass's
    gap-class receipts (`CAP.<class>.<name>`, 83 AMBER on 2026-12-11), which
    have their own inlet. Thirty-two `HC.` question families stamp the same
    checker and are not gap-class receipts; nothing read them, so an ADOPTED
    question (`HC.fixloop.untaken`, `HC.field_reach`, `HC.reach`) read AMBER
    for weeks with no finding and no order, against H34's "work orders and
    owner asks only". A detector-gate SHADOW caps such a receipt at SKIPPED,
    so a RED/AMBER here is an adopted question by construction. The H35 class
    the finding must carry is `receipt_findings.hc_capability_class`."""
    if receipt.checker != "CAPABILITY":
        return True
    q = str(receipt.question_id)
    if q.startswith("H41."):
        return True
    return q.startswith("HC.") and receipt.outcome in HC_CAPABILITY_FILES_ON
