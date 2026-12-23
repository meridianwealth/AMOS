"""HC.arch.artifact_records — has a COMMITTED record under the artifacts folder lost a word?

F66 / CL-205 (2026-10-12).

**THE GAP, NAMED BEFORE THE BUILD (R3).** CLAUDE.md's standing rule makes the
artifacts folder append-only: *"Correct in place, never rewrite wholesale"*.
Nothing enforced it and nothing watched it. The nightly `AppendOnlyMonitor`
(`run_arch_light`) snapshotted five ledgers and no file under the artifacts
folder; a gate wrote its committed record with mode "w" on every run.
*(Dated note, 2026-10-12, same day: since F58's 5e30303 the monitor watches
`MILESTONE_LEDGER.md` and every live `data/` store, about 58 — still no file
under the artifacts folder, which is the half this module rests on. The
"five ledgers" was true at 8fee97b, when this was written.)* What the
estate did in the gap's absence, MEASURED on the branch's own history on
2026-10-12 (`research/R-F66-artifact-records.md` §1): of 46 commits that
changed or removed a committed record under the artifacts folder, 26 lost a
word of it and 1 deleted it, and 12 of those 27 arrived in ONE plain commit
(346b10c, "WIP: epitaxy pre-switch"). Every one was found by reading, never by
a check.

**WHAT THIS DOES.** Two halves, both judged by
`checkers.architecture.record_change` — the ledger monitor's own rule (line
endings normalised; a struck or dated correction in a `.md` kept; a JSON list
that only grows kept), never a second copy of it:

  COMMITTED  every non-merge commit in HEAD's history that modified or deleted
             a record under the artifacts folder, the record before the commit
             against the record after it. Git is the snapshot: each commit is
             a commitment the next one must extend (Crosby & Wallach 2009's
             incremental proof; RFC 9162 §2.1.4's consistency proof — "the
             first m inputs D[0:m] are equal in both trees").
  WORKING    every committed record that differs on disk from HEAD — the
             rewrite that has not been committed YET, which is the only time
             it is still free to undo.

Losses in commits that are ancestors of `CENSUS_CUT` are the CENSUS — known,
counted, named in the research note, never re-raised. A loss after the cut, or
any loss in the working tree, reads AMBER. Born in SHADOW (H68; the detector
gate's `refused_questions`): measured nightly, raising nothing until it has
caught an instance it could not have been shaped by.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It names the commit and the
writer's folder, so a loss can be restored from git the night it happens; and
it reads every record under the folder, not the one CL-204 named.

**WHAT IT DOES NOT DO.** It does not refuse anything (the writer half is
`adaptive_apex/governance/gate_report.py` `write_record`). An UNTRACKED record
has no commitment to be checked against and is not read — 201 files on
2026-10-12. A merge commit's own resolution is not graded (`--no-merges`).
No wall clock: `run_on` is passed in.

**F66 / CL-1237 (2026-12-23, session A2): a REPAIRED loss is not a loss now.**
*The gap (R3):* the watcher had no reading for a restoration, so a loss that
git itself had undone stayed counted every night. Measured 2026-12-09 (audit
R12, A15): 2,344 of the 2,357 losses it counted were ONE incident, the
2026-10-22 commit fb81af0c (1,735 records deleted, 614 junk files added),
which dd25f057 repaired the same day; the 8 genuine committed rewrites and the
working-tree rewrites sat inside the same capped receipt, raised to no one.
*What this does* (`mark_repaired`, read from git alone, no hand-kept list that
could mask a loss): a committed loss is REPAIRED when
  (1) a LATER committed state of the same record keeps every word of the
      record as it stood before the loss (`record_change` reads it SAME,
      APPEND or CORRECTED) — the word came back;
  (2) the loss is itself a RESTORATION: the commit just before it on that
      record was a loss, and this commit puts back what that loss took — the
      undo of a loss is not a second loss;
  (3) it DELETES a record that the commit just before it on that path ADDED,
      and that adding commit is an incident whose every loss this same commit
      repaired — the junk of an incident, removed by the incident's repair.
A repaired loss is counted and named in the receipt's counts, never raised.
A later loss of the same record is its own change and is judged on its own.
*What it does that the check does not require:* it reads every future revert
the same way with no edit, and it keeps a genuine deletion of a real record
raised (rule 3 needs the adding commit to be a repaired incident).
*Limit, stated:* a record rewritten and then rewritten BACK by hand to the same
words reads repaired; that is the word back, which is what the rule protects.
"""
from __future__ import annotations

