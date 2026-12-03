"""CL-401 / R-CL401-1, Hussain's condition of 2026-12-03 (relayed by amos-assistant): a basket takes only members
that share the same bar requirements on one platform (bar size, venue, session or calendar, compatible order
rules). Session A1. RESEARCH ONLY: one JSON record through the governed writer; decides nothing.

For every group the bucket verdict nominates today (the cut's members of one bucket and one asset class, which
is how `premium_stage` groups them), each member's REQUIREMENT KEY is read from the estate's own owners:
  bar size   the bar sizes the loop's data gate holds READY for it (`bg_data_gate.json`); the stage judges 1d
  platform   `research/fill_convention.venue_of_symbol` (the venue its orders go to)
  session    `series/series_clock.close_rule` (the ruled close that ends its day: a session calendar or the UTC day)
  exchange   the symbol's suffix (.US, .LSE, .CC, .FOREX), and its quote currency
  order      crypto: Kraken's cached asset pairs (`data/cache/kraken_asset_pairs.json`): listed and online with a
             USD quote, `ordermin` (base units), `costmin` (USD), `lot_decimals`; equity: NO per-instrument lot rule
             is stored anywhere in the estate (`runtime/sizing.py` takes `lot_size` as an input), so one share is
             taken as the lot, chosen a priori and stated
The key is (bar size 1d ready, platform, session, exchange, quote currency, order-rule class). Then the three
options Hussain named, per group, on the RAW cut and on the gate-ready members of step 1:
  REFUSE   the group is refused if it carries more than one key
  SPLIT    one basket per key with at least MIN_BUCKET_MEMBERS (3) members; smaller key groups are dropped
  LARGEST  only the largest key group is kept
For each surviving basket on the gate-ready members: M21 (phase 0) net Sharpe on the development window, read
for size only (no option is chosen by it), and the smallest basket notional at which every member's 1/N slice
clears its venue minimum (crypto: max(ordermin x last price, costmin); equity: one share at the last price, in
its own currency).

Usage: py -3.14 research/measure_cl401_requirements.py --live-root PATH [--out artifacts/...json]
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
_spec = importlib.util.spec_from_file_location("s1", REPO / "research" / "measure_cl401_step1_breaks.py")
S1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S1)

from adaptive_apex.compliance.crypto_screening import KRAKEN_LEGACY_CODES  # noqa: E402
from adaptive_apex.data_vendors.routing import asset_class_of  # noqa: E402
from adaptive_apex.research.fill_convention import venue_of_symbol  # noqa: E402
from adaptive_apex.research.premium_stage import MIN_BUCKET_MEMBERS  # noqa: E402
from adaptive_apex.series.series_clock import close_rule  # noqa: E402
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS  # noqa: E402

CCY = {"US": "USD", "LSE": "GBP", "CC": "USD", "FOREX": "pair"}


def _kraken_index(pairs: dict) -> dict:
    """base coin -> its USD pair's rules, for online pairs quoted in USD."""
    out = {}
    for _, v in (pairs.get("result") or {}).items():
        if v.get("quote") not in ("ZUSD", "USD") or v.get("status") != "online":
            continue
        # the pair's altname ("LTCUSD", "XBTUSD") names the coin; its `base` carries Kraken's legacy X/Z prefix
        # ("XLTC"), which a first run of this script read as a different coin and called 7 coins unlisted
        alt = str(v.get("altname") or "")
        if not alt.endswith("USD"):
            continue
        base = alt[:-3]
        base = KRAKEN_LEGACY_CODES.get(base, base)
        out[base] = {"ordermin": float(v.get("ordermin") or 0), "costmin": float(v.get("costmin") or 0),
                     "lot_decimals": int(v.get("lot_decimals") or 0)}
    return out


