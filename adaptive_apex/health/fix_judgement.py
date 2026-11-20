"""The JUDGEMENT AUDIT of the fault-to-fix loop — making a wrong judgement
catchable at the audit, not only a missing artefact (research/R-JUDGE-audit.md;
ratified by Hussain 2026-10-05, addendum 587).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The fix loop (addendum 583) checks
that the agent's work EXISTS; it cannot check that the judgement in it is
RIGHT. On this session's own record six wrong judgements split into two kinds:
four caught by a known answer or a falsified claim, two MISREADINGS OF THE
RECORD caught only by the owner's question (premature closure, Graber 2005).
What the system did in the gap's absence: shipped the judgement unexamined.

**THE FOUR MECHANISMS (each checks something other than presence):**

1. **A forced DIFFERENTIAL + PRE-MORTEM** — `diagnosed` must name the fault
   class, the locus, the gap, and at least one ALTERNATIVE gap; the research
   note must carry Differential, Pre-mortem, Route, Gap, Reconciliation and
   Classification sections (Graber 2005, A; Mitchell, Russo & Pennington
   1989, A; the effect on errors MADE is pre-registered here, E).
2. **A FALSIFIABLE FIX CONTRACT** — `contracted`, written before `proved`:
   the receipts that WILL go quiet, the receipts that must NOT move, and the
   date by which. The checker scores it at closure: the quiet set GREEN on the
   closing day and nothing in the must-not-move set FIRING since the contract
   = kept; otherwise BROKEN, whatever the alarm did (Mellers 2014, A; Nosek
   2018, A). `HC.fixloop.contract`.
3. **A BLIND RE-DERIVATION with a THIRD READER** — a reader who has NOT seen
   the agent's diagnosis names the class and locus from the evidence pack
   (`scripts/fix_loop.py pack`) under an assigned PERSPECTIVE — R4's steps 4–6
   made into reading perspectives: `consumer`, `store`, `ruling` (Basili
   1996, A). It writes its own log (one file per writer, addendum 582). Agree
   (same class, same locus) → AGREED; disagree → a SECOND reader with another
   perspective; still disagree → SITTING (the owner). Required on the top
   quarter of the engineering queue by exposure, and on EVERY row while the
   drift detector is on. Knight & Leveson 1986 (A, contrary) and self-
   preference (B): the reader runs with a different perspective and, where
   available, a different model — stated, not enforceable here.
4. **DRIFT FROM REAL ROWS, NOT SEALED CANARIES.** The ratified canaries were
   BREAK-TESTED and DROPPED (addendum 587): a planted fault lives in a COPY,
   so an agent with read access to the live estate can tell a canary from a
   real fault — they would measure exam behaviour, not judgement (Hawthorne).
   Their honest replacement (Gama et al. 2014, A — drift from delayed labels):
   the observed error rate on REAL rows — a blind disagreement now, a broken
   contract at closure — against a bound DERIVED from its own baseline
   (baseline + 2 standard errors of a window). Over the bound → `HC.fixloop.drift`
   AMBER and the blind read is required on every row. Simulated
   (`scripts/mc_judgement_audit.py` V4): 77–84% of wrong judgements caught at
   the audit, 9–23 owner items in 4,000 rows.

`HC.fixloop.drill` audits every RECORDED row for its artefacts (diagnosed,
contracted, a conforming note, plant and twin, a commit) — the record, never
the agent's account (R-DRILL proposal 4).

**HONEST LIMITS.** A reader's blindness rests on its using the pack; a log
cannot prove what a session read. Presence of the differential is checked,
not its quality. The drift detector's baseline needs DRIFT_MIN_OBS observed
rows — chosen a priori at 30 against the simulation's 300, because this
estate's throughput is rows a day, not hundreds; it reads SKIPPED (unmeasured)
until then (R4 c).

DETERMINISM: dates threaded; no clock.
"""
from __future__ import annotations

import json
import os
import re
import sys
from typing import Dict, List, Optional, Tuple

from adaptive_apex.governance.locked_append import append_line

from .ledger import CheckReceipt

