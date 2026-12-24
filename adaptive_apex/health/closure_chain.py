"""The fault-to-fix loop, closed in the nightly — build order line 15
(item 4, addendum 288), built 2026-09-19 under the never-blocked ruling.

THE GAP, NAMED (R3). The H38a chain (`remediation_controller.
ChainedOrder`), the H39 false-closure test, the H59 certificate route
(`remediation_v9.close_with_certificate`), the runbook vindication ledger
and the H38b shadow ledger all existed and had all been exercised ONLY in
planted worlds: on 2026-09-19 the live store held 403 work-order rows
(382 CAPABILITY, 3 CORRECT, 18 others), every one OPEN or BLOCKED, none
with a chain row, no closure_chain.jsonl, no shadow_ledger.jsonl, no
runbook_vindication.json — and the nightly's "shadow ledger" section
reported an EMPTY in-memory ledger every night because the ledger class
had no read-back. What the system did in its absence: it measured, cut
an order, and forgot; no order could close, so no runbook could be
vindicated, so no entry could ever earn the D/R-only authority H38b
exists to measure.

WHAT THIS MODULE DOES THAT THE CHECK DOES NOT REQUIRE:
  * AUTOMATIC STATES ARE THE MEASURED ONES, NEVER THE JUDGED ONES.
    DETECTED and DIAGNOSED come from the finding the checker itself
    wrote (the symptom, the cited runbook). ORIGINAL_FAILURE_RESOLVED is
    taken only when the finding's question ids read GREEN on
    RESOLVED_GREEN_DAYS distinct run days AFTER the apply (the estate's
    persistence figure, AMBER_PERSISTENCE_DAYS = watcher.STALL_DAYS,
    reused not re-chosen) AND NO run day after the apply read anything
    else: a symptom that returns after the apply REOPENS the order at
    ROOT_CAUSE_ESTABLISHED (the fix did not take — H39's plausible-but-
    wrong class, caught before the close rather than at it). The first
    cut of this rule counted ANY three green days and the MC gate
    (scripts/mc_closure_chain.py, run 1) refuted it: against a probe
    that flakes green 20% of the time, 56% of live faults read RESOLVED
    inside a fortnight — WORSE than a single green night's 20%, because
    a longer watch is more chances. With the no-red condition the false
    resolution is p^3 (0.8% at p = 0.2) and cannot grow with the watch.
    RECURRENCE_RISK_ASSESSED is the H33 chart position, computed. Every
    other state — root cause, remediation, test, apply, regression,
    learning, prevention, the close itself — is an ACT a person or a
    session files (scripts/closure_act.py, append-only
    closure_acts.jsonl) and the chain VERIFIES: the route matches the
    fix class (H38a), a cited commit exists in this repo, the five
    REQUIRED_VERIFICATION lines are all present, the named pinning test
    exists. A failing act is REFUSED on the record, never edited; an
    act filed ahead of the chain is PENDING and re-tried every night.
  * THE RE-PROBE IS TONIGHT'S FRESH RUN. Mechanical findings come from
    record checks with seed None; H39's "fresh seed" is honoured as a
    fresh RUN — every question id must carry a GREEN receipt tonight, a
    missing receipt is NOT green (never a silent pass), and the closure
    record says "seedless probe" in words.
    *Dated correction, 2026-12-24 (F294 / CL-1284, session A10):* "record
    checks with seed None" stopped being the whole of it on 2026-10-03,
    when I14 HC-DRILL-REAL made component 17's drill a SEEDED receipt
    (Q17.C1.drill; Q50.C1 is seeded too), and the CLOSE branch went on
    handing the controller `reprobe=lambda _seed, g=green: g` with
    `fresh_seed = int(run_on)`: the seed reached no test, and a seeded
    order's record read "fresh seed <the run day>". A SEEDED order's
    re-probe is now tonight's seeded run, read from tonight's receipts
    (`reprobe_of`): the seed each receipt carried is the fresh seed and is
    named in the record; a seedless receipt or one carrying the ORIGINAL
    seed (a memorised seed) is not a fresh-seed re-probe, so the close
    waits PENDING with an AMBER `H39.reprobe_unexecuted` receipt — it is
    neither a close nor a false closure, because no probe ran to fail; a
    fresh-seeded RED or a silent night reopens exactly as before.
  * EVERY CLOSE WRITES THREE LEDGERS: the work-order stream (a CLOSED
    row, closed_by = the git or page evidence), the runbook vindication
    ledger (did the cited entry's fix class resolve it — H15), and the
    H38b shadow ledger (the would-be auto decision and whether it was
    right). A FALSE closure caught by H39 writes the same three with the
    opposite verdict and the order reopens at ROOT_CAUSE_ESTABLISHED.
  * A FIX CLASS MAY BE RECLASSIFIED AT ANY STATE BEFORE THE APPLY (the
    mechanical inlet's R/C/D is runbook 11's default by outcome colour,
    not a diagnosis; the class is known when the remediation is) and
    never after one has landed; the reclassification is history, and C
    and I stay diagnostic-only in perpetuity — the route check enforces
    it. (Corrected the same day, see RECLASSIFIABLE_AT.)
  * DO-NOTHING IS A RECORDED DECISION (H59), one of the five ruled
    reasons, on the chain's history; the order stays OPEN and the
    report counts it, never hides it.
  * The severity the shadow ledger's eligibility cap (1.0) expects is on
    the sim's 0..1 scale; work orders carry lens x blast x money (5.0
    for a CORRECT finding). No normalisation is ruled, so the shadow row
    records the order's own severity and reads would_apply = False —
    stated as the loose end it is, never quietly rescaled.

DETERMINISM: run_on threaded; git and test existence are injected
callables (the nightly passes real ones, the tests pass planted ones).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections import defaultdict
from dataclasses import asdict
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .capability import capability_receipt
from .finding import FINDINGS_BASENAME, REQUIRED_VERIFICATION
from .learning_health import RECURRENCE_LIMIT
from .ledger import CheckReceipt
from .receipt_findings import AMBER_PERSISTENCE_DAYS
from .remediation_controller import (
    CHAIN, CHAIN_BASENAME, SHADOW_SCORED_CLASSES, ChainedOrder,
    ControllerMisuse, ShadowLedger)
from .remediation_v9 import (
    DO_NOTHING_REASONS, ClosureCertificate, Counterfactual,
    DoNothingDecision, close_with_certificate)
from .runbooks import VindicationLedger
from .work_orders import WORK_ORDERS_BASENAME

ACTS_BASENAME = "closure_acts.jsonl"
LESSONS_BASENAME = "closure_lessons.jsonl"

#: Distinct GREEN run days after the apply before the original failure
#: reads RESOLVED — the estate's persistence figure, reused (3).
RESOLVED_GREEN_DAYS = AMBER_PERSISTENCE_DAYS

#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger
#: addendum 257 (Hussain, "confirm", on "the SAME 3-in-28-day escalation every
#: other class uses"). The H33 block in the master states no window (CL-106).
CHART_WINDOW_DAYS = 28

#: H38a: the route each fix class lands through. C and I diagnostic-only
#: in perpetuity is enforced by the shadow ledger's eligibility, not here.
ROUTE_OF = {"I": "owner_page_I", "D": "owner_page_D", "R": "owner_page_R",
            "C": "claude_code_C", "G": "governance_G"}

AUTO_STATES = ("DETECTED", "DIAGNOSED", "ORIGINAL_FAILURE_RESOLVED",
               "RECURRENCE_RISK_ASSESSED")
ACT_STATES = tuple(s for s in CHAIN if s not in AUTO_STATES)
ACT_KINDS = ("ADVANCE", "RECLASSIFY", "CLOSE", "DO_NOTHING")
#: Dated correction, 2026-09-19, same session: first written as
#: ("DETECTED", "DIAGNOSED"). The first LIVE run refused this session's
#: own apply on WO-2026-09-05-0004 — the mechanical inlet had defaulted
#: the finding to R (an AMBER's runbook-11 class), the remedy was CODE,
#: and the chain was already past DIAGNOSED. The refusal was right; the
#: constant was wrong: a fix class is a property of the REMEDIATION and
#: is known when the remediation is determined, not when the root cause
#: is. Reclassification is now allowed at every state BEFORE the apply
#: and never after one has landed (H38a's route check stays at APPLIED).
RECLASSIFIABLE_AT = tuple(CHAIN[:CHAIN.index("REMEDIATION_APPLIED")])

PROVISIONAL = ("PROVISIONAL: item 4 (build order line 15) built and wired "
               "2026-09-19; the shadow severity scale is unruled (addendum 323)")


class ChainMisuse(Exception):
    pass


# ---------------------------------------------------------------- stores

def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


def _append(path: str, row: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # I53 (2026-10-05): one locked row per call (CL-100)
    from adaptive_apex.governance.locked_append import append_line
    append_line(path, json.dumps(row, sort_keys=True, ensure_ascii=False))


def latest_orders(health_root: str) -> Dict[str, dict]:
    """Last row per order_id — the stream is append-only, the last row
    is the state."""
    out: Dict[str, dict] = {}
    for r in _rows(os.path.join(health_root, WORK_ORDERS_BASENAME)):
        out[r["order_id"]] = r
    return out


def latest_findings(health_root: str) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for r in _rows(os.path.join(health_root, FINDINGS_BASENAME)):
        out[r["finding_id"]] = r
    return out


def act_id(act: dict) -> str:
    """Identity of an act: the hash of its content, so a re-filed act is
    the same act and a changed act is a new one."""
    canon = json.dumps({k: v for k, v in act.items() if k != "act_id"},
                       sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(canon.encode("utf-8")).hexdigest()[:12]


def load_acts(health_root: str) -> Dict[str, List[dict]]:
    by: Dict[str, List[dict]] = defaultdict(list)
    for r in _rows(os.path.join(health_root, ACTS_BASENAME)):
        r = dict(r)
        r["act_id"] = act_id(r)
        by[str(r.get("order_id"))].append(r)
    return by


def load_chain(health_root: str) -> Dict[str, dict]:
    """Last chain row per order: the ChainedOrder fields plus this
    module's bookkeeping (acts applied / refused / pending)."""
    out: Dict[str, dict] = {}
    for r in _rows(os.path.join(health_root, CHAIN_BASENAME)):
        out[r["order_id"]] = r
    return out


