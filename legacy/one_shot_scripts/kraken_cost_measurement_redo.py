"""
Kraken cost-measurement redo — through the compliance pipeline this time,
not bypassing it. Open item #37 (vault, open-items.md).

The original 2026-05-31 measurement (execution/cost_registry.py's
KRAKEN_BTC_USD_MEASURED_2026_05_31 schedule) was a manual PowerShell action
executed entirely outside RuntimePipeline/ShariaComplianceGate/
EligibilityRegistry, confirmed directly 2026-07-31 (not inferred). This
script closes that gap for the redo: it builds the real EligibilityRegistry
(with BTC-USD's existing CONDITIONAL interim record, not a mock or a
bypass) and the real ShariaComplianceGate, and checks whether they actually
permit a real trade on this specific instrument, as of today.

Scope note, stated rather than silently assumed: this checks the
COMPLIANCE gate specifically (EligibilityRegistry -> ShariaComplianceGate),
not the full RuntimePipeline.process_market_event() path. RuntimePipeline
also runs feature engineering, an alpha model, cost/economics gates and
kernel approval - machinery for autonomous strategy decisions, a different
category of action from a deliberate, human-directed measurement trade.
The thing that was actually bypassed originally, and the thing open item
#37 asks to fix, is the compliance check itself - that's what this script
exercises for real. If the intent was literally to route through every
RuntimePipeline stage instead, that's a different (larger) script and
should be said explicitly, not assumed here.

STOPS BEFORE THE ACTUAL LIVE ORDER. This script reports whether the
compliance gate permits the trade. Submitting a real market order via
LiveKrakenAdapter — the step that actually deploys capital — is
deliberately left for a human decision, not fired automatically here.
See its own printed instructions at the end for what that next step is.

Usage:
    python scripts/kraken_cost_measurement_redo.py
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.compliance.eligibility_registry import (  # noqa: E402
    EligibilityAbsent,
    build_default_registry,
)
from adaptive_apex.compliance.sharia import ShariaComplianceGate  # noqa: E402
from adaptive_apex.compliance.universe import InstrumentSpec  # noqa: E402
from adaptive_apex.execution.live_factory import build_live_adapter  # noqa: E402
from config.config_loader import load_config  # noqa: E402

# Original 2026-05-31 measurement size - reused so this redo is comparable
# to the figure it's meant to re-derive, not a differently-sized probe.
MEASUREMENT_QUANTITY_BTC = 0.0001


def _load_env_file() -> None:
    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        os.environ.setdefault(name.strip(), value.strip())


def build_kraken_live_adapter():
    """The same factory/adapter real strategy trades use
    (execution/live_factory.py -> LiveKrakenAdapter -> submit_order()),
    confirmed by reading runtime/live_bot.py:247 (`self.adapter.submit_order`)
    - not a separate placement path built for this measurement.

    Uses config/system.yaml's own kraken block directly (KRAKEN_API_KEY /
    KRAKEN_API_SECRET), the same way run_live_bot.py does. The earlier
    KRAKEN_KEY/KRAKEN_SECRET naming mismatch (.env didn't match
    system.yaml) was fixed 2026-08-01 by renaming .env to match - see open
    item #37's history. No override needed here anymore.
    """
    _load_env_file()
    cfg = load_config()
    return build_live_adapter("kraken", config=cfg["kraken"])


def build_measurement_order_request() -> dict:
    return {
        "symbol": "BTC-USD",
        "side": "buy",
        "order_type": "MKT",
        "quantity": MEASUREMENT_QUANTITY_BTC,
    }


def build_btc_usd_kraken_instrument() -> InstrumentSpec:
    # Same construction already used in production (run_live_bot.py) -
    # not a new/parallel definition invented for this script.
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="kraken",
        sharia_approved=True,
        spot_only=True,
        uses_leverage=False,
        swap_free=False,
        purification_required=False,
    )


def main() -> None:
    as_of = date.today()
    print(f"Checking compliance gate for BTC-USD/kraken, as_of={as_of}")

    registry = build_default_registry()
    gate = ShariaComplianceGate(registry=registry)
    instrument = build_btc_usd_kraken_instrument()

    try:
        record = registry._records.get(("BTC-USD", "kraken"))
        if record is not None:
            print(f"\nEligibility record found: status={record.status.value}, "
                  f"evidence={record.evidence.value}, "
                  f"ruling_authority={record.ruling_authority!r}, "
                  f"assessed_on={record.assessed_on}, expires_on={record.expires_on}")
        else:
            print("\nNo eligibility record found for BTC-USD/kraken in the "
                  "default registry - this would be a real, reportable finding.")

        decision = gate.evaluate(instrument, as_of=as_of)
    except EligibilityAbsent as exc:
        print(f"\nEligibilityAbsent raised: {exc}")
        print("\nRESULT: the pipeline does NOT permit this trade - no record.")
        sys.exit(1)

    print(f"\nComplianceDecision: allowed={decision.allowed}, "
          f"reason={decision.reason!r}, eligible={decision.eligible}, "
          f"purification_required={decision.purification_required}")

    print("\n" + "=" * 60)
    if decision.allowed:
        print("RESULT: the compliance gate PERMITS this trade under BTC-USD's "
              "existing CONDITIONAL record, checked for real (not bypassed).")

        order_request = build_measurement_order_request()
        print(f"\nPrepared order_request (NOT submitted): {order_request}")
        print(
            "This would be sent via LiveKrakenAdapter.submit_order() - the "
            "exact same method LiveBot uses for real strategy trades "
            "(runtime/live_bot.py:247), not a separate placement path."
        )

        try:
            adapter = build_kraken_live_adapter()
            print(f"\nLiveKrakenAdapter built successfully from real "
                  f"credentials: {adapter}")
            print("adapter.connect() and adapter.submit_order(order_request) "
                  "are NOT called - that is the live-capital step held for "
                  "an explicit, dated go-ahead naming these exact parameters.")
        except ValueError as exc:
            print(f"\nCould NOT build the live adapter: {exc}")
            print("This blocks the redo until resolved - report before "
                  "assuming the redo is ready to fire.")
    else:
        print("RESULT: the compliance gate BLOCKS this trade. Report this "
              "before treating any CONDITIONAL-eligibility trade (Kraken or "
              "IBKR) as ready to proceed - this is exactly the kind of "
              "unexpected pipeline behavior open item #37 exists to surface.")
    print("=" * 60)


if __name__ == "__main__":
    main()
