"""ARCHITECTURE — spec↔code↔governance conformance. Build step 11.

Reflexion model (Murphy-Notkin-Sullivan 2001, grade A): intended
architecture = spec nodes; source model = the traceability matrix's scan of
modules and tests; every mapping classified CONVERGENT / DIVERGENT /
ABSENT. Architectural drift cannot be prevented by construction and must be
checked regularly (Perry-Wolf) — the v21→v23 skew and the R-EST-3 id
collision both happened before this lens existed (spec H18 basis).

RULE (spec ``sync_spec_to_code.rule``): a DIVERGENT or ABSENT item on a
money-moving or judge-path node is RED (freeze scoped to that loop);
elsewhere AMBER with a runbook entry.

GOVERNANCE CONFORMANCE — the seven checks, mechanised where the record
supports it today, and each check HONEST about its coverage:
* enforcement points: every BINDING ruling in governance/ruling_register.py
  must be cited by at least one test file — rows with none are GAPS;
* orphan citations: every R-FAM-N id cited in the health package must
  exist in the register (the R-EST-3 collision class). The register itself
  documents that suffixed amendment ids (R-EST-3a..) are clauses, not
  rulings — the same exemption applies here;
* append-only ledgers: verified by prefix-hash comparison against a stored
  snapshot — an in-place edit changes the prefix and is caught.
The remaining four (two-lane on every decision path, single-writer from
the code graph, mandate refusal tests under mutation, KC4 completeness)
are wired to the lineage graph and the mutation drill where those observe
the estate; their coverage is what the lineage record covers, reported as
such.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .. import HEALTH_DATA_DIR
from ..graphs import MeasuredDependencyGraph, TraceabilityMatrix
from ..ledger import CheckReceipt

CONVERGENT = "CONVERGENT"
DIVERGENT = "DIVERGENT"
ABSENT = "ABSENT"

SNAPSHOT_BASENAME = "append_only_snapshots.json"


@dataclass(frozen=True)
class SpecNode:
    node: str
    terms: Tuple[str, ...]
    money_or_judge_path: bool = False


def classify(matrix: TraceabilityMatrix, nodes: Sequence[SpecNode],
             ) -> Dict[str, str]:
    """Reflexion classification per spec node. CONVERGENT needs module AND
    test present; module without test (or test without module) is
    DIVERGENT — something exists that the full mapping does not confirm;
    neither is ABSENT."""
    out: Dict[str, str] = {}
    for n in nodes:
        row = matrix.row_for(n.node, n.terms)
        if row.modules and row.tests:
            out[n.node] = CONVERGENT
        elif row.modules or row.tests:
            out[n.node] = DIVERGENT
        else:
            out[n.node] = ABSENT
    return out


def sync_receipts(run_on: str, matrix: TraceabilityMatrix,
                  nodes: Sequence[SpecNode]) -> List[CheckReceipt]:
    """The spec's rule applied: DIVERGENT/ABSENT on a money/judge node is
    RED (raw — the authority ladder still gates the estate outcome);
    elsewhere AMBER."""
    cls = classify(matrix, nodes)
    receipts = []
    for n in nodes:
        verdict = cls[n.node]
        if verdict == CONVERGENT:
            outcome, detail = "GREEN", f"{n.node}: convergent"
        elif n.money_or_judge_path:
            outcome, detail = "RED", (
                f"{n.node}: {verdict} on a money/judge-path node")
        else:
            outcome, detail = "AMBER", (
                f"{n.node}: {verdict} — runbook entry")
        receipts.append(CheckReceipt(
            run_on=run_on, checker="ARCHITECTURE", component_no=48,
            component_label="Shared truth layer",
            question_id=f"ARCH.{n.node}", outcome=outcome, seed=None,
            inputs_note=f"matrix@{matrix.at_commit}", detail=detail))
    return receipts


# --------------------------------------------------------------------------
# Governance conformance.
# --------------------------------------------------------------------------

#: R-FAM-N, exactly the register's pattern; suffixed clause ids exempted
#: (the register's own R-EST-3a..u precedent).
_RULING_CITE = re.compile(r"\bR-[A-Z]+-\d+\b")


def enforcement_gaps(binding_ruling_ids: Iterable[str],
                     test_dir: str = "tests") -> List[str]:
    """Binding rulings with no citation in any test file are GAPS.

    CL-925 (F246, 2026-11-20): a citation is the id as a WHOLE id. This was a
    substring test (`r not in corpus`), so a ruling whose id is the prefix of
    a later one in its family read as cited on every mention of the later one
    (measured at 31d02c64: 34 gaps reported, 35 by whole id). The id is now
    matched not inside a longer word and not followed by a digit; a suffixed
    clause id still cites its parent, as the register rules."""
    corpus = ""
    if os.path.isdir(test_dir):
        for fn in os.listdir(test_dir):
            if fn.endswith(".py"):
                try:
                    with open(os.path.join(test_dir, fn),
                              encoding="utf-8") as fh:
                        corpus += fh.read()
                except OSError:
                    continue
    return sorted(r for r in binding_ruling_ids
                  if not re.search(r"(?<![A-Za-z0-9-])" + re.escape(r) + r"(?![0-9])", corpus))


def orphan_citations(paths: Iterable[str],
                     register_ids: Set[str]) -> Dict[str, List[str]]:
    """Ids cited in the given files that do not exist in the register —
    the R-EST-3 collision class. Returns path -> orphaned ids."""
    orphans: Dict[str, List[str]] = {}
    for p in paths:
        try:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        cited = set(_RULING_CITE.findall(text))
        missing = sorted(cited - register_ids)
        if missing:
            orphans[p] = missing
    return orphans


# ---------------------------------------------------------------- CL-115 --
#
# **THE GAP, NAMED BEFORE THE BUILD (R3).** `orphan_citations` above is
# correct and its callers pass it `adaptive_apex/health/*.py` plus
# `checkers/*.py` -- the health package, and nothing else (see
# `scripts/run_health_checker.py`, `run_arch_light`). A ruling id cited
# anywhere else in the estate is invisible to the nightly `ARCH.orphans`
# receipt, which therefore reads GREEN while orphans exist.
#
# WHAT THE SYSTEM DID IN ITS ABSENCE, measured rather than argued: the two
# economics-gate rulings CL-115 names were cited by `config/system.yaml`,
# `runtime/economics.py` and `runtime/config_resolution.py` from 2026-08-21
# and were absent from the register for 47 days. They were found on
# 2026-10-06 by a session widening this scan BY HAND during F21's station 1.
# No standing check could have found them, and after they are registered no
# standing check would find the next one either. That is the gap; registering
# the two ids closes the instance and leaves the class open.
#
# **THE IDS ARE NOT SPELLED OUT IN THIS FILE, ON PURPOSE.** A checker that
# documents a fault by naming the ruling ids becomes a CITER of them, and
# this file sits inside the health-package glob the old scan reads -- so the
# prose describing the blind spot would itself fill it, and the measurement
# proving the old scope blind would stop reproducing. Found by running
# `tests/test_cl115_cited_rulings.py`, not by reading this. The ids are in
# `adaptive_apex/governance/orphan_exemptions.py`, the ledger, and the
# register.
#
# **WHAT THIS DOES THAT THE FAULT DID NOT REQUIRE.** CL-115 is about two ids
# in two runtime modules and one YAML file. This covers every `.py` under
# `adaptive_apex/`, `scripts/` and `tools/` and every `config/*.y[a]ml` --
# config being a first-class citer the old scan's own regex would have
# matched but whose files it never opened -- and it REPORTS ITS OWN SCOPE in
# the receipt, so a future narrowing is visible rather than silent.
#
# ── SCOPE, and why it stops where it does ──────────────────────────────────
# Markdown is deliberately OUT: the ledger, research notes and the vault cite
# rulings narratively, and a ratified ruling may be deliberately unregistered
# there. The live case that settled it (session `-f2`, 2026-10-07): R-F16-1..3
# are ratified in ledger addendum 625 and deliberately absent from the
# register under the sitting precedent of addendum 611. A markdown-scoped
# orphan check would call all three orphans and be WRONG, not merely noisy.
# The boundary is therefore: a citation that BINDS CODE BEHAVIOUR is in scope
# -- which is why `config/` is in, since `gates.economics.min_edge_to_cost`
# and `edge_realization_haircut` are decision-path values -- and a narrative
# citation is out.
#: Where a ruling citation can bind behaviour. Globs, relative to the repo.
ORPHAN_SCAN_GLOBS: Tuple[str, ...] = (
    "adaptive_apex/**/*.py",
    "scripts/**/*.py",
    "tools/**/*.py",
    "config/*.yaml",
    "config/*.yml",
)

# ── THE EXEMPTION ─────────────────────────────────────────
#
# Widening the scan leaves exactly one id that is cited, unregistered, and
# will never be registered. The list of such ids, the research that shaped
# its self-retiring form, and the rule for adding one all live in
# `adaptive_apex/governance/orphan_exemptions.py` — NOT here, and the reason
# is worth the line: an entry must QUOTE the record that makes the absence
# deliberate, so it contains the ruling id as a literal, and this file sits
# inside the health-package glob that `ARCH.orphans` and
# `tests/test_f21_governance_tooling.py` both scan. Held here, the checker's
# own suppression list read as an orphan citation and took that test red.
# A suppression that trips the check it suppresses is in the wrong layer.
from ...governance.orphan_exemptions import (  # noqa: E402
    EXEMPT_ORPHANS, SCAN_SELF)


def scan_paths(repo: str = ".",
               globs: Iterable[str] = ORPHAN_SCAN_GLOBS) -> List[str]:
    """Every file in scope, sorted, repo-relative with forward slashes.

    This module is excluded: see `SCAN_SELF`.
    """
    import glob as _g
    out = set()
    for pattern in globs:
        for p in _g.glob(os.path.join(repo, pattern), recursive=True):
            if os.path.isfile(p):
                rel = os.path.relpath(p, repo).replace("\\", "/")
                if rel != SCAN_SELF:
                    out.add(rel)
    return sorted(out)


def estate_orphan_citations(
        register_ids: Set[str], repo: str = ".",
        globs: Iterable[str] = ORPHAN_SCAN_GLOBS,
        exempt: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    """``(orphans, exempted)``, each ``id -> the files citing it``.

    Keyed on the ID rather than the path, unlike `orphan_citations`: the
    question "is this ruling resolvable?" is a property of the id, and an
    id-keyed report is what lets the exemption be about the ruling rather
    than about wherever it happens to be mentioned today.
    """
    exempt = EXEMPT_ORPHANS if exempt is None else exempt
    orphans: Dict[str, List[str]] = {}
    exempted: Dict[str, List[str]] = {}
    for rel in scan_paths(repo, globs):
        try:
            with open(os.path.join(repo, rel), encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        for rid in sorted(set(_RULING_CITE.findall(text))):
            if rid in register_ids:
                continue
            (exempted if rid in exempt else orphans).setdefault(
                rid, []).append(rel)
    return orphans, exempted


def stale_exemptions(register_ids: Set[str], repo: str = ".",
                     globs: Iterable[str] = ORPHAN_SCAN_GLOBS,
                     exempt: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Exemptions that are no longer EARNED -> why. The self-retiring half.

    An exemption is earned only while BOTH hold: the id is still cited
    somewhere in scope (otherwise it suppresses nothing -- the FSE 2025
    "practically useless" case, 50.8% of the suppressions they measured) and
    the id is still absent from the register (otherwise it suppresses a
    question that now has an answer). Checked as a CONJUNCTION on one id;
    R-EST-15's audit is the estate's record of what reading two clauses
    separately costs.
    """
    exempt = EXEMPT_ORPHANS if exempt is None else exempt
    cited: Set[str] = set()
    for rel in scan_paths(repo, globs):
        try:
            with open(os.path.join(repo, rel), encoding="utf-8",
                      errors="replace") as fh:
                cited |= set(_RULING_CITE.findall(fh.read()))
        except OSError:
            continue
    stale = {}
    for rid, basis in sorted(exempt.items()):
        if rid in register_ids:
            stale[rid] = ("now IN the register, so the exemption suppresses a "
                          "question that has an answer -- remove it")
        elif rid not in cited:
            stale[rid] = ("no longer cited anywhere in scope, so the "
                          "exemption suppresses nothing -- remove it")
        elif not basis.strip():
            stale[rid] = "carries no basis; an unjustified exemption is a hole"
    return stale


