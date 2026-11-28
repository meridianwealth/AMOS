r"""F86 / CL-291, CL-293, CL-294 — break-test of the order-retirement design.

    py -3.14 scripts/mc_f86_order_retirement.py            # plants + real record
    py -3.14 scripts/mc_f86_order_retirement.py --out DIR  # also write the JSON

RESEARCH ONLY. Nothing under `adaptive_apex/` changes. The design under test is
pre-registered in `artifacts/mc_f86_order_retirement/preregistration.md`, whose
SHA-1 was recorded before this script first ran. The reference reconciler
below is the design, written out so that it can be refuted. It reads every
detector through the REAL `fix_loop.detector_days` and `fix_loop.is_quiet`, so
a plant cannot pass on a private reading of "quiet".

THE PLANTS (each with a twin that must read differently)
  P1   keyed CL DONE, condition fires after done_on      -> FALSE_DONE
  P1b  fires only on/before done_on, then 3 GREEN        -> RETIRE_WITH_PROOF
  P2   retired, condition GREEN for 5 more nights        -> 0 reopens, idempotent
  P2b  retired, then RED once / AMBER on 3 nights        -> exactly 1 reopen
  P2c  the CURRENT inlet on P2b's world                  -> 0 (the gap, measured)
  P3   keyed CL OPEN, condition quiet                    -> QUIET_UNMARKED, nothing written
  P4   row BUILT-AND-VERIFIED, keyed CL Status OPEN      -> never RETIRE_WITH_PROOF
  P5   fault text names the question id, nothing declared -> UNKEYED
  P6   OPEN order, no fix-loop row, 3 GREEN              -> closes (I54's rule)
  P6b  same, last days UNMEASURED                        -> stays OPEN
  P7   keyed CL DONE, last days UNMEASURED               -> DONE_UNCONFIRMED
  P8   two conditions minted on one first-seen date in two runs
       -> the CURRENT minting collides; a content-derived id does not
DETERMINISM: no clock; every date is a literal or read from a record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import fix_loop as fl                # noqa: E402

PREREG = REPO / "artifacts" / "mc_f86_order_retirement" / "preregistration.md"

# --------------------------------------------------------------------------
# the reference design (pre-registered §0)
# --------------------------------------------------------------------------
UNKEYED, FALSE_DONE, RETIRE, DONE_UNCONFIRMED, QUIET_UNMARKED, OPEN_WORK = (
    "UNKEYED", "FALSE_DONE", "RETIRE_WITH_PROOF", "DONE_UNCONFIRMED",
    "QUIET_UNMARKED", "OPEN_WORK")
BUILT = "BUILT-AND-VERIFIED"


def cl_done(cl: str, disposition: Dict[str, str], verdicts: Dict[str, dict],
            cl_status: Dict[str, str]) -> Tuple[bool, Optional[str], Optional[str]]:
    """(done, done_on, row). R-F86-3: the row verified AND the CL's own
    Status not OPEN — a row can fold a CL it leaves open (CL-29)."""
    row = disposition.get(cl.replace("CL-", ""))
    v = verdicts.get(row or "")
    status = (cl_status.get(cl) or "OPEN").strip("*~ ").upper()
    done = bool(v) and v["state"] == BUILT and not status.startswith("OPEN")
    return done, (v or {}).get("claimed_on"), row


def classify(cond: str, qids: Sequence[str], ledger: List[dict], run_on: str,
             keys: Dict[str, Tuple[str, ...]], disposition, verdicts, cl_status
             ) -> Tuple[str, dict]:
    cls = list(keys.get(cond) or ())
    days = fl.detector_days(ledger, list(qids), run_on, cond) if qids else {}
    quiet = fl.is_quiet(days)
    if not cls:
        return UNKEYED, {"days": days}
    dones = [cl_done(c, disposition, verdicts, cl_status) for c in cls]
    if all(d for d, _, _ in dones):
        done_on = max(str(o) for _, o, _ in dones)
        after = {k: v for k, v in days.items() if k > done_on}      # R-F86-4
        if any(v == "FIRING" for v in after.values()):
            return FALSE_DONE, {"done_on": done_on, "fired": sorted(
                k for k, v in after.items() if v == "FIRING")}
        last = sorted(days)[-fl.QUIET_DAYS:]
        if quiet and all(k > done_on for k in last):
            return RETIRE, {"done_on": done_on, "rows": [r for _, _, r in dones],
                            "cls": cls}
        return DONE_UNCONFIRMED, {"done_on": done_on}
    return (QUIET_UNMARKED if quiet else OPEN_WORK), {"cls": cls}


def orphan_close(order: dict, qids, ledger, run_on, rows: Dict[str, dict]) -> bool:
    """R-F86-2 (CL-293): I54's close rule, offered to an OPEN order with no
    fix-loop row. Nothing else about the rule changes."""
    if order.get("status") != "OPEN" or fl.row_id(order) in rows or not qids:
        return False
    cond = fl.condition_key(sorted(order["finding_ids"])[0])
    return fl.is_quiet(fl.detector_days(ledger, list(qids), run_on, cond))


RED_NOW = ("RED", "ERROR")


def should_reraise(cond: str, qids, ledger: List[dict], closed_on: str,
                   run_on: str) -> bool:
    """A CLOSED condition that returns is raised again by receipt_findings'
    OWN rule, counted only after the close: RED/ERROR at once, AMBER on
    AMBER_PERSISTENCE_DAYS distinct run days."""
    from adaptive_apex.health.receipt_findings import AMBER_PERSISTENCE_DAYS
    reds, ambers = set(), set()
    for r in ledger:
        d = str(r.get("run_on", ""))
        if not (closed_on < d <= run_on):
            continue
        fid = r.get("finding_id")
        mine = (fl.condition_key(fid) == cond) if fid else r.get("question_id") in qids
        if not mine:
            continue
        if r.get("outcome") in RED_NOW:
            reds.add(d)
        elif r.get("outcome") == "AMBER":
            ambers.add(d)
    return bool(reds) or len(ambers) >= AMBER_PERSISTENCE_DAYS


def current_inlet_reraises(finding_id: str, known_ids: Iterable[str]) -> bool:
    """The live rule, quoted from `full_assurance._work_order_machine`:
    `fresh = [f for f in found if f.finding_id not in known]` — orders are cut
    from `fresh` only."""
    return finding_id not in set(known_ids)


def current_order_id(run_on: str, counter: int) -> str:
    """The live minting, quoted from `work_orders.group_by_origin`:
    `order_id=f"WO-{seedf.run_on}-{counter:04d}"`, counter from 0 per call."""
    return f"WO-{run_on}-{counter:04d}"


def content_order_id(first_seen: str, cond: Sequence[str]) -> str:
    """A candidate that cannot collide across conditions: the date kept for
    reading, the suffix derived from the condition itself."""
    h = hashlib.sha1("|".join(sorted(cond)).encode("utf-8")).hexdigest()[:8]
    return f"WO-{first_seen}-{h}"


# --------------------------------------------------------------------------
# planted worlds
# --------------------------------------------------------------------------
COND = "F-MECH-CORRECT-Q99.C1"
QIDS = ["Q99.C1"]


def rec(day: str, outcome: str, cond: str = COND, qid: str = "Q99.C1") -> dict:
    return {"run_on": day, "question_id": qid, "outcome": outcome,
            "detail": "planted", "finding_id": cond}


def days(start: int, n: int) -> List[str]:
    return [f"2026-11-{d:02d}" for d in range(start, start + n)]


DISP = {"901": "PLANT-ROW"}
VERD_BUILT = {"PLANT-ROW": {"state": BUILT, "claimed_on": "2026-11-05", "commit": "abc1234"}}
VERD_NOT = {"PLANT-ROW": {"state": "NOT-CLAIMED", "claimed_on": None, "commit": None}}
KEYS = {COND: ("CL-901",)}


def plants() -> Dict[str, dict]:
    out: Dict[str, dict] = {}

    def run(name, expect, got, detail=None):
        out[name] = {"expect": expect, "got": got, "ok": expect == got,
                     **({"detail": detail} if detail else {})}

    fixed = {"CL-901": "FIXED 2026-11-05"}
    # P1: fires on 11-06, after done_on 11-05
    L = [rec(d, "AMBER") for d in days(1, 5)] + [rec("2026-11-06", "AMBER")] + \
        [rec(d, "GREEN") for d in days(7, 3)]
    c, info = classify(COND, QIDS, L, "2026-11-09", KEYS, DISP, VERD_BUILT, fixed)
    run("P1_false_done", FALSE_DONE, c, info)
    # P1b: fires through 11-05 (== done_on, R-F86-4), then 3 GREEN
    L = [rec(d, "AMBER") for d in days(1, 5)] + [rec(d, "GREEN") for d in days(6, 3)]
    c, info = classify(COND, QIDS, L, "2026-11-08", KEYS, DISP, VERD_BUILT, fixed)
    run("P1b_fired_before_fix_then_quiet", RETIRE, c, info)
    # P2: retired 11-08; GREEN 5 more nights; re-run each night
    reraises = sum(should_reraise(COND, QIDS, L + [rec(d, "GREEN") for d in days(9, k)],
                                  "2026-11-08", f"2026-11-{8 + k:02d}") for k in range(1, 6))
    run("P2_no_reraise_on_unchanged", 0, reraises)
    # P2 idempotence: the classification is a pure read — same input, same output
    a = classify(COND, QIDS, L, "2026-11-08", KEYS, DISP, VERD_BUILT, fixed)
    b = classify(COND, QIDS, L, "2026-11-08", KEYS, DISP, VERD_BUILT, fixed)
    run("P2_idempotent", True, a == b)
    # P2b: one RED after the close -> re-raise; one AMBER -> withheld; three -> re-raise
    run("P2b_red_once_reraises", True,
        should_reraise(COND, QIDS, L + [rec("2026-11-10", "RED")], "2026-11-08", "2026-11-10"))
    run("P2b_amber_once_withheld", False,
        should_reraise(COND, QIDS, L + [rec("2026-11-10", "AMBER")], "2026-11-08", "2026-11-10"))
    run("P2b_amber_three_reraises", True,
        should_reraise(COND, QIDS, L + [rec(d, "AMBER") for d in days(10, 3)],
                       "2026-11-08", "2026-11-12"))
    # P2c: the current inlet on the same return: the finding id is already known
    run("P2c_current_inlet_reraises_a_return", False,
        current_inlet_reraises(COND, known_ids=[COND]))
    # P3: keyed CL OPEN, quiet -> QUIET_UNMARKED; and the gate writes nothing
    c, info = classify(COND, QIDS, [rec(d, "GREEN") for d in days(1, 4)], "2026-11-04",
                       KEYS, DISP, VERD_NOT, {"CL-901": "OPEN"})
    run("P3_fixed_but_unmarked", QUIET_UNMARKED, c, info)
    # P4: row BUILT but the CL's own status OPEN (split fold)
    c, info = classify(COND, QIDS, [rec(d, "GREEN") for d in days(6, 3)], "2026-11-08",
                       KEYS, DISP, VERD_BUILT, {"CL-901": "OPEN"})
    run("P4_split_fold_not_retired", True, c != RETIRE, {"class": c})
    # P5: the fault text names Q99.C1, nothing declared
    c, _ = classify(COND, QIDS, [rec(d, "GREEN") for d in days(6, 3)], "2026-11-08",
                    {}, DISP, VERD_BUILT, fixed)
    run("P5_name_match_not_joined", UNKEYED, c)
    # P6 / P6b: the CL-293 orphan
    order = {"order_id": "WO-2026-11-01-0001", "status": "OPEN", "finding_ids": [COND]}
    run("P6_orphan_quiet_closes", True,
        orphan_close(order, QIDS, [rec(d, "GREEN") for d in days(1, 3)], "2026-11-03", {}))
    run("P6b_orphan_unmeasured_stays", False,
        orphan_close(order, QIDS, [rec(d, "GREEN") for d in days(1, 2)] +
                     [rec("2026-11-03", "SKIPPED")], "2026-11-03", {}))
    run("P6c_orphan_with_row_not_offered", False,
        orphan_close(order, QIDS, [rec(d, "GREEN") for d in days(1, 3)], "2026-11-03",
                     {fl.row_id(order): {"state": "OPEN"}}))
    # P7: DONE, last days UNMEASURED
    c, _ = classify(COND, QIDS, [rec(d, "GREEN") for d in days(6, 1)] +
                    [rec(d, "SKIPPED") for d in days(7, 2)], "2026-11-08",
                    KEYS, DISP, VERD_BUILT, fixed)
    run("P7_done_unmeasured", DONE_UNCONFIRMED, c)
    # P8: two runs file findings first seen on one date
    a1 = current_order_id("2026-09-17", 1)          # run 1, condition A
    b1 = current_order_id("2026-09-17", 1)          # run 2, condition B
    run("P8_current_minting_collides", True, a1 == b1)
    run("P8_content_id_does_not", False,
        content_order_id("2026-09-17", ["F-CAP-replay-OPP-2026-09-02-1"]) ==
        content_order_id("2026-09-17", ["F-MECH-ALIVE-WATCH.funnel_creation"]))
    return out


# --------------------------------------------------------------------------
# the real record, read-only
# --------------------------------------------------------------------------
def real_record(health: Path, run_on: str) -> dict:
    from adaptive_apex.health.closure_chain import latest_findings, latest_orders
    orders = latest_orders(str(health))
    findings = latest_findings(str(health))
    by_cond = {}
    for fid in sorted(findings, key=lambda k: str(findings[k].get("run_on", ""))):
        by_cond[fl.condition_key(fid)] = findings[fid]
    cp, ap = fl.loop_paths(str(health))
    rows = fl.fold(fl._rows(cp), fl._rows(ap))
    ledger = fl._rows(str(health / "harness_ledger.jsonl"))
    try:
        from adaptive_apex.governance.id_registry import CONDITION_FAULTS as keys
    except ImportError:
        keys = {}                       # the proposed map does not exist yet
    tally, orphan, keyed = Counter(), [], 0
    for o in orders.values():
        if o.get("status") not in ("OPEN", "BLOCKED_STALE_LOCATOR"):
            continue
        cond = fl.condition_key(sorted(o["finding_ids"])[0])
        keyed += cond in keys
        qids = list((by_cond.get(cond) or {}).get("question_ids") or [])
        c, _ = classify(cond, qids, ledger, run_on, keys, {}, {}, {})
        tally[c] += 1
        if orphan_close(o, qids, ledger, run_on, rows):
            orphan.append(o["order_id"])
    return {"run_on": run_on, "map_present": bool(keys), "classes": dict(tally), "keyed_live": keyed,
            "cl293_would_close": len(orphan), "cl293_ids": sorted(orphan)}


# --------------------------------------------------------------------------
# mutants: each breaks ONE clause of the design; the plants must catch each
# --------------------------------------------------------------------------
def _mutants():
    g = globals()

    def m_same_day_after():                       # R-F86-4 off
        def cl(cond, qids, ledger, run_on, keys, disp, verd, st):
            c, i = _ORIG["classify"](cond, qids, ledger, run_on, keys, disp, verd, st)
            if c == RETIRE and any(v == "FIRING" and k >= i["done_on"] for k, v in
                                   fl.detector_days(ledger, list(qids), run_on, cond).items()):
                return FALSE_DONE, i
            return c, i
        return {"classify": cl}

    def m_row_only():                             # R-F86-3 off: the CL's own status ignored
        def done(cl, disp, verd, st):
            return _ORIG["cl_done"](cl, disp, verd, {cl: "FIXED"})
        return {"cl_done": done}

    def m_done_alone_retires():                   # retire without the detector
        def cl(cond, qids, ledger, run_on, keys, disp, verd, st):
            c, i = _ORIG["classify"](cond, qids, ledger, run_on, keys, disp, verd, st)
            return (RETIRE, i) if c == DONE_UNCONFIRMED else (c, i)
        return {"classify": cl}

    def m_name_match_joins():                     # the key inferred from text
        def cl(cond, qids, ledger, run_on, keys, disp, verd, st):
            keys = dict(keys) or {cond: ("CL-901",)}
            return _ORIG["classify"](cond, qids, ledger, run_on, keys, disp, verd, st)
        return {"classify": cl}

    def m_orphan_ignores_row():
        def oc(order, qids, ledger, run_on, rows):
            return _ORIG["orphan_close"](order, qids, ledger, run_on, {})
        return {"orphan_close": oc}

    def m_reraise_counts_history():               # pre-close days counted
        def rr(cond, qids, ledger, closed_on, run_on):
            return _ORIG["should_reraise"](cond, qids, ledger, "0000-00-00", run_on)
        return {"should_reraise": rr}

    def m_amber_at_once():
        def rr(cond, qids, ledger, closed_on, run_on):
            return any(closed_on < str(r["run_on"]) <= run_on and r["outcome"] in
                       ("AMBER", "RED", "ERROR") for r in ledger)
        return {"should_reraise": rr}

    def m_quiet_without_unmeasured_guard():       # SKIPPED read as GREEN
        def oc(order, qids, ledger, run_on, rows):
            led = [dict(r, outcome="GREEN") if r["outcome"] == "SKIPPED" else r for r in ledger]
            return _ORIG["orphan_close"](order, qids, led, run_on, rows)
        return {"orphan_close": oc}

    return {k[2:]: v for k, v in locals().items() if k.startswith("m_")}


_ORIG: Dict[str, object] = {}


def run_mutants() -> Dict[str, List[str]]:
    names = ("classify", "cl_done", "orphan_close", "should_reraise")
    g = globals()
    _ORIG.update({n: g[n] for n in names})
    caught: Dict[str, List[str]] = {}
    try:
        for name, make in _mutants().items():
            g.update(_ORIG)
            g.update(make())
            caught[name] = sorted(k for k, v in plants().items() if not v["ok"])
    finally:
        g.update(_ORIG)
    return caught


#: F74 / CL-511 (session A6, 2026-11-19): the run on which the pre-registration's DATED live predictions
#: were scored ("17 measured today", preregistration.md, recorded 2026-10-16): GREEN, every prediction true.
DATED_RECORD = REPO / "artifacts" / "mc_f86_order_retirement" / "run_2026-10-16.json"


def prereg_sha1(path: Path) -> str:
    """The pre-registration's SHA-1 over its LF bytes, as written before the first run: a CRLF
    checkout (core.autocrlf, every worktree here) hashed 9d747094 for the recorded 9b33a7f9 (CL-508's
    trap in mc_cl199, the same fix)."""
    return hashlib.sha1(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dated_held(record: Path, sha: str) -> bool:
    """The dated predictions held ON THEIR DAY: the committed first-run record is GREEN with every
    prediction true, under the same pre-registration."""
    try:
        d = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    preds = d.get("predictions") or {}
    return d.get("verdict") == "GREEN" and bool(preds) and all(preds.values()) and d.get("prereg_sha1") == sha


def live_predictions(real: dict, held: bool) -> dict:
    """F74 / CL-511 (session A6, 2026-11-19), the live predictions restated as the row grants
    ("whether the two gates' live predictions are then re-pre-registered against the declared set is
    the builder's, recorded in the gate"). They were `all_unkeyed` (UNKEYED == every live order) and
    `cl293_in_15_19`, both counts of the live stores on 2026-10-16. CL-293's change closed those 17
    orders, so the live count is 0 for good, and the first declared key makes `all_unkeyed` false by
    design. Now: the dated predictions are scored on their own day's committed record; on today's
    stores, every live order whose condition is NOT declared reads UNKEYED, never joined by name. The
    CL-293 count is reported, not scored."""
    live = sum(real["classes"].values())
    return {"undeclared_unkeyed": real["classes"].get(UNKEYED, 0) == live - real.get("keyed_live", 0),
            "dated_predictions_held": held}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--run-on", default="2026-10-16")
    ap.add_argument("--health", default=str(REPO / "data" / "health"))
    a = ap.parse_args(argv)
    sha = prereg_sha1(PREREG)
    p = plants()
    real = real_record(Path(a.health), a.run_on)
    pred = live_predictions(real, dated_held(DATED_RECORD, sha))
    mutants = run_mutants()
    blind = sorted(m for m, c in mutants.items() if not c)
    verdict = ("GREEN" if all(v["ok"] for v in p.values()) and all(pred.values())
               and not blind else "RED")
    print(f"prereg sha1 {sha}")
    for k, v in p.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:42s} expect {v['expect']!r:22} got {v['got']!r}")
    for m, c in mutants.items():
        print(f"  mutant {m:32s} {'caught by ' + ', '.join(c) if c else 'NOT CAUGHT'}")
    print(f"  real {real['run_on']}: {real['classes']}; keyed {real['keyed_live']}; CL-293 change would close "
          f"{real['cl293_would_close']} (reported); predictions {pred}")
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_sha1": sha, "plants": p, "mutants": mutants,
                                 "real": real, "predictions": pred, "verdict": verdict},
                                indent=1, default=str),
                     os.path.join(a.out, f"run_{a.run_on}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
