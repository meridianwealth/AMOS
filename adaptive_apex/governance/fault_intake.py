r"""THE FAULT LOG'S INTAKE DOOR — one route from a found fault to a row that
every reader of the log can read, issued an id nobody chose by hand.

F27 `FAULT-INTAKE`, fault CL-117. Research note: `research/R-F27-fault-intake.md`.

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
**What is missing:** the fault log (vault `05-build/open-items.md`, the
`FAULT_LOG_HEADER` table) had no door. **What the system did in its
absence:** every session that found a fault wrote its own appender, picked
its own id, formatted its own ten cells and hand-assigned a cluster, and
learned whether the row conformed from a 25-minute suite AFTER it had landed.
Measured 2026-10-07: CL-114 and CL-117 each took `test_health_benchmark` red
(no `FAULT_CLASS` entry); a pre-agreed id BLOCK left CL-124..CL-127 issued to
nobody while CL-128/CL-129 were published, so the contiguity check in
`tests/test_one_register.py` went red and cannot be repaired by renumbering
(RFC 8141 §5: a published id is never reassigned).

WHAT THE DOOR DOES — each step is a reader of the log, asked BEFORE the write
===========================================================================
  1. **Encodes** each cell the way the table's own parser reads it
     (`id_registry._cells`): a literal pipe becomes `\|`, a newline a space.
     Encoding on WRITE is the writer's job; it is not the "repair on read"
     RFC 9413 §4.1 warns against, because nothing is guessed — the invoker's
     text is preserved exactly and round-trips through the parser.
  2. **Validates** against what each consumer of a fault row actually reads
     (`validate`): the ten-cell shape; a `Where` path the cluster graph and
     the proposer can read; an Owner the register's vocabulary carries; a
     `Needs a ruling` cell the rulings sitting routes correctly; a dated
     Evidence cell (R1); a benchmark class; a cluster that exists.
  3. **Proposes** clusters — never picks one. Three candidates by module
     overlap, scored as a NEW row arrives (in no cluster yet), with the
     measured hit rate printed beside them (`PROPOSER_MEASURED`).
     **2026-10-08, the clustering correction:** a cluster is a MECHANISM (the
     owner module of the fix + the gap); file overlap is the signal for
     SCHEDULING, not membership. So the draft names its `owner_module` FIRST
     in Where, a late sibling JOINS its mechanism's cluster even when that
     cluster has folded other rows (CL-166), and opening a new cluster while
     the door proposed existing ones needs a `not_joined` reason per key,
     recorded in the new cluster's note. Basis: `INTAKE_RULE_BASIS`.
  4. **Issues the id inside a lock**: max(issued ∪ withdrawn) + 1, read while
     the lock is held, so two sessions cannot take one id and nobody can take
     a block. CNA Rules v4.0 §4.5.3.5: *"CNAs MUST reject unused or
     unpublished CVE IDs"* — an id that is issued and not used is WITHDRAWN
     with a reason, never reissued (`WITHDRAWN_FAULT_IDS`).
  5. **Writes all three places in one act**: the vault row, the
     `FAULT_CLASS` entry, and the cluster membership — proving every
     pre-existing line byte-identical, and restoring the originals if any
     later write fails.

WHAT IT NEVER DOES — HC-39d, read for its scope
================================================
HC-39d: *"The register is governance and no tool edits it"*, and its own
module states the posture: *"This renders rows; a person reviews and commits
them."* It governs EMITTERS — the checker and the gate runs, which decide
unattended what a row says. The door decides nothing a person did not: every
content cell, the class and the cluster come from its invoker; it fills only
the id (derived), `Register row` (`—`) and `Status` (`OPEN`). Nothing
unattended may call it — `tests/test_fault_intake.py` asserts no module under
`adaptive_apex/` or `scripts/` imports it. The reading is SELF-RESOLVED
(addendum of this fold) and surfaced for Hussain's confirm.
"""

from __future__ import annotations

import ast
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance import cluster_numbers as _CN  # CL-939
from adaptive_apex.governance import protocol_class as _PC  # CL-834
from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells

REPO = Path(__file__).resolve().parents[2]
VAULT_LOG_REL = os.path.join("05-build", "open-items.md")

#: Fault ids issued to NOBODY, kept so they are never reissued. MOVED 2026-12-10 (F27 / CL-1262) to
#: `adaptive_apex/governance/fault_ids.py`, with its whole history, so the external-findings reader can read it
#: without importing the door (HC-39d); re-exported here unchanged. A withdrawal is now entered THERE.
from adaptive_apex.governance.fault_ids import WITHDRAWN_FAULT_IDS  # noqa: E402  CL-1262
from adaptive_apex.governance import row_relations as _RR  # noqa: E402  CL-1228

#: The leading Owner tokens the log carries. DERIVED FROM DATA: the leading
#: word of the Owner cell over the 122 readable rows on 2026-10-07 (eng 81,
#: Hussain 11, engineering 10, health 7, creation 4, governance 3, testing 5,
#: estate-wide 1), plus `research` and `fabric`, the two remaining crews the
#: register names. The door checks the LEADING token only — a qualifier after
#: it ("eng raises; Hussain rules ...") is the log's own convention.
OWNER_TOKENS = frozenset({
    "eng", "engineering", "hussain", "health", "creation", "governance",
    "testing", "estate-wide", "research", "fabric",
})

#: The proposer's measured quality, scored the way a new row arrives — in no
#: cluster yet (LEAVE-ONE-OUT). DERIVED FROM DATA on 2026-10-07 over the 81
#: mapped rows whose `Where` cell is readable: top-1 49 (60%), top-3 64 (79%);
#: holdout (the 7 rows mapped after `f1d01de`): top-1 4, top-3 5 — too few to
#: decide on. The row's own figure, 67 of 80 (84%), included the row's own
#: modules in its cluster's surface: scored that way it reads 62 of 81 (77%)
#: here, which is hindsight. Six scoring variants are now counted (four by the
#: logging session, IDF weighting and text cosine by this one); none beat raw
#: overlap by the pre-registered 2-SE bar, so raw overlap stands.
PROPOSER_MEASURED = {"top1": 0.60, "top3": 0.79, "n": 81, "holdout_n": 7,
                     "holdout_top1": 4, "holdout_top3": 5}

