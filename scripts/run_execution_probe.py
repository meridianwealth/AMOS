"""Run one instrumented probe trade — open item #56, Option A.

    python scripts/run_execution_probe.py            # dry run, submits nothing
    python scripts/run_execution_probe.py --confirm  # PLACES A REAL ORDER

Authorised by Hussain, 2026-08-07: three probes, £100 notional each, running
outside `runtime/exposure_ladder.py` as an EXPERIMENT rather than a trading
decision. See MILESTONE_LEDGER.md — that entry is the authority, not this file.

**--confirm places a real order with real money.** Without it nothing is sent.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

# Same convention as `scripts/m14_gate_score.py`, so an operator does not have
# to remember which script needs `python -m` and which does not.
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.runtime.execution_probe import (  # noqa: E402
    PROBE_COUNT_AUTHORISED,
    PROBE_NOTIONAL_LIMIT_GBP,
    PROBE_STRANDED,
    ExecutionProbe,
)
from adaptive_apex.runtime.execution_quality import (  # noqa: E402
    ExecutionQualityMonitor,
)
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)


def record_executions(result, *, recorded_on: str, path=None) -> int:
    """Append every execution the probe measured to the execution record
    (`runtime/execution_record.py`, F72 / CL-798), whatever the status — a
    STRANDED probe still filled its buy. Returns how many were new. Until
    CL-798 the measurement was printed and lost, so E2-4 could never see it."""
    from adaptive_apex.runtime import execution_record
    return execution_record.append_executions(
        execution_record.default_path() if path is None else path,
        result.executions, source="probe", recorded_on=recorded_on)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--symbol", default="ISUS")
    ap.add_argument("--venue", default="ibkr")
    ap.add_argument("--confirm", action="store_true",
                    help="PLACE A REAL ORDER. Omit for a dry run.")
    ap.add_argument("--ruling", default="2026-08-07",
                    help="the dated probe authority to run under "
                         "(execution_probe.PROBE_RULINGS)")
    args = ap.parse_args()

    # The clock is read HERE, at the operator boundary, and threaded in — never
    # inside the probe. The repo's determinism rule applies to a runner too.
    now = datetime.now(timezone.utc)

    # Built through the same factory and the same config the live bot uses —
    # `adaptive_apex/run_live_bot.py`. A probe that constructed its own adapter
    # would be measuring a connection nothing else uses.
    try:
        from config.config_loader import load_config
        from adaptive_apex.execution.live_factory import build_live_adapter

        cfg = load_config()
        adapter = build_live_adapter(args.venue, config=cfg[args.venue])
    except Exception as exc:                                   # pragma: no cover
        print(f"could not build the {args.venue} adapter: "
              f"{type(exc).__name__}: {exc}")
        print("This is a configuration or session problem, not a probe "
              "refusal. Nothing was submitted.")
        return 2

    monitor = ExecutionQualityMonitor()
    try:
        # F204 / CL-887: the anchored GLOBAL switch and this probe's VENUE
        # and INSTRUMENT switches, read in the probe's preflight (so before
        # the BUY). Before, no switch was read and a stop did not hold it.
        from adaptive_apex.runtime import kill_switch as _ks, money_path
        _gp = money_path.paths("live").kill_switch
        probe = ExecutionProbe(adapter, args.symbol, venue=args.venue,
                               session_calendar=build_default_session_calendar(),
                               monitor=monitor, ruling=args.ruling,
                               kill_reading=lambda: _ks.order_reading(
                                   _gp, venue=args.venue, instrument=args.symbol))
    except ValueError as exc:
        print(f"REFUSED at construction: {exc}")
        return 1

    from adaptive_apex.runtime.execution_probe import PROBE_RULINGS
    authority = PROBE_RULINGS[args.ruling]
    print(f"ruling       : {args.ruling} - £{authority['limit_gbp']:.0f} per "
          f"probe, {authority['count']} authorised, instruments "
          f"{authority['symbols'] or 'any'}, session {authority['session_venue']}")
    print(f"time (UTC)   : {now.isoformat()}")

    pre = probe.preflight(now)
    print(f"preflight    : {pre.summary()}")
    if not pre.ok:
        return 1

    if not args.confirm:
        print("\nDRY RUN — nothing submitted. Re-run with --confirm to place "
              "a real order.")
        return 0

    result = probe.run(now, confirm=True)
    print(f"result       : {result.summary()}")
    if result.executions:
        try:
            n = record_executions(result,
                                  recorded_on=now.strftime("%Y-%m-%d"))
            print(f"recorded     : {n} execution(s) to the execution record")
        except Exception as exc:                           # pragma: no cover
            # The order has already happened; a failed write must not hide
            # the stranded check below. Said loudly, never swallowed.
            print(f"*** NOT RECORDED: {type(exc).__name__}: {exc} — E2-4 "
                  "will not see this probe. Record it by hand. ***")
    if result.executions:
        print(f"measured     : {monitor.check(args.symbol).summary()}")

    if result.status == PROBE_STRANDED:
        print("\n*** A POSITION IS OPEN AND UNHEDGED. CLOSE IT MANUALLY. ***")
        return 3
    return 0 if result.executions else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
