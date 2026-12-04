from __future__ import annotations

import time

from config.config_loader import load_config
from adaptive_apex.runtime import venue_guard
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.reconciler import (
    PerIdentityReconciler,
)
from adaptive_apex.runtime.live_state_store import LiveStateStore
from adaptive_apex.runtime.kill_switch import KillSwitch
from adaptive_apex.runtime import kill_switch as kill_switch_mod
from adaptive_apex.runtime import reconcile_ledger
from adaptive_apex.runtime import order_event_log
from adaptive_apex.runtime import account_lock
from adaptive_apex.runtime import money_path
from adaptive_apex.runtime import inflight_poll
from adaptive_apex.execution import venue_call_counter
from adaptive_apex.compliance.universe import InstrumentSpec

#: The loop polls every 5 s and Kraken's private counter decays at 0.33/s on
#: the starter tier, so a reconcile (two private calls) every cycle would
#: exceed it. Every twelfth cycle is once a minute — counted in cycles, not
#: read from a clock, so the cadence is a property of the loop and not of
#: how fast the machine happens to run.
RECONCILE_EVERY_CYCLES = 12


def switch_verdict(reading: dict, scoped: dict | None = None) -> str:
    """What the loop does with its GLOBAL `check_settled` reading and, when
    that lets it run, the scoped `kill_switch.order_reading`
    (`include_global=False`).

    F204 / CL-796 (session A9, 2026-11-19): `RUN` when nothing stops;
    `STOP` for any GLOBAL stop that reads not enabled (written false,
    missing, corrupted) and `FAIL_CLOSED` for one that reads enabled but
    fail-closed — the loop's two branches before, unchanged;
    `HOLD_SCOPE` when only this loop's VENUE or INSTRUMENT switch stops: the
    working orders are cancelled and no new one is made, but the process
    keeps reading, so a person's re-arm of that scope resumes it without a
    restart (PROVISIONAL, research/R-CL796-kill-scope-consumers.md)."""
    if reading.get("enabled") is True and not reading.get("fail_closed"):
        if scoped is not None and not (scoped.get("enabled") is True
                                       and not scoped.get("fail_closed")):
            return "HOLD_SCOPE"
        return "RUN"
    return "STOP" if reading.get("enabled") is not True else "FAIL_CLOSED"


def main():
    cfg = load_config()

    # L23 CR-LIVE-PATH-RESIDUE (CL-122, 2026-10-07). One live runner per
    # venue account: taken FIRST — before the adapter, the saved state and
    # the journal — and held by the OS for the life of this process
    # (`runtime/account_lock.py`). A second runner, of this script or of
    # `run_live_bot.py`, is refused naming the holder.
    #
    # F105 (CL-369): before even the lock, this code must be anchored at the
    # machine's REGISTERED live root (`runtime/money_path.py`), so a copy or a
    # second root never reaches the venue; and the lock, the switch, the
    # journal and the saved state are ABSOLUTE paths under that root, never
    # the cwd's `data/` — two shells can no longer hold two locks or read two
    # switches for one account.
    print({"live_root": money_path.require_live_root("run_live_loop")})
    mp = money_path.paths("live")
    lock = account_lock.AccountLock(
        cfg["broker"]["name"],
        account=cfg[cfg["broker"]["name"]].get("account_label"),
        lock_dir=str(mp.lock_dir))
    print({"account_lock": lock.acquire(
        started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        entry_point="run_live_loop")})
    try:
        _run(cfg, mp)
    finally:
        lock.release()


