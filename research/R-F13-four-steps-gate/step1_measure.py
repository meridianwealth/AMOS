"""Step 1 (break each option ALONE on our stores) for R-CL1398-1 and R-CL1399-1 (F13, session A13, 2026-12-21).

Usage: py -3.14 research/R-F13-four-steps-gate/step1_measure.py <live repo root>

READ-ONLY. Reads data/tester/t1_state.jsonl, data/tester/registry.jsonl and data/cache/<SYM>_daily.csv
(plain open, no lock, no sidecar event) under the root given; writes nothing but stdout.
"""
import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.compliance import shortlist as sl  # noqa: E402
from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.testing import exposure_overlap as eo  # noqa: E402
from adaptive_apex.testing.g3_resolution import paper_daily_returns  # noqa: E402


def bounds_verdict(series):
    """O4 (partial identification): every unmeasured pair's rho at +1 (worst) and -1 (best)."""
    keys = sorted(series)
    n = len(keys)
    total = n * (n - 1) // 2
    pairs = list(sl._aligned_pairs(series))
    k = len(pairs)
    s = sum(r for _, _, r in pairs)
    hi = (s + (total - k)) / total
    lo = (s - (total - k)) / total
    eff_worst = sl.effective_count(n, hi) if hi > 0 else float(n)
    eff_best = sl.effective_count(n, lo) if lo > 0 else float(n)
    if eff_worst >= sl.MIN_EFFECTIVE_INSTRUMENTS:
        v = "MET"
    elif eff_best < sl.MIN_EFFECTIVE_INSTRUMENTS:
        v = "NOT MET"
    else:
        v = "UNMEASURABLE"
    return v, hi, lo, eff_worst, eff_best


def common_window(series):
    """O3: the dates every member shares."""
    common = None
    for v in series.values():
        common = set(v) if common is None else common & set(v)
    return sorted(common or ())


def options_1399(label, series):
    keys = sorted(series)
    n = len(keys)
    cov = sl.pair_coverage(series)
    print(f"[{label}] members {n}, pairs {cov.measured} of {cov.total}, complete {cov.complete}, "
          f"members short {len(cov.incomplete_members)}")
    # O2 (status quo): the subset mean decides
    try:
        rho = sl.mean_pairwise_correlation(series)
        eff = sl.effective_count(n, rho)
        o2 = f"{'MET' if eff >= 2 else 'NOT MET'} (rho {rho:.3f}, eff {eff:.2f})"
    except sl.ShortlistMisuse:
        o2 = "UNMEASURABLE (no pair)"
    # O1: partial -> unmeasurable, not met
    o1 = o2 if cov.complete else "UNMEASURABLE (partial), not met"
    # O3: common window
    cw = common_window(series)
    if len(cw) >= sl.MIN_OVERLAP + 1:
        sub = {k: {d: series[k][d] for d in cw} for k in keys}
        try:
            r3 = sl.mean_pairwise_correlation(sub)
            e3 = sl.effective_count(n, r3)
            o3 = f"{'MET' if e3 >= 2 else 'NOT MET'} (rho {r3:.3f} on {len(cw)} common dates)"
        except sl.ShortlistMisuse as exc:
            o3 = f"UNMEASURABLE ({str(exc)[:60]})"
    else:
        o3 = f"UNMEASURABLE ({len(cw)} common dates < {sl.MIN_OVERLAP})"
    # O4: bounds
    v, hi, lo, ew, eb = bounds_verdict(series)
    o4 = f"{v} (rho in [{lo:.3f}, {hi:.3f}], eff worst {ew:.2f})"
    print(f"   O1 fail-partial : {o1}\n   O2 subset (now) : {o2}\n   O3 common window: {o3}\n   O4 bounds       : {o4}")


#: the registry spells the IBKR LSE listing bare; the vendor cache spells it with its venue
VENDOR_ALIAS = {"ISUS": "ISUS.LSE"}


def read_daily(root, sym):
    sym = VENDOR_ALIAS.get(sym, sym)
    p = root / "data" / "cache" / (sym.replace("/", "-").replace(".", "_") + "_daily.csv")
    if not p.exists():
        return None
    out = {}
    prev = None
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split(",")
        if len(parts) < 2:
            continue
        try:
            px = float(parts[1])
        except ValueError:
            continue
        if prev is not None and prev > 0:
            out[parts[0]] = px / prev - 1.0
        prev = px
    return out


