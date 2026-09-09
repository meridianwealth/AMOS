"""The question bank: all 50 components, from the spec's ``question_bank``.

Each component carries its canonical label, loop, and per-lens question
text. Every question becomes an ID (Q<no>.<lens-letter><k>); a question's
STATUS is honest: ``monitor`` (wired to running code) or ``registered``
(named, counted, not yet wired). Coverage is reported as monitors/total —
the bank never claims more than is wired (the pass-count rule: a count
that cannot detect an unwired question would lie).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

LOOPS = ("PROSPECTING LOOP", "CREATION LOOP", "TESTING LOOP", "CROSS-CUTTING")

#: component_no -> (label, loop). Labels are the spec's canonical spellings.
COMPONENTS: Dict[int, Tuple[str, str]] = {
    1: ("Universe graph & snapshots", "PROSPECTING LOOP"),
    2: ("Screen-on-touch gate", "PROSPECTING LOOP"),
    3: ("Background pre-screener", "PROSPECTING LOOP"),
    4: ("L0 sentinel", "PROSPECTING LOOP"),
    5: ("L1 light scan", "PROSPECTING LOOP"),
    6: ("Availability probe", "PROSPECTING LOOP"),
    7: ("Attention ladder", "PROSPECTING LOOP"),
    8: ("Attention index", "PROSPECTING LOOP"),
    9: ("Extractability terms", "PROSPECTING LOOP"),
    10: ("Crowding meter", "PROSPECTING LOOP"),
    11: ("Presence screen & buckets", "PROSPECTING LOOP"),
    12: ("Timeframe labels", "PROSPECTING LOOP"),
    13: ("Family-coverage quota", "PROSPECTING LOOP"),
    14: ("Condition stamps", "PROSPECTING LOOP"),
    15: ("Budget governor & reserve price", "PROSPECTING LOOP"),
    16: ("Frontier, fabric ledger, return router", "PROSPECTING LOOP"),
    17: ("Data gate", "CREATION LOOP"),
    18: ("Not-ready remedy", "CREATION LOOP"),
    19: ("Regime detection", "CREATION LOOP"),
    20: ("Edge screen", "CREATION LOOP"),
    21: ("Known-knowns inventory", "CREATION LOOP"),
    22: ("Tier budget", "CREATION LOOP"),
    23: ("Trial registry", "CREATION LOOP"),
    24: ("Edge map", "CREATION LOOP"),
    25: ("Family conventions", "CREATION LOOP"),
    26: ("Spawn (single-first)", "CREATION LOOP"),
    27: ("Pilot test", "CREATION LOOP"),
    28: ("Spec ensemble", "CREATION LOOP"),
    29: ("Nested regime test", "CREATION LOOP"),
    30: ("Judge gates 1–5", "CREATION LOOP"),
    31: ("Simplicity gate & decomposition", "CREATION LOOP"),
    32: ("Scorecard & forward lanes", "CREATION LOOP"),
    33: ("Feed verification", "TESTING LOOP"),
    34: ("T0 parity runner", "TESTING LOOP"),
    35: ("Pessimistic paper engine", "TESTING LOOP"),
    36: ("Permanent twin & singles twin", "TESTING LOOP"),
    37: ("Shortfall decomposition", "TESTING LOOP"),
    38: ("Telemetry store & verdict ledger", "TESTING LOOP"),
    39: ("Precision gate T-R3", "TESTING LOOP"),
    40: ("Dial-CUSUM", "TESTING LOOP"),
    41: ("Promotion judge", "TESTING LOOP"),
    42: ("Per-instrument decay (R-CL-26)", "TESTING LOOP"),
    43: ("Deployment scheduler", "TESTING LOOP"),
    44: ("Pilot sizing & ramp", "TESTING LOOP"),
    45: ("Netting & exclusivity", "TESTING LOOP"),
    46: ("Kill switches & stop-outs", "TESTING LOOP"),
    47: ("Real-money gate", "TESTING LOOP"),
    48: ("Shared truth layer", "CROSS-CUTTING"),
    49: ("Two-lane cadence", "CROSS-CUTTING"),
    50: ("Harness itself", "CROSS-CUTTING"),
}

#: Lenses each component carries in the bank (C/A/G/P per the spec; the
#: judgment checkers add their own system-level questions).
BANK_LENSES = ("C", "A", "G", "P")


@dataclass(frozen=True)
class BankQuestion:
    qid: str          #: e.g. "Q17.C1"
    component_no: int
    lens: str         #: C | A | G | P
    status: str       #: monitor | registered
    wired_to: str     #: module path when status == monitor, else "".


def build_bank(wired: Dict[str, str]) -> List[BankQuestion]:
    """One question id per component-lens (the spec's per-lens question
    text is one composite question per lens per component; sub-questions
    become monitors as they are wired, keyed by their qid).

    ``wired`` maps qid -> module path for questions that have a live
    monitor. Everything else is REGISTERED, visibly."""
    bank: List[BankQuestion] = []
    for no in sorted(COMPONENTS):
        for lens in BANK_LENSES:
            qid = f"Q{no}.{lens}1"
            bank.append(BankQuestion(
                qid=qid, component_no=no, lens=lens,
                status="monitor" if qid in wired else "registered",
                wired_to=wired.get(qid, "")))
    return bank


#: Questions wired at build (2026-09-04). ~~Grows as checkers deepen~~ —
#: SUPERSEDED 2026-09-05 by ``monitors.build_registry()``, which wires ALL
#: 200 questions (each evaluating against its real store or naming its
#: missing input). This map is retained as the step-9 historical record of
#: what was wired first; nothing should read it for coverage claims —
#: coverage now comes from ``monitors.coverage_of()`` on a run's results.
WIRED_AT_BUILD: Dict[str, str] = {
    # GROUNDED deterministic record checks (money/ruling stores):
    "Q2.G1": "adaptive_apex/health/record_resolvers.py",   # screen verdicts
    "Q23.G1": "adaptive_apex/health/record_resolvers.py",  # trial registry
    "Q50.G1": "adaptive_apex/health/checkers/grounded.py",
    # ALIVE deadlines & heartbeats over the loop progress ledgers:
    "Q2.A1": "adaptive_apex/health/checkers/alive.py",
    "Q17.A1": "adaptive_apex/health/checkers/alive.py",
    "Q38.A1": "adaptive_apex/health/checkers/alive.py",
    "Q50.A1": "adaptive_apex/health/self_test.py",
    # PRODUCTIVE charts & constraint finder:
    "Q30.P1": "adaptive_apex/health/checkers/productive.py",
    "Q49.P1": "adaptive_apex/health/checkers/productive.py",
    # CORRECT planted worlds & drills:
    "Q17.C1": "adaptive_apex/health/checkers/correct.py",
    "Q19.C1": "adaptive_apex/health/checkers/correct.py",
    "Q50.C1": "adaptive_apex/health/self_test.py",
}


def coverage(bank: List[BankQuestion]) -> Dict[str, object]:
    monitors = [q for q in bank if q.status == "monitor"]
    return {
        "total_questions": len(bank),
        "monitors": len(monitors),
        "registered_unwired": len(bank) - len(monitors),
        "share_wired": round(len(monitors) / len(bank), 3) if bank else 0.0,
    }