#: A backticked path in a Where cell, read WHOLE. ~~The extension was an
#: unanchored alternation (`py|json|jsonl|...`) followed by `[^`]*`, so
#: `x.jsonl` read as `x.json` and `<name>.pyc.<id>` as `<name>.py`.~~ (struck
#: 2026-11-13, CL-705: the extension now ends at a non-word character, so the
#: longest extension is the only one that can match; `x.py::fn` and
#: `x.md section 3` still read as `x.py` and `x.md`.) This is the ONE pattern:
#: `tools/fold_clusters.py` `row_modules` reads through `where_paths`.
_PATH = re.compile(r"`([^`]+\.(?:py|jsonl|json|yaml|csv|md))(?!\w)[^`]*`")
_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
_K00 = "K00"
FAULT_ROW_PREFIX = "| **CL-"


class IntakeRefused(Exception):
    """The door wrote NOTHING. The message says why."""


@dataclass
class FaultDraft:
    """What the invoker supplies: every content cell, the class, the cluster.

    `cluster` names an existing cluster key; `new_cluster`, when given,
    creates one (key, mechanism, files, tier, note) — exactly one of the two.
    """

    fault: str
    where: str
    today: str
    evidence: str
    why: str
    owner: str
    needs_ruling: str
    fault_class: str
    cluster: Optional[str] = None
    new_cluster: Optional[dict] = None
    class_comment: str = ""
    #: THE MODULE THAT OWNS THE FIX (2026-10-08, the clustering correction).
    #: It must be the FIRST backticked path in `where`, so the label lands in
    #: a cell every reader already parses — the register gains no column. The
    #: method clusters by "the Where cell's owner module + the gap the row
    #: names" (vault `05-build/fault-build-order.md`, station 2); measured on
    #: 125 real rows, the first path as written until now matched the owner so
    #: rarely that (first path, K-class) reproduced the mechanism grouping at
    #: recall 0.035 — the label the rule needs did not exist. See
    #: `INTAKE_RULE_BASIS`.
    owner_module: str = ""
    #: When the door PROPOSED clusters and the draft opens a new one instead,
    #: one reason per proposed key ({key: reason}). Declining used to be
    #: silent, and 30 of 57 clusters were singletons by 2026-10-08.
    not_joined: Optional[dict] = None
    #: F91 / CL-305 (addendum 773): who OWNS the row when its cluster has no
    #: OPEN assignment — {"session": ..., "handed_by": ...}. With an OPEN
    #: assignment the row INHERITS that session and this must be absent
    #: (`tools/log_fault.py` reads the assignments ledger; no orphan rows).
    assign_to: Optional[dict] = None
    #: F27 / CL-1228 (2026-12-10): one relation per OPEN row that cites a site this draft cites ({"CL-n": "how
    #: this row relates to it"}, >= `row_relations.MIN_RELATION` chars). The door ASKS, never refuses a shared
    #: site, and writes each relation into the new row's Today cell (`row_relations.relation_text`).
    related: Optional[dict] = None
    #: F27 / CL-1262 (2026-12-10, PROVISIONAL R-CL1262-1): the QUALIFIED external finding ids
    #: (`<REPORT>:<ID>`) this row is logged from; each must be held by a list under
    #: `governance/external_intake/`. The door writes them into the Evidence cell and marks a PENDING entry
    #: `ROW CL-n` inside its lock.
    sources: Optional[list] = None
    #: F231 / CL-1557 (2026-12-22): one answer per break-tested cluster whose `files` hold this row's owner
    #: module ({cluster key: answer}). An answer is either {"test_id": "<key>#n", "caught_by": "<what
    #: caught it, or the lens item that would have>"} — the test MISSED this fault, and the door writes a
    #: CAUGHT row found `later` into the lens record — or "unrelated: <why>" (>= NOT_JOINED_MIN_CHARS).
    #: The door ASKS (`breaktest_candidates`) and refuses an unanswered candidate; it never guesses which.
    break_tests: Optional[dict] = None

    @classmethod
    def from_dict(cls, d: dict) -> "FaultDraft":
        known = {f for f in cls.__dataclass_fields__}
        extra = set(d) - known
        if extra:
            raise IntakeRefused(f"unknown draft field(s): {sorted(extra)}")
        return cls(**d)


@dataclass(frozen=True)
class Problem:
    code: str
    message: str
    fatal: bool = True

    def __str__(self) -> str:
        return f"{'REFUSE' if self.fatal else 'warn  '} {self.code}: {self.message}"


# --------------------------------------------------------------------- lock

#: The door's lock lives in the REPO, so the vault gains no stray file, and it
#: ends `.md.lock` so `.gitignore`'s `*.md.lock` (the locked-append sidecars,
#: I53) keeps it out of every commit. It serialises door against door; a writer
#: that skips the door is caught by the mtime guard, which refuses.
#: CL-657 (F27, 2026-11-11): the lock lives under the LIVE root, never the
#: running tree's — since ARCH-06 §28.F every session works in its own
#: worktree, a worktree's `data/` is its own folder, and a LockFileEx lock is a
#: lock on ONE file, so a repo-relative lock was one lock per tree and two
#: doors in two trees never waited on each other.
DOOR_LOCK_REL = Path("data") / "fault_intake" / "fault_log.md.lock"


def door_lock_path(repo: Path = REPO) -> Path:
    """The one door lock every tree shares: under the live root (a linked
    worktree answers its repository's main tree; `live_root` is the one
    resolver)."""
    from adaptive_apex.governance import live_root as _LR
    return _LR.live_root(repo) / DOOR_LOCK_REL


DOOR_LOCK = door_lock_path()


@__import__("contextlib").contextmanager
def door_lock(path: Path = DOOR_LOCK, timeout: float = 60.0):
    import time
    from adaptive_apex.governance.locked_append import (AppendLockTimeout,
                                                        _lock, _unlock)
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    with open(path, "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise AppendLockTimeout(f"no fault-log door lock in "
                                            f"{timeout}s; nothing written")
                time.sleep(0.005)
        try:
            yield
        finally:
            _unlock(lk)


# ---------------------------------------------------------------- encoding

def encode_cell(text: str) -> str:
    r"""One cell as the table stores it: newlines to spaces, a bare `|` to `\|`.

    An already-escaped `\|` is left alone, so encoding is idempotent.
    """
    s = re.sub(r"\s*\n\s*", " ", str(text)).strip()
    return re.sub(r"(?<!\\)\|", r"\\|", s)


