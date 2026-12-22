"""The PHASE LEDGER — every registered look indexed by its RUN date, its stream
snapshot kept, continued by a nightly job, and the phase-end BHY written at the
quarter boundary. RECORD-ONLY.

F08 / CL-77, R-CL77-2 W1b, built PROVISIONAL (research/R-CL77-2-hunt-wiring-
four-steps.md sections 3, 7 and 9; the replication GREEN at fresh seeds is
the note's section 9 and its gate's record). This module writes only the live
stores under the loop's state folder, never a gate record.

THE GAP (R3), NAMED BEFORE THE BUILD
====================================
CL-77 component (5), ruled 2026-10-07 (note under addendum 481): *"every look's
p-value logged and BHY over the vector at phase end"*. `look_ledger.
phase_end_control` computes it and `screen_core.continued_p` / `top_up` give a
look a p fine enough for BHY to discover at the phase's m (R-CL77-1 O2c, ruled
"yes", addendum 1642). NOTHING CALLED THEM: the sweep wrote the 999-draw p into
the pool and nothing else, so (i) a 999-draw p cannot fall below 1/1000 while
the lone-discovery bar at the Q4 m is about 2e-7, and the control over the pool
can discover nothing (R-CL77-2 section 5: power 0.000); (ii) the pool's rows
carry the cell's DATA date in continuous mode, so a phase keyed off them mixes
two quarters (section 1, the data-date plant); and (iii) no record of the phase
end was ever written. What the estate did in the gap: each look judged alone at
its 5%, and the ruled phase-wide count never made.

THE MECHANISM
=============
* `record_look` — the sweep's registered look, every one, appends ONE index row
  (`INDEX_BASENAME`) keyed by its RUN date's phase (`phase_calendar.phase_of`),
  with its 999-draw p and its phase p. A refused look is indexed with no p: it
  counts in m and can never be a discovery (`look_ledger`'s own rule). A look
  whose stream capped (999-draw p <= 0.010: fewer than h exceedances) has its
  generator state and frame SNAPSHOT to `SNAPSHOT_DIR/<phase>/<trial>.npz`, so
  the continuation is the same stream, never a re-read of restated bytes.
* `continue_pending` — the nightly job's work: each capped snapshot of a phase
  continued toward a cap under a draw budget. Deterministic: the budget is in
  DRAWS, not seconds, and the looks are taken in index order.
* `close_phase` — at the boundary: every still-capped look topped up to
  `look_ledger.draws_needed(m)`, BHY over all m looks, the record written to
  `CONTROL_BASENAME` beside the per-look 5% passes (what the sweep spawned on)
  and the judge's weekly BHY promotions (`bg_batch_control.jsonl`) closed in
  the phase. A lost snapshot enters at its CAPPED p (the conservative side) and
  is named. One close per phase; a second is refused.

WHAT IT DOES THAT NO CHECK REQUIRES: it writes, each quarter, the comparison no
store could make: which of the phase's spawns a phase-wide control would keep,
against the judge's weekly promotions. That is the before-and-after a later
ruling on whether BHY should GATE anything needs. It changes no spawn and no
promotion.

PROVISIONAL DEFAULTS (R-CL77-2 section 4, "The ask"): the continuation is ON in
the nightly job; the phase is the RUN-date calendar quarter
(`phase_calendar.PHASE_BASIS`, itself chosen a priori and unruled); the job's
budget is REPORTED, not enforced, unless the caller passes one.

DETERMINISM (S8): no clock, no unseeded randomness. Dates are parameters; every
draw comes from the look's own seeded stream.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from pathlib import Path
from typing import Iterable, List, Optional

import numpy as np

from adaptive_apex.governance import jsonl_rows as _jsonl_rows
from adaptive_apex.governance.locked_append import append_line
from adaptive_apex.prospecting.phase_calendar import PHASE_BASIS, phase_of
from adaptive_apex.research import look_ledger as LL
from adaptive_apex.research import screen_core as SC
from adaptive_apex.runtime import durable_replace

INDEX_BASENAME = "phase_looks.jsonl"
SNAPSHOT_DIR = "phase_snapshots"
CONTROL_BASENAME = "phase_end_control.jsonl"
CONTINUATION_BASENAME = "phase_continuation.jsonl"
#: `batch_control.CONTROL_BASENAME`, read for the judge's promotions.
JUDGE_CONTROL_BASENAME = "bg_batch_control.jsonl"

PROCEDURE = ("BHY (Benjamini & Yekutieli 2001, Thm 1.3) over every look of the "
             "RUN-date phase, capped looks topped up to look_ledger.draws_needed(m); "
             "RECORD-ONLY (R-CL77-2 W1b, PROVISIONAL)")

_SCALARS = ("p_value", "draws", "exceedances", "cap", "capped", "first", "h",
            "statistic", "seed", "null_model", "block", "observed",
            "topped_up_from")


class PhaseLedgerMisuse(Exception):
    """The ledger was asked for something it cannot honestly record."""


# --------------------------------------------------------------- snapshots

def _snapshot_name(trial_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", trial_id)[:120]
    tag = hashlib.sha256(trial_id.encode("utf-8")).hexdigest()[:10]
    return f"{safe}-{tag}.npz"


def snapshot_path(state_dir, phase: str, trial_id: str) -> Path:
    return Path(state_dir) / SNAPSHOT_DIR / phase / _snapshot_name(trial_id)


def save_snapshot(state_dir, phase: str, trial_id: str, ph: "SC.PhaseP") -> Path:
    """The PhaseP, whole, float64 exact: its scalars and generator state as
    JSON, its frame as arrays. Written kill-safe (`durable_replace`)."""
    meta = {k: getattr(ph, k) for k in _SCALARS}
    meta["state"] = ph.state
    meta["trial_id"] = trial_id
    arrays = {"meta": np.array(json.dumps(meta, sort_keys=True))}
    if ph.returns is not None:
        arrays["returns"] = np.asarray(ph.returns, dtype=np.float64)
    if ph.positions is not None:
        arrays["positions"] = np.asarray(ph.positions, dtype=np.float64)
    buf = io.BytesIO()
    np.savez_compressed(buf, **arrays)
    path = snapshot_path(state_dir, phase, trial_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    durable_replace.write_bytes(path, buf.getvalue())
    return path


def load_snapshot(state_dir, phase: str, trial_id: str) -> "SC.PhaseP":
    """The look's newest PhaseP. FileNotFoundError when it is lost."""
    data = durable_replace.read_shared_bytes(str(snapshot_path(state_dir, phase, trial_id)))
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        returns = np.array(z["returns"]) if "returns" in z.files else None
        positions = np.array(z["positions"]) if "positions" in z.files else None
    if meta.get("trial_id") != trial_id:
        raise PhaseLedgerMisuse(f"{trial_id}: the snapshot names {meta.get('trial_id')!r}")
    kw = {k: meta[k] for k in _SCALARS}
    return SC.PhaseP(state=meta["state"], returns=returns, positions=positions, **kw)