def _order_from_row(row: dict) -> ChainedOrder:
    return ChainedOrder(
        order_id=row["order_id"], fix_class=row["fix_class"],
        finding_class=row.get("finding_class", "?"),
        from_planted_class=row.get("from_planted_class"),
        original_seed=row.get("original_seed"),
        state=row.get("state", "DETECTED"),
        history=list(row.get("history") or []),
        reopen_count=int(row.get("reopen_count") or 0),
        closure_record=row.get("closure_record"))


# ---------------------------------------------------------- measurements

def question_days(ledger_rows: Iterable, qids: Sequence[str]) -> Dict[str, Dict[str, str]]:
    """run_on -> {qid: last outcome that day} for the given question ids
    (a receipt object or a dict row)."""
    out: Dict[str, Dict[str, str]] = defaultdict(dict)
    want = set(qids)
    for r in ledger_rows:
        q = r.question_id if hasattr(r, "question_id") else r.get("question_id")
        if q in want:
            d = r.run_on if hasattr(r, "run_on") else r.get("run_on")
            o = r.outcome if hasattr(r, "outcome") else r.get("outcome")
            out[str(d)][q] = str(o)
    return out


def all_green(day: Dict[str, str], qids: Sequence[str]) -> bool:
    """Every question id present AND GREEN. A missing receipt is not
    green — a silent pass is the defect this whole chain exists to
    refuse."""
    return bool(qids) and all(day.get(q) == "GREEN" for q in qids)


