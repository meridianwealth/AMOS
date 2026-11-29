"""MC gate — catalogue admission reads the ROW (F133 / CL-527, CL-528).

    py -3.14 scripts/mc_cl527_catalogue_admission.py [--worlds 300] [--seed N]
    py -3.14 scripts/mc_cl527_catalogue_admission.py --plant-spelling-only    # must go RED
    py -3.14 scripts/mc_cl527_catalogue_admission.py --plant-self-pair        # must go RED
    py -3.14 scripts/mc_cl527_catalogue_admission.py --plant-stale-listing    # must go RED

Each world is a planted certified-fund holdings file plus a vendor pair
catalogue and a venue listing, run through the SHIPPED `discover` and
`withdraw_refused` (never a copy). Real securities carry identifiers whose
check digits are computed by an INDEPENDENT reference implementation written
here (so the gate does not grade the validator with itself), anchored by
published identifiers (I0).

INVARIANTS
  I0  published identifiers validate (AAPL CUSIP and ISIN, BAE and ASML
      SEDOLs, IBM and AAPL FIGIs) and a wrong check digit on each refuses.
  I1  no real security row is refused (zero false refusals).
  I2  every non-security row is refused: CASH<ccy>, a bare currency code,
      blank, CASH_<ccy>, a contingent right (<cusip>CVR).
  I3  every self-pair is refused; every distinct ruled pair is admitted.
  I4  a valid-identifier row whose US spelling the venue files as an ETF,
      or does not list, is refused when the listing is as new as the
      holdings; a listing OLDER than the holdings refuses nothing.
  I5  withdrawal moves every refused discovery approval, never a protected
      one, and a second pass moves nothing.
  I6  (measured, not gated) the share of random 9-character strings that
      pass the CUSIP check digit, ~1 in 10: why the identifier rule is a
      row-type test and not an identity test, and why I4's listing witness
      exists.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.prospecting import catalogue_discovery as CD      # noqa: E402
from adaptive_apex.prospecting.screening_gate import (               # noqa: E402
    APPROVED, PENDING, ScreeningBuckets, ScreenVerdict)

R24 = {
    "red": [
        "--plant-spelling-only: holding_refusal reads nothing (the as-built "
        "behaviour, admission by spelling); must break I2",
        "--plant-self-pair: pair_refusal admits every pair; must break I3",
        "--plant-stale-listing: listing_witnesses always True; must break I4 "
        "(an older listing refuses a name listed since)",
    ],
    "green": [
        "I1 zero real securities refused across every world",
        "I2-I5 every planted non-security, self-pair, unlisted or non-equity "
        "spelling refused and withdrawn; nothing protected moved",
    ],
    "same_path": "catalogue_discovery.discover and withdraw_refused as shipped",
    "seeds": {"fixed": [20261111],
              "fresh": "--seed <an unseen integer>, recorded in the ratchet when run"},
}

ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CONSONANTS = "0123456789BCDFGHJKLMNPQRSTVWXYZ"
CCYS = ("AUD", "BRL", "CAD", "CHF", "CNY", "EUR", "HKD", "JPY", "MYR", "SAR",
        "SEK", "THB", "TWD", "GBP", "USD", "SGD", "ZAR", "MXN")


# ---- independent reference check digits (written from each standard) ----

def _v(c):
    return ALNUM.index(c)


def ref_cusip(body8):
    s = 0
    for i, c in enumerate(body8):
        v = _v(c) * (2 if i % 2 else 1)
        s += v // 10 + v % 10
    return body8 + str((10 - s % 10) % 10)


def ref_sedol(body6):
    w = (1, 3, 1, 7, 3, 9)
    s = sum(_v(c) * w[i] for i, c in enumerate(body6))
    return body6 + str((10 - s % 10) % 10)


def _luhn_digit(digits):
    # check digit appended so that the full string passes Luhn
    s = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d)
        if i % 2 == 0:
            n *= 2
            n = n // 10 + n % 10
        s += n
    return str((10 - s % 10) % 10)


def ref_isin(body11):
    return body11 + _luhn_digit("".join(str(_v(c)) for c in body11))


def ref_figi(body11):
    s = 0
    for i, c in enumerate(body11):
        v = _v(c) * (2 if i % 2 else 1)
        s += sum(int(d) for d in str(v))
    return body11 + str((10 - s % 10) % 10)


def real_identifier(rng):
    kind = rng.choice(("CUSIP", "SEDOL", "ISIN", "FIGI"))
    if kind == "CUSIP":
        return ref_cusip("".join(rng.choice(ALNUM) for _ in range(8)))
    if kind == "SEDOL":
        return ref_sedol("".join(rng.choice(CONSONANTS) for _ in range(6)))
    if kind == "ISIN":
        return ref_isin(rng.choice(("US", "GB", "JP", "DE", "KR"))
                        + "".join(rng.choice(ALNUM) for _ in range(9)))
    return ref_figi("BBG" + "".join(rng.choice(CONSONANTS) for _ in range(8)))


def non_security_row(rng, ccy):
    form = rng.randrange(5)
    ident = (f"CASH{ccy}", ccy, "", f"CASH_{ccy}",
             ref_cusip("".join(rng.choice(ALNUM) for _ in range(8))) + "CVR")[form]
    return {"ticker": ccy, "routed": ccy, "name": f"{ccy} CURRENCY",
            "cusip": ident, "weight_pct": rng.choice((0.0, -0.02, 0.01))}


def ticker(rng, taken):
    while True:
        t = "".join(rng.choice("BCDFGKLMNPQRSTVWXZ") for _ in range(rng.randint(2, 5)))
        if t not in taken and t not in CCYS:
            taken.add(t)
            return t


def write(root, rel, payload):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def one_world(rng, root):
    """Returns the counts this world contributes to each invariant."""
    taken = set()
    real = [ticker(rng, taken) for _ in range(rng.randint(5, 25))]
    etf = ticker(rng, taken)
    gone = ticker(rng, taken)
    cash = rng.sample(CCYS, rng.randint(1, 6))
    rows = [{"ticker": t, "routed": t, "name": f"{t} Corp",
             "cusip": real_identifier(rng), "weight_pct": rng.random()}
            for t in real + [etf, gone]]
    rows += [non_security_row(rng, c) for c in cash]
    verified = "2026-09-18"
    write(root, "data/cache/catalogue_certified_planted.json",
          {"board": "planted board", "verified_on": verified,
           "tickers": [r["routed"] for r in rows], "holdings": rows})
    venues = {t: {"exchange": "NYSE", "type": "Common Stock"} for t in real}
    venues[etf] = {"exchange": "NYSE", "type": "ETF"}
    for c in cash:      # a currency code that is ALSO a real listing (HKD, SAR)
        if rng.random() < 0.5:
            venues[c] = {"exchange": "NYSE", "type": "Common Stock"}
    fresh = rng.random() < 0.7
    write(root, "data/cache/catalogue_us_listing.json",
          {"fetched_on": "2026-11-06" if fresh else "2026-08-01",
           "venues": venues})
    ruled = rng.sample(CCYS, rng.randint(2, 6))
    pairs = [a + b for a in ruled for b in ruled]   # includes every self-pair
    write(root, CD.FOREX_CATALOGUE, {"fetched_on": "2026-09-09", "pairs": pairs})
    hand_pairs = [ruled[i] + ruled[i + 1] for i in range(len(ruled) - 1)]
    hand = {"forex": [{"symbol": f"{p}.FOREX",
                       "screening": "PASS-ratified-spot-conditions"}
                      for p in hand_pairs]}

    out, rep = CD.discover(hand, root=root)
    admitted = {e["symbol"] for e in out["equities_singles"]}
    fx = {e["symbol"] for e in out["forex"]}
    c = {"real": len(real), "false_refusals": sum(f"{t}.US" not in admitted for t in real),
         "nonsec": len(cash), "nonsec_admitted": sum(f"{x}.US" in admitted for x in cash),
         "self": len(ruled), "self_admitted": sum(f"{x}{x}.FOREX" in fx for x in ruled),
         "distinct_missing": 0, "witness_cases": 0, "witness_missed": 0,
         "stale_cases": 0, "stale_refused": 0}
    # distinct pairs: one orientation each, the hand pair and its mirror excluded
    seen = set(hand_pairs) | {p[3:] + p[:3] for p in hand_pairs}
    for a in ruled:
        for b in ruled:
            if a == b or a + b in seen:
                continue
            seen.add(a + b)
            seen.add(b + a)
            # discovery keeps ONE orientation (the first in sorted order)
            if f"{a}{b}.FOREX" not in fx and f"{b}{a}.FOREX" not in fx:
                c["distinct_missing"] += 1
    if fresh:
        c["witness_cases"] = 2
        c["witness_missed"] = (f"{etf}.US" in admitted) + (f"{gone}.US" in admitted)
    else:
        c["stale_cases"] = 1
        c["stale_refused"] = int(f"{gone}.US" not in admitted)
        c["witness_cases"] = 1
        c["witness_missed"] = int(f"{etf}.US" in admitted)

    # I5 — withdrawal on a register holding approvals for everything above
    b = ScreeningBuckets()
    refused = {r["symbol"] for k in ("equities_refused", "forex_refused")
               for r in rep.get(k) or ()}
    protected = {f"{real[0]}.US", next(iter(refused), "NONE")}
    for sym in refused | {f"{t}.US" for t in real}:
        b.put(ScreenVerdict(instrument=sym, venue="ibkr", bucket=APPROVED,
                            basis="catalogue discovery (addendum 231): PASS",
                            screened_on="2026-10-01", valid_until="2026-12-31"))
    moved = set(CD.withdraw_refused(b, rep, on="2026-11-11", protected=protected,
                                    valid_until="2026-12-31"))
    c["withdraw_wrong"] = len(moved ^ (refused - protected))
    c["protected_moved"] = sum(b.get(p, "ibkr") is not None
                               and b.get(p, "ibkr").bucket == PENDING for p in protected)
    c["second_pass"] = len(CD.withdraw_refused(b, rep, on="2026-11-12",
                                               protected=protected,
                                               valid_until="2026-12-31"))
    return c


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261111)
    ap.add_argument("--plant-spelling-only", action="store_true")
    ap.add_argument("--plant-self-pair", action="store_true")
    ap.add_argument("--plant-stale-listing", action="store_true")
    a = ap.parse_args()
    tag = ""
    if a.plant_spelling_only:
        CD.holding_refusal = lambda row: None
        tag = "PLANT spelling-only "
    if a.plant_self_pair:
        CD.pair_refusal = lambda pair: None
        tag = "PLANT self-pair "
    if a.plant_stale_listing:
        CD.listing_witnesses = lambda listed_on, verified_on: True
        tag = "PLANT stale-listing "
    rng = random.Random(a.seed)
    broke = []

    # I0 — published anchors, and a wrong check digit on each refuses
    anchors = {"037833100": "CUSIP", "US0378331005": "ISIN", "0263494": "SEDOL",
               "B929F46": "SEDOL", "BBG000BLNNH6": "FIGI", "BBG000B9XRY4": "FIGI"}
    for ident, kind in anchors.items():
        if CD.identifier_kind(ident) != kind:
            broke.append(f"I0 {ident} read {CD.identifier_kind(ident)}, not {kind}")
        # A wrong check digit must fail ITS OWN standard. It may still
        # satisfy another: BBG000BLNNH7 is a valid ISIN (prefix BB, Barbados)
        # by Luhn, found by the gate's first run. The identifier rule is a
        # row-type test, never an identity test (I6).
        bad = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        if CD.identifier_kind(bad) == kind:
            broke.append(f"I0 {bad} (wrong check digit) validated as {kind}")

    tot = {}
    for _ in range(a.worlds):
        with tempfile.TemporaryDirectory() as root:
            for k, v in one_world(rng, root).items():
                tot[k] = tot.get(k, 0) + v
    if tot["false_refusals"]:
        broke.append(f"I1 {tot['false_refusals']} of {tot['real']} real securities refused")
    if tot["nonsec_admitted"]:
        broke.append(f"I2 {tot['nonsec_admitted']} of {tot['nonsec']} non-security rows admitted")
    if tot["self_admitted"] or tot["distinct_missing"]:
        broke.append(f"I3 {tot['self_admitted']} of {tot['self']} self-pairs admitted, "
                     f"{tot['distinct_missing']} distinct pairs missing")
    if tot["witness_missed"] or tot["stale_refused"]:
        broke.append(f"I4 {tot['witness_missed']} of {tot['witness_cases']} ETF/unlisted "
                     f"spellings admitted; {tot['stale_refused']} of {tot['stale_cases']} "
                     "names refused on a listing older than the holdings")
    if tot["withdraw_wrong"] or tot["protected_moved"] or tot["second_pass"]:
        broke.append(f"I5 withdrawal: {tot['withdraw_wrong']} wrong, "
                     f"{tot['protected_moved']} protected moved, "
                     f"{tot['second_pass']} moved on a second pass")
    trials = 20000
    passing = sum(CD.identifier_kind("".join(rng.choice(ALNUM) for _ in range(9))) == "CUSIP"
                  for _ in range(trials))
    i6 = passing / trials

    if broke:
        print(f"MC {tag}RED — seed {a.seed}, {a.worlds} worlds: " + "; ".join(broke))
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I0 6 anchors; I1 0 of "
          f"{tot['real']} real securities refused; I2 {tot['nonsec']} non-security rows "
          f"all refused; I3 {tot['self']} self-pairs refused, every distinct pair "
          f"admitted; I4 {tot['witness_cases']} witnessed spellings refused, "
          f"{tot['stale_cases']} stale-listing names kept; I5 withdrawal exact and "
          f"idempotent; I6 {i6:.3f} of random 9-character strings pass the CUSIP "
          "check digit (a row-type test, not identity)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