# --------------------------------------------------------------- the index

def record_look(state_dir, *, trial_id: str, run_on: str, phase: Optional["SC.PhaseP"],
                p999: Optional[float], shape: str = "", instrument: str = "") -> dict:
    """Index one registered look under its RUN date's phase, snapshotting a
    capped stream first. `phase` None (a refused look) indexes the look with no
    p: it counts in m. Returns the row written."""
    if not (trial_id or "").strip():
        raise PhaseLedgerMisuse("a look with no trial id is an uncounted look")
    key = phase_of(run_on)
    row = {"trial_id": trial_id, "run_on": run_on, "phase": key,
           "p999": p999, "phase_p": None, "draws": None, "exceedances": None,
           "capped": False, "snapshotted": False, "shape": shape,
           "instrument": instrument, "statistic": None, "seed": None,
           "basis": PHASE_BASIS}
    if phase is not None:
        row.update(phase_p=phase.p_value, draws=phase.draws,
                   exceedances=phase.exceedances, capped=bool(phase.capped),
                   statistic=phase.statistic, seed=phase.seed)
        if phase.capped:
            try:
                save_snapshot(state_dir, key, trial_id, phase)
                row["snapshotted"] = True
            except OSError as exc:   # the look still counts, at its capped p
                row["snapshot_error"] = f"{type(exc).__name__}: {exc}"[:300]
    append_line(Path(state_dir) / INDEX_BASENAME, json.dumps(row, sort_keys=True))
    return row


