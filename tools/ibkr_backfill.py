"""Close an IBKR fill-capture HOLE with the venue's own statement — F80 / CL-280.
Dry run by default; `--write` APPENDS (held fills, then one backfill row).

    py -3.14 tools/ibkr_backfill.py holes                    # what is open, since the grant
    py -3.14 tools/ibkr_backfill.py import STATEMENT.xml     # a Flex statement saved by hand
    py -3.14 tools/ibkr_backfill.py fetch                    # the Flex Web Service
    ... [--write] [--recorded-at ISO] [--account U...] [--runs PATH] [--held PATH]

THE STATEMENT. A Flex ACTIVITY query in IBKR's Client Portal (Performance &
Reports > Flex Queries) with the Trades section at the Executions level, and
the period set to cover the hole (up to 365 days). The Trades section must
carry **Proceeds** and **Net Cash** (F79 / CL-1434): a Flex row states the
unit of its price (pence or pounds on an LSE line) only through them
(`fill_backfill.flex_price_unit`, CL-1350), and a fill held without a unit is
refused by the venue book. Both `import` and `fetch` say, before anything is
written, how many executions state no unit. `import` reads one saved
as XML; `fetch` asks the Flex Web Service for it with the token and query id
read from the `.env` (`IBKR_FLEX_TOKEN`, `IBKR_FLEX_QUERY_ID`), never from the
command line, so the token never reaches a shell history or a log. Neither
needs the gateway login.

WHAT IS WRITTEN, each append-only and idempotent: the statement's executions
into the capture's holding file (by (venue, fill_id), so a fill the hourly
capture already holds is never held twice), then one row in
`fill_capture_backfills.jsonl` naming the window the statement covers, its
SHA-256 and its origin (a second read of the same bytes writes nothing). The
book (`testing/venue_book.py`) reads the backfill on its next reading.

The library and its rules: `adaptive_apex/connectors/fill_backfill.py`.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.connectors import fill_backfill as fb          # noqa: E402
from adaptive_apex.connectors import fill_capture as fc           # noqa: E402

TOKEN_KEY, QUERY_KEY = "IBKR_FLEX_TOKEN", "IBKR_FLEX_QUERY_ID"


def _live_forward() -> Path:
    from adaptive_apex.governance.live_root import live_root
    return live_root() / "data" / "forward"


def _account() -> str:
    """F280 / CL-1129 (R-CL1129-1 O2, addendum 1863): read from where the id is HELD (`IBKR_ACCOUNT_ID`:
    the environment, then the live tree's `.env`); the tracked config only names the variable."""
    import yaml
    from adaptive_apex.connectors import ibkr_account
    cfg = yaml.safe_load((REPO / "config" / "system.yaml").read_text(encoding="utf-8"))
    return ibkr_account.account_id((cfg or {}).get("ibkr") or {}) or ""


def open_holes(runs_path, held_path, *, as_of: str) -> list:
    """(holes, grant): the ibkr holes that still bear on the book, those
    ending on or after the grant."""
    from adaptive_apex.testing.capital_framework import limits_for
    grant = limits_for("ibkr", as_of).effective_from
    cov = fc.coverage_for("ibkr", fc.read_runs(runs_path),
                          [r for r in fc.read_rows(held_path)
                           if str(r.get("venue", "")).lower() == "ibkr"],
                          backfills=fc.read_backfills(runs_path))
    return [h for h in cov.holes if h[1][:10] >= grant], grant


def unitless_line(read) -> str:
    """The line `import` and `fetch` print about price units (F79 / CL-1434):
    how many of the statement's executions state no unit, and why that
    matters, or that every one states it. Printed in the dry run too, so an
    operator learns it before --write, not from the book's refusal after."""
    bad = [f.fill_id for f in read.fills if f.price_units_per_money_unit is None]
    if not bad:
        return f"PRICE UNIT: stated by all {len(read.fills)} execution(s)"
    return (f"PRICE UNIT NOT STATED by {len(bad)} of {len(read.fills)} execution(s) "
            f"({', '.join(bad[:5])}{', ...' if len(bad) > 5 else ''}): their proceeds and "
            "netCash are absent or do not reconcile, so the venue book will refuse them; "
            "add Proceeds and Net Cash to the Flex query's Trades section "
            "(fill_backfill.flex_price_unit, F79 / CL-1350)")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verb", choices=("holes", "import", "fetch"))
    ap.add_argument("statement", nargs="?")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--recorded-at", default=None,
                    help="the instant to record (default: now, UTC; this is an act, not a decision)")
    ap.add_argument("--account", default=None)
    ap.add_argument("--runs", default=None)
    ap.add_argument("--held", default=None)
    a = ap.parse_args(argv)
    fwd = _live_forward()
    runs = Path(a.runs) if a.runs else fwd / "fill_capture_runs.jsonl"
    held = Path(a.held) if a.held else fwd / "fills_unattributed.jsonl"
    now = a.recorded_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    holes, grant = open_holes(runs, held, as_of=now[:10])
    print("OPEN HOLES since the grant: " + ("none" if not holes else
          "; ".join(f"{h[0]} -> {h[1]}" for h in holes)))
    if a.verb == "holes":
        return 0
    if a.verb == "import":
        if not a.statement:
            ap.error("import needs the statement file")
        data, origin = Path(a.statement).read_bytes(), f"file:{Path(a.statement).name}"
    else:
        from adaptive_apex import secret_env
        token, query = secret_env.get(TOKEN_KEY), secret_env.get(QUERY_KEY)
        if not token or not query:
            print(f"REFUSED: {TOKEN_KEY} and {QUERY_KEY} must both be set in the .env "
                  "(a Flex token from Client Portal > Settings > Flex Web Service)")
            return 2
        try:
            data = fb.fetch_flex(token, query)
        except fb.FlexError as exc:
            print(f"REFUSED: {exc}")
            return 2
        origin = f"flex_web_service:{query}"
    try:
        read = fb.parse_flex(data, account_id=a.account or _account())
    except fb.StatementRefused as exc:
        print(f"REFUSED: {exc}")
        return 2
    left = fb.subtract("ibkr", holes, [{"venue": "ibkr", "window_from": read.window_from,
                                        "window_to": read.window_to}])
    left = [h for h in left if h[1][:10] >= grant]
    print(f"STATEMENT {read.statement_from}..{read.statement_to} covers "
          f"{read.window_from} -> {read.window_to}; {len(read.fills)} execution(s); "
          f"sha256 {read.sha256[:12]}")
    print(unitless_line(read))
    print("LEFT OPEN after it: " + ("none" if not left else
          "; ".join(f"{h[0]} -> {h[1]}" for h in left)))
    if not a.write:
        print("DRY RUN: nothing written; re-run with --write")
        return 0
    n = fb.hold(held, read, captured_on=now[:10])
    row = fb.backfill_row(read, recorded_at=now, origin=origin, n_held_new=n)
    wrote = fb.append_backfill(fb.backfills_path(runs), row)
    print(json.dumps({"held_new": n, "backfill_written": wrote}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
