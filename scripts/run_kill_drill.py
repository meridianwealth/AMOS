"""The kill drill — MX-08's quarterly clause gains its mechanism
(Builder Track G-05, paired with the adversarial-run store G-09).

THE GAP, NAMED (R3): the kill mechanism exists end to end — conditions
registry (runtime/kill_conditions.py, thresholds from config/system.yaml
risk block, R1-clean), latching monitor, scope-keyed switch file that
LiveRiskManager consults — but NOTHING EXERCISED IT on a schedule. MX-08
says "quarterly drill"; a kill path that has never been fired in anger
or in drill is an assertion, not evidence.

TWO MODES, deliberately unequal:
  shadow (default): the drill runs against a SCRATCH switch file. The
    real registry, the real thresholds, the real monitor, the real
    KillSwitch write path — only the file location differs, so the real
    estate's switch is untouched. This is the mode this script runs
    unattended.
  --live: latches the REAL GLOBAL switch (trading stops until a person
    releases it). That is an OPERATOR ACT by definition — the flag
    exists so the quarterly clause can be satisfied against the real
    file when Hussain runs it; nothing automated passes --live.

Every run appends one row to data/health/adversarial_runs.jsonl (G-09's
store — stress emits from it) and chains a drill receipt (G-03A: the
receipt precedes the run counting as evidence). The drill FAILS LOUDLY
if any leg of the path does not behave: fire, latch, refuse, release.

Determinism: the drill date is threaded (--run-on, default the switch
file's own question is date-free); the breach state is synthetic and
fixed — one unit past the configured max_daily_loss_quote.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime.kill_conditions import (
    ObservedState, build_default_kill_conditions, KillSwitchMonitor)
from adaptive_apex.runtime.kill_switch import KillSwitch
from adaptive_apex.reporting import receipts
from adaptive_apex.governance.locked_append import open_append

STORE = os.path.join("data", "health", "adversarial_runs.jsonl")


def _risk_config(root: str) -> dict:
    import re
    text = open(os.path.join(root, "config", "system.yaml"),
                encoding="utf-8").read()
    block = text.split("risk:", 1)[1]
    out = {}
    for key in ("max_position_size", "max_open_orders",
                "max_daily_loss_quote"):
        m = re.search(rf"{key}:\s*([0-9.]+)", block)
        if m:
            out[key] = float(m.group(1))
    return out


def run_drill(root: str, *, run_on: str, live: bool = False) -> dict:
    risk = _risk_config(root)
    registry = build_default_kill_conditions(risk)
    legs = {}

    if live:
        switch = KillSwitch(path=os.path.join(root, "data",
                                              "kill_switch.json"))
        mode = "LIVE"
    else:
        scratch = tempfile.mkdtemp(prefix="kill-drill-")
        switch = KillSwitch(path=os.path.join(scratch, "kill_switch.json"))
        mode = "SHADOW"

    monitor = KillSwitchMonitor(registry, kill_switch=switch)

    # Leg 1 — FIRE: a synthetic loss one unit past the configured limit.
    loss = risk.get("max_daily_loss_quote")
    if loss is None:
        raise SystemExit("config declares no max_daily_loss_quote — the "
                         "drill has no ruled threshold to breach")
    breach = ObservedState(tick=1, daily_realized_pnl_quote=-(loss + 1.0))
    firing = monitor.observe(breach)
    legs["fire"] = firing is not None

    # Leg 2 — LATCH: a recovered observation must not un-fire it.
    recovered = ObservedState(tick=2, daily_realized_pnl_quote=0.0)
    legs["latch"] = (monitor.observe(recovered) is None
                     and monitor.fired is not None)

    # Leg 3 — REFUSE: the switch file now refuses through the real
    # reader every consumer uses.
    state = switch.check()
    legs["refuse"] = state.get("enabled") is False

    # Leg 4 — RELEASE is a person's act: the drill verifies the file
    # RECORDS who fired and why (so the person releasing can see it),
    # never releases it itself.
    try:
        rec = json.loads(switch.path.read_text(encoding="utf-8"))
        legs["release_record"] = bool(rec.get("condition")
                                      and rec.get("fired_by"))
    except Exception:
        legs["release_record"] = False

    outcome = "PASS" if all(legs.values()) else "FAIL"
    run_id = f"KD-{run_on}-{mode}"
    row = {"run_id": run_id, "run_on": run_on, "clazz": "kill_drill",
           "mode": mode, "legs": legs, "outcome": outcome,
           "thresholds": risk,
           "basis": "MX-08 quarterly drill; thresholds from "
                    "config/system.yaml risk block (R1: primary source)"}

    # Receipt BEFORE the store row counts (receipts precede consequences).
    chain = receipts.chain_path(root)
    rc = receipts.append(chain, t=run_on, kind="drill",
                         event={"run_id": run_id, "clazz": "kill_drill",
                                "mode": mode, "outcome": outcome})
    row["rcp"] = receipts.receipt_id(rc)

    store = os.path.join(root, STORE)
    os.makedirs(os.path.dirname(store), exist_ok=True)
    with open_append(store, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--live", action="store_true",
                    help="latch the REAL switch — operator act")
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    row = run_drill(root, run_on=args.run_on, live=args.live)
    print(json.dumps(row))
    return 0 if row["outcome"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
