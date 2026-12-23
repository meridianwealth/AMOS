"""Read the IBKR account id and an instrument's conid FROM THE LIVE SESSION
and record them — never hand-typed. Since F280 / CL-1129 (R-CL1129-1 O2,
ledger addendum 1863) the account id goes to IBKR_ACCOUNT_ID in the live
tree's untracked .env and only the conid to config/system.yaml's ibkr block;
`--from-commit REV` moves the id a tracked config carried at REV.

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


def record_probe_values(cfg_path, account_id: str, symbol: str,
                        conid: str, *, env_path=None) -> str:
    """Write the two values the probe read from the live session into the
    config's `ibkr` block, and NOTHING else in the file.

    CL-102 (F22, 2026-10-09): this was `cfg_path.write_text(yaml.safe_dump(
    cfg))`, which kept every value and deleted every comment — 262 lines to
    77 and 170 comment lines to 0 on 2026-10-05, the governance block that
    says editing this file cannot grant authority among them. YAML 1.2.2
    §3.2.3.3 makes any load-then-dump round trip lossy by design, so the
    write is now an in-place scalar edit that proves the parse and every
    untouched line and refuses rather than writes
    (`adaptive_apex/governance/yaml_scalar_edit.py`).

    F280 / CL-1129 (R-CL1129-1 O2, RULED by Hussain 2026-12-22, ledger addendum 1863): the account id is
    written to its UNTRACKED home (`IBKR_ACCOUNT_ID` in the live tree's `.env`, or `env_path`), never into the
    tracked config, which is mirrored in public; only the conid goes to the config."""
    from adaptive_apex.governance.yaml_scalar_edit import write_scalars
    out = write_scalars(cfg_path, {          # first: a refused config edit writes nothing at all
        ("ibkr", "symbol_to_conid", str(symbol)): str(conid),
    })
    write_account(account_id, env_path=env_path)
    return out


def write_account(account_id: str, *, env_path=None) -> int:
    """F280 / CL-1129 O2: the id into `IBKR_ACCOUNT_ID` of `.env` (default the live tree's). Length returned;
    the value is never printed."""
    from adaptive_apex import secret_env
    from adaptive_apex.connectors.ibkr_account import ACCOUNT_ENV
    return secret_env.set_value(ACCOUNT_ENV, str(account_id), path=env_path)


def account_from_commit(repo, rev: str):
    """F280 / CL-1129 O2: the id the TRACKED config carried at `rev` (`git show REV:config/system.yaml`, read
    in memory, never written to disk or printed), so the value that sat in the config before O2 moves to its
    home without a gateway login. None when that commit's config carries none."""
    import subprocess
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:config/system.yaml"],
                       capture_output=True, text=True, encoding="utf-8", env=git_env.scrubbed())
    if r.returncode != 0:
        raise ValueError(f"git show {rev}:config/system.yaml failed (exit {r.returncode})")
    v = ((yaml.safe_load(r.stdout) or {}).get("ibkr") or {}).get("account_id")
    return str(v).strip() if v is not None and str(v).strip() else None


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--symbol", default="SGLN")
    ap.add_argument("--exchange", default="LSE",
                    help="listing exchange the ruling names (LSE for SGLN)")
    ap.add_argument("--currency", default="GBP")
    ap.add_argument("--from-commit", metavar="REV", default=None,
                    help="F280 / CL-1129 O2: move the account id the tracked config carried at REV into "
                         "IBKR_ACCOUNT_ID of the live tree's .env, and do nothing else (no gateway call)")
    args = ap.parse_args()

    if args.from_commit:
        from adaptive_apex.connectors.ibkr_account import masked
        v = account_from_commit(REPO, args.from_commit)
        if not v:
            print(f"config/system.yaml at {args.from_commit} carries no ibkr.account_id. Nothing written.")
            return 1
        n = write_account(v)
        print(f"written       : IBKR_ACCOUNT_ID ({masked(v)}, {n} characters) into the live tree's .env; "
              "the tracked config is not touched")
        return 0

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
        print(f"expected exactly one account, got {len(accts)} (ids withheld, "
              "F280 / CL-1129); refusing to guess. Nothing written.")
        return 1
    account_id = accts[0]
    print(f"account       : {account_id[:2]}…{account_id[-2:]} (masked here, "
          "written in full to IBKR_ACCOUNT_ID in the live tree's .env, never the config)")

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

    # 4. Write, and say so — the two values only; every comment stays (CL-102).
    from adaptive_apex.governance.yaml_scalar_edit import EditRefused
    try:
        record_probe_values(CFG, account_id, args.symbol, conid)
    except EditRefused as exc:
        print(f"config/system.yaml could not be edited provably ({exc}); "
              "set the two values by hand. Nothing written.")
        return 1
    print(f"written       : IBKR_ACCOUNT_ID in the live tree's .env and "
          f"config/system.yaml ibkr.symbol_to_conid[{args.symbol}]={conid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
