from __future__ import annotations

import time

from config.config_loader import load_config
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.reconciler import (
    PerIdentityReconciler,
)
from adaptive_apex.runtime.live_state_store import LiveStateStore
from adaptive_apex.runtime.kill_switch import KillSwitch
from adaptive_apex.runtime import reconcile_ledger
from adaptive_apex.compliance.universe import InstrumentSpec

#: The loop polls every 5 s and Kraken's private counter decays at 0.33/s on
#: the starter tier, so a reconcile (two private calls) every cycle would
#: exceed it. Every twelfth cycle is once a minute — counted in cycles, not
#: read from a clock, so the cadence is a property of the loop and not of
#: how fast the machine happens to run.
RECONCILE_EVERY_CYCLES = 12


def main():
    cfg = load_config()

    adapter = build_live_adapter(
        cfg["broker"]["name"],
        config=cfg[cfg["broker"]["name"]],
    )

    bot = LiveBot(
        adapter=adapter,
        # CP-RECON (register H01), 2026-09-26. **BUILT AND UNWIRED until
        # now**: `PerIdentityReconciler` declares
        # `resolves_individual_orders = True`, is covered by 18 tests
        # across three files, and was instantiated ONLY in tests — zero
        # production call sites. It was already an injectable parameter
        # here; nothing passed it.
        #
        # The count-only `LiveReconciler` default is UNCHANGED, so a
        # caller that passes nothing still gets the conservative one and
        # still raises on `max_open_orders > 1`. This wires the capable
        # reconciler at the two entry points that actually run.
        reconciler=PerIdentityReconciler(),
        quantity=cfg["live"]["quantity"],
        validate_only=True,  # hard safety
    )

    state_store = LiveStateStore("data/live_state.json")
    kill_switch = KillSwitch("data/kill_switch.json")

    loaded = state_store.load()

    if loaded["fail_closed"] and loaded["status"] not in {"MISSING_STATE"}:
        raise RuntimeError(f"FAIL-CLOSED: unsafe saved state: {loaded}")

    if loaded["status"] == "STATE_LOADED":
        restore_result = bot.restore_state(loaded["state"])
        if restore_result["status"] != "RESTORED":
            raise RuntimeError(f"FAIL-CLOSED: restore failed: {restore_result}")
        print({"status": "STATE_RESTORED", "restore": restore_result})

    if loaded["status"] == "MISSING_STATE":
        print({"status": "NO_PRIOR_STATE_STARTING_FLAT"})

    instrument = InstrumentSpec(
        symbol="BTC-USD",
        venue="kraken",
        asset_class="crypto",
        instrument_type="spot",
        sharia_approved=True,
    )

    print("=== LIVE LOOP (DRY RUN + PERSISTENCE + KILL SWITCH) STARTED ===")

    connect_result = bot.connect()
    print(connect_result)

    cycle = 0
    try:
        while True:
            ks = kill_switch.check()
            print({"kill_switch": ks})

            if not ks["enabled"]:
                print({"status": "KILL_SWITCH_DISABLED"})
                break

            if ks["fail_closed"]:
                raise RuntimeError(f"FAIL-CLOSED: kill switch engaged: {ks}")
            
            result = bot.process_symbol(instrument)
            print(result)

            # THE LIVE DRIFT METER (2026-09-30). Before this the loop never
            # reconciled at all — `run_live_bot.py` did, once, and printed
            # it. Every pass is now a row in `data/live/reconciliation.jsonl`
            # (`runtime/reconcile_ledger.py`), and a mismatch that persists
            # is aged from its first row. The ledger records; it repairs
            # nothing and gates nothing — that stays the operator's.
            cycle += 1
            if cycle % RECONCILE_EVERY_CYCLES == 0:
                recon = bot.reconcile()
                row = reconcile_ledger.record(
                    reconcile_ledger.DEFAULT_PATH, recon,
                    as_of=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    source="run_live_loop")
                print({"reconcile": row})
                print(reconcile_ledger.summary_line())

            snapshot = bot.snapshot_state()
            state_store.save(snapshot)

            time.sleep(5)

    except KeyboardInterrupt:
        snapshot = bot.snapshot_state()
        state_store.save(snapshot)
        print("\n=== LOOP STOPPED, STATE SAVED ===")


if __name__ == "__main__":
    main()