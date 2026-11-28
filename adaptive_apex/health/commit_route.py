"""HC.governance.commit_route — did every commit on the branch come through the safe route?

**THE GAP, NAMED BEFORE THE BUILD (R3).** Addendum 673 built a commit route that
REFUSES rather than reverts (`tools/safe_commit.py`) and a claims ledger
(`tools/fold_claim.py`), and stated its own limit: *"the claim lock governs
sessions that use it — a plain `git commit` bypasses it"*. Hussain's ruling 3
under addendum 665 delegated how every session is brought onto the route. What
the estate did in the gap's absence: a commit made by any other route was
indistinguishable from one made through it, so a bypass — the route by which
8482b47 silently reverted d9a2c82 on 2026-10-09 — was seen only when someone
happened to notice the lost lines.

**WHAT THIS DOES.** `adaptive_apex/governance/safe_commit.py` stamps every
commit it lands with the trailer `Commit-Route: safe_commit`. This reads the
branch's first-parent history and classifies each commit:

  SAFE          carries the trailer;
  BYPASS        made after the route's ADOPTION and carries no trailer;
  MERGE         more than one parent (no route makes merges; named, not graded);
  PRE_ADOPTION  older than the first commit that carries the trailer.

The ADOPTION point is DERIVED FROM DATA — the oldest first-parent commit that
carries the trailer — never a date typed here, so nothing is graded against a
rule that did not yet exist.

The receipt grades the commits dated `run_on` (committer date): AMBER when any
is a BYPASS, GREEN when every one is SAFE, SKIPPED when there is no adoption
point yet or no commit that day. It is born in SHADOW (H68; the detector gate's
`refused_questions`): it is measured every night and raises nothing until it
has earned it.

**WHAT IT DOES NOT DO.** It does not BLOCK anything: a git hook was measured
and rejected (`research/R-SITTING-K4-AND-COMMIT-ROUTE.md` — it breaks peers
mid-work, and `update-ref` bypasses hooks anyway). The trailer is a label
anyone can type, so a SAFE reading means "claims the route", not "proved it";
the reflog's `safe_commit:` entry is a second, local witness this check does
not read (it expires and is not in the commit). No wall clock is read:
`run_on` is passed in.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from adaptive_apex.governance.safe_commit import ROUTE_TRAILER_KEY, ROUTE_TRAILER_VALUE

from .ledger import CheckReceipt

QUESTION = "HC.governance.commit_route"
COMPONENT = (50, "Harness itself")      # the estate's governance of its own build, as governance_interval

SAFE, BYPASS, MERGE, PRE = "SAFE", "BYPASS", "MERGE", "PRE_ADOPTION"
_FS, _RS = "\x1f", "\x1e"


@dataclass(frozen=True)
class Commit:
    sha: str
    day: str                 # committer date, YYYY-MM-DD
    parents: int
    subject: str
    routed: bool             # carries Commit-Route: safe_commit
    route: str = ""          # SAFE / BYPASS / MERGE / PRE_ADOPTION


def read_commits(repo: str = ".", ref: str = "HEAD", limit: int = 2000) -> List[Commit]:
    """First-parent history of `ref`, newest first, with the route trailer read by git itself."""
    fmt = _FS.join(["%H", "%cs", "%P", "%s",
                    f"%(trailers:key={ROUTE_TRAILER_KEY},valueonly,separator=%x2C)"]) + _RS
    r = subprocess.run(["git", "log", "--first-parent", f"-n{int(limit)}", f"--format={fmt}", ref],
                       cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"git log: {r.stderr.strip()}")
    out = []
    for rec in r.stdout.split(_RS):
        rec = rec.strip("\n")
        if not rec:
            continue
        sha, day, parents, subject, route = (rec.split(_FS) + [""] * 5)[:5]
        values = {v.strip() for v in route.replace("\n", ",").split(",") if v.strip()}
        out.append(Commit(sha, day, len(parents.split()), subject, ROUTE_TRAILER_VALUE in values))
    return out


def classify(commits: Sequence[Commit]) -> Tuple[Optional[str], List[Commit]]:
    """(the adoption commit's sha or None, every commit with its route). `commits` newest first."""
    adopted_at = None
    for i in range(len(commits) - 1, -1, -1):          # oldest first
        if commits[i].routed:
            adopted_at = i
            break
    out = []
    for i, c in enumerate(commits):
        if adopted_at is None or i > adopted_at:
            route = PRE
        elif c.parents > 1:
            route = MERGE
        else:
            route = SAFE if c.routed else BYPASS
        out.append(Commit(c.sha, c.day, c.parents, c.subject, c.routed, route))
    return (commits[adopted_at].sha if adopted_at is not None else None), out


def receipt_from(run_on: str, adoption: Optional[str], graded: Sequence[Commit],
                 shadow: bool = False) -> CheckReceipt:
    day = [c for c in graded if c.day == run_on and c.route != PRE]
    since = [c for c in graded if c.route != PRE]
    n_bypass_all = sum(1 for c in since if c.route == BYPASS)
    note = f"git log --first-parent of HEAD, trailer {ROUTE_TRAILER_KEY}; commits dated {run_on}"
    if adoption is None:
        return _receipt(run_on, "SKIPPED", note,
                        "no commit on the branch carries the route trailer yet: nothing is graded "
                        "against a route that was not adopted")
    if not day:
        return _receipt(run_on, "SKIPPED", note,
                        f"no graded commit dated {run_on} (adopted at {adoption[:9]}; "
                        f"{len(since)} since, {n_bypass_all} without the route)")
    bad = [c for c in day if c.route == BYPASS]
    counts = (f"{sum(1 for c in day if c.route == SAFE)} through the route, {len(bad)} without, "
              f"{sum(1 for c in day if c.route == MERGE)} merge(s) of {len(day)} dated {run_on}")
    if bad:
        detail = (f"{len(bad)} commit(s) did not come through tools/safe_commit.py: "
                  + "; ".join(f"{c.sha[:9]} {c.subject[:70]}" for c in bad[:10])
                  + f" || {counts}; since adoption {adoption[:9]}: {n_bypass_all} without the route")
        outcome = "AMBER"
    else:
        detail = f"every commit dated {run_on} came through the route || {counts}"
        outcome = "GREEN"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def default_vault() -> Optional[str]:
    """The vault the register and fault log live in, when it is a git repository
    on this machine (`AMOS_VAULT`, else the default path); None otherwise."""
    from adaptive_apex.governance.vault_path import vault_root
    v = str(vault_root())
    return v if os.path.exists(os.path.join(v, ".git")) else None


_DEFAULT = object()
_RANK = {"AMBER": 3, "ERROR": 2, "GREEN": 1, "SKIPPED": 0}


def commit_route_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                         vault=_DEFAULT) -> Tuple[CheckReceipt, List[Commit]]:
    """CL-304 (F21, 2026-10-17): the VAULT is read too — the second repository
    `tools/safe_commit.py --repo` commits, whose register and fault log every
    fold reads. Each repository is classified on its own history (its own
    adoption point, derived from its own first trailer-carrying commit), and the
    receipt takes the worse reading, naming both. `vault=None` reads this
    repository alone, as before; with no vault on the machine nothing changes."""
    try:
        commits = read_commits(repo)
    except (OSError, RuntimeError) as e:
        return _receipt(run_on, "ERROR", "git log", f"the branch history could not be read: {e}"), []
    adoption, graded = classify(commits)
    own = receipt_from(run_on, adoption, graded, shadow)
    v = default_vault() if vault is _DEFAULT else vault
    if not v:
        return own, graded
    try:
        vadoption, vgraded = classify(read_commits(v))
        other = receipt_from(run_on, vadoption, vgraded, shadow)
    except (OSError, RuntimeError) as e:
        other = _receipt(run_on, "ERROR", "git log (vault)", f"the vault history could not be read: {e}")
    outcome = max((own.outcome, other.outcome), key=lambda o: _RANK.get(o, 2))
    return _receipt(run_on, outcome, f"{own.inputs_note}; and the vault at {v}",
                    f"estate: {own.detail} || vault: {other.detail}"), graded
