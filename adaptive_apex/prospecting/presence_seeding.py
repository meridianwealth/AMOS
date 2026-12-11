"""Stage-6 presence seeding — tiers 1 and 2, zero new trials, per the
pre-registration at data/prospecting/presence_preregistration.md.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Stage 5 built the presence-record
types; nothing fills them. The estate holds thousands of already-paid-for
screen-station answers (the daemon's cells) and eight documented published
effects, and the family x bucket odds start from nothing while that
evidence sits unread. What the system does in its absence: tier-3 fresh
screens would eventually re-ask, AT ONE KC4 TRIAL PER ATTEMPT, questions
whose answers are already on disk for free.

EVERY CRITERION HERE IS THE PRE-REGISTRATION'S, NOT THIS MODULE'S
==================================================================
Attempt/hit/exclusion rules, aggregation level, the class-marker convention
and the tier-1a posture are quoted from the dated pre-registration file;
this module implements them and cites it on every record
(`statistic_basis`). Changing a criterion is a phase re-ruling there, not
an edit here.

P-R35 rides structurally: the recut reads outcome LABELS only — no
result_summary, no measurement field, no performance quantity ever enters
a record, and the PresenceRecord constructor would refuse one if it did.

DETERMINISM: no clock; `recut_on` is supplied; the snapshot hash is
computed from the bytes actually read.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable, Mapping, Optional, Tuple

from adaptive_apex.prospecting.cold_start import EFFECT_CLASS_MAP
from adaptive_apex.prospecting.presence import (
    UNRECORDED, PresenceAttempt, PresenceRecord, attempt_span)
from adaptive_apex.research.known_knowns import by_name

PREREG = "data/prospecting/presence_preregistration.md (2026-09-02)"

#: Outcome prefixes, verbatim from the pre-registration.
_MISS = ("screen: absent",)
_HIT_PREFIXES = ("judged:", "pilot:")
#: "holdout discipline:" since the FOURTH dated section of 2026-10-29, a phase
#: re-ruling (Hussain, option C, ledger addendum 1000, CL-459): the holdout
#: judge's refusal to look again is not a look, so it asks no presence question.
#: "cost abstain (R6 NOT SURE)" since 2026-11-18 (F10 / CL-839, session A8):
#: the cost park (G09, addendum 497) sits beside the toll gate, BEFORE the
#: screen, so the presence question was never asked, exactly as for
#: "toll gate:". It predates no row: 0 parks existed on the live store, and
#: without it the first park would raise here on every later fabric pass.
_EXCLUDED_PREFIXES = ("toll gate:", "infeasible window", "no data",
                      "gate:", "seeded:", "holdout discipline:",
                      "cost abstain (R6 NOT SURE)")
#: F10 / CL-1155 (2026-12-10, session A13; PROVISIONAL R-CL1155-1, the FIFTH
#: dated section of the pre-registration, research/R-CL1155-presence-
#: vocabulary.md): every CELL outcome the creation loop's one writer
#: (`mark()` in scripts/loop_background.py) can write that the four sections
#: before did not name. Each is written where the presence question was never
#: asked, and EXCLUSION is the side that can never manufacture presence:
#:   * F198's ex-ante refusal (CL-37/38, 84ef5d7c): no completed round trip in
#:     the development span. Before F198 such a cell stopped at the toll gate
#:     or the infeasible window (F198's own measurement), both excluded; this
#:     is the third occurrence of CL-459 / CL-839 and stopped the presence
#:     refresh from 2026-12-08 16:45 (measured, the research note section 1).
#:   * "hunt-config:" (the trips-a-year cap, before the toll gate),
#:     "screen refused" (the screen's own refusal, with or without "before the
#:     look": no look was taken), "frozen: judge skipped" (the health freeze
#:     board skipped the judge; the cell is judged once the freeze clears, and
#:     counted then). Latent: written by the code, 0 such rows on the store.
_EXCLUDED_UNASKED = ("no completed round trip in the development span",
                     "hunt-config:", "screen refused",
                     "frozen: judge skipped")
#: The cell keys `mark()` is called with. A row whose key carries no "|" is an
#: instrument-level mark (`refusal_key`'s "sym@iv@vendor") and is skipped
#: below, so only `cell` rows must classify (`writer_outcome_prefixes`).
CELL_KEY_NAMES = ("cell",)
INSTRUMENT_KEY_NAMES = ("iv_key",)
#: F183 / CL-718 (ruled d, ledger note 13089836): of the hits, the JUDGED
#: PASSES the shadow challenge's comparator d counts. The same outcome rows,
#: the same scan; attempts and hits are unchanged. A gate outcome, never a
#: performance quantity (P-R35; P-R40's pass unit).
_PASS_PREFIX = "judged: PASSED"


class SeedingMisuse(Exception):
    pass


def classify(outcome: str):
    """"miss", "hit", "excluded", or None for a kind no dated section of the
    pre-registration names. The recut refuses None; the contract test
    (`tests/test_cl1155_presence_vocabulary.py`) refuses a writer whose cell
    outcome classifies None, so a new kind fails the build that adds it
    instead of the fabric's next pass (CL-1155: the third such outage)."""
    if outcome in _MISS:
        return "miss"
    if outcome.startswith(_HIT_PREFIXES):
        return "hit"
    if outcome.startswith(_EXCLUDED_PREFIXES + _EXCLUDED_UNASKED):
        return "excluded"
    return None


