"""T1 re-entry: the admission record a CL-520 re-run writes, the check
T1's intake makes against it, and the one reader that lets every
forward-stage consumer see a re-entrant's judged row.

F153 / CL-520. Hussain, in the assistant session (ledger note under addendum
1155, "yes"): *"A row that failed on the a-priori delay and passes its
counted re-check under the derived bound re-enters forward paper through its
OWN admission record, which T1's intake reads and verifies; the row's verdict
of record stays FAILED. This widens T1 intake's authority to admit such a
row, and only such a row."* And earlier (note under addendum 1148): *"my
point wasn't re entry for all failed strategies but ones which failed
because of the delay we dont actually have"*.

THE GAP, NAMED (R3). Intake admits only what the passes ledger says PASSED
(`intake.verify`, the ledger the authority since 2026-09-18), and 642's
clamp keeps a re-run of a failed cell out of that ledger for good. So the
ruled route had no door: a cell that failed only because it was priced on a
delay the estate does not have could never reach forward paper, where the
ruling sends it to prove itself.

WHAT THIS DOES THAT NO CHECK REQUIRES
====================================
* **The verdict of record never moves.** The re-run's row goes to the
  FAILURES ledger (`final_pass` False, clamped) and the original's first row
  is untouched; the admission is a separate record that says so in its own
  field. Nothing here writes either ledger.
* **The door re-derives every claim the record makes from the ledgers**
  (`verify`): the original failed FIRST, on the a-priori bound; the re-run
  read the SAME bytes (F29's consumed digest), was the counted
  `BOUND_REJUDGE` look, was priced on a measured or derived figure, and
  computed a pass that the clamp lowered; its id is a registered spawn in the
  pool (counted); family, instrument, interval and judged object agree. A
  record that disagrees with the ledgers in any of these halts, quoted.
* **A re-entrant is labelled where it lands**: its registry row's
  `scorecard_status` is `REENTRY_STATUS`, never "passed", so every reader that
  asks "did this pass creation?" still hears no.
* **Forward readers see its judged row** (`creation_rows`): R-CL-16's stop-out
  limit, the F28 break-even, the F25 creation score and the delay wait are
  read from the passes ledger by id; a re-entrant's row is in the failures
  ledger, so without this every one of them would read the re-entrant as
  ABSENT, and the forward judge would trade it with no stop-out at all.

Pure apart from the two small file readers at the bottom; dates threaded; no
clock.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

VERSION = "t1-reentry-1"
RULING = "CL-520 (notes under ledger addenda 1148 and 1155)"
#: The admission store, append-only, written by `scripts/run_bound_rejudge.py`.
STORE = ("data", "loop_state", "bg_t1_reentry.jsonl")
KIND = "T1_REENTRY"
#: The registry status a re-entrant carries. Never "passed": its verdict of
#: record is FAILED, and readers that count creation passes must not count it.
REENTRY_STATUS = "reentered (verdict of record FAILED, CL-520)"
VERDICT_OF_RECORD = "FAILED"


class ReentryRefused(Exception):
    """The admission record disagrees with the ledgers. Nothing enters."""


def _first_row(rows: Iterable[Mapping], sid: str) -> Optional[Mapping]:
    for r in rows:
        if str(r.get("strategy_id")) == str(sid):
            return r
    return None


def _digest(row: Mapping) -> Optional[str]:
    return (((row.get("data") or {}).get("consumed") or {}).get("digest")
            if isinstance(row.get("data"), Mapping) else None)


def admission_record(*, rerun_row: Mapping, original_row: Mapping, key: str,
                     run_on: str, figure: Mapping) -> dict:
    """The record the runner appends for a re-run that computed a pass."""
    from adaptive_apex.research import rejudge_bound as rb
    plan = rb._plan(rerun_row)
    oplan = rb._plan(original_row)
    return {
        "kind": KIND, "version": VERSION, "ruling": RULING,
        "strategy_id": rerun_row.get("strategy_id"),
        "rejudge_of": original_row.get("strategy_id"),
        "rejudge_key": key, "run_on": run_on,
        "family": rerun_row.get("family"), "instrument": rerun_row.get("instrument"),
        "interval": rerun_row.get("interval"),
        "batch_id": rerun_row.get("batch_id"),
        "verdict_of_record": VERDICT_OF_RECORD, "computed_pass": True,
        "consumed_digest": _digest(rerun_row),
        "before": {"latency_s": oplan.get("latency_s"),
                   "latency_basis": str(oplan.get("latency_basis") or "")[:300]},
        "after": {"latency_s": plan.get("latency_s"),
                  "latency_basis": str(plan.get("latency_basis") or "")[:300]},
        "figure": dict(figure),
        "stays_out_of": "the passes ledger: a re-entrant is not a creation pass "
                        "and reaches T2 and live only through their own gates",
    }


def verify(adm: Mapping, *, passes: Sequence[Mapping], failures: Sequence[Mapping],
           pool_path, verified_on: str):
    """The admission record against the ledgers; an `intake.VerifiedStrategy`
    or `ReentryRefused` naming the first disagreement."""
    from adaptive_apex.research import holdout_discipline as hd
    from adaptive_apex.research import rejudge_bound as rb
    from adaptive_apex.testing import intake as it
    from adaptive_apex.testing.averaged_position import is_station_object

    sid = str(adm.get("strategy_id") or "")
    orig = str(adm.get("rejudge_of") or "")

    def no(why):
        raise ReentryRefused(f"{sid or '?'} (re-run of {orig or '?'}): {why}")

    if adm.get("kind") != KIND or not sid or not orig:
        no(f"not a {KIND} admission record with both ids")
    if any(str(r.get("strategy_id")) in (sid, orig) for r in passes):
        no("one of the two ids is on the passes ledger; a re-entrant is a FAILED "
           "cell by definition and a passed one never re-enters")
    o = _first_row(failures, orig)
    if o is None:
        no("the original has no row on the failures ledger")
    if bool(o.get("final_pass")):
        no("the original's verdict of record is not a FAIL")
    if not (rb.basis_kind(rb._plan(o).get("latency_basis")) == rb.A_PRIORI):
        no("the original was not priced on the a-priori delay bound, so it did "
           "not fail on a delay the estate does not have (the ruling's scope)")
    r = _first_row(failures, sid)
    if r is None:
        no("the re-run has no row on the failures ledger")
    d = r.get("holdout_discipline") or {}
    if not isinstance(d, Mapping) or d.get("decision") != hd.BOUND_REJUDGE:
        no(f"the re-run's holdout decision is {d.get('decision') if isinstance(d, Mapping) else d!r}, "
           f"not the counted {hd.BOUND_REJUDGE}")
    if bool(r.get("final_pass")):
        no("the re-run row claims a final pass; 642's clamp must have kept it failed")
    if hd.computed_final(r) is not True:
        no("the re-run did not compute a pass under the new delay")
    if rb.basis_kind(rb._plan(r).get("latency_basis")) == rb.A_PRIORI:
        no("the re-run was priced on the a-priori bound again, so nothing was re-checked")
    if not _digest(o) or _digest(o) != _digest(r) or adm.get("consumed_digest") != _digest(r):
        no(f"the re-run did not read the original's consumed bytes "
           f"({_digest(o)} vs {_digest(r)}, record {adm.get('consumed_digest')})")
    for f in ("family", "instrument", "interval"):
        vals = {str(x.get(f) or "") for x in (adm, o, r)}
        if len(vals) != 1:
            no(f"{f} disagrees across the record and the two rows: {sorted(vals)}")
    ro, oo = r.get("judged_object"), o.get("judged_object")
    same = (ro.get("members") == oo.get("members")
            if is_station_object(ro) and is_station_object(oo) else ro == oo)
    if not same:
        no("the re-run judged another object than the original")
    try:
        spec = it.spec_hash_from_pool(pool_path, sid)
    except it.IntakeHalted as exc:
        no(f"the re-run is not a registered (counted) spawn: {exc}")
    obj = r.get("judged_object")
    # CL-1130: a re-run row's bar size from its one owner; an undeclared one
    # is refused here, never stepped as daily.
    try:
        _iv, _ = it.declared_interval(r, dated_by="run_on",
                                      spawn_bar=it.spawn_bar_sizes(pool_path).get(sid))
    except it.UndeclaredInterval as exc:
        no(str(exc))
    # F312 / CL-1365: the three rows above are one loop's; the re-run's spawn row is
    # the witness none of them wrote, read by intake's one compare.
    _wrong = it.identity_disagreements(r, it.spawn_identity(pool_path, sid), interval=_iv)
    if _wrong:
        no("the re-run row describes another strategy than its spawn record (CL-1365): "
           + "; ".join(_wrong))
    return it.VerifiedStrategy(
        strategy_id=sid, family=str(r.get("family") or ""),
        instrument=str(r.get("instrument") or ""), spec_hash=spec,
        scorecard_status=REENTRY_STATUS, verified_on=verified_on,
        source_batch=str(r.get("batch_id") or ""),
        interval=_iv,
        instruments=tuple(r.get("instruments") or ()),
        judged_object=(dict(obj) if is_station_object(obj) else None))


def creation_rows(passes: Sequence[Mapping], failures: Sequence[Mapping],
                  admissions: Sequence[Mapping]) -> List[dict]:
    """The passes ledger's rows, then each admitted re-entrant's re-run row,
    tagged `admission` so a reader can tell them apart. The one answer to "the
    row creation judged this strategy on" for the forward stages."""
    out = [dict(p) for p in passes]
    have = {str(p.get("strategy_id")) for p in passes}
    for a in admissions:
        sid = str(a.get("strategy_id") or "")
        if a.get("kind") != KIND or not sid or sid in have:
            continue
        r = _first_row(failures, sid)
        if r is not None:
            out.append({**r, "admission": {"kind": KIND, "rejudge_of": a.get("rejudge_of"),
                                           "verdict_of_record": VERDICT_OF_RECORD}})
            have.add(sid)
    return out