def sources_text(d: FaultDraft) -> str:
    """CL-1262: the sentence the door appends to the Evidence cell naming the external findings."""
    srcs = [str(s).strip() for s in (d.sources or []) if str(s).strip()]
    return (" External finding(s) this row is logged from: "
            + ", ".join(f"`{s}`" for s in srcs) + ".") if srcs else ""


def draft_text(d: FaultDraft) -> str:
    """The text whose sites the shared-locus screen reads: Fault, Where, Today, Evidence (+ sources)."""
    return " ".join([d.fault or "", d.where or "", d.today or "", (d.evidence or "") + sources_text(d)])


def compose_row(number: int, d: FaultDraft, hits: Optional[dict] = None, *, preview: bool = False) -> str:
    """The row as it lands. `hits` (CL-1228): the OPEN rows sharing a site, as `row_relations.shared` names
    them; their relations are appended to the Today cell, and the sources to the Evidence cell (CL-1262).

    CL-1420: `preview=True` marks an owed relation in the row; a landing row with one owed is refused by
    name (`IntakeRefused`), never a KeyError."""
    try:
        today = d.today + (_RR.relation_text(hits, d.related or {}, preview=preview) if hits else "")
    except _RR.RelationOwed as exc:
        raise IntakeRefused(f"OPEN row(s) {', '.join(exc.rows)} cite a site this draft cites and `related` "
                            "gives no relation for them; nothing written (CL-1228, CL-1420)") from exc
    cells = [f"**CL-{number}**", encode_cell(d.fault), encode_cell(d.where),
             encode_cell(today), encode_cell(d.evidence + sources_text(d)), encode_cell(d.why),
             encode_cell(d.owner), encode_cell(d.needs_ruling), "—", "OPEN"]
    return "| " + " | ".join(cells) + " |"


# --------------------------------------------------------------- validation

def where_paths(where: str) -> List[str]:
    return _PATH.findall(where or "")


#: The intake rule's basis, kept beside the rule (R1). Research note:
#: `research/R-CLUSTER-INTAKE.md`; Monte Carlo: `scripts/mc_cluster_intake.py`.
INTAKE_RULE_BASIS = (
    "MEMBERSHIP is decided by mechanism, SCHEDULING by file overlap: Chillarege "
    "1992 (ODC, the type 'is implied by the eventual correction'), Cataldo 2006 "
    "and Kasi & Sarma 2013 (conflicting tasks are ORDERED, not merged). "
    "Planted-truth MC, seed 20261008: filename-overlap joining kept 0.12 of "
    "same-mechanism pairs together and stranded 1.000 of late siblings; joining "
    "on (owner, mechanism) kept 1.000 and stranded 0.000 with correct labels, "
    "falling to 0.29 at 40% label error — the labels are the binding constraint. "
    "Hub-weighted file overlap was tested and DROPPED (real top-1 0.596 -> 0.606, "
    "one fault in 104); an automatic diagnosis re-merge was tested and DROPPED "
    "(no gain).")
#: Shortest reason accepted for declining a proposed cluster — long enough to
#: name a mechanism, short enough that it is not an essay. Chosen a priori.
NOT_JOINED_MIN_CHARS = 20


