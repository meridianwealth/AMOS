r"""The WEEKLY PROBE — ruling 4 of ledger addendum 717 (CL-244): *"a GBP 10
Kraken round trip once a week on the release code, exercising orders, fees,
matching our books to the venue's, and the kill switch ... strategy capital
stays at zero"*.

    py -3.14 scripts/weekly_probe.py --on 2026-10-17 [--continuous --interval-seconds 604800]

EVERY cycle, armed or not, runs the ratified probe sequence's PREFLIGHT and
VALIDATE-ONLY order (`scripts/crypto_probe_run.py` without `--live`: kill
switch enabled, authority sign-off covers spot crypto, balance, a validate-only
AddOrder) and records one row in `data/tester/probe_runs.jsonl` with the
release id the code ran under.

A LIVE round trip is sent ONLY when the arm file
`data/governance/probe_authorisation.json` says so:

    {"armed": true, "by": "Hussain", "on": "2026-10-dd", "max_gbp": 10,
     "release_prefix": "r"}          # optional: only releases, never the tree

A venue order is a HALT class: this script never writes the arm file, and no
session writes it except on Hussain's word through amos-assistant. Unarmed,
nothing is sent and the row says UNARMED; armed but not on a release the arm
names, the row says REFUSED and nothing is sent; armed, the live run's own
record (`data/tester/live_orders.jsonl`, the probe's result file) is the
venue's truth and this row points at it.

The record conflict addendum 717 asked to settle first is settled in research
note R-CL244 §1: the newest Kraken order is the 2026-09-03 round trip
(order ids ODSGS7-NNLXL-GVC6W7 / OFKB3I-P4OQX-7N2X4S), confirmed by the
venue's own fills in the capture store.

The date is read once at the edge per cycle (the manager's pattern); the
decision reads no clock.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

RUNS = REPO / "data" / "tester" / "probe_runs.jsonl"
ARM = REPO / "data" / "governance" / "probe_authorisation.json"
PROBE = REPO / "scripts" / "crypto_probe_run.py"
UNARMED, REFUSED, VALIDATED, LIVE_SENT, FAILED = "UNARMED", "REFUSED", "VALIDATED", "LIVE_SENT", "FAILED"
MAX_GBP = 10.0            # ruling 4: GBP 10, never more


def read_arm(path=ARM) -> dict:
    p = pathlib.Path(path)
    if not p.exists():
        return {"armed": False, "reason": "no arm file"}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return {"armed": False, "reason": "arm file unreadable"}
    if not isinstance(d, dict) or d.get("armed") is not True:
        return {"armed": False, "reason": "arm file not armed"}
    return d


def arm_decision(arm: dict, *, release_id) -> tuple:
    """(may_send_live, why). Pure: the arm file's content and the release id."""
    if not arm.get("armed"):
        return False, arm.get("reason", "unarmed")
    if float(arm.get("max_gbp", 0)) < MAX_GBP:
        return False, f"arm names max_gbp {arm.get('max_gbp')} below the probe's GBP {MAX_GBP:.0f}"
    if float(arm.get("max_gbp", 0)) > MAX_GBP:
        return False, f"arm names max_gbp {arm.get('max_gbp')} above ruling 4's GBP {MAX_GBP:.0f}; refused"
    prefix = arm.get("release_prefix")
    if prefix and not (release_id or "").startswith(prefix):
        return False, f"armed for releases {prefix!r}*, this code is {release_id or 'the working tree'}"
    if not arm.get("by") or not arm.get("on"):
        return False, "arm names no person or no date"
    return True, f"armed by {arm['by']} on {arm['on']}"


def probe_argv(on: str, live: bool) -> list:
    argv = [sys.executable, str(PROBE), "--as-of", on]
    if live:
        argv.append("--live")
    return argv


def run_once(on: str, *, runner=None, arm_path=ARM, runs_path=RUNS) -> dict:
    """One cycle: the validate-only run always; the live run only when armed.
    `runner` (tests) replaces subprocess.run."""
    from adaptive_apex.governance.live_root import release_id_here
    rel = release_id_here()
    arm = read_arm(arm_path)
    may_live, why = arm_decision(arm, release_id=rel)
    run = runner or (lambda argv: subprocess.run(argv, capture_output=True, text=True, cwd=str(REPO)))
    row = {"on": on, "release": rel, "armed": bool(arm.get("armed")), "arm": why}
    try:
        dry = run(probe_argv(on, live=False))
        row["validate_only_exit"] = getattr(dry, "returncode", None)
        row["validate_only_tail"] = (getattr(dry, "stdout", "") or "")[-400:]
        if getattr(dry, "returncode", 1) != 0:
            row["outcome"] = FAILED
        elif not may_live:
            row["outcome"] = UNARMED if not arm.get("armed") else REFUSED
        else:
            live = run(probe_argv(on, live=True))
            row["live_exit"] = getattr(live, "returncode", None)
            row["live_tail"] = (getattr(live, "stdout", "") or "")[-400:]
            row["outcome"] = LIVE_SENT if getattr(live, "returncode", 1) == 0 else FAILED
            row["record"] = "data/tester/probe_gbp10_result.json; data/tester/live_orders.jsonl"
    except Exception as exc:                               # noqa: BLE001 - the row says so
        row["outcome"] = FAILED
        row["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    p = pathlib.Path(runs_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return row


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on", required=True)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=7 * 86400)
    ap.add_argument("--max-cycles", type=int, default=0)
    a = ap.parse_args(argv)
    cycles = 0
    on = a.on
    while True:
        row = run_once(on)
        print(f"weekly probe {on}: {row['outcome']} ({row['arm']}); release {row['release']}", flush=True)
        cycles += 1
        if not a.continuous or (a.max_cycles and cycles >= a.max_cycles):
            return 0 if row["outcome"] != FAILED else 1
        time.sleep(a.interval_seconds)
        on = dt.date.today().isoformat()               # the one clock read per cycle, at the edge


if __name__ == "__main__":
    sys.exit(main())
