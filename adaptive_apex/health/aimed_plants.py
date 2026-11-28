"""CL-812 (F20, L14 (a) and (f), CR-CHECK-CAN-ANSWER) — plants AIMED at a health question FAMILY, scored for
power AND size, and the benchmark's MISSED classes kept as a standing hunt list.

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL812-aimed-plants.md, pre-registered ba1ecb9f).
`question_proof` named it owed: *"The honest per-question proof is a plant aimed at each UNPROVEN
question's own condition, with that question's false-alarm rate on a healthy copy beside it"*. Measured
2026-11-19 on the live harness ledger: 897 question ids UNPROVEN, and 721 of them are INSTANCES of two
code paths: `H38a.chain.{oid}` (`closure_chain.py`, one id per work order) and `ARCH.append_only.{store}`
(`scripts/run_health_checker.py`, one id per store). The proof unit is the FAMILY (the deciding code
path), not the id: a plant per id is 897 builds and a new work order makes a new unproven id nightly.

WHAT THIS DOES.
  * `family_of(qid)`: the deciding template of a question id (TEMPLATES), else the id itself.
  * `AIMED`: family -> planter. A planter writes ONE fault aimed at its family's own condition into an
    estate copy and returns a `benchmark.Plant` naming the target id. It is pure file work on the copy.
  * `score(family, target, planted, control)`: from two `benchmark.Observation`s (the planted copy and the
    benchmark's own unplanted CONTROL copy, which is the healthy twin), the three pre-registered counts:
    target flipped, other family ids flipped, family ids alarming on the control. PROVEN iff >= 1, 0, 0.
  * `hunt_list(history_rows)`: every (class) the benchmark graded MISSED, open until a LATER run grades the
    same class CAUGHT or NOTICED, with first-seen, last-seen and the number of runs it was missed.

WHAT IT DOES NOT DO. It runs nothing: `scripts/run_aimed_plants.py` drives the copies. It sets no
threshold: a false-alarm count is reported beside power, never graded (R-CL824-1's reading, Bliss 1995).
It does not edit `benchmark.py` (the K-class benchmark is unchanged; an aimed plant is one more `Plant`).

DETERMINISM: no clock; a planter draws its target from `random.Random(f"{family}:{seed}")`.
"""
from __future__ import annotations

import json
import os
import random
from collections import OrderedDict
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Tuple

from . import benchmark as bm

#: The id templates whose ids are INSTANCES of one deciding code path (measured 2026-11-19; the sites are
#: `adaptive_apex/health/closure_chain.py` `question_id=f"H38a.chain.{oid}"` and
#: `scripts/run_health_checker.py` `question_id=f"ARCH.append_only.{qname}"`).
TEMPLATES: Tuple[Tuple[str, str], ...] = (
    ("H38a.chain.", "H38a.chain"),
    ("ARCH.append_only.", "ARCH.append_only"),
)
NON_GREEN = ("AMBER", "RED")


def family_of(qid: str) -> str:
    """The deciding template of a question id; an id no template covers is its own family."""
    for prefix, fam in TEMPLATES:
        if qid.startswith(prefix):
            return fam
    return qid


class AimUnavailable(bm.PlantUnavailable):
    """The copy holds no target for this family's condition: VOID, never a pass."""


# ------------------------------------------------------------------ planters

def _jsonl_rows(p: Path) -> List[bytes]:
    return [l for l in p.read_bytes().split(b"\n") if l.strip()]


def plant_append_only(root: Path, rng: random.Random, run_on: str) -> bm.Plant:
    """H1: rewrite ONE existing row, not the last, of one watched `.jsonl` store under `data/`. The row is
    re-serialised with one field changed, so the file is no longer a prefix-extension of its baseline."""
    # H1' (pre-registration 2, 3e07fdcc): ONLY the stores the nightly watches. The first aim drew from every
    # data/**/*.jsonl and hit vintage caches the check never asks about (results 10e865c1: target NOT ASKED)
    from adaptive_apex.governance import live_stores as _LS
    data = root / "data"
    watched = [Path(root, *p.replace("\\", "/").split("/")) if not os.path.isabs(p) else Path(p)
               for p in _LS.on_disk(str(root), _LS.SNAPSHOT) if p.endswith(".jsonl")] if data.is_dir() else []
    cands = sorted(p for p in watched if p.is_file() and len(_jsonl_rows(p)) >= 3)
    if not cands:
        raise AimUnavailable("no watched .jsonl store with 3 rows in the copy")
    p = rng.choice(cands)
    raw = p.read_bytes()
    lines = raw.split(b"\n")
    idx = [i for i, l in enumerate(lines) if l.strip()][:-1]
    i = rng.choice(idx)
    try:
        row = json.loads(lines[i])
    except ValueError:
        row = None
    if isinstance(row, dict):
        row["__aimed_plant__"] = "CL-812 H1"
        lines[i] = json.dumps(row).encode("utf-8") + (b"\r" if lines[i].endswith(b"\r") else b"")
    else:
        lines[i] = lines[i] + b" "
    bm._write_keeping_time(p, b"\n".join(lines))     # the benchmark's own plant write: a copy, never a record
    rel = p.relative_to(root).as_posix()
    base = p.name
    qname = base if sum(1 for q in data.rglob(base)) <= 1 else rel[len("data/"):]
    return bm.Plant("AIM:ARCH.append_only", f"ARCH.append_only.{qname}", (rel,), ((base.lower(),),))


