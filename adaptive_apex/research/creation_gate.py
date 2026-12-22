"""Station 1 as the creation loop calls it — the glue, kept out of the loop.

F03 `DATA-GATE-GATES-NOTHING`. `scripts/loop_background.py` is one file
seventeen clusters depend on, and its sweep body shares one frame of locals
(F19). So the loop gains a handful of calls and every decision lives here and
in the modules this one composes:

* `research/data_defects.py`   — the defect measurements (shared with the sentinel)
* `research/gate_authority.py` — whether a check may refuse
* `research/data_gate.py`      — `decide` (instrument) and `cell_findings` (cell)
* `research/screening_stage.py`— what a screening status allows at creation
* `series/seam_repair.py`      — CL-40's five steps for a seamed series
* `research/required_depth.py` — CL-41's variant cap and park line
* `research/remedy_routes.py`  — the route a refusal takes
* `research/data_gaps.py`      — the park store and the one-item-per-input fold

ONE CONTEXT PER SWEEP (`SweepContext`), built lazily on the first call of a
run date: the registry, the outlier policy, the dated records, the screening
register, the variant counts from the creation loop's own stores, the park
ledger. Nothing here reads a clock; the run date arrives as an argument.

FAIL-SAFE DIRECTION. Building a context can fail (a missing store, an
unreadable register). A gate that cannot build its context must not silently
admit everything — that is the defect CL-39 names — and must not stop the
loop either. So a context failure is RECORDED on the gate record as
`context_error`, the loop's pre-F03 inline refusals (floor, stale, identity)
still run exactly as before, and the new checks read UNMEASURED for that
instrument. The loop is never less strict than it was.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence, Set, Tuple

from adaptive_apex.research import data_gate as dg
from adaptive_apex.research import data_defects as dd
from adaptive_apex.research import data_gaps as gaps
from adaptive_apex.research import gate_authority as ga
from adaptive_apex.research import remedy_routes as rr
from adaptive_apex.research import required_depth as rdp
from adaptive_apex.research import screening_stage as ss

STATE_DIR = os.path.join("data", "loop_state")


@dataclass
class SweepContext:
    run_on: str
    root: str
    registry: ga.Registry
    policy: Optional[dict]
    records: dict
    register: dict
    spent: dict
    tried: Set[Tuple[str, str, str]]
    ledger: gaps.Ledger
    failures: list
    screening_of: Dict[str, str] = field(default_factory=dict)
    changed: bool = False

    def note_tried(self, sym: str, effect: str, interval: str) -> None:
        key = (sym, effect, interval)
        if key not in self.tried:
            self.tried.add(key)
            self.spent[sym] = self.spent.get(sym, 0) + 1


_CTX: Dict[Tuple[str, str], SweepContext] = {}


def _key(run_on: str, root: str) -> Tuple[str, str]:
    """The context's identity: the run date AND the estate it reads and
    writes. CL-215 (F22, 2026-10-13): keyed by the date alone, a hit
    returned a context built for ANOTHER root and ignored the `root`
    argument, so two copies of the loop in one process — the no-op gate's
    before and after — shared one park ledger and one `tried` set, and the
    second read `variants_spent` 16 where the first read 0 on an unchanged
    source. Normalised so '.' and the same folder spelled absolutely are
    one estate; a different folder is another."""
    return (run_on, os.path.normcase(os.path.realpath(os.path.abspath(root))))


def context(run_on: str, root: str = ".") -> SweepContext:
    """The sweep's context, built once per (run date, root)."""
    key = _key(run_on, root)
    ctx = _CTX.get(key)
    if ctx is not None:
        return ctx
    _CTX.clear()
    registry = ga.load(root)
    try:
        from adaptive_apex.research.outlier_policy import load_policy
        policy = load_policy(root)
    except Exception:
        policy = None             # bad_print then simply does not read
    from adaptive_apex.series.seam_repair import load_records
    progress = os.path.join(root, STATE_DIR, "bg_progress.jsonl")
    failures_p = os.path.join(root, STATE_DIR, "bg_failures.jsonl")
    failures = list(rdp.read_jsonl(failures_p))
    tried: Set[Tuple[str, str, str]] = set()
    for r in rdp.read_jsonl(progress):
        if not rdp.is_trial(r.get("outcome")):          # CL-1349: one predicate
            continue
        parts = str(r.get("cell") or "").split("|")
        if len(parts) >= 2:
            iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
            tried.add((parts[0], parts[1], iv))
    spent = dict(rdp.variants_spent(
        ({"cell": f"{a}|{b}|@{c}", "outcome": "judged"} for a, b, c in tried),
        failures))
    ctx = SweepContext(
        run_on=run_on, root=root, registry=registry, policy=policy,
        records=load_records(root),
        register=ss.read_register(os.path.join(root, ss.REGISTER)),
        spent=spent, tried=tried,
        ledger=gaps.Ledger(os.path.join(root, gaps.PARK_STORE)),
        failures=failures)
    _CTX[key] = ctx
    return ctx


