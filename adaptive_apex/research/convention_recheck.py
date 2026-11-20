"""The one counted re-check a LEGACY pass owes at its first tradable price,
and the wait it hands T2 when that re-check fails.

F03 / CL-814, R-CL814-1, RULED (A) by Hussain, verbatim "A" (ledger note
fbdf37fe under addendum 1348, 2026-11-19), on `research/R-CL814-first-tradable.md`:
the live legacy single-rule passes are re-checked ONCE, HOLD-ONLY, through
the loop's own judge, at the worst executable convention fixed in code;
the re-check is counted in the KC4 pool as the row's second look; a pass
whose re-check fails WAITS at T2 with WAITS ON FINER DATA; the re-check is
re-owed only when the series it stood on moves. The 35 buy-and-hold passes
are left as they are (R-CL476-1's "new judgements only" stands for them).

THE GAP, NAMED (R3). Addendum 665 rules that *"a strategy that passes at the
decision price but fails at the first price we could really have traded is
never passed on bars and never refused for it. It WAITS on finer data"*.
R-CL476-1 (addendum 1019) moved the judge to the venue-executable fill for
NEW judgements only, so every pass judged before it stood on the decision
close, and nothing re-read one at a fill it could really have traded: the
T2 gate's lookups (f), (g) and (h) read the pass row's fill block, which a
legacy row does not carry, and so returned None for all of them.

WHAT THIS DOES THAT NO CHECK REQUIRES
====================================
* **The worst executable convention is chosen in code, before the look,
  from the conventions the series can price** (`worst_convention`): the
  next close always, the venue plan's own convention where it priced bars.
  Where the venue's MEASURED delay prices the real fill (the close plus the
  latency, on finer bars), that fill IS the first tradable price and no
  proxy is consulted: this is seam 7 of the build plan, the way out of a
  wait, reusing the delay route that already exists.
* **A missing reading is never a pass.** A legacy pass that is due and not
  re-checked waits; a re-check that could not run waits, naming why.
* **Re-owed only on a moved series or a newly measured delay** (`due`):
  never on a calendar, and never twice on the same bytes.

Pure: no file is read here; the runner (`scripts/run_convention_recheck.py`)
and the T2 runner (`scripts/t2_live_run.py`) hand in the rows. No clock.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import fill_convention as fc

#: ~~"convention-recheck-1"~~: version 2 is R-CL814-2 (A), the attributable pair.
VERSION = "convention-recheck-2"
RULING = ("R-CL814-1 (ledger note fbdf37fe, under addendum 1348); R-CL814-2 (A) "
          "(ledger note d374390f, under addendum 1421)")
#: The re-check store, append-only, written by `scripts/run_convention_recheck.py`.
STORE = ("data", "tester", "convention_recheck.jsonl")
KIND = "CONVENTION_RECHECK"
#: The suffix of the re-check's counted spawn in the KC4 pool: the look at the fill.
SUFFIX = "-CR"
#: R-CL814-2 (A): the second counted look, at the decision close, same day and judge.
SUFFIX_CLOSE = "-CC"
#: KC4 counts as a door of every legacy judgement (each legacy row carries it).
KC4 = "kc4"
PASSED = "PASSED"

HOLDS = "HOLDS"          # no door of its legacy judgement flips at the first tradable price
WAITS = "WAITS"          # one does: addendum 665's wait, attributed to the fill
REFUSED = "REFUSED"      # it could not run; recorded, and the pass waits

#: The conventions that are a price the estate could really have traded.
#: The same close is NOT one (the decision's own price, R-CL476-1).
EXECUTABLE = (fc.NEXT_CLOSE, fc.NEXT_OPEN, fc.CLOSE_PLUS_LATENCY,
              fc.CLOSE_PLUS_BOUND, fc.VENUE_EXECUTABLE)
#: Ties in the worst Sharpe resolve in this fixed order (the first wins).
TIE_ORDER = (fc.NEXT_CLOSE, fc.NEXT_OPEN, fc.CLOSE_PLUS_LATENCY,
             fc.CLOSE_PLUS_BOUND, fc.VENUE_EXECUTABLE)

#: Why a re-check is owed.
NEVER = "NEVER_RECHECKED"
MOVED = "SERIES_MOVED"
DELAY_MEASURED = "DELAY_NOW_MEASURED"


def is_single_rule(row: Mapping) -> bool:
    """A single-rule pass: a family that is not buy-and-hold."""
    fam = str((row or {}).get("family") or "")
    return bool(fam) and fam != "buy_and_hold"


def is_legacy(row: Mapping) -> bool:
    """A pass whose verdict does NOT stand on a recorded executable fill:
    no `fill_convention` block naming one (`fill_convention.judged_convention_of`
    reads `basis` "recorded" only where the row says what it was judged at)."""
    got = fc.judged_convention_of(row or {})
    return not (got.get("basis") == "recorded" and got.get("convention") in EXECUTABLE)


def in_scope(row: Mapping) -> bool:
    """The ruling's scope: a legacy single-rule pass (buy-and-hold is O1's)."""
    return is_single_rule(row) and is_legacy(row)


def first_rows(rows: Iterable[Mapping]) -> Dict[str, Mapping]:
    """strategy_id -> its FIRST row on a ledger (the verdict of record, 642)."""
    out: Dict[str, Mapping] = {}
    for r in rows:
        sid = str((r or {}).get("strategy_id") or "")
        if sid and sid not in out:
            out[sid] = r
    return out


def newest(rechecks: Iterable[Mapping], strategy_id: str) -> Optional[Mapping]:
    """The newest re-check row for a strategy, in store order."""
    got = None
    for r in rechecks:
        if str((r or {}).get("strategy_id")) == str(strategy_id):
            got = r
    return got


def due(passes: Iterable[Mapping], live_ids: Iterable[str],
        rechecks: Sequence[Mapping], *,
        moved: Callable[[Mapping], bool],
        delay_measured: Callable[[str], bool]) -> List[dict]:
    """Every live legacy single-rule pass owed a re-check NOW, with why.

    * never re-checked -> NEVER;
    * its newest re-check stood on bytes the cache no longer holds
      (`moved(recheck_row)`: the runner asks `series/fingerprint.verdict_for_row`)
      -> MOVED;
    * its newest re-check priced proxies only and the venue's delay is now
      MEASURED (`delay_measured(venue)`), so the real fill can be priced
      -> DELAY_MEASURED.
    A re-check on the same bytes with nothing new is never owed again."""
    live = {str(s) for s in live_ids}
    out = []
    for sid, row in first_rows(passes).items():
        if sid not in live or not in_scope(row):
            continue
        last = newest(rechecks, sid)
        venue = fc.venue_of_symbol(str(row.get("instrument") or "")) or "?"
        if last is None:
            why = NEVER
        elif moved(last):
            why = MOVED
        elif (last.get("outcome") != HOLDS and not last.get("real_fill_priced")
              and delay_measured(venue)):
            # the way OUT of a wait only: a pass that held at the worst proxy
            # is not re-tested because a finer price became available
            why = DELAY_MEASURED
        else:
            continue
        out.append({"strategy_id": sid, "instrument": row.get("instrument"),
                    "family": row.get("family"),
                    "interval": row.get("interval") or "1d",
                    "venue": venue, "why": why,
                    "after": (last or {}).get("run_on")})
    return out


def worst_convention(readings: Mapping[str, Optional[float]]
                     ) -> Tuple[Optional[str], str]:
    """The executable convention with the LOWEST holdout Sharpe among those
    the series could price, and why. `readings` maps a convention to its
    holdout bar Sharpe, None where it could not be priced. A non-executable
    convention (the same close) is never chosen. None where nothing priced."""
    priced = [(k, float(v)) for k, v in readings.items()
              if k in EXECUTABLE and v is not None and math.isfinite(float(v))]
    if not priced:
        return None, "no executable convention could be priced on this series"
    lo = min(v for _, v in priced)
    tied = [k for k, v in priced if v == lo]
    pick = next(k for k in TIE_ORDER if k in tied)
    seen = ", ".join(f"{k} {v:+.4f}" for k, v in sorted(priced))
    return pick, (f"the worst executable convention by holdout bar Sharpe "
                  f"({seen}); ties resolve {'>'.join(TIE_ORDER[:2])}")


def outcome(computed_pass: bool) -> str:
    """~~Hold-only: a computed pass HOLDS the pass; a computed fail WAITS.~~
    Kept for the single-look record of version 1; R-CL814-2 (A) decides by
    `pair_outcome` over `attribute`, never by one look's verdict."""
    return HOLDS if computed_pass else WAITS


