"""Void the IBKR fill-capture runs the venue never served (F72 / CL-530,
R-CL530-1, provisional). Dry run by default; `--write` APPENDS.

Until 2026-11-11 the IBKR fetcher could not fail (its provider answered a 401
or a 500 with an empty list), so every IBKR run read OK. The run record is
append-only and is never rewritten: this tool appends one VOID per refuted
run to the void record beside it (`connectors/fill_capture.py`
`VOIDS_NAME`), which `fill_capture.read_runs` applies for every reader.

THE EVIDENCE IS THE VENUE'S OWN WORD, PER RUN. The local Client Portal
gateway logs every proxied call with its status, in UTC, e.g.

    00:52:47.035 INFO ... BaseServiceProxy : -> GET /v1/api/iserver/account/trades?days=7,401|190ms

A run is matched to the FIRST trades call in its day's log inside
[captured_at - MATCH_SLACK_S, captured_at + MATCH_WINDOW_S]. A non-200 answer voids it and the
void carries that status, the call's time and the log file's name. A 200 keeps
it. A run with no matching line (the log rotated away, or another day's file
is missing) is UNMATCHED and is NEVER voided: silence is not evidence (R4
clause b). Re-running is idempotent: a run already voided is skipped.

MATCH_WINDOW_S = 120 s — derived from data: on 2026-11-06 every capture
instant met its trades call within 1 s (14:52:03Z -> 14:52:04); 120 s leaves
room for a slow first request without reaching the next hour's call.
MATCH_SLACK_S = 5 s — derived from data: the gateway's line can PRECEDE the
run's instant (2026-10-22 01:32:43.906 against 01:32:44Z: the two processes'
clocks differ by under a second, and both truncate); the next hourly call is
3,600 s away, so 5 s cannot reach it.

Usage:
    py -3.14 tools/capture_voids.py [--log-dir DIR] [--runs PATH] [--write]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.connectors import fill_capture as fc  # noqa: E402

MATCH_WINDOW_S = 120
MATCH_SLACK_S = 5
DEFAULT_LOG_DIR = Path.home() / "Downloads" / "clientportal.gw" / "logs"
TRADES_LINE = re.compile(
    r"^(\d\d:\d\d:\d\d)\.\d+ .*-> GET /v1/api/iserver/account/trades[^,]*,(\d{3})\|")


def parse_log(text: str, day: str) -> List[Tuple[str, int]]:
    """[(ISO UTC instant, status)] for every trades call in one day's log."""
    out = []
    for line in text.splitlines():
        m = TRADES_LINE.match(line)
        if m:
            out.append((f"{day}T{m.group(1)}Z", int(m.group(2))))
    return out


def _dt(iso: str) -> datetime:
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def match(runs: Sequence[Mapping], calls_by_day: Mapping[str, Sequence[Tuple[str, int]]],
          *, already: Sequence[Mapping] = (), window_s: int = MATCH_WINDOW_S,
          slack_s: int = MATCH_SLACK_S) -> dict:
    """Pure. {'void': [rows], 'kept': n, 'unmatched': [captured_at], 'skipped': n}."""
    done = {str(v.get("captured_at")) for v in already
            if str(v.get("venue", "")).lower() == "ibkr"}
    voids, unmatched, kept, skipped = [], [], 0, 0
    for r in runs:
        if str(r.get("venue", "")).lower() != "ibkr" or r.get("status") != fc.OK:
            continue
        at = str(r.get("captured_at", ""))
        if at in done:
            skipped += 1
            continue
        day = at[:10]
        if day not in calls_by_day:
            unmatched.append(at)
            continue
        t0 = _dt(at)
        hit = next(((t, st) for t, st in calls_by_day[day]
                    if t0 - timedelta(seconds=slack_s) <= _dt(t) <= t0 + timedelta(seconds=window_s)),
                   None)
        if hit is None:
            unmatched.append(at)
        elif hit[1] == 200:
            kept += 1
        else:
            voids.append({"venue": "ibkr", "captured_at": at, "gateway_status": hit[1],
                          "gateway_at": hit[0], "evidence": f"gw.{day}.log",
                          "voided_by": "CL-530", "rule": "R-CL530-1"})
    return {"void": voids, "kept": kept, "unmatched": unmatched, "skipped": skipped}


def load_calls(log_dir: Path, days: Sequence[str]) -> Dict[str, List[Tuple[str, int]]]:
    out = {}
    for day in sorted(set(days)):
        p = Path(log_dir) / f"gw.{day}.log"
        if p.exists():
            out[day] = parse_log(p.read_text(encoding="utf-8", errors="replace"), day)
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log-dir", default=os.environ.get("IBKR_GATEWAY_LOG_DIR") or str(DEFAULT_LOG_DIR))
    ap.add_argument("--runs", default=str(REPO / "data" / "forward" / "fill_capture_runs.jsonl"))
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    runs = fc.read_rows(args.runs)
    vpath = fc.voids_path(args.runs)
    already = fc.read_rows(vpath)
    days = [str(r.get("captured_at", ""))[:10] for r in runs if r.get("venue") == "ibkr"]
    res = match(runs, load_calls(Path(args.log_dir), days), already=already)
    by_status: Dict[int, int] = {}
    for v in res["void"]:
        by_status[v["gateway_status"]] = by_status.get(v["gateway_status"], 0) + 1
    print(f"IBKR OK runs: void {len(res['void'])} {dict(sorted(by_status.items()))}, "
          f"kept (venue answered 200) {res['kept']}, unmatched {len(res['unmatched'])}, "
          f"already voided {res['skipped']}")
    if res["unmatched"]:
        print(f"  unmatched (never voided): first {res['unmatched'][0]}, last {res['unmatched'][-1]}")
    if not args.write:
        print("dry run: nothing written (pass --write to append)")
        return 0
    if res["void"]:
        vpath.parent.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.governance.locked_append import open_append
        with open_append(vpath, "a", encoding="utf-8") as fh:
            for v in res["void"]:
                fh.write(json.dumps(v, ensure_ascii=False) + "\n")
                fh.flush()
    print(f"appended {len(res['void'])} void(s) to {vpath}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