def receipt_seeds(ledger_rows: Iterable, qids: Sequence[str], run_on: str) -> Dict[str, Optional[int]]:
    """{qid: the seed its LAST receipt of run_on carried}, for the qids that
    have a receipt that day. A receipt without a seed maps to None."""
    out: Dict[str, Optional[int]] = {}
    want = set(qids)
    for r in ledger_rows:
        q = r.question_id if hasattr(r, "question_id") else r.get("question_id")
        d = r.run_on if hasattr(r, "run_on") else r.get("run_on")
        if q in want and str(d) == run_on:
            s = r.seed if hasattr(r, "seed") else r.get("seed")
            out[q] = None if s is None else int(s)
    return out


def reprobe_of(original_seed: Optional[int], qids: Sequence[str], green: bool,
               seeds: Dict[str, Optional[int]], run_on: str):
    """H39(a)'s re-probe for one CLOSE act (F294 / CL-1284). Returns
    (fresh_seed, reprobe, probe_line, unexecuted): `unexecuted` is None
    when the re-probe is honest to hand the controller, else the reason
    the close must wait.

    A SEEDLESS order (its finding carried no seed): the re-probe is
    tonight's fresh run of its questions; the controller compares no seed,
    so the run-day integer stands as the label it always was.

    A SEEDED order: the fresh seeds are the seeds tonight's receipts ran
    on, one per question. Every question with a receipt tonight must carry
    a seed and none may equal the original (H9 applied to closure: a fix
    can memorise a seed); otherwise the seeded probe did not re-run and
    the close waits. A question with NO receipt tonight is silence, which
    `green` already reads as not green, so the controller reopens as it
    always has. The callback answers only for a seed a receipt carried."""
    if original_seed is None:
        fresh = int(run_on[:10].replace("-", ""))
        line = ("seedless probe: the re-probe is tonight's fresh run of "
                f"{list(qids)} (all GREEN on {run_on})")
        return fresh, (lambda _seed, g=green: g), line, None
    present = {q: s for q, s in seeds.items() if q in set(qids)}
    unseeded = sorted(q for q, s in present.items() if s is None)
    if unseeded:
        return None, None, "", (f"tonight's receipt for {unseeded} carries no seed: the seeded "
                                f"probe (original seed {original_seed}) did not re-run")
    memorised = sorted(q for q, s in present.items() if s == original_seed)
    if memorised:
        return None, None, "", (f"tonight's receipt for {memorised} ran on the original seed "
                                f"{original_seed}: a memorised seed is not a fresh-seed "
                                "re-probe (H9 applied to closure)")
    if not present:
        # silence on every question: the controller's own reading (not green)
        fresh = original_seed + 1
        return fresh, (lambda _seed: False), "", None
    ran_on = set(present.values())
    fresh = present[sorted(present)[0]]
    line = (f"fresh seed(s) {dict(sorted(present.items()))}: the seeds tonight's receipts "
            f"ran on (original seed {original_seed}); all GREEN on {run_on}")
    return fresh, (lambda seed, g=green, ok=frozenset(ran_on): g and seed in ok), line, None


