from __future__ import annotations

import os
import time

from config.config_loader import load_config
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.market_data_only import build_market_data_adapter
from adaptive_apex.runtime import account_lock
from adaptive_apex.runtime import money_path
from adaptive_apex.runtime.kill_switch import KillSwitch
from adaptive_apex.runtime.live_event_enricher import LiveEventEnricher
from adaptive_apex.runtime.live_state_store import LiveStateStore
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder
from adaptive_apex.runtime.paper_live_runner import PaperLiveRunner


def main():
    cfg = load_config()

    # F105 (CL-373). Paper is its own MODE: its own kill-switch scope (a paper
    # stop never halts live, nor a live stop paper), its own account-lock key
    # (one paper runner per root, never contending with live's), and its saved
    # state, all ABSOLUTE under the anchored root, never the cwd's `data/`
    # (`runtime/money_path.py`). Paper places no order, so it is not gated on
    # the registered live root: a sandbox may run paper.
    mp = money_path.paths("paper")
    broker = cfg["broker"]["name"]
    lock = account_lock.AccountLock(
        broker, account=money_path.paper_account(cfg[broker].get("account_label")),
        lock_dir=str(mp.lock_dir))
    print({"account_lock": lock.acquire(
        started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        entry_point="run_paper_live_loop")})
    try:
        _run(cfg, mp)
    finally:
        lock.release()


def _run(cfg, mp):
    # Data-only, by CONSTRUCTION since F105 (CL-373): the feed carries no
    # credential (Kraken's public endpoints need none) and has no order or
    # account method at all (`execution/market_data_only.py`). Before, this
    # built the LIVE adapter with the account's keys and said in a comment
    # that no order method was invoked.
    adapter = build_market_data_adapter(
        cfg["broker"]["name"],
        config=cfg[cfg["broker"]["name"]],
    )

    enricher = LiveEventEnricher()

    # PaperBrokerSimulator default fees (10 bps) are overridden by
    # PaperLiveRunner.tick() injecting KRAKEN_TAKER_FEES_BPS (40 bps) into
    # every event before dispatch — so fills land at ~85 bps round-trip.
    output_dir = cfg.get("paper", {}).get("output_dir", "artifacts/paper_live")
    if not os.path.isabs(output_dir):
        output_dir = str(mp.root / output_dir)
    bot = PaperBot(
        quantity=cfg["live"]["quantity"],
        recorder=TradeRecorder(output_dir=output_dir),
    )

    instrument = InstrumentSpec(
        symbol="BTC-USD",
        venue="kraken",
        asset_class="crypto",
        instrument_type="spot",
        sharia_approved=True,
    )

    paper_cfg = cfg.get("paper", {})
    runner = PaperLiveRunner(
        bot=bot,
        enricher=enricher,
        instrument=instrument,
        warmup_bars=paper_cfg.get("warmup_bars", 0),
    )

    state_store = LiveStateStore(str(mp.state))
    kill_switch = KillSwitch(str(mp.kill_switch), scope=money_path.PAPER_SCOPE)
    poll_interval = int(paper_cfg.get("poll_interval_seconds", 60))

    # ── Restore prior state if available ──────────────────────────────────────
    loaded = state_store.load()

    if loaded["status"] == "STATE_LOADED":
        restore_result = bot.restore_state(loaded["state"])
        if restore_result["status"] != "RESTORED":
            raise RuntimeError(f"FAIL-CLOSED: state restore failed: {restore_result}")
        print({"status": "STATE_RESTORED", "restore": restore_result})

    elif loaded["status"] == "MISSING_STATE":
        print({"status": "NO_PRIOR_STATE_STARTING_FLAT"})

    else:
        # CORRUPTED_STATE or UNSUPPORTED_STATE_VERSION — fail closed
        raise RuntimeError(f"FAIL-CLOSED: unsafe saved state: {loaded}")

    print("=== PAPER-ON-LIVE LOOP STARTED (no real orders) ===")
    print(f"poll_interval={poll_interval}s  warmup_bars={runner.warmup_bars}")

    connect_result = adapter.connect()
    if connect_result is not None:
        print(connect_result)

    try:
        while True:
            ks = kill_switch.check()

            if not ks["enabled"]:
                print({"status": "KILL_SWITCH_DISABLED"})
                break

            if ks["fail_closed"]:
                raise RuntimeError(f"FAIL-CLOSED: kill switch engaged: {ks}")

            try:
                result = runner.tick(adapter)
            except Exception as exc:
                print({"status": "TICK_FAILED", "reason": str(exc)})
                time.sleep(poll_interval)
                continue

            print(result)

            # Save after every evaluation (not on ALREADY_EVALUATED_TODAY —
            # state didn't change and the write would be redundant)
            if result.get("status") != "ALREADY_EVALUATED_TODAY":
                state_store.save(bot.snapshot_state())

            time.sleep(poll_interval)

    except KeyboardInterrupt:
        state_store.save(bot.snapshot_state())
        print("\n=== PAPER-LIVE LOOP STOPPED, STATE SAVED ===")


if __name__ == "__main__":
    main()