#: I58 / CL-110 (2026-10-06; research/R-I58-append-only-monitor.md). The
#: monitor hashed raw bytes, so a line-ending change (core.autocrlf, a
#: mixed-EOL file) and the in-place corrections the ledger's own rules
#: sanction (strike the wrong text, leave it struck, append a dated note)
#: read RED "history rewritten" — intermittently since 2026-09-19 — and it
#: kept no diff, so a real rewrite could not be told from either.
SNAPSHOT_FORMAT = 2                         # 2 = line-ending-normalised prefix
PREV_DIR = "append_only_prev"               # last-seen text of a TEXT ledger, compressed
CHANGES_BASENAME = "append_only_changes.jsonl"
#: what marks a sanctioned in-place correction in a text ledger
_SANCTION = re.compile(r"~~|\*\((?:struck|dated|corrected)|dated (?:note|correction|addition)|"
                       r"\(struck\b|re-spelled", re.I)
_WORD = re.compile(r"[^\s~*`_]+")


def _norm(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def kept_in(old_line: str, new_line: str) -> bool:
    """The old line's words survive, in order, in the new line."""
    old, new = _WORD.findall(old_line), _WORD.findall(new_line)
    it = iter(new)
    return bool(old) and all(w in it for w in old)


#: F192 / CL-736: a C0 control byte other than TAB, LF and CR, or DEL — a byte
#: no text record means to hold, and one that makes grep and ripgrep read the
#: whole file as binary (measured on the ledger, research/R-F192-ledger-nul-byte.md)
CONTROL_BYTE = re.compile(r"[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]")


def escape_controls(line: str) -> str:
    """`line` with each control byte written as its four-character escape,
    backslash-x and two lowercase hex digits — the one spelling ruled for
    CL-736 (Hussain, "yes", ledger note under addendum 1255)."""
    return CONTROL_BYTE.sub(lambda m: "\\x%02x" % ord(m.group(0)), line)


def escaped_controls(gone: Iterable[str], added: Iterable[str]) -> List[Tuple[str, str]]:
    """F192 / CL-736: the (gone, added) pairs where the added line is the gone
    line with its control bytes, and nothing else, written as escapes. Each
    added line answers one gone line. A gone line with no control byte is
    never a candidate, so this cannot excuse any other edit."""
    pool: Dict[str, int] = {}
    for ln in added:
        pool[ln] = pool.get(ln, 0) + 1
    out = []
    for g in gone:
        if not CONTROL_BYTE.search(g):
            continue
        e = escape_controls(g)
        if pool.get(e, 0) > 0:
            pool[e] -= 1
            out.append((g, e))
    return out


def classify_text_change(old_text: str, new_text: str) -> Tuple[str, List[str], int]:
    """("GREEN" | "RED", lost lines, sanctioned corrections) for a text
    ledger whose prefix changed. A line that vanished is KEPT when its words
    survive in order in a new line carrying a strike or a dated-correction
    mark — the ledger's own rule. Anything else is history lost.

    F192 / CL-736, the one byte-level allowance: a vanished line is also KEPT
    when an added line is exactly it with its control bytes written as escapes
    (`escaped_controls`). A strike cannot remove such a byte — the struck copy
    still carries it — so this is the only correction that can; its words are
    unchanged, and any other difference on the line still reads as lost."""
    from collections import Counter as _C
    old_c, new_c = _C(old_text.split("\n")), _C(new_text.split("\n"))
    gone = [ln for ln, n in (old_c - new_c).items() for _ in range(n) if ln.strip()]
    added = [ln for ln, n in (new_c - old_c).items() for _ in range(n)]
    marked = [ln for ln in added if _SANCTION.search(ln)]
    escaped = _C(g for g, _e in escaped_controls(gone, added))
    lost, corrected = [], 0
    for ln in gone:
        if escaped[ln] > 0:
            escaped[ln] -= 1
            corrected += 1
        elif any(kept_in(ln, m) for m in marked):
            corrected += 1
        else:
            lost.append(ln)
    return ("RED" if lost else "GREEN"), lost, corrected


class AppendOnlyMonitor:
    """Prefix-hash snapshots: an append extends the file, so yesterday's
    prefix hashes identically today. An in-place edit changes the prefix
    and is caught (governance check 3).

    I58 / CL-110: the prefix is compared line-ending-normalised; a TEXT
    ledger (`.md`) whose prefix changed is diffed against its last-seen text
    and a sanctioned, struck correction reads GREEN with the count named,
    while a line whose words are gone reads RED, named; every change is
    recorded in `append_only_changes.jsonl`. A machine store (`.jsonl`)
    allows no correction: any prefix change is RED.

    F58 / CL-167 (2026-10-12): THE BASELINE LEAVES THE TREE. It was a
    tracked file under `data/health/`, so a whole-tree rewind took it back
    WITH the stores and the next nightly read GREEN — measured on HEAD's own
    blobs for all four machine stores (research/R-CL167-live-stores.md §2),
    and 0 of 12 clean rewinds caught in the break test. The estate's default
    instance now keeps it under git's common directory
    (`live_stores.home`), which no working-tree operation reaches,
    `stash --all` and `clean -x` included; it is seeded once from the old
    in-tree copy so no store restarts at first sight. An explicit `root`
    keeps everything under that root, as every test and gate passes one.
    And a store that is GONE while its baseline stands is RED — it read
    SKIPPED, which is how a `clean -x` deletion would have passed."""

    def __init__(self, root: str = HEALTH_DATA_DIR,
                 baseline_root: Optional[str] = None) -> None:
        self.root = root
        if baseline_root is None and root == HEALTH_DATA_DIR:
            baseline_root = self._out_of_tree_baseline()
        self.base = baseline_root or root
        self.path = os.path.join(self.base, SNAPSHOT_BASENAME)
        self.snaps: Dict[str, Dict[str, object]] = {}
        self.last: Dict[str, str] = {}
        seed = os.path.join(root, SNAPSHOT_BASENAME)
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                self.snaps = json.load(fh)
        elif self.base != root and os.path.exists(seed):
            with open(seed, encoding="utf-8") as fh:      # one-time migration
                self.snaps = json.load(fh)
            old_prev = os.path.join(root, PREV_DIR)
            if os.path.isdir(old_prev) and not os.path.isdir(os.path.join(self.base, PREV_DIR)):
                import shutil
                shutil.copytree(old_prev, os.path.join(self.base, PREV_DIR))

    @staticmethod
    def _out_of_tree_baseline() -> Optional[str]:
        """`<git common dir>/amos-live-stores/<tree>/append_only`, or None
        (in-tree, as before) when this is not a git working tree."""
        try:
            from adaptive_apex.governance.live_stores import home, is_live_tree
            # an estate COPY run under the real git dir (the smoke test, the
            # benchmark) keeps its baseline in its own tree, as before — it
            # must neither read nor write the live tree's
            if not is_live_tree("."):
                return None
            return os.path.join(home("."), "append_only")
        except Exception:
            return None

    @staticmethod
    def _prefix_hash(path: str, length: int) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            h.update(_norm(fh.read())[:length])
        return h.hexdigest()

    def _prev_path(self, ledger_path: str) -> str:
        return os.path.join(self.base, PREV_DIR, os.path.basename(ledger_path) + ".gz")

    def check_and_update(self, ledger_path: str) -> str:
        """GREEN on append or unchanged (or a sanctioned text correction);
        RED on lost history; SKIPPED first sight or a snapshot of the older
        format (a snapshot must exist before mutation is checkable)."""
        import gzip
        if not os.path.exists(ledger_path):
            snap = self.snaps.get(ledger_path)
            if snap is None:
                return "SKIPPED"
            # F58: gone while its baseline stands — deleted, never "not yet seen".
            # The baseline is kept, so the store stays RED until it is back.
            self.last[ledger_path] = (f"the store is GONE; its baseline holds "
                                      f"{snap['length']} byte(s)")
            self._record(ledger_path, "RED", 0, [])
            return "RED"
        with open(ledger_path, "rb") as fh:
            data = _norm(fh.read())
        size = len(data)
        text_ledger = ledger_path.endswith(".md")
        snap = self.snaps.get(ledger_path)
        self.last[ledger_path] = ""
        if snap is None or snap.get("format") != SNAPSHOT_FORMAT:
            verdict = "SKIPPED"
            self.last[ledger_path] = "first sight in this format — snapshot taken"
        else:
            old_len = int(snap["length"])
            prefix_ok = size >= old_len and hashlib.sha256(data[:old_len]).hexdigest() == snap["sha256"]
            if prefix_ok:
                verdict = "GREEN"
            elif text_ledger and os.path.exists(self._prev_path(ledger_path)):
                with gzip.open(self._prev_path(ledger_path), "rb") as fh:
                    old_text = fh.read().decode("utf-8", errors="replace")
                new_text = data.decode("utf-8", errors="replace")
                verdict, lost, corrected = classify_text_change(old_text, new_text)
                merged = merged_text_lines(old_text, new_text)
                self.last[ledger_path] = (
                    f"{corrected} sanctioned in-place correction(s), history kept"
                    + (f"; {len(lost)} line(s) LOST: " + " | ".join(l[:90] for l in lost[:3]) if lost else "")
                    # F44 / CL-144, SHADOW: named, never a verdict change
                    + (f"; SHADOW: {len(merged)} line(s) carried in BOTH forms beside their "
                       f"original (CL-144): " + " | ".join(m[:90] for m in merged[:3])
                       if merged else ""))
                self._record(ledger_path, verdict, corrected, lost, merged)
            else:
                verdict = "RED"       # truncation or a rewritten machine store
                self.last[ledger_path] = "the prefix changed and this store allows no correction"
                self._record(ledger_path, verdict, 0, [])
        self.snaps[ledger_path] = {"length": size, "sha256": hashlib.sha256(data).hexdigest(),
                                   "format": SNAPSHOT_FORMAT}
        os.makedirs(self.base, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        if text_ledger:
            os.makedirs(os.path.dirname(self._prev_path(ledger_path)), exist_ok=True)
            # F98 / CL-336: the gzip member is built in memory and published
            # whole; its readers (`gzip.open(..., "rb")`) read the same bytes
            # of `data` as before. The member header carries no file name now
            # (gzip.compress writes none), which no reader looks at.
            _dr.write_bytes(self._prev_path(ledger_path), gzip.compress(data))
        _dr.write_text(self.path, json.dumps(self.snaps, sort_keys=True), encoding="utf-8")
        return verdict

    def _record(self, ledger_path: str, verdict: str, corrected: int, lost: List[str],
                merged: List[str] = ()) -> None:
        try:
            from adaptive_apex.governance.locked_append import append_line
        except ImportError:                                   # pragma: no cover
            return
        row = {"ledger": ledger_path, "verdict": verdict, "corrected": corrected,
               "lost": [l[:300] for l in lost[:20]], "lost_count": len(lost)}
        if merged:
            row["merged_shadow"] = [m[:300] for m in merged[:20]]
            row["merged_count"] = len(merged)
        append_line(os.path.join(self.root, CHANGES_BASENAME), json.dumps(row, sort_keys=True))


def merged_text_lines(old_text: str, new_text: str) -> List[str]:
    """F44 / CL-144, SHADOW: the lines a text ledger's change ADDS that nearly
    duplicate the line they stand beside — a correction carried in BOTH its
    forms, which `classify_text_change` cannot see because nothing is lost.
    Read per block through `ledger_stage.merged_corrections` (the stager's
    own pairing), imported here lazily because that module imports this one.

    RECORDED AND NAMED, NEVER A VERDICT CHANGE: the stager REFUSES the same
    shape at commit; here it rides on the existing receipt's detail until a
    detector change claims it with evidence (the detector gate's rule)."""
    try:
        from adaptive_apex.governance.ledger_stage import merged_corrections
    except ImportError:                                       # pragma: no cover
        return []
    return [m.added for m in merged_corrections(old_text, new_text)]


#: The verdicts of `record_change`, in the order a reader should worry about them.
RECORD_KEPT = ("SAME", "APPEND", "CORRECTED")
RECORD_LOST = ("REWRITE", "DELETED")


def record_change(old: bytes, new: Optional[bytes], path: str) -> Tuple[str, str]:
    """F66 / CL-205: what one change did to a COMMITTED record, judged by the
    rule `AppendOnlyMonitor` applies to a ledger — never a second copy of it.
    Returns (verdict, detail):

      SAME       the bytes differ only in line endings (`_norm`), or not at all
      APPEND     the old record is a prefix of the new one (`_norm`); or, for a
                 `.json` whose old and new values are both LISTS, the new list
                 begins with every element of the old one — a gate that
                 accumulates its runs as `prev + [run]` changes the closing
                 bracket's byte offset and nothing else (measured 2026-10-12:
                 4 of 30 historic byte rewrites under the artifacts folder)
      CORRECTED  a `.md` record whose vanished lines survive in a struck or
                 dated-correction line (`classify_text_change`, the ledger's rule)
      REWRITE    anything else: a word of the record is gone
      DELETED    `new` is None

    Pure: no I/O, no clock."""
    if new is None:
        return "DELETED", "the committed record no longer exists at its path"
    o, n = _norm(old), _norm(new)
    if o == n:
        return "SAME", "line endings only" if old != new else "unchanged"
    if n.startswith(o):
        return "APPEND", f"+{len(n) - len(o)} bytes after the committed {len(o)}"
    if path.endswith(".json"):
        try:
            ov, nv = json.loads(o.decode("utf-8")), json.loads(n.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            ov = nv = None
        if isinstance(ov, list) and isinstance(nv, list) and nv[:len(ov)] == ov:
            return "APPEND", f"list {len(ov)} -> {len(nv)} elements, the first {len(ov)} unchanged"
    if path.endswith(".md"):
        verdict, lost, corrected = classify_text_change(o.decode("utf-8", errors="replace"),
                                                        n.decode("utf-8", errors="replace"))
        if verdict == "GREEN":
            return "CORRECTED", f"{corrected} struck/dated correction(s), no line lost"
        return "REWRITE", f"{len(lost)} line(s) lost: " + " | ".join(l[:80] for l in lost[:2])
    return "REWRITE", f"the committed {len(o)} bytes are not a prefix of the new {len(n)}"


def single_writer_receipt(run_on: str, graph: MeasuredDependencyGraph,
                          ) -> CheckReceipt:
    breaches = graph.single_writer_breaches()
    return CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="Q48.C1.writer",
        outcome="GREEN" if not breaches else "RED", seed=None,
        inputs_note=f"lineage facts={len(graph.writers)}",
        detail=("one producer per fact type" if not breaches else
                f"single-writer breach: { {k: sorted(v) for k, v in breaches.items()} }"))