def legacy_doors(row: Mapping) -> List[str]:
    """The doors the pass was JUDGED on: its legacy row's own `g1_doors`, plus
    KC4 (R-CL814-2 step 3). A door added to the judge since cannot hold it."""
    doors = row.get("g1_doors") if isinstance(row, Mapping) else None
    named = sorted(str(k) for k in doors) if isinstance(doors, Mapping) else []
    return [d for d in named if d != KC4] + [KC4]


def door_states(judged: Mapping) -> Dict[str, str]:
    """{door: state} as a judged row records them, KC4 read from `kc4_pass`."""
    out = {}
    doors = (judged or {}).get("g1_doors")
    if isinstance(doors, Mapping):
        out = {str(k): str(v) for k, v in doors.items()}
    if isinstance(judged, Mapping) and "kc4_pass" in judged:
        out[KC4] = PASSED if judged.get("kc4_pass") else "FAILED"
    return out


def attribute(legacy_row: Mapping, close_judged: Mapping, fill_judged: Mapping
              ) -> Tuple[List[str], List[str]]:
    """(attributed, absent). R-CL814-2 RULED (A) (ledger note d374390f): a door
    of the pass's OWN legacy judgement that PASSES at the decision close and
    does not pass at the fill, both read by the same judge on the same day, is
    the fill's case (addendum 665). A door that fails at both prices is the
    judge's drift, left to the existing gates. A legacy door today's judge no
    longer runs is ABSENT, named, never read as passing."""
    c, f = door_states(close_judged), door_states(fill_judged)
    attributed, absent = [], []
    for d in legacy_doors(legacy_row):
        if d not in c or d not in f:
            absent.append(d)
        elif c[d] == PASSED and f[d] != PASSED:
            attributed.append(d)
    return attributed, absent