def validate(d: FaultDraft, *, repo: Path = REPO,
             cluster_keys: Optional[Sequence[str]] = None,
             proposals: Optional[Sequence[tuple]] = None,
             taken_numbers: Iterable[int] = (), cl_id: Optional[str] = None,
             rows: Optional[dict] = None, lists: Optional[Sequence[dict]] = None) -> List[Problem]:
    """Every reason the row would land unreadable by one of its consumers.

    `cl_id` (CL-834): the row's id, for the K17 check - the door's preview id, or an existing row's own id
    when an existing row is audited; None reads as an id no reference names.

    `proposals` is the door's cluster proposals for this Where cell; when not
    given they are computed with `propose_clusters` (tests inject them).

    `rows` (CL-1228): the register parsed by `row_relations.parse_rows`; when given, every OPEN row sharing a
    site with the draft needs a relation in `related`. `lists` (CL-1262): the external intake lists; read from
    `governance/external_intake/` when the draft names `sources` and none are given.
    """
    from adaptive_apex.health import benchmark as bm
    out: List[Problem] = []
    for name in ("fault", "where", "today", "evidence", "why", "owner",
                 "needs_ruling", "fault_class"):
        if not str(getattr(d, name) or "").strip():
            out.append(Problem("CELL_EMPTY", f"`{name}` is empty"))

    # the shape, read back by the table's own parser
    row = compose_row(999, d)
    got = _cells(row)
    if len(got) != len(FAULT_LOG_HEADER):
        out.append(Problem("SHAPE", f"composes to {len(got)} cells, the header "
                                    f"declares {len(FAULT_LOG_HEADER)}"))
    else:
        want = [d.fault, d.where, d.today, d.evidence + sources_text(d), d.why, d.owner,
                d.needs_ruling]
        for k, w in enumerate(want, start=1):
            if got[k] != re.sub(r"\s*\n\s*", " ", str(w)).strip():
                out.append(Problem("ROUND_TRIP", f"cell {FAULT_LOG_HEADER[k]!r} "
                                                 f"does not read back as written"))

    # Where: the cluster graph (`fold_clusters.row_modules`) and the proposer
    # read backticked paths and nothing else
    paths = where_paths(d.where)
    if not paths:
        out.append(Problem("WHERE_NO_PATH",
                           "`where` names no backticked path ending .py/.json/"
                           ".jsonl/.yaml/.csv/.md — the conflict graph and the "
                           "cluster proposer read nothing else"))
    for p in paths:
        if not _resolves(p, repo):
            out.append(Problem("WHERE_PATH_ABSENT",
                               f"`{p}` does not resolve under the repo or the "
                               f"vault (fine if its absence IS the fault)",
                               fatal=False))

    # Owner: the leading token the log's vocabulary carries
    lead = re.match(r"[\s*]*([A-Za-z][A-Za-z-]*)", d.owner or "")
    if not lead or lead.group(1).lower() not in OWNER_TOKENS:
        out.append(Problem("OWNER_UNKNOWN",
                           f"Owner must lead with one of {sorted(OWNER_TOKENS)}"))

    # Needs a ruling: ~~`alerts/rulings.py` routes a row to Hussain on
    # `"YES" in needs.upper()` — a substring.~~ (struck 2026-11-03, CL-499:
    # the sitting reads the cell by its STRUCTURE since CL-132, 2026-10-08.)
    # The cell must LEAD with `no` or `**YES**`, and a `no` cell must not carry
    # "yes": that is the one convention for writer and reader. A conditional
    # ruling is written in a `no` cell as a ruling under a condition ("a ruling
    # only if ..."), which `alerts/rulings.py` `ruling_cell` reads CONDITIONAL
    # and WATCHES (CL-499; measured: CL-43's "no for the record; **YES**
    # later, if ..." was queued by the old substring).
    nr = (d.needs_ruling or "").strip()
    # CL-641 (F27, 2026-11-11): `**YES**` must be followed by whitespace or end
    # the cell. The door accepted `**YES**:`, which the recorder
    # (`ruling_record._lead_ok`) refused, so CL-616's and CL-618's answers could
    # not be written until each cell was re-spelled by hand. The door is the one
    # WRITER and stays strict (RFC 9413 s.5.1); the READERS share one predicate,
    # `alerts/rulings.yes_lead`, which every canonical lead satisfies.
    if not (re.match(r"no\b", nr) or re.match(r"\*\*YES\*\*(?=\s|$)", nr)):
        out.append(Problem("RULING_CELL",
                           "`needs_ruling` must lead with `no` or `**YES**` followed "
                           "by a space (e.g. `**YES** — ...`) — the rulings sitting "
                           "and the ruling recorder read nothing else"))
    elif nr.startswith("no") and "YES" in nr.upper():
        out.append(Problem("RULING_AMBIGUOUS",
                           "a `no` cell containing 'yes' is read as an OWED "
                           "ruling by `alerts/rulings.py` — write a conditional "
                           "ruling as `no — ...; a ruling only if <trigger>`, "
                           "which the sitting WATCHES (CL-499)"))

    # Evidence: R1, provenance at the moment of proposing — a date is the
    # least a reader needs to know when the figure was true
    if not _DATE.search(d.evidence or ""):
        out.append(Problem("EVIDENCE_UNDATED",
                           "`evidence` carries no YYYY-MM-DD: R1 requires the "
                           "basis of a figure in the same breath as the figure"))

    # the benchmark class: `tests/test_health_benchmark.py` fails without one
    k = (d.fault_class or "").strip()
    if k.startswith(_K00):
        reason = k.split(":", 1)[1] if ":" in k else ""
        if reason not in bm.K00_REASONS:
            out.append(Problem("CLASS_K00_REASON",
                               f"K00 needs one of {sorted(bm.K00_REASONS)}"))
    elif k and k not in bm.CLASSES:
        out.append(Problem("CLASS_UNKNOWN",
                           f"{k!r} is not in benchmark.CLASSES "
                           f"({', '.join(sorted(bm.CLASSES))}) nor K00:<reason>"))
    elif k == K17 and (cl_id or "") not in k17_named(repo):
        # CL-834: `tests/test_protocol_lens.py` pins K17 to the rows the reference's mapping names; a K17 the
        # door let through redded that pin for every session until reclassed (five rows in one week)
        out.append(Problem("CLASS_K17_UNREFERENCED", k17_words(cl_id)))

    # the cluster: `fold_clusters --check` fails while an open row is unmapped
    keys = set(cluster_keys if cluster_keys is not None else _cluster_keys())
    # CL-657: numbers issued in OTHER trees, read from the shared records
    taken = {int(n) for n in taken_numbers}
    if bool(d.cluster) == bool(d.new_cluster):
        out.append(Problem("CLUSTER_CHOICE",
                           "give exactly one of `cluster` (an existing key) or "
                           "`new_cluster` — the door proposes, it never picks"))
    elif d.cluster and d.cluster not in keys:
        out.append(Problem("CLUSTER_UNKNOWN", f"no cluster {d.cluster!r}"))
    elif d.new_cluster:
        nc = d.new_cluster
        miss = [f for f in ("key", "mechanism", "files", "tier")
                if not nc.get(f)]
        if miss:
            out.append(Problem("NEW_CLUSTER_FIELDS", f"new_cluster lacks {miss}"))
        elif nc["key"] in keys:
            out.append(Problem("NEW_CLUSTER_EXISTS", f"{nc['key']!r} exists"))
        elif cluster_number(nc["key"]) is None:
            out.append(Problem("NEW_CLUSTER_KEY",
                               f"{nc['key']!r} is not F<n>-<NAME> — "
                               f"use F{next_cluster_number(keys, taken)}-<NAME>"))
        elif cluster_number(nc["key"]) in {cluster_number(k) for k in keys} | taken:
            # Found 2026-10-07 by its first other user: the exact-key test let
            # a SECOND F33 in (`F33-SALTED-HASH-SEEDS` beside
            # `F33-CROSS-ASSET-PANEL-OWNERS`). A cluster NUMBER is an id like
            # a fault id, so it is issued, never reused.
            out.append(Problem("NEW_CLUSTER_NUMBER_TAKEN",
                               f"F{cluster_number(nc['key'])} is taken — the "
                               f"next free cluster number is "
                               f"F{next_cluster_number(keys, taken)}"))
        elif nc.get("tier") not in (1, 2, 3):
            out.append(Problem("NEW_CLUSTER_TIER", "tier must be 1, 2 or 3"))

    # THE OWNER MODULE — the label the mechanism rule needs (INTAKE_RULE_BASIS)
    om = (d.owner_module or "").strip().strip("`")
    if not om:
        out.append(Problem(
            "OWNER_MODULE",
            "`owner_module` is empty: name the module whose code the FIX "
            "changes, and put it FIRST among the Where cell's backticked paths "
            "(the clustering rule joins by owner module + mechanism)"))
    elif paths and paths[0] != om:
        out.append(Problem(
            "OWNER_MODULE_NOT_FIRST",
            f"`owner_module` {om!r} must be the FIRST backticked path in "
            f"`where` (found {paths[0]!r} first) — readers take the owner "
            "from that position"))

    # A NEW cluster while the door proposed existing ones: say why, per key
    if d.new_cluster and not d.cluster:
        props = (proposals if proposals is not None
                 else propose_clusters(d.where))
        declined = d.not_joined or {}
        missing = [k for k, *_ in props
                   if len(str(declined.get(k, "")).strip()) < NOT_JOINED_MIN_CHARS]
        if missing:
            out.append(Problem(
                "NOT_JOINED_UNREASONED",
                f"the door proposed {', '.join(missing)} and the draft opens a "
                f"new cluster: give `not_joined` a reason (>= "
                f"{NOT_JOINED_MIN_CHARS} chars) per proposed key, naming why its "
                "MECHANISM differs — a cluster that has already folded other "
                "rows is NOT a reason (CL-166: a late sibling joins its "
                "mechanism's cluster as an open row)"))

    # CL-1228: an OPEN row already on this site — say how this row relates to it; the door writes it in
    if rows is not None:
        hits = _RR.shared(draft_text(d), rows)
        missing = _RR.relation_problems(hits, d.related or {})
        if missing:
            out.append(Problem(
                "SHARED_LOCUS_UNREASONED",
                "OPEN row(s) already cite a site this draft cites: "
                + "; ".join(f"{cl} ({', '.join(hits[cl])})" for cl in missing)
                + f". Read each; if it IS this defect, add your evidence to it instead of logging; otherwise "
                f"give `related` a relation (>= {_RR.MIN_RELATION} chars) per row, naming how the defects "
                "differ. The door writes each relation into the new row (CL-1228)."))
        stray = sorted(set(d.related or {}) - set(hits))
        if stray:
            out.append(Problem("RELATED_NOT_SHARED",
                               f"`related` names {', '.join(stray)}, which share no site with this draft; "
                               "those relations are not written", fatal=False))

    # CL-1262: an external finding id must be one an intake list holds, qualified by its report
    if d.sources:
        from adaptive_apex.governance import external_intake as _EI
        try:
            have = lists if lists is not None else _EI.load_lists(repo)
        except (_EI.IntakeListInvalid, ValueError, OSError) as exc:
            out.append(Problem("SOURCE_LISTS_UNREADABLE", str(exc)))
        else:
            unk = _EI.unknown_sources(list(d.sources), have)
            if unk:
                out.append(Problem(
                    "SOURCE_UNKNOWN",
                    f"no intake list under {_EI.LISTS_REL.as_posix()}/ holds {', '.join(map(str, unk))}: a source is "
                    "a QUALIFIED id <REPORT>:<ID> of a list seeded on the report's receipt (tools/external_intake.py)"))
    return out