def _rows(path: Path) -> List[dict]:
    """The store's rows through the estate's guarded reader (CL-544): a NUL
    tail or a torn line is skipped and named there, never raised here."""
    return [r for r in _jsonl_rows.read_rows(path).rows if isinstance(r, dict)]


def looks_of(state_dir, phase: str) -> List[dict]:
    """The phase's index rows, in the order written, one per trial id (the
    first row a trial wrote; a repeat is never a second look)."""
    seen, out = set(), []
    for r in _rows(Path(state_dir) / INDEX_BASENAME):
        if r.get("phase") != phase or r.get("trial_id") in seen:
            continue
        seen.add(r.get("trial_id"))
        out.append(r)
    return out


def closed_phases(state_dir) -> dict:
    """{phase: its close record}."""
    return {r["phase"]: r for r in _rows(Path(state_dir) / CONTROL_BASENAME)
            if r.get("kind") == "phase_end" and r.get("phase")}


def open_phases(state_dir, *, before: str) -> List[str]:
    """Phases of the index strictly before `before`'s phase that have no close
    record: a missed boundary day closes on the next run, never never."""
    now = phase_of(before)
    done = closed_phases(state_dir)
    ph = {r.get("phase") for r in _rows(Path(state_dir) / INDEX_BASENAME)}
    return sorted(p for p in ph if p and p < now and p not in done)


# --------------------------------------------------------------- the job

def continue_pending(state_dir, phase: str, *, cap: int,
                     budget_draws: Optional[int] = None) -> dict:
    """Continue each capped snapshot of `phase` toward `cap`, in index order,
    spending at most `budget_draws` draws (None: no bound, the spend reported).
    A stream resumed in steps equals the stream run straight (`top_up`)."""
    spent, continued, stopped, still, lost = 0, [], [], [], []
    for r in looks_of(state_dir, phase):
        if not r.get("capped"):
            continue
        tid = r["trial_id"]
        if not r.get("snapshotted"):
            lost.append(tid)
            continue
        try:
            ph = load_snapshot(state_dir, phase, tid)
        except (OSError, ValueError, KeyError, PhaseLedgerMisuse):
            lost.append(tid)
            continue
        if not ph.capped:
            continue
        target = cap
        if budget_draws is not None:
            target = min(cap, ph.draws + max(budget_draws - spent, 0))
        if target > ph.cap:
            new = SC.top_up(ph, to_cap=target)
            spent += new.draws - ph.draws
            save_snapshot(state_dir, phase, tid, new)
            continued.append(tid)
            ph = new
            if not ph.capped:
                stopped.append(tid)
        if ph.capped:
            still.append(tid)
    return {"phase": phase, "cap": int(cap), "budget_draws": budget_draws,
            "draws_spent": spent, "continued": continued, "stopped": stopped,
            "still_capped": still, "lost": lost}


def _judge_promotions(state_dir, phase: str) -> List[str]:
    out = []
    for r in _rows(Path(state_dir) / JUDGE_CONTROL_BASENAME):
        if r.get("kind") == "quarantine" or "promoted" not in r:
            continue
        on = r.get("closed_on")
        if isinstance(on, str) and phase_of(on) == phase:
            out.extend(r.get("promoted") or [])
    return out