def pair_outcome(attributed: Sequence[str]) -> str:
    """WAITS when any legacy door is attributed to the fill, else HOLDS."""
    return WAITS if attributed else HOLDS


def wait_reason(row: Optional[Mapping], rechecks: Sequence[Mapping], *,
                owed: Optional[Mapping] = None) -> Optional[str]:
    """The T2 gate's condition (i) for one strategy's creation pass row: the
    reason it WAITS ON FINER DATA, or None.

    None for a row out of scope (buy-and-hold, or a verdict already judged at
    a recorded executable fill), and for one whose newest re-check HOLDS and
    is not owed again. `owed` is that strategy's entry in `due(...)`, if any:
    a re-check owed and not yet run is a missing reading, never a pass."""
    if row is None or not in_scope(row):
        return None
    sid = str(row.get("strategy_id") or "?")
    last = newest(rechecks, sid)
    if owed is not None or last is None:
        why = (owed or {}).get("why") or NEVER
        return (f"WAITS ON FINER DATA (addendum 665, {RULING}): {sid} is a legacy "
                f"pass judged at the decision close and its re-check at the first "
                f"tradable price is owed ({why}); a missing reading is never a pass")
    if last.get("outcome") == HOLDS:
        return None
    if last.get("outcome") == WAITS:
        doors = last.get("attributed_doors")
        what = (f"its legacy door(s) {', '.join(doors)} pass at the decision close "
                f"and fail at {last.get('convention')}" if doors else
                f"computed a FAIL at {last.get('convention')}")
        return (f"WAITS ON FINER DATA (addendum 665, {RULING}): {sid}'s re-check "
                f"of {last.get('run_on')}: {what}; it lifts when finer data or a "
                f"measured delay prices the real fill, or the series moves")
    return (f"WAITS ON FINER DATA (addendum 665, {RULING}): {sid}'s re-check "
            f"could not run ({last.get('refusal')}: {str(last.get('why'))[:160]})")


