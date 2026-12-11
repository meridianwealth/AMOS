"""CL-827 (F09) — a judged verdict that can be REPLAYED from its own row, and
a disagreement ATTRIBUTED to data, input or code.

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL827-judged-row-replay.md
§4). The judged row named the bytes it stood on (`data`, F29) and the run that
wrote it (`record.run_id`, CL-69), and nothing else the judge took. Its other
inputs were not on the row in any form: the fill plan, the trips, the
candidate, the labels and their labeller, the charge, whether a fold selection
was supplied. Nor did anything perform the join from the row to the code that
judged it (`record.run_id` -> the journal's `run_start.code` -> the release).
So AZN.US stoch_rsi (S-BG-22042) re-judged FAILED on byte-identical rows, and
the re-judge had to record it unexplained (R-F12-station-four-step §12).
Measured 2026-11-19 (§2 of the note): on its own release r20261028-c10a975 the
row reproduces to the last digit, and on today's code it passes without a fill
plan and fails with one. The cause was an INPUT, a fill plan the original call
never took, and the row could not say so.

WHAT THIS DOES.
* `inputs_block(...)` is the judge's INPUTS MANIFEST, written on every judged
  row by `loop_background.judge_survivor`. Each argument the judge takes that
  can move a door is named with its value, or its digest where it is series-
  sized (labels, the fill plan). An argument that was NOT supplied is
  recorded as not supplied, with what the judge does then. A pre-ruling call
  and a default are different facts. `MANIFEST` plus `EXEMPT` must equal the
  judge's signature, and a test walks it, so a new argument cannot join the
  judge unrecorded (pre-mortem 1).
* `code_of(row, events)` performs the join. A release run resolves to its
  release id and commit. A working-tree run's journal carries the digest of
  ONE file, which names no commit, and reads UNATTRIBUTED. Nothing is
  guessed.
* `attribute(...)` is the ladder, one factor moved per arm. Delta debugging's
  precondition (Zeller: *"assumes that the function under test is
  deterministic"*) is checked FIRST:
    1. the data digest must equal the row's, else DATA;
    2. recorded code + recorded inputs must reproduce, else NONDETERMINISTIC
       (or UNREPLAYABLE where the code is not on disk);
    3. today's code + recorded inputs: a difference is CODE;
    4. today's code + today's inputs: a difference from 3 is INPUT, naming the
       inputs whose identity moved;
    5. where today's inputs differ from the recorded ones in MORE than one
       field, INPUT names them JOINTLY (`joint`: True). Splitting a joint
       move one factor at a time under interacting factors is unsourced
       (graded E, note §8), so it is reported, never assigned. (With
       two-state verdicts the ladder always ends at REPRODUCES, CODE or
       INPUT; a verdict-level "interaction" cannot arise, so none is
       claimed.)

RECORDED, NEVER GATING. `final` reads none of this. The block is identity and
the ladder is a read-only diagnosis; the arms run in the re-judge's sandbox
and write fence (`scripts/replay_judged_row.py`).

WHY CODE IS NOT A KEY ON THE ROW. Addendum 859 (F107): identity per RUN,
never on the row. The journal's `run_start` already names the release per
run, and this module joins it. Inputs differ row by row within one run, so
they belong to the row: PROV-DM's *"Usage is the beginning of utilizing an
entity by an activity"*, where the activity is one judgement.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from typing import Dict, Iterable, List, Mapping, Optional

SCHEMA = 1

#: Every judge argument the manifest names, with what it can move.
MANIFEST = {
    "labels": "the regime filter on scored dates; the sweep and holdout windows",
    "cost": "every net return the doors read",
    "trips": "the cost-speed door's turnover",
    "candidate": "the cited grid point (and the plateau's centre)",
    "interval": "the bar size",
    "bars_per_year": "annualisation in the kill criteria",
    "capture_per_trip_bps": "the toll and capture readings",
    "cost_basis": "the cost's stated basis (identity of the figure charged)",
    "prior_judgements": "the shadow selection-overfit block's re-read count",
    "discipline": "642's floor and 643's counted retries (reaches final)",
    "cross_rule": "KC4's cross-rule bar",
    "prior_rows": "the data block's other-vintage count",
    "judged_object": "candidate or station",
    "fill_plan": "the price every decision is scored at (CL-476)",
    "fold_select": "the sample-size door's walk-forward reading (CL-697)",
    "order_charge": "the station's per-order charge (CL-361 (a+))",
    "reservation": "the holdout boundary every door cuts at, located by its "
                   "date (F62 / CL-1269, addendum 1743)",
}

#: Judge arguments that are NOT in the manifest, each with where the row
#: already records it (or why it moves no door).
EXEMPT = {
    "sid": "row strategy_id",
    "family": "row family",
    "inst_key": "row instrument",
    "series": "row data.consumed (F29 digest)",
    "run_on": "row run_on",
    "pool_ids": "the trial-pool ids already registered: registrations only, "
                "no door reads it",
    "screening_note": "row screening_note",
    "registered_day": "the run's own day, written to the section 18 registration "
                      "row only (research/registration_record.py, F24 / "
                      "CL-916): no door reads it",
    "station_strategy": "the frozen SpawnedStrategy for the nested regime-weight "
                        "station (F11 / CL-782): row regime_weight_station, which "
                        "gates nothing, so no door reads it",
}


def _digest(obj) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=repr)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def labels_identity(labels: Optional[Mapping], labeller: Optional[str]) -> dict:
    if not labels:
        return {"supplied": bool(labels is not None), "n": 0,
                "labeller": labeller, "digest": None}
    items = sorted((str(d), str(v)) for d, v in labels.items())
    return {"supplied": True, "n": len(items), "labeller": labeller,
            "first": items[0][0], "last": items[-1][0],
            "digest": _digest(items)}


def fill_plan_identity(plan) -> dict:
    if plan is None:
        return {"supplied": False,
                "meaning": "no plan: every decision priced at the next close "
                           "(judge_survivor's own docstring)"}
    try:
        fields = dataclasses.asdict(plan)
    except TypeError:
        fields = repr(plan)
    out = {"supplied": True, "digest": _digest(fields),
           "venue_class": getattr(plan, "venue_class", None),
           "target": getattr(plan, "target", None)}
    for attr in ("n_executable", "n_fallback"):
        try:
            out[attr] = getattr(plan, attr)
        except Exception:                                  # noqa: BLE001
            out[attr] = None
    return out


def _charge_identity(charge) -> dict:
    if charge is None:
        return {"supplied": False,
                "meaning": "no per-order charge: cost charged as a rate"}
    rec = None
    if hasattr(charge, "record"):
        try:
            rec = charge.record()
        except Exception:                                  # noqa: BLE001
            rec = None
    return {"supplied": True, "kind": type(charge).__name__,
            "record": rec if rec is not None else repr(charge)[:300]}


def _supplied(obj, meaning: str) -> dict:
    if obj is None:
        return {"supplied": False, "meaning": meaning}
    return {"supplied": True, "kind": type(obj).__name__}


def inputs_block(*, labels, cost, trips, candidate, interval, bars_per_year,
                 capture_per_trip_bps, cost_basis, prior_judgements,
                 discipline, cross_rule, prior_rows, judged_object,
                 fill_plan, fold_select, order_charge,
                 reservation=None,
                 labeller: Optional[str] = None) -> dict:
    """The manifest. Never raises on a field: an input that cannot be read is
    recorded as `{"unreadable": reason}`. Losing a judged cell to bookkeeping
    costs more than the field is worth (the loop's own rule)."""
    out: Dict[str, object] = {"schema": SCHEMA, "gates": False,
                              "basis": "CL-827: what the judge took, by "
                                       "identity; code is the run's "
                                       "(journal run_start), never the row's"}

    def put(name, fn):
        try:
            out[name] = fn()
        except Exception as exc:                           # noqa: BLE001
            out[name] = {"unreadable": f"{type(exc).__name__}: {str(exc)[:200]}"}

    put("labels", lambda: labels_identity(labels, labeller))
    put("cost", lambda: float(cost))
    put("trips", lambda: None if trips is None else float(trips))
    put("candidate", lambda: dict(candidate) if candidate is not None else None)
    put("interval", lambda: interval)
    put("bars_per_year", lambda: bars_per_year)
    put("capture_per_trip_bps",
        lambda: None if capture_per_trip_bps is None else float(capture_per_trip_bps))
    put("cost_basis", lambda: None if cost_basis is None else
        {"digest": _digest(str(cost_basis)), "head": str(cost_basis)[:120]})
    put("prior_judgements", lambda: prior_judgements)
    put("discipline", lambda: _supplied(discipline, "no gate consulted") | (
        {"decision": getattr(discipline, "decision", None)}
        if discipline is not None else {}))
    put("cross_rule", lambda: _supplied(cross_rule, "door NOT CONSULTED"))
    put("prior_rows", lambda: None if prior_rows is None else len(prior_rows))
    put("judged_object", lambda: judged_object)
    put("fill_plan", lambda: fill_plan_identity(fill_plan))
    put("fold_select", lambda: _supplied(fold_select, "holdout-only reading"))
    put("order_charge", lambda: _charge_identity(order_charge))
    put("reservation", lambda: reservation_identity(reservation))
    return out


def reservation_identity(reservation) -> dict:
    """F62 / CL-1269: the holdout reservation the judge cut at, by its fields.
    None is stated as not supplied: the rolling §46.9 cut."""
    if reservation is None:
        return {"supplied": False,
                "meaning": "no reservation: the rolling §46.9 cut"}
    return {"supplied": True,
            **{k: getattr(reservation, k, None)
               for k in ("instrument", "bar_size", "series_end", "total_bars",
                         "boundary_index", "boundary_date", "reserved_on")}}


# ---------------------------------------------------------------- code join

def code_of(row: Mapping, events: Iterable[Mapping]) -> dict:
    """The code that judged `row`, by the per-run join. UNATTRIBUTED when the
    row names no run, the journal has no run_start for it, or the run was not
    a release (a working tree's journal names one file's digest, no commit)."""
    rid = ((row.get("record") or {}).get("run_id"))
    if not rid:
        return {"state": "UNATTRIBUTED", "run_id": None,
                "reason": "the row names no run (written unarmed, or before "
                          "CL-69)"}
    start = None
    for ev in events:
        if ev.get("event") == "run_start" and ev.get("run_id") == rid:
            start = ev
    if start is None:
        return {"state": "UNATTRIBUTED", "run_id": rid,
                "reason": "no run_start for this run in the journal"}
    code = str(start.get("code") or "")
    release, _, file_digest = code.rpartition(":")
    if not release:
        return {"state": "UNATTRIBUTED", "run_id": rid, "code": code,
                "reason": "a working-tree run: the journal names the digest "
                          "of loop_background.py alone, which names no commit"}
    return {"state": "ATTRIBUTED", "run_id": rid, "release_id": release,
            "loop_file_digest": file_digest,
            "commit_short": release.rsplit("-", 1)[-1]}


# ------------------------------------------------------------- attribution

def door_view(row_or_doors: Mapping) -> Dict[str, tuple]:
    """{door: (state, value, threshold)} from a judged row or a doors map."""
    dv = row_or_doors.get("g1_door_values", row_or_doors)
    out = {}
    for k, v in (dv or {}).items():
        if isinstance(v, Mapping):
            out[k] = (v.get("state"), v.get("value"), v.get("threshold"))
        elif isinstance(v, (list, tuple)) and len(v) == 3:
            out[k] = tuple(v)
    return out


def same(a: Mapping[str, tuple], b: Mapping[str, tuple], *,
         rel: float = 1e-9) -> bool:
    """Door for door: equal states, and values and thresholds equal to `rel`
    (a priori: the replay is the same arithmetic, so only float noise from
    summation order may differ; 1e-9 relative is far inside every door's
    margin and far outside any real change)."""
    if set(a) != set(b):
        return False
    for k in a:
        sa, sb = a[k], b[k]
        if sa[0] != sb[0]:
            return False
        for x, y in zip(sa[1:], sb[1:]):
            if x is None or y is None:
                if x is not y:
                    return False
                continue
            try:
                fx, fy = float(x), float(y)
            except (TypeError, ValueError):
                if x != y:
                    return False
                continue
            if abs(fx - fy) > rel * max(1.0, abs(fx), abs(fy)):
                return False
    return True


def verdict_of(doors: Mapping[str, tuple]) -> Optional[str]:
    states = [s for s, _, _ in doors.values()]
    if not states:
        return None
    return "PASSED" if all(s == "PASSED" for s in states) else "FAILED"


def moved_inputs(recorded: Optional[Mapping], today: Optional[Mapping]
                 ) -> List[str]:
    """Manifest fields whose identity differs between two manifests."""
    if not recorded or not today:
        return []
    return sorted(k for k in MANIFEST
                  if json.dumps(recorded.get(k), sort_keys=True, default=repr)
                  != json.dumps(today.get(k), sort_keys=True, default=repr))


def unrecorded_inputs(row: Mapping) -> List[str]:
    block = row.get("inputs")
    if not isinstance(block, Mapping):
        return sorted(MANIFEST)
    return sorted(k for k in MANIFEST if k not in block)


def attribute(row: Mapping, *, data_digest: Optional[str],
              recorded_code: Optional[Mapping],
              today_recorded_inputs: Optional[Mapping],
              today_today_inputs: Optional[Mapping],
              today_manifest: Optional[Mapping] = None,
              swapped: Iterable[str] = ()) -> dict:
    """The ladder (module docstring). Each arm is the doors map of one replay,
    or None where it could not run; an arm that cannot run is reported, never
    skipped into a later rung. `swapped` names the inputs the F arm was
    given differently from the N arm, by construction of the arms; it names
    the moved input where the row has no manifest to diff against."""
    rec = door_view(row)
    out = {"recorded_g1": row.get("g1_state"),
           "unrecorded_inputs": unrecorded_inputs(row)}
    want = (row.get("data") or {}).get("consumed", {}).get("digest")
    if data_digest is None or want is None or data_digest != want:
        return {**out, "cause": "DATA" if data_digest and want else
                "UNREPLAYABLE",
                "reason": (f"consumed digest {data_digest} vs recorded {want}"
                           if data_digest and want else
                           "no data digest to compare")}
    if recorded_code is None:
        return {**out, "cause": "UNREPLAYABLE",
                "reason": "the recorded code could not be run (not on disk, "
                          "or the row names none)"}
    r = door_view(recorded_code)
    if not same(rec, r):
        return {**out, "cause": "NONDETERMINISTIC" if not out[
                    "unrecorded_inputs"] else "UNATTRIBUTABLE",
                "reason": ("recorded code on recorded inputs does not "
                           "reproduce the row" + (
                               "; inputs were RECONSTRUCTED, not read: "
                               + ", ".join(out["unrecorded_inputs"])
                               if out["unrecorded_inputs"] else ""))}
    out["reproduces_on_recorded_code"] = True
    n = door_view(today_recorded_inputs) if today_recorded_inputs else None
    f = door_view(today_today_inputs) if today_today_inputs else None
    code_flip = n is not None and verdict_of(n) != verdict_of(rec)
    input_flip = (n is not None and f is not None
                  and verdict_of(f) != verdict_of(n))
    moved = moved_inputs(row.get("inputs") if isinstance(
        row.get("inputs"), Mapping) else None, today_manifest)         or sorted(swapped)
    out.update({"code_moves_values": n is not None and not same(rec, n),
                "code_flips_verdict": code_flip,
                "input_flips_verdict": input_flip,
                "inputs_moved": moved})
    if f is not None and verdict_of(f) == verdict_of(rec):
        return {**out, "cause": "REPRODUCES",
                "reason": "today's code on today's inputs reaches the "
                          "recorded verdict"}
    if code_flip and not input_flip:
        return {**out, "cause": "CODE",
                "reason": "today's code on the recorded inputs flips the "
                          "verdict"}
    if input_flip and not code_flip:
        return {**out, "cause": "INPUT", "joint": len(moved) > 1,
                "reason": "today's code flips only when today's inputs are "
                          "supplied" + (": " + ", ".join(moved) if moved else
                                        " (which input: the row has no "
                                        "manifest to compare)")
                          + (" -- moved JOINTLY; which one alone is not "
                             "split (unsourced, E)" if len(moved) > 1 else "")}
    return {**out, "cause": "UNREPLAYABLE",
            "reason": "an arm of today's code could not run"}
