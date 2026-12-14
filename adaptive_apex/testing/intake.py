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

* **the pass ledger** — the strategy id must exist with a status of
  ``passed``, derived by `ledger_status` from
  ``data/loop_state/bg_passes.jsonl``, the record the creation loop
  writes at the moment it passes a strategy;
* **the spec hash** — the frozen specification is the POOL's spawn
  record (the registration row written at spawn time, which nothing may
  edit). The intake computes a canonical hash over that record's
  identity fields and stores it; the same hash is recomputed at every
  later parity run, so a drifted recipe can never masquerade as the
  registered one.

THE AUTHORITY MOVED FROM THE WORKBOOK TO THE LEDGER (2026-09-18,
Hussain: "let's just make it read from the ledger directly").
The original ruling above — "the scorecard is the single authority; the
feed is cache, never truth" — rested on the scorecard being an
INDEPENDENT record that a drifted feed could be checked against. It is
not one. `scripts/regenerate_scorecard.py` MINTS those ``passed`` cells
by reading ``bg_passes.jsonl`` itself, so the authority was a render of
the very feed it was checking and the check was circular. It also cost
real time: the regenerator is standalone, no loop calls it, and on
2026-09-09 four fx strategies were halted here for two days until a
human ran it. S-BG-7685's entry signal turned flat on the day it was
finally verified, so it has never opened a paper position.

What is NOT lost. The workbook still carried two decisions, and both
move with the authority rather than being dropped:
  * the DUPLICATE RE-ASK PARK (addendum 141) — a second pass on an
    identical (family, instrument) is one strategy, not two. The
    regenerator derived this by scanning the ledger in order; so does
    `ledger_status`, by the same rule, so the same five AMD strategies
    park;
  * a SETTLED PARK already recorded in ``settled_parks.jsonl`` stands,
    so a park the tester has acted on cannot be undone by a re-read.
~~`scorecard_status` is KEPT, no longer on the admission path, and
`reconcile_authorities` exists to compare the two~~ — both RETIRED
2026-10-19 (F97 / CL-334, ledger addendum 810): the workbook is retired from
the tester, so the ledger is the one authority and there is nothing to
compare it with.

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
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

REPO = pathlib.Path(__file__).resolve().parents[2]


class IntakeHalted(Exception):
    """The feed and the authority disagree. The strategy does not enter."""


#: F131 / CL-1130: the day the estate first stepped a bar size other than 1d.
#: Commit 86073a8c (2026-09-01, ledger addendum 162, "The pipeline hunts all
#: timeframes") added `market_data.get_bars` and the hunt's interval list;
#: before it the hunter built every cell as "<symbol> 1d" and no station could
#: fetch another bar size. So a row dated before this day that carries no
#: interval was judged on daily bars, and that is a fact of its date, not a
#: default. A row dated on or after it carries its interval or is refused.
FIRST_NON_DAILY_ON = "2026-09-01"


class UndeclaredInterval(ValueError):
    """A row dated on or after FIRST_NON_DAILY_ON carries no interval, so the
    bar size its evidence was judged on cannot be known (CL-1130)."""


def spawn_bar_sizes(pool_path) -> dict:
    """{trial_id: bar size} from the pool's spawn records, read once (CL-1130).

    The spawn record's `instrument_bar_size` ("AMD.US 1d") is the frozen
    specification's own statement of the bar size; only a last token that is
    an interval the estate serves counts. An absent or unreadable pool gives
    {} and the caller falls back to the date rule."""
    from adaptive_apex.data_vendors.market_data import INTERVALS
    try:
        from adaptive_apex.research.trial_registry import read
        rows = read(pool_path)
    except (OSError, ValueError):
        return {}
    out: dict = {}
    for t in rows:
        tok = str(t.instrument_bar_size or "").rsplit(" ", 1)[-1]
        if tok in INTERVALS and t.trial_id not in out:
            out[t.trial_id] = tok
    return out