def green_days_after(days: Dict[str, Dict[str, str]], qids: Sequence[str],
                     after: str) -> List[str]:
    return sorted(d for d, o in days.items() if d > after and all_green(o, qids))


def non_green_run_days_after(days: Dict[str, Dict[str, str]], qids: Sequence[str],
                             after: str) -> List[str]:
    """Run days after the apply on which the checker RAN for at least
    one of the question ids and the day was not all-green. A silent
    night (no receipt) is neither green nor a return of the symptom."""
    return sorted(d for d, o in days.items()
                  if d > after and any(q in o for q in qids) and not all_green(o, qids))


def resolution(days: Dict[str, Dict[str, str]], qids: Sequence[str],
               after: str) -> Tuple[str, List[str], List[str]]:
    """The shipped rule, one place: ('RESOLVED' | 'RETURNED' | 'WAITING',
    green run days, non-green run days) after the apply."""
    reds = non_green_run_days_after(days, qids, after)
    greens = green_days_after(days, qids, after)
    if reds:
        return "RETURNED", greens, reds
    if len(greens) >= RESOLVED_GREEN_DAYS:
        return "RESOLVED", greens, reds
    return "WAITING", greens, reds


def chart_position(findings: Dict[str, dict], finding_class: str,
                   run_on: str) -> str:
    """H33: how many findings of this class were filed inside the
    window ending tonight, against the ruled limit."""
    lo = _shift(run_on, -CHART_WINDOW_DAYS)
    n = sum(1 for f in findings.values()
            if f.get("lens") == finding_class and lo < str(f.get("run_on", "")) <= run_on)
    return (f"{n} {finding_class} finding(s) in the {CHART_WINDOW_DAYS}-day "
            f"window (limit {RECURRENCE_LIMIT}; "
            f"{'TRENDING' if n >= RECURRENCE_LIMIT else 'below the limit'})")


def _shift(day: str, delta: int) -> str:
    import datetime as _dt
    return (_dt.date.fromisoformat(day[:10]) + _dt.timedelta(days=delta)).isoformat()


#: Gap-class findings route through runbook entry 19, and that is the
#: RUNBOOK'S OWN TEXT rather than an attribution invented here: entry 19's
#: fix class reads *"by gap class (G1 R / G2 D / G3-G4 C / G5-G12 G or I)"*.
#: The entry already declares that it covers G1 through G12.
GAP_CLASS_RUNBOOK = 19


def runbook_entry_of(finding: dict) -> Optional[int]:
    r"""Which runbook entry's diagnosis this finding rests on, or None.

    **THE STRUCTURED FIELD IS READ FIRST, AND THAT IS THE FIX (HC-CAP).**
    This used to grep `"runbook (\d+)"` out of the `likely_cause` PROSE, so
    a finding whose cause text did not happen to contain that token could
    never be attributed — and therefore could never have its diagnosis
    vindicated, because `closure_chain` only calls `VindicationLedger.record`
    when this returns an entry.

    **Measured 2026-09-25: 355 of 730 findings — 49% — were unattributable**,
    all of them CAPABILITY findings carrying
    *"G5: ownership (vindication unmeasured — new lens)"* and its siblings.
    **The disclaimer was self-fulfilling:** it announced the vindication was
    unmeasured and simultaneously guaranteed it stayed that way, because the
    sentence it was written into is the same sentence attribution was parsed
    from.

    Prose remains the FALLBACK, for findings that cite a runbook and carry no
    gap class. Reading a field first and text second is the same ordering
    `REG-35e`'s break-test forced everywhere else this session.
    """
    gap_class = finding.get("gap_class")
    if gap_class:
        return GAP_CLASS_RUNBOOK
    m = re.search(r"runbook (\d+)", str(finding.get("likely_cause", "")))
    return int(m.group(1)) if m else None


# --------------------------------------------------------------- acts