def _sidecar(root: str, data_file: Optional[str]) -> Optional[dict]:
    if not data_file:
        return None
    # CL-807 (a), session A9, 2026-12-03: the JOINT read (CL-359). The gate
    # judges the series the door served; its staleness check reads `last`
    # and `fetched_on` from this record, so the record must be the one served
    # WITH that series. Re-opening the sidecar could read a later publish's.
    # Not served in this process: read under the pair lock, never torn.
    try:
        from adaptive_apex.data_vendors import market_data as md
        from adaptive_apex.governance.locked_append import pair_lock
        from adaptive_apex.series import provenance as pv
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        import pathlib
        path = pathlib.Path(root) / "data" / "cache" / data_file
        # the door keys what it served by ITS path (absolute, under REPO);
        # the gate's root is often ".", so both spellings are asked
        served_text = next((text for served, text in
                            (md.served_sidecar(c) for c in (path, path.resolve()))
                            if served and text is not None), None)
        if served_text is not None:
            return json.loads(served_text)
        with pair_lock(path):
            sc, _sp = pv.resolve_sidecar(path)
            return json.loads(read_shared_text(sc, encoding="utf-8-sig"))
    except Exception:
        return None


@dataclass(frozen=True)
class InstrumentGate:
    series: list
    decision: Optional[dg.Decision]
    screening: Optional[ss.Screening]
    refusal: Optional[str]         # the progress-row message, when refused
    depth: Optional[rdp.Depth]
    fields: Tuple[str, ...]
    error: Optional[str] = None

    def record(self) -> dict:
        out = {"decision": self.decision.as_dict() if self.decision else None,
               "screening_status": (self.screening.status
                                    if self.screening else None),
               "depth": self.depth.as_dict() if self.depth else None,
               "fields_held": list(self.fields)}
        if self.error:
            out["context_error"] = self.error
        return out


_MESSAGES = {
    "stale_age_days": "gate: stale series — {m}",
    "identity": "gate: identity mismatch — {m}: probable ticker collision",
    "splice_seam": "gate: splice seam — {m}",
    "screening": "gate: screening FAIL — {m}",
}


def fields_held(root: str, symbol: str, interval: str) -> Tuple[str, ...]:
    """The fields the cache HOLDS for (symbol, interval), read from the
    files, never declared by a caller (CL-39 break-test §2: `fields_present`
    was a caller constant a future caller could lie through). A volume
    column that is zero on every row is NOT held — spot FX carries zero."""
    safe = symbol.replace("/", "-").replace(".", "_")
    cands = []
    if interval == "1d":
        cands.append(os.path.join(root, "data", "cache", f"{safe}_ohlcv.csv"))
    from adaptive_apex.data_vendors.market_data import companion_path
    cands.append(str(companion_path(symbol, interval)))
    held = {"close"}
    for p in cands:
        if not os.path.exists(p):
            continue
        try:
            from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
            with open_shared(p, "utf-8") as fh:
                head = [h.strip().lower() for h in fh.readline().split(",")]
                nonzero: Dict[str, bool] = {h: False for h in head}
                for k, line in enumerate(fh):
                    if k > 5000:
                        break
                    for h, v in zip(head, line.split(",")):
                        try:
                            if float(v) != 0.0:
                                nonzero[h] = True
                        except ValueError:
                            pass
            for f in ("open", "high", "low", "close", "volume"):
                if f in head and nonzero.get(f):
                    held.add(f)
        except OSError:
            continue
    return tuple(sorted(held))