# ------------------------------------------------- the break-test lens, asked at the door (F231 / CL-1557)
#
# THE GAP (R3). X24's misclassification rate (the 20% limit kept by R-CL881-1 choice (1), addendum 1542)
# counts only CAUGHT rows found `later` (`breaktest_record.rates`), and a later find arrives HERE, at the
# door. Before this, the door logged a fault on a module a performed break test covered and asked nothing,
# so the only writer (`tools/breaktest_register.py caught --found later`) ran when a finder remembered it:
# 0 later catches in the 20 days after CL-881's build, over 521 door rows (research/cl881_h3/).
# The door now names every such test from the record and refuses until each is answered; it never decides
# whether the test missed the fault, which is the finder's knowledge.

UNRELATED_PREFIX = "unrelated:"


def cluster_files(src: str) -> Dict[str, Tuple[str, ...]]:
    """{cluster key: its `files`} from `fold_clusters.py` source (literal-evaluated, never imported)."""
    out: Dict[str, Tuple[str, ...]] = {}
    for call in _clusters_node(src).elts:
        kw = {k.arg: k.value for k in call.keywords}
        try:
            out[ast.literal_eval(kw["key"])] = tuple(ast.literal_eval(kw["files"])) if "files" in kw else ()
        except (KeyError, ValueError):
            continue
    return out


def draft_owner_module(d: FaultDraft) -> str:
    """The module the fix changes: `owner_module`, else the Where cell's first path (the door's own rule)."""
    if str(d.owner_module or "").strip():
        return str(d.owner_module).strip()
    paths = where_paths(d.where)
    return paths[0] if paths else ""


def performed_tests(lens_rows: Sequence[Mapping]) -> Dict[str, dict]:
    """{test id: its PRESCRIBED row} for every test the record shows prescribed AND performed."""
    from adaptive_apex.research import breaktest_record as BR
    done = {r.get("test_id") for r in lens_rows if r.get("kind") == BR.PERFORMED}
    return {str(r["test_id"]): dict(r) for r in lens_rows
            if r.get("kind") == BR.PRESCRIBED and r.get("test_id") in done}


def breaktest_candidates(owner_module: str, lens_rows: Sequence[Mapping],
                         files_of: Mapping[str, Sequence[str]]) -> Dict[str, List[str]]:
    """{cluster: [performed test ids]} for each cluster whose `files` hold `owner_module`. Pure."""
    om = str(owner_module or "").replace("\\", "/").strip()
    if not om:
        return {}
    out: Dict[str, List[str]] = {}
    for tid in sorted(performed_tests(lens_rows)):
        key = tid.split("#", 1)[0]
        if om in {str(f).replace("\\", "/") for f in files_of.get(key, ())}:
            out.setdefault(key, []).append(tid)
    return out


def breaktest_problems(d: FaultDraft, candidates: Mapping[str, Sequence[str]],
                       lens_rows: Sequence[Mapping]) -> List[Problem]:
    """Every candidate cluster unanswered, and every answer the lens could not record. Pure."""
    out: List[Problem] = []
    answers = d.break_tests or {}
    if not isinstance(answers, dict):
        return [Problem("BREAKTEST_ANSWER", "`break_tests` must be {cluster key: answer}")]
    tests = performed_tests(lens_rows)
    for key in sorted(set(candidates) - set(answers)):
        lines = "; ".join(f"{t} ({tests[t].get('claim_type')}: {str(tests[t].get('claim', ''))[:90]}; "
                          f"items: {', '.join(tests[t].get('items') or ())})" for t in candidates[key])
        out.append(Problem("BREAKTEST_UNANSWERED", (
            f"the owner module is in {key}'s files and {key} performed break test(s) {lines}. Did one MISS this "
            f"fault? Answer in `break_tests`: {{\"{key}\": {{\"test_id\": \"{candidates[key][-1]}\", "
            f"\"caught_by\": \"<what caught it, or the lens item that would have>\"}}}} or "
            f"{{\"{key}\": \"{UNRELATED_PREFIX} <why, >= {NOT_JOINED_MIN_CHARS} chars>\"}}")))
    for key, ans in sorted(answers.items()):
        if isinstance(ans, str):
            why = ans.strip()[len(UNRELATED_PREFIX):].strip() if ans.strip().lower().startswith(UNRELATED_PREFIX) else None
            if why is None or len(why) < NOT_JOINED_MIN_CHARS:
                out.append(Problem("BREAKTEST_ANSWER", (
                    f"{key}: a string answer reads \"{UNRELATED_PREFIX} <why>\" with a reason of at least "
                    f"{NOT_JOINED_MIN_CHARS} chars; got {ans!r}")))
            continue
        if not isinstance(ans, dict):
            out.append(Problem("BREAKTEST_ANSWER", f"{key}: an answer is a string or a {{test_id, caught_by}} object"))
            continue
        tid, by = str(ans.get("test_id") or ""), str(ans.get("caught_by") or "").strip()
        if tid.split("#", 1)[0] != key or tid not in tests:
            out.append(Problem("BREAKTEST_ANSWER", (
                f"{key}: test_id {tid!r} is not a performed break test of {key} in the lens record "
                f"(performed: {', '.join(t for t in sorted(tests) if t.startswith(key + '#')) or 'none'})")))
        if not by:
            out.append(Problem("BREAKTEST_ANSWER", f"{key}: `caught_by` is empty"))
    return out