def declared_interval(row: dict, *, dated_by: str, spawn_bar=None) -> tuple:
    """The bar size `row` was judged on, and the basis for it (CL-1130).

    Returns `(interval, basis)`, read in this order:
      1. the row's own `interval` ("declared"); where the spawn record states
         another size, the two owners contradict and the row is refused (R4 (a));
      2. the spawn record's bar size, `spawn_bar` ("spawn record");
      3. "1d", ONLY when the row's `dated_by` date is before FIRST_NON_DAILY_ON,
         with a basis saying so.
    Otherwise `UndeclaredInterval` is raised. Every station that steps a
    registry or feed row reads its bar size here, so a missing declaration
    stops at the station instead of being stepped as daily with nothing said
    (the `interval or "1d"` this replaces)."""
    iv = row.get("interval")
    sid = row.get("strategy_id") or "?"
    if iv:
        if spawn_bar and str(iv) != str(spawn_bar):
            raise UndeclaredInterval(
                f"{sid} declares interval {iv} but its spawn record states {spawn_bar}; "
                "two owners of one bar size disagree, so it is not stepped (CL-1130)")
        return str(iv), "declared"
    if spawn_bar:
        return str(spawn_bar), f"undeclared on the row; the spawn record states {spawn_bar}"
    on = str(row.get(dated_by) or "")[:10]
    if len(on) == 10 and on < FIRST_NON_DAILY_ON:
        return "1d", (f"undeclared; {dated_by} {on} is before {FIRST_NON_DAILY_ON}, "
                      "when the estate first stepped a bar size other than 1d "
                      "(addendum 162), so 1d is the size it was judged on")
    raise UndeclaredInterval(
        f"{sid} carries no interval, its spawn record states none, and its {dated_by} "
        f"({on or 'absent'}) is not before {FIRST_NON_DAILY_ON}, so the bar size it was "
        "judged on is unknown; it is not stepped on a guessed size (CL-1130)")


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
    #: *(CL-1130, 2026-12-14: true only of rows dated before 2026-09-01;
    #: `verify` and `reentry.verify_reentry` now pass the interval resolved by
    #: `declared_interval`, which refuses an undeclared later row. This default
    #: remains for direct constructions in tests.)*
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
    #: F102 (fault CL-348, 2026-10-22): the object creation JUDGED, where it
    #: is the family's averaged rule — the judged row's `judged_object` block
    #: (`spec_ensemble.Station.record`: members, bets, weighting). The forward
    #: stage trades THAT object (`averaged_position.forward_params`). None for
    #: a point strategy, and then the key is not written at all (`admit`), so
    #: every point row is the row it always was.
    judged_object: Optional[dict] = None
    #: CL-663 (R-CL486-1 as RULED, note under ledger addendum 1146): a POINT
    #: pass's judged params, read from the ledger row's own `judged_object`
    #: (`{"kind": "candidate", "params": ...}`, written since F12) and stored
    #: on the registry row, after intake showed the forward's derivation
    #: agrees with them; the forward reads them back
    #: (`averaged_position.forward_params`). None for a station (its record is
    #: `judged_object`) and for a pass row that predates F12, and then neither
    #: key is written, so such a row is the row it always was.
    judged_params: Optional[dict] = None
    #: the pass row's `run_on`: the convention version the derivation reads.
    judged_on: Optional[str] = None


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


#: ~~def scorecard_status(...)~~ — RETIRED 2026-10-19 (F97 / CL-334, ledger addendum 810): the
#: scorecard workbook is retired from the tester and nothing reads it. Admission
#: authority had already moved to the passes ledger on 2026-09-18 (this module's
#: docstring); `ledger_status` is the one status. Its code is in git history.


