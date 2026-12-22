"""The boundary comparison that writes (or withholds) the targeting table's
cutover (F336 / CL-1416, G3 of `research/R-CL1416-ob-reader.md`; built
PROVISIONAL, note `research/R-CL1416-g3-comparison.md`).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The 2026-09-01 pre-registration
(`data/prospecting/cutover_preregistration.md`, ruled under Q3, addendum 163;
its reading RULED by Hussain in addendum 1757, B, and addendum 1834, Q2) cuts
the data gate over to the table only when the table's shadow record is at
least the incumbent's on BOTH criteria, *"each computed over the FULL phase,
no partial reads"*, and it names the candidates per tick: *"the table's
candidates are its rows at each tick"*. Nothing recorded either side per
tick. `targeting_table.json` and `data/loop_state/bg_data_gate.json` are each
rewritten whole, so no phase could ever be read by those words, and nothing
ran a comparison or wrote a flip. What the system did in its absence: the
table stayed `shadow` by default, for want of a reader, not by a recorded
verdict, and no phase's miss could be counted.

**WHAT THIS IS.**
  * Two append-only RECORDERS, so a phase can be read by the words:
    `record_membership` (one row per fabric tick: the table's mode, reference
    and members, written by `emission.run_tick` after the table is saved) and
    `record_gate` (one row per data-gate examination in the creation loop:
    the cell key and its `ready` verdict).
  * `read_ready`, criterion (a): of the cells each source put forward that
    the data gate examined, the fraction ruled ready. Every examination is
    the incumbent's (the daemon's hunt walked it); it is the table's when its
    symbol was on the table in force that day. Overlap counts for both.
  * criterion (b) through `cutover_yield.read_yield`, with the table in force
    on each episode's day (`table_by_day`), not today's table.
  * `coverage`: the read is refused unless every fabric tick in the phase has
    a membership row, the table in force is known on the phase's first day,
    and every day the creation loop ran in the phase has gate rows, the
    first of them on or before the phase's first day.
  * `tick`, called every fabric tick by `boundary_learning.run`: reads the
    last CLOSED phase until two consecutive reads agree to the count
    (`settled`), then writes one FINAL row. A FINAL `CUTOVER` writes the flip
    once (`mode="sole_source"`, `cutover_ref` naming the pre-registration and
    the FINAL row's id, as the pre-registration words it); the emitter's
    `carried_mode` carries it from then on, and writing `shadow` back is the
    rollback, never undone by this module. After FINAL, later reads of the
    same phase are recorded as `REFINE` rows only when the counts move, with
    `verdict_would_change` set; they never re-flip (late data is recorded,
    not acted on: Akidau et al. 2015, section 3.2, *"Never rely on any notion
    of completeness."*).

**VERDICTS.** `CUTOVER` (both criteria pass on a covered phase), `HOLD`
(covered, both read, not both pass: the pre-registration's *"shadow continues
one more phase"*), `UNREAD` (coverage refused, or a criterion refused).
PROVISIONAL readings, surfaced and not ruled: an `UNREAD` phase is not a
*miss* for the *"second consecutive miss"* clause, and the settle rule (two
consecutive identical reads) is chosen a priori as the smallest rule that can
see a late arrival. The pre-registration also asks the comparison be logged in
the fabric ledger; that needs an eighth `FabricEvent` kind, which the enum's
own docstring calls a governance act, so it is logged in the
pre-registration's directory only and the ledger half is surfaced.

DETERMINISM: no clock and no randomness; `on` is threaded, every read is a
pure function of the stores named.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.governance.jsonl_rows import read_rows
from adaptive_apex.governance.locked_append import append_line
from adaptive_apex.prospecting.creation_universe_sync import row_symbols
from adaptive_apex.prospecting.phase_calendar import phase_of, phase_started_on

MEMBERSHIP_NAME = "table_membership.jsonl"
RECORD_NAME = "cutover_comparisons.jsonl"
GATE_HISTORY_REL = "data/loop_state/data_gate_history.jsonl"
PREREG_REL = "data/prospecting/cutover_preregistration.md"
FABRIC_PROGRESS_REL = "data/prospecting/loop_progress.jsonl"
CREATION_PROGRESS_REL = "data/loop_state/bg_progress.jsonl"
POOL_REL = "data/trials/kc4_pool.jsonl"

CUTOVER, HOLD, UNREAD = "CUTOVER", "HOLD", "UNREAD"
SETTLE_BASIS = ("S1': settled = two consecutive reads of the closed phase agree to "
                "the count AND the creation loop ran between them; no number "
                "(R-CL1416-3, research/R-CL1416-3-g3-readings.md, gate 8e4c41bd "
                "PASS: P(final != complete) <= 0.001 at our lag and volume)")


class CutoverMisuse(Exception):
    """A recorder handed a row it cannot record."""


# ------------------------------------------------------------------ recorders

def membership_store(table_path) -> Path:
    """Beside the table, so a test's table gets a test store."""
    return Path(table_path).with_name(MEMBERSHIP_NAME)