def breaktest_catches(d: FaultDraft) -> List[Tuple[str, str]]:
    """[(test id, caught_by)] the door writes as CAUGHT found `later` once the row's id is issued."""
    return [(str(a["test_id"]), str(a["caught_by"]).strip())
            for _k, a in sorted((d.break_tests or {}).items()) if isinstance(a, dict)]


#: CL-834: K17 membership is read by `protocol_class` (the door's replay gate may not import the door, HC-39d);
#: the names are the door's own for every caller
K17 = _PC.K17
PROTOCOL_REFERENCE_REL = _PC.PROTOCOL_REFERENCE_REL
k17_named = _PC.k17_named
k17_words = _PC.k17_words


def check_k17_issued(klass: str, cl_id: str, repo: Path = REPO) -> None:
    """CL-834: inside the door's lock, on the ISSUED id (the preview validate read can move): raise when
    `klass` is K17 and the reference does not name `cl_id`."""
    if not _PC.k17_admitted(klass, cl_id, repo, named=k17_named(repo)):
        raise IntakeRefused(k17_words(cl_id))


def note_with_declines(nc: dict, not_joined: Optional[dict]) -> dict:
    """The new cluster's dict with each declined proposal recorded in its note,
    so the next session reading the map sees why the fault was not joined."""
    if not not_joined:
        return nc
    why = "; ".join(f"{k}: {str(v).strip()}" for k, v in sorted(not_joined.items()))
    note = (str(nc.get("note") or "").rstrip() + " " if nc.get("note") else "")
    return dict(nc, note=note + f"DECLINED PROPOSALS at intake — {why}.")


# F27 / CL-939: the number readers live in `cluster_numbers`, shared with the board (which may not import
# the door, HC-39d); the names stay here for every caller of the door's own
_CLUSTER_KEY = _CN.CLUSTER_KEY
cluster_number = _CN.cluster_number
next_cluster_number = _CN.next_cluster_number


def shared_cluster_numbers(*, assign_root=None, live_clusters: Optional[Path] = None) -> set:
    """CL-657 (F27): every cluster number issued in ANY tree, read from the two
    records every tree reaches — the board (`assignments.jsonl`, a live store:
    every cluster the door creates is handed there in the same act, and a
    withdrawn or renumbered one stays there, so an issued number is never
    reissued) and the live tree's own `tools/fold_clusters.py` (clusters that
    were landed or written by hand). A tree's own file is the caller's to add.
    Read INSIDE the door's lock; outside it the set is only a preview.
    What it cannot see: a cluster written by hand into another worktree and
    neither landed nor handed — named, a LIMIT."""
    from adaptive_apex.governance import assignments as AS
    out = set()
    for e in AS._rows(AS.ledger_path(assign_root)):
        for v in e.values():
            if isinstance(v, str):
                n = cluster_number(v)
                if n is not None:
                    out.add(n)
    if live_clusters is not None and Path(live_clusters).exists():
        out |= {n for n in (cluster_number(k) for k in
                            _cluster_rows(Path(live_clusters).read_text(encoding="utf-8")))
                if n is not None}
    return out


def _resolves(p: str, repo: Path) -> bool:
    from .vault_path import vault_root
    vault = vault_root()
    p = p.strip().lstrip("./")
    if (repo / p).exists() or (vault / p).exists():
        return True
    # a bare module name the Where cells often use
    name = p.split("/")[-1]
    for root in ("adaptive_apex", "scripts", "tools", "tests", "config"):
        if any((repo / root).rglob(name)):
            return True
    return False


def _cluster_keys() -> List[str]:
    return [c.key for c in _clusters_module().CLUSTERS]


