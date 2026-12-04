from __future__ import annotations

from config.config_loader import load_config
from adaptive_apex.runtime import venue_guard
from adaptive_apex.execution.live_factory import build_live_adapter
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.reconciler import (
    PerIdentityReconciler,
)
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime import reconcile_ledger
from adaptive_apex.runtime import account_lock
from adaptive_apex.runtime import money_path
from adaptive_apex.compliance.universe import InstrumentSpec



def build_instrument() -> InstrumentSpec:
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


def kill_switch_engaged(risk_cfg, global_path, instrument) -> bool:
    """Is this runner stopped? F204 / CL-889 (session A9, 2026-11-19;
    `research/R-CL796-kill-scope-consumers.md`): True when the config's
    `risk.kill_switch` says so (kept: it can only add a stop) OR the
    operator's switch file says so — the anchored GLOBAL file at
    `global_path` and the VENUE and INSTRUMENT switches beside it, read by
    `kill_switch.order_reading` with every rule of `check_settled`. Before,
    the config boolean alone decided, and the file every other sender reads
    was never opened here. Any error reading the file stops (fail closed)."""
    if bool(risk_cfg.get("kill_switch")):
        return True
    try:
        from adaptive_apex.runtime import kill_switch as _ks
        r = _ks.order_reading(global_path, venue=instrument.venue,
                              instrument=instrument.symbol)
    except Exception:                                   # unread -> stopped
        return True
    return not (r.get("enabled") is True and not r.get("fail_closed"))


def main() -> None:
    cfg = load_config()

    broker_name = cfg["broker"]["name"]
    broker_cfg = cfg[broker_name]

    # L23 CR-LIVE-PATH-RESIDUE (CL-122, 2026-10-07). This runner builds an
    # order-sending LiveBot on the same account as `run_live_loop.py` and
    # was not named by the fault row. One runner per venue account, taken
    # before the adapter exists (`runtime/account_lock.py`).
    # F105 (CL-369): only code anchored at the machine's registered live root
    # may build an order-sending bot, and its lock lives under that root,
    # never the cwd's `data/` (`runtime/money_path.py`).
    import time as _time
    print({"live_root": money_path.require_live_root("run_live_bot")})
    lock = account_lock.AccountLock(
        broker_name, account=broker_cfg.get("account_label"),
        lock_dir=str(money_path.paths("live").lock_dir))
    print({"account_lock": lock.acquire(
        started=_time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
        entry_point="run_live_bot")})
    try:
        _run(cfg, broker_name, broker_cfg)
    finally:
        lock.release()


def _run(cfg, broker_name, broker_cfg) -> None:
    adapter = build_live_adapter(broker_name, config=broker_cfg)

    live_cfg = cfg["live"]
    risk_cfg = cfg["risk"]

    live_risk = LiveRiskManager(
        live_enabled=live_cfg["enabled"],
        max_position_size=risk_cfg["max_position_size"],
        max_open_orders=risk_cfg["max_open_orders"],
        max_daily_loss_quote=risk_cfg["max_daily_loss_quote"],
        # F204 / CL-889: the switch FILE the operator sets (GLOBAL, and this
        # runner's VENUE and INSTRUMENT scopes), not only the config boolean.
        kill_switch=kill_switch_engaged(
            risk_cfg, money_path.paths("live").kill_switch, build_instrument()),
    )

    bot = LiveBot(
        adapter=adapter,
        live_risk=live_risk,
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
        quantity=live_cfg["quantity"],
    )

    instrument = build_instrument()

    print("=== LIVE BOT START ===")

    # ✅ CONNECT PHASE
    print("\nCONNECTING...")
    connect_result = bot.connect()
    print(connect_result)

    # ❌ FAIL-CLOSE: STOP if not connected
    if connect_result.get("status") != "CONNECTED":
        print("\nCONNECT FAILED. BLOCKING LIVE EXECUTION.")
        print("\n=== LIVE BOT END ===")
        return

    # ✅ PROCESS PHASE
    print("\nPROCESSING SYMBOL...")
    outcome = bot.process_symbol(instrument)
    print(outcome)

    # ✅ RECONCILIATION PHASE
    print("\nRECONCILIATION")
    recon = bot.reconcile()
    print(recon)
    # The live drift meter (2026-09-30): every reconciliation is a row, so
    # local-vs-venue distance and its persistence are MEASURED rather than
    # printed and lost. `as_of` is this runner's clock — orchestration, on
    # the same footing as `LiveStateStore.save`'s `saved_ts`; nothing in
    # the decision path reads it.
    import time as _time
    print(reconcile_ledger.record(
        reconcile_ledger.DEFAULT_PATH, recon,
        as_of=_time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()),
        source="run_live_bot"))
    print(reconcile_ledger.summary_line())

    print("\n=== LIVE BOT END ===")


if __name__ == "__main__":
    main()