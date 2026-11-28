"""Phase 6 pipeline check — one real strategy threaded end to end, dry.

**WHAT THIS IS:** a plumbing test. It picks the top calibration scorer,
GENUINELY initialises its F25 running score (the one evidence-free write the
spec defines), then threads ONE SYNTHETIC telemetry record — marked as such in
every line it produces — through the attribution router, and prints the
Forward-record row that WOULD be written. Nothing synthetic touches any
evidence store: the check writes no file at all.

**WHAT THIS IS NOT:** forward evidence. The synthetic record exists to prove
the pipe holds water, exactly as a pressure test uses water nobody drinks.

Usage:
    python scripts/phase6_pipeline_check.py
"""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.research.forward_feedback import (   # noqa: E402
    Attribution, F28Profile, ForwardFeedbackRefused, RunningScoreLedger,
    Telemetry, attribute)

REPO = pathlib.Path(__file__).resolve().parents[1]
CALIBRATION = REPO / "data" / "calibration" / "judge_calibration.jsonl"


def main() -> None:
    rows = [json.loads(l) for l in
            CALIBRATION.read_text(encoding="utf-8").splitlines() if l.strip()]
    scored = [r for r in rows if r.get("g2_creation_score") is not None]
    top = max(scored, key=lambda r: r["g2_creation_score"])
    sid = top["strategy_id"]
    score = top["g2_creation_score"]

    print("PHASE 6 PIPELINE CHECK — synthetic telemetry, real structures, no writes")
    print(f"  strategy: {sid} ({top['family']}, {top['universe']})")
    print(f"  creation score (calibration): {score:.4f}")

    # 1 — F25 initialisation: REAL, evidence-free by definition.
    ledger = RunningScoreLedger()
    ledger.initialise(strategy_id=sid, creation_score=score,
                      judged_on=top["recorded_on"],
                      recorded_at=top["recorded_on"])
    print(f"  F25 initialised = {ledger.current(sid):.4f}  "
          "(spec: running score starts equal to the creation score)")

    # 2 — the forward update path must REFUSE (rates unruled): prove it.
    try:
        ledger.update_from_forward(
            strategy_id=sid, new_score=score * 0.9,
            effective_at="2026-09-01", recorded_at="2026-09-01",
            trade_evidence_ref="SYNTHETIC-CHECK",
            exchange_rate_ruling="")
        print("  ERROR: the unruled exchange-rate path did NOT refuse")
        raise SystemExit(1)
    except ForwardFeedbackRefused as exc:
        print(f"  forward update correctly REFUSED: {str(exc)[:80]}...")

    # 3 — the attribution router, on a SYNTHETIC snapshot. The profile uses
    # dials shaped like the calibration's (cost dial None — unmeasurable
    # while the registry is empty — and a drawdown dial from the record).
    profile = F28Profile(
        cost_dial_bps=None,                       # honest: never measured
        delay_dial_bars=5.0,                      # synthetic for the check
        parameter_dial_steps=1.0,                 # synthetic for the check
        regime_lag_dial_bars=None,                # honest: never measured
        bad_luck_dial_drawdown=0.25)              # shaped like the record
    telemetry = Telemetry(
        strategy_id=sid,
        observed_cost_bps=None,
        observed_delay_bars=2.0,                  # inside the dial
        observed_parameter_drift_steps=None,
        observed_regime_lag_bars=None,
        observed_drawdown=0.31)                   # SYNTHETIC breach
    result: Attribution = attribute(telemetry, profile)
    print(f"  router: cause = {result.cause!r}")
    print(f"          route = {result.route!r}")
    for dial, why in result.skipped_dials:
        print(f"          skipped {dial}: {why}")

    # 4 — the Forward-record row that WOULD be written (dry).
    print("  Forward-record row (DRY — not written; Phase 6 inputs blocked):")
    print(json.dumps({
        "kind": "PIPELINE_CHECK — SYNTHETIC, NOT EVIDENCE",
        "strategy_id": sid, "period": "n/a",
        "mode": "n/a (no venue adapter)",
        "running_score_after": ledger.current(sid),
        "first_dial_crossed": result.cause,
        "attribution_route": result.route,
    }, indent=4))
    print("PIPELINE READY: initialise -> refuse-unruled -> route -> row. All held.")


if __name__ == "__main__":
    main()
