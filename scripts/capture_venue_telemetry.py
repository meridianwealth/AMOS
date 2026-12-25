"""Capture fills from the connected venues into the Phase 6 seam. Read-only.

Usage:
    python scripts/capture_venue_telemetry.py --captured-on 2026-10-15
    python scripts/capture_venue_telemetry.py --captured-on 2026-10-15 --continuous --interval-seconds 3600

Attempts Kraken (TradesHistory, paged from the newest held instant) and IBKR
(local gateway, the venue's 7-day maximum) with the estate's own credential
names; a venue that cannot be reached is RECORDED, not retried into.
Attributed fills become `kind: REAL` telemetry; unattributed fills are HELD
as evidence. Credentials are never printed.

F72 / CL-227 (2026-10-15): this is the standing loop `fill_capture` under
`scripts/daemon_manager.py`. Every cycle writes ONE RUN RECORD per venue to
`data/forward/fill_capture_runs.jsonl` (`connectors/fill_capture.py`), and
that record — not the fills — is what `testing/venue_book.py` reads as the
venue's coverage: a cycle that ran and found nothing still covers its hour;
a cycle that could not reach the venue covers nothing. Under `--continuous`
the date and the instant are read from the clock once per cycle at the I/O
boundary (orchestration, the manager's own pattern), never inside a rule.

F72 / CL-530 (2026-11-11): the IBKR read now RAISES on a refused answer, so
a logged-out gateway records UNREACHABLE (`NotAuthenticated`) and covers
nothing. Each cycle, and every `KEEPALIVE_S` between cycles, the loop reads
the gateway's own session word (`/iserver/auth/status`), records it to
`data/forward/ibkr_session.jsonl` on a change and at least hourly
(`connectors/ibkr_session.py`), and tickles ONLY while that word is
AUTHENTICATED, so a login lasts instead of dying minutes after its browser
page closes. The alert rule `ibkr_session` reads that record and tells the
owner, in words, when the gateway needs him. It never logs in, never
re-initialises a brokerage session (that can displace his other IBKR
session), and never reads a tickle's answer as health.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import pathlib
import sys
import time as _time
from typing import Optional

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex import secret_env                                   # noqa: E402
from adaptive_apex.connectors import fill_capture as fc                # noqa: E402
from adaptive_apex.connectors import ibkr_session as ibs              # noqa: E402
from adaptive_apex.connectors.venue_telemetry import (                 # noqa: E402
    attribute_fill, fetch_ibkr_fills, fetch_kraken_fills,
    fill_to_telemetry_row, hold_unattributed, read_journal_index)

REPO = pathlib.Path(__file__).resolve().parents[1]
TELEMETRY = REPO / "data" / "forward" / "telemetry.jsonl"
HOLDING = REPO / "data" / "forward" / "fills_unattributed.jsonl"
RUNS = REPO / "data" / "forward" / "fill_capture_runs.jsonl"
SESSION = REPO / ibs.SESSION_REL

KRAKEN_KEYS = ("KRAKEN_API_KEY", "KRAKEN_API_SECRET")


def _fetchers() -> tuple:
    """(fetchers, credentials_present) — the venue calls, each taking the
    window start; nothing here is invoked until `capture_once` asks."""
    key = secret_env.get("KRAKEN_API_KEY") or ""
    secret = secret_env.get("KRAKEN_API_SECRET") or ""

    def kraken(start):
        return fetch_kraken_fills(api_key=key, api_secret=secret, start=start)

    def ibkr(_start):
        from adaptive_apex.connectors.ibkr_state_provider import (
            IBKRStateConfig, IBKRStateProvider)
        provider = IBKRStateProvider(IBKRStateConfig(gateway_url=_gateway()))
        return fetch_ibkr_fills(provider)

    present = {"kraken": not secret_env.absent(KRAKEN_KEYS),
               "ibkr": True}            # the gateway login IS the credential
    return {"kraken": kraken, "ibkr": ibkr}, present


def _gateway() -> str:
    return secret_env.get("IBKR_GATEWAY_URL") or "https://localhost:5000"


def _http():
    import requests
    s = requests.Session()
    s.verify = False          # the local gateway's self-signed certificate
    return s


def session_poll(observed_at: str, *, http=None, base: Optional[str] = None,
                 path=SESSION, keepalive: bool = True) -> "ibs.SessionReading":
    """Read the gateway's session word, record it when due, and tickle only
    while it reads AUTHENTICATED. Never raises."""
    http = http or _http()
    base = base or _gateway()
    reading = ibs.read_session(http, base, observed_at=observed_at)
    try:
        ibs.note(path, reading)
    except OSError as exc:                   # the record is not the venue
        print(f"[fill_capture] ibkr session record not written: {type(exc).__name__}", flush=True)
    if keepalive and reading.state == ibs.AUTHENTICATED:
        ibs.tickle(http, base)
    return reading


def wait_with_keepalive(seconds: float, *, now_iso, sleep=_time.sleep,
                        step: float = ibs.KEEPALIVE_S, poll=session_poll) -> int:
    """Wait `seconds`, polling the gateway's session every `step`. Returns
    the number of polls. A poll failure never ends the wait."""
    polls, left = 0, float(seconds)
    while left > 0:
        nap = min(step, left)
        sleep(nap)
        left -= nap
        try:
            poll(now_iso())
        except Exception as exc:
            print(f"[fill_capture] session poll failed: {type(exc).__name__}", flush=True)
        polls += 1
    return polls


def journal_attributor(journal=None):
    """The cycle's attributor (CL-538): a fill whose venue ref is the 32-hex
    id a runner sent attributes through the live order journal, read once per
    cycle, read-only. `journal` defaults to the money path's live journal, the
    one T2 and the bar loop write (CL-524). An unreadable journal attributes
    nothing beyond a literal tag and never stops the cycle."""
    try:
        if journal is None:
            from adaptive_apex.runtime import money_path
            journal = money_path.paths("live").journal
        index = read_journal_index(journal)
    except Exception as exc:                 # the journal is not the venue
        print(f"[fill_capture] order journal not read: {type(exc).__name__}", flush=True)
        index = None
    if index is not None and index.unreadable_lines:
        print(f"[fill_capture] order journal: {index.unreadable_lines} unreadable line(s) "
              "skipped", flush=True)

    def attribute(fill):
        return attribute_fill(fill, journal=index)
    return attribute


def one_cycle(captured_on: str, captured_at: str, *, holding=HOLDING,
              telemetry=TELEMETRY, runs=RUNS, fetchers=None, present=None) -> list:
    if fetchers is None:
        fetchers, present = _fetchers()
    recs = fc.capture_once(
        captured_on=captured_on, captured_at=captured_at, fetchers=fetchers,
        credentials_present=present or {}, holding_path=holding,
        telemetry_path=telemetry, runs_path=runs, attribute=journal_attributor(),
        to_telemetry_row=fill_to_telemetry_row, hold=hold_unattributed)
    print(f"venue telemetry capture (read-only) {captured_at}")
    for r in recs:
        if r.status == fc.OK:
            print(f"  {r.venue}: OK — {r.n_read} fill(s) read, {r.n_held_new} newly held, "
                  f"{r.n_attributed} attributed -> telemetry"
                  + (f" (from {r.window_start})" if r.window_start else ""))
        elif r.status == fc.NO_CREDENTIALS:
            print(f"  {r.venue}: NO_CREDENTIALS — {'/'.join(KRAKEN_KEYS)} not in the "
                  "environment or .env; the venue was not asked")
        else:
            hint = ""
            if r.venue == "ibkr":
                hint = (" (the gateway needs a login)" if r.error == "NotAuthenticated"
                        else " (is the local gateway running?)")
            print(f"  {r.venue}: UNREACHABLE — {r.error}{hint}")
    held_total = sum(r.n_read for r in recs if r.status == fc.OK)
    attributed = sum(r.n_attributed for r in recs)
    if held_total and not attributed:
        print("  NOTE: every fill is unattributed — nothing the loop has spawned has "
              "traded yet, so holding them all is the correct outcome, not a failure.")
    return recs


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--captured-on", required=True)
    ap.add_argument("--captured-at", default=None,
                    help="ISO UTC instant (tests); default: the clock, read once here")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=3600)
    args = ap.parse_args(argv)

    def now_iso() -> str:
        return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    captured_on = args.captured_on
    captured_at = args.captured_at or now_iso()
    if not args.continuous:
        one_cycle(captured_on, captured_at)
        return 0
    while True:
        reading = None
        try:
            reading = session_poll(captured_at)
        except Exception as exc:                        # the loop outlives a poll
            print(f"[fill_capture] session poll failed: {type(exc).__name__}", flush=True)
        # F85 / CL-286: on an authenticated US session day, read the US quote's
        # grade once (connectors/ibkr_entitlement.py). Never raises.
        if reading is not None:
            try:
                from adaptive_apex.connectors import ibkr_entitlement as ibe
                row = ibe.maybe_probe(_http(), _gateway(), REPO / ibe.RECORD_REL,
                                      observed_at=captured_at, session_state=reading.state)
                if row is not None:
                    print(f"[fill_capture] us entitlement probe: {row['verdict']} "
                          f"({row['grade'] or 'no grade'})", flush=True)
            except Exception as exc:                    # the loop outlives the probe
                print(f"[fill_capture] us entitlement probe failed: {type(exc).__name__}",
                      flush=True)
        try:
            one_cycle(captured_on, captured_at)
        except Exception as exc:                        # the loop outlives a cycle
            print(f"[fill_capture] cycle {captured_on} failed: {type(exc).__name__}",
                  flush=True)
        print(f"[fill_capture] cycle {captured_on} done", flush=True)
        wait_with_keepalive(args.interval_seconds, now_iso=now_iso)
        captured_at = now_iso()
        captured_on = captured_at[:10]


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("fill_capture", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("fill_capture")
    except Exception:
        pass
    sys.exit(main())