def _sibling(root: str, symbol: str, interval: str, series: list):
    """CL-415: the series the loop JUDGES — after its trusted prefix, its
    launch cut and any seam repair — against the same symbol's other cached
    file (daily against 1h), as `series/sibling_identity.station_reading`.
    The raw file is not read for the judged side: it would contradict a series
    the seam repair already fixed. Never raises: a read that fails is a named
    gap (value None), never a pass."""
    from adaptive_apex.research.data_defects import Reading
    try:
        from adaptive_apex.series import sibling_identity as si
        import pathlib
        cache = pathlib.Path(root) / "data" / "cache"
        rd = si.reading_for_series(symbol, interval, series, cache_dir=cache)
        start = series[0][0] if series else None
        end = series[-1][0] if series else None
        return si.station_reading(rd, interval, start, end)
    except Exception as exc:
        return Reading("sibling_identity", None, "",
                       why=f"sibling read failed: {type(exc).__name__}: {exc}"[:200])


def _gate_instrument(*, run_on: str, iv_key: str, symbol: str, spec: dict,
                    research_only: bool, interval: str, series: list,
                    window_bars: int, interval_seconds: int,
                    reference_price: Optional[float], age_days: Optional[int],
                    data_file: Optional[str], launch_date: Optional[str],
                    root: str = ".", reference_note: str = "") -> InstrumentGate:
    try:
        ctx = context(run_on, root)
    except Exception as exc:
        return InstrumentGate(series, None, None, None, None, ("close",),
                              error=f"{type(exc).__name__}: {exc}"[:200])
    scr = ss.resolve(symbol, spec, register=ctx.register,
                     research_only=research_only,
                     listings=ss.listings_of(root, run_on))   # CL-1441
    ctx.screening_of[symbol] = scr.status
    closes = [float(p) for _, p in series]
    repair_result = None
    if dd.seam_indices(closes):
        from adaptive_apex.series.seam_repair import cache_usd_leg, repair
        repair_result = repair(
            symbol, series, records=ctx.records.get(symbol, ()),
            launch_date=None,       # the loop already cut by TRUNCATE
            usd_leg=cache_usd_leg(os.path.join(root, "data", "cache")),
            interval=interval, policy=ctx.policy)
        if repair_result.verdict == "REPAIRED" and repair_result.series:
            series = repair_result.series
    decision = dg.decide(
        instrument=iv_key, symbol=symbol, interval=interval,
        dated_closes=series, window_bars=window_bars,
        interval_seconds=interval_seconds, registry=ctx.registry,
        sidecar=_sidecar(root, data_file), reference_price=reference_price,
        reference_note=reference_note,
        age_days=age_days, screening=scr, repair_result=repair_result,
        policy=ctx.policy,
        sibling=_sibling(root, symbol, interval, series),
        as_of=run_on)                     # CL-807 (c): the judging day
    span = rdp.span_years([d for d, _ in series]) or 0.0
    depth = rdp.assess(span=span, spent=ctx.spent.get(symbol, 0))
    try:
        fields = fields_held(root, symbol, interval)
    except Exception:
        fields = ("close",)
    refusal = None
    if decision.refused:
        f = decision.refused_by
        refusal = _MESSAGES.get(f.check, "gate: {c} — {m}").format(
            m=f.measured, c=f.check)
        if f.gap != "SCREENING":
            walk = rr.walk(f.gap, interval=interval,
                           repair_available=False)
            ctx.changed |= ctx.ledger.park(gaps.Park(
                cell=iv_key, instrument=symbol, interval=interval,
                family=None, check=f.check, gap=f.gap,
                kind=gaps.kind_for(f.gap), measured=f.measured[:160],
                shortfall=None, shortfall_unit="", route=walk.as_dict(),
                run_on=run_on))
    else:
        for chk in ("splice_seam", "stale_age_days", "identity"):
            ctx.changed |= ctx.ledger.clear(cell=iv_key, check=chk, run_on=run_on)
    return InstrumentGate(series, decision, scr, refusal, depth, fields)


