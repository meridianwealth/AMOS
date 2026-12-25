"""LOOP — the standing tester cycle: intake new passes, T0 parity, T1
paper, telemetry, forever. Operator directive 2026-09-02: "it should be
always running to see how the pass strategies are performing in paper and
if any have gone live or not — that's why we call it a loop."

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every station existed — the
verified intake door (correction 4), the daily T0 parity runner, the
idempotent T1 paper stepper — and nothing FIRED them: the tester ran when
a hand invoked it (once, 2026-08-30), while the creation daemon appended
passes nobody admitted. What the system did in its absence: four passes
sat unadmitted in bg_passes.jsonl and T1 had not stepped since 09-01.

WHAT ONE CYCLE DOES
====================
1. **Intake sweep** — every bg_passes row not yet in the tester registry
   goes through `intake.verify` (feed vs scorecard authority, spec hash
   frozen; a mismatch HALTS that strategy and files the lesson — visible
   backlog, never a silent skip) then `intake.admit` (idempotent by id).
   Near-duplicates (same family+instrument already admitted) are ADMITTED
   but SURFACED in the progress log — slot allocation is T-R15..T-R18's
   ruled ground, not this runner's to pre-empt. *(Dated note 2026-12-10,
   F13 / CL-1143: that key is the one `intake.verify` parks on, so it never
   fired. A shared instrument, any family, is surfaced at intake instead;
   a behavioural reading across instruments is not wired, its gate having
   adopted no rule.)*
2. **T0 parity** then **T1 paper** for the data day, via the existing
   runners unchanged (their own docstrings rule the order and promise
   idempotence; re-runs on a bar already recorded are harmless).
3. A progress row to data/tester/loop_progress.jsonl.

Continuous mode sleeps and re-runs; T0/T1 fire once per data day (their
idempotence makes the extra invocations harmless), the intake sweep runs
every cycle so a fresh pass waits at most one interval. The wall clock is
read HERE, in the runner's scheduling — never inside any station's
decision path — matching loop_background's own pattern.

Usage:
    python scripts/loop_tester.py --run-on 2026-09-02 [--continuous]
                                  [--interval-seconds 3600]
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Optional

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.intake import (  # noqa: E402
    IntakeHalted,
    IntakeParked,
    admit,
    verify,
)

PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"
SETTLED_PARKS = REPO / "data" / "tester" / "settled_parks.jsonl"
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
#: ~~BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"~~ — defined and
#: never used; struck 2026-10-19 with the workbook's retirement from the tester
#: (F97 / CL-334, ledger addendum 810).
REGISTRY = REPO / "data" / "tester" / "registry.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"
PROGRESS = REPO / "data" / "tester" / "loop_progress.jsonl"
PROCESSED = REPO / "data" / "forward" / "processed.jsonl"
FORWARD_INTAKE = REPO / "data" / "forward" / "telemetry.jsonl"


def forward_learning(on: str) -> dict:
    """The learning step (item 14 S2, 2026-09-18) — after the stations have
    written this cycle's telemetry, before the progress row:

      1. forward intake — the tester's own telemetry in the decay monitor's
         schema (addendum 301 cut 1: the monitor read a file nothing wrote);
      2. the decay monitor — R-CL-12, first dial crossed names the cause;
         F28 profiles come from the pass rows' `f28` block, and a strategy
         without one is HELD with the reason, never routed on missing dials;
      3. the g3 resolution seam (item 13C) — predicted retention resolved
         against the paper outcome at its horizon, recorded.

    Each part's failure is RECORDED in the returned row, not swallowed:
    the `receipt_events` block below raised NameError on every cycle for
    weeks inside a bare except (no `import os`), which is what a silent
    guard does. `import os` is now present; that defect is on the record.
    """
    out: dict = {}
    try:
        from adaptive_apex.testing.forward_intake import (
            profiles_from_passes, sync)
        out["intake"] = sync(REPO, intake_path=FORWARD_INTAKE)
        passes = [json.loads(l) for l in
                  _jsonl_rows.lines(PASSES.read_text(encoding="utf-8").splitlines())
                  if l.strip()] if PASSES.exists() else []
        profiles, prof_report = profiles_from_passes(passes)
        from adaptive_apex.research.decay_monitor import run_monitor
        routed = run_monitor(intake_path=FORWARD_INTAKE,
                             processed_path=PROCESSED, lessons_path=LESSONS,
                             profiles=profiles)
        out["monitor"] = {
            "profiles": prof_report["with_profile"],
            "without_f28_block": len(prof_report["without_f28_block"]),
            "processed": len(routed),
            "lessons_filed": sum(1 for r in routed if r.lesson_id),
            "held_no_profile": sum(1 for r in routed
                                   if r.attribution is None)}
    except Exception as exc:
        out["monitor_error"] = f"{type(exc).__name__}: {exc}"[:300]
    # F50 (CL-150, addendum 651): the forward stage's STANDING JUDGE. The
    # monitor files lessons; this turns the ruled ones into state — T-R7
    # demote on a dial lesson, R-CL-16 retire on a measured stop-out, T-R14
    # retire only on a fresh-data edge check reading ABSENT. Runs after the
    # monitor so it reads this cycle's lessons; the T2 station reads its
    # stage record on the next cycle. Its failure is recorded, not swallowed.
    try:
        from adaptive_apex.research.forward_edge_check import (
            edge_check_from_stores)
        from adaptive_apex.testing.forward_judge import run_cycle
        j = run_cycle(REPO, on=on,
                      edge_check=edge_check_from_stores(REPO, on=on))
        out["judge"] = {"counts": j["counts"],
                        "events_written": j["events_written"],
                        "not_askable": len(j["not_askable"])}
    except Exception as exc:
        out["judge_error"] = f"{type(exc).__name__}: {exc}"[:300]
    try:
        from adaptive_apex.testing.g3_resolution import step as g3_step
        out["g3"] = g3_step(REPO, on=on)
    except Exception as exc:
        out["g3_error"] = f"{type(exc).__name__}: {exc}"[:300]
    return out


def _progress(row: dict) -> None:
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row(row)  # CL-244, addendum 717 ruling 1: every record row carries the release id
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(PROGRESS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _registry_ids() -> set:
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    return {r["strategy_id"] for r in _jr.rows(REGISTRY)}


def _settled_park_ids() -> set:
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    return {r["strategy_id"] for r in _jr.rows(SETTLED_PARKS)}


def _settle_park(sid: str, on: str, why: str) -> None:
    """Record a decided park ONCE; thereafter the sweep skips it quietly.
    The park lifts only via the scorecard saying passed — at which point
    the id is gone from this file's gate (see intake_sweep: settled ids
    are re-checked against the scorecard before skipping)."""
    SETTLED_PARKS.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(SETTLED_PARKS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"strategy_id": sid, "settled_on": on,
                             "why": why[:300]}, ensure_ascii=False) + "\n")


def intake_sweep(on: str) -> dict:
    admitted, halted, duplicates, parked_new = [], [], [], []
    waiting: list = []
    known = _registry_ids()
    settled = _settled_park_ids()
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    if PASSES.exists():
        for row in _jr.rows(PASSES):
            sid = row.get("strategy_id")
            if not sid or sid in known:
                continue
            if sid in settled:
                # A recorded, decided park: quiet skip. The park lifts
                # the day the LEDGER stops deriving it — verify() is the
                # authority check, so re-run it cheaply once per sweep
                # only when the feed row still claims a pass; if it now
                # verifies, admission proceeds below.
                try:
                    strategy = verify(row, pool_path=POOL,
                                      passes_path=PASSES,
                                      verified_on=on, lessons_path=None)
                except IntakeHalted:
                    continue      # still parked (or otherwise refused)
            else:
                try:
                    strategy = verify(row, pool_path=POOL,
                                      passes_path=PASSES,
                                      verified_on=on, lessons_path=LESSONS)
                except IntakeParked as exc:
                    _settle_park(sid, on, str(exc))
                    parked_new.append(f"{sid}: settled park recorded once")
                    continue
                except IntakeHalted as exc:
                    halted.append(f"{sid}: {exc}")
                    continue
            # F03 (CL-39 sub-ruling 2; CL-40's MXNZAR void; addendum 665):
            # a ruled-void id is never admitted, and a pass on an UNSCREENED
            # instrument WAITS ON SCREENING — not admitted, not settled, so it
            # is re-asked every sweep — with one screening request filed per
            # instrument to the owner's task list (fix class I).
            from adaptive_apex.testing import forward_holds as _fh
            _hold = _fh.hold_reason(row, root=str(REPO))
            if _hold:
                waiting.append(_hold)
                if "WAITING ON SCREENING" in _hold:
                    _st = _fh.screening_of(str(row.get("instrument") or ""),
                                           str(REPO))
                    _fh.file_request(instrument=str(row.get("instrument")),
                                     status=_st.status, strategy_id=sid,
                                     on=on, root=str(REPO))
                continue
            # CL-401 (R-CL401-1 (6), RULED, addendum 1588): T-R21's exclusivity
            # reaches PAPER for a basket hold and a single-name hold on the
            # same instrument. Refused here it WAITS, re-asked every sweep,
            # so it enters the sweep the overlapping hold leaves.
            from adaptive_apex.testing.multi_slots import paper_exclusivity_check
            _ok, _why = paper_exclusivity_check(
                candidate_id=sid,
                candidate_instruments=list(strategy.instruments) or [strategy.instrument],
                candidate_family=strategy.family,
                admitted_rows=list(_jr.rows(REGISTRY)) if REGISTRY.exists() else [])
            if not _ok:
                waiting.append(f"{sid}: {_why}")
                continue
            # F13 / CL-1143 (2026-12-10): the (family, instrument) key this
            # read until then is the key `intake.verify` already PARKS on
            # (addendum 141), so it never fired (2,502 empty rows). A shared
            # INSTRUMENT is surfaced whatever the family. A copy on ANOTHER
            # instrument needs a behavioural reading; two pre-registered rules
            # for it were NOT ADOPTED by their gate (research/R-CL1143-CL1144-
            # exposure-and-coverage.md sections 13 and 15), so none is wired.
            from adaptive_apex.testing.exposure_overlap import instrument_overlaps
            for _oid, _inst, _fam in instrument_overlaps(
                    candidate_instruments=list(strategy.instruments) or [strategy.instrument],
                    admitted_rows=list(_jr.rows(REGISTRY)) if REGISTRY.exists() else []):
                if _oid == sid:
                    continue
                duplicates.append(
                    f"{sid} ({strategy.family}) shares {_inst} with admitted "
                    f"{_oid} ({_fam}) — admitted anyway; slot allocation is "
                    "T-R15..T-R18's call, surfaced here")
            if admit(REGISTRY, strategy):
                admitted.append(sid)
                known.add(sid)
    # F153 / CL-520 (RULED, note under ledger addendum 1155): a T1 re-entrant
    # enters through its OWN admission record, verified against the ledgers,
    # never through the passes ledger; its verdict of record stays FAILED.
    from adaptive_apex.testing import reentry as _re
    _ri = _re.intake(REPO, known=known, registry_path=REGISTRY, pool_path=POOL, on=on)
    admitted += _ri["admitted"]
    halted += [f"T1 re-entry refused: {why}" for why in _ri["refused"]]
    waiting += _ri["waiting"]
    return {"admitted": admitted, "halted": halted,
            "duplicates_surfaced": duplicates,
            "parked_settled": parked_new, "waiting": waiting}


#: F132, step 1 of R-CL521-1's build order (addendum 1063 clause viii), the split
#: of a cycle's work across its stations, which nothing recorded. `main` hands
#: this the clock; every direct caller of `one_cycle` leaves it None and records
#: no timing. It times the runner's own scheduling and no station reads it, so
#: `one_cycle` and the modules it calls stay clock-free (F14).
_TIMING_CLOCK = None
#: When this cycle was due: the last cycle's end plus the interval. None for the
#: first cycle, which nothing scheduled. Set by `main`.
_SCHEDULED = None
#: The stations that run AFTER the progress row is written (the receipts and the
#: L render), carried to the next cycle's row as `previous_cycle_tail`.
_TAIL: dict = {}
#: F132 / CL-557: this cycle's ORCHESTRATION instant (UTC), from `main`'s one
#: clock read, handed to the bar refresher so it can ask the vendor for a bar
#: that has CLOSED since the newest one the cache holds
#: (`adaptive_apex/testing/bar_refresh.py`). None — every direct caller of
#: `one_cycle` — skips the refresher: no vendor is asked and the row is as before.
_CYCLE_NOW = None


@contextlib.contextmanager
def _timed(timing: dict, name: str):
    """Record `name`'s start and end in epoch seconds, whether or not it
    raised. Without a clock it records nothing and an unmeasured station is
    absent from the row, never a zero."""
    clock = _TIMING_CLOCK
    start = clock() if clock else None
    try:
        yield
    finally:
        if clock:
            timing[name] = {"start": round(start, 3), "end": round(clock(), 3)}


#: F309 / CL-1358: T1's snapshot, which names the label reads it could not do.
T1_SNAPSHOT = REPO / "data" / "tester" / "blocked_snapshot_t1.json"


def t1_label_errors(on: str, path=None) -> dict:
    """The label and learning reads T1 recorded as failed on THIS cycle day
    (`t1_paper_run.label_read`); {} when it recorded none. A snapshot of another
    day says nothing about this cycle. An unreadable snapshot is itself recorded,
    never raised: the cycle row must still be written."""
    p = pathlib.Path(path or T1_SNAPSHOT)
    if not p.exists():
        return {}
    try:
        snap = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:                                    # noqa: BLE001
        return {"t1_snapshot": f"unreadable: {type(exc).__name__}: {str(exc)[:120]}"}
    if not isinstance(snap, dict) or snap.get("as_of") != on:
        return {}
    return dict(snap.get("label_errors") or {})


def run_stations(fetched_on: str) -> dict:
    out = {}
    for script, flag in (("t0_parity_run.py", "--fetched-on"),
                         ("t1_paper_run.py", "--fetched-on"),
                         ("t2_live_run.py", "--as-of")):
        # I27 HC-FREEZE (2026-10-03, R-7): promotions are the T2 station.
        # The board is read before it; fail-open; a freeze skips the
        # station this cycle with rc=None and the reason as its tail.
        if script == "t2_live_run.py":
            try:
                from adaptive_apex.health.freeze_board import frozen, record_refusal
                _frz, _why = frozen("promotions", health_root=str(REPO / "data" / "health"), today=fetched_on)
            except Exception as _exc:                           # noqa: BLE001
                _frz, _why = False, f"freeze board unreadable ({_exc}); fail-open"
            if _frz:
                record_refusal("promotions", "TESTING LOOP", _why, fetched_on,
                               detail="t2_live_run.py not run this cycle",
                               health_root=str(REPO / "data" / "health"))
                out[script] = {"rc": None, "tail": _why}
                continue
        took: dict = {}
        with _timed(took, "t"):
            proc = subprocess.run(
                [sys.executable, str(REPO / "scripts" / script),
                 flag, fetched_on],
                capture_output=True, text=True, cwd=str(REPO))
        out[script] = {"rc": proc.returncode,
                       "tail": (proc.stdout or proc.stderr)[-400:]}
        if took:
            out[script]["timing"] = took["t"]
    return out


def _stamp_cycle(on: str, recorded_at: str):
    """F14: stamp WHEN this cycle was written, for the PR crew's sub-day series.

    **The population here is CYCLES, and that is why a per-cycle stamp is
    correct for PR when the same shape was WRONG for LO.** `crew_activity`
    counts PR's day series over THIS store
    (`activity(progress, "cycle_on", TESTER_PROGRESS)`) — about 25 rows a day,
    one per cycle — whereas LO's counts the fabric ledger's ~1,500 acts a day,
    so LO needed a per-act delta stamp. The check that each crew's stamp
    population matches the store its day series counts is the one the LO wiring
    skipped and paid for (ledger: the dated correction to addendum 458).

    `cycle_on` is a WRITE date here, measured: 2026-09-02 to 2026-10-01 across
    30 days, so coverage against it is meaningful. (MA's only day field spans
    2022 to 2026 and is a DATA date, which is why MA cannot be wired this way.)

    Returns an error string rather than raising — this file's own convention for
    a non-essential write, as the lesson-resolution block below shows. The error
    rides on the cycle's progress row.
    """
    try:
        from adaptive_apex.health.activity_stamps import stamp_act
        seq = 0
        if PROGRESS.exists():
            needle = '"cycle_on": "%s"' % on
            for line in PROGRESS.read_text(encoding="utf-8",
                                           errors="replace").splitlines():
                if needle in line:
                    seq += 1
        stamp_act(str(REPO), crew="PR",
                  store="data/tester/loop_progress.jsonl",
                  row_key="%s#%d" % (on, seq), recorded_at=recorded_at)
        return None
    except Exception as exc:                                   # noqa: BLE001
        return "%s: %s" % (type(exc).__name__, str(exc)[:160])


def one_cycle(on: str, recorded_at: Optional[str] = None) -> dict:
    timing: dict = {}
    cycle_start = _TIMING_CLOCK() if _TIMING_CLOCK else None
    with _timed(timing, "intake_sweep"):
        sweep = intake_sweep(on)
    # Lineage probe (addendum 210) — guarded, never breaks the cycle.
    try:
        from adaptive_apex.health.lineage_probe import (
            TESTER_READS, TESTER_WRITES, record_cycle)
        record_cycle("tester.loop", on, TESTER_READS, TESTER_WRITES)
    except Exception:
        pass
    # F132 / CL-557: the tester's OWN refresher, BEFORE the stations read the
    # cache. Until 2026-11-11 a closed bar reached T0, T1 and T2 only when the
    # creation loop's sweep happened to rewrite its file. One ask per leg whose
    # venue has closed a bar the cache does not hold, through the vendor memory
    # both loops share. Guarded: a refresh never breaks the cycle.
    refresh = None
    if _CYCLE_NOW is not None:
        with _timed(timing, "bar_refresh"):
            try:
                from adaptive_apex.testing.bar_refresh import refresh_due
                refresh = refresh_due(str(REPO), _CYCLE_NOW)
            except Exception as exc:                           # noqa: BLE001
                refresh = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    # F14 / CL-1217 V2c (PROVISIONAL; research/R-CL1217-V2-broker-witness.md): the paper book's Kraken-routed
    # daily legs cross-checked against Kraken's own settled daily close, RECORDED only
    # (data/tester/witness_cross.jsonl); nothing is flagged and no station reads it. Guarded: never breaks
    # the cycle.
    witness = None
    if _CYCLE_NOW is not None:
        with _timed(timing, "witness_cross"):
            try:
                from adaptive_apex.data_vendors.witness_cross import run as _witness_run
                witness = _witness_run(str(REPO), _CYCLE_NOW)
            except Exception as exc:                           # noqa: BLE001
                witness = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    stations = run_stations(on)
    for _script, _st in stations.items():
        if "timing" in _st:
            timing[_script] = _st.pop("timing")
    with _timed(timing, "forward_learning"):
        learning = forward_learning(on)
    row = {"cycle_on": on, "intake": sweep,
           "t0_rc": stations["t0_parity_run.py"]["rc"],
           "t1_rc": stations["t1_paper_run.py"]["rc"],
           "t2_rc": stations["t2_live_run.py"]["rc"],
           "station_tails": stations,
           "forward_learning": learning}
    # F309 / CL-1358: T1 isolates its label and learning reads and steps the legs;
    # what it could not read rides here under an error-named field, so
    # alerts.rules.loop_recorded_error still pages it (rc stays 0: no leg was lost).
    t1_label = t1_label_errors(on)
    if t1_label:
        row["t1_label_errors"] = t1_label
    if refresh is not None:
        row["bar_refresh"] = refresh
    if witness is not None:
        row["witness_cross"] = witness
    # F5 (2026-09-20, charter build order addendum 21): lesson resolution -
    # the lessons whose cause's rule now holds on a later record (a
    # scorecard row regenerated, a later parity day OK) get one row each on
    # the append-only resolution store, dated by the evidence, recorded on
    # this cycle day; the result rides on this cycle's progress row. Reads
    # the progress LEDGER, so this cycle's own admissions count next cycle.
    # Guarded: resolution never breaks the cycle.
    with _timed(timing, "lesson_resolution"):
        try:
            from adaptive_apex.testing.lesson_resolution import append_resolutions
            row["lesson_resolution"] = append_resolutions(str(REPO), on)
        except Exception as exc:                               # noqa: BLE001
            row["lesson_resolution"] = {"error": str(exc)[:200]}
    # F57 (2026-10-09, fault CL-164): proxy fidelity, SHADOW. Each declared
    # research proxy is replayed through the real paper engine beside its
    # trade route and written to `data/tester/proxy_fidelity.jsonl`; nothing
    # reads that store to decide (ruling R-F57-1 holds the scoring series).
    # The trade route is fetched at most once per cycle day. Guarded: the
    # shadow never breaks the cycle, and a failure rides on the row.
    with _timed(timing, "proxy_fidelity"):
        try:
            from scripts.measure_proxy_fidelity import measure_registry
            row["proxy_fidelity"] = measure_registry(on)
        except Exception as exc:                               # noqa: BLE001
            row["proxy_fidelity"] = {"error": f"{type(exc).__name__}: "
                                              f"{str(exc)[:200]}"}
    # F16 (2026-11-02, fault CL-480): the holder restatement reading, SHADOW.
    # Every registered holder leg's forward record (first-consumed returns,
    # every recorded T0 signal) against today's cache, and its history anchor
    # located by year (`adaptive_apex/testing/holder_restatement.py`). Written
    # to `data/tester/holder_restatements.jsonl` only when a reading changes;
    # decides nothing (ruling 643 (1): a pass's later life is the forward
    # stage's monitoring). Guarded: the shadow never breaks the cycle.
    with _timed(timing, "holder_restatement"):
        try:
            from adaptive_apex.testing.holder_restatement import measure as _hr_measure
            row["holder_restatement"] = _hr_measure(str(REPO), on)
        except Exception as exc:                               # noqa: BLE001
            row["holder_restatement"] = {"error": f"{type(exc).__name__}: "
                                                  f"{str(exc)[:200]}"}
    # F11 / CL-04 (2026-11-16, R-CL04-1 RULED A): the regime-sizing candidates,
    # SHADOW. Beside each strategy's T1 paper return, what the frozen tiers and
    # inverse vol WOULD have made, written to `data/tester/regime_sizing_shadow.jsonl`
    # (`adaptive_apex/testing/regime_sizing_shadow.py`); decides nothing. It is
    # CL-719's lateness check on forward P&L and counts the re-ask trigger.
    # Guarded: the shadow never breaks the cycle.
    with _timed(timing, "regime_sizing_shadow"):
        try:
            from adaptive_apex.testing.regime_sizing_shadow import measure as _rs_measure
            row["regime_sizing_shadow"] = _rs_measure(str(REPO), on)
        except Exception as exc:                               # noqa: BLE001
            row["regime_sizing_shadow"] = {"error": f"{type(exc).__name__}: "
                                                    f"{str(exc)[:200]}"}
    # F14: stamped before the row is written, so a stamp failure can be
    # carried ON the row rather than discovered nowhere.
    if recorded_at:
        err = _stamp_cycle(on, recorded_at)
        if err:
            row["stamp_error"] = err
    if _TIMING_CLOCK:
        timing["cycle"] = {"scheduled": _SCHEDULED, "start": round(cycle_start, 3),
                           "end": round(_TIMING_CLOCK(), 3)}
        if _TAIL:
            timing["previous_cycle_tail"] = dict(_TAIL)
            _TAIL.clear()
        row["timing"] = timing
    _progress(row)
    # The L emitter (charter D2/D3, ledger addendum 269): one emit per loop
    # pass at the collection point. Guarded — reporting never breaks the
    # cycle, and an absent charter repo is simply no emit.
    with _timed(_TAIL, "receipt_events"):
        try:
            # G-03A: chain receipts for any new events BEFORE the emit reads
            # the chain — receipts precede consequences. Guarded like the
            # emit: a chain problem never breaks the cycle, it discloses in
            # the next verify.
            import receipt_events
            receipt_events.run(os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))))
        except Exception:
            pass
    with _timed(_TAIL, "l_render"):
        try:
            from adaptive_apex.reporting.l_emitter import render_l
            render_l()
        except Exception:
            pass
    return row


def main(reach_root: Optional[str] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True,
                    help="ISO data date for the first cycle")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=3600)
    args = ap.parse_args()

    on = args.run_on
    # RUNTIME REACH (R-9, overturned 2026-10-06): what this standing entry
    # point actually EXECUTES, per cycle. -1.4% measured, FAIL-OPEN — a
    # watcher fault cannot stop this loop.
    # RUNTIME REACH is OPT-IN BY THE CALLER, and that is a regression fix.
    # The watcher was armed unconditionally inside main(), and
    # tests/test_activity_stamps.py calls main() directly - so the flush
    # tried to write the LIVE health store from a test and the I02 boundary
    # guard recorded it at teardown. `cycle_done` swallows the refusal, which
    # is exactly the shape tests/test_health_write_boundary.py warns about:
    # *"Much of the estate guards its writes with a bare except. The refusal
    # must not vanish with the exception."* So the root is passed by the
    # entry point instead of sniffed for pytest: None means record nothing.
    _reach = bool(reach_root)
    if _reach:
        from adaptive_apex.health.runtime_reach import arm, cycle_done
        arm("tester", f"tester-{int(time.time())}")
    # F132: the station timing's clock, the runner's scheduling only; see
    # `_TIMING_CLOCK`. Armed by a continuous run, so a single `--run-on` pass
    # and every test that drives `main` write the row they always wrote.
    global _TIMING_CLOCK, _SCHEDULED, _CYCLE_NOW
    if args.continuous:
        _TIMING_CLOCK = time.time
    while True:
        # ONE clock read per cycle, here and nowhere else (F14). `one_cycle`
        # and every module it calls stay clock-free, which is why the stamp has
        # to be supplied rather than filled.
        # CL-557: the same read, as UTC, is the bar refresher's instant.
        _now = _dt.datetime.now(_dt.timezone.utc)
        _CYCLE_NOW = _now
        recorded_at = _now.astimezone().replace(
            tzinfo=None, microsecond=0).isoformat(timespec="seconds")
        try:
            row = one_cycle(on, recorded_at=recorded_at)
        finally:
            # held for one cycle only, so no later caller of `one_cycle` in
            # this process (a test) inherits an instant and asks a vendor
            _CYCLE_NOW = None
        if _reach:
            cycle_done(on, reach_root)
        print(json.dumps({k: row[k] for k in
                          ("cycle_on", "intake", "t0_rc", "t1_rc")},
                         ensure_ascii=False))
        if not args.continuous:
            return 0
        _SCHEDULED = round(time.time() + args.interval_seconds, 3)
        time.sleep(args.interval_seconds)
        # Scheduling clock, runner-side only (loop_background's pattern):
        # advance the data date when the calendar does.
        on = _dt.date.today().isoformat()


from adaptive_apex.health import HEALTH_DATA_DIR
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("tester", __file__)
    raise SystemExit(main(reach_root=HEALTH_DATA_DIR))
