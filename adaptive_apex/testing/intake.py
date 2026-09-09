"""Tester intake — the verified door between the creation loop's passes
and the T0/T1 tier. Correction 4 of the 2026-08-30 ratification, exactly.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The background daemon appends
passes to `bg_passes.jsonl`, and nothing verified that feed against the
authority before a strategy would start trading paper. A feed row is a
DERIVED PROJECTION — fast to read, and precisely the kind of copy that
drifts (R-002's shape). The ruling: **the scorecard is the single
authority; the feed is cache, never truth.**

WHAT VERIFICATION MEANS HERE, FIELD BY FIELD
=============================================
Before a strategy's first T0 run, its feed entry is checked against:

* **the scorecard row** — the strategy id must exist with status
  ``passed`` (the F26 status cell, read from the workbook the creation
  loop generates);
* **the spec hash** — the frozen specification is the POOL's spawn
  record (the registration row written at spawn time, which nothing may
  edit). The intake computes a canonical hash over that record's
  identity fields and stores it; the same hash is recomputed at every
  later parity run, so a drifted recipe can never masquerade as the
  registered one.

**A mismatch is a DEFECT, not a discrepancy to smooth over:** intake of
THAT strategy halts, the defect is reported with both sides quoted, and
the feed is never trusted to reconcile — the fix flows from the
authority outward. Verification outcomes are logged through the
attribution interface (a lesson filed via the decay monitor's ledger),
so a halted intake is a visible backlog item, not a silent skip.

DETERMINISM: pure reads and hashing; dates threaded; no clock.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
from dataclasses import asdict, dataclass
from typing import Optional

REPO = pathlib.Path(__file__).resolve().parents[2]


class IntakeHalted(Exception):
    """The feed and the authority disagree. The strategy does not enter."""


class IntakeParked(IntakeHalted):
    """The authority's answer is a SETTLED park, not a defect: the
    scorecard row carries the park's recorded reason. Subclasses
    IntakeHalted so any caller that does not distinguish still refuses
    admission; a caller that does may record the park once and stop
    re-asking (2026-09-07, the watcher's intake-starvation finding)."""


@dataclass(frozen=True)
class VerifiedStrategy:
    """One strategy admitted to the tester, with its frozen identity."""

    strategy_id: str
    family: str
    instrument: str
    spec_hash: str
    scorecard_status: str
    verified_on: str
    source_batch: str
    #: Added 2026-09-03 (all-timeframes/all-classes directive, addendum
    #: 181): the bar size the strategy was judged on — a pass stepped on
    #: any other series would be a different strategy. Older feed rows
    #: carry no interval; "1d" records what was already true of them.
    interval: str = "1d"
    #: Multi-asset strategies: every leg, order preserved. Empty tuple =
    #: single-instrument (the `instrument` field), which every current
    #: row is. R-CL-26 scores each leg beside the aggregate downstream.
    instruments: tuple = ()
    #: Gap-check E (2026-09-03): the documentation contract's analytics
    #: fields — which bucket the strategy came from and under which
    #: membership version. "unbucketed"/"none" record what was true of
    #: rows admitted before the P-R33 cut existed.
    bucket_of_origin: str = "unbucketed"
    membership_version: str = "none"


def spec_hash_from_pool(pool_path, strategy_id: str) -> str:
    """The canonical hash of the FROZEN spec: the spawn registration row.

    The spawn row is the specification's registered identity — written
    prospectively, append-only, and resolved later without mutation. The
    hash covers the fields that define WHAT the strategy is (id, family,
    instrument/bar, basis text carrying shape, convention cutoff, origin
    and E-fields) and deliberately excludes resolution fields, which
    record what HAPPENED to it.
    """
    from adaptive_apex.research.trial_registry import read
    rows = [t for t in read(pool_path) if t.trial_id == strategy_id]
    if not rows:
        raise IntakeHalted(
            f"{strategy_id}: no spawn record in the trial pool — a "
            "strategy with no registered specification cannot be tested, "
            "because there is nothing frozen to test against")
    t = rows[0]
    identity = {
        "trial_id": t.trial_id, "date": t.date,
        "trial_type": t.trial_type.value, "strategy_id": t.strategy_id,
        "family": t.family, "instrument_bar_size": t.instrument_bar_size,
        "basis": t.basis,
    }
    canonical = json.dumps(identity, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def scorecard_status(book_path, strategy_id: str) -> Optional[str]:
    """The authority's word: the F26 status cell for this id, or None."""
    import openpyxl
    from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
    wb = openpyxl.load_workbook(book_path, read_only=True)
    sheet = wb[SHEET_SCORECARD]
    rows = sheet.iter_rows(values_only=True)
    headers = [str(c or "") for c in next(rows)]
    try:
        c_id = next(i for i, h in enumerate(headers)
                    if h.startswith("Strategy ID"))
        c_st = next(i for i, h in enumerate(headers)
                    if h.startswith("F26 · Status"))
    except StopIteration:
        raise IntakeHalted("the scorecard's Strategy ID / F26 Status "
                           "columns were not found — the authority is "
                           "unreadable, so nothing is admitted")
    for row in rows:
        if row[c_id] == strategy_id:
            return str(row[c_st]) if row[c_st] else None
    return None


def verify(feed_row: dict, *, pool_path, book_path, verified_on: str,
           lessons_path=None) -> VerifiedStrategy:
    """Correction 4, executed: feed vs authority, halt on any mismatch.

    `feed_row` is one line of `bg_passes.jsonl` (or an equivalent dict).
    Returns the admitted strategy with its frozen spec hash. Raises
    `IntakeHalted` — after filing the defect as a lesson where a
    lessons path is given — on any disagreement.
    """
    sid = str(feed_row.get("strategy_id") or "").strip()
    if not sid:
        raise IntakeHalted("a feed row without a strategy id verifies "
                           "nothing")

    def _halt(why: str):
        # File the defect on the SAME lesson ledger the decay monitor
        # reads (row shape matched to its `_append` writes), so a halted
        # intake is a visible backlog item, not a silent skip.
        if lessons_path is not None:
            try:
                p = pathlib.Path(lessons_path)
                p.parent.mkdir(parents=True, exist_ok=True)
                with p.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({
                        "lesson_id": f"INTAKE-DEFECT-{sid}-{verified_on}",
                        "kind": "REAL", "date": verified_on,
                        "source": "tester_intake (correction 4, "
                                  "addendum 138)",
                        "strategy_id": sid, "cause": "intake_mismatch",
                        "statement": (f"[REAL] {sid}: tester intake "
                                      f"HALTED — {why}")[:400],
                    }, ensure_ascii=False) + "\n")
            except OSError:
                pass  # the halt itself must not be swallowed by logging
        raise IntakeHalted(f"{sid}: {why}")

    if not bool(feed_row.get("final_pass")):
        _halt("the feed row does not claim final_pass — nothing to admit")

    status = scorecard_status(book_path, sid)
    if status is None:
        _halt("no scorecard row exists. The feed is cache, never truth: "
              "the authority has no record of this strategy, so it does "
              "not enter. Regenerate the scorecard from the records and "
              "re-verify — never reconcile by trusting the feed.")
    if str(status).startswith("parked"):
        # A DECIDED park is not a defect (2026-09-07, watcher finding
        # WATCH.funnel_intake): the scorecard's park carries its own
        # recorded reason (e.g. "duplicate re-ask ... addendum 141") and
        # re-reporting a settled decision every cycle both spams the
        # lessons ledger and masks any genuinely new candidate's halt.
        # The authority still wins — nothing admits — but the caller may
        # record the park ONCE and stop re-asking. No lesson row: a
        # settled decision is not a defect to file.
        raise IntakeParked(
            f"{sid}: scorecard status is 'parked' — a settled decision "
            "with its reason on the scorecard row; recorded once, not "
            "re-reported. The park lifts only when the scorecard says "
            "passed.")
    if not str(status).startswith("passed"):
        _halt(f"scorecard status is {status!r}, not passed. The feed and "
              "the authority disagree; the authority wins; intake halts "
              "and the defect is reported.")

    spec_hash = spec_hash_from_pool(pool_path, sid)
    return VerifiedStrategy(
        strategy_id=sid, family=str(feed_row.get("family") or ""),
        instrument=str(feed_row.get("instrument") or ""),
        spec_hash=spec_hash, scorecard_status=str(status),
        verified_on=verified_on,
        source_batch=str(feed_row.get("batch_id") or ""),
        interval=str(feed_row.get("interval") or "1d"),
        instruments=tuple(feed_row.get("instruments") or ()))


def admit(registry_path, strategy: VerifiedStrategy) -> bool:
    """Append the admitted strategy to the tester registry, idempotent by
    id — the first admission stands, exactly like the screening register."""
    p = pathlib.Path(registry_path)
    existing = set()
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                existing.add(json.loads(line)["strategy_id"])
    if strategy.strategy_id in existing:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(strategy), ensure_ascii=False) + "\n")
    return True
