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

ONCE A WEEK is read from this record, not from the sleep (2026-10-20, found
on the cutover's after-read): the loop runs a cycle at every START, so an
armed loop restarted by an adopt, a crash or a relaunch would otherwise send
a live round trip each time. `cadence_decision` sends live only when no
LIVE_SENT or LIVE_ATTEMPT row is dated within `CADENCE_DAYS`, and fails closed
on a missing or unreadable record, a malformed row, an unparseable date or a
row dated after today. A LIVE_ATTEMPT row is written BEFORE the send, so a
process that dies mid-send is still counted at the next start.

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
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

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


#: Ruling 4's cadence, "once a week" (ledger addendum 717), in days. Primary
#: source: the ruling's own words; the loop's 604800 s sleep is the same week.
CADENCE_DAYS = 7
#: Written BEFORE a live send, so a process that dies mid-send still leaves a
#: record the next start counts (a restart must never re-send on a lost row).
LIVE_ATTEMPT = "LIVE_ATTEMPT"
LIVE_KINDS = (LIVE_SENT, LIVE_ATTEMPT)


def _is_live_row(r: dict) -> bool:
    return r.get("outcome") in LIVE_KINDS or "live_exit" in r


def cadence_decision(runs_path, on: str) -> tuple:
    """(may_send_live, why): ruling 4's ONCE A WEEK, read from the probe's own
    record. The loop runs a cycle at every START, so without this every restart
    of an armed loop (an adopt, a crash, a relaunch) would send a live round
    trip. FAIL CLOSED: a missing or unreadable record, a malformed row, a date
    that does not parse, or any row dated AFTER today (a clock that went back)
    sends nothing. A present, readable record with no live row in it is the
    first send's history and may send."""
    try:
        today = dt.date.fromisoformat(str(on))
    except ValueError:
        return False, f"cadence: today's date {on!r} does not parse; nothing sent"
    p = pathlib.Path(runs_path)
    if not p.is_file():
        return False, "cadence: no run record to read the last live send from; nothing sent (fail closed)"
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return False, f"cadence: run record unreadable ({type(exc).__name__}); nothing sent"
    last = None
    for n, line in enumerate(_jsonl_rows.lines(text.splitlines()), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            return False, f"cadence: run record line {n} is not JSON; nothing sent"
        if not isinstance(r, dict):
            return False, f"cadence: run record line {n} is not an object; nothing sent"
        try:
            d = dt.date.fromisoformat(str(r.get("on")))
        except ValueError:
            return False, f"cadence: run record line {n} has no parseable date; nothing sent"
        if d > today:
            return False, f"cadence: run record line {n} is dated {d} after today {today}; nothing sent"
        if _is_live_row(r) and (last is None or d > last):
            last = d
    if last is None:
        return True, "cadence: no live send on record"
    gap = (today - last).days
    if gap < CADENCE_DAYS:
        return False, f"cadence: last live send {last}, {gap} day(s) ago, under {CADENCE_DAYS}; validate-only"
    return True, f"cadence: last live send {last}, {gap} day(s) ago"


def _append(runs_path, row: dict) -> None:
    p = pathlib.Path(runs_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def run_once(on: str, *, runner=None, arm_path=ARM, runs_path=RUNS) -> dict:
    """One cycle: the validate-only run always; the live run only when armed
    AND no live send is on record within ruling 4's week (`cadence_decision`).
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
            due, row["cadence"] = cadence_decision(runs_path, on)
            if not due:
                row["outcome"] = VALIDATED
                raise _NotDue()
            _append(runs_path, {"on": on, "release": rel, "armed": True, "arm": why,
                                "outcome": LIVE_ATTEMPT, "cadence": row["cadence"]})
            live = run(probe_argv(on, live=True))
            row["live_exit"] = getattr(live, "returncode", None)
            row["live_tail"] = (getattr(live, "stdout", "") or "")[-400:]
            row["outcome"] = LIVE_SENT if getattr(live, "returncode", 1) == 0 else FAILED
            row["record"] = "data/tester/probe_gbp10_result.json; data/tester/live_orders.jsonl"
    except _NotDue:
        pass
    except Exception as exc:                               # noqa: BLE001 - the row says so
        row["outcome"] = FAILED
        row["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    _append(runs_path, row)
    return row


class _NotDue(Exception):
    """Armed, validated, and not due under the cadence: no live send."""


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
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
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("probe_weekly", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("probe_weekly")
    except Exception:
        pass
    sys.exit(main())