def record_store(table_path) -> Path:
    return Path(table_path).with_name(RECORD_NAME)


def record_membership(path, *, on: str, mode: str, cutover_ref: Optional[str],
                      rows: Iterable[Tuple[str, Optional[str]]]) -> int:
    """One row for one fabric tick: the table's members, as (instrument,
    venue) and as every creation symbol each can be hunted under (CL-1432's
    exact spelling, never a base). Returns the member count."""
    if not isinstance(on, str) or len(on) < 10:
        raise CutoverMisuse(f"{on!r} is not an ISO date")
    members = sorted({(str(i), v) for i, v in rows}, key=lambda m: (m[0], m[1] or ""))
    symbols = sorted({s for i, v in members for s in row_symbols(i, v)})
    append_line(path, json.dumps(
        {"on": on[:10], "mode": mode, "cutover_ref": cutover_ref,
         "members": [[i, v] for i, v in members], "symbols": symbols},
        sort_keys=True, ensure_ascii=False))
    return len(members)


def record_gate(path, *, on: str, key: str, ready) -> None:
    """One data-gate examination: the cell key (`SYMBOL@bar@...`) and its
    verdict (True ready; False or None not ruled ready)."""
    if not isinstance(on, str) or len(on) < 10:
        raise CutoverMisuse(f"{on!r} is not an ISO date")
    if not key:
        raise CutoverMisuse("a gate row needs its cell key")
    append_line(path, json.dumps(
        {"on": on[:10], "key": str(key),
         "ready": ready if ready in (True, False) else None},
        sort_keys=True))


def gate_history(state_dir, on: str, key: str, ready) -> Optional[str]:
    """The creation loop's call: record one examination under
    `<state_dir>/data_gate_history.jsonl`. A failure is returned, never
    raised: a recorder never stops the loop. LIMIT: coverage refuses a
    creation day with NO row, but one lost row among a day's others is not
    detected (stated in the note, L-G3-1)."""
    try:
        record_gate(Path(state_dir) / Path(GATE_HISTORY_REL).name,
                    on=on, key=key, ready=ready)
        return None
    except Exception as exc:                                # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"[:200]


# ------------------------------------------------------------------ readers

def _rows(path) -> Tuple[List[dict], int]:
    got = read_rows(path)
    return list(got.rows), len(got.unreadable)


def load_membership(rows: Sequence[Mapping]) -> Dict[str, FrozenSet[str]]:
    """day -> the table's creation symbols that day; a later row of a day wins
    (a same-day re-run replaces the day's table, as on disk)."""
    out: Dict[str, FrozenSet[str]] = {}
    for r in rows:
        on = str(r.get("on") or "")[:10]
        if on:
            out[on] = frozenset(str(s) for s in (r.get("symbols") or ()))
    return out


def table_on(membership: Mapping[str, FrozenSet[str]], day: str
             ) -> Optional[FrozenSet[str]]:
    """The table in force on `day`: the newest one emitted on or before it.
    Date granularity on both sides (a stated reading: neither store keeps a
    time of day, and a clock is never read)."""
    best = None
    for on in membership:
        if on <= day and (best is None or on > best):
            best = on
    return None if best is None else membership[best]


def gate_symbol(key: str) -> str:
    return str(key).split("@")[0]


@dataclasses.dataclass(frozen=True)
class ReadyRead:
    inc_n: int
    inc_ready: int
    tab_n: int
    tab_ready: int
    a_passes: Optional[bool]
    why: str

    @property
    def inc_rate(self):
        return self.inc_ready / self.inc_n if self.inc_n else None

    @property
    def tab_rate(self):
        return self.tab_ready / self.tab_n if self.tab_n else None


def read_ready(gate_rows: Iterable[Mapping], membership: Mapping[str, FrozenSet[str]],
               *, start: str, end: str) -> ReadyRead:
    """Criterion (a) over [start, end], inclusive, by the examination's day."""
    inc = [0, 0]
    tab = [0, 0]
    unplaced = 0
    for r in gate_rows:
        d = str(r.get("on") or "")[:10]
        if not (start <= d <= end):
            continue
        hit = 1 if r.get("ready") is True else 0
        inc[0] += 1
        inc[1] += hit
        members = table_on(membership, d)
        if members is None:
            unplaced += 1
            continue
        if gate_symbol(r.get("key", "")) in members:
            tab[0] += 1
            tab[1] += hit

    def out(passes, why):
        return ReadyRead(inc[0], inc[1], tab[0], tab[1], passes, why)

    if unplaced:
        return out(None, f"REFUSED: {unplaced} examination(s) on a day with no "
                         "table recorded in force; the table's side is unknown")
    if not inc[0]:
        return out(None, "REFUSED: no data-gate examination in the window")
    if not tab[0]:
        return out(None, "REFUSED: no examination of a table candidate in the "
                         "window; an absent rate is never 0")
    passes = tab[1] / tab[0] >= inc[1] / inc[0]
    return out(passes, (f"(a) {'PASSES' if passes else 'FAILS'}: table "
                        f"{tab[1]}/{tab[0]} {'>=' if passes else '<'} incumbent "
                        f"{inc[1]}/{inc[0]}"))