def _literal_prefix(node):
    """The literal text an outcome expression starts with, or None when it
    starts with a value only the run knows. Reads a str constant, an
    f-string's leading constants, a slice of either (`f"..."[:300]`) and the
    left side of a `+`."""
    import ast
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        out = ""
        for part in node.values:
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                out += part.value
            else:
                break
        return out or None
    if isinstance(node, ast.Subscript):
        return _literal_prefix(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _literal_prefix(node.left)
    return None


def writer_outcome_prefixes(source_text: str):
    """Every `mark(key, outcome, ...)` call in the writer's source, as
    (line, key expression, literal prefix or None). Static: no import of the
    loop, no store read."""
    import ast
    out = []
    for n in ast.walk(ast.parse(source_text)):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id == "mark" and len(n.args) >= 2):
            out.append((n.lineno, ast.unparse(n.args[0]),
                        _literal_prefix(n.args[1])))
    return sorted(out)


def recut_from_bg_progress(path, *, recut_on: str,
                           pool_path=None) -> Tuple[PresenceRecord, ...]:
    """Tier 1: the daemon's screen-station outcomes, aggregated per
    (family, instrument). Zero new trials — every source row was counted
    when it happened.

    F333 / CL-1414: `pool_path` (the KC4 pool) is read to find the screen
    trial of an attempt whose row does not name it (`join_screen_trial`).
    Without it, only row-carried ids are recorded."""
    screens = screen_trials_by_key(pool_path) if pool_path else None
    p = Path(path)
    raw = p.read_bytes()
    snapshot = "sha256:" + hashlib.sha256(raw).hexdigest()[:16]

    counts: dict = {}
    from adaptive_apex.governance import jsonl_rows as _jr
    for row in _jr.rows_from_text(raw, str(p)):
        cell = row.get("cell", "")
        outcome = row.get("outcome", "")
        parts = cell.split("|")
        if len(parts) < 2:
            continue
        instrument, family = parts[0], parts[1]
        from adaptive_apex.research.cost_relook import is_relook_row
        if is_relook_row(row):
            continue  # F10 / CL-802 (pin 8): a relook re-asks the SAME window
        kind = classify(outcome)
        if kind == "miss":
            hit = False
        elif kind == "hit":
            hit = True
        elif kind == "excluded":
            continue  # the presence question was never asked
        else:
            raise SeedingMisuse(
                f"unrecognised outcome {outcome!r} — the pre-registration "
                "enumerates the vocabulary; a new outcome kind is a "
                "re-registration, never a silent guess")
        attempts, hits, passes, rows_of = counts.get(
            (family, instrument), (0, 0, 0, ()))
        counts[(family, instrument)] = (
            attempts + 1, hits + (1 if hit else 0),
            passes + (1 if outcome.startswith(_PASS_PREFIX) else 0),
            rows_of + (attempt_of(row, screens),))

    records = []
    for (family, instrument), (attempts, hits, passes, rows_of) in sorted(
            counts.items()):
        first, last = attempt_span(rows_of)
        records.append(PresenceRecord(
            family=family, instrument=instrument,
            present=hits > 0, n_hits=hits, n_attempts=attempts,
            n_passes=passes,
            # F333 / CL-1414: ~~first_attempt_on=recut_on,
            # last_attempt_on=recut_on~~ and ~~one "kc4-pool:cells ...
            # (already counted at occurrence)" citation per cell~~: the dates
            # and trial ids are the attempts' own, and the recut's date is
            # `recorded_on`.
            first_attempt_on=first, last_attempt_on=last,
            data_snapshot_hash=snapshot, tier="recut",
            trial_ids=tuple(a.trial_id for a in rows_of if a.trial_id),
            attempts=rows_of, recorded_on=recut_on,
            statistic_basis=(f"screen-station recut per {PREREG}: attempt = "
                             "screen/judged/pilot outcome; hit = not "
                             "'screen: absent'; cost and data refusals "
                             "excluded from the denominator"),
            note=("dates and trial ids are each attempt's own; an attempt "
                  "written before the loop stamped them (F09 / CL-69, "
                  f"2026-10-13) reads {UNRECORDED}; intervals aggregated per "
                  "the pre-registration")))
    return tuple(records)


#: F333 / CL-1414: how an attempt's screen trial id was found. "row": the
#: loop wrote it on the attempt's own row (since CL-1414). "joined": read
#: from the KC4 pool's REGISTERED screen row whose instrument, bar size,
#: rule and date are the cell key's own, and ONLY when exactly one such row
#: exists. The pool row was written when the screen ran; the join finds it,
#: it does not write it (MHRA GXP 2018 section 5.1: a record is never
#: recreated). Anything else stays unidentified.
TRIAL_ID_BASES = ("row", "joined")