def _clusters_module():
    import importlib
    import sys
    tools = str(REPO / "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    return importlib.import_module("fold_clusters")


# ----------------------------------------------------------------- proposer

def propose_clusters(where: str, clusters=None, *, k: int = 3,
                     row_modules=None, index=None) -> List[Tuple[str, int, List[str]]]:
    """Up to `k` clusters whose surface shares modules with `where`.

    Raw overlap of basenames, the new row being in NO cluster — the setting
    `PROPOSER_MEASURED` was measured in. Ties sort by key. A zero score is not
    a proposal: the list may be empty, which means no cluster shares a module.

    **CL-363: ONE register read per proposal.** Every cluster's surface is read
    from one index — `index` if the caller holds one, else one read here — so
    the cost no longer grows with the cluster count (it was one full parse per
    cluster: 101 parses, ~45 s, and past 120 s on a re-rendered register), and
    every cluster is scored against the SAME snapshot. The proposal is advice
    read before the door's lock; the id is still read fresh inside it.
    """
    fc = _clusters_module()
    clusters = clusters if clusters is not None else fc.CLUSTERS
    mine = set()
    for m in where_paths(where):
        name = m.split("/")[-1]
        if name in fc.NOT_CONTENTION or m in fc.NOT_CONTENTION:
            continue
        mine.add(name)
    if not mine:
        return []                  # nothing can score: read no register at all
    scored = []
    with fc.one_read(index):       # CL-363: every cluster from ONE read
        for c in clusters:
            surf = ({f.split("/")[-1] for f in c.files}
                    | (row_modules(c) if row_modules else fc.row_modules(c)))
            hit = sorted(mine & surf)
            if hit:
                scored.append((c.key, len(hit), hit))
    scored.sort(key=lambda t: (-t[1], t[0]))
    return scored[:k]


# ------------------------------------------------------------------ issuance

def issued_ids(text: str) -> List[int]:
    return [int(n) for n in re.findall(r"(?m)^\| \*\*CL-(\d+)\*\* \|", text)]


def next_id(text: str, withdrawn: Dict[str, str] = WITHDRAWN_FAULT_IDS) -> int:
    used = set(issued_ids(text)) | {int(w) for w in withdrawn}
    return (max(used) if used else 0) + 1


def classes_ahead_dropped(bench_text: str, log_text: str) -> Tuple[str, List[int]]:
    """`benchmark.py` source without the `FAULT_CLASS` lines for ids the log
    `log_text` has not issued, and the ids dropped — for a COPY of an estate
    whose log was taken at an earlier moment than its benchmark (a pinned
    register beside a live benchmark; a peer's door call lands its class lines
    before its vault row). The door's one write-time refusal on such an id is
    *"CL-n already has a FAULT_CLASS entry"*, so without this a copied estate
    refuses every planted row (CL-402; the gate's own estate, CL-380). The
    live file is never this function's to change: it reads and returns text."""
    start = next_id(log_text)
    ahead = sorted(int(n) for n in re.findall(r'(?m)^\s*"CL-(\d+)":', bench_text)
                   if int(n) >= start)
    if not ahead:
        return bench_text, []
    return (re.sub(r'(?m)^\s*"CL-(\d+)":[^\n]*\n',
                   lambda m: "" if int(m.group(1)) >= start else m.group(0), bench_text),
            ahead)


def id_space_problems(parsed: Sequence[int], carried: Sequence[int],
                      withdrawn: Dict[str, str] = WITHDRAWN_FAULT_IDS) -> List[str]:
    """What is wrong with the fault-id space, or [] — the repaired contiguity
    check (F27's CHECK act, recorded apart from the door's build under R3).

    `parsed` is what the index read; `carried` the bold ids the file holds.
      * every carried id is parsed           (a row the parser misses)
      * every id 1..max is issued OR withdrawn with a reason (no SILENT gap)
      * no withdrawn id is issued            (never reissued, CNA §4.5.3.5)
    """
    out = []
    p, c = set(parsed), set(carried)
    w = {int(k) for k, why in withdrawn.items() if str(why).strip()}
    if c - p:
        out.append(f"carried and not parsed: {sorted(c - p)}")
    if len(parsed) != len(p):
        out.append("an id is parsed twice")
    if p & w:
        out.append(f"withdrawn and issued: {sorted(p & w)}")
    top = max(p | w) if (p | w) else 0
    silent = set(range(1, top + 1)) - p - w
    if silent:
        out.append(f"neither issued nor withdrawn (a SILENT gap): {sorted(silent)}")
    if len(w) != len(withdrawn):
        out.append("a withdrawn id carries no reason")
    return out


def insert_row(text: str, row: str) -> Tuple[str, int]:
    """`text` with `row` inserted after the last fault row; and its index."""
    lines = text.split("\n")
    last = max((n for n, l in enumerate(lines) if l.startswith(FAULT_ROW_PREFIX)),
               default=None)
    if last is None:
        raise IntakeRefused("no fault rows found — the log moved or changed shape")
    header = "| " + " | ".join(FAULT_LOG_HEADER) + " |"
    if [l.rstrip("\r") for l in lines].count(header) != 1:
        raise IntakeRefused("the fault log's header is not found exactly once")
    # The vault file is CRLF (879 of 880 lines, measured 2026-10-07). The new
    # row takes the ENDING OF THE ROW IT FOLLOWS, so a CRLF file stays CRLF and
    # the byte-identical proof below is a proof about bytes, not about text
    # that a newline translation already rewrote.
    eol = "\r" if lines[last].endswith("\r") else ""
    lines.insert(last + 1, row + eol)
    return "\n".join(lines), last + 1


def prove_only_inserted(before: str, after: str, at: int) -> None:
    b, a = before.split("\n"), after.split("\n")
    if len(a) != len(b) + 1 or a[:at] + a[at + 1:] != b:
        raise IntakeRefused("a line other than the inserted one changed")


# ------------------------------------------------------------- code patches

def add_fault_class(src: str, cl_id: str, klass: str, comment: str = "") -> str:
    """`benchmark.py` source with one `FAULT_CLASS` entry added at the end."""
    tree = ast.parse(src)
    node = next((n for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))
                 and any(isinstance(t, ast.Name) and t.id == "FAULT_CLASS"
                         for t in (n.targets if isinstance(n, ast.Assign)
                                   else [n.target]))), None)
    if node is None or not isinstance(node.value, ast.Dict):
        raise IntakeRefused("FAULT_CLASS is not a dict literal in benchmark.py")
    keys = [ast.literal_eval(k) for k in node.value.keys]
    if cl_id in keys:
        raise IntakeRefused(f"{cl_id} already has a FAULT_CLASS entry")
    lines = src.split("\n")
    close = node.value.end_lineno - 1            # the line holding the `}`
    if lines[close].strip() != "}":
        raise IntakeRefused("FAULT_CLASS's closing brace is not on its own line")
    note = [f"    # {c}" for c in _wrap(comment)] if comment else []
    new = lines[:close] + note + [f'    "{cl_id}": "{klass}",'] + lines[close:]
    out = "\n".join(new)
    got = ast.literal_eval(_dict_node(out, "FAULT_CLASS"))
    if got.get(cl_id) != klass or len(got) != len(keys) + 1:
        raise IntakeRefused("the FAULT_CLASS patch did not read back")
    return out


def _dict_node(src: str, name: str):
    for n in ast.parse(src).body:
        targets = n.targets if isinstance(n, ast.Assign) else (
            [n.target] if isinstance(n, ast.AnnAssign) else [])
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            return n.value
    raise IntakeRefused(f"{name} not found")


def _wrap(text: str, width: int = 72) -> List[str]:
    words, out, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + ([cur] if cur else [])


def _clusters_node(src: str):
    v = _dict_node(src, "CLUSTERS")
    if not isinstance(v, ast.Tuple):
        raise IntakeRefused("CLUSTERS is not a tuple literal")
    return v