import os
import subprocess
from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .checkers.architecture import RECORD_LOST, record_change
from .ledger import CheckReceipt

QUESTION = "HC.arch.artifact_records"
FOLDER = "artifacts"
#: HEAD when this was built (2026-10-12). Every loss in a commit this commit
#: contains is the census: measured, named in research/R-F66-artifact-records.md
#: §1, and not raised again. Chosen a priori as "the tree the rule was first
#: checked on" — a cut anywhere earlier re-raises what is already on the record.
CENSUS_CUT = "8fee97b"
_FS, _RS = "\x1f", "\x1e"


@dataclass(frozen=True)
class Change:
    where: str            # a commit sha, or "WORKING" for the working tree
    day: str              # committer date, "" for the working tree
    path: str
    verdict: str          # record_change's verdict
    detail: str
    census: bool = False  # a committed loss at or before CENSUS_CUT
    repaired: str = ""    # F66 / CL-1237: why a committed loss is repaired, "" if it is not


def _git(repo: str, *args: str, binary: bool = False):
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if binary else r.stdout.decode("utf-8", errors="replace")


class _Blobs:
    """Every blob one pass reads, through ONE `git cat-file --batch` (F118 / CL-909, 2026-11-20).

    ~~One `git show` per blob.~~ Measured on this tree on 2026-11-20
    (`research/R-CL909-nightly-smoke-budget.md`): the question started 4,973 of the nightly's 5,072
    processes and took 551 of a profiled run's 1,092 s, and a process start costs more the busier the
    machine is, so the nightly's run time moved with load. The process is started at the first read
    and answers one request at a time, so no more than one blob is held at once, as before.

    A blob that does not exist at `rev:path` reads None, as before. A reader whose git has gone
    raises: the per-blob read turned every failure into None, which its callers read as an EMPTY
    record, and an empty old record makes any new one an APPEND."""

    def __init__(self, repo: str):
        self.repo = repo
        self._p: Optional[subprocess.Popen] = None

    def __enter__(self) -> "_Blobs":
        return self

    def __exit__(self, *exc) -> None:
        p, self._p = self._p, None
        if p is None:
            return
        try:
            p.stdin.close()
        except OSError:
            pass
        try:
            p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()

    def read(self, rev: str, path: str) -> Optional[bytes]:
        if self._p is None:
            self._p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=self.repo,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL)
        p = self._p
        p.stdin.write(f"{rev}:{path}\n".encode("utf-8"))
        p.stdin.flush()
        head = p.stdout.readline()
        if not head.endswith(b"\n"):
            raise RuntimeError(f"git cat-file --batch ended while reading {rev[:12]}:{path}")
        if head.endswith((b" missing\n", b" ambiguous\n")):
            return None
        parts = head.split()
        if len(parts) != 3 or not parts[2].isdigit():
            raise RuntimeError(f"git cat-file --batch answered {head[:80]!r} for {rev[:12]}:{path}")
        size = int(parts[2])
        body = p.stdout.read(size + 1)
        if len(body) != size + 1:
            raise RuntimeError(f"git cat-file --batch gave {len(body)} of {size + 1} bytes "
                               f"for {rev[:12]}:{path}")
        return body[:size] if parts[1] == b"blob" else None


def census_shas(repo: str, cut: Optional[str] = CENSUS_CUT) -> Set[str]:
    """Every commit the cut contains; empty when the cut is absent from this repo."""
    if not cut:
        return set()
    try:
        return set(_git(repo, "rev-list", cut).split())
    except RuntimeError:
        return set()