def close_phase(state_dir, phase: str, *, closed_on: str,
                per_look_level: float = SC.FALSE_PASS_LEVEL) -> dict:
    """Top every capped look up to `draws_needed(m)`, run BHY over the phase's
    m looks, and append the record. Refuses an empty phase and a second close."""
    if phase in closed_phases(state_dir):
        raise PhaseLedgerMisuse(f"phase {phase} is already closed: the record is append-only")
    if phase_of(closed_on) <= phase:
        raise PhaseLedgerMisuse(f"phase {phase} cannot close on {closed_on}: it has not ended")
    rows = looks_of(state_dir, phase)
    if not rows:
        raise PhaseLedgerMisuse(f"phase {phase}: no looks indexed, so no family to control")
    m = len(rows)
    need = LL.draws_needed(m)
    looks, phase_p, topped, lost = [], {}, [], []
    for r in rows:
        tid = r["trial_id"]
        p = r.get("phase_p")
        if r.get("p999") is None or p is None:
            p = None
        elif r.get("capped"):
            try:
                if not r.get("snapshotted"):
                    raise FileNotFoundError("never snapshotted")
                ph = load_snapshot(state_dir, phase, tid)
                if ph.capped and ph.cap < need:
                    ph = SC.top_up(ph, to_cap=need)
                    save_snapshot(state_dir, phase, tid, ph)
                    topped.append(tid)
                p = ph.p_value
            except (OSError, ValueError, KeyError, PhaseLedgerMisuse, SC.ScreenRefused):
                lost.append(tid)        # its capped p, the conservative side
        looks.append(LL.Look(trial_id=tid, p_value=p, shape=r.get("shape", ""),
                             instrument=r.get("instrument", "")))
        phase_p[tid] = p
    ctl = LL.phase_end_control(looks, phase=phase)
    rec = {
        "kind": "phase_end", "phase": phase, "closed_on": closed_on,
        "procedure": PROCEDURE, "q": ctl.q, "m": ctl.m, "m_unscored": ctl.m_unscored,
        "c_m": ctl.c_m, "draws_needed": need, "p_threshold": ctl.threshold,
        "discoveries": list(ctl.discoveries), "bh_reading": list(ctl.bh_discoveries),
        "per_look_passes": [r["trial_id"] for r in rows
                            if r.get("p999") is not None and r["p999"] <= per_look_level],
        "judge_promotions": _judge_promotions(state_dir, phase),
        "topped_up": topped, "lost_snapshots": lost, "phase_p": phase_p,
        "record_only": True, "phase_basis": PHASE_BASIS,
        "ruling": "CL-77 (5) note under addendum 481; R-CL77-1 O2c addendum 1642; "
                  "R-CL77-2 W1b PROVISIONAL",
        "summary": ctl.summary(),
    }
    append_line(Path(state_dir) / CONTROL_BASENAME, json.dumps(rec, sort_keys=True))
    return rec


def pro_rata_m(state_dir, on: str) -> int:
    """The current phase's looks so far, carried to the quarter's length
    (`continuation_cap`'s forecast). Derived from the index and `on` alone."""
    import datetime as _dt
    ph = phase_of(on)
    n = len(looks_of(state_dir, ph))
    y, q = int(ph[:4]), int(ph[-1])
    start = _dt.date(y, 3 * q - 2, 1)
    end = _dt.date(y + (q == 4), 1 if q == 4 else 3 * q + 1, 1)
    day = _dt.date.fromisoformat(on[:10])
    elapsed = (day - start).days + 1
    return int(-(-n * (end - start).days // max(elapsed, 1)))


def last_phase_m(state_dir) -> int:
    done = closed_phases(state_dir)
    return int(done[max(done)]["m"]) if done else 0


def nightly(state_dir, *, on: str, budget_draws: Optional[int] = None) -> dict:
    """The job: close every ended phase still open, then continue the current
    phase toward `look_ledger.continuation_cap`. Returns its report row."""
    closes = [close_phase(state_dir, p, closed_on=on)["summary"]
              for p in open_phases(state_dir, before=on)]
    cur = phase_of(on)
    m_last, m_pro = last_phase_m(state_dir), pro_rata_m(state_dir, on)
    report = {"on": on, "phase": cur, "closed": closes,
              "last_phase_m": m_last, "pro_rata_m": m_pro}
    if max(m_last, m_pro) >= 1:
        cap = LL.continuation_cap(m_last, m_pro)
        report.update(continue_pending(state_dir, cur, cap=cap, budget_draws=budget_draws))
    else:
        report["note"] = "no looks indexed and no closed phase: nothing to size a cap on"
    return report