_CELL_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?$")


def screen_trials_by_key(pool_path) -> Mapping[Tuple[str, str], Tuple[str, ...]]:
    """(instrument and bar size, upper-cased; the pool's date) -> the screen
    trial ids REGISTERED for it, from the KC4 pool. Read only. A missing pool
    reads empty and an unparsable line is skipped (named on stderr): a join
    it cannot make leaves an attempt unidentified, never stops the refresh
    (CL-1155 is the third presence outage a strict read would repeat)."""
    from adaptive_apex.governance import jsonl_rows as _jr
    out: dict = {}
    for r in _jr.rows(Path(pool_path), strict=False):
        tid = str(r.get("trial_id") or "")
        if r.get("event") != "REGISTERED" or not tid.startswith("SCREEN-"):
            continue
        key = (str(r.get("instrument_bar_size") or "").upper(),
               str(r.get("date") or ""))
        out[key] = out.get(key, ()) + (tid,)
    return out


def join_screen_trial(cell: str, screens) -> Optional[str]:
    """The ONE registered screen trial whose id is the cell's own: same
    instrument and bar size, same date, and the cell's effect as the rule
    segment (`edge_screen.screen_trial_id` spells it
    SCREEN-<SYM BAR>-<SHAPE>-<RULE>-<DATE>-<NN>). None when the key carries
    no date (a non-continuous cell) or when zero or several rows fit."""
    from adaptive_apex.research.cell_prediction import parse_cell_key
    parsed = parse_cell_key(cell)
    if parsed is None:
        return None
    sym, effect, iv, _ = parsed
    # parse_cell_key reads a 10-character date only; a 15m cell carries
    # "YYYY-MM-DD HH:MM", read here (no caller of its date exists today).
    date = next((p for p in cell.split("|")[2:] if _CELL_DATE.match(p)), None)
    if date is None:
        return None
    mid = f"-{effect}-{date}-".upper()
    fits = [t for t in screens.get((f"{sym} {iv}".upper(), date), ())
            if mid in t]
    return fits[0] if len(fits) == 1 else None


def attempt_of(row, screens=None) -> PresenceAttempt:
    """F333 / CL-1414: one source row as the attempt it records. The trial
    id is the SCREEN's KC4 trial, the trial that asked the presence
    question: the row's own `trial_id` (written by the loop since CL-1414),
    else the unique pool join (`join_screen_trial`), else none. A judged
    row's `strategy_id` (written since F09 / CL-69) is its STRATEGY's trial,
    a later and different one, and rides beside it."""
    seq = row.get("seq")
    tid, basis = row.get("trial_id") or None, None
    if tid:
        basis = "row"
    elif screens:
        tid = join_screen_trial(str(row.get("cell") or ""), screens)
        basis = "joined" if tid else None
    return PresenceAttempt(
        at=row.get("t") or None, trial_id=tid, trial_id_basis=basis,
        data_as_of=row.get("data_as_of") or None,
        run_id=row.get("run_id") or None,
        seq=seq if isinstance(seq, int) else None,
        strategy_id=row.get("strategy_id") or None)


def documented_from_inventory(*, recorded_on: str) -> Tuple[PresenceRecord, ...]:
    """Tier 2: one documented record per (effect, asset class) from the
    known-knowns inventory, class-marker instruments, citations carried."""
    records = []
    for effect_name, classes in sorted(EFFECT_CLASS_MAP.items()):
        effect = by_name(effect_name)
        for asset_class in classes:
            records.append(PresenceRecord(
                family=effect_name, instrument=f"class:{asset_class}",
                present=True, n_hits=1, n_attempts=1,
                first_attempt_on=recorded_on, last_attempt_on=recorded_on,
                data_snapshot_hash="published:known_knowns_inventory",
                tier="documented",
                source_citation=effect.citation,
                statistic_basis=(f"documented presence per {PREREG}; "
                                 "class-level marker instrument by the "
                                 "pre-registered convention"),
                note=(f"grade {effect.grade}"
                      + ("; B shapes, never decides"
                         if effect.grade == "B" else ""))))
    return tuple(records)


def legacy_field_inventory(backtests_dir) -> Mapping[str, int]:
    """Tier-1a posture check: inventory the measurement field names in the
    legacy post-test rows WITHOUT reading their values. If only performance
    quantities exist, the pre-registration rules the tier unrecuttable and
    the finding is this inventory."""
    from adaptive_apex.governance import jsonl_rows as _jr
    fields: dict = {}
    for path in sorted(Path(backtests_dir).glob("*/post_test.jsonl")):
        for row in _jr.rows(path):
            for key in (row.get("measured") or {}):
                fields[key] = fields.get(key, 0) + 1
    return fields