def validate_act(act: dict, *, git_exists: Callable[[str], bool],
                 test_exists: Callable[[str], bool]) -> Optional[str]:
    """Why an act is malformed, or None. Structural only — the chain's
    ORDER is checked at apply time (an act ahead of the chain is pending,
    not malformed)."""
    kind = act.get("kind")
    if kind not in ACT_KINDS:
        return f"kind {kind!r} not in {ACT_KINDS}"
    if not str(act.get("order_id", "")).strip():
        return "no order_id"
    if not str(act.get("run_on", "")).strip():
        return "no run_on"
    if kind == "ADVANCE":
        to = act.get("to_state")
        if to not in ACT_STATES:
            return (f"to_state {to!r} is not an act state {ACT_STATES} — the "
                    f"automatic states {AUTO_STATES} are measured, never filed")
        if not str(act.get("evidence", "")).strip():
            return "an ADVANCE without evidence is an assertion"
        if to == "REMEDIATION_APPLIED":
            via = act.get("applied_via")
            if via not in ROUTE_OF.values():
                return f"REMEDIATION_APPLIED needs applied_via in {tuple(ROUTE_OF.values())}"
            git = str(act.get("git_evidence", "")).strip()
            page = str(act.get("page_act", "")).strip()
            if via in ("claude_code_C", "governance_G"):
                if not git:
                    return f"{via} lands as a commit: git_evidence required"
                if not git_exists(git):
                    return f"git_evidence {git!r} is not a commit in this repo"
            elif not (git or page):
                return f"{via} needs page_act (or git_evidence) as the route's evidence"
            if git and not git_exists(git):
                return f"git_evidence {git!r} is not a commit in this repo"
        if to == "REGRESSION_PASSED":
            ver = act.get("verification") or {}
            missing = sorted(k for k in REQUIRED_VERIFICATION
                             if not str(ver.get(k, "")).strip())
            if missing:
                return (f"REGRESSION_PASSED needs every REQUIRED_VERIFICATION "
                        f"line with evidence; missing {missing} (H28: failing-"
                        "test-only verification is forbidden)")
        if to == "LEARNING_STORED" and not str(act.get("lesson", "")).strip():
            return "LEARNING_STORED needs the lesson in words"
        if to == "PREVENTION_ESTABLISHED":
            t = str(act.get("pinning_test", "")).strip()
            if not t:
                return "PREVENTION_ESTABLISHED names the pinning test"
            if not test_exists(t):
                return f"pinning_test {t!r} does not exist in tests/"
    elif kind == "RECLASSIFY":
        if act.get("fix_class") not in ROUTE_OF:
            return f"fix_class must be one of {tuple(ROUTE_OF)}"
        if not str(act.get("evidence", "")).strip():
            return "a reclassification without evidence is an assertion"
    elif kind == "DO_NOTHING":
        if act.get("reason") not in DO_NOTHING_REASONS:
            return f"reason must be one of {DO_NOTHING_REASONS} (H59)"
        if not str(act.get("detail", "")).strip():
            return "DO_NOTHING carries its reasoning in plain words"
    elif kind == "CLOSE":
        cert = act.get("certificate")
        if not isinstance(cert, dict):
            return "CLOSE needs a certificate (H59): closure without one is FALSE-CLOSED"
        try:
            ClosureCertificate(**{k: (tuple(v) if isinstance(v, list) else v)
                                  for k, v in cert.items()})
        except Exception as exc:          # noqa: BLE001 — the reason is the record
            return f"certificate malformed: {exc}"
        cf = act.get("counterfactual")
        if cf is not None:
            try:
                Counterfactual(**cf)
            except Exception as exc:      # noqa: BLE001
                return f"counterfactual malformed: {exc}"
    return None


def _next_state(order: ChainedOrder) -> Optional[str]:
    if order.state == "CLOSED" or order.state not in CHAIN:
        return None
    i = CHAIN.index(order.state)
    return CHAIN[i + 1] if i + 1 < len(CHAIN) else None


# --------------------------------------------------------------- the run

