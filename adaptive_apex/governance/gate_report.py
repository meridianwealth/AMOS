"""Where a gate's report goes — never over a committed record.
CL-204 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/mc_loop_stage_noop.py`
wrote its report to `artifacts/mc_loop_stage_noop.json` on EVERY run — the
file addendum 618 cites as the evidence for L13's no-op claim. On 2026-10-09
one plain run against a tree carrying F06's hub change rewrote it with a RED
verdict about F06's change, not L13's extraction (31 insertions, 60
deletions), and on the same evening the file was again modified in the
working tree. `artifacts/` is append-only by CLAUDE.md's standing rule, and
a harness that replaces the record it is cited by is CL-85's mechanism —
the measurement contaminating the store that records it. Measured the same
day: 109 of 206 gates under `scripts/` name `artifacts/` and carry no write
flag at all, and the nightly append-only monitor watches five ledgers and no
file under `artifacts/` — the class is logged as its own fault; this module
is what a gate uses to stop being an instance of it.

**WHAT THIS DOES.** `write_report(report, name)` writes the run's report to
a SCRATCH path outside the repo and returns it — every run, overwriting only
its own previous scratch. `write_report(report, name, record=PATH)` writes a
RECORD: `PATH` must lie under `artifacts/` and must NOT exist; it is created
with exclusive-create (`open(..., "x")`), so an existing record — the one a
ledger addendum cites — can never be replaced, by a race or by a mistake.
A new record takes a new name (a date, a seed); the old one stays.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It is shared: any gate can
use it, and the record path is refused when it falls outside `artifacts/`.

Determinism: no clock; the scratch path is derived from the name alone.
"""

from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any, List, Optional, Union

REPO = pathlib.Path(__file__).resolve().parents[2]
ARTIFACTS = REPO / "artifacts"


class RecordExists(FileExistsError):
    """The record path is taken: a committed record is never replaced."""


def scratch_path(name: str) -> pathlib.Path:
    """The per-name scratch file a run writes when it records nothing."""
    return pathlib.Path(tempfile.gettempdir()) / "amos_gate_runs" / name