def _days(start: str, end: str) -> List[str]:
    from datetime import date, timedelta
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    return [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]


def coverage(*, membership: Mapping[str, FrozenSet[str]], gate_rows: Sequence[Mapping],
             fabric_ticks: Iterable[str], creation_days: Iterable[str],
             start: str, end: str) -> Tuple[bool, str]:
    """Is the phase readable by the pre-registration's words? Every reason
    found is named; the first failing one decides."""
    window = set(_days(start, end))
    ticks = sorted({t for t in fabric_ticks if t in window})
    missing = [t for t in ticks if t not in membership]
    if missing:
        return False, (f"{len(missing)} of {len(ticks)} fabric tick(s) in the phase "
                       f"have no membership row (first {missing[0]})")
    if table_on(membership, start) is None:
        return False, f"no table recorded in force on the phase's first day {start}"
    gdays = sorted({str(r.get("on") or "")[:10] for r in gate_rows})
    if not gdays or gdays[0] > start:
        return False, (f"the data-gate history begins {gdays[0] if gdays else 'nowhere'}, "
                       f"after the phase's first day {start}")
    gset = set(gdays)
    cdays = sorted({d for d in creation_days if d in window})
    absent = [d for d in cdays if d not in gset]
    if absent:
        return False, (f"{len(absent)} of {len(cdays)} creation day(s) in the phase "
                       f"have no data-gate row (first {absent[0]})")
    return True, f"covered: {len(ticks)} fabric ticks, {len(cdays)} creation days"


# ------------------------------------------------------------------ the act

def closed_phase(on: str) -> Tuple[str, str, str]:
    """(phase, start, end) of the phase before the one `on` sits in."""
    from datetime import date, timedelta
    end = (date.fromisoformat(phase_started_on(on)) - timedelta(days=1)).isoformat()
    return phase_of(end), phase_started_on(end), end


def _fabric_ticks(repo: Path) -> List[str]:
    rows, _ = _rows(repo / FABRIC_PROGRESS_REL)
    return [str(r.get("cycle_on"))[:10] for r in rows
            if r.get("full_tick") and r.get("cycle_on")]


def _creation_days(repo: Path) -> List[str]:
    rows, _ = _rows(repo / CREATION_PROGRESS_REL)
    return [str(r["t"])[:10] for r in rows if isinstance(r.get("t"), str)]


def compare(repo, *, table_path, phase: str, start: str, end: str) -> dict:
    """One READ of a closed phase: coverage, (a), (b), the verdict, and a
    signature of every count the verdict rests on."""
    from adaptive_apex.prospecting.cutover_yield import read_yield
    repo = Path(repo)
    mem_rows, mem_bad = _rows(membership_store(table_path))
    gate_rows, gate_bad = _rows(repo / GATE_HISTORY_REL)
    membership = load_membership(mem_rows)
    rec: dict = {"phase": phase, "start": start, "end": end}
    if mem_bad or gate_bad:
        ok, cov = False, (f"unreadable history rows: membership {mem_bad}, "
                          f"data gate {gate_bad}; never dropped silently")
    else:
        ok, cov = coverage(membership=membership, gate_rows=gate_rows,
                           fabric_ticks=_fabric_ticks(repo),
                           creation_days=_creation_days(repo), start=start, end=end)
    rec["coverage"] = {"ok": ok, "why": cov}
    a = read_ready(gate_rows, membership, start=start, end=end)
    rec["a"] = {"incumbent": [a.inc_ready, a.inc_n], "table": [a.tab_ready, a.tab_n],
                "passes": a.a_passes, "why": a.why}
    pool, pool_bad = _rows(repo / POOL_REL)

    def _on(inst: str, day: str) -> bool:
        m = table_on(membership, day)
        return bool(m) and inst in m

    b = read_yield(pool, start=start, end=end, on_table=lambda i: False,
                   table_by_day=_on)
    rec["b"] = {"incumbent": {v: [c.present, c.n] for v, c in b.incumbent.items()},
                "table": {v: [c.present, c.n] for v, c in b.table.items()},
                "unclassified": b.unclassified, "pool_unreadable": pool_bad,
                "passes": b.b_passes, "passes_pooled": b.b_passes_pooled,
                "why": b.why}
    if not ok or a.a_passes is None or b.b_passes is None:
        verdict = UNREAD
    elif a.a_passes and b.b_passes:
        verdict = CUTOVER
    else:
        verdict = HOLD
    rec["verdict"] = verdict
    rec["signature"] = json.dumps(
        [ok, rec["a"]["incumbent"], rec["a"]["table"], rec["b"]["incumbent"],
         rec["b"]["table"], b.unclassified, pool_bad], sort_keys=True)
    return rec