def main(root):
    root = Path(root)
    state = list(jsonl_rows.rows(root / "data/tester/t1_state.jsonl"))
    reg = list(jsonl_rows.rows(root / "data/tester/registry.jsonl"))
    meta = {r["strategy_id"]: r for r in reg}
    paper = {}
    for sid in sorted(meta):
        rets = paper_daily_returns(state, sid)
        if len(rets) >= 2:
            paper[sid] = dict(rets)
    lens = sorted((len(v) for v in paper.values()), reverse=True)
    print(f"registry rows {len(reg)}; strategies with >=2 paper returns {len(paper)}; longest {lens[:3]}, "
          f"shortest {lens[-3:]}")

    print("\n=== R-CL1399-1: the four options on our stores ===")
    options_1399("U1 paper book (universe_state's input)", paper)
    insts = sorted({meta[s]["instrument"] for s in paper})
    vendor = {}
    for sym in insts:
        d = read_daily(root, sym)
        if d:
            vendor[sym] = d
    print(f"\nvendor daily series found for {len(vendor)} of {len(insts)} paper-book instruments")
    options_1399("U2 the paper book's instruments, full vendor history", vendor)
    # trailing 252 dates of each instrument's own calendar
    trail = {k: dict(sorted(v.items())[-252:]) for k, v in vendor.items()}
    options_1399("U3 same instruments, each its last 252 returns", trail)
    # the stress-survivor shortlist, as evaluate forms it
    try:
        prices = {}
        for sym in vendor:
            p = root / "data" / "cache" / (VENDOR_ALIAS.get(sym, sym).replace("/", "-").replace(".", "_")
                                           + "_daily.csv")
            prices[sym] = [float(l.split(",")[1]) for l in p.read_text(encoding="utf-8").splitlines()[1:]
                           if l.count(",") >= 1 and l.split(",")[1].replace(".", "", 1).replace("-", "", 1).isdigit()]
        ver = sl.evaluate(candidates=sorted(vendor), prices=prices, returns=vendor, holding_period_days=1)
        for rq in ver.requirements:
            if rq.name == "effective_instrument_count":
                print(f"\n[U2 through shortlist.evaluate as built] met {rq.met}: {rq.measured}")
    except Exception as exc:  # report, never hide
        print(f"\n[U2 through shortlist.evaluate] raised {type(exc).__name__}: {exc}")

    print("\n=== R-CL1398-1: cross-instrument same-exposure on the paper book now ===")
    pairs = []
    for a, b in itertools.combinations(sorted(paper), 2):
        if meta[a]["instrument"] == meta[b]["instrument"]:
            continue
        common = sorted(set(paper[a]) & set(paper[b]))
        if len(common) < 10:
            continue
        x = [paper[a][d] for d in common]
        y = [paper[b][d] for d in common]
        rs = eo.spearman(x, y)
        if rs is None:
            continue
        lo = eo.rank_lower(rs, len(common))
        pairs.append((a, b, len(common), rs, lo))
    ns = sorted({p[2] for p in pairs})
    print(f"cross-instrument pairs with >=10 shared days: {len(pairs)}; shared-day n range {ns[:1]}..{ns[-1:]}")
    hit = [p for p in pairs if p[4] is not None and p[4] > sl.CLUSTER_LINKAGE]
    print(f"P2 rank rule (trial 2) surfaces {len(hit)}:")
    for a, b, n, rs, lo in sorted(hit, key=lambda t: -t[4]):
        both_hold = meta[a]["family"] == "buy_and_hold" and meta[b]["family"] == "buy_and_hold"
        line = f"   {a} / {b}: n {n}, r_s {rs:.3f}, lower {lo:.3f}, both buy_and_hold {both_hold}"
        ia, ib = meta[a]["instrument"], meta[b]["instrument"]
        if ia in vendor and ib in vendor:
            common = sorted(set(trail[ia]) & set(trail[ib]))
            if len(common) >= 30:
                r2 = eo.spearman([trail[ia][d] for d in common], [trail[ib][d] for d in common])
                lo2 = eo.rank_lower(r2, len(common)) if r2 is not None else None
                line += f"; P4 vendor last-252: n {len(common)}, r_s {r2:.3f}, lower {lo2:.3f}"
        print(line)
    n60 = sum(1 for p in pairs if p[2] >= 60)
    print(f"P3 (surface only at n >= 60): pairs at n >= 60 today {n60} of {len(pairs)}")
    holds = [s for s in paper if meta[s]["family"] == "buy_and_hold"]
    print(f"buy_and_hold strategies {len(holds)} of {len(paper)} (P4's vendor lens reads exactly these)")
    # P4 alone over every hold pair on vendor data
    hv = []
    for a, b in itertools.combinations(sorted(holds), 2):
        ia, ib = meta[a]["instrument"], meta[b]["instrument"]
        if ia == ib or ia not in trail or ib not in trail:
            continue
        common = sorted(set(trail[ia]) & set(trail[ib]))
        if len(common) < 60:
            continue
        r2 = eo.spearman([trail[ia][d] for d in common], [trail[ib][d] for d in common])
        if r2 is None:
            continue
        lo2 = eo.rank_lower(r2, len(common))
        if lo2 is not None and lo2 > sl.CLUSTER_LINKAGE:
            hv.append((a, b, len(common), r2, lo2))
    print(f"P4 vendor lens alone (hold pairs, last 252, lower > 0.70): {len(hv)}")
    for t in sorted(hv, key=lambda t: -t[4]):
        print(f"   {t[0]} / {t[1]}: n {t[2]}, r_s {t[3]:.3f}, lower {t[4]:.3f}")
    # trial 2's measured power at rho 0.95 by n, from its own record
    rec = Path(__file__).resolve().parents[1] / "R-CL1143-CL1144-gate" / "run_rank_02f9ee9e.json"
    print(f"\ntrial-2 record read for its power cells: {rec.name} ({rec.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