def _run(cfg, mp):
    adapter = build_live_adapter(
        cfg["broker"]["name"],
        config=cfg[cfg["broker"]["name"]],
    )
    # CL-226 (2026-10-14; F28-LIVE-PATH-RESIDUE). The model of the venue's
    # per-API-key call counter, charged by the adapter at every private call
    # and read by the in-flight poll below. Only Kraken's counter is
    # researched (`execution/venue_call_counter.py`, tightest documented
    # tier); any other broker gets no counter ~~and therefore no poll~~ — a
    # stated limit and never a guessed budget (R1).
    # CL-228 (F63, 2026-10-15): IBKR now answers `poll_order` (two GETs a
    # poll, the order and its executions), so with no counter the poller's
    # own `NO_COUNTER_POLLS_PER_TICK` (one order a tick, chosen a priori)
    # is its bound; the reconcile is no longer its only follow-up.
    if cfg["broker"]["name"] == "kraken" and hasattr(adapter, "call_counter"):
        adapter.call_counter = venue_call_counter.kraken_counter(clock=time.time)
    counter = getattr(adapter, "call_counter", None)
    from adaptive_apex.runtime import execution_record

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
        # F268 / CL-809 (d), CL-175: the neutral endpoint the outage
        # classifier needs, so an outage reads OURS or THEIRS, not
        # UNDETERMINED. A TCP connect that sends nothing (`venue_guard`).
        neutral_probe=venue_guard.tcp_neutral_probe(),
        quantity=cfg["live"]["quantity"],
        validate_only=True,  # hard safety
        # F23 (2026-10-07; CL-70, CL-67, CL-73). The order-event journal —
        # every order event, write-ahead for intents — and the clock, threaded
        # (the bot never reads one unasked): it stamps a row's observed time
        # and an order's engine deadline. In validate-only mode no deadline
        # is sent and the dead-man's switch is never armed.
        event_log=order_event_log.OrderEventLog(
            str(mp.journal), clock=time.time,
            run_id=time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())),
        clock=time.time,
        # CL-226: every order of ours in flight is asked for BY ID each cycle
        # within the counter's headroom, so a fill reaches the lifecycle in a
        # cycle or two instead of after two disagreeing reconciles
        # (`scripts/mc_cl226_inflight_poll.py`). Inert while `validate_only`
        # holds: nothing is sent, so nothing rests to be asked about.
        order_poll=(inflight_poll.InFlightPoller(counter=counter)
                    if counter is not None else None),
        # F72 / CL-992: every journaled fill is appended to the execution
        # record E2-4 reads, with the quote its order was placed against,
        # under the same live root as the journal. Inert while
        # `validate_only` holds: nothing is sent, so nothing fills.
        execution_record=execution_record.default_path(mp.root),
    )

    state_store = LiveStateStore(str(mp.state))
    kill_switch = KillSwitch(str(mp.kill_switch))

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
            # CL-268 (ledger addendum 724): one re-read, ~0.3 s, before a
            # CORRUPTED or MISSING switch halts the loop; a written false
            # halts at once.
            ks = kill_switch.check_settled()
            # F204 / CL-796: then, only while GLOBAL lets it run, this loop's
            # VENUE and INSTRUMENT switches beside the GLOBAL file.
            scoped = None
            if ks["enabled"] and not ks["fail_closed"]:
                scoped = kill_switch_mod.order_reading(
                    kill_switch.path, venue=instrument.venue,
                    instrument=instrument.symbol, include_global=False)
            print({"kill_switch": ks, "kill_switch_scoped": scoped})
            verdict = switch_verdict(ks, scoped)
            if verdict == "HOLD_SCOPE":
                ks = scoped

            if verdict != "RUN":
                # F23 (CL-64's triangle: kill switch vs an in-flight order).
                # Stopping NEW orders leaves a WORKING order working; the
                # halt cancels every one through the bot's honest cancel path.
                print({"halt_cancelled": [v.order_id for v in
                                          bot.halt_and_cancel(str(ks)[:120])]})

            if verdict == "HOLD_SCOPE":
                print({"status": "KILL_SWITCH_SCOPE_HOLD", "scope": ks.get("scope"),
                       "scope_id": ks.get("scope_id")})
                time.sleep(5)
                continue

            if verdict == "STOP":
                print({"status": "KILL_SWITCH_DISABLED"})
                break

            if verdict == "FAIL_CLOSED":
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