def _jsonl(p: Path) -> List[dict]:
    """A row store through the estate's one crash-tolerant reader (CL-544)."""
    from adaptive_apex.governance import jsonl_rows
    return jsonl_rows.rows(p)


def admissions(root) -> List[dict]:
    return _jsonl(Path(root).joinpath(*STORE))


def creation_rows_at(root) -> List[dict]:
    """`creation_rows` over the live stores under `root`. A root with no
    admission store returns the passes ledger exactly as before."""
    root = Path(root)
    ls = root / "data" / "loop_state"
    passes = _jsonl(ls / "bg_passes.jsonl")
    adm = admissions(root)
    if not adm:
        return passes
    return creation_rows(passes, _jsonl(ls / "bg_failures.jsonl"), adm)


def reentrant_row(root, strategy_id: str) -> Optional[dict]:
    """One admitted re-entrant's judged row, or None. Reads nothing past the
    admission store when that store is absent or does not name the id, so a
    caller that already looked in the passes ledger pays nothing extra."""
    adm = [a for a in admissions(root) if str(a.get("strategy_id")) == str(strategy_id)]
    if not adm:
        return None
    fails = _jsonl(Path(root) / "data" / "loop_state" / "bg_failures.jsonl")
    rows = creation_rows([], fails, adm)
    return rows[0] if rows else None