def write_report(report: Any, name: str,
                 record: Optional[Union[str, os.PathLike]] = None
                 ) -> pathlib.Path:
    """Write `report` as JSON. Without `record`, to `scratch_path(name)`;
    with it, to `record`, which must be a NEW file under `artifacts/`.
    Returns the path written."""
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if record is None:
        out = scratch_path(name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return out
    out = pathlib.Path(record)
    if not out.is_absolute():
        out = REPO / out
    try:
        out.resolve().relative_to(ARTIFACTS.resolve())
    except ValueError:
        raise ValueError(f"a record goes under artifacts/, not {record}") from None
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(text)
    except FileExistsError:
        raise RecordExists(f"{out} exists and is a record: a new run takes a "
                           "new name (CL-204)") from None
    return out


# ---------------------------------------------------------------------------
# F66 / CL-205 (2026-10-12): the writer half for the gates that already have a
# record. `write_report(record=)` needs a NEW name, which a gate whose first
# run already created its record at a fixed path cannot give without a CLI
# change; `write_record` keeps the gate's own path and bytes and makes the
# re-run harmless instead.
# ---------------------------------------------------------------------------

def _norm(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n")


def _under_artifacts(path: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(ARTIFACTS.resolve())
        return True
    except ValueError:
        return False


def write_record(text: str, path: Union[str, os.PathLike]) -> pathlib.Path:
    """Write a gate's report `text` to its record `path`, never over an
    existing record that says something else.

      * `path` outside the artifacts folder (a test's tmp path, `--out`
        elsewhere): written as before — this guards records, not scratch;
      * the record does not exist: created EXCLUSIVELY (the gate's first run);
      * it exists with the same text (line endings aside): nothing is written;
      * it exists with other text: the record is LEFT, this run goes to
        `scratch_path(<basename>)`, and stderr says how to keep it as a NEW
        record (`python -m adaptive_apex.governance.gate_report keep ...`).

    Returns the path that now holds this run's text."""
    import sys
    out = pathlib.Path(path)
    if not out.is_absolute():
        out = REPO / out
    if not _under_artifacts(out):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(text)
        return out
    except FileExistsError:
        pass
    if _norm(out.read_bytes()) == _norm(text.encode("utf-8")):
        return out
    scratch = scratch_path(out.name)
    scratch.parent.mkdir(parents=True, exist_ok=True)
    scratch.write_text(text, encoding="utf-8")
    rel = out.relative_to(REPO).as_posix() if out.is_relative_to(REPO) else str(out)
    print(f"[gate_report] {rel} is a record and this run differs from it: the record is "
          f"kept and this run is at {scratch}. To keep this run as a NEW record: "
          f"py -3.14 -m adaptive_apex.governance.gate_report keep {out.name} "
          f"artifacts/<new name> (CL-205)", file=sys.stderr)
    return scratch


def keep(name: str, record: Union[str, os.PathLike]) -> pathlib.Path:
    """Promote the scratch run `name` to a NEW record under the artifacts
    folder — exclusive create, so it can never land on an existing one."""
    src = scratch_path(name)
    if not src.exists():
        raise FileNotFoundError(f"no scratch run named {name} at {src}")
    out = pathlib.Path(record)
    if not out.is_absolute():
        out = REPO / out
    if not _under_artifacts(out):
        raise ValueError(f"a record goes under artifacts/, not {record}")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(src.read_text(encoding="utf-8"))
    except FileExistsError:
        raise RecordExists(f"{out} exists and is a record: choose a new name (CL-205)") from None
    return out


#: A gate source that names the artifacts folder and writes a file, by the
#: same kind of source heuristic CL-205's row used; it is a LEAD, not a proof
#: that the gate rewrites a committed record (research note §1).
_WRITES = __import__("re").compile(
    r"""open\([^)\n]*,\s*["'](?:w|wb|w\+)["']|\.write_text\(|\.write_bytes\(|json\.dump\(""")


def in_place_writers(repo: Union[str, os.PathLike] = REPO) -> List[str]:
    """TRACKED `scripts/mc_*.py` gates that name the artifacts folder, write a
    file, and do not go through this module — the backlog `LEGACY_IN_PLACE`
    holds. Tracked only: a gate another session has not committed yet is not
    this repository's gate, and a test whose verdict moved with a peer's
    working files would be the CL-156 hermeticity defect (measured 2026-10-12:
    two peers' untracked gates turned it red mid-work)."""
    import subprocess
    r = subprocess.run(["git", "ls-files", "scripts/mc_*.py"], cwd=str(repo),
                       capture_output=True, text=True)
    paths = ([pathlib.Path(repo, n) for n in r.stdout.split()] if r.returncode == 0
             else list(pathlib.Path(repo, "scripts").glob("mc_*.py")))
    out = []
    for p in sorted(paths, key=lambda q: q.name):
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8", errors="replace")
        if "artifacts" in s and _WRITES.search(s) and "gate_report" not in s:
            out.append(p.name)
    return out


#: The gates that still write in place, MEASURED 2026-10-12 by `in_place_writers`
#: after this act's migration (124 of 207 `scripts/mc_*.py`). A backlog,
#: not a licence: it may only SHRINK — `tests/test_artifact_records.py` fails
#: on a gate that joins it and on one that has left it. The nightly
#: `HC.arch.artifact_records` sees any of them that does rewrite a record.
LEGACY_IN_PLACE = frozenset((
    "mc_ai_governance_compare.py", "mc_alert_value.py", "mc_alerts.py",
    "mc_append_only_monitor.py", "mc_ask_dialogue.py", "mc_bar_latency_edge.py",
    "mc_barclose.py", "mc_boundary_owner.py", "mc_breadth_rulings.py",
    "mc_breadth_target_ratchet.py", "mc_bucket_concentration.py", "mc_cache_pair_write.py",
    "mc_capital_basis.py", "mc_capital_formulation_breaktest.py", "mc_cell_prediction.py",
    "mc_cited_values.py", "mc_cl118_rejudge_ids.py", "mc_cl123_regime_loops.py",
    "mc_cl134_salted_seeds.py", "mc_cl136_shuffle_plant.py",
    "mc_cl140_holdout_discipline.py", "mc_cl163_promotion_judge_check.py",
    "mc_cl167_live_stores.py", "mc_cl172_frozen_stop.py", "mc_cl172_retire_option.py",
    "mc_cl196_ledger_raises.py", "mc_cl199_forward_stopout.py",
    "mc_cl39_data_gate_breaktest.py", "mc_cl40_attribution_breaktest.py",
    "mc_cl41_required_depth.py", "mc_cl41_tiered_park.py", "mc_cl65_sesoi_v2.py",
    "mc_cl88_pool_witness.py", "mc_closure_chain.py", "mc_cluster_status.py",
    "mc_commit_route.py", "mc_component_vetting.py", "mc_connectivity.py",
    "mc_cost_by_instrument_and_size.py", "mc_cost_corrections.py",
    "mc_cost_wiring_proposal.py", "mc_data_requirement_key.py", "mc_data_thresholds.py",
    "mc_decay_pooled.py", "mc_decay_predictors.py", "mc_diagnosability.py",
    "mc_discrimination.py", "mc_door_record.py", "mc_drill_compliance.py",
    "mc_edge_hunt.py", "mc_edge_hunting.py", "mc_edge_screen.py",
    "mc_edge_screen_shapes.py", "mc_exception_handling.py", "mc_f02_gates.py",
    "mc_f04_rulings.py", "mc_f06_trial_slots.py", "mc_f10_rulings.py",
    "mc_f11_regime_modules.py", "mc_f18_statistical_policy.py",
    "mc_f21_governance_tooling.py", "mc_f23_testing_engine.py", "mc_f25_cited_rulings.py",
    "mc_f28_live_path.py", "mc_f30_lens_reach.py", "mc_f33_cross_asset_panel.py",
    "mc_f40_cross_asset_scales.py", "mc_f41_struck_heading_parse.py",
    "mc_f44_merged_correction.py", "mc_f45_citation_paths.py", "mc_f46_register_shape.py",
    "mc_f48_cited_evidence.py", "mc_f49_windowed_rho.py", "mc_f51_register_order_eol.py",
    "mc_f53_milestone_score.py", "mc_f54_opportunity_stage.py", "mc_f55_order_admission.py",
    "mc_f56_done_credit.py", "mc_f59_regime_proposals.py", "mc_f60_regime_window.py",
    "mc_f63_execution_delay.py", "mc_family_collinearity.py", "mc_fault_fix_loop.py",
    "mc_fault_to_fix_loop.py", "mc_fit_arms.py", "mc_fix_loop_detector.py",
    "mc_forgets_correctly.py", "mc_forward_exposure.py", "mc_gate_power_ceiling.py",
    "mc_governance_balance.py", "mc_governance_interval.py", "mc_hunt_by_shape.py",
    "mc_joint_signal_replay.py", "mc_joint_signal_replay_v2.py",
    "mc_judge_fill_cost_configs.py", "mc_judgement_audit.py", "mc_live_edge_monitor.py",
    "mc_optimal_loss_tolerance.py", "mc_order_races.py", "mc_per_strategy_limits.py",
    "mc_pilot_trade_unit.py", "mc_pit_replay.py", "mc_portfolio_risk_thresholds.py",
    "mc_position_sync.py", "mc_prior_ratchet.py", "mc_prior_update.py",
    "mc_question_proof.py", "mc_reading_breaks.py", "mc_reading_breaks2.py",
    "mc_regime_lag_statistic.py", "mc_register_row_shape.py", "mc_rulings_queue.py",
    "mc_screen_core.py", "mc_sharpe_serial.py", "mc_sign_aware_flip.py",
    "mc_size_by_evidence.py", "mc_spawn_provenance.py", "mc_splice_seam_repair.py",
    "mc_strategy_risk_fit.py", "mc_throttle_reliability.py", "mc_uu_cue.py",
    "mc_uu_none_path.py", "mc_uu_none_path_real.py", "mc_wave_claims.py",
))

#: Migrated by F66 because HISTORY caught each rewriting its committed dict
#: record (research/R-F66-artifact-records.md §1: 6 swept by 346b10c, 7 re-run in their own act). The four that
#: accumulate a JSON list (`prev + [run]`) are appends and were left alone.
MIGRATED_F66 = (
    "mc_cl132_sitting_route.py", "mc_cost_model_false_negatives.py",
    "mc_cost_sensitivity.py", "mc_design_absence.py", "mc_f01_selection_overfit.py",
    "mc_f36_stage_report_notes.py", "mc_f50_forward_judge.py", "mc_fault_intake.py",
    "mc_orchestration.py", "mc_shadow_proposals.py", "mc_size_verdict.py",
    "mc_tiered_cost_pass_rate.py", "mc_two_log_register.py",
)


def _main(argv: Optional[List[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="gate_report")
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keep", help="keep a scratch run as a NEW record")
    k.add_argument("name")
    k.add_argument("record")
    sub.add_parser("backlog", help="list the gates that still write in place")
    a = ap.parse_args(argv)
    if a.cmd == "keep":
        print(keep(a.name, a.record))
    else:
        print("\n".join(in_place_writers()))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