def key_of(sym: str, gate: dict, kraken: dict) -> tuple:
    suf = sym.rsplit(".", 1)[-1] if "." in sym else "?"
    ready = sorted({k.split("@")[1] for k, v in gate.items() if k.startswith(f"{sym}@") and v.get("ready")})
    if suf == "CC":
        coin = sym.split("-")[0]
        order = "kraken USD pair" if coin in kraken else "NOT ON KRAKEN (USD, online)"
    elif suf in ("US", "LSE"):
        order = "one share (no stored lot rule)"
    else:
        order = "unread"
    return ("1d" if "1d" in ready else "1d NOT READY", venue_of_symbol(sym) or "none", close_rule(sym), suf,
            CCY.get(suf, "?"), order)


def _options(members: list, keyf) -> dict:
    by = collections.defaultdict(list)
    for m in members:
        by[keyf(m)].append(m)
    sizes = sorted(((len(v), k) for k, v in by.items()), reverse=True)
    split = [k for n, k in sizes if n >= MIN_BUCKET_MEMBERS]
    return {"n_members": len(members), "n_keys": len(by),
            "keys": [{"key": list(k), "n": n, "members": sorted(by[k])[:6] + (["..."] if n > 6 else [])}
                     for n, k in sizes],
            "REFUSE": {"refused": len(by) > 1},
            "SPLIT": {"baskets": len(split), "members_kept": sum(len(by[k]) for k in split),
                      "members_dropped": len(members) - sum(len(by[k]) for k in split)},
            "LARGEST": {"members_kept": sizes[0][0] if sizes else 0,
                        "members_dropped": len(members) - (sizes[0][0] if sizes else 0)}}, by, split, sizes


def measure(live_root: pathlib.Path) -> dict:
    cut = json.loads((live_root / "data/prospecting/bucket_cut_v1.json").read_text(encoding="utf-8"))
    gate = json.loads((live_root / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))["records"]
    pairs = json.loads((live_root / "data/cache/kraken_asset_pairs.json").read_text(encoding="utf-8"))
    kraken = _kraken_index(pairs)
    keyf = lambda s: key_of(s, gate, kraken)  # noqa: E731
    raw = collections.defaultdict(list)
    for sym, b in sorted(cut["bucket_of"].items()):
        raw[(b, asset_class_of(sym))].append(sym)
    rec = {"cut_version": cut.get("version"), "kraken_pairs_fetched_on": pairs.get("_fetched_on"),
           "min_bucket_members": MIN_BUCKET_MEMBERS, "raw": {}, "gate_ready": {}}
    for (b, cls), syms in sorted(raw.items()):
        rec["raw"][f"{b}:{cls}"] = _options(syms, keyf)[0]
    for (b, cls), g in S1.groups_for(live_root).items():
        mem, S = g["mem"], g["S"]
        opt, by, split, sizes = _options(mem, keyf)
        side, ann = SIDE_COST_BY_CLASS[cls], S1.M.ANNUAL[cls]
        idx = {m: i for i, m in enumerate(mem)}
        prices = {m: S1.M._series(live_root / "data/cache", m) for m in mem}
        last = {m: prices[m][max(prices[m])] for m in mem}

        def basket(ms):
            sub = S[[idx[m] for m in ms]]
            sh = S1._sharpe(S1._m21_phase(sub, side, 0)[0], ann)
            if cls == "crypto":
                need = [max(kraken.get(m.split("-")[0], {}).get("ordermin", float("nan")) * last[m],
                            kraken.get(m.split("-")[0], {}).get("costmin", float("nan"))) for m in ms]
            else:
                need = [last[m] for m in ms]
            unread = sum(1 for x in need if x != x)          # NaN: no venue rule for that member
            return {"n": len(ms), "M21_sharpe_dev": sh, "members_without_a_venue_rule": unread,
                    "min_notional_all_slices_clear": None if unread else len(ms) * max(need)}
        opt["whole"] = basket(mem)
        opt["SPLIT"]["each"] = [{"key": list(k), **basket(by[k])} for k in split]
        opt["LARGEST"]["basket"] = {"key": list(sizes[0][1]), **basket(by[sizes[0][1]])}
        rec["gate_ready"][f"{b}:{cls}"] = opt
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    text = json.dumps(measure(pathlib.Path(a.live_root)), indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
