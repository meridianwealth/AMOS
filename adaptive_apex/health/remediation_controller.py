"""Remediation Controller v0 — orchestrate-only — and the H38b shadow
ledger. Build step 17 (H38a, H38b, H39; all three RATIFIED 2026-09-08).

WHAT THE CONTROLLER IS AND IS NOT (H38a): a closure state machine over the
work-order stream. It SEQUENCES and VERIFIES; it applies NOTHING — there
is deliberately no code path in this module that edits a file, runs a fix,
or touches a loop. Every apply lands via the existing routes (I/D/R:
Hussain from the page; C: a Claude Code session; G: governance) and the
APPLIED transition takes the ROUTE as evidence. Full auto-apply (B_FULL)
is REJECTED by ruling — it breaches the mandate constraint by construction
(remediation_authority_sim.py, grade D, seeds named; research grades A/B).
C and I are diagnostic-only in perpetuity.

THE CHAIN (v2.1 s54 as ruled in H38a): a work order is CLOSED only at the
end; anything less is OPEN or FALSE-CLOSED. Transitions are sequential —
skipping a state is refused, because a skipped state is exactly where
false closures hide.

H39, THE FALSE-CLOSURE TEST (the sim's single largest lever: false
closures 19.4 -> 2.0 per 24wk, damage -31% at catch 0.9, arm-independent;
reproduced on this machine 2026-09-08): closing requires
  (a) re-run of the ORIGINAL failing probe on a FRESH seed — H9 applied
      to closure; the same seed is refused (a fix can memorise a seed);
  (b) where the finding came from a planted-world class, a re-probe from
      that class;
  (c) a recurrence-risk line — the finding class's H33 control-chart
      position written into the closure record, so a trending class is
      never closed quiet.
A re-probe failure is a HARD STOP (runbook 20, joining runbooks 3 and
10): the order REOPENS at ROOT_CAUSE_ESTABLISHED — the fix was
plausible-but-wrong (the APR literature's majority case, grade A for
shape) and the diagnosis, not just the patch, is suspect.

H38b, THE SHADOW LEDGER: from day one the controller computes, for EVERY
I/D/R work order, what the dynamic per-entry policy WOULD have
auto-applied, and scores the counterfactual once the real (human-applied)
outcome is known. Eligibility (D/R only, deterministic, severity under
the cap) gates APPLICATION, never learning — rev 4b of the sim showed
gating learning starves every entry and collapses the policy. An entry's
readiness needs CONSECUTIVE vindications; any wrong counterfactual
resets to zero (the consecutive-reset earning is a natural rotten-type
filter, sim rev 4). Nothing here EVER applies: graduation to live
auto-apply is a FUTURE RULING, taken only on (a) the pure-shadow phase
complete, (b) owner page latency measured by ALIVE, (c) the H12 ladder
on the apply path. This ledger only measures and reports readiness.

PROVISIONAL VALUES (declared priors, marked, re-ruled from shadow
measurement — H38b): earn 3 consecutive; re-earn 6 after demotion;
shadow phase 28 days; severity cap 1.0.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .ledger import CheckReceipt

SHADOW_BASENAME = "shadow_ledger.jsonl"
CHAIN_BASENAME = "closure_chain.jsonl"

#: The H38a chain, in order. CLOSED is terminal; FALSE_CLOSED is the
#: detected-bad terminal that reopens.
CHAIN = (
    "DETECTED", "DIAGNOSED", "ROOT_CAUSE_ESTABLISHED",
    "REMEDIATION_DETERMINED", "REMEDIATION_TESTED", "REMEDIATION_APPLIED",
    "ORIGINAL_FAILURE_RESOLVED", "REGRESSION_PASSED",
    "RECURRENCE_RISK_ASSESSED", "LEARNING_STORED", "PREVENTION_ESTABLISHED",
)

#: The only routes an apply may land through (H38a). The controller checks
#: the route was NAMED; it cannot and does not perform any of them.
APPLY_ROUTES = ("owner_page_I", "owner_page_D", "owner_page_R",
                "claude_code_C", "governance_G")

#: H38b provisional priors (marked; re-ruled from shadow measurement).
EARN_CONSECUTIVE = 3
REEARN_CONSECUTIVE = 6
SHADOW_PHASE_DAYS = 28
SEVERITY_CAP = 1.0

#: Fix classes the dynamic policy may EVER consider for application.
#: C and I are diagnostic-only in perpetuity (H38a, ruled).
APPLY_ELIGIBLE_CLASSES = ("D", "R")
SHADOW_SCORED_CLASSES = ("I", "D", "R")   # learning is never gated (rev 4b)


class ControllerMisuse(Exception):
    """A transition or close was attempted in a way the rulings forbid."""


@dataclass
class ChainedOrder:
    """One work order's closure chain. The controller's unit of state."""

    order_id: str
    fix_class: str
    finding_class: str            #: For the H33 recurrence-risk line.
    from_planted_class: Optional[str] = None  #: Planted-world class id, if any.
    original_seed: Optional[int] = None       #: Seed of the original failing probe.
    state: str = "DETECTED"
    history: List[dict] = field(default_factory=list)
    reopen_count: int = 0
    closure_record: Optional[dict] = None

    def advance(self, to_state: str, evidence: str,
                applied_via: Optional[str] = None) -> None:
        """One step forward, evidence required. Skips refused: a skipped
        state is where false closures hide."""
        if self.state in ("CLOSED",):
            raise ControllerMisuse(f"{self.order_id} is CLOSED; a "
                                   "correction is a new order")
        if not evidence.strip():
            raise ControllerMisuse(
                f"transition to {to_state} with no evidence — the chain "
                "verifies; an evidence-free step is an assertion")
        idx = CHAIN.index(self.state) if self.state in CHAIN else -1
        if to_state not in CHAIN or CHAIN.index(to_state) != idx + 1:
            raise ControllerMisuse(
                f"{self.state} -> {to_state} skips or reorders the chain "
                f"(H38a: the order is {' -> '.join(CHAIN)})")
        if to_state == "REMEDIATION_APPLIED":
            if applied_via not in APPLY_ROUTES:
                raise ControllerMisuse(
                    "REMEDIATION_APPLIED requires the ROUTE it landed "
                    f"through, one of {APPLY_ROUTES} — the controller "
                    "applies nothing itself (H38a)")
            expected = {"I": "owner_page_I", "D": "owner_page_D",
                        "R": "owner_page_R", "C": "claude_code_C",
                        "G": "governance_G"}[self.fix_class]
            if applied_via != expected:
                raise ControllerMisuse(
                    f"fix class {self.fix_class} lands via {expected}, "
                    f"not {applied_via}")
        self.history.append({"to": to_state, "evidence": evidence,
                             "applied_via": applied_via})
        self.state = to_state

    def close(self, run_on: str,
              reprobe: Callable[[int], bool], fresh_seed: int,
              class_chart_position: str,
              planted_reprobe: Optional[Callable[[], bool]] = None,
              ) -> Tuple[str, List[CheckReceipt]]:
        """H39 in full. Returns (final_state, receipts). ``reprobe`` runs
        the ORIGINAL failing probe with the given seed and returns True

        v9 note (2026-09-09, H59 — behaviour unchanged, never retro-edit
        a built act): MATERIAL closes route through
        ``remediation_v9.close_with_certificate``, which requires the
        closure certificate and counterfactual before reaching this
        method. Calling this directly is the v8 route; it stays valid for
        v8 flows and is visible in the chain ledger by its missing
        certificate — closure without one is FALSE-CLOSED by ruling.
        when the failure is GONE (probe green)."""
        receipts: List[CheckReceipt] = []
        if self.state != CHAIN[-1]:
            raise ControllerMisuse(
                f"close refused at {self.state}: anything short of "
                f"{CHAIN[-1]} is OPEN, not closable (H38a)")
        if self.original_seed is not None and fresh_seed == self.original_seed:
            raise ControllerMisuse(
                "close refused: re-probe seed equals the original seed — "
                "H9 applied to closure demands a FRESH seed (a fix can "
                "memorise a seed)")
        if not class_chart_position.strip():
            raise ControllerMisuse(
                "close refused: no recurrence-risk line — a class already "
                "trending must never be closed quiet (H39c)")

        fresh_ok = reprobe(fresh_seed)
        planted_ok = True
        if self.from_planted_class is not None:
            if planted_reprobe is None:
                raise ControllerMisuse(
                    f"close refused: finding came from planted class "
                    f"{self.from_planted_class!r} and no planted-class "
                    "re-probe was supplied (H39b)")
            planted_ok = planted_reprobe()

        if not fresh_ok or not planted_ok:
            which = ("fresh-seed" if not fresh_ok else
                     f"planted-class {self.from_planted_class}")
            self.state = "ROOT_CAUSE_ESTABLISHED"
            self.reopen_count += 1
            receipts.append(CheckReceipt(
                run_on=run_on, checker="CAPABILITY", component_no=50,
                component_label="Harness itself",
                question_id=f"H39.false_closure.{self.order_id}",
                outcome="AMBER", seed=fresh_seed,
                inputs_note=f"reprobe={which} chart={class_chart_position}",
                detail=(f"FALSE CLOSURE caught: {self.order_id}'s {which} "
                        "re-probe still fails — symptom was silenced, "
                        "fault alive (plausible-but-wrong fix, the APR "
                        "majority class). Order REOPENED at "
                        "ROOT_CAUSE_ESTABLISHED. Hard stop: runbook 20 — "
                        "stop and investigate.")))
            return "FALSE_CLOSED_CAUGHT", receipts

        self.state = "CLOSED"
        self.closure_record = {
            "run_on": run_on, "fresh_seed": fresh_seed,
            "fresh_reprobe": "green",
            "planted_reprobe": ("green" if self.from_planted_class
                                else "not applicable"),
            "recurrence_risk": class_chart_position,
        }
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=50,
            component_label="Harness itself",
            question_id=f"H39.close.{self.order_id}",
            outcome="GREEN", seed=fresh_seed,
            inputs_note=f"chart={class_chart_position}",
            detail=f"{self.order_id} closed at the end of the chain; "
                   "fresh-seed re-probe green; recurrence risk recorded"))
        return "CLOSED", receipts

    def persist(self, root: str = HEALTH_DATA_DIR) -> None:
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, CHAIN_BASENAME), "a",
                  encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(self), sort_keys=True) + "\n")


# --------------------------------------------------------------------------
# H38b: the shadow ledger. Measures; never applies.
# --------------------------------------------------------------------------

@dataclass
class ShadowEntry:
    """Per runbook entry: the earning state of the dynamic policy —
    IN SHADOW. ``live_authority`` exists as a field only so the ledger can
    honestly report that it is False everywhere; nothing in this module
    can set it (graduation is a future ruling, H38b)."""

    entry_key: str
    consecutive_correct: int = 0
    total_scored: int = 0
    total_correct: int = 0
    demotions: int = 0
    required: int = EARN_CONSECUTIVE
    live_authority: bool = False    #: Always False in v0. Ruling-gated.

    @property
    def ready_for_graduation_ruling(self) -> bool:
        """READINESS is reported; graduation is not taken here."""
        return self.consecutive_correct >= self.required


class ShadowLedger:
    """Scores the would-be auto decision for every I/D/R order (learning
    is never gated); eligibility gates what COULD ever be applied (D/R,
    deterministic, severity under cap) — reported per entry."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, SHADOW_BASENAME)
        self.entries: Dict[str, ShadowEntry] = {}

    def load(self) -> "ShadowLedger":
        """Dated addition, 2026-09-19 (build order line 15, item 4): read
        the ledger's own rows back. Before this the nightly constructed
        an EMPTY ledger and reported "no entry at its bar yet" every
        night regardless of what was on disk — a report of nothing
        measured, not of nothing earned. Replays the per-entry state
        from the rows in order (consecutive / total / required / a
        demotion is a row with required = REEARN_CONSECUTIVE and
        consecutive 0). Behaviour of score/demote unchanged."""
        self.entries = {}
        if not os.path.exists(self.path):
            return self
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                e = self.entries.setdefault(r["entry_key"], ShadowEntry(r["entry_key"]))
                e.total_scored += 1
                if r.get("counterfactual_correct"):
                    e.total_correct += 1
                e.consecutive_correct = int(r.get("consecutive", 0))
                e.required = int(r.get("required", EARN_CONSECUTIVE))
                e.live_authority = False      # v0: never live, whatever a row says
        return self

    def would_apply(self, fix_class: str, deterministic: bool,
                    severity: float) -> bool:
        """The ELIGIBILITY test (application gate, never learning gate).
        C and I: never, in perpetuity."""
        return (fix_class in APPLY_ELIGIBLE_CLASSES and deterministic
                and severity <= SEVERITY_CAP)

    def score(self, run_on: str, order_id: str, entry_key: str,
              fix_class: str, deterministic: bool, severity: float,
              human_outcome_correct: bool) -> ShadowEntry:
        """One order's counterfactual, scored once the real outcome is
        known. Every I/D/R order is scored (rev 4b: eligibility gates
        application, never learning); a wrong counterfactual resets the
        consecutive count to zero."""
        if fix_class not in SHADOW_SCORED_CLASSES:
            raise ControllerMisuse(
                f"shadow scores I/D/R only; {fix_class} orders are the "
                "Claude Code / governance lanes")
        e = self.entries.setdefault(entry_key, ShadowEntry(entry_key))
        e.total_scored += 1
        if human_outcome_correct:
            e.total_correct += 1
            e.consecutive_correct += 1
        else:
            e.consecutive_correct = 0
        record = {
            "run_on": run_on, "order_id": order_id, "entry_key": entry_key,
            "fix_class": fix_class,
            "would_have_applied": self.would_apply(
                fix_class, deterministic, severity),
            "counterfactual_correct": human_outcome_correct,
            "consecutive": e.consecutive_correct,
            "required": e.required,
            "ready_for_graduation_ruling": e.ready_for_graduation_ruling,
            "live_authority": e.live_authority,   # always False in v0
        }
        os.makedirs(self.root, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
        return e

    def demote(self, entry_key: str) -> ShadowEntry:
        """Demote-fast, permanent rule: one live auto failure would
        de-authorise back to shadow re-earn at double the count. In v0
        nothing is live, but the mechanism ships now so graduation lands
        on tested machinery."""
        e = self.entries.setdefault(entry_key, ShadowEntry(entry_key))
        e.demotions += 1
        e.consecutive_correct = 0
        e.required = REEARN_CONSECUTIVE
        e.live_authority = False
        return e

    def report(self, run_on: str) -> CheckReceipt:
        ready = sorted(k for k, e in self.entries.items()
                       if e.ready_for_graduation_ruling)
        return CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=50,
            component_label="Harness itself", question_id="H38b.shadow",
            outcome="GREEN", seed=None,
            inputs_note=f"entries={len(self.entries)} "
                        f"scored={sum(e.total_scored for e in self.entries.values())}",
            detail=("shadow ledger: "
                    + (f"{len(ready)} entr(y/ies) ready for a graduation "
                       f"RULING ({ready}) — nothing auto-applies in v0; "
                       "graduation needs (a) shadow phase complete, "
                       "(b) page latency measured, (c) H12 on the apply "
                       "path" if ready else
                       "no entry at its consecutive-vindication bar yet; "
                       f"priors earn={EARN_CONSECUTIVE} "
                       f"re-earn={REEARN_CONSECUTIVE} "
                       f"phase={SHADOW_PHASE_DAYS}d (provisional, "
                       "re-ruled from shadow measurement)")))
