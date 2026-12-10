"""CL-1346 measurement leg, step 2: rebuild each population row's door series.

PROXY of the judge path (scripts/loop_background.py judge_survivor, lines
~2789-3060), read-only:
  * series: market_data.get_bars with CACHE (and split_records.SPLITS_DIR)
    pointed at research/cl1346_runs/cache_copy (copies of the live cache files
    for these instruments, taken 2026-12-10), network refused. Cut to the
    row's data.consumed span (bars with date[:10] <= consumed.last, last
    consumed.bars of them) and its consumed-rows digest compared to the row's.
    Not reproduced: trusted-prefix cut, first-block neutralise, print repair
    (they are what the digest check catches).
  * labels: every post-warmup date, keeping the last (dev n + holdout n) of
    them (the regime labeller's own dates are not rebuilt; the row's
    development.n and holdout.n are the judge's counts).
  * station: station_doors.build over the row's judged_object members, cost =
    judged_object.cost as a PROPORTIONAL charge (16 rows were registry-charged
    at the judge), fills=None (NEXT CLOSE; the judge used the row's
    fill_convention.judged_under).
  * door series: fold_refit.refit_reading with the row's purge/embargo and the
    row's own stored per-fold `selected` flags replayed in order (the fold
    selector is not re-run), i.e. the refit OOS bars plus the holdout.
Outputs rebuilt.json (per row: series, moments, door_p rebuilt vs stored,
artefact flags). Deterministic; no RNG.
"""
import hashlib
import json
import math
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
md.CACHE = HERE / "cache_copy"
from adaptive_apex.data_vendors import split_records as _spr  # noqa: E402
_spr.SPLITS_DIR = md.CACHE / "splits"
import urllib.request  # noqa: E402


def _no_net(*a, **k):
    raise RuntimeError("network refused by p2_rebuild (read-only measurement)")


urllib.request.urlopen = _no_net

import run_specifications as rs  # noqa: E402
from adaptive_apex.research import station_doors as sd  # noqa: E402
from adaptive_apex.research import fold_refit as fr  # noqa: E402
from adaptive_apex.research.batch_control import door_p as door_p_fn  # noqa: E402
from adaptive_apex.series.fingerprint import fingerprint_rows  # noqa: E402


def moments(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / n
    if v <= 0:
        return 0.0, 3.0
    s = math.sqrt(v)
    sk = sum(((x - m) / s) ** 3 for x in xs) / n
    ku = sum(((x - m) / s) ** 4 for x in xs) / n
    return sk, ku


def sharpe(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m / math.sqrt(v) if v > 0 else 0.0


def parse_member(k):
    out = {}
    for part in k.split(","):
        a, b = part.split("=", 1)
        try:
            v = int(b)
        except ValueError:
            try:
                v = float(b)
            except ValueError:
                v = b
        out[a] = v
    return out


def rebuild_row(r):
    rec = {k: r[k] for k in ("strategy_id", "instrument", "interval", "family",
                             "judged_on", "door_p", "observations", "oos_bars",
                             "holdout_bars", "sharpe_per_bar")}
    rec["stored_holdout_kurt"] = r["holdout"].get("kurtosis")
    rec["stored_holdout_skew"] = r["holdout"].get("skewness")
    rec["charge_kind"] = (r["judged_object"].get("charge") or {}).get("kind")
    rec["judged_under"] = (r["fill_convention"] or {}).get("judged_under")
    try:
        cons = r["data"]["consumed"]
        series = md.get_bars({"symbol": r["instrument"]}, interval=r["interval"],
                             fetched_on=r["judged_on"][:10])
        series = [(d, float(v)) for d, v in series if str(d)[:10] <= cons["last"]]
        series = series[-cons["bars"]:]
        fp = fingerprint_rows(series)
        rec["series_bars"] = len(series)
        rec["series_first_ok"] = str(series[0][0])[:10] == cons["first"]
        rec["digest_match"] = fp.digest.startswith(cons["digest"])
        dev_n_st = r["development"]["n"]
        hold_n_st = r["holdout"]["n"]
        post = [series[i][0] for i in range(rs.WARMUP, len(series))]
        labels = {d: "x" for d in post[-(dev_n_st + hold_n_st):]}
        grid = [parse_member(m) for m in r["judged_object"]["members"]]
        sb = sd.build(series, rs.SINGLE[r["family"]], grid,
                      cost=r["judged_object"]["cost"], labels=labels,
                      warmup=rs.WARMUP, registered=grid, charge=None, fills=None)
        rec["dev_n_match"] = sb.dev_n == dev_n_st
        flags = [bool(f["selected"]) for f in (r["folds"] or [])]
        it = iter(flags)

        def sel(train_dates, _it=it):
            try:
                return next(_it), "replayed stored flag"
            except StopIteration:
                return False, "no stored flag"

        rr = fr.refit_reading(sb, sel, purge=r["purge"], embargo=r["embargo"])
        xs = list(rr.returns)
        rec["n_rebuilt"] = len(xs)
        rec["n_match"] = len(xs) == r["observations"]
        held = [x for _, x in sb.dated[sb.dev_n:]]
        rec["holdout_sr_rebuilt"] = sharpe(held) if len(held) > 2 else None
        rec["holdout_sr_stored"] = r["holdout"].get("sharpe")
        nc = [x for x in ((r["fill_convention"] or {}).get("readings") or [])
              if x.get("convention") == "next_close"]
        rec["holdout_sr_stored_next_close"] = nc[0].get("sharpe_bar") if nc else None
        sk, ku = moments(xs)
        sr = sharpe(xs)
        rec["sr_rebuilt"] = sr
        rec["skew_rebuilt"] = sk
        rec["kurt_rebuilt"] = ku
        rec["door_p_rebuilt"] = door_p_fn(sharpe=sr, observations=len(xs),
                                          skewness=sk, kurtosis=ku)
        rec["max_abs_bar"] = max(abs(x) for x in xs) if xs else None
        rec["zero_share"] = sum(1 for x in xs if x == 0.0) / len(xs) if xs else None
        rec["series"] = xs
        rec["ok"] = True
    except Exception as exc:  # noqa: BLE001
        rec["ok"] = False
        rec["error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    return rec


def main():
    from multiprocessing import Pool
    pop = json.loads((HERE / "population.json").read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    with Pool(12) as pool:
        res = pool.map(rebuild_row, pop, chunksize=1)

    print("rows", len(res), "rebuilt ok", sum(1 for x in res if x["ok"]),
          "elapsed_s %.1f" % (time.perf_counter() - t0))
    for x in res:
        if not x["ok"]:
            print(" FAIL", x["instrument"], x["interval"], x["family"], x["error"])
    ok = [x for x in res if x["ok"]]
    print("digest match", sum(1 for x in ok if x["digest_match"]), "of", len(ok))
    print("dev_n match", sum(1 for x in ok if x["dev_n_match"]), "of", len(ok))
    print("n match", sum(1 for x in ok if x["n_match"]), "of", len(ok))
    (HERE / "rebuilt.json").write_text(json.dumps(res), encoding="utf-8")
    b = (HERE / "rebuilt.json").read_bytes()
    print("wrote rebuilt.json sha256", hashlib.sha256(b).hexdigest())


if __name__ == "__main__":
    main()