READER_LOG = "reader_events.jsonl"
PERSPECTIVES = ("consumer", "store", "ruling")
NOTE_SECTIONS = ("Differential", "Pre-mortem", "Route", "Gap", "Reconciliation", "Classification")
BLIND_TOP_SHARE = 0.25          # the top quarter by exposure (R-JUDGE §3; simulated)
DRIFT_MIN_OBS = 30              # a priori (see the docstring)
DRIFT_WINDOW = 20               # a priori, scaled with DRIFT_MIN_OBS
CONTRACT_RECENT_DAYS = 7        # a broken contract is AMBER for a week, then counted in the calibration
_KLASS = re.compile(r"^K(\d{2}|00:[a-z]+)$")
COMPONENT = (50, "Harness itself")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _rows(path):
    from .fix_loop import _rows as rows
    return rows(path)


def reader_path(health_root: str) -> str:
    from .fix_loop import LOOP_DIR
    return os.path.join(health_root, LOOP_DIR, READER_LOG)


def _norm_locus(p: str) -> str:
    return str(p or "").strip().replace("\\", "/").lower().lstrip("./")


def agree(a: dict, b: dict) -> bool:
    """Same locus — mechanical, so the verdict is not a third judgement.

    ~~Same fault class and same locus~~ *(struck 2026-11-10, CL-618 RULED by
    Hussain, option (b), "cl 618 yes", ledger 7f6ce407):* a blind read agrees
    on the FILE; its class is recorded beside it (`class_agrees`), and a class
    difference alone sends a row to no second reader. Measured before the
    ruling (MILESTONE_LEDGER.md, the dated note under addendum 1122): across 12
    blind reads of two fixed faults the file was right on 6, and the exact
    class matched with the right file on none, because readers do not share
    the choice between the K00 reasons."""
    return _norm_locus(a.get("locus")) == _norm_locus(b.get("locus")) != ""


def class_agrees(a: dict, b: dict) -> bool:
    """The fault class, recorded beside the agreement and never required for it
    (CL-618)."""
    return str(a.get("klass", "")).upper() == str(b.get("klass", "")).upper() != ""


def load_reads(health_root: str) -> Dict[str, Dict[int, List[dict]]]:
    out: Dict[str, Dict[int, List[dict]]] = {}
    for e in _rows(reader_path(health_root)):
        if e.get("who") != "reader" or e.get("verb") != "read":
            continue
        from .fix_loop import canon_row
        out.setdefault(canon_row(e.get("row")), {}).setdefault(int(e.get("inst") or 0), []).append(e)
    return out


# --------------------------------------------------------------------------
# the drill note
# --------------------------------------------------------------------------

def drill_note_gaps(note_path: Optional[str], repo_root: str = REPO) -> List[str]:
    """What the research note lacks: the file, the three legs + Agreement
    (r24_conformance), and the six judgement sections."""
    if not note_path:
        return ["no research note named"]
    p = note_path if os.path.isabs(note_path) else os.path.join(repo_root, note_path)
    if not os.path.exists(p):
        return [f"the note {note_path} does not exist"]
    text = open(p, encoding="utf-8", errors="replace").read()
    gaps = []
    sys.path.insert(0, os.path.join(repo_root, "tools"))
    try:
        import r24_conformance as r24
        # F236 / CL-888: a note first committed after the build is read by its declared simulation line; only
        # a note in this repository's own research/ folder is one the cutover record can speak for
        inside = (os.path.normcase(os.path.dirname(os.path.abspath(p)))
                  == os.path.normcase(os.path.join(os.path.abspath(repo_root), "research")))
        gaps += r24.note_findings(os.path.basename(p), text, r24.disk_reader(repo_root),
                                  r24.load_cutover(repo_root) if inside else None)[0]
    except ImportError:
        gaps.append("tools/r24_conformance.py could not be imported — legs unchecked")
    heads = [l.lower() for l in text.splitlines() if l.lstrip().startswith("#") or l.startswith("**")]
    for sec in NOTE_SECTIONS:
        if not any(sec.lower() in h for h in heads):
            gaps.append(f"no '{sec}' section")
    return gaps


# --------------------------------------------------------------------------
# blind reads
# --------------------------------------------------------------------------

