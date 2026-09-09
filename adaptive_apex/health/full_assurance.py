"""RUN FULL ASSURANCE — one touch, one report. Build step 22 (H44).

THE SCORECARD SHAPE IS RULED (Hussain, 2026-09-08; H19 upheld): verdicts
are WORDS on top — fine / watch / failing / not graded — per checker and
per domain; per-domain percentages appear BENEATH as reporting only; and
NO OVERALL SINGLE NUMBER EXISTS ANYWHERE. This module enforces the last
clause in code: the report dict has no overall key, the renderer writes
the refusal line into the page, and the pinning test greps the artifact.

THE ACCEPTANCE MATRIX: H44 implements the v2.1 s56 twenty-test matrix as
planted cases. The s56 document itself is NOT HELD (addendum 219), so the
twenty cases below are drawn from the estate's own DoD planted worlds —
every one names the pytest node that runs it — and each carries the same
honest marker: its mapping to s56's ruled identities is UNCONFIRMED until
the document lands (I-class ask on record). Tests not yet supported
report SKIP with the named dependency, never pass.

DEGRADED MODE (H44, ss52-53): a missing capability never aborts the run —
each section runs inside its own guard; a section that cannot run states
its assurance limitation in plain words and the run continues at the
strongest available level.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, asdict
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import CHECKERS, HEALTH_DATA_DIR
from .ledger import CheckReceipt

REPORT_BASENAME = "full_assurance_report.json"
REPORT_PAGE_BASENAME = "full_assurance_report.txt"

#: The s56 mapping marker every case carries until the document lands.
S56_UNCONFIRMED = ("s56 mapping unconfirmed — v2.1 document not held "
                   "(I-class ask on record, addendum 219)")


@dataclass(frozen=True)
class AcceptanceCase:
    case_id: int
    name: str
    lens: str
    test_node: str          #: pytest node id that runs the planted case.
    s56_mapping: str = S56_UNCONFIRMED


#: Twenty planted cases, one per line, spanning all eight checkers and the
#: work-order machinery. Every node is a REAL test in this repo.
ACCEPTANCE_MATRIX: Tuple[AcceptanceCase, ...] = (
    AcceptanceCase(1, "planted orphan flagged and G8-classified",
                   "CAPABILITY",
                   "tests/test_health_capability.py::test_dod_planted_orphan_is_flagged_and_classified_G8"),
    AcceptanceCase(2, "planted two-owner function flagged G5", "CAPABILITY",
                   "tests/test_health_capability.py::test_dod_planted_two_owner_function_is_flagged_and_classified_G5"),
    AcceptanceCase(3, "planted lost opportunity: first-lost stage named",
                   "CAPABILITY",
                   "tests/test_health_opportunity_replay.py::test_dod_planted_loss_names_the_first_lost_stage_exactly"),
    AcceptanceCase(4, "missing opportunity list surfaces I-class block",
                   "CAPABILITY",
                   "tests/test_health_opportunity_replay.py::test_dod_missing_list_surfaces_the_block_as_an_I_class_work_order"),
    AcceptanceCase(5, "planted overfitted fix caught; order reopens",
                   "CAPABILITY",
                   "tests/test_health_remediation_controller.py::test_dod_overfitted_fix_caught_at_false_closure_and_reopens"),
    AcceptanceCase(6, "shadow ledger consecutive-reset vindication",
                   "CAPABILITY",
                   "tests/test_health_remediation_controller.py::test_dod_planted_stream_yields_consecutive_reset_vindication"),
    AcceptanceCase(7, "planted un-auditable crossing flagged", "CAPABILITY",
                   "tests/test_health_interface_boundary.py::test_dod_planted_unauditable_crossing_is_flagged"),
    AcceptanceCase(8, "planted undeclared read is a boundary violation",
                   "CAPABILITY",
                   "tests/test_health_interface_boundary.py::test_dod_planted_undeclared_read_is_a_knowledge_boundary_violation"),
    AcceptanceCase(9, "recurring class escalates to architectural review",
                   "CAPABILITY",
                   "tests/test_health_escalation_signals.py::test_dod_planted_recurring_class_escalates_to_architectural_review"),
    AcceptanceCase(10, "signal baselines accumulate with unmeasured labels",
                   "CAPABILITY",
                   "tests/test_health_escalation_signals.py::test_dod_baselines_accumulate_with_unmeasured_labels"),
    AcceptanceCase(11, "predictive surface emits nothing above AMBER",
                   "CAPABILITY",
                   "tests/test_health_escalation_signals.py::test_dod_nothing_above_amber_even_on_a_wild_point"),
    AcceptanceCase(12, "both standing necessity lines emit with evidence",
                   "CAPABILITY",
                   "tests/test_health_capability.py::test_dod_both_standing_necessity_lines_emit_with_evidence"),
    AcceptanceCase(13, "bare 'review required' finding rejected",
                   "GROUNDED",
                   "tests/test_health_capability.py::test_dod_bare_review_required_is_rejected"),
    AcceptanceCase(14, "nonexistent-record citation halts its emitter",
                   "GROUNDED",
                   "tests/test_health_mechanical_checkers.py::test_dod_nonexistent_record_halts_emitter_and_files_finding"),
    AcceptanceCase(15, "planted stalled queue reported within one run",
                   "ALIVE",
                   "tests/test_health_mechanical_checkers.py::test_dod_planted_stalled_queue_reported_within_one_run"),
    AcceptanceCase(16, "every planted break flagged and attributed",
                   "CORRECT",
                   "tests/test_health_mechanical_checkers.py::test_dod_every_planted_break_flagged_and_attributed"),
    AcceptanceCase(17, "a suite missing one mutation cannot raise RED",
                   "CORRECT",
                   "tests/test_health_authority_and_cadence.py::test_dod_missing_one_mutation_blocks_red"),
    AcceptanceCase(18, "the v21->v23 skew class caught on a planted case",
                   "ARCHITECTURE",
                   "tests/test_health_judgment_checkers.py::test_dod_v21_v23_skew_class_caught_on_planted_case"),
    AcceptanceCase(19, "planted desync freezes only its joint", "HARMONY",
                   "tests/test_health_judgment_checkers.py::test_dod_planted_desync_reds_only_its_joint"),
    AcceptanceCase(20, "ambiguous goal raises the flag and a desk question",
                   "DOUBLE_LOOP",
                   "tests/test_health_judgment_checkers.py::test_dod_ambiguous_goal_raises_flag_and_desk_question"),
)


def run_acceptance(runner: Optional[Callable[[List[str]], int]] = None,
                   ) -> Dict[int, str]:
    """Run the twenty planted cases; PASS / FAIL / SKIP per case. The
    default runner shells out to pytest on the mapped nodes (real
    execution, not a claim); a case whose node cannot be collected
    reports SKIP with the dependency named in the report."""
    nodes = [c.test_node for c in ACCEPTANCE_MATRIX]
    if runner is None:
        def runner(ns: List[str]) -> int:
            return subprocess.run(
                [sys.executable, "-m", "pytest", "-q", *ns],
                capture_output=True).returncode
    results: Dict[int, str] = {}
    for case in ACCEPTANCE_MATRIX:
        code = runner([case.test_node])
        if code == 0:
            results[case.case_id] = "PASS"
        elif code == 4:     # pytest: usage error / not collected
            results[case.case_id] = ("SKIP — dependency: test node "
                                     f"{case.test_node} not collectable")
        else:
            results[case.case_id] = "FAIL"
    return results


# --------------------------------------------------------------------------
# The report: words on top, reporting-only percentages, NO overall number.
# --------------------------------------------------------------------------

_WORST = {"RED": 0, "ERROR": 0, "AMBER": 1, "GREEN": 2, "SKIPPED": 3}
_WORD = {0: "failing", 1: "watch", 2: "fine", 3: "not graded"}


def words_and_percentages(receipts: Sequence[CheckReceipt],
                          ) -> Dict[str, object]:
    """Per-checker and per-domain words from the worst outcome present;
    per-domain evaluated-green shares as REPORTING ONLY. No overall
    number is computed — deliberately, by ruling."""
    per_checker: Dict[str, int] = {}
    per_domain: Dict[str, List[str]] = {}
    for r in receipts:
        band = _WORST[r.outcome]
        if r.outcome != "SKIPPED":
            per_checker[r.checker] = min(
                per_checker.get(r.checker, 3), band)
        # domain = the loop, resolved from the component number's bank
        # entry when available; receipts carry component_label already.
        per_domain.setdefault(r.component_label, []).append(r.outcome)
    checker_words = {c: _WORD[per_checker.get(c, 3)] for c in CHECKERS}
    domain_pct = {}
    for dom, outs in sorted(per_domain.items()):
        evaluated = [o for o in outs if o != "SKIPPED"]
        if evaluated:
            domain_pct[dom] = round(
                100.0 * sum(1 for o in evaluated if o == "GREEN")
                / len(evaluated), 1)
    return {"checker_words": checker_words,
            "domain_percentages_reporting_only": domain_pct,
            "no_overall_number": ("by ruling (2026-09-08; H19 upheld): "
                                  "no overall assurance number exists "
                                  "anywhere")}


def run_full_assurance(run_on: str, root: str = ".",
                       health_root: str = HEALTH_DATA_DIR,
                       with_acceptance: bool = False,
                       acceptance_runner=None) -> Dict[str, object]:
    """The one-touch run: every checker's light surface that can run from
    the estate's stores tonight, plus the CAPABILITY inventory
    reconciliation and the opportunity trace, into ONE report. Each
    section is guarded — degraded mode states the limitation in plain
    words and continues (H44)."""
    receipts: List[CheckReceipt] = []
    limitations: List[str] = []

    def guarded(section: str, fn) -> None:
        try:
            got = fn()
            receipts.extend(got or [])
        except Exception as exc:            # degraded mode, per ruling
            limitations.append(
                f"{section}: could not run ({type(exc).__name__}: {exc}) "
                "— assurance is LIMITED here; the run continued at the "
                "strongest available level")

    def _capability():
        from .capability import (SpecRequirement, derive_inventory,
                                 reconcile, write_matrix)
        from .graphs import (LineageRecorder, MeasuredDependencyGraph,
                             TraceabilityMatrix)
        matrix = TraceabilityMatrix(at_commit="full-assurance",
                                    repo_root=root)
        graph = MeasuredDependencyGraph(
            LineageRecorder(root=health_root).events())
        # Requirements derived from the v8 spec's own build-order
        # surfaces (steps 1-22) — the scoped package is reconciled
        # against what the spec demands of it, so an orphan finding
        # means "no spec node demands this", not "my sample was small"
        # (the flaky-lens false-positive mode checker_v8_sim priced).
        reqs = [SpecRequirement(f"health.{name}", terms) for name, terms in (
            ("ledger", ("ledger",)), ("finding", ("finding",)),
            ("graphs", ("graphs", "lineage")),
            ("work_orders", ("work order",)),
            ("checkers", ("checker",)),
            ("question_bank", ("question bank",)),
            ("monitors", ("monitor",)), ("runbooks", ("runbook",)),
            ("authority", ("authority",)), ("scheduler", ("cadence",)),
            ("crew_page", ("crew page",)), ("self_test", ("self-test",)),
            ("tester_scoring", ("tester_scoring", "tester scoring")),
            ("learning_health", ("learning health", "recurrence")),
            ("record_resolvers", ("resolver",)),
            ("backfill", ("backfill",)), ("watcher", ("watcher",)),
            ("experiment_gate", ("experiment",)),
            ("lineage_probe", ("lineage probe",)),
            ("capability", ("capability",)),
            ("opportunity_replay", ("opportunity",)),
            ("remediation_controller", ("remediation", "shadow ledger")),
            ("interface_questions", ("interface sufficiency", "boundary")),
            ("predictive_signals", ("predictive signal",)),
            ("gate_measurement", ("gate adaptability",)),
            ("full_assurance", ("full assurance", "one touch")),
        )]
        # Requirements from the estate's OTHER governing specs — added
        # 2026-09-09 after the vendor-catalogue discovery layer sat
        # ABSENT for weeks with nothing watching (operator feedback,
        # addendum 231): an inventory that reconciles a package only
        # against its own spec cannot see a designed-but-unbuilt node in
        # anyone else's. The prospecting spec's canonical modules and
        # its universe-layer catalogue node join the requirement set;
        # scope widens to the whole estate so orphans/misses surface
        # anywhere. (Creation/testing spec nodes join as their canonical
        # module lists are wired — named, not silently absent.)
        reqs += [SpecRequirement(f"prospecting.{name}", terms)
                 for name, terms in (
            ("universe_graph", ("universe graph", "universe_graph")),
            ("screen_on_touch", ("screening gate", "screen-on-touch")),
            # The ladder shipped as the staged L0->L1->focus chain (the
            # spec's own F4 resolution, ruled 2026-09-02) — the terms
            # name the implementing stages, not a module that was never
            # meant to exist standalone.
            ("attention_ladder", ("light scan", "focus allocator")),
            ("attention_index", ("attention index", "restless")),
            ("budget_governor", ("budget governor", "knapsack")),
            ("frontier_ledger", ("frontier",)),
            ("fabric_ledger", ("fabric ledger", "fabric_ledger")),
            ("attribution_router", ("attribution router", "return router")),
            ("sentinel", ("sentinel",)),
            ("catalogue_discovery", ("catalogue discovery",
                                     "catalogue_discovery")),
            ("targeting_table", ("targeting table", "targeting_table")),
            ("pre_screener", ("pre-screener", "pre_screener")),
            ("crowding_meter", ("crowding",)),
            ("presence_buckets", ("presence",)),
            ("timeframe_labels", ("timeframe",)),
            ("condition_stamps", ("condition stamp", "stamps")),
            ("listing_feed", ("listing feed", "listing_feed")),
            ("universe_bridge", ("universe bridge", "universe_sync")),
            ("exploration_slice", ("exploration",)),
            ("emission_tick", ("measurement-lane tick", "emission")),
            ("change_detector", ("change detector",)),
            ("cold_start", ("cold start",)),
            ("family_coverage", ("family-coverage", "family coverage")),
            ("taxonomy", ("taxonomy", "return-based clusters")),
        )]
        inv = derive_inventory(matrix, reqs, graph,
                               module_scope=("adaptive_apex/health/",
                                             "adaptive_apex/prospecting/"))
        write_matrix(inv, root=health_root)
        rs, _ = reconcile(run_on, inv, graph)
        return rs

    def _replay():
        from .opportunity_replay import OpportunityReplay
        from .stage_probers import EstateStageProber

        # All ten stages probed from the loops' own records (wired
        # 2026-09-09); stages the records cannot separate answer
        # UNMEASURED with the waiting input named — never a pass.
        rs, _, _ = OpportunityReplay(root=health_root).run(
            run_on, EstateStageProber(root=root))
        return rs

    def _shadow():
        from .remediation_controller import ShadowLedger
        return [ShadowLedger(root=health_root).report(run_on)]

    def _signals():
        from .capability import LIFECYCLE_STATUSES  # noqa: F401 (import guard)
        from .graphs import LineageRecorder, MeasuredDependencyGraph
        from .predictive_signals import SignalBoard, compute_signals
        graph = MeasuredDependencyGraph(
            LineageRecorder(root=health_root).events())
        vals = compute_signals(graph, components_with_receipts=[],
                               inventory_missing=0,
                               open_boundary_findings=0)
        return SignalBoard(root=health_root).record(run_on, vals)

    def _necessity():
        from .capability import necessity_receipts, standing_necessity_lines
        return necessity_receipts(run_on, standing_necessity_lines(run_on))

    guarded("capability reconciliation", _capability)
    guarded("known-opportunity replay", _replay)
    guarded("shadow ledger", _shadow)
    guarded("predictive signals", _signals)
    guarded("necessity assessments", _necessity)

    # ATTESTED (H34): every check leaves a receipt in the ONE harness
    # ledger — report files are projections, the ledger is the record.
    from .ledger import HarnessLedger
    ledger = HarnessLedger(root=health_root)
    for r in receipts:
        ledger.append(r)

    body = words_and_percentages(receipts)
    report: Dict[str, object] = {
        "run_on": run_on,
        **body,
        "assurance_limitations": limitations or ["none"],
        "receipts": len(receipts),
    }
    if with_acceptance:
        acc = run_acceptance(acceptance_runner)
        report["acceptance_matrix"] = {
            str(c.case_id): {"name": c.name, "result": acc[c.case_id],
                             "s56_mapping": c.s56_mapping}
            for c in ACCEPTANCE_MATRIX}

    os.makedirs(health_root, exist_ok=True)
    with open(os.path.join(health_root, REPORT_BASENAME), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, sort_keys=True, indent=1)
    lines = [f"AMOS FULL ASSURANCE — {run_on}", ""]
    for c, w in body["checker_words"].items():
        lines.append(f"  {c:<14} {w}")
    lines.append("")
    lines.append("per-domain green shares (REPORTING ONLY — verdicts are "
                 "the words above):")
    for d, p in body["domain_percentages_reporting_only"].items():
        lines.append(f"  {d:<32} {p}%")
    lines.append("")
    lines.append(str(body["no_overall_number"]))
    for lim in limitations:
        lines.append(f"LIMITATION: {lim}")
    with open(os.path.join(health_root, REPORT_PAGE_BASENAME), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return report
