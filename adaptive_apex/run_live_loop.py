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
from adaptive_apex.compliance.universe import InstrumentSpec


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

            snapshot = bot.snapshot_state()
            state_store.save(snapshot)

            time.sleep(5)

    except KeyboardInterrupt:
        snapshot = bot.snapshot_state()
        state_store.save(snapshot)
        print("\n=== LOOP STOPPED, STATE SAVED ===")


if __name__ == "__main__":
    main()