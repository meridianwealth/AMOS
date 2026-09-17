"""Read the IBKR account id and an instrument's conid FROM THE LIVE SESSION
and write them into config/system.yaml's ibkr block — never hand-typed.

Addendum 291 (2026-09-17): the SGLN probe's config is read, not written.
Nothing here places an order. Refuses while the session is not
authenticated, refuses an ambiguous contract match, and prints exactly
what it wrote so the operator can see it before the dry run.

Usage:
    python scripts/ibkr_probe_prepare.py --symbol SGLN --exchange LSE
"""

from __future__ import annotations

import argparse
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import requests                                               # noqa: E402
import yaml                                                   # noqa: E402

CFG = REPO / "config" / "system.yaml"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--symbol", default="SGLN")
    ap.add_argument("--exchange", default="LSE",
                    help="listing exchange the ruling names (LSE for SGLN)")
    ap.add_argument("--currency", default="GBP")
    args = ap.parse_args()

    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    ib = cfg.get("ibkr") or {}
    base = (ib.get("gateway_url") or "").rstrip("/")
    if not base:
        print("no ibkr.gateway_url in config/system.yaml")
        return 2
    s = requests.Session()
    s.verify = bool(ib.get("verify_tls", False))
    s.headers["User-Agent"] = "adaptive-apex-probe-prepare"
    to = int(ib.get("timeout_s", 10))

    # 1. Session must be authenticated — the operator's login, never assumed.
    r = s.post(f"{base}/v1/api/iserver/auth/status", timeout=to)
    if r.status_code != 200 or not r.json().get("authenticated"):
        print(f"session NOT authenticated (http {r.status_code}); log in at "
              f"{base} first. Nothing written.")
        return 1
    print("session       : authenticated")

    # 2. Account id from the session, not from anyone's memory.
    r = s.get(f"{base}/v1/api/iserver/accounts", timeout=to)
    r.raise_for_status()
    accts = r.json().get("accounts") or []
    if len(accts) != 1:
        print(f"expected exactly one account, got {accts!r}; refusing to "
              "guess. Nothing written.")
        return 1
    account_id = accts[0]
    print(f"account       : {account_id[:2]}…{account_id[-2:]} (masked here, "
          "written in full to config)")

    # 3. Contract id: the listing on the exchange the ruling names, in the
    #    ruling's currency — an ambiguous match is a refusal, not a pick.
    r = s.get(f"{base}/v1/api/iserver/secdef/search",
              params={"symbol": args.symbol, "secType": "STK"}, timeout=to)
    r.raise_for_status()
    hits = r.json() if isinstance(r.json(), list) else []
    cands = []
    for h in hits:
        desc = str(h.get("description") or "")
        conid = h.get("conid")
        sections = h.get("sections") or []
        exch_ok = (args.exchange.upper() in desc.upper()
                   or any(args.exchange.upper() in str(sec.get("exchange", "")).upper()
                          for sec in sections))
        if conid and exch_ok:
            cands.append((str(conid), desc, h.get("companyName")))
    if len(cands) != 1:
        print(f"contract lookup for {args.symbol} on {args.exchange}: "
              f"{len(cands)} candidate(s) — {cands or hits[:5]!r}. "
              "Refusing to guess. Nothing written.")
        return 1
    conid, desc, name = cands[0]
    # Confirm the currency from the contract's own definition.
    r = s.get(f"{base}/v1/api/iserver/contract/{conid}/info", timeout=to)
    info = r.json() if r.status_code == 200 else {}
    ccy = str(info.get("currency") or "")
    if ccy and ccy.upper() != args.currency.upper():
        print(f"contract {conid} ({name}) is quoted in {ccy}, not "
              f"{args.currency}; refusing. Nothing written.")
        return 1
    print(f"contract      : {args.symbol} conid {conid} — {name} [{desc}] "
          f"currency {ccy or 'unconfirmed'}")

    # 4. Write, and say so.
    ib["account_id"] = account_id
    ib.setdefault("symbol_to_conid", {})[args.symbol] = conid
    cfg["ibkr"] = ib
    CFG.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True),
                   encoding="utf-8")
    print(f"written       : config/system.yaml ibkr.account_id and "
          f"ibkr.symbol_to_conid[{args.symbol}]={conid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