def park_history(*, run_on: str, iv_key: str, symbol: str, interval: str,
                 have: int, need: int, root: str = ".") -> None:
    """The loop's duration floor refused: record the park (route 2, 1, 4)."""
    try:
        ctx = context(run_on, root)
        walk = rr.walk(rr.HISTORY, interval=interval)
        ctx.changed |= ctx.ledger.park(gaps.Park(
            cell=iv_key, instrument=symbol, interval=interval, family=None,
            check="history_floor", gap=rr.HISTORY, kind=gaps.MORE_HISTORY,
            measured=f"{have} bars < {need}", shortfall=float(need - have),
            shortfall_unit="bars", route=walk.as_dict(), run_on=run_on))
    except Exception:
        return                    # recording a park never stops the sweep


def park_aux(*, run_on: str, cell: str, symbol: str, interval: str,
             family: str, feed: str, last: str, path: str, producer: str,
             root: str = ".") -> Optional[str]:
    """F04 (CL-11): a family whose NON-PRICE feed is stale waits, recorded
    under `AUX_FEED` with the feed named — never run on a frozen series,
    never marked done. Route 5 (refetch); the producer is in `measured`."""
    try:
        ctx = context(run_on, root)
        walk = rr.walk(rr.DEFECT_REFETCH, interval=interval)
        ctx.changed |= ctx.ledger.park(gaps.Park(
            cell=_cell_base(cell), instrument=symbol, interval=interval,
            family=family, check="aux_feed_stale", gap=rr.DEFECT_REFETCH,
            kind=gaps.AUX_FEED,
            measured=f"{feed} last {last} ({path}); producer: {producer}"[:160],
            shortfall=None, shortfall_unit="", route=walk.as_dict(),
            run_on=run_on))
        return f"parked: aux feed {feed} stale (last {last})"
    except Exception:
        return None               # recording a park never stops the sweep


def _gate_cell(*, run_on: str, gate: InstrumentGate, cell: str, symbol: str,
              effect: str, family: str, interval: str,
              root: str = ".") -> Optional[str]:
    """None = the cell may spawn; else the reason it is PARKED (recorded)."""
    if gate.error or gate.depth is None:
        return None
    try:
        ctx = context(run_on, root)
    except Exception:
        return None
    tried = (symbol, effect, interval) in ctx.tried
    # F03 / CL-1349 (2026-12-11, session A1): the cap is read at the LIVE
    # count. ~~`depth=gate.depth`~~ read the count frozen when the instrument
    # was gated, so a sibling tried earlier in the same pass was not seen.
    depth = rdp.assess(span=gate.depth.span_years,
                       spent=ctx.spent.get(symbol, 0))
    found = dg.cell_findings(registry=ctx.registry, interval=interval,
                             family=family, fields_available=gate.fields,
                             depth=depth, already_tried=tried)
    hit = next((f for f in found if f.breach and f.state == "GATING"), None)
    if hit is None:
        for f in found:
            ctx.changed |= ctx.ledger.clear(cell=_cell_base(cell),
                                            check=f.check, run_on=run_on)
        # ~~`ctx.note_tried(symbol, effect, interval)`~~ (CL-1349): passing
        # the gate is not a trial. A passed cell the loop then defers (arm
        # cap, tier share) or refuses ex ante (no completed round trip,
        # infeasible window) was counted for the rest of the run date and
        # parked its siblings on a count the store never holds (84,281 false
        # variant_cap parks, A2's measurement). The variant is counted when
        # the loop WRITES a trial outcome: `note_outcome`, from its `mark`.
        return None
    missing_field = None
    if hit.check == "fields_required":
        need = dg.fields_for(family)
        missing_field = next((x for x in need if x not in gate.fields), None)
    shortfall, unit = None, ""
    if hit.check == "depth_park":
        shortfall, unit = round(rdp.PARK_SPAN_YEARS - gate.depth.span_years, 3), "years"
    walk = rr.walk(hit.gap, interval=interval)
    ctx.changed |= ctx.ledger.park(gaps.Park(
        cell=_cell_base(cell), instrument=symbol, interval=interval,
        family=family, check=hit.check, gap=hit.gap,
        kind=gaps.kind_for(hit.gap, field=missing_field),
        measured=hit.measured[:160], shortfall=shortfall,
        shortfall_unit=unit, route=walk.as_dict(), run_on=run_on))
    return f"parked: {hit.check} — {hit.measured}"