def advance_all(run_on: str, *, health_root: str = HEALTH_DATA_DIR,
                ledger_rows: Iterable, git_exists: Callable[[str], bool],
                test_exists: Callable[[str], bool]) -> Tuple[List[CheckReceipt], dict]:
    """One night of the chain over every OPEN order. Returns (receipts,
    summary). Persists chain rows for every order that changed, lessons
    on LEARNING_STORED, and on every close the three ledgers."""
    orders = latest_orders(health_root)
    findings = latest_findings(health_root)
    chain_rows = load_chain(health_root)
    acts_by = load_acts(health_root)
    ledger_rows = list(ledger_rows)
    receipts: List[CheckReceipt] = []
    summary = {"orders_open": 0, "chained": 0, "states": defaultdict(int),
               "advanced_tonight": 0, "closed_tonight": [],
               "false_closures_caught": [], "acts_applied": 0,
               "acts_refused": 0, "acts_pending": 0, "do_nothing": 0,
               "awaiting": defaultdict(int)}
    ledger_shadow: Optional[ShadowLedger] = None
    vind: Optional[VindicationLedger] = None

    for oid, orow in sorted(orders.items()):
        if orow.get("status") != "OPEN":
            continue
        summary["orders_open"] += 1
        fid = (orow.get("finding_ids") or [None])[0]
        finding = findings.get(fid, {}) if fid else {}
        qids = list(finding.get("question_ids") or [])
        row = chain_rows.get(oid)
        changed = False
        if row is None:
            order = ChainedOrder(
                order_id=oid, fix_class=str(finding.get("fix_class") or "C"),
                finding_class=str(finding.get("lens") or "?"),
                original_seed=finding.get("seed"))
            order.history.append({"to": "DETECTED", "applied_via": None,
                                  "evidence": (f"finding {fid}: "
                                               f"{str(finding.get('symptom', ''))[:200]}")})
            order.advance("DIAGNOSED",
                          f"{finding.get('likely_cause') or 'no runbook cited'}"
                          f" (finding {fid}, {len(finding.get('evidence') or [])} "
                          "evidence line(s))")
            applied: List[str] = []
            refused: Dict[str, str] = {}
            changed = True
        else:
            order = _order_from_row(row)
            applied = list(row.get("acts_applied") or [])
            refused = dict(row.get("acts_refused") or {})
        days = question_days(ledger_rows, qids)
        pending: List[str] = []
        unexecuted_noted: set = set()
        closed_now = False

        def _try_acts() -> bool:
            nonlocal changed, closed_now, ledger_shadow, vind
            progressed = False
            for act in acts_by.get(oid, []):
                aid = act["act_id"]
                if aid in applied or aid in refused or order.state == "CLOSED":
                    continue
                why = validate_act(act, git_exists=git_exists, test_exists=test_exists)
                if why:
                    refused[aid] = why
                    summary["acts_refused"] += 1
                    receipts.append(capability_receipt(
                        run_on=run_on, question_id=f"H38a.act_refused.{oid}",
                        outcome="AMBER", detail=f"act {aid} ({act.get('kind')}"
                        f"->{act.get('to_state', '')}) REFUSED: {why}",
                        inputs_note=f"closure_acts.jsonl act {aid}"))
                    changed = True
                    continue
                kind = act["kind"]
                if kind == "RECLASSIFY":
                    if order.state not in RECLASSIFIABLE_AT:
                        refused[aid] = (f"reclassify refused at {order.state}: a fix "
                                        "class changes only before an apply has landed")
                        summary["acts_refused"] += 1
                        changed = True
                        continue
                    order.history.append({"to": order.state, "applied_via": None,
                                          "evidence": f"RECLASSIFIED {order.fix_class} -> "
                                          f"{act['fix_class']}: {act['evidence']}",
                                          "act_id": aid})
                    order.fix_class = act["fix_class"]
                    applied.append(aid)
                    summary["acts_applied"] += 1
                    changed = progressed = True
                elif kind == "DO_NOTHING":
                    DoNothingDecision(finding_id=str(fid), decided_on=act["run_on"],
                                      reason=act["reason"], detail=act["detail"])
                    order.history.append({"to": order.state, "applied_via": None,
                                          "evidence": f"DO_NOTHING ({act['reason']}): "
                                          f"{act['detail']}", "act_id": aid})
                    applied.append(aid)
                    summary["acts_applied"] += 1
                    summary["do_nothing"] += 1
                    changed = progressed = True
                elif kind == "ADVANCE":
                    nxt = _next_state(order)
                    to = act["to_state"]
                    if to == nxt:
                        if to == "REMEDIATION_APPLIED":
                            expected = ROUTE_OF[order.fix_class]
                            if act["applied_via"] != expected:
                                refused[aid] = (f"fix class {order.fix_class} lands via "
                                                f"{expected}, not {act['applied_via']} (H38a)")
                                summary["acts_refused"] += 1
                                changed = True
                                continue
                        ev = act["evidence"]
                        if to == "REGRESSION_PASSED":
                            ev += " | " + "; ".join(
                                f"{k}: {act['verification'][k]}" for k in sorted(REQUIRED_VERIFICATION))
                        if to == "PREVENTION_ESTABLISHED":
                            ev += f" | pinning test {act['pinning_test']}"
                        if to == "LEARNING_STORED":
                            _append(os.path.join(health_root, LESSONS_BASENAME),
                                    {"run_on": run_on, "order_id": oid, "finding_id": fid,
                                     "lesson": act["lesson"], "act_id": aid})
                            ev += " | lesson appended to closure_lessons.jsonl"
                        order.advance(to, ev, applied_via=act.get("applied_via"))
                        order.history[-1]["act_id"] = aid
                        order.history[-1]["run_on"] = act["run_on"]
                        if act.get("git_evidence"):
                            order.history[-1]["git_evidence"] = act["git_evidence"]
                        applied.append(aid)
                        summary["acts_applied"] += 1
                        summary["advanced_tonight"] += 1
                        changed = progressed = True
                    elif nxt is not None and to in CHAIN and CHAIN.index(to) > CHAIN.index(nxt):
                        pending.append(aid)
                    else:
                        refused[aid] = (f"{order.state} -> {to} is behind or beside the "
                                        f"chain (next is {nxt})")
                        summary["acts_refused"] += 1
                        changed = True
                elif kind == "CLOSE":
                    if order.state != CHAIN[-1]:
                        pending.append(aid)
                        continue
                    cert_d = {k: (tuple(v) if isinstance(v, list) else v)
                              for k, v in act["certificate"].items()}
                    cert = ClosureCertificate(**cert_d)
                    cf = Counterfactual(**act["counterfactual"]) if act.get("counterfactual") else None
                    tonight = days.get(run_on, {})
                    green = all_green(tonight, qids)
                    fresh_seed, reprobe, probe_line, unexecuted = reprobe_of(
                        order.original_seed, qids, green,
                        receipt_seeds(ledger_rows, qids, run_on), run_on)
                    if unexecuted:
                        # F294 / CL-1284: no fresh-seeded probe ran, so there is
                        # nothing to close on and nothing that failed; wait.
                        pending.append(aid)
                        if aid in unexecuted_noted:
                            continue
                        unexecuted_noted.add(aid)
                        receipts.append(capability_receipt(
                            run_on=run_on, question_id=f"H39.reprobe_unexecuted.{oid}",
                            outcome="AMBER", detail=(f"{oid}: CLOSE act {aid} waits — "
                                                     f"{unexecuted}; re-tried every night"),
                            inputs_note=f"questions {qids}; H39(a)"))
                        continue
                    chart = chart_position(findings, order.finding_class, run_on)
                    final, rs, note = close_with_certificate(
                        order, run_on, certificate=cert, counterfactual=cf,
                        materiality=str(act.get("materiality", "M1")),
                        reprobe=reprobe, fresh_seed=fresh_seed,
                        class_chart_position=chart)
                    receipts.extend(rs)
                    if final == "CLOSED":
                        order.closure_record = dict(order.closure_record or {})
                        order.closure_record["probe"] = probe_line
                        order.closure_record["certificate"] = cert_d
                        order.closure_record["prediction_scored"] = note
                        closed_now = True
                        summary["closed_tonight"].append(oid)
                        git = str(act.get("git_evidence") or (
                            [h.get("git_evidence") for h in order.history if h.get("git_evidence")] or [""])[-1])
                        _append(os.path.join(health_root, WORK_ORDERS_BASENAME),
                                {**orow, "status": "CLOSED",
                                 "closed_by": git or f"chain closed {run_on} (route act)"})
                    elif final == "FALSE_CLOSED_CAUGHT":
                        summary["false_closures_caught"].append(oid)
                    else:
                        refused[aid] = note
                        summary["acts_refused"] += 1
                        changed = True
                        continue
                    # the three ledgers, both verdicts
                    correct = final == "CLOSED"
                    entry = runbook_entry_of(finding)
                    if vind is None:
                        vind = VindicationLedger(root=health_root)
                    if entry is not None:
                        vind.record(entry, correct)
                    if order.fix_class in SHADOW_SCORED_CLASSES:
                        if ledger_shadow is None:
                            ledger_shadow = ShadowLedger(root=health_root)
                            ledger_shadow.load()
                        ledger_shadow.score(
                            run_on, oid, f"runbook-{entry}-{order.fix_class}",
                            order.fix_class,
                            deterministic=bool(act.get("deterministic", False)),
                            severity=float(orow.get("severity", 0.0)),
                            human_outcome_correct=correct)
                    else:
                        receipts.append(capability_receipt(
                            run_on=run_on, question_id=f"H38b.not_scored.{oid}",
                            outcome="GREEN", detail=f"fix class {order.fix_class} is the "
                            "Claude Code / governance lane: shadow scores I/D/R only",
                            inputs_note="H38a"))
                    applied.append(aid)
                    summary["acts_applied"] += 1
                    changed = progressed = True
            return progressed

        # apply what can be applied, take the measured states, re-try
        for _ in range(len(CHAIN) + 2):
            pending.clear()
            progressed = _try_acts()
            if order.state == "REMEDIATION_APPLIED":
                applied_on = next((h.get("run_on") for h in reversed(order.history)
                                   if h.get("to") == "REMEDIATION_APPLIED"), run_on)
                verdict, greens, reds = resolution(days, qids, str(applied_on))
                if verdict == "RETURNED":
                    order.state = "ROOT_CAUSE_ESTABLISHED"
                    order.reopen_count += 1
                    order.history.append({
                        "to": "ROOT_CAUSE_ESTABLISHED", "applied_via": None, "run_on": run_on,
                        "evidence": (f"SYMPTOM RETURNED after the apply on {applied_on}: "
                                     f"{qids} not green on {reds} — the fix did not take; "
                                     "reopened before the close (H39's plausible-but-wrong "
                                     "class); a new apply act is needed")})
                    summary["false_closures_caught"].append(oid)
                    receipts.append(capability_receipt(
                        run_on=run_on, question_id=f"H39.symptom_returned.{oid}",
                        outcome="AMBER", detail=f"{oid}: symptom returned on {reds} after "
                        f"the apply on {applied_on}; reopened at ROOT_CAUSE_ESTABLISHED "
                        "(runbook 20 — stop and investigate)",
                        inputs_note=f"questions {qids}"))
                    changed = progressed = True
                elif verdict == "RESOLVED":
                    order.advance("ORIGINAL_FAILURE_RESOLVED",
                                  f"{qids} GREEN on {len(greens)} distinct run day(s) "
                                  f"after the apply on {applied_on} and on no other run day: "
                                  f"{greens[:RESOLVED_GREEN_DAYS]} (needs {RESOLVED_GREEN_DAYS}, "
                                  "the persistence figure reused; a non-green run day would "
                                  "have reopened the order)")
                    order.history[-1]["run_on"] = run_on
                    summary["advanced_tonight"] += 1
                    changed = progressed = True
            if order.state == "REGRESSION_PASSED":
                order.advance("RECURRENCE_RISK_ASSESSED",
                              chart_position(findings, order.finding_class, run_on))
                order.history[-1]["run_on"] = run_on
                summary["advanced_tonight"] += 1
                changed = progressed = True
            if not progressed:
                break

        summary["chained"] += 1
        summary["states"][order.state] += 1
        summary["acts_pending"] += len(pending)
        nxt = _next_state(order)
        if order.state == "CLOSED":
            waiting = "closed"
        elif order.state == "REMEDIATION_APPLIED":
            applied_on = next((h.get("run_on") for h in reversed(order.history)
                               if h.get("to") == "REMEDIATION_APPLIED"), run_on)
            _, g, _ = resolution(days, qids, str(applied_on))
            waiting = (f"awaiting ORIGINAL_FAILURE_RESOLVED: {len(g)} of "
                       f"{RESOLVED_GREEN_DAYS} GREEN run day(s) since {applied_on}, "
                       "no non-green run day allowed")
        elif nxt in ACT_STATES:
            waiting = f"awaiting {nxt} via {ROUTE_OF.get(order.fix_class, '?')}"
        elif nxt is None:
            waiting = "awaiting CLOSE (certificate act)"
        else:
            waiting = f"awaiting {nxt} (measured)"
        summary["awaiting"][waiting.split(":")[0]] += 1
        if changed:
            _append(os.path.join(health_root, CHAIN_BASENAME),
                    {**asdict(order), "acts_applied": applied, "acts_refused": refused,
                     "acts_pending": pending, "recorded_on": run_on,
                     "finding_id": fid, "question_ids": qids})
        receipts.append(capability_receipt(
            run_on=run_on, question_id=f"H38a.chain.{oid}",
            outcome=("GREEN" if order.state == "CLOSED" or changed else "SKIPPED")
            if oid not in summary["false_closures_caught"] else "AMBER",
            detail=(f"{oid} [{order.fix_class}] at {order.state}: {waiting}"
                    + (f"; {len(pending)} act(s) pending" if pending else "")
                    + (f"; {len(refused)} act(s) refused" if refused else "")),
            inputs_note=f"finding {fid}; questions {qids}; {PROVISIONAL}"))
    summary["states"] = dict(summary["states"])
    summary["awaiting"] = dict(summary["awaiting"])
    summary["line"] = one_line(summary)
    return receipts, summary