def _pass_rows(passes_path) -> list:
    """Every row of the creation loop's pass ledger, in file order."""
    p = pathlib.Path(passes_path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _spec_key(row: dict):
    """What makes two passes the SAME strategy (addendum 141): the recipe
    and the thing it trades. Matches the regenerator's own key so the
    derived status cannot disagree with the book it replaces."""
    return (row.get("family"), row.get("universe") or row.get("instrument"))


def settled_parks(parks_path) -> set:
    """Ids the tester has already acted on as parked."""
    p = pathlib.Path(parks_path) if parks_path else None
    if p is None or not p.exists():
        return set()
    out = set()
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.add(str(json.loads(line).get("strategy_id")))
            except json.JSONDecodeError:
                continue
    return out


def ledger_status(passes_path, strategy_id: str) -> Optional[str]:
    """The authority's word, derived from the record rather than a render.

    Returns exactly what `regenerate_scorecard.py` would mint into the
    F26 cell — ``passed`` for the first pass of a spec, ``parked`` for a
    duplicate re-ask of one, ``failed`` for a row that does not claim a
    final pass — or None when the ledger has never heard of this id.

    **`settled_parks.jsonl` is deliberately NOT consulted here**, and a
    first draft of this function that did consult it was wrong: that
    file records that a park was REPORTED once, so that the sweep stops
    re-reporting it. It is not a status. Reading it as one makes a park
    permanent, and a park must LIFT by itself the moment the ledger
    stops deriving it — which is the whole behaviour
    `test_park_lifts_by_itself_when_the_ledger_stops_deriving_it` pins.
    The duplicate rule alone reproduces every park the estate currently
    holds (measured 2026-09-18: the same five AMD strategies), so
    nothing is lost by leaving it out.
    """
    status, _row = ledger_status_and_row(passes_path, strategy_id)
    return status


def ledger_status_and_row(passes_path, strategy_id: str):
    """`ledger_status` and THE ROW that decided it — the first sighting of
    the id, the same row the duplicate rule keys on. I47 (2026-10-05): the
    identity compare must read the row the status came from, or two reads of
    one ledger could disagree about which row is the strategy."""
    seen = set()
    for row in _pass_rows(passes_path):
        key = _spec_key(row)
        duplicate = key in seen
        if not duplicate:
            seen.add(key)
        if str(row.get("strategy_id")) == str(strategy_id):
            if duplicate:
                return "parked", row
            if row.get("final_pass"):
                return "passed", row
            return "failed", row
            # the FIRST sighting of an id is the one that decided its key,
            # exactly as the regenerator reads it; later rows never change it
    return None, None


#: ~~def reconcile_authorities(...)~~ — RETIRED 2026-10-19 (F97 / CL-334, ledger addendum 810): the
#: scorecard workbook is retired from the tester and nothing reads it. Admission
#: authority had already moved to the passes ledger on 2026-09-18 (this module's
#: docstring); `ledger_status` is the one status. Its code is in git history.


def verify(feed_row: dict, *, pool_path, passes_path, verified_on: str,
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
                # F20 (2026-09-28): filed through the shared rule. The halt
                # recurs every cycle while the mismatch stands, and filing it
                # each time is what put 88 copies of one lesson on the ledger.
                from adaptive_apex.testing.lesson_filing import file_lesson
                file_lesson(str(lessons_path), {
                        "lesson_id": f"INTAKE-DEFECT-{sid}-{verified_on}",
                        "kind": "REAL", "date": verified_on,
                        "source": "tester_intake (correction 4, "
                                  "addendum 138)",
                        "strategy_id": sid, "cause": "intake_mismatch",
                        "statement": (f"[REAL] {sid}: tester intake "
                                      f"HALTED — {why}")[:400],
                    }, on=verified_on)
            except OSError:
                pass  # the halt itself must not be swallowed by logging
        raise IntakeHalted(f"{sid}: {why}")

    if not bool(feed_row.get("final_pass")):
        _halt("the feed row does not claim final_pass — nothing to admit")

    status, ledger_row = ledger_status_and_row(passes_path, sid)
    if status is None:
        _halt("no pass row exists in the creation loop's ledger for this "
              "strategy, so there is nothing to admit. The ledger is the "
              "authority (2026-09-18); an id that never passed cannot "
              "enter, and no render of the ledger can change that.")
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
            f"{sid}: status is 'parked' — a settled decision, recorded "
            "once and not re-reported. A duplicate re-ask of an "
            "identical spec on identical data is ONE strategy "
            "(addendum 141). The park lifts only when the ledger stops "
            "deriving it.")
    if not str(status).startswith("passed"):
        _halt(f"ledger-derived status is {status!r}, not passed. The row "
              "does not claim a final pass, so it does not enter and the "
              "defect is reported.")

    # I47 (2026-10-05; research/R-I45-47-stage-contracts.md B5): the
    # docstring above has said since 2026-08-30 that a mismatch is a DEFECT,
    # and until today only status and spec hash were compared — a feed row
    # whose family or instrument drifted from the ledger row entered. The
    # compare reads the SAME row the status came from; case and whitespace
    # are not a mismatch (one loop writes both); a feed row without the field
    # has nothing to compare and says so rather than passing silently.
    def _norm(v):
        return str(v or "").strip().lower()
    for field_name in ("family", "instrument"):
        feed_v, led_v = feed_row.get(field_name), ledger_row.get(field_name)
        if feed_v is None or str(feed_v).strip() == "":
            continue
        if _norm(feed_v) != _norm(led_v):
            _halt(f"the feed row's {field_name} is {feed_v!r} but the ledger row that passed this "
                  f"id says {led_v!r}. The ledger is the authority; a feed row that disagrees with "
                  "it about WHAT the strategy is does not enter, and the defect is reported.")

    # F102 (CL-348): the judged object comes from the LEDGER row, the
    # authority; a feed row that names another object is a mismatch like any
    # other, and halts.
    from adaptive_apex.testing.averaged_position import is_station_object
    led_obj = ledger_row.get("judged_object")
    feed_obj = feed_row.get("judged_object")
    if feed_obj is not None and feed_obj != led_obj:
        _halt("the feed row's judged_object differs from the ledger row that "
              "passed this id. The ledger is the authority; a feed row that "
              "disagrees about WHAT was judged does not enter.")
    # CL-663 (R-CL486-1 as RULED): the params the judge RAN are stored at
    # admission and compared with what the forward would run; a mismatch is
    # refused here, where it is a defect of the admission, rather than frozen
    # by T0 as the strategy's truth on first sight (the ratchet's round 2(b)).
    # A STATION is not checked here: its record is stored already (F102) and
    # `forward_holds.hold_reason` HOLDS one whose members do not re-derive
    # (AVERAGED_HOLD), lifting when they do — a second, harsher refusal here
    # would duplicate that module (the break test's last item).
    # CL-1130: the bar size the pass was judged on, read once from its owner, after
    # the spawn record is known to exist (its absence keeps its own halt, above all).
    spec_hash = spec_hash_from_pool(pool_path, sid)
    try:
        interval, _iv_basis = declared_interval(
            feed_row, dated_by="run_on",
            spawn_bar=spawn_bar_sizes(pool_path).get(sid))
    except UndeclaredInterval as exc:
        _halt(str(exc))
    judged_params, judged_on = None, None
    if isinstance(led_obj, dict) and led_obj.get("kind") == "candidate":
        judged_params = dict(led_obj.get("params") or {})
        judged_on = str(ledger_row.get("run_on") or "")[:10] or None
        from adaptive_apex.testing.averaged_position import derived_params
        cell = {"family": str(feed_row.get("family") or ledger_row.get("family") or ""),
                "instrument": str(feed_row.get("instrument")
                                  or ledger_row.get("instrument") or ""),
                "interval": interval}
        try:
            derived = derived_params(cell, on=judged_on or verified_on)
        except Exception as exc:                        # noqa: BLE001
            _halt(f"the forward cannot re-derive what the judge ran "
                  f"({type(exc).__name__}: {str(exc)[:200]}); a strategy whose "
                  "params the forward cannot reproduce does not enter")
        import json as _json
        if (_json.dumps(derived, sort_keys=True, default=str)
                != _json.dumps(judged_params, sort_keys=True, default=str)):
            _halt(f"the params the judge ran {judged_params} differ from the "
                  f"forward's derivation {derived} for the same cell. A "
                  "strategy admitted on params it was not judged on, or "
                  "judged on params the estate cannot re-derive, does not "
                  "enter (R-CL486-1)")
    return VerifiedStrategy(
        strategy_id=sid, family=str(feed_row.get("family") or ""),
        instrument=str(feed_row.get("instrument") or ""),
        spec_hash=spec_hash, scorecard_status=str(status),
        verified_on=verified_on,
        source_batch=str(feed_row.get("batch_id") or ""),
        interval=interval,
        instruments=tuple(feed_row.get("instruments") or ()),
        judged_object=(dict(led_obj) if is_station_object(led_obj) else None),
        judged_params=judged_params, judged_on=judged_on)


def admit(registry_path, strategy: VerifiedStrategy) -> bool:
    """Append the admitted strategy to the tester registry, idempotent by
    id — the first admission stands, exactly like the screening register."""
    p = pathlib.Path(registry_path)
    existing = set()
    if p.exists():
        from adaptive_apex.governance import jsonl_rows as _jr
        for row in _jr.rows(p):
            existing.add(row["strategy_id"])
    if strategy.strategy_id in existing:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    row = asdict(strategy)
    if row.get("judged_object") is None:
        row.pop("judged_object")      # F102: a point row is unchanged
    for k in ("judged_params", "judged_on"):   # CL-663: written only when known
        if row.get(k) is None:
            row.pop(k, None)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return True