def _write_flip(table_path, ref: str) -> str:
    from adaptive_apex.prospecting import targeting_table as tt
    table = tt.load(table_path)
    if table.mode != "shadow":
        return f"not written: the table already reads {table.mode!r}"
    tt.save(dataclasses.replace(table, mode="sole_source", cutover_ref=ref), table_path)
    return f"written: sole_source, cutover_ref {ref}"


def tick(repo, *, on: str, table_path) -> dict:
    """Every fabric tick: read the last closed phase until it settles, then
    record it FINAL once, write a CUTOVER's flip once, and record later
    movement as REFINE rows that never act."""
    phase, start, end = closed_phase(on)
    store = record_store(table_path)
    old, bad = _rows(store)
    if bad:
        return {"phase": phase, "act": "none",
                "why": f"{bad} unreadable comparison row(s); nothing written"}
    mine = [r for r in old if r.get("phase") == phase]
    rec = compare(repo, table_path=table_path, phase=phase, start=start, end=end)
    rec["on"] = on
    final = next((r for r in mine if r.get("kind") == "FINAL"), None)
    if (final is not None and final.get("verdict") == CUTOVER
            and not any(r.get("kind") == "APPLIED" for r in mine)):
        # The FINAL row is written before the flip, so a flip never exists
        # without its record; a flip that failed after it is retried here.
        return _apply(store, table_path, final, on)
    if final is not None:
        last = [r for r in mine if r.get("kind") in ("FINAL", "REFINE")][-1]
        if rec["signature"] == last.get("signature"):
            return {"phase": phase, "act": "none", "why": "final; no late movement"}
        rec.update(kind="REFINE", final_id=final["id"],
                   verdict_would_change=rec["verdict"] != final["verdict"])
        rec["id"] = f"cutover-{phase}-refine-{on}"
        append_line(store, json.dumps(rec, sort_keys=True))
        return {"phase": phase, "act": "refine", "verdict": rec["verdict"],
                "verdict_would_change": rec["verdict_would_change"]}
    reads = [r for r in mine if r.get("kind") == "READ"]
    # S1' (R-CL1416-3 P2, gate 8e4c41bd PASS): two identical reads settle a
    # phase only if the creation loop, the source of late rows, ran between
    # them: a progress day on or after the earlier read's day and before this
    # one. A quiet tick (the loop down) never settles a phase.
    ran_between = bool(reads) and any(
        str(reads[-1].get("on") or "") <= d < on for d in _creation_days(Path(repo)))
    if (not reads or reads[-1].get("signature") != rec["signature"]
            or not ran_between):
        rec.update(kind="READ", id=f"cutover-{phase}-read-{on}")
        append_line(store, json.dumps(rec, sort_keys=True))
        return {"phase": phase, "act": "read", "verdict": rec["verdict"],
                "settled": False}
    rec.update(kind="FINAL", id=f"cutover-{phase}-final", settle_basis=SETTLE_BASIS)
    prev_phase = closed_phase(start)[0]
    prev_final = next((r for r in old if r.get("phase") == prev_phase
                       and r.get("kind") == "FINAL"), None)
    rec["second_consecutive_miss"] = bool(
        rec["verdict"] == HOLD and prev_final and prev_final.get("verdict") == HOLD)
    if rec["second_consecutive_miss"]:
        rec["finding"] = ("second consecutive miss: a finding against the fabric's "
                          "v1 ranking (pre-registration; R3: record, don't rebuild)")
    rec["flip"] = ("to be written after this row" if rec["verdict"] == CUTOVER
                   else "none: " + rec["verdict"])
    append_line(store, json.dumps(rec, sort_keys=True))
    if rec["verdict"] == CUTOVER:
        return _apply(store, table_path, rec, on)
    return {"phase": phase, "act": "final", "verdict": rec["verdict"],
            "flip": rec["flip"]}


def _apply(store, table_path, final: Mapping, on: str) -> dict:
    """Write a FINAL CUTOVER's flip once, then record that it was written."""
    flip = _write_flip(table_path, f"{PREREG_REL}#{final['id']}")
    append_line(store, json.dumps(
        {"kind": "APPLIED", "phase": final["phase"], "final_id": final["id"],
         "on": on, "flip": flip}, sort_keys=True))
    return {"phase": final["phase"], "act": "final", "verdict": CUTOVER, "flip": flip}