# ── the readers (the only file access in this module) ───────────────────────

def _jsonl(path) -> List[dict]:
    """A row store through the estate's one crash-tolerant reader (CL-544)."""
    from pathlib import Path
    from adaptive_apex.governance import jsonl_rows
    p = Path(path)
    return jsonl_rows.rows(p) if p.exists() else []


def rechecks_at(root) -> List[dict]:
    from pathlib import Path
    return _jsonl(Path(root).joinpath(*STORE))


def series_moved(recheck: Mapping, cache_dir) -> bool:
    """Did the cache file the re-check's judged row stood on move since?
    `series/fingerprint.verdict_for_row` on that row: SAME and EXTENDED leave
    the history the judge read unchanged; RESTATED or DIFFERS is a move, and
    so is an absent file (the bytes it stood on are gone). A re-check that
    recorded no source digest (UNRECORDED: a REFUSED row) is never 'moved':
    it is owed again by the runner's own retry rule, not by this."""
    from pathlib import Path
    from adaptive_apex.series.fingerprint import verdict_for_row
    judged = recheck.get("judged") or {}
    src = ((judged.get("data") or {}).get("source") or {})
    name = src.get("file")
    if not src.get("digest") or not name:
        return False
    p = Path(cache_dir) / str(name)
    try:
        from adaptive_apex.runtime.durable_replace import read_shared_text
        text = read_shared_text(p) if p.exists() else None
    except OSError:
        text = None
    v = verdict_for_row(judged, text).get("verdict")
    return v not in ("SAME", "EXTENDED")


def delay_record_at(root, as_of: Optional[str] = None) -> Optional[dict]:
    """F235 / CL-869: the execution-delay record DERIVED from the order
    journal under `root` at this read (`execution_delay.reading`), as of
    `as_of` or, with none, the journal's newest stamp; never the hand-run
    snapshot. None only where the journal cannot be read at all."""
    from pathlib import Path
    from adaptive_apex.runtime import execution_delay as _ed
    try:
        return _ed.reading(Path(root) / "data" / "live", as_of=as_of)
    except (OSError, ValueError):
        return None


def owed_at(root, *, passes: Optional[Sequence[Mapping]] = None,
            live_ids: Optional[Iterable[str]] = None,
            rechecks: Optional[Sequence[Mapping]] = None,
            as_of: Optional[str] = None) -> List[dict]:
    """`due(...)` over the stores under `root`: the creation passes ledger,
    the forward registry's LIVE rows (void split off), this store, the cache
    and the execution-delay record. Every keyword lets a caller that already
    read a store hand it in."""
    from pathlib import Path
    root = Path(root)
    if passes is None:
        passes = _jsonl(root / "data" / "loop_state" / "bg_passes.jsonl")
    if live_ids is None:
        from adaptive_apex.testing.forward_registry import read as _read
        live_ids = [str(r.get("strategy_id")) for r in _read(str(root)).live]
    if rechecks is None:
        rechecks = rechecks_at(root)
    rec = delay_record_at(root, as_of=as_of)
    cache = root / "data" / "cache"
    return due(passes, live_ids, rechecks,
               moved=lambda r: series_moved(r, cache),
               delay_measured=lambda v: fc.measured_latency_s(rec, v)[0] is not None)