def one_line(s: dict) -> str:
    if not s.get("chained"):
        return (f"{s.get('orders_open', 0)} OPEN order(s), none chained — "
                "no act filed yet (scripts/closure_act.py)")
    parts = [f"{s['chained']} of {s['orders_open']} OPEN order(s) chained",
             "states " + ", ".join(f"{k}={v}" for k, v in sorted(s["states"].items()))]
    if s["closed_tonight"]:
        parts.append(f"CLOSED tonight: {', '.join(s['closed_tonight'])}")
    if s["false_closures_caught"]:
        parts.append(f"FALSE CLOSURE caught (reopened): {', '.join(s['false_closures_caught'])}")
    parts.append(f"acts applied {s['acts_applied']}, refused {s['acts_refused']}, "
                 f"pending {s['acts_pending']}, do-nothing {s['do_nothing']}")
    if s["awaiting"]:
        parts.append("awaiting " + "; ".join(f"{k} x{v}" for k, v in sorted(s["awaiting"].items())))
    return "; ".join(parts) + f"; {PROVISIONAL}"


# ------------------------------------------------------- real callables

def git_commit_exists(repo_root: str) -> Callable[[str], bool]:
    def _f(sha: str) -> bool:
        import subprocess
        try:
            r = subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                               cwd=repo_root, capture_output=True, timeout=20)
            return r.returncode == 0
        except Exception:     # noqa: BLE001 — a git failure is "cannot verify", not "exists"
            return False
    return _f


def test_node_exists(repo_root: str) -> Callable[[str], bool]:
    """tests/x.py::test_y exists iff the file exists and defines test_y."""
    def _f(node: str) -> bool:
        path, _, name = node.partition("::")
        full = os.path.join(repo_root, path)
        if not os.path.exists(full):
            return False
        if not name:
            return True
        with open(full, encoding="utf-8") as fh:
            return re.search(rf"^\s*def {re.escape(name.split('::')[-1])}\b", fh.read(), re.M) is not None
    return _f