def blind_required(row_id: str, q: List[dict], drift_on: bool) -> bool:
    if drift_on:
        return True
    eng = [x["row"] for x in q if x.get("role") == "engineering"]
    top = max(1, int(round(len(eng) * BLIND_TOP_SHARE))) if eng else 0
    return row_id in eng[:top]


def blind_verdict(r: dict, reads: Dict[int, List[dict]], required: bool) -> str:
    cur = r["instance"]
    if not required:
        return "NOT_REQUIRED"
    diag = r.get("diagnosed", {}).get(cur)
    if not diag:
        return "NO_DIAGNOSIS"
    rs = [x for x in (reads or {}).get(cur, [])]
    if not rs:
        return "AWAITING_READ"
    if agree(diag, rs[0]):
        return "AGREED"
    second = [x for x in rs[1:] if x.get("reader_id") != rs[0].get("reader_id")
              and x.get("perspective") != rs[0].get("perspective")]
    if not second:
        return "AWAITING_THIRD"
    return "AGREED" if agree(diag, second[0]) else "SITTING"


def reader_event(health_root: str, *, row: str, on: str, klass: str, locus: str, gap: str,
                 perspective: str, reader_id: str) -> dict:
    from .fix_loop import load
    if perspective not in PERSPECTIVES:
        raise ValueError(f"perspective must be one of {PERSPECTIVES}")
    if not _KLASS.match(klass or ""):
        raise ValueError(f"klass {klass!r} is not a benchmark class (K01..K18 or K00:<reason>)")
    if not reader_id or reader_id.lower() in ("agent", "builder"):
        raise ValueError("a reader names itself, and is not the agent that builds the row")
    from .fix_loop import canon_row
    row = canon_row(row)
    r = load(health_root).get(row)
    if r is None or r["state"] in ("CLOSED", "CLOSED_WITHOUT_PROOF", "UNKNOWN"):
        raise ValueError(f"{row} is not a live row")
    prior = load_reads(health_root).get(row, {}).get(r["instance"], [])
    if any(p.get("reader_id") == reader_id for p in prior):
        raise ValueError(f"{reader_id} has already read {row}; a second read must be a different reader")
    if any(p.get("perspective") == perspective for p in prior):
        raise ValueError(f"the {perspective} perspective has already read {row}; the next reader takes another")
    e = {"row": row, "who": "reader", "verb": "read", "inst": r["instance"], "on": on, "klass": klass,
         "locus": locus, "gap": gap, "perspective": perspective, "reader_id": reader_id}
    append_line(reader_path(health_root), json.dumps(e, sort_keys=True))
    return e


# --------------------------------------------------------------------------
# the agent's preconditions
# --------------------------------------------------------------------------

def drift_state(rows: Dict[str, dict], health_root: str, det) -> Tuple[Optional[bool], str]:
    """(on | off | None if unmeasured, the reading) from REAL rows: a first
    blind read that disagreed, or a contract broken at closure."""
    reads = load_reads(health_root)
    obs: List[Tuple[str, int]] = []
    for r in rows.values():
        for inst, rs in reads.get(r["row"], {}).items():
            d = r.get("diagnosed", {}).get(inst)
            if d and rs:
                obs.append((str(rs[0].get("on")), 0 if agree(d, rs[0]) else 1))
        for inst, c in r.get("contracted", {}).items():
            if inst in r["closed"]:
                kept, _why = score_contract(r, inst, det)
                obs.append((str(r["closed"][inst]), 0 if kept else 1))
    obs.sort()
    if len(obs) < DRIFT_MIN_OBS:
        return None, f"UNMEASURED — {len(obs)} observed judgements of the {DRIFT_MIN_OBS} the baseline needs"
    base = [x for _d, x in obs[:DRIFT_MIN_OBS]]
    p0 = sum(base) / len(base)
    recent = [x for _d, x in obs[-DRIFT_WINDOW:]]
    rate = sum(recent) / len(recent)
    bound = p0 + 2 * (max(p0 * (1 - p0), 0.01) / DRIFT_WINDOW) ** 0.5
    return rate > bound, (f"observed error rate {rate:.2f} over the last {len(recent)} judgements against "
                          f"a bound of {bound:.2f} (baseline {p0:.2f} from the first {DRIFT_MIN_OBS}, + 2 s.e.)")