def note_outcome(cell: str, outcome: str) -> bool:
    """F03 / CL-1349: the creation loop's one progress writer (`mark` in
    `scripts/loop_background.py`) reports every outcome it writes here, and a
    TRIAL outcome (`required_depth.is_trial`, the predicate the store's
    rebuild reads) counts its (symbol, effect, interval) once in the live
    sweep context. So the count the cap reads within a run date is the count
    the next date's rebuild from `bg_progress.jsonl` will read: one owner.
    True when a new variant was counted. Never raises: a count failure must
    not stop the writer. With no live context there is nothing to keep in
    step (the next build reads the store)."""
    try:
        if not rdp.is_trial(outcome):
            return False
        parts = str(cell or "").split("|")
        if len(parts) < 2:
            return False
        iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
        counted = False
        for ctx in _CTX.values():
            key = (parts[0], parts[1], iv)
            if key not in ctx.tried:
                ctx.note_tried(*key)
                counted = True
        return counted
    except Exception:
        return False


def _cell_base(cell: str) -> str:
    """A continuous-mode cell carries its data date as a last part; the park
    is about the (instrument, effect, interval), so the date is dropped."""
    parts = cell.split("|")
    if len(parts) >= 3 and parts[-1][:4].isdigit() and "-" in parts[-1]:
        parts = parts[:-1]
    return "|".join(parts)


def _refresh_gaps(run_on: str, *, root: str = ".", force: bool = False) -> Optional[dict]:
    """Rebuild the gap fold when a park changed (or on demand)."""
    ctx = _CTX.get(_key(run_on, root))
    if ctx is None or not (ctx.changed or force):
        return None
    state = gaps.fold(parks=ctx.ledger.state, failure_rows=ctx.failures,
                      items=gaps.load_items(root), as_of=run_on,
                      screening=ctx.screening_of)
    gaps.write_state(state, os.path.join(root, gaps.GAP_STATE))
    ctx.changed = False
    return state


# ----------------------------------------------------------- the loop's door
# The three entry points the creation loop calls. NONE MAY RAISE: the loop is
# a standing daemon restarted onto edited code by the scheduled ensure, and a
# station-1 defect must degrade to the pre-F03 behaviour (the caller's inline
# refusals) with the error ON THE RECORD, never stop the sweep.

def gate_instrument(**kw) -> InstrumentGate:
    try:
        return _gate_instrument(**kw)
    except Exception as exc:      # recorded, and the caller runs its old checks
        return InstrumentGate(kw.get("series") or [], None, None, None, None,
                              ("close",), error=f"{type(exc).__name__}: {exc}"[:200])


def gate_cell(**kw) -> Optional[str]:
    try:
        return _gate_cell(**kw)
    except Exception:
        return None               # an unreadable cell check never parks


def refresh_gaps(run_on: str, **kw) -> Optional[dict]:
    try:
        return _refresh_gaps(run_on, **kw)
    except Exception:
        return None