def committed_changes(repo: str = ".", ref: str = "HEAD", folder: str = FOLDER,
                      cut: Optional[str] = CENSUS_CUT, repairs: bool = True) -> List[Change]:
    """Every modification or deletion of a committed record under `folder` in
    `ref`'s non-merge history, newest first, each judged by `record_change`."""
    out = _git(repo, "log", "--no-merges", "--no-renames", "--diff-filter=MD",
               "--name-status", f"--format={_RS}%H{_FS}%cs", ref, "--", folder)
    known = census_shas(repo, cut)
    changes: List[Change] = []
    with _Blobs(repo) as blobs:
        for block in out.split(_RS):
            lines = [l for l in block.split("\n") if l.strip()]
            if not lines:
                continue
            sha, day = lines[0].split(_FS)
            for l in lines[1:]:
                status, path = l.split("\t", 1)
                old = blobs.read(f"{sha}^", path) or b""
                new = None if status.startswith("D") else (blobs.read(sha, path) or b"")
                verdict, detail = record_change(old, new, path)
                changes.append(Change(sha, day, path, verdict, detail, sha in known))
        if repairs:
            changes = mark_repaired(repo, changes, ref, folder, blobs)
    return changes


def _touches(repo: str, ref: str, folder: str) -> Dict[str, List[Tuple[str, str]]]:
    """{path: [(sha, status), ...] oldest first}: every non-merge commit in `ref`'s
    history that added, modified or deleted the path under `folder` (one git pass)."""
    out = _git(repo, "log", "--no-merges", "--no-renames", "--diff-filter=AMD", "--topo-order", "--reverse",
               "--name-status", f"--format={_RS}%H", ref, "--", folder)
    by: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    for block in out.split(_RS):
        lines = [l for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        sha = lines[0].strip()
        for l in lines[1:]:
            status, path = l.split("\t", 1)
            by[path].append((sha, status[:1]))
    return by


def mark_repaired(repo: str, changes: List[Change], ref: str = "HEAD", folder: str = FOLDER,
                  blobs: Optional["_Blobs"] = None) -> List[Change]:
    """F66 / CL-1237: each committed loss with its `repaired` reason set by the
    module docstring's three rules, read from `ref`'s history; every other
    change as it was. Pure over git: no list, no clock."""
    lost = [c for c in changes if c.verdict in RECORD_LOST]
    if not lost:
        return changes
    own = blobs is None
    blobs = blobs or _Blobs(repo)
    try:
        touches = _touches(repo, ref, folder)
        why: Dict[Tuple[str, str], str] = {}
        back_at: Dict[Tuple[str, str], str] = {}
        for c in lost:                                     # rule 1: the word came back
            seq = touches.get(c.path, [])
            idx = next((i for i, (s, _) in enumerate(seq) if s == c.where), None)
            if idx is None:
                continue
            before = blobs.read(f"{c.where}^", c.path) or b""
            for s, st in seq[idx + 1:]:
                later = None if st == "D" else (blobs.read(s, c.path) or b"")
                if later is not None and record_change(before, later, c.path)[0] not in RECORD_LOST:
                    why[(c.where, c.path)] = f"restored by {s[:9]}"
                    back_at[(c.where, c.path)] = s
                    break
        lost_at = {(c.where, c.path) for c in lost}
        for c in lost:                                     # rule 2: the undo of a loss
            if (c.where, c.path) in why:
                continue
            seq = touches.get(c.path, [])
            idx = next((i for i, (s, _) in enumerate(seq) if s == c.where), None)
            if not idx:
                continue
            prev = seq[idx - 1][0]
            if back_at.get((prev, c.path)) == c.where and (prev, c.path) in lost_at:
                why[(c.where, c.path)] = f"restores the loss in {prev[:9]}"
        by_commit: Dict[str, List[Change]] = defaultdict(list)
        for c in lost:
            by_commit[c.where].append(c)
        for c in lost:                                     # rule 3: an incident's junk removed by its repair
            if (c.where, c.path) in why or c.verdict != "DELETED":
                continue
            seq = touches.get(c.path, [])
            idx = next((i for i, (s, _) in enumerate(seq) if s == c.where), None)
            if not idx or seq[idx - 1][1] != "A":
                continue
            adder = seq[idx - 1][0]
            inc = by_commit.get(adder, [])
            if inc and all(back_at.get((x.where, x.path)) == c.where for x in inc):
                why[(c.where, c.path)] = f"removes what {adder[:9]} added; {c.where[:9]} repaired {adder[:9]}"
        if not why:
            return changes
        return [replace(c, repaired=why[(c.where, c.path)]) if (c.where, c.path) in why else c
                for c in changes]
    finally:
        if own:
            blobs.__exit__(None, None, None)


def working_changes(repo: str = ".", folder: str = FOLDER) -> List[Change]:
    """Every committed record under `folder` that differs on disk from HEAD."""
    out = _git(repo, "diff", "--no-renames", "--name-status", "HEAD", "--", folder)
    changes: List[Change] = []
    with _Blobs(repo) as blobs:
        for l in out.splitlines():
            if not l.strip():
                continue
            status, path = l.split("\t", 1)
            old = blobs.read("HEAD", path) or b""
            disk = os.path.join(repo, path)
            new = None
            if not status.startswith("D") and os.path.exists(disk):
                with open(disk, "rb") as fh:
                    new = fh.read()
            verdict, detail = record_change(old, new, path)
            changes.append(Change("WORKING", "", path, verdict, detail))
    return changes


def losses(changes: Iterable[Change]) -> List[Change]:
    return [c for c in changes if c.verdict in RECORD_LOST]


def grouped(changes: Sequence[Change], min_group: int = 3) -> List[str]:
    """One line per (commit, folder) where a folder lost `min_group` or more
    records at once — one writer's act — else one line per record."""
    by: Dict[Tuple[str, str], List[Change]] = defaultdict(list)
    for c in changes:
        by[(c.where, os.path.dirname(c.path))].append(c)
    lines = []
    for (where, folder), cs in sorted(by.items()):
        tag = "working tree" if where == "WORKING" else f"{where[:9]} ({cs[0].day})"
        if len(cs) >= min_group:
            kinds = ", ".join(f"{sum(1 for c in cs if c.verdict == v)} {v}"
                              for v in RECORD_LOST if any(c.verdict == v for c in cs))
            lines.append(f"{tag}: {folder}/ — {len(cs)} records ({kinds})")
        else:
            lines.extend(f"{tag}: {c.path} {c.verdict} ({c.detail[:70]})" for c in cs)
    return lines


def receipt_from(run_on: str, committed: Sequence[Change], working: Sequence[Change],
                 shadow: bool = False) -> CheckReceipt:
    lost_c = losses(committed)
    fixed_c = [c for c in lost_c if not c.census and c.repaired]       # F66 / CL-1237
    new_c = [c for c in lost_c if not c.census and not c.repaired]
    lost_w = losses(working)
    kept = sum(1 for c in list(committed) + list(working) if c.verdict not in RECORD_LOST)
    counts = (f"{len(committed)} committed change(s) read, {len(lost_c) - len(new_c) - len(fixed_c)} loss(es) in the "
              f"census to {CENSUS_CUT}, {len(new_c)} after it unrepaired, {len(fixed_c)} after it REPAIRED in git"
              + (f" ({'; '.join(grouped(fixed_c)[:3])})" if fixed_c else "")
              + f"; {len(working)} record(s) differ on disk, "
              f"{len(lost_w)} losing a word; {kept} change(s) kept the record (same / append / corrected)")
    parts = []
    if new_c:
        parts.append(f"{len(new_c)} committed record(s) rewritten or deleted after the census: "
                     + "; ".join(grouped(new_c)[:10]))
    if lost_w:
        parts.append(f"{len(lost_w)} committed record(s) rewritten or deleted in the working tree, "
                     "still undoable from HEAD: " + "; ".join(grouped(lost_w)[:10]))
    outcome = "AMBER" if parts else "GREEN"
    head = " | ".join(parts) if parts else "no committed record under the artifacts folder has lost a word since the census"
    detail = f"{head} || {counts}"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                        component_label="Shared truth layer", question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=(f"git log --no-merges of HEAD and git diff HEAD, both over "
                                                f"{FOLDER}/; judged by architecture.record_change; "
                                                f"census cut {CENSUS_CUT}"),
                        detail=detail)


def artifact_records_receipt(run_on: str, repo: str = ".", shadow: bool = False
                             ) -> Tuple[CheckReceipt, List[Change]]:
    try:
        committed = committed_changes(repo)
        working = working_changes(repo)
    except (OSError, RuntimeError) as e:
        return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                            component_label="Shared truth layer", question_id=QUESTION,
                            outcome="ERROR", seed=None, inputs_note="git",
                            detail=f"the history could not be read: {e}"), []
    return receipt_from(run_on, committed, working, shadow), list(committed) + list(working)
