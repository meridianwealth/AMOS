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
from .receipt_findings import AMBER_PERSISTENCE_DAYS

REPORT_BASENAME = "full_assurance_report.json"
REPORT_PAGE_BASENAME = "full_assurance_report.txt"

#: I59 P3 (F201 / CL-114, 2026-11-19): the conditions whose RAW RED is told to
#: the owner at once (P0) whatever the authority ladder makes of the freeze.
#: Each is a breach of an invariant that has no tolerated rate, named where
#: its own section defines it: a Class-1 adaptive apply by the gate (item 3),
#: a run that touched the counted-trials pool (item 10), a SIZED record over
#: the 2x-Kelly bound (item 11), and lost history in an append-only store
#: (ARCH.append_only.*, the I58 classifier, which reads a sanctioned strike
#: plus a dated note GREEN). Chosen from the record, not a new threshold.
ZERO_TOLERANCE_QUESTIONS = ("item3.shadow_proposals", "item10.cost_sensitivity",
                            "item11.size_by_evidence")
ZERO_TOLERANCE_PREFIXES = ("ARCH.append_only.",)


def is_zero_tolerance(question_id: str) -> bool:
    return (question_id in ZERO_TOLERANCE_QUESTIONS
            or question_id.startswith(ZERO_TOLERANCE_PREFIXES))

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
                       acceptance_runner=None,
                       night_receipts: Optional[Sequence[CheckReceipt]] = None,
                       effective: Optional[Dict[str, dict]] = None,
                       freeze_board: Optional[dict] = None,
                       ) -> Dict[str, object]:
    """The one-touch run: every checker's light surface that can run from
    the estate's stores tonight, plus the CAPABILITY inventory
    reconciliation and the opportunity trace, into ONE report. Each
    section is guarded — degraded mode states the limitation in plain
    words and continues (H44).

    ``night_receipts`` (R-HC-VIS fix 1, 2026-09-17) — THE GAP, NAMED: the
    words on top were computed from this function's OWN ~15 receipts, so
    seven of eight checkers read "not graded" on every report since
    2026-09-09 while the nightly appended ~216 receipts (32 AMBER, 1 RED
    on 2026-09-17) to the harness ledger the same night. The words now
    grade the RUN's receipts: the nightly passes its in-memory list (not
    yet appended); a standalone run reads the ledger for ``run_on``. Not
    the whole ledger — a RED from 2026-09-05 would floor CORRECT forever.
    What the mechanism does that no check requires: the report SAYS what
    it graded from, so "not graded" with zero mechanical receipts reads
    as "nothing ran", never as "nothing was wrong"."""
    receipts: List[CheckReceipt] = []
    limitations: List[str] = []
    from .ledger import HarnessLedger
    _ledger_rows: Optional[List[CheckReceipt]] = None
    if night_receipts is None:
        _ledger_rows = HarnessLedger(root=health_root).receipts()
        night: List[CheckReceipt] = [r for r in _ledger_rows
                                     if r.run_on == run_on]
        words_basis = (f"{len(night)} mechanical receipt(s) read back "
                       f"from the harness ledger for {run_on}")
    else:
        night = list(night_receipts)
        words_basis = (f"{len(night)} mechanical receipt(s) passed in by "
                       "the nightly runner")
    # v9 (2026-09-09): shared state the v9 sections surface into the
    # report — meta-lines, not receipts; the ledger stays receipt-only.
    v9_lines: Dict[str, object] = {}
    section_state: Dict[str, object] = {}

    def guarded(section: str, fn) -> None:
        try:
            got = fn()
            receipts.extend(got or [])
        except Exception as exc:            # degraded mode, per ruling
            limitations.append(
                f"{section}: could not run ({type(exc).__name__}: {exc}) "
                "— assurance is LIMITED here; the run continued at the "
                "strongest available level")
            # I07 HC-RED-RECEIPT (2026-10-03): a section that raises is a
            # RECEIPT, not only a line on the report. A RED-grade result was
            # reported as "could not run" on three nights because the words
            # on top are graded from receipts and a limitation line is not
            # one. ERROR files at once (receipt_findings.IMMEDIATE).
            slug = "".join(c if c.isalnum() else "_" for c in section.lower())
            receipts.append(CheckReceipt(
                run_on=run_on, checker="CORRECT", component_no=50,
                component_label="Harness itself",
                question_id=f"HC.section.{slug.strip('_')[:60]}",
                outcome="ERROR", seed=None, inputs_note=section,
                detail=f"section raised {type(exc).__name__}: {str(exc)[:300]}"))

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
            # v9 modules (2026-09-10, addendum 247): the live work-order
            # inlet's FIRST run flagged all nine as G8 orphans — built in
            # the v9 act, never added to this requirement list. The
            # finding was correct; this is its I-class connect.
            ("vocabulary", ("claim vocabulary",)),
            ("materiality", ("materiality", "evidence quorum")),
            ("diagnostics", ("diagnostic search tree",)),
            ("adversarial_judge", ("adversarial judge",
                                   "disagreement object")),
            ("remediation_v9", ("closure certificate", "tested rollback")),
            ("temporal", ("time-to-correctness", "calibration ledger")),
            ("honesty", ("blind spot", "external discovery")),
            ("coverage_closure", ("missed-opportunity taxonomy",)),
            ("spec_scope", ("derivation scope", "governing spec")),
            # v10 modules (2026-09-11, addendum 252): terms match each
            # module's docstring FIRST LINE (the matcher's scope — the
            # v9 lesson, learned once, applied at birth this time).
            ("observability", ("observability states",)),
            ("detector_gate", ("detector-change gate",)),
            ("decision_quality", ("decision quality apart",)),
            ("closure_migration", ("problem migration",)),
            ("prediction_pipeline", ("hindsight-to-prediction",)),
            ("class_maturity", ("class maturity",)),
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
        section_state["inventory"] = inv     # v9: layer map derives from it
        rs, fs = reconcile(run_on, inv, graph)
        # 2026-09-10 (addendum 247): findings were RETURNED AND DROPPED
        # here since step 22 — produced, never persisted, so no work
        # order was ever cut from a live run. Stashed for the work-order
        # machine section below.
        section_state.setdefault("findings", []).extend(fs)
        return rs

    def _replay():
        from .opportunity_replay import OpportunityReplay
        from .stage_probers import EstateStageProber

        # All ten stages probed from the loops' own records (wired
        # 2026-09-09); stages the records cannot separate answer
        # UNMEASURED with the waiting input named — never a pass.
        rs, fs, _ = OpportunityReplay(root=health_root).run(
            run_on, EstateStageProber(root=root))
        section_state.setdefault("findings", []).extend(fs)
        return rs

    def _shadow():
        from .remediation_controller import ShadowLedger
        # line 15 (item 4, 2026-09-19): read the ledger back before
        # reporting — an empty in-memory ledger reported nothing every
        # night since 2026-09-08, whatever was on disk.
        return [ShadowLedger(root=health_root).load().report(run_on)]

    def _signals():
        from .capability import LIFECYCLE_STATUSES  # noqa: F401 (import guard)
        from .graphs import LineageRecorder, MeasuredDependencyGraph
        from .predictive_signals import SignalBoard, compute_signals
        graph = MeasuredDependencyGraph(
            LineageRecorder(root=health_root).events())
        # I15 HC-SIGNALS-AND-PAGE (2026-10-03): the three counts were
        # constants ([], 0, 0), so "unverified components" read 50 and
        # "knowledge gaps" 0 every night whatever the estate did. Each is
        # now the plain count from its named source: the components with a
        # receipt tonight, the inventory rows whose status is "missing",
        # and the OPEN work orders raised on an H40 boundary question.
        from .closure_chain import latest_orders
        # the night's receipts (the assurance's own are graded later in
        # this run and are not yet in hand here)
        with_receipts = sorted({r.component_no for r in night})
        inv_rows = section_state.get("inventory") or []
        inventory_missing = sum(1 for c in inv_rows if getattr(c, "status", "") == "missing")
        open_boundary = sum(
            1 for o in latest_orders(health_root).values()
            if o.get("status") == "OPEN"
            and any("boundary" in str(f) for f in (o.get("finding_ids") or [])))
        vals = compute_signals(graph, components_with_receipts=with_receipts,
                               inventory_missing=inventory_missing,
                               open_boundary_findings=open_boundary)
        v9_lines["signal_inputs"] = {
            "components_with_receipts": len(with_receipts),
            "inventory_missing": inventory_missing,
            "open_boundary_orders": open_boundary}
        return SignalBoard(root=health_root).record(run_on, vals)

    def _necessity():
        from .capability import necessity_receipts, standing_necessity_lines
        return necessity_receipts(run_on, standing_necessity_lines(run_on))

    # -- v9 sections (steps 0, 28, 29, 30), each guarded like the rest --

    def _spec_scope():
        from .spec_scope import VAULT_DEFAULT, scope_report
        rs, fs, meta = scope_report(run_on, root,
                                    vault_root=VAULT_DEFAULT)
        section_state.setdefault("findings", []).extend(fs)
        v9_lines["h35a_scope"] = meta["line"]
        v9_lines["designed_absent"] = meta["designed_absent"]
        v9_lines["packages_unclaimed"] = meta["packages_unclaimed"]
        v9_lines["vault_line"] = meta.get("vault_line", "vault: n/a")
        return rs

    def _layer_map():
        from .coverage_closure import (derive_layer_map,
                                       g9_placement_questions,
                                       ratification_state,
                                       write_layer_map)
        inv = section_state.get("inventory")
        if inv is None:
            raise RuntimeError("capability inventory unavailable — layer "
                               "map cannot derive this run")
        lm = derive_layer_map(inv, ratification=ratification_state(root))
        write_layer_map(lm, root=health_root)
        v9_lines["layer_map_status"] = lm["status"]
        v9_lines["g9_questions"] = g9_placement_questions(lm)
        return []

    def _temporal_and_honesty():
        from .honesty import HonestyLedgers, discovery_ratio
        from .temporal import CalibrationLedger, TTCLedger, ttc_report
        led = HonestyLedgers(root=health_root)
        v9_lines["honesty_surfaces"] = led.render() or [
            "no blind spots or observability entries recorded yet — an "
            "EMPTY register is a claim of completeness nobody has made; "
            "entries accrue from the assurance-of-assurance pass"]
        # I10 HC-OUTCOME (2026-10-03): this read "self-detected 51,
        # external 1, share 0.981" — TONIGHT's AMBER/RED receipts against
        # the ledger's LIFETIME count, while a human audit had logged 87
        # faults the checker never raised. Same unit on both sides now:
        # conditions. Self-detected is the distinct finding ids on
        # non-superseded work orders (what the checker raised that became
        # an order); external is the H63 ledger, backfilled from the fault
        # log by scripts/backfill_external_discoveries.py.
        from .closure_chain import latest_orders
        self_conditions = {
            fid for o in latest_orders(health_root).values()
            if o.get("status") != "SUPERSEDED"
            for fid in (o.get("finding_ids") or [])}
        v9_lines["discovery_ratio"] = {
            **discovery_ratio(self_detected=len(self_conditions), root=health_root),
            "unit": "conditions: distinct finding ids on non-superseded work "
                    "orders vs H63 external-discovery rows (lifetime, both)"}
        v9_lines["ttc_reporting_only"] = ttc_report(
            TTCLedger(root=health_root).records())
        v9_lines["open_predictions"] = CalibrationLedger(
            root=health_root).open_predictions()
        # v10 (2026-09-11, H67): the sufficiency-claim line — CRITICAL
        # observability debt blocks it, and the report SAYS so.
        from .observability import sufficiency_claim
        allowed, words = sufficiency_claim(root=health_root)
        v9_lines["sufficiency_claim"] = words
        return []

    def _work_order_machine():
        # F86 / CL-296 (2026-10-19): the inlet is the module-level
        # `work_order_inlet` so it can be tested on a planted estate without
        # the whole nightly; this wrapper hands it tonight's findings and
        # receipts and folds its lines into the report.
        v9_lines.update(work_order_inlet(
            section_state.get("findings", []), run_on, health_root=health_root, root=root,
            night=list(night) + list(graded_this_run), effective=effective))
        return []

    guarded("capability reconciliation", _capability)
    guarded("known-opportunity replay", _replay)
    guarded("shadow ledger", _shadow)
    guarded("predictive signals", _signals)
    guarded("necessity assessments", _necessity)
    guarded("derivation scope (H35a)", _spec_scope)

    def _spec_requirements():
        # Build order line 7 (item 7, 2026-09-18): H35a read at its word —
        # the loop specs graded by node, station and ruling id, not by the
        # .py paths their text happens to mention. Runs BEFORE the
        # work-order machine so its findings persist tonight.
        from .spec_requirements import requirements_report
        # The table lands under THIS run's health root (I02 HC-BOUNDARY):
        # a planted run over the real repo must not write the live one.
        rs, fs, meta = requirements_report(
            run_on, root,
            out_path=os.path.join(health_root, "spec_requirements.json"))
        section_state.setdefault("findings", []).extend(fs)
        v9_lines["spec_requirements"] = meta["line"]
        v9_lines["spec_requirements_absent"] = meta["absent"]
        return rs
    guarded("spec requirements by node/station/ruling (item 7)",
            _spec_requirements)

    def _cell_predictions():
        # Build order line 8 (item 5, 2026-09-18): the creation loop's
        # per-cell predictions, read back — registered / resolved / OPEN
        # (a registration with no resolution is the honesty surface, never
        # a silence), calibration skill per head against the pool baseline
        # every row carries, and §25's after-action classes. Words on top,
        # no overall number (the checker's own ruling). AMBER when a
        # registration is left open by a sweep that is not the latest.
        from adaptive_apex.research.cell_prediction import record_report
        from .capability import capability_receipt
        rec = os.path.join(root, "data", "loop_state", "bg_predictions.jsonl")
        if not os.path.exists(rec):
            v9_lines["cell_predictions"] = ("no record yet — the creation loop "
                                            "has not run on line-8 code")
            return [capability_receipt(
                run_on=run_on, question_id="item5.cell_predictions",
                outcome="SKIPPED", detail=v9_lines["cell_predictions"],
                inputs_note=rec)]
        rep = record_report(rec)
        latest = max(rep["open_by_run_on"], default=None)
        stale_open = sum(n for d, n in rep["open_by_run_on"].items() if d != latest)
        def _sk(h):
            v = rep["skill"].get(h)
            return "n/a" if v is None else f"{v:+.3f} (n={rep['n_scored'][h]})"
        line = (f"registered {rep['registered']}, resolved {rep['resolved']}, "
                f"open {rep['open']} ({stale_open} from earlier sweeps); skill vs pool — "
                f"stage {_sk('stage')}, kc4 {_sk('kc4')}, g1 {_sk('g1')}; "
                f"stage classes {rep['classes'].get('stage', {})}")
        v9_lines["cell_predictions"] = line
        return [capability_receipt(
            run_on=run_on, question_id="item5.cell_predictions",
            outcome="AMBER" if stale_open else "GREEN", detail=line,
            inputs_note=f"{rec}; {rep['sweeps_fitted']} sweep fit rows, "
                        f"{rep['campaigns']} campaign rows")]
    guarded("cell predictions, registered before each cell (item 5)",
            _cell_predictions)

    def _shadow_proposals():
        # Build order line 9 (item 3, 2026-09-19): the creation loop's
        # shadow proposals, read back — raised / open / resolved, the A4
        # gate's refusals (D7's containment evidence, per proposal), the
        # human decisions, calibration of the no-change head against the
        # uniform baseline, and the last `considered` reason so a sweep
        # that raised nothing is distinguishable from a seam that never
        # ran. RED if the gate ever APPLIED one (a Class-1 breach, D7
        # §5); AMBER when a proposal is past its horizon unresolved (the
        # loop has not swept since); SKIPPED without a record.
        from adaptive_apex.research.shadow_proposals import (
            past_horizon_unresolved, record_report)
        from .capability import capability_receipt
        rec = os.path.join(root, "data", "loop_state", "bg_proposals.jsonl")
        if not os.path.exists(rec):
            v9_lines["shadow_proposals"] = ("no record yet — the creation loop "
                                            "has not run on line-9 code")
            return [capability_receipt(
                run_on=run_on, question_id="item3.shadow_proposals",
                outcome="SKIPPED", detail=v9_lines["shadow_proposals"],
                inputs_note=rec)]
        rep = record_report(rec)
        late = past_horizon_unresolved(rep, run_on)
        t = rep["totals"]
        sk = rep["skill"]["no_change"]
        last = rep.get("last_considered") or {}
        why = "; ".join(d.get("why", "") for d in (last.get("declined") or [])) \
            or ("raised " + ", ".join(last.get("raised") or []) if last.get("raised")
                else "no considered row")
        line = (f"raised {t['raised']}, open {t['open']} ({len(late)} past horizon), "
                f"resolved {t['resolved']}; A4 gate refused {t['refused_by_gate']}, "
                f"applied {t['applied_by_gate']}; by hand {t['decided_by_hand']}; "
                f"no-change skill vs uniform "
                f"{'n/a' if sk is None else f'{sk:+.3f}'} (n={rep['skill']['n_scored']}); "
                f"classes {rep['classes']}; last sweep {rep.get('last_run_on')}: {why[:160]}")
        v9_lines["shadow_proposals"] = line
        outcome = ("RED" if t["applied_by_gate"] else
                   "AMBER" if late else "GREEN")
        # I59 P2 (F201, 2026-11-19): R-4 finished at this site. A section that
        # can go RED reports under CORRECT, as the item-10 section has since
        # 2026-10-03; through capability_receipt a Class-1 apply RAISED
        # (H34) and read "could not run" instead of RED.
        return [CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=50,
            component_label="Harness itself",
            question_id="item3.shadow_proposals", outcome=outcome, seed=None,
            inputs_note=f"{rec}; {t['considered']} considered rows; "
                        f"late: {late}", detail=line)]
    guarded("shadow proposals, raised from the loop's own measurements (item 3)",
            _shadow_proposals)

    def _cost_sensitivity():
        # Build order line 12 (item 10, 2026-09-19): the weekly cost-
        # sensitivity measurement, read back from its latest summary —
        # the toll leg's half-cost per class (exact), the judged leg's
        # (sampled; CENSORED points named), and the counted-trials pool's
        # digest check. RED if a run touched kc4_pool.jsonl; AMBER if the
        # latest summary is older than two weeks (the weekly loop is not
        # running); SKIPPED without a summary.
        from adaptive_apex.research.cost_sensitivity import one_line
        from .capability import capability_receipt
        # I07 (2026-10-03): the summary is read from THIS run's health root.
        # It was read from the live one whatever root the run held, so a
        # planted run over the real repo graded the live summary - and that
        # summary's RED is what the ValueError had been hiding.
        latest = os.path.join(health_root, "cost_sensitivity_latest.json")
        if not os.path.exists(latest):
            v9_lines["cost_sensitivity"] = ("no summary yet — the weekly loop has not "
                                            "run on line-12 code")
            return [capability_receipt(
                run_on=run_on, question_id="item10.cost_sensitivity",
                outcome="SKIPPED", detail=v9_lines["cost_sensitivity"],
                inputs_note=latest)]
        with open(latest, encoding="utf-8") as fh:
            summ = json.load(fh)
        line = one_line(summ)
        v9_lines["cost_sensitivity"] = line
        import datetime as _dt
        try:
            age = (_dt.date.fromisoformat(run_on)
                   - _dt.date.fromisoformat(str(summ.get("run_on"))[:10])).days
        except ValueError:
            age = None
        outcome = ("RED" if not (summ.get("kc4_pool") or {}).get("untouched")
                   else "AMBER" if (age is None or age > 14) else "GREEN")
        # I07 / build-order ruling R-4 (2026-10-03): a section that can go
        # RED reports under CORRECT, which may. Routed through the CAPABILITY
        # receipt, its one RED-grade night raised ValueError and was reported
        # as "could not run" instead.
        return [CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=50,
            component_label="Harness itself",
            question_id="item10.cost_sensitivity", outcome=outcome, seed=None,
            inputs_note=f"{latest}; age {age} day(s)", detail=line)]
    guarded("cost sensitivity, the weekly counterfactual (item 10)",
            _cost_sensitivity)

    def _size_by_evidence():
        # Build order line 13 (item 11, 2026-09-19): every priced
        # strategy's budget block on the hourly T2 status carries its
        # evidence-sizing record (informative count, t^2, shrink, the
        # 2x-Kelly bound). SKIPPED without the file or before any row
        # carries `evidence` (the tester loop has not run line-13 code);
        # RED if a SIZED record breaks the 2x-Kelly bound or lacks its
        # bound statement; AMBER if the status is older than two days
        # (the tester loop is not running); else GREEN.
        from adaptive_apex.testing.evidence_sizing import (
            RULED_BASIS, SIZED as _EV_SIZED, TWO_KELLY_MULTIPLE as _EV_2X,
            one_line as _ev_line)
        from .capability import capability_receipt
        path = os.path.join(root, "data", "tester", "t2_status.json")
        if not os.path.exists(path):
            v9_lines["size_by_evidence"] = "no T2 status yet"
            return [capability_receipt(
                run_on=run_on, question_id="item11.size_by_evidence",
                outcome="SKIPPED", detail=v9_lines["size_by_evidence"],
                inputs_note=path)]
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
        recs = []
        for sid, row in (st.get("status") or {}).items():
            b = row.get("budget") if isinstance(row, dict) else None
            if isinstance(b, dict) and isinstance(b.get("evidence"), dict):
                recs.append((sid, b["evidence"], str(b.get("bound", ""))))
        if not recs:
            v9_lines["size_by_evidence"] = ("no status row carries evidence yet — "
                                            "the tester loop has not run line-13 code")
            return [capability_receipt(
                run_on=run_on, question_id="item11.size_by_evidence",
                outcome="SKIPPED", detail=v9_lines["size_by_evidence"],
                inputs_note=path)]
        broken = [sid for sid, e, b in recs
                  if e.get("status") == _EV_SIZED
                  and (float(e.get("sized_fraction", 0.0))
                       > _EV_2X * float(e.get("full_kelly", 0.0)) + 1e-12
                       or "2x-Kelly bound" not in b)]
        import datetime as _dt
        try:
            age = (_dt.date.fromisoformat(run_on)
                   - _dt.date.fromisoformat(str(st.get("as_of"))[:10])).days
        except ValueError:
            age = None
        line = _ev_line([e for _, e, _ in recs])
        if broken:
            line += "; BOUND BROKEN on " + ", ".join(sorted(broken))
        line += "; " + RULED_BASIS          # F122 / CL-466, ledger addendum 1008
        v9_lines["size_by_evidence"] = line
        outcome = ("RED" if broken else "AMBER" if (age is None or age > 2)
                   else "GREEN")
        # I59 P2 (F201, 2026-11-19): R-4 finished here too, as item 3 above.
        return [CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=50,
            component_label="Harness itself",
            question_id="item11.size_by_evidence", outcome=outcome, seed=None,
            inputs_note=f"{path}; as_of age {age} day(s); {len(recs)} row(s)",
            detail=line)]
    guarded("size by evidence, the T2 budget evidence (item 11)",
            _size_by_evidence)

    def _rule_programme():
        # CL-577: which cells hold how many designed rules, and what a building session can pick up. A line and no
        # receipt: the table is a work list, and grading it would make a coverage target into a bar.
        from adaptive_apex.research import rule_programme as _rp
        if not os.path.exists(os.path.join(str(root), _rp.REGISTER)):
            v9_lines["rule_programme"] = "no register at this root"
            return []
        # CL-622: count only what the hunt runs on the run day (a dated pause, a missing owner), read from their
        # owners through `hunt_holds`; the run day stands in for the data day, at most one bar early.
        prog = _rp.load(str(root))
        holds = _rp.hunt_holds(prog, run_on, root=str(root))
        v9_lines["rule_programme"] = _rp.summary_line(prog, holds, run_on)
        return []
    guarded("rule programme, designed rules per cell (CL-577)", _rule_programme)

    def _cost_drift():
        # 2026-09-22 (addendum 327): every measured venue cost (Kraken
        # TradeVolume and Ticker samples, IBKR what-if previews and quote
        # samples) resolved against the registry AS OF its day. SKIPPED
        # with nothing measured; AMBER on any DRIFT or ABSENT (the row
        # names the registry act); GREEN when every measured figure
        # matches. Nothing here changes the registry.
        from adaptive_apex.execution.venue_fee_measure import (
            ACTED_STATUSES, drift_vs_registry, latest_measurements, one_line as _drift_line)
        from .capability import capability_receipt
        # CL-456 (ruled in addendum 988): how far each declared Kraken walk
        # figure has moved from the kappa store since its run day, as of
        # tonight. RECORDS ONLY: it moves no outcome below, and an unreadable
        # store is named in the clause, never read as "no drift".
        try:
            from adaptive_apex.execution import kappa_estimate as _ke
            _kr = _ke.read_store(os.path.join(
                health_root, os.path.basename(_ke.KAPPA_STORE)))
            walk_drift = _ke.walk_drift_line(_ke.walk_charge_drift(
                _kr, as_of=str(run_on), worlds=_ke.registered_break_worlds()))
        except Exception as e:                              # noqa: BLE001
            walk_drift = f"KAPPA DRIFT (CL-456): UNREAD ({e!r})"[:300]
        rows = latest_measurements(health_root)
        if not rows:
            v9_lines["cost_drift"] = _drift_line([], walk_drift=walk_drift)
            return [capability_receipt(
                run_on=run_on, question_id="cost.drift", outcome="SKIPPED",
                detail=v9_lines["cost_drift"], inputs_note=health_root)]
        verdicts = drift_vs_registry(rows, on=run_on)
        line = _drift_line(verdicts, walk_drift=walk_drift)
        v9_lines["cost_drift"] = line
        # F85 / CL-741: AMBER on STATISTIC_DEPENDENT as on DRIFT and ABSENT
        bad = [v for v in verdicts if v["status"] in ACTED_STATUSES]
        return [capability_receipt(
            run_on=run_on, question_id="cost.drift",
            outcome="AMBER" if bad else "GREEN", detail=line,
            inputs_note=f"{len(rows)} measured row(s); {len(bad)} needing a registry act")]
    guarded("cost drift, measured venue fees vs the registry (addendum 327)",
            _cost_drift)

    def _cost_fidelity():
        # CL-258 (2026-10-15, R-CL258-1 provisional): T2 (c)'s fidelity
        # readings, read by `containment.fidelity_digest`. SKIPPED with no
        # status or no reading on any row; AMBER only when a VENUE reading
        # proves the registry wrong (a registry act is owed); otherwise
        # GREEN, with every decisive PAPER reading named in the line as
        # model vs model (G10) — no operator act answers it, so it never
        # ambers. Rows without a reading are counted, never read as fine.
        from adaptive_apex.testing.containment import fidelity_digest, fidelity_outcome
        from .capability import capability_receipt
        path = os.path.join(root, "data", "tester", "t2_status.json")
        if not os.path.exists(path):
            v9_lines["cost_fidelity"] = "no T2 status yet"
            return [capability_receipt(
                run_on=run_on, question_id="cost.fidelity", outcome="SKIPPED",
                detail=v9_lines["cost_fidelity"], inputs_note=path)]
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
        dig = fidelity_digest(st.get("status") or {})
        v9_lines["cost_fidelity"] = dig["line"]
        outcome = fidelity_outcome(dig)
        return [capability_receipt(
            run_on=run_on, question_id="cost.fidelity", outcome=outcome,
            detail=dig["line"],
            inputs_note=(f"{path}; as_of {st.get('as_of')}; {len(dig['rows'])} reading(s), "
                         f"{len(dig['decisive']['venue'])} decisive on venue fills"))]
    guarded("cost fidelity, T2 (c)'s two-sided reading (CL-258)",
            _cost_fidelity)

    def _loop_stages():
        # Build order line 10 (item 14 S3-S5, 2026-09-18): each standing
        # loop graded on FILLING its ledgers, SELF-learning and CROSS-
        # learning under the DOUBLE_LOOP lens, eligibility asked first;
        # stores DERIVED from each loop's import closure, never listed.
        # Runs BEFORE the work-order machine so a persistent AMBER or
        # SKIPPED here files through the mechanical inlet (part 1b).
        from .loop_stages import (REPORT_BASENAME as _LS_REPORT,
                                  SNAPSHOT_BASENAME as _LS_SNAP, grade as grade_stages)
        # The snapshot and report live under the HEALTH root (the ledger's
        # root), never the repo root: found on the first live run
        # (2026-09-18) — the suite's planted-date assurance runs against
        # the real repo had written 42 snapshots into the live store.
        rs, meta = grade_stages(
            root, run_on,
            snapshot_path=os.path.join(health_root, _LS_SNAP),
            report_path=os.path.join(health_root, _LS_REPORT))
        v9_lines["loop_stages"] = meta["line"]
        return rs
    guarded("loop learning stages 3-5, filling / self / cross (item 14)",
            _loop_stages)

    def _protocol_lens():
        # I38b (2026-10-04): the external-protocol lens's words. The lens
        # itself runs in the nightly (step 6n) and writes its record under
        # the health root; this READS that record and grades nothing — a
        # report block, no receipt, so a copy of the estate without the
        # record says "not graded" rather than re-grading on its own.
        from .protocol_lens import REPORT as _PL_REPORT, report_lines
        v9_lines["protocol_lens"] = report_lines(
            root, path=os.path.join(health_root, os.path.basename(_PL_REPORT)),
            run_on=run_on)
        return []
    guarded("protocol lens, the external reference's words (I38b)", _protocol_lens)

    def _design_absence_lines():
        # I38c / I38d / I38e (2026-10-04): the stage drills, the unverified
        # set and the structure record — each READ from the record its
        # nightly step wrote under the health root; nothing re-graded here.
        from .stage_plants import REPORT as _SP_REPORT, report_lines as _sp_lines
        from .unverified_figures import REPORT as _UF_REPORT, report_line as _uf_line
        v9_lines["stage_plants"] = _sp_lines(
            root, path=os.path.join(health_root, os.path.basename(_SP_REPORT)), run_on=run_on)
        v9_lines["unverified_figures"] = _uf_line(
            root, path=os.path.join(health_root, os.path.basename(_UF_REPORT)), run_on=run_on)
        return []
    guarded("stage plants and unverified figures, the records' words (I38c/d)",
            _design_absence_lines)

    def _component_implementation():
        # F17, RATIFIED 2026-10-01 (Hussain, in session: "the useful half
        # where the code for a component is missing is good. signing that").
        # The ABSENCE is the point: all fifty components carry a graded
        # receipt every night, so a component implemented by NOTHING still
        # reads as graded. This is the only line that can say otherwise.
        # Derived every run from monitors.WIRINGS and each module's own path
        # literals and text — never a hand list (H35a's rule). It FILES
        # NOTHING: whether an unimplemented component is a work order is the
        # operator's call, and eighteen of them against a WIP cap of eight
        # would bury the ones that matter (the spec_requirements precedent).
        # A root with no `adaptive_apex/` is NOT a limitation of the run: the
        # derivation's own silent-pass guard raises there, correctly, because a
        # coverage of zero must never be reported as a measurement. Caught
        # here and turned into the honest "not derived" line instead — found
        # 2026-10-01 when the first wiring let that raise reach `guarded` and
        # it surfaced as a degraded-mode limitation in every test that runs
        # assurance against a temporary tree (and cost the suite five minutes
        # of AST parsing it could not use).
        from .component_implementation import (census_modules, report_line,
                                               project as ci_project)
        if not census_modules(root):
            v9_lines["component_implementation"] = report_line(None)
            return []
        v9_lines["component_implementation"] = report_line(ci_project(root))
        # I56 (2026-10-05, CL-104): F17's candidates VETTED by reach, printed
        # beside it — the line a reader can act on; F17's stays as the record
        from .component_vetting import report_line as _vet_line, vet as _vet
        v9_lines["component_vetting"] = _vet_line(_vet(root))
        return []
    guarded("component implementation, the components no module implements (F17)",
            _component_implementation)

    def _data_need():
        # HC-DQ-6 (register D06, addendum 428): data HELD against data
        # REQUIRED, one row per (instrument, interval). The estate had four
        # readings of the HAVE side and no declaration of the NEED side, so
        # nothing could be diffed. GROUNDED rather than CAPABILITY because
        # a series short of the floor its own consumer enforces is a RED
        # condition and the H34 cap refuses RED under CAPABILITY.
        # Runs BEFORE the work-order machine so a persistent shortfall
        # files through the mechanical inlet (part 1b).
        from .data_need import (REPORT_BASENAME as _DN_REPORT,
                                grade as grade_need)
        rs, meta = grade_need(
            root, run_on,
            report_path=os.path.join(health_root, _DN_REPORT))
        v9_lines["data_need"] = meta["line"]
        # ON THE READ-BACK PATH ONLY, and the boundary is the whole point.
        #
        # `night` is read back from the ledger BEFORE the guarded sections
        # run (line ~208), so a guarded section's receipts reach
        # `mechanical_findings` only on the FOLLOWING run. Every other
        # guarded section tolerates that because none of them files at once.
        # HC-DQ-6's shortfall is RED on the live cache and is the first that
        # does, which is how the lag became visible: it surfaced as a NEW
        # finding on a same-day re-run and correctly broke
        # `test_same_day_rerun_appends_no_duplicate_findings`.
        #
        # So on the read-back path the receipts are handed to the inlet
        # directly. **When a caller SUPPLIES `night_receipts` they own the
        # night's grading and this section must not gate-crash it** — two
        # tests in `tests/test_health_receipt_findings.py` plant a controlled
        # three-receipt world and assert the conditions arising from it, and
        # injecting a live finding there made an isolated check depend on
        # undeclared cache state. That is the flake class this estate keeps
        # paying for, so the boundary is drawn rather than the checks edited.
        #
        # STATED LIMITATION, not hidden: the nightly
        # (`scripts/run_health_checker.py`) DOES pass `night_receipts`, so on
        # that path this RED files on the next run that reads it back, one
        # day late. Closing that means producing these receipts in the
        # runner's own list, which is a follow-on row — doing it here as well
        # would append them to the ledger twice.
        #
        # They are never added to `night` itself: `night` also feeds the
        # words-and-percentages body and the graded count, where a second
        # copy would double-count.
        if night_receipts is None:
            graded_this_run.extend(rs)
        return rs
    graded_this_run: List[CheckReceipt] = []
    guarded("data HAVE vs NEED, per (instrument, interval) (HC-DQ-6)",
            _data_need)
    guarded("layer map (provisional, H65)", _layer_map)
    def _mechanical_findings():
        # R-HC-VIS fix 2 (2026-09-17) — THE GAP, NAMED: receipts from the
        # seven mechanical checkers had no path to a finding; only
        # CAPABILITY did. This section turns tonight's RED/ERROR (at once)
        # and persistent AMBER (>= AMBER_PERSISTENCE_DAYS distinct run
        # days, from the ledger's own history) into findings keyed on the
        # DEFECT, so the inlet below cuts one order per condition and a
        # same-day re-run adds nothing. Withheld AMBERs are counted and
        # printed — a decision, not a silence.
        from .receipt_findings import mechanical_findings
        history = (_ledger_rows if _ledger_rows is not None
                   else HarnessLedger(root=health_root).receipts())
        history = [r for r in history if r.run_on != run_on]
        # I26 HC-AUTHORITY (2026-10-03): what ACTS is the effective word.
        # The nightly hands the pass in (its ladder is in memory, updated
        # tonight); a standalone run computes it from the persisted ladder.
        from .authority import AuthorityLadder
        from .authority_gate import effective_outcomes, write_state
        eff = effective
        if eff is None:
            eff = effective_outcomes(list(night) + graded_this_run, history,
                                     AuthorityLadder(root=health_root), run_on)
            write_state(run_on, eff, health_root=health_root)
        found, tally = mechanical_findings(
            list(night) + graded_this_run, history, effective=eff)
        section_state.setdefault("findings", []).extend(found)
        v9_lines["mechanical_findings"] = tally
        v9_lines["authority_gate"] = {
            "effective_red": sorted(q for q, v in eff.items() if v["effective"] == "RED"),
            "downgraded": sorted(q for q, v in eff.items()
                                 if v["raw"] == "RED" and v["effective"] != "RED"),
            "escalated": sorted(q for q, v in eff.items() if v["escalated"])}
        return []

    guarded("temporal + honesty surfaces (H60/H61/H63)",
            _temporal_and_honesty)
    guarded("mechanical findings (RED at once, AMBER on persistence)",
            _mechanical_findings)
    guarded("work-order machine (live inlet, H27/H30)",
            _work_order_machine)

    def _closure_chain():
        # Build order line 15 (item 4, 2026-09-19): the H38a chain over
        # every OPEN order, run AFTER the inlet so tonight's new orders
        # are DETECTED tonight. Measured states are taken here (three
        # GREEN run days after the apply; the H33 chart); judged states
        # come from closure_acts.jsonl and are VERIFIED (route, commit,
        # the five verification lines, the pinning test); a close goes
        # through the H59 certificate route with tonight's fresh run as
        # the seedless re-probe and writes the work-order stream, the
        # runbook vindication ledger and the H38b shadow ledger.
        from .closure_chain import (advance_all, git_commit_exists,
                                    test_node_exists)
        history = (_ledger_rows if _ledger_rows is not None
                   else HarnessLedger(root=health_root).receipts())
        rows = [r for r in history if r.run_on != run_on] + list(night)
        rs, summ = advance_all(run_on, health_root=health_root, ledger_rows=rows,
                               git_exists=git_commit_exists(root),
                               test_exists=test_node_exists(root))
        v9_lines["closure_chain"] = summ["line"]
        return rs
    guarded("closure chain (H38a/H39/H59 over the live orders, item 4)",
            _closure_chain)

    # ATTESTED (H34): every check leaves a receipt in the ONE harness
    # ledger — report files are projections, the ledger is the record.
    # Only THIS run's own receipts are appended: the night's mechanical
    # receipts are the nightly runner's to append (or are already there).
    ledger = HarnessLedger(root=health_root)
    for r in receipts:
        ledger.append(r)

    body = words_and_percentages(night + receipts)
    # F201 / CL-114 (2026-11-19): the freeze board on the report. The nightly
    # passes the board it just wrote; a standalone run reads the one on disk.
    # An unreadable board is a line on the page, never silence.
    from .freeze_board import read_board as _read_board, report_block as _freeze_block
    try:
        freeze = _freeze_block(freeze_board if freeze_board is not None
                               else _read_board(health_root), run_on, health_root)
    except Exception as exc:                # the report must still be written
        freeze = {"line": f"FREEZE BOARD: could not be read ({type(exc).__name__}: {exc})",
                  "lines": [], "frozen": [], "refusals_on_no_freeze": 0}
        freeze["lines"] = [freeze["line"]]
    # I59 P3 (F201, 2026-11-19): a ZERO-TOLERANCE breach is named on the
    # report by its RAW word, so the alerts can page it the night it happens
    # whatever the authority ladder does with the freeze. Telling the owner
    # and freezing a loop are two decisions; this is only the first.
    zero = sorted({r.question_id for r in list(night) + receipts
                   if r.outcome == "RED" and is_zero_tolerance(r.question_id)})
    report: Dict[str, object] = {
        "run_on": run_on,
        **body,
        "freeze": freeze,
        "zero_tolerance_red": zero,
        "assurance_limitations": limitations or ["none"],
        "receipts": len(receipts),
        "receipts_graded": len(night) + len(receipts),
        "mechanical_receipts": len(night),
        "words_basis": words_basis,
        "v9_surfaces": v9_lines,
    }
    if with_acceptance:
        acc = run_acceptance(acceptance_runner)
        report["acceptance_matrix"] = {
            str(c.case_id): {"name": c.name, "result": acc[c.case_id],
                             "s56_mapping": c.s56_mapping}
            for c in ACCEPTANCE_MATRIX}

    os.makedirs(health_root, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(os.path.join(health_root, REPORT_BASENAME), json.dumps(report, sort_keys=True, indent=1), encoding="utf-8")
    lines = [f"AMOS FULL ASSURANCE — {run_on}", ""]
    for c, w in body["checker_words"].items():
        lines.append(f"  {c:<14} {w}")
    lines.append("")
    lines.extend(freeze["lines"])           # F201 / CL-114: on top, every night
    if zero:
        lines.append("ZERO-TOLERANCE BREACH (raw RED, paged at P0): " + ", ".join(zero))
    lines.append("")
    if night:
        lines.append(f"GRADED FROM: {words_basis} + {len(receipts)} "
                     "assurance receipt(s) from this run")
    else:
        lines.append(f"GRADED FROM: {len(receipts)} assurance receipt(s) "
                     f"from this run only — {words_basis}; a checker "
                     "reading 'not graded' here means NOTHING RAN for it, "
                     "not that nothing was wrong")
    lines.append("")
    lines.append("per-domain green shares (REPORTING ONLY — verdicts are "
                 "the words above):")
    for d, p in body["domain_percentages_reporting_only"].items():
        lines.append(f"  {d:<32} {p}%")
    lines.append("")
    lines.append(str(body["no_overall_number"]))
    if "h35a_scope" in v9_lines:
        lines.append("")
        lines.append(f"H35a: {v9_lines['h35a_scope']}; designed-absent "
                     f"{len(v9_lines.get('designed_absent', []))}; "
                     f"unclaimed packages "
                     f"{len(v9_lines.get('packages_unclaimed', []))}")
    if "vault_line" in v9_lines:
        lines.append(f"VAULT (H35a v10b): {v9_lines['vault_line']}")
    if "spec_requirements" in v9_lines:
        lines.append(f"SPEC REQUIREMENTS (item 7): {v9_lines['spec_requirements']}")
        if v9_lines.get("spec_requirements_absent"):
            lines.append("  ABSENT: " + ", ".join(v9_lines["spec_requirements_absent"]))
    if "cell_predictions" in v9_lines:
        lines.append(f"CELL PREDICTIONS (item 5): {v9_lines['cell_predictions']}")
    if "shadow_proposals" in v9_lines:
        lines.append(f"ADAPTIVE PROPOSALS (item 3): {v9_lines['shadow_proposals']}")
    if "cost_sensitivity" in v9_lines:
        lines.append(f"COST SENSITIVITY (item 10): {v9_lines['cost_sensitivity']}")
    if "size_by_evidence" in v9_lines:
        lines.append(f"SIZE BY EVIDENCE (item 11): {v9_lines['size_by_evidence']}")
    if "rule_programme" in v9_lines:
        lines.append(f"RULE COVERAGE (CL-577): {v9_lines['rule_programme']}")
    if "closure_chain" in v9_lines:
        lines.append(f"CLOSURE CHAIN (item 4): {v9_lines['closure_chain']}")
    if "cost_drift" in v9_lines:
        lines.append(f"COST DRIFT (measured vs registry): {v9_lines['cost_drift']}")
    if "cost_fidelity" in v9_lines:
        lines.append(f"COST FIDELITY (T2 (c) record): {v9_lines['cost_fidelity']}")
    # F120 / CL-434 (C), addendum 954: the nightly's own scheduled task, read
    # from the night's receipt (one reading, never a second one here); its
    # absence says the question was not asked in this run, never "fine".
    _nt = [r for r in night if r.question_id == "HC.nightly.task_result"]
    lines.append("NIGHTLY TASK (CL-434): " + (f"{_nt[-1].outcome} — {_nt[-1].detail}" if _nt
                                               else "not asked in this run"))
    if "loop_stages" in v9_lines:
        lines.append(f"LOOP LEARNING STAGES (item 14 S3-S5): {v9_lines['loop_stages']}")
    if "protocol_lens" in v9_lines:
        lines.extend(v9_lines["protocol_lens"])
    if "stage_plants" in v9_lines:
        lines.extend(v9_lines["stage_plants"])
    if "unverified_figures" in v9_lines:
        lines.append(v9_lines["unverified_figures"])
    if "component_implementation" in v9_lines:
        lines.append(v9_lines["component_implementation"])
    if "component_vetting" in v9_lines:
        lines.append(v9_lines["component_vetting"])
    if "data_need" in v9_lines:
        lines.append(v9_lines["data_need"])
    if "layer_map_status" in v9_lines:
        lines.append(f"LAYER MAP: {v9_lines['layer_map_status']}")
    if "order_freshness" in v9_lines:
        of = v9_lines["order_freshness"]
        lines.append(f"ORDER FRESHNESS (H28 at HEAD {of.get('head')}): {of.get('states')}; "
                     f"re-opened {len(of.get('reopened', []))}, newly blocked "
                     f"{len(of.get('newly_blocked', []))}; WIP cap over the open set "
                     f"{(v9_lines.get('work_orders') or {}).get('open_set', '?')}")
    if "authority_gate" in v9_lines:
        ag = v9_lines["authority_gate"]
        lines.append(f"AUTHORITY GATE (H12/H31, freeze_policy.amber): effective RED "
                     f"{len(ag['effective_red'])}; RED downgraded to AMBER "
                     f"{len(ag['downgraded'])}; AMBER escalated on three run days "
                     f"{len(ag['escalated'])}"
                     + (f" ({', '.join(ag['escalated'][:5])})" if ag["escalated"] else "")
                     + " — the ledger keeps the raw word; only what ACTS changes")
    if "discovery_ratio" in v9_lines:
        dr = v9_lines["discovery_ratio"]
        lines.append(f"DISCOVERY RATIO (H63, reporting only): self-detected "
                     f"{dr.get('self_detected')} vs externally discovered "
                     f"{dr.get('externally_discovered')} conditions; share "
                     f"{dr.get('self_detected_share_reporting_only')} — "
                     f"a human found the external ones first")
    # HC-CAP: ONCE per run, measured or explicitly unmeasured — never the
    # per-finding disclaimer that rode on all 700 CAPABILITY findings.
    try:
        from .capability import capability_vindication
        lines.append(capability_vindication(root=health_root))
    except Exception as exc:                                   # pragma: no cover
        lines.append(f"CAPABILITY lens vindication: NOT READ — {exc}")
    if "mechanical_findings" in v9_lines:
        t = v9_lines["mechanical_findings"]
        lines.append(f"MECHANICAL FINDINGS: {t.get('conditions', 0)} "
                     f"condition(s) tonight — RED/ERROR filed "
                     f"{t.get('red_filed', 0)}, AMBER filed on persistence "
                     f"{t.get('amber_filed', 0)}, AMBER withheld (fewer "
                     f"than {AMBER_PERSISTENCE_DAYS} run days) "
                     f"{t.get('amber_withheld', 0)}, SKIPPED filed on "
                     f"persistence {t.get('skipped_filed', 0)} (withheld "
                     f"{t.get('skipped_withheld', 0)}), SILENT lenses filed "
                     f"{t.get('silent_filed', 0)}")
    if "findings_persisted_new" in v9_lines:
        lines.append(f"WORK ORDERS: {v9_lines['findings_persisted_new']} "
                     f"new finding(s) persisted of "
                     f"{v9_lines.get('findings_seen_total', 0)} seen; "
                     f"queue: {v9_lines.get('work_orders')}")
    if "persistence_rungs" in v9_lines:
        from .work_orders import STANDING_RUN_DAYS
        r = v9_lines["persistence_rungs"]
        lines.append(
            f"PERSISTENCE (HC-39b): STANDING {r.get('STANDING', 0)} "
            f"(seen on >= {STANDING_RUN_DAYS} run days), TRANSIENT "
            f"{r.get('TRANSIENT', 0)}, UNCOUNTED {r.get('UNCOUNTED', 0)}. "
            "The queue is ordered by this within each severity band. "
            "Boiling is NOT a persistence threshold — a finding on the "
            "current milestone's path boils on the next check (HC-39e).")
    for lim in limitations:
        lines.append(f"LIMITATION: {lim}")
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(os.path.join(health_root, REPORT_PAGE_BASENAME), "\n".join(lines) + "\n", encoding="utf-8")
    return report


def work_order_inlet(found, run_on: str, *, health_root: str, root: str = ".",
                     night: Sequence[CheckReceipt] = (),
                     effective: Optional[Dict[str, dict]] = None) -> Dict[str, object]:
    """THE WORK-ORDER INLET — tonight's findings into the finding store and
    the work-order stream; returns the report lines it owns.

    Extracted from `run_full_assurance`'s `_work_order_machine` on
    2026-10-19 (F86 / CL-296) so a planted estate can drive it directly; the
    body is the inlet as it stood, plus the re-raise of a CLOSED condition
    that returns (`order_retirement.reraise_candidates`) and the filing
    night on every cut order's id (CL-294). ``night`` is tonight's in-memory
    receipts (the nightly's, not yet on the ledger); ``effective`` the
    authority gate's pass, when the caller has one.
    """
    from .ledger import HarnessLedger
    from .closure_chain import latest_orders
    # 2026-09-10 (addendum 247) — THE GAP, NAMED: every live finding
    # was produced and dropped; findings.jsonl, work_orders.jsonl
    # and the shadow ledger existed only in planted worlds, so the
    # find -> order -> close -> graduate chain the estate ratified
    # (H38b, A3 mapping, addendum 246) had no live inlet. This
    # section is the inlet: persist NEW findings (deduped by
    # finding_id — same-day re-runs append nothing twice), cut work
    # orders via the H30 grouper, persist the queue. Shadow scoring
    # stays CLOSE-gated by design: counterfactual correctness exists
    # only when a fix lands, so day-one shadow rows would be
    # fabricated evidence (H47).
    from .finding import FindingStore
    from .graphs import LineageRecorder, MeasuredDependencyGraph
    from .work_orders import WorkOrderQueue, group_by_origin
    v9_lines: Dict[str, object] = {}
    found = list(found)
    # HC-39a: count the recurrence the stable id now makes countable.
    # WITHOUT THIS the fix trades one bug for its mirror image — with
    # the date gone, a recurring defect is filed once and then silently
    # skipped by the `known` test below, with no record it came back.
    from .finding_persistence import dated_ids, with_persistence
    from .ledger import HarnessLedger
    try:
        found = with_persistence(
            found, HarnessLedger(root=health_root).receipts())
    except Exception as exc:                               # pragma: no cover
        v9_lines["persistence_uncounted"] = str(exc)
    still_dated = dated_ids(found)
    if still_dated:
        # Reported, never silently accepted: a dated id is a sixth
        # construction site and it re-files nightly until it is fixed.
        v9_lines["findings_with_dated_ids"] = still_dated[:10]
    store = FindingStore(root=health_root)
    known = {f.finding_id for f in store.findings()}
    fresh = [f for f in found if f.finding_id not in known]
    for f in fresh:
        store.append(f)
    v9_lines["findings_persisted_new"] = len(fresh)
    v9_lines["findings_seen_total"] = len(found)
    if not fresh:
        # I24: no new order tonight, but the standing open set is still
        # judged for freshness and the cap below — this returned here.
        v9_lines["work_orders_new"] = "none new this run"
    graph = MeasuredDependencyGraph(
        LineageRecorder(root=health_root).events())
    # component_tasks {} is the honest start: the canonical
    # component->task mapping is unmeasured for these lens findings,
    # so each finding stands as its own order at blast radius 0 —
    # severity underestimates rather than fabricates (H16 posture).
    #
    # I24 HC-WORK-ORDERS (2026-10-03). head_commit was the literal
    # "full-assurance": the 90 orders with a REAL locator compared a
    # sha to it and were blocked for ever; the 1,256 without one read
    # fresh. HEAD is the repo's now; a locator is fresh when the files
    # it names are unchanged since its commit. The queue is built over
    # the OPEN set (standing + tonight's), so the WIP cap holds against
    # the hundred standing open, not tonight's handful; only new or
    # changed rows are persisted.
    from .closure_chain import latest_findings, latest_orders
    from .order_freshness import freshness_of, head_commit, locator_files
    from .work_orders import WorkOrder as _WO
    head = head_commit(root)
    # F86 / CL-296 (2026-10-19): a KNOWN finding whose condition has no live
    # order and whose newest order is CLOSED is re-raised by the mechanical
    # inlet's own persistence over POST-CLOSE receipts (a CAPABILITY finding
    # on reappearance) — `order_retirement.reraise_candidates`. Before this,
    # orders were cut from `fresh` only, so every close was permanent.
    from .closure_chain import load_chain
    from .order_retirement import reraise_candidates
    try:
        _receipts = HarnessLedger(root=health_root).receipts()
    except Exception:                                      # pragma: no cover
        _receipts = []
    _history = [r for r in _receipts if r.run_on != run_on]
    _tonight = list(night) + [r for r in _receipts if r.run_on == run_on]
    reraised = reraise_candidates(found, known, latest_orders(health_root), _history, _tonight,
                                  run_on, effective=effective, chain=load_chain(health_root))
    reraised_prev = {f.finding_id: (prev, why) for f, prev, why in reraised}
    v9_lines["work_orders_reraised"] = [{"finding_id": fid, "from": prev, "why": why}
                                   for fid, (prev, why) in sorted(reraised_prev.items())]
    to_cut = fresh + [f for f, _p, _w in reraised]
    orders = group_by_origin(to_cut, graph, component_tasks={},
                             head_commit=head or "full-assurance", filed_on=run_on)
    for o in orders:
        prev = [reraised_prev[f][0] for f in o.finding_ids if f in reraised_prev]
        if prev:
            o.reraised_from = prev[0]
    new_ids = {o.order_id for o in orders}
    standing_rows = {oid: row for oid, row in latest_orders(health_root).items()
                     if row.get("status") in ("OPEN", "BLOCKED_STALE_LOCATOR")
                     and oid not in new_ids}
    _fields = {f for f in _WO.__dataclass_fields__}
    standing = [_WO(**{k: v for k, v in row.items() if k in _fields})
                for row in standing_rows.values()]
    before = {o.order_id: o.status for o in standing}
    fmap = latest_findings(health_root)
    fresh_states: Dict[str, str] = {}

    def _freshness(o):
        state, _why = freshness_of(o.locator_commit,
                                   locator_files(o.finding_ids, fmap), head, root)
        fresh_states[state] = fresh_states.get(state, 0) + 1
        return state

    # F55 / CL-158: the queue admits one LIVE order per condition; a
    # standing order absorbs one filed tonight. The supersessions are
    # status changes, so `changed` below persists them on the record.
    queue = WorkOrderQueue(orders + standing, head_commit=head or "full-assurance",
                           freshness=_freshness, filed_tonight=new_ids)
    changed = [o for o in queue.orders
               if o.order_id in new_ids or before.get(o.order_id) != o.status]
    queue.persist(root=health_root, only=changed)
    v9_lines["order_freshness"] = {"head": head, "states": fresh_states,
                                   "reopened": sorted(o.order_id for o in standing
                                                      if before[o.order_id] == "BLOCKED_STALE_LOCATOR"
                                                      and o.status == "OPEN"),
                                   "newly_blocked": sorted(o.order_id for o in standing
                                                           if before[o.order_id] == "OPEN"
                                                           and o.status == "BLOCKED_STALE_LOCATOR")}
    # HC-39b: the climb, as a count per rung. VISIBILITY only — the
    # rungs order the queue and name a state; nothing here grants or
    # withholds authority, and the checker stays orchestrate-only
    # (H38a/H38b).
    from .work_orders import PERSISTENCE_STATES
    rungs = {s: 0 for s in PERSISTENCE_STATES}
    for o in orders:
        rungs[o.persistence_state] += 1
    v9_lines["work_orders"] = {
        "cut": len(orders),
        "open_set": len(orders) + len(standing),
        "open_in_wip": len(queue.open_slots()),
        "waiting_visible": len(queue.waiting()),
        "blocked_stale": len(queue.blocked()),
        "rows_persisted": len(changed),
        # F55 / CL-158: duplicates of a live condition superseded at
        # admission tonight — 0 is the steady state; a positive count is
        # a regrowth caught, named rather than silently absorbed.
        "superseded_tonight": len(queue.superseded),
        # F86 / CL-296: conditions re-raised after a close, by the inlet's own rule
        "reraised": len(reraised)}
    v9_lines["persistence_rungs"] = rungs
    return v9_lines
