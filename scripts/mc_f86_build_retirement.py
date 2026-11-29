r"""F86 WORK-ORDER-RETIREMENT — the BUILD's break-test and Monte Carlo gate
(CL-291, CL-293, CL-294, CL-296; `adaptive_apex/health/order_retirement.py`).

    py -3.14 scripts/mc_f86_build_retirement.py                 # plants, worlds, mutants, the live record
    py -3.14 scripts/mc_f86_build_retirement.py --seed 20261019 # a fresh seed beside the fixed ones
    py -3.14 scripts/mc_f86_build_retirement.py --out DIR       # also write the JSON record

Pre-registered in `artifacts/mc_f86_order_retirement/preregistration_build.md`
(SHA-1 in `prereg_build_sha1.txt`, written before this first ran), as an
addendum to prod-18's `preregistration.md`. Unlike prod-18's gate, which
tested a REFERENCE implementation, every plant here drives the REAL modules:
`fix_loop.checker_step` on a planted estate with a PLANTED `RegisterView`,
`full_assurance.work_order_inlet` on a planted estate, and
`order_retirement.order_id_for`.

THE PLANTS (each with a twin that must read differently)
  P1   keyed CL DONE, fires after done_on, then 3 GREEN  -> FALSE_DONE: order OPEN, receipt AMBER
  P1b  fires only up to done_on, then 3 GREEN            -> RETIRE_WITH_PROOF: closed_by names CL/row/commit
  P1d  the same row reads CLOSED (with proof), not CLOSED_WITHOUT_PROOF
  P3   keyed CL OPEN, quiet                              -> QUIET_UNMARKED, closed under I54 and NAMED
  P4   row BUILT-AND-VERIFIED, CL Status OPEN            -> never RETIRE_WITH_PROOF
  P5   nothing declared                                  -> UNKEYED, I54 unchanged
  P6   OPEN order, no row, 3 GREEN                       -> closes (orphan)
  P6b  same, last day SKIPPED                            -> stays OPEN
  P6c  same, a LIVE row                                  -> the row's to close, not the orphan pass's
  P6d  only row CLOSED for an earlier instance           -> closes (orphan)
  P7   keyed CL DONE, last days UNMEASURED               -> DONE_UNCONFIRMED, stays OPEN
  P8   two runs, one first-seen date, two conditions     -> two ids
  P8b  a re-raise after a close                          -> not the closed order's id
  P8c  one night, one condition, two runs                -> one id
  P9   a row whose meta.order_id was re-minted elsewhere -> closes only its own condition's order
  P2   CLOSED, GREEN for 5 more nights through the inlet -> 0 re-raised
  P2b  CLOSED, then RED tonight through the inlet        -> 1 re-raised, `reraised_from` set
  P2e  CLOSED, one AMBER after the close                 -> withheld; three -> re-raised
  P2d  a CAPABILITY finding found again after the close  -> re-raised

THE WORLDS (fixed seeds 7 and 11, and a fresh seed on demand): random
detector histories, done dates and views through the real `classify`; random
post-close receipt runs through the real `reraise_candidates` against an
independent oracle; 10,000 random conditions through `order_id_for`.

THE MUTANTS, each breaking one clause the plants must see: the same-day rule
off (R-F86-4), a close with no readable date, SKIPPED read as GREEN.

THE LIVE RECORD, read-only (`checker_step(write=False)` on the live health
store): every live order's class under the register as it stands, the
orphans the CL-293 rule would close (pre-registered 15–19), the false dones
(0 while no key is declared) and the re-raises the CL-296 rule would make
tonight (pre-registered 0–2). The run day is the newest day on the harness
ledger, never a clock.

DETERMINISM: no clock; every date a literal or read from a record; two runs
must agree byte for byte on everything but the fresh seed's figures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Sequence

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.locked_append import append_line      # noqa: E402
from adaptive_apex.health import fix_loop as fl                     # noqa: E402
from adaptive_apex.health import order_retirement as orr            # noqa: E402
from adaptive_apex.health.closure_chain import latest_findings, latest_orders  # noqa: E402
from adaptive_apex.health.finding import REQUIRED_VERIFICATION, Finding        # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt                # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["P1 FALSE_DONE: a DONE whose condition fired after its date must keep the order OPEN and read AMBER",
            "P6 the orphan: an OPEN order with no live row and three GREEN must close",
            "P8 ids: two runs minting on one first-seen date must not collide",
            "P9 the row closes by condition: a re-minted meta.order_id must not close another condition",
            "P2b the re-raise: a CLOSED condition RED tonight must become a new order"],
    "green": ["every twin (P1b, P6b, P6c, P5, P2, P2e-one) on the same path; the worlds' invariants; the live predictions"],
    "same_path": "the real checker_step / work_order_inlet / order_id_for on planted estates",
    "seeds": {"fixed": [7, 11], "fresh": "--seed <run day> on demand"},
}

PREREG = REPO / "artifacts" / "mc_f86_order_retirement" / "preregistration_build.md"
COND = "F-MECH-CORRECT-Q99.C1"
QID = "Q99.C1"


# --------------------------------------------------------------------------
# planted estates
# --------------------------------------------------------------------------

def _w(path: Path, rows: Sequence[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    for r in rows:
        append_line(str(path), json.dumps(r, sort_keys=True))


def _estate(tmp: Path, name: str, *, orders=None, findings=None) -> Path:
    h = tmp / name / "health"
    _w(h / "findings.jsonl", findings or [
        {"finding_id": COND, "question_ids": [QID], "fix_class": "C", "symptom": "planted",
         "run_on": "2026-11-01", "lens": "CORRECT"}])
    _w(h / "work_orders.jsonl", orders if orders is not None else [
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [COND], "status": "OPEN",
         "money_path": False, "severity": 1.0, "lenses": ["CORRECT"]}])
    return h


def _night(h: Path, day: str, outcome: str, cond: str = COND, qid: str = QID) -> None:
    """One receipt on the planted ledger, in the ledger's own row shape (the
    first form planted bare rows that `HarnessLedger.receipts()` drops, and
    P2e read 0 for that reason)."""
    from dataclasses import asdict
    _w(h / "harness_ledger.jsonl", [asdict(_receipt(day, outcome, cond, qid))])


def _days(h: Path, start: int, n: int, outcome: str, cond: str = COND, qid: str = QID) -> None:
    for d in range(start, start + n):
        _night(h, f"2026-11-{d:02d}", outcome, cond, qid)


def _view(done: bool, *, status_open: bool = False, done_on: str = "2026-11-05") -> orr.RegisterView:
    return orr.RegisterView(
        keys={COND: ("CL-901",)},
        cl_done={"CL-901": orr.ClDone(done=done and not status_open, done_on=done_on if done else None,
                                      row="PLANT-ROW", commit="abc1234" if done else None, why="planted")},
        source="planted")


def _finding(fid: str, run_on: str, lens: str = "CORRECT") -> Finding:
    cap = ({"gap_class": "G8", "decision": {"choice": "connect", "what": "x", "why": "y", "how": "z",
                                             "next_test": "t"}} if lens == "CAPABILITY" else {})
    return Finding(finding_id=fid, run_on=run_on, seed=None, component_no=17, component_label="c",
                   loop="TESTING", lens=lens, symptom="planted", question_ids=[QID], evidence=["e"],
                   likely_cause="x", fix_class="C", safe_change_envelope="x",
                   verification_required=sorted(REQUIRED_VERIFICATION), do_not=[], **cap)


def _receipt(day: str, outcome: str, fid: str = COND, qid: str = QID) -> CheckReceipt:
    return CheckReceipt(run_on=day, checker="CORRECT", component_no=17, component_label="c",
                        question_id=qid, outcome=outcome, seed=None, inputs_note="planted",
                        detail="planted", finding_id=fid)


def _closed_order(closed_on: str = "2026-11-08", fid: str = COND, lens: str = "CORRECT") -> dict:
    return {"order_id": "WO-2026-11-01-0001", "finding_ids": [fid], "status": "CLOSED",
            "money_path": False, "severity": 1.0, "lenses": [lens],
            "closed_by": f"fix loop {closed_on}: detector GREEN on the last 3 run days"}


# --------------------------------------------------------------------------
# the plants
# --------------------------------------------------------------------------

def plants(tmp: Path) -> Dict[str, dict]:
    out: Dict[str, dict] = {}

    def run(name, expect, got, detail=None):
        out[name] = {"expect": expect, "got": got, "ok": expect == got,
                     **({"detail": detail} if detail is not None else {})}

    def step(h, day, view=orr.EMPTY_VIEW):
        return fl.checker_step(day, str(h), register=view)

    def order(h, oid="WO-2026-11-01-0001"):
        return latest_orders(str(h))[oid]

    # P1 — false done
    h = _estate(tmp, "p1"); _days(h, 1, 5, "AMBER"); _night(h, "2026-11-06", "AMBER"); _days(h, 7, 3, "GREEN")
    rs, rec = step(h, "2026-11-09", _view(True))
    r = {x.question_id: x for x in rs}[orr.QUESTION]
    run("P1_false_done_stays_open_amber", ("OPEN", "AMBER", 1),
        (order(h)["status"], r.outcome, rec["retirement"]["FALSE_DONE"]), r.detail[:160])
    # P1b — fired only up to done_on, then quiet: retire with proof
    h = _estate(tmp, "p1b"); _days(h, 1, 5, "AMBER"); _days(h, 6, 3, "GREEN")
    rs, rec = step(h, "2026-11-08", _view(True))
    o = order(h)
    run("P1b_retire_with_proof", ("CLOSED", True, 1),
        (o["status"], all(t in o.get("closed_by", "") for t in ("CL-901", "PLANT-ROW", "abc1234")),
         rec["retirement"]["RETIRE_WITH_PROOF"]), o.get("closed_by", "")[:160])
    # P1d — the row reads CLOSED with proof
    h = _estate(tmp, "p1d"); _days(h, 1, 5, "AMBER"); step(h, "2026-11-05", _view(True)); _days(h, 6, 3, "GREEN")
    step(h, "2026-11-08", _view(True))
    run("P1d_row_closed_with_proof", "CLOSED", fl.load(str(h))["FX-" + COND]["state"])
    # P3 — quiet, unmarked: I54 closes and names it
    h = _estate(tmp, "p3"); _days(h, 6, 3, "GREEN")
    rs, rec = step(h, "2026-11-08", _view(False))
    o = order(h)
    run("P3_quiet_unmarked_named", ("CLOSED", True, 1),
        (o["status"], "QUIET_UNMARKED" in o.get("closed_by", ""), rec["retirement"]["QUIET_UNMARKED"]))
    # P4 — split fold
    h = _estate(tmp, "p4"); _days(h, 6, 3, "GREEN")
    rs, rec = step(h, "2026-11-08", _view(True, status_open=True))
    run("P4_split_fold_not_retired", 0, rec["retirement"]["RETIRE_WITH_PROOF"])
    # P5 — unkeyed
    h = _estate(tmp, "p5"); _days(h, 6, 3, "GREEN")
    rs, rec = step(h, "2026-11-08")
    o = order(h)
    run("P5_unkeyed_i54_unchanged", ("CLOSED", True, 1),
        (o["status"], "no proof on record" in o.get("closed_by", ""), rec["retirement"]["UNKEYED"]))
    # P6 — the orphan
    h = _estate(tmp, "p6"); _days(h, 1, 3, "GREEN")
    rs, rec = step(h, "2026-11-03")
    run("P6_orphan_closes", ("CLOSED", ["WO-2026-11-01-0001"]), (order(h)["status"], rec["orphans_closed"]))
    h = _estate(tmp, "p6b"); _days(h, 1, 2, "GREEN"); _night(h, "2026-11-03", "SKIPPED")
    step(h, "2026-11-03")
    run("P6b_orphan_unmeasured_stays", "OPEN", order(h)["status"])
    h = _estate(tmp, "p6c"); _night(h, "2026-11-01", "AMBER"); step(h, "2026-11-01"); _days(h, 2, 2, "GREEN")
    rs, rec = step(h, "2026-11-03")
    run("P6c_live_row_not_orphan", ([], "OPEN"), (rec["orphans_closed"], order(h)["status"]))
    h = _estate(tmp, "p6d")
    _w(h / "fix_loop" / "checker_events.jsonl", [
        {"row": "FX-" + COND, "who": "checker", "verb": "opened", "inst": 1, "on": "2026-10-01",
         "order_id": "WO-2026-10-01-0009", "question_ids": [QID]},
        {"row": "FX-" + COND, "who": "checker", "verb": "closed", "inst": 1, "on": "2026-10-04"}])
    _days(h, 1, 3, "GREEN")
    rs, rec = step(h, "2026-11-03")
    run("P6d_closed_row_is_an_orphan", ["WO-2026-11-01-0001"], rec["orphans_closed"])
    # P7 — unmeasured done
    h = _estate(tmp, "p7"); _night(h, "2026-11-06", "GREEN"); _days(h, 7, 2, "SKIPPED")
    rs, rec = step(h, "2026-11-08", _view(True))
    run("P7_done_unconfirmed_stays", ("OPEN", 1), (order(h)["status"], rec["retirement"]["DONE_UNCONFIRMED"]))
    # P8 — ids
    from adaptive_apex.health import work_orders as wo
    from adaptive_apex.health.graphs import MeasuredDependencyGraph
    g = MeasuredDependencyGraph([])
    a = wo.group_by_origin([_finding("F-MECH-A", "2026-09-17")], g, {}, "h", filed_on="2026-10-01")[0].order_id
    b = wo.group_by_origin([_finding("F-MECH-B", "2026-09-17")], g, {}, "h", filed_on="2026-10-02")[0].order_id
    run("P8_two_conditions_two_ids", True, a != b, {"a": a, "b": b})
    run("P8b_reraise_not_the_closed_id", True,
        orr.order_id_for("2026-09-17", ["F-MECH-A"]) != orr.order_id_for("2026-11-20", ["F-MECH-A"]))
    run("P8c_one_night_one_condition_one_id", True,
        orr.order_id_for("2026-10-01", ["F-MECH-A"]) == orr.order_id_for("2026-10-01", ["F-2026-10-01-MECH-A"]))
    # P9 — the row closes by condition
    other = "F-MECH-ALIVE-Q98.A1"
    h = _estate(tmp, "p9", orders=[
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [COND], "status": "OPEN", "money_path": False,
         "severity": 1.0, "lenses": ["CORRECT"]},
        {"order_id": "WO-2026-11-01-0001", "finding_ids": [other], "status": "OPEN", "money_path": False,
         "severity": 1.0, "lenses": ["ALIVE"]},
        {"order_id": "WO-2026-11-02-0001", "finding_ids": [COND], "status": "OPEN", "money_path": False,
         "severity": 1.0, "lenses": ["CORRECT"]}],
        findings=[{"finding_id": COND, "question_ids": [QID], "fix_class": "C", "symptom": "p",
                   "run_on": "2026-11-01", "lens": "CORRECT"},
                  {"finding_id": other, "question_ids": ["Q98.A1"], "fix_class": "C", "symptom": "p",
                   "run_on": "2026-11-01", "lens": "ALIVE"}])
    _w(h / "fix_loop" / "checker_events.jsonl", [
        {"row": "FX-" + COND, "who": "checker", "verb": "opened", "inst": 1, "on": "2026-11-01",
         "order_id": "WO-2026-11-01-0001", "question_ids": [QID], "fix_class": "C", "role": "engineering",
         "money_path": False, "severity": 1.0, "symptom": "p", "since": "2026-11-01"}])
    _days(h, 2, 3, "GREEN"); _days(h, 2, 3, "AMBER", cond=other, qid="Q98.A1")
    step(h, "2026-11-04")
    o = latest_orders(str(h))
    run("P9_row_closes_by_condition", ("CLOSED", "OPEN", [other]),
        (o["WO-2026-11-02-0001"]["status"], o["WO-2026-11-01-0001"]["status"],
         o["WO-2026-11-01-0001"]["finding_ids"]))
    # P2 / P2b / P2e / P2d — the re-raise through the real inlet
    from adaptive_apex.health.full_assurance import work_order_inlet

    def inlet_world(name, closed_on, post, tonight_outcome, lens="CORRECT", fid=COND):
        from dataclasses import asdict
        h = _estate(tmp, name, orders=[_closed_order(closed_on, fid, lens)],
                    findings=[asdict(_finding(fid, "2026-11-01", lens))])
        for d in range(1, 6):
            _night(h, f"2026-11-{d:02d}", "AMBER", fid)
        for d, oc in post:
            _night(h, d, oc, fid)
        night = [_receipt("2026-11-15", tonight_outcome, fid)] if tonight_outcome else []
        res = work_order_inlet([_finding(fid, "2026-11-01", lens)], "2026-11-15", health_root=str(h),
                               root=str(REPO), night=night)
        new = [x for x in latest_orders(str(h)).values() if x["status"] == "OPEN"]
        return res, new

    res, new = inlet_world("p2b", "2026-11-08", [], "RED")
    run("P2b_red_after_close_reraised", (1, 1, "WO-2026-11-01-0001", True),
        (res["work_orders"]["reraised"], len(new), (new or [{}])[0].get("reraised_from"),
         bool(new) and new[0]["order_id"].startswith("WO-2026-11-15-")))
    res, new = inlet_world("p2", "2026-11-08", [(f"2026-11-{d:02d}", "GREEN") for d in range(9, 15)], "GREEN")
    run("P2_green_after_close_nothing", (0, 0, 0), (res["work_orders"]["reraised"], len(new),
                                                   res["findings_persisted_new"]))
    res, new = inlet_world("p2e1", "2026-11-08", [], "AMBER")
    run("P2e_one_amber_withheld", 0, res["work_orders"]["reraised"])
    res, new = inlet_world("p2e3", "2026-11-08", [("2026-11-13", "AMBER"), ("2026-11-14", "AMBER")], "AMBER")
    run("P2e_three_ambers_reraised", 1, res["work_orders"]["reraised"])
    res, new = inlet_world("p2d", "2026-11-08", [], None, lens="CAPABILITY", fid="F-CAP-adaptive_apex_health_x.py")
    run("P2d_capability_reappearance_reraised", (1, "WO-2026-11-01-0001"),
        (res["work_orders"]["reraised"], (new or [{}])[0].get("reraised_from")))
    return out


# --------------------------------------------------------------------------
# the worlds
# --------------------------------------------------------------------------

def worlds(seed: int, n: int = 400) -> Dict[str, object]:
    rng = random.Random(seed)
    viol: List[str] = []
    counts: Dict[str, int] = {c: 0 for c in orr.CLASSES}
    for i in range(n):
        ndays = rng.randint(3, 14)
        days = {f"2026-11-{d:02d}": rng.choices(["GREEN", "FIRING", "UNMEASURED"], [0.55, 0.3, 0.15])[0]
                for d in range(1, ndays + 1)}
        keyed = rng.random() < 0.8
        done = rng.random() < 0.6
        status_open = rng.random() < 0.15
        done_on = f"2026-11-{rng.randint(1, ndays):02d}"
        view = (orr.RegisterView({COND: ("CL-901",)},
                                 {"CL-901": orr.ClDone(done and not status_open, done_on if done else None,
                                                       "ROW", "c0ffee0" if done else None, "w")}, "planted")
                if keyed else orr.EMPTY_VIEW)
        cls, info = orr.classify(COND, days, view)
        counts[cls] += 1
        quiet = fl.is_quiet(days)
        post_fire = any(v == "FIRING" and k > done_on for k, v in days.items())
        last = sorted(days)[-fl.QUIET_DAYS:]
        is_done = keyed and done and not status_open
        if not keyed:
            if cls != orr.UNKEYED:
                viol.append(f"w{i}: unkeyed read {cls}")
            continue
        if not is_done and cls in (orr.RETIRE_WITH_PROOF, orr.FALSE_DONE, orr.DONE_UNCONFIRMED):
            viol.append(f"w{i}: not DONE read {cls}")
        if is_done and (cls == orr.FALSE_DONE) != post_fire:
            viol.append(f"w{i}: FALSE_DONE {cls == orr.FALSE_DONE} vs post-done fire {post_fire}")
        if cls == orr.RETIRE_WITH_PROOF and not (quiet and all(k > done_on for k in last) and not post_fire):
            viol.append(f"w{i}: RETIRE without quiet-after-done")
        if is_done and quiet and all(k > done_on for k in last) and not post_fire and cls != orr.RETIRE_WITH_PROOF:
            viol.append(f"w{i}: quiet after DONE did not RETIRE ({cls})")
        if not is_done and keyed and (cls == orr.QUIET_UNMARKED) != quiet:
            viol.append(f"w{i}: QUIET_UNMARKED vs quiet {quiet}")
    # the re-raise against an independent oracle
    rr_viol: List[str] = []
    rr_counts = {"reraised": 0, "withheld": 0}
    for i in range(n):
        closed_on = "2026-11-08"
        post = {}
        for d in range(9, 9 + rng.randint(0, 5)):
            post[f"2026-11-{d:02d}"] = rng.choices(["GREEN", "AMBER", "RED", "SKIPPED"], [0.5, 0.3, 0.1, 0.1])[0]
        tonight = rng.choices(["GREEN", "AMBER", "RED", "ERROR"], [0.4, 0.4, 0.15, 0.05])[0]
        run_on = "2026-11-15"
        history = [_receipt(d, oc) for d, oc in sorted(post.items())] + \
                  [_receipt(f"2026-11-{d:02d}", "AMBER") for d in range(1, 6)]     # pre-close: never counted
        got = bool(orr.reraise_candidates([_finding(COND, "2026-11-01")], {COND},
                                          {"WO-2026-11-01-0001": _closed_order(closed_on)},
                                          history, [_receipt(run_on, tonight)], run_on))
        bad = {d for d, oc in post.items() if oc in ("AMBER", "RED", "ERROR")}
        if tonight in ("RED", "ERROR"):
            want = True
        elif tonight == "AMBER":
            want = len(bad | {run_on}) >= 3
        else:
            want = False
        rr_counts["reraised" if got else "withheld"] += 1
        if got != want:
            rr_viol.append(f"r{i}: got {got} want {want} post {post} tonight {tonight}")
    # ids
    conds = {f"F-MECH-{rng.choice(['CORRECT', 'ALIVE', 'GROUNDED'])}-Q{rng.randint(1, 60)}.{rng.choice('ACP')}{rng.randint(1, 9)}-{rng.getrandbits(24):06x}"
             for _ in range(10_000)}
    ids = {orr.order_id_for("2026-11-15", [c]) for c in conds}
    return {"seed": seed, "worlds": n, "classes": counts, "violations": viol[:10], "n_violations": len(viol),
            "reraise": rr_counts, "reraise_violations": rr_viol[:10], "n_reraise_violations": len(rr_viol),
            "ids_distinct": len(ids) == len(conds), "ids_n": len(conds)}


# --------------------------------------------------------------------------
# mutants
# --------------------------------------------------------------------------

def mutants(tmp: Path) -> Dict[str, List[str]]:
    caught: Dict[str, List[str]] = {}
    orig_classify, orig_closed_on, orig_quiet = orr.classify, orr.closed_on_of, fl.is_quiet

    def m_same_day_after(cond, days, view):
        cls, info = orig_classify(cond, days, view)
        if cls == orr.RETIRE_WITH_PROOF and any(v == "FIRING" and k >= info["done_on"] for k, v in days.items()):
            return orr.FALSE_DONE, dict(info, fired=[k for k, v in days.items() if v == "FIRING" and k >= info["done_on"]])
        return cls, info

    def m_no_close_date(order, chain_row=None):
        return None

    def m_skipped_is_green(days):
        return orig_quiet({k: ("GREEN" if v == "UNMEASURED" else v) for k, v in days.items()})

    for name, patch in (("same_day_counts_after", ("classify", m_same_day_after)),
                        ("close_date_unreadable", ("closed_on_of", m_no_close_date)),
                        ("skipped_read_as_green", ("is_quiet", m_skipped_is_green))):
        attr, fn = patch
        target = fl if attr == "is_quiet" else orr
        setattr(target, attr, fn)
        if attr == "is_quiet":
            orr.is_quiet = fn
        try:
            p = plants(tmp / f"mut_{name}")
            caught[name] = sorted(k for k, v in p.items() if not v["ok"])
        finally:
            setattr(target, attr, {"classify": orig_classify, "closed_on_of": orig_closed_on, "is_quiet": orig_quiet}[attr])
            orr.is_quiet = orig_quiet
    return caught


# --------------------------------------------------------------------------
# the live record, read-only
# --------------------------------------------------------------------------

def live_record(health: Path) -> dict:
    ledger = fl._rows(str(health / "harness_ledger.jsonl"))
    run_on = max((str(r.get("run_on", "")) for r in ledger), default="")
    rs, rec = fl.checker_step(run_on, str(health), write=False)
    orders = latest_orders(str(health))
    findings = latest_findings(str(health))
    # the re-raise the rule would make tonight, for every CLOSED MECHANICAL
    # condition, read from tonight's receipts as the inlet reads them. A
    # CAPABILITY condition is produced only by the nightly's own capability
    # inlet, so whether it was "found again" cannot be read offline: those
    # are COUNTED and named, never guessed (the first form of this reading
    # treated every closed CAP finding as found tonight and read 6).
    closed = [o for o in orders.values() if o.get("status") == "CLOSED"]
    found, cap_closed = [], 0
    for o in closed:
        fid = sorted(o["finding_ids"])[0]
        f = findings.get(fid)
        if not f:
            continue
        if str(f.get("lens", "")) == "CAPABILITY" or "-CAP-" in fid:
            cap_closed += 1
            continue
        found.append(_finding(fid, str(f.get("run_on", "")), str(f.get("lens", "CORRECT"))))
    receipts = [CheckReceipt(**{k: r.get(k) for k in CheckReceipt.__dataclass_fields__ if k in r})
                for r in ledger if all(k in r for k in ("run_on", "checker", "component_no", "question_id", "outcome"))]
    history = [r for r in receipts if r.run_on != run_on]
    tonight = [r for r in receipts if r.run_on == run_on]
    rr = orr.reraise_candidates(found, {f.finding_id for f in found}, orders, history, tonight, run_on)
    return {"run_on": run_on, "live_orders": sum(1 for o in orders.values() if o.get("status") in ("OPEN", "BLOCKED_STALE_LOCATOR")),
            "classes": rec["retirement"], "register_source": rec["register_source"],
            "cl293_would_close": len(rec["orphans_closed"]), "cl293_ids": rec["orphans_closed"],
            "false_dones": len(rec["false_dones"]),
            "cl296_would_reraise": len(rr), "cl296": [(f.finding_id, prev, why[:120]) for f, prev, why in rr],
            "cl296_capability_closed_unreadable_offline": cap_closed,
            "closed_orders": len(closed)}


#: F74 / CL-511 (session A6, 2026-11-19): the run on which preregistration_build.md's DATED live
#: predictions ("Prediction on the live stores (2026-10-19)") were scored: GREEN, every prediction true.
DATED_RECORD = REPO / "artifacts" / "mc_f86_order_retirement" / "run_build_2026-10-19.json"


def prereg_sha1(path: Path) -> str:
    """The SHA-1 over the pre-registration's LF bytes, as written before the first run: a CRLF checkout
    (core.autocrlf, every worktree here) hashed d7fe509b for the recorded 6861ff80 (CL-508's trap)."""
    return hashlib.sha1(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dated_held(record: Path, sha: str) -> bool:
    """The dated predictions held ON THEIR DAY: the committed first-run record is GREEN with every
    prediction true, under the same pre-registration."""
    try:
        d = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    preds = d.get("predictions") or {}
    return (d.get("verdict") == "GREEN" and bool(preds) and all(preds.values())
            and d.get("prereg_build_sha1") == sha)


def live_predictions(live: dict, held: bool) -> dict:
    """F74 / CL-511 (session A6, 2026-11-19), restated as the row grants ("whether the two gates' live
    predictions are then re-pre-registered against the declared set is the builder's, recorded in the
    gate"). `cl293_in_15_19` and `cl296_in_0_2` were counts of the live stores on 2026-10-19; CL-293's
    change closed those 17 orders, so the live count reads 0 for good. They are scored on their own
    day's committed record. On today's stores the one timeless prediction stays scored: no FALSE DONE
    is read except against the live vault's declared keys. Today's counts are reported, not scored."""
    return {"dated_predictions_held": held,
            "no_false_done_without_keys": live["false_dones"] == 0 or live["register_source"] == "live vault"}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--seed", type=int, help="a fresh seed beside the fixed ones")
    ap.add_argument("--health", default=str(REPO / "data" / "health"))
    a = ap.parse_args(argv)
    sha = prereg_sha1(PREREG)
    with tempfile.TemporaryDirectory(prefix="mc_f86_") as td:
        tmp = Path(td)
        p1 = plants(tmp / "run1")
        p2 = plants(tmp / "run2")
        caught = mutants(tmp)
    seeds = list(R24["seeds"]["fixed"]) + ([a.seed] if a.seed else [])
    w = [worlds(s) for s in seeds]
    live = live_record(Path(a.health))
    pred = live_predictions(live, dated_held(DATED_RECORD, sha))
    blind = sorted(m for m, c in caught.items() if not c)
    ok_plants = all(v["ok"] for v in p1.values())
    ok_worlds = all(x["n_violations"] == 0 and x["n_reraise_violations"] == 0 and x["ids_distinct"] for x in w)
    det = p1 == p2
    verdict = "GREEN" if (ok_plants and ok_worlds and det and not blind and all(pred.values())) else "RED"
    print(f"prereg (build) sha1 {sha}")
    for k, v in p1.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:40s} expect {v['expect']!r:40} got {v['got']!r}")
    for x in w:
        print(f"  seed {x['seed']}: classes {x['classes']}; violations {x['n_violations']}; "
              f"reraise {x['reraise']} violations {x['n_reraise_violations']}; ids distinct {x['ids_distinct']} of {x['ids_n']}")
    for m, c in caught.items():
        print(f"  mutant {m:28s} {'caught by ' + ', '.join(c) if c else 'NOT CAUGHT'}")
    print(f"  plants ran twice: {'identical' if det else 'DIFFER'}")
    print(f"  live {live['run_on']}: {live['live_orders']} live orders; classes {live['classes']}; register {live['register_source']}; "
          f"CL-293 would close {live['cl293_would_close']}; false dones {live['false_dones']}; "
          f"CL-296 would re-raise {live['cl296_would_reraise']} {live['cl296']}; predictions {pred}")
    print(f"VERDICT {verdict} — {sum(1 for v in p1.values() if v['ok'])} of {len(p1)} plants as pre-registered, "
          f"{len(caught) - len(blind)} of {len(caught)} mutants caught, {len(w)} seed(s)")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_build_sha1": sha, "plants": p1, "worlds": w, "mutants": caught,
                                 "live": live, "predictions": pred, "verdict": verdict}, indent=1, default=str),
                     os.path.join(a.out, f"run_build_{live['run_on']}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