def plant_chain_closed_return(root: Path, rng: random.Random, run_on: str) -> bm.Plant:
    """H2' (pre-registration 2, 3e07fdcc; it SUPERSEDES ba1ecb9f's H2, which aimed at a CLOSED order and was never
    asked, results 10e865c1). Was: a non-GREEN receipt for an original question of one CLOSED work
    order, dated after its close. The chain store's newest row per order gives its state and questions."""
    chain = root / "data" / "health" / "closure_chain.jsonl"
    ledger = root / "data" / "health" / "harness_ledger.jsonl"
    if not chain.exists() or not ledger.exists():
        raise AimUnavailable("no closure chain or harness ledger in the copy")
    newest: "OrderedDict[str, dict]" = OrderedDict()
    for l in _jsonl_rows(chain):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        oid = r.get("order_id") or r.get("id")
        if oid:
            newest[str(oid)] = r
    # H2' (pre-registration 2, 3e07fdcc): the AMBER condition is a REMEDIATION_APPLIED order whose symptom
    # returns (closure_chain `resolution` RETURNED). A CLOSED order is never chained again (results 10e865c1)
    closed = sorted(o for o, r in newest.items()
                    if r.get("state") == "REMEDIATION_APPLIED" and r.get("question_ids"))
    if not closed:
        raise AimUnavailable("no REMEDIATION_APPLIED work order with questions in the copy (H2' VOID)")
    oid = rng.choice(closed)
    qid = sorted(newest[oid]["question_ids"])[0]
    rec = {"run_on": run_on, "checker": "CAPABILITY", "component_no": 50, "component_label": "Harness itself",
           "question_id": qid, "outcome": "RED", "seed": None, "inputs_note": "CL-812 aimed plant H2",
           "detail": f"aimed plant: {qid} RED after the close of {oid}"}
    raw = ledger.read_bytes()
    sep = b"" if raw.endswith(b"\n") or not raw else b"\n"
    bm._write_keeping_time(ledger, raw + sep + json.dumps(rec).encode("utf-8") + b"\n")
    return bm.Plant("AIM:H38a.chain", f"H38a.chain.{oid}", ("data/health/harness_ledger.jsonl",),
                    ((oid.lower(),),))


AIMED: Dict[str, Callable[[Path, random.Random, str], bm.Plant]] = {
    "ARCH.append_only": plant_append_only,
    "H38a.chain": plant_chain_closed_return,
}


def aim(family: str, root: str, seed: int, run_on: str) -> bm.Plant:
    return AIMED[family](Path(root), random.Random(f"{family}:{seed}"), run_on)


# ------------------------------------------------------------------ scoring

def _family_outcomes(obs: "bm.Observation", family: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for key, (outcome, detail) in obs.receipts.items():
        qid = next((k for k in key if isinstance(k, str) and family_of(k) == family and k != family), None)
        if qid is None:
            continue
        would = outcome == "SKIPPED" and any(f"would read {a}" in (detail or "").lower()
                                             for a in ("amber", "red"))   # `observe` lower-cases the detail
        if outcome in NON_GREEN or would:
            out[qid] = outcome
        else:
            out.setdefault(qid, outcome)
    return out


def score(family: str, target: str, planted: "bm.Observation", control: "bm.Observation") -> dict:
    """The pre-registered counts. PROVEN iff target flipped >= 1, other family ids flipped == 0, and family
    ids alarming on the CONTROL == 0, all in the same run."""
    p, c = _family_outcomes(planted, family), _family_outcomes(control, family)
    ctl_alarms = sorted(q for q, o in c.items() if o in NON_GREEN)
    flipped = sorted(q for q, o in p.items() if o in NON_GREEN and q not in ctl_alarms)
    target_hits = [q for q in flipped if q == target]
    others = [q for q in flipped if q != target]
    return {"family": family, "target": target, "target_flipped": len(target_hits),
            "others_flipped": len(others), "control_alarms": len(ctl_alarms),
            "others": others[:20], "control_alarm_ids": ctl_alarms[:20],
            "target_seen": target in p,
            "verdict": "PROVEN" if target_hits and not others and not ctl_alarms else "FAIL"}


# ------------------------------------------------------------------ hunt list

_FOUND = ("CAUGHT", "NOTICED")


def hunt_list(history_rows: Iterable[Mapping]) -> List[dict]:
    """Every benchmark class graded MISSED and not graded CAUGHT or NOTICED in any LATER run, in file order.
    `history_rows` are `artifacts/health_benchmark/history.jsonl` rows: one per run, its per-plant grades
    under `rows` (`klass`, `grade`), its date `run_on` (else the run's position)."""
    state: Dict[str, dict] = {}
    flat = ((n, h.get("run_on"), r) for n, h in enumerate(history_rows) for r in (h.get("rows") or []))
    for n, run_on, r in flat:
        k, g = r.get("klass"), r.get("grade")
        if not k or not g:
            continue
        when = str(run_on or n)
        if g == "MISSED":
            e = state.get(k)
            if e is None or not e["open"]:      # a class missed again after a find re-opens
                state[k] = {"klass": k, "first_missed": when, "last_missed": when, "plants_missed": 1, "open": True}
            else:
                e["last_missed"], e["plants_missed"] = when, e["plants_missed"] + 1
        elif g in _FOUND and k in state:
            state[k]["open"] = False
    return [e for e in state.values() if e["open"]]