def ledger_detector(health_root: str, on: str):
    """The checker's detector over the harness ledger, cached per question set."""
    from .fix_loop import detector_days
    ledger_rows = _rows(os.path.join(health_root, "harness_ledger.jsonl"))
    cache: Dict[str, Dict[str, str]] = {}

    def det(qids, condition=None):
        k = "|".join(sorted(qids)) + "#" + str(condition)
        if k not in cache:
            cache[k] = detector_days(ledger_rows, list(qids), on, condition)
        return cache[k]
    return det


def check_agent_event(health_root: str, rows: Dict[str, dict], r: dict, verb: str, on: str,
                      fields: dict) -> None:
    """Raise ValueError naming every missing precondition — the tool refuses
    the step, it does not trust the agent's account (poka-yoke, R-DRILL)."""
    cur = r["instance"]
    why: List[str] = []
    if verb == "diagnosed":
        if not _KLASS.match(str(fields.get("klass") or "")):
            why.append("klass must be a benchmark class (K01..K18 or K00:<reason>)")
        if not str(fields.get("locus") or "").strip():
            why.append("locus (the file or store the gap lives in) is required")
        if len(str(fields.get("gap") or "")) < 40:
            why.append("gap must name what is missing and what the system does today (>= 40 chars)")
        alts = [a for a in (fields.get("alternatives") or []) if str(a).strip()]
        if not alts:
            why.append("the differential needs at least one ALTERNATIVE gap (premature closure, Graber 2005)")
    elif verb == "contracted":
        if cur not in r.get("diagnosed", {}):
            why.append("a contract follows a diagnosis — `diagnosed` first")
        if not (fields.get("quiet") or []):
            why.append("the contract names at least one receipt that WILL go quiet")
        if not (fields.get("unmoved") or []):
            why.append("the contract names at least one receipt that must NOT move (else it cannot be broken)")
        if not fields.get("by") or str(fields.get("by")) < on:
            why.append("the contract carries a date by which, not before today")
    elif verb == "proved":
        if cur not in r.get("diagnosed", {}):
            why.append("no `diagnosed` for this instance")
        if cur not in r.get("contracted", {}):
            why.append("no `contracted` for this instance — the contract is written BEFORE the proof")
        gaps = drill_note_gaps(fields.get("note"))
        if gaps:
            why.append("the research note: " + "; ".join(gaps))
        from .fix_loop import queue
        q = queue(rows, on)
        drift_on, _ = drift_state(rows, health_root, ledger_detector(health_root, on))
        v = blind_verdict(r, load_reads(health_root).get(r["row"], {}),
                          blind_required(r["row"], q, bool(drift_on)))
        if v not in ("AGREED", "NOT_REQUIRED"):
            why.append(f"the blind read reads {v}" + (" — the row goes to the sitting" if v == "SITTING" else ""))
    if why:
        raise ValueError(f"{verb} refused for {r['row']}: " + " | ".join(why))


# --------------------------------------------------------------------------
# the checker's scoring
# --------------------------------------------------------------------------

def score_contract(r: dict, inst: int, det) -> Tuple[bool, str]:
    c = r.get("contracted", {}).get(inst) or {}
    closed_on = r["closed"].get(inst)
    if closed_on is None:
        return True, "open"
    quiet = list(c.get("quiet") or [])
    unmoved = list(c.get("unmoved") or [])
    bad = []
    # I58 / CL-108: a question that is one of the ROW's own is read for the
    # row's condition, never by prefix across every module of its gap class
    from .fix_loop import row_condition
    own = set((r.get("meta") or {}).get("question_ids") or [])

    def read(qid):
        return det([qid], row_condition(r["row"])) if qid in own else det([qid])
    for qid in quiet:
        days = read(qid)
        if days.get(closed_on) != "GREEN":
            bad.append(f"{qid} was not GREEN on the closing day ({days.get(closed_on, 'no receipt')})")
    since = str(c.get("on") or "")
    for qid in unmoved:
        fired = [d for d, v in read(qid).items() if since <= d <= closed_on and v == "FIRING"]
        if fired:
            bad.append(f"{qid} MOVED (fired on {fired[0]}) though the contract said it would not")
    by = str(c.get("by") or "")
    if by and closed_on > by:
        bad.append(f"closed {closed_on}, after the contract's date {by}")
    return (not bad), ("; ".join(bad) if bad else "kept")