def intake(root, *, known: set, registry_path, pool_path, on: str) -> dict:
    """T1 intake's re-entry sweep: every admission record not yet in the
    registry, VERIFIED against the ledgers (`verify`), held where the forward
    stage's own holds say so (`forward_holds.hold_reason`: void, station
    unreproducible, screening), and admitted by `intake.admit` with
    `REENTRY_STATUS`. Returns {"admitted", "refused", "waiting"}; a refusal is
    re-asked every sweep, like an intake halt, because the ledgers may yet
    agree. `known` is the caller's set of registered ids and is extended."""
    from adaptive_apex.testing import forward_holds as fh
    from adaptive_apex.testing.intake import admit
    out = {"admitted": [], "refused": [], "waiting": []}
    adm = admissions(root)
    if not adm:
        return out
    ls = Path(root) / "data" / "loop_state"
    passes, fails = _jsonl(ls / "bg_passes.jsonl"), _jsonl(ls / "bg_failures.jsonl")
    for a in adm:
        sid = str(a.get("strategy_id") or "")
        if not sid or sid in known:
            continue
        try:
            strategy = verify(a, passes=passes, failures=fails, pool_path=pool_path,
                              verified_on=on)
        except ReentryRefused as exc:
            out["refused"].append(str(exc)[:400])
            continue
        row = _first_row(fails, sid) or {}
        hold = fh.hold_reason(dict(row), root=str(root))
        if hold:
            out["waiting"].append(hold)
            continue
        if admit(registry_path, strategy):
            out["admitted"].append(sid)
            known.add(sid)
    return out