def _cluster_rows(src: str) -> Dict[str, tuple]:
    out = {}
    for call in _clusters_node(src).elts:
        kw = {k.arg: k.value for k in call.keywords}
        out[ast.literal_eval(kw["key"])] = ast.literal_eval(kw["rows"])
    return out


def add_to_cluster(src: str, key: str, local: str) -> str:
    """`fold_clusters.py` source with `local` appended to cluster `key`'s rows."""
    before = _cluster_rows(src)
    if key not in before:
        raise IntakeRefused(f"no cluster {key!r}")
    call = next(c for c in _clusters_node(src).elts
                if ast.literal_eval({k.arg: k.value for k in c.keywords}["key"]) == key)
    rows = {k.arg: k.value for k in call.keywords}["rows"]
    lines = src.split("\n")
    li, col = rows.end_lineno - 1, rows.end_col_offset - 1
    if lines[li][col] != ")":
        raise IntakeRefused("the rows tuple's closing paren is not where ast says")
    head, tail = lines[li][:col], lines[li][col:]
    stripped = head.rstrip()
    if stripped.endswith("("):                   # `()` -> `("130",)`
        ins = f'"{local}",'
    else:
        # `("117",)` -> `("117", "130")` and `("01", "02")` -> `(..., "130")`:
        # a trailing comma is dropped so the result reads as the file writes
        stripped = stripped[:-1] if stripped.endswith(",") else stripped
        ins = f', "{local}"'
    lines[li] = stripped + ins + tail
    out = "\n".join(lines)
    after = _cluster_rows(out)
    want = dict(before)
    want[key] = tuple(before[key]) + (local,)
    if after != want:
        raise IntakeRefused("the cluster patch did not read back")
    # CL-505: a join never moves what the mechanism was written for
    if _cluster_founded(out) != _cluster_founded(src):
        raise IntakeRefused("the join moved a cluster's founded_on")
    return out


def add_cluster(src: str, nc: dict, local: str, taken: Iterable[int] = ()) -> str:
    """`fold_clusters.py` source with a new `Cluster(...)` at the end of CLUSTERS.
    `taken` is `shared_cluster_numbers` read inside the door's lock (CL-657)."""
    before = _cluster_rows(src)
    taken = {int(n) for n in taken}
    if nc["key"] in before:
        raise IntakeRefused(f"cluster {nc['key']!r} exists")
    # re-checked here, INSIDE the door's lock, so two doors cannot take one
    # number between their validations
    if cluster_number(nc["key"]) in {cluster_number(k) for k in before} | taken:
        raise IntakeRefused(f"cluster number F{cluster_number(nc['key'])} is "
                            f"taken; next free is F{next_cluster_number(before, taken)}")
    tup = _clusters_node(src)
    lines = src.split("\n")
    close = tup.end_lineno - 1
    if lines[close].strip() != ")":
        raise IntakeRefused("CLUSTERS' closing paren is not on its own line")
    # DOUBLE quotes, as every hand-written entry in the file: the first door
    # writes used repr()'s single quotes, and a peer's `key="F3` grep missed
    # them (2026-10-07). json.dumps of a str is a valid Python literal.
    q = lambda v: json.dumps(v, ensure_ascii=False)
    files = ", ".join(q(f) for f in nc["files"]) + ("," if len(nc["files"]) == 1 else "")
    block = ["    Cluster(",
             f"        key={q(nc['key'])},",
             f"        mechanism={q(nc['mechanism'])},",
             f'        rows=("{local}",),',
             # CL-505: the rows the mechanism is written for; a later join
             # appends to `rows` and leaves this, so the views can say so
             f'        founded_on=("{local}",),',
             f"        files=({files}),",
             f"        tier={int(nc['tier'])},"]
    if nc.get("note"):
        block.append(f"        note={q(nc['note'])},")
    block.append("    ),")
    out = "\n".join(lines[:close] + block + lines[close:])
    after = _cluster_rows(out)
    want = dict(before)
    want[nc["key"]] = (local,)
    if after != want:
        raise IntakeRefused("the new cluster did not read back")
    if _cluster_founded(out).get(nc["key"]) != (local,):
        raise IntakeRefused("the new cluster's founded_on did not read back")
    return out


def _cluster_founded(src: str) -> Dict[str, tuple]:
    """CL-505: each cluster's `founded_on`, () where the call carries none."""
    out = {}
    for call in _clusters_node(src).elts:
        kw = {k.arg: k.value for k in call.keywords}
        out[ast.literal_eval(kw["key"])] = (
            tuple(ast.literal_eval(kw["founded_on"])) if "founded_on" in kw
            else ())
    return out


# --------------------------------------------------------------- the audit

def audit_existing(index=None) -> Dict[str, List[str]]:
    """Which of the door's rules each EXISTING row would fail — a measurement,
    not a repair: the door refuses new rows, it never rewrites old ones."""
    from adaptive_apex.governance.id_registry import build_index
    from adaptive_apex.health import benchmark as bm
    fc = _clusters_module()
    clustered = {r for c in fc.CLUSTERS for r in c.rows}
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    idx = index or build_index()
    out: Dict[str, List[str]] = {}
    for i in idx.issuances:
        if i.prefix != "CL" or not i.is_active:
            continue
        if not i.shape_ok:
            out[i.qualified] = ["SHAPE"]
            continue
        d = FaultDraft(fault=i.cell("Fault"), where=i.cell("Where"),
                       today=i.cell("What happens today"),
                       evidence=i.cell("Evidence (measured / quoted)"),
                       why=i.cell("Why it matters"), owner=i.cell("Owner"),
                       needs_ruling=i.cell("Needs a ruling"),
                       fault_class=bm.FAULT_CLASS.get(i.qualified, ""),
                       cluster="_" if (i.local in clustered
                                       or i.local in CL_DISPOSITION) else None,
                       # a DRAFT-only field (2026-10-08): rows written before
                       # it carry no owner label, and the audit measures rows
                       # against the rules a ROW can satisfy, never a new one
                       owner_module=(where_paths(i.cell("Where")) or [""])[0])
        probs = [p.code for p in validate(d, cluster_keys=["_"], proposals=[], cl_id=i.qualified)
                 if p.fatal and p.code not in ("ROUND_TRIP", "OWNER_MODULE",
                                               "OWNER_MODULE_NOT_FIRST")]
        if probs:
            out[i.qualified] = probs
    return out


def tally(audit: Dict[str, List[str]]) -> Counter:
    return Counter(c for v in audit.values() for c in v)