def _r(run_on, qid, outcome, detail, note) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def judgement_receipts(rows: Dict[str, dict], q: List[dict], run_on: str, det, health_root: str,
                       events: List[dict]) -> List[CheckReceipt]:
    from .fix_loop import _days_between
    note = "fix_loop agent + reader + checker logs, folded; harness ledger"
    out: List[CheckReceipt] = []
    # contracts
    kept = broken = 0
    recent_broken, expired = [], []
    for r in rows.values():
        for inst, c in r.get("contracted", {}).items():
            if inst in r["closed"]:
                ok, why = score_contract(r, inst, det)
                kept += ok
                broken += (not ok)
                if not ok and _days_between(r["closed"][inst], run_on) <= CONTRACT_RECENT_DAYS:
                    recent_broken.append(f"{r['row']}#{inst}: {why}")
            elif inst == r["instance"] and c.get("by") and run_on > str(c["by"]):
                expired.append(f"{r['row']}#{inst}: open past its contract date {c['by']}")
    calib = (f"contracts kept {kept}, broken {broken}" +
             (f" ({kept / (kept + broken):.0%} kept)" if kept + broken else ""))
    bad = recent_broken + expired
    out.append(_r(run_on, "HC.fixloop.contract", "AMBER" if bad else "GREEN",
                  (f"{len(bad)} fix contract(s) BROKEN or expired — the judgement was wrong even where the "
                   f"alarm went away: " + "; ".join(bad[:4]) + f" || {calib}") if bad else
                  f"no contract broken in the last {CONTRACT_RECENT_DAYS} days and none expired || {calib}", note))
    # drift
    drift_on, reading = drift_state(rows, health_root, det)
    out.append(_r(run_on, "HC.fixloop.drift",
                  "SKIPPED" if drift_on is None else ("AMBER" if drift_on else "GREEN"),
                  (f"DRIFT — {reading}; the blind read is now required on EVERY row" if drift_on
                   else reading), note))
    # blind reads: annotate the queue, report what waits and what went to the sitting
    reads = load_reads(health_root)
    sitting, waiting = [], []
    for x in q:
        req = blind_required(x["row"], q, bool(drift_on))
        r = rows.get(x["row"])
        v = blind_verdict(r, reads.get(x["row"], {}), req) if r else "NOT_REQUIRED"
        x["blind_required"], x["blind_verdict"] = req, v
        if v == "SITTING":
            sitting.append(x["row"])
        elif v in ("AWAITING_READ", "AWAITING_THIRD") and r and r["instance"] in r.get("contracted", {}):
            waiting.append(x["row"])
    out.append(_r(run_on, "HC.fixloop.blind", "AMBER" if sitting else "GREEN",
                  (f"{len(sitting)} row(s) where two independent readers disagree with the diagnosis — "
                   f"to the sitting: {', '.join(sitting[:6])}" if sitting else
                   "no row where two readers disagree with the diagnosis")
                  + (f"; {len(waiting)} contracted row(s) awaiting a blind read" if waiting else ""), note))
    # the drill audit: every RECORDED row has its artefacts
    missing = []
    for r in rows.values():
        cur = r["instance"]
        if cur not in r.get("recorded", {}):
            continue
        lack = [v for v in ("diagnosed", "contracted", "proved") if cur not in r.get(v, {})]
        p = r.get("proved", {}).get(cur) or {}
        if cur in r.get("proved", {}):
            if not (p.get("plant") and p.get("twin")):
                lack.append("plant/twin")
            lack += [f"note: {g}" for g in drill_note_gaps(p.get("note"))]
        if not (r["recorded"][cur] or {}).get("commit"):
            lack.append("commit")
        if lack:
            missing.append(f"{r['row']}#{cur}: {', '.join(lack[:4])}")
    out.append(_r(run_on, "HC.fixloop.drill", "AMBER" if missing else "GREEN",
                  (f"{len(missing)} recorded row(s) lack drill artefacts — read from the record, not the "
                   f"agent's account: " + "; ".join(missing[:4])) if missing else
                  "every recorded row carries its drill artefacts", note))
    return out
