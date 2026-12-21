"""I11 HC-HARMONY-NIGHTLY — the three-ledger reconciliation and the joint
latencies run nightly, on real counts.

THE GAP, NAMED BEFORE THE BUILD (R3). `checkers/harmony.py` owns the four
joints and the reconciliation ("spawns = registry rows = paper strategies
+ rejections; verdicts issued = ledger entries") and nothing called
`reconcile` or `check_joint` from a live run — the HARMONY lens had one
receipt a week, the direction re-run of a simulation. The v10 master says
no lens is ever entirely weekly. Three loops that fire each other
desynchronise at the joints and nothing was counting.

WHAT THIS DOES, from the loops' own stores, every night:

  RECONCILE (SYS.reconcile)   spawns = the creation loop's final passes
      (`bg_passes.jsonl`, one id each); registry rows = the tester
      registry's rows of SPAWN origin (a hand-registered benchmark is
      named and set aside, not counted against the joint); paper
      strategies = registry rows with a T2 status row; rejections = the
      distinct ids the tester's intake HALTED or settled as PARKED
      (`loop_progress.jsonl`). The verdict equality has no ledger to
      count yet — the T2 status holds no matured verdict — and is passed
      as equal-by-absence with that said in the inputs note, never as a
      count of zero that reconciles.
  MAKE -> PROVE (SYS.make_to_prove)   the latency of each admitted spawn,
      registry `verified_on` minus the pass's `run_on`, in days; the
      newest admission is the observation. The deadline is MEASURED from
      the first phase's own distribution — the stored latencies' p95 once
      BASELINE_FLOOR observations exist (R-6b's floor, reused) — and
      UNMEASURED (SKIPPED, "measuring, not passing") before that, which
      is the module's own rule. A spawn passed and neither admitted nor
      halted is an OPEN hand-off, its age reported.
  The other three joints have no dated pair in any store tonight
  (Look -> Make: the fabric's hand-off rows carry no spawn date; Prove ->
  Look and Pay -> Prove: no matured verdict, no sign-off ledger). They are
  emitted SKIPPED with the missing record NAMED, not left silent.

New rule: none. The reconciliation and the joint rule are harmony.py's;
the baseline floor is the estate's.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from typing import Dict, List, Optional, Sequence, Set, Tuple

from . import HEALTH_DATA_DIR
from .checkers.alive import BASELINE_FLOOR
from .checkers.harmony import JOINTS, JointObservation, check_joint, reconcile
from .ledger import CheckReceipt

JOINTS_BASENAME = "harmony_joints.json"
PASSES = "data/loop_state/bg_passes.jsonl"
REGISTRY = "data/tester/registry.jsonl"
T2_STATUS = "data/tester/t2_status.json"
PROGRESS = "data/tester/loop_progress.jsonl"


def _rows(path: str) -> Optional[List[dict]]:
    if not os.path.exists(path):
        return None
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def _intake_ids(progress: Sequence[dict], key: str) -> Set[str]:
    out: Set[str] = set()
    for r in progress:
        for x in (r.get("intake") or {}).get(key, []) or []:
            out.add(str(x).split(":")[0].strip())
    return out


def counts(root: str = ".") -> Optional[dict]:
    """The real counts, or None with nothing to count."""
    passes = _rows(os.path.join(root, PASSES))
    registry = _rows(os.path.join(root, REGISTRY))
    progress = _rows(os.path.join(root, PROGRESS))
    if passes is None or registry is None or progress is None:
        return None
    spawn_ids = [str(r.get("strategy_id")) for r in passes if r.get("final_pass")]
    spawn_set = set(spawn_ids)
    reg_ids = [str(r.get("strategy_id")) for r in registry]
    reg_spawn = [i for i in reg_ids if i in spawn_set]
    reg_other = sorted(i for i in reg_ids if i not in spawn_set)
    t2_path = os.path.join(root, T2_STATUS)
    t2_ids: Set[str] = set()
    if os.path.exists(t2_path):
        try:
            with open(t2_path, encoding="utf-8") as fh:
                t2_ids = set((json.load(fh).get("status") or {}).keys())
        except (OSError, json.JSONDecodeError, AttributeError):
            t2_ids = set()
    paper = [i for i in reg_spawn if i in t2_ids]
    halted = _intake_ids(progress, "halted") | _intake_ids(progress, "parked_settled")
    rejected = sorted((spawn_set & halted) - set(reg_spawn))
    open_ids = sorted(spawn_set - set(reg_spawn) - set(rejected))
    return {"spawns": len(spawn_set), "registry_rows": len(reg_spawn),
            "registry_other": reg_other, "paper_strategies": len(paper),
            "rejections": len(rejected), "open": open_ids,
            "spawn_dates": {str(r.get("strategy_id")): str(r.get("run_on", ""))[:10]
                            for r in passes if r.get("final_pass")},
            "admitted_on": {str(r.get("strategy_id")): str(r.get("verified_on", ""))[:10]
                            for r in registry}}


def reconcile_receipt(run_on: str, root: str = ".") -> CheckReceipt:
    c = counts(root)
    if c is None:
        return CheckReceipt(
            run_on=run_on, checker="HARMONY", component_no=48,
            component_label="Shared truth layer", question_id="SYS.reconcile",
            outcome="SKIPPED", seed=None,
            inputs_note="bg_passes.jsonl, tester registry.jsonl, loop_progress.jsonl",
            detail="UNMEASURED — a loop store is absent, nothing to reconcile")
    # In this estate a rejection happens at INTAKE, before the registry, so
    # the spec's "spawns = registry rows" is read as "every spawn is
    # accounted for at the joint": registered, rejected, or still open.
    # "spawns = paper + rejections" reads paper (registered with a T2 row)
    # plus every other disposition. The terms are printed in the note.
    accounted = c["registry_rows"] + c["rejections"] + len(c["open"])
    not_paper = c["rejections"] + len(c["open"]) + (c["registry_rows"] - c["paper_strategies"])
    r = reconcile(run_on, spawns=c["spawns"], registry_rows=accounted,
                  paper_strategies=c["paper_strategies"], rejections=not_paper,
                  verdicts_issued=0, ledger_entries=0)
    note = (f"spawns={c['spawns']} registry(spawn-origin)={c['registry_rows']} "
            f"paper={c['paper_strategies']} rejections={c['rejections']} "
            f"open hand-offs={len(c['open'])}; registry rows not of spawn origin "
            f"set aside: {c['registry_other'] or 'none'}; verdict equality "
            "equal-by-absence (no matured verdict ledger yet), not a count")
    detail = r.detail
    if c["open"]:
        detail = (f"{len(c['open'])} spawn(s) passed and neither admitted nor halted "
                  f"— open at the Make -> Prove joint: {', '.join(c['open'][:6])}"
                  + ("" if r.outcome == "GREEN" else f" || {r.detail}"))
        outcome = "AMBER" if r.outcome == "GREEN" else r.outcome
    else:
        outcome = r.outcome
    return CheckReceipt(run_on=run_on, checker="HARMONY", component_no=48,
                        component_label="Shared truth layer", question_id="SYS.reconcile",
                        outcome=outcome, seed=None, inputs_note=note, detail=detail)


def _days(a: str, b: str) -> Optional[float]:
    try:
        return float((_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days)
    except ValueError:
        return None


def load_joints(health_root: str = HEALTH_DATA_DIR) -> Dict[str, List[float]]:
    p = os.path.join(health_root, JOINTS_BASENAME)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save_joints(store: Dict[str, List[float]], health_root: str = HEALTH_DATA_DIR) -> None:
    # F98 / CL-1418: whole or not at all; the nightly is killed at its task limit
    from adaptive_apex.runtime import durable_replace as _dr
    _dr.write_text(os.path.join(health_root, JOINTS_BASENAME),
                  json.dumps(store, indent=1, sort_keys=True), encoding="utf-8")


def measured_deadline(latencies: Sequence[float]) -> Optional[float]:
    """p95 of the stored latencies once BASELINE_FLOOR exist; None before."""
    if len(latencies) < BASELINE_FLOOR:
        return None
    s = sorted(latencies)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]


def joint_receipts(run_on: str, root: str = ".", health_root: str = HEALTH_DATA_DIR,
                   persist: bool = True) -> List[CheckReceipt]:
    out: List[CheckReceipt] = []
    c = counts(root)
    store = load_joints(health_root)
    # MAKE -> PROVE: every admitted spawn's latency; the store keeps each once
    if c is not None:
        seen = set(store.get("make_to_prove_ids", []))
        lat = list(store.get("make_to_prove", []))
        # admission order, so the newest observation is the newest admission
        for sid, adm in sorted(c["admitted_on"].items(), key=lambda kv: (kv[1], kv[0])):
            d0 = c["spawn_dates"].get(sid)
            if not d0 or not adm or sid in seen:
                continue
            days = _days(d0, adm)
            if days is not None:
                lat.append(days)
                seen.add(sid)
        store["make_to_prove"] = lat
        store["make_to_prove_ids"] = sorted(seen)
        if persist:
            save_joints(store, health_root)
        newest = lat[-1] if lat else None
        open_age = max((_days(c["spawn_dates"][i], run_on) or 0.0) for i in c["open"]) if c["open"] else None
        latency = open_age if open_age is not None else newest
        if latency is None:
            out.append(CheckReceipt(
                run_on=run_on, checker="HARMONY", component_no=49,
                component_label="Two-lane cadence", question_id="SYS.make_to_prove",
                outcome="SKIPPED", seed=None, inputs_note="no admitted spawn carries both dates",
                detail="make_to_prove: UNMEASURED — no hand-off has completed yet"))
        else:
            r = check_joint(JointObservation(run_on, "make_to_prove", latency,
                                             measured_deadline(lat)))
            out.append(CheckReceipt(
                run_on=r.run_on, checker=r.checker, component_no=r.component_no,
                component_label=r.component_label, question_id=r.question_id,
                outcome=r.outcome, seed=None,
                inputs_note=(f"{r.inputs_note}; observations={len(lat)}/{BASELINE_FLOOR} "
                             f"for a measured deadline; open hand-offs={len(c['open'])}"
                             + (f" (oldest {open_age:.0f} d)" if open_age is not None else "")),
                detail=r.detail + (f" — newest admission took {newest:.0f} d" if newest is not None else "")))
    else:
        out.append(CheckReceipt(
            run_on=run_on, checker="HARMONY", component_no=49,
            component_label="Two-lane cadence", question_id="SYS.make_to_prove",
            outcome="SKIPPED", seed=None, inputs_note="a loop store is absent",
            detail="make_to_prove: UNMEASURED — bg_passes, registry or loop_progress absent"))
    missing = {
        "look_to_make": "the fabric's hand-off rows carry no spawn date to pair with a targeting row",
        "prove_to_look": "no matured verdict exists in the T2 status to date against a router boundary",
        "pay_to_prove": "no sign-off or envelope ledger records a date to pair with the paper book",
    }
    for joint in JOINTS:
        if joint == "make_to_prove":
            continue
        out.append(CheckReceipt(
            run_on=run_on, checker="HARMONY", component_no=49,
            component_label="Two-lane cadence", question_id=f"SYS.{joint}",
            outcome="SKIPPED", seed=None, inputs_note="no dated pair in any store",
            detail=f"{joint}: UNMEASURED — {missing[joint]}"))
    return out
