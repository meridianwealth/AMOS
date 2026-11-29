"""EDGE fetch: FULL daily holdings of the certified Shariah funds, into the
verification-dated snapshots the discovery reads (item 8 leg 1, addendum
306). Consumers read the snapshots; no decision path calls a vendor.

FUNDS is the record of which fund, which board, which URL — and, for the
endpoints that do NOT work today, the measured refusal, so the gap is a
named fact on disk rather than a fund nobody tried.

Writes (each only on a successful, single-date parse):
  data/cache/catalogue_spus.json            (S&P 500 Shariah via SPUS — the
                                             hand top-25 stub is preserved
                                             once as catalogue_spus.hand-
                                             <its verified_on>.json)
  data/cache/catalogue_certified_spwo.json  (S&P Developed ex-US Shariah)
  data/cache/certified_holdings_fetch_log.jsonl  (append-only: every
                                             attempt, status, row count)

Usage:
    python scripts/fetch_certified_holdings.py --fetched-on 2026-09-18
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import sys
import urllib.error
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting.certified_holdings import (   # noqa: E402
    HoldingsMisuse, parse_sp_funds_csv, to_catalogue_snapshot)

CACHE = REPO / "data" / "cache"
LOG = CACHE / "certified_holdings_fetch_log.jsonl"

#: (fund, board, url, output basename). Board attribution: the fund's
#: prospectus index (a priori). URLs measured HTTP 200 on 2026-09-18.
FUNDS = (
    ("SPUS", "S&P 500 Shariah via SPUS",
     "https://www.sp-funds.com/wp-content/uploads/data/TidalFG_Holdings_SPUS.csv",
     "catalogue_spus.json"),
    ("SPWO", "S&P Developed ex-US Shariah via SPWO",
     "https://www.sp-funds.com/wp-content/uploads/data/TidalFG_Holdings_SPWO.csv",
     "catalogue_certified_spwo.json"),
)

#: Endpoints tried and refused on 2026-09-18 — recorded so the absence of
#: these boards is a measured fact, not an untried one. Re-probe when the
#: fund's site changes; a working endpoint moves the entry into FUNDS.
DECLARED_GAPS = (
    ("ISUS", "MSCI USA Islamic via iShares ISUS",
     "https://www.ishares.com/uk/individual/en/products/251399/"
     "ishares-msci-usa-islamic-ucits-etf/1478358465952.ajax?fileType=csv",
     "HTTP 500 (2026-09-18, with and without Accept-Encoding)"),
    ("HLAL", "FTSE Shariah (Yasaar) via Wahed HLAL",
     "https://www.wahedinvest.com/hlal",
     "HTTP 403 (2026-09-18); funds.wahed.com does not resolve"),
)


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def _log(row: dict) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _preserve_hand_stub(out_path: pathlib.Path) -> None:
    """The hand-verified top-25 stub is EVIDENCE (it was what the screen
    ran on); keep it once under its own verified_on, never overwrite."""
    if not out_path.exists():
        return
    try:
        old = json.loads(out_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if "holdings" in old:            # already a fetched snapshot
        return
    keep = out_path.with_name(
        f"{out_path.stem}.hand-{old.get('verified_on', 'undated')}.json")
    if not keep.exists():
        shutil.copyfile(out_path, keep)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    args = ap.parse_args()
    rc = 0
    for fund, board, url, basename in FUNDS:
        out = CACHE / basename
        try:
            text = _get(url)
            snap = parse_sp_funds_csv(text, fund=fund, board=board)
        except (urllib.error.URLError, HoldingsMisuse, OSError) as exc:
            _log({"fetched_on": args.fetched_on, "fund": fund, "url": url,
                  "status": "REFUSED", "why": f"{type(exc).__name__}: "
                  f"{str(exc)[:200]}"})
            print(f"{fund}: REFUSED — {type(exc).__name__}: {str(exc)[:120]}")
            rc = 1
            continue
        _preserve_hand_stub(out)
        payload = to_catalogue_snapshot(snap, fetched_on=args.fetched_on,
                                        source_url=url)
        out.write_text(json.dumps(payload, indent=1, ensure_ascii=False),
                       encoding="utf-8")
        _log({"fetched_on": args.fetched_on, "fund": fund, "url": url,
              "status": "OK", "holdings_dated": snap.as_of,
              "securities": len(snap.holdings), "wrote": basename})
        print(f"{fund}: {len(snap.holdings)} securities dated {snap.as_of} "
              f"-> {basename}")
    for fund, board, url, why in DECLARED_GAPS:
        _log({"fetched_on": args.fetched_on, "fund": fund, "url": url,
              "status": "DECLARED_GAP", "why": why})
        print(f"{fund}: DECLARED GAP — {why}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
