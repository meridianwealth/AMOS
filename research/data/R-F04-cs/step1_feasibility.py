"""F04-SHAPE-MAP-COVERAGE (CL-1176, CL-1177, CL-1178), step 1: the options broken on our stores.

Usage:  py -3.14 research/data/R-F04-cs/step1_feasibility.py <live root> <name> [--unbalanced] > <out.json>

READ ONLY. Reads the live tree's caches and stores; prints one JSON (redirected by hand); writes nothing. It computes
NO return, Sharpe or edge figure on any candidate convention: those would be a look at the held-out
window before a counted trial (the break-test's "uncounted trials" and "reused holdout" items).
It measures only what decides FEASIBILITY:
  1. the low-volatility PASS peer panel (fs.pass_equities over the loop's merged universe): members
     with a daily cache, the shared-date panel, and the rebalance periods a monthly bucket sort gets
     in development and in a 252-bar held-out window, plus the share of members whose bottom-quintile
     membership changes at a rebalance (turnover, a cost input, not an outcome);
  2. the cs_momentum ebkt-001 frozen membership under v1 (12-bar) and a 12-1 convention
     (252-bar formation, 21-bar skip): rebalance periods in development and held-out;
  3. the variant budget on every instrument vrp_timing's scope names, and on ISUS.LSE (rows by
     interval, trial keys, latest park), and ISUS.LSE's daily history.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import yaml  # noqa: E402

from adaptive_apex.research import family_scope as fs  # noqa: E402
from adaptive_apex.research import required_depth as rdp  # noqa: E402
from adaptive_apex.research import screening_stage as ss  # noqa: E402
from adaptive_apex.runtime.durable_replace import read_shared_bytes  # noqa: E402

HELD_OUT, EMBARGO, REB = 252, 5, 21


def _daily(sym):
    p = ROOT / "data" / "cache" / (sym.replace(".", "_") + "_daily.csv")
    if not p.exists():
        return None
    out = []
    for line in read_shared_bytes(str(p)).decode("utf-8", "replace").splitlines()[1:]:
        parts = line.split(",")
        try:
            out.append((parts[0], float(parts[1])))
        except (ValueError, IndexError):
            continue
    return out


def _universe():
    from adaptive_apex.prospecting import universe_files as UF
    from adaptive_apex.prospecting.creation_universe_sync import merge_universes
    u = yaml.safe_load((ROOT / "config" / "instrument_universe.yaml").read_text(encoding="utf-8"))
    for kind in (UF.SYNCED, UF.DISCOVERED):
        p = UF.machine_path(kind, ROOT)
        if p.exists():
            extra = yaml.safe_load(p.read_text(encoding="utf-8"))
            if extra:
                u = merge_universes(u, extra)
    return u


def _periods(T, start):
    dev_end = T - HELD_OUT - EMBARGO
    dev = max(0, math.ceil((dev_end - start) / REB)) if dev_end > start else 0
    return {"panel_bars": T, "first_rebalance_bar": start, "dev_bars": dev_end,
            "dev_rebalances": dev, "heldout_rebalances": math.ceil(HELD_OUT / REB)}


def low_vol_panel():
    u = _universe()
    reg = ss.read_register(str(ROOT / ss.REGISTER))
    peers = fs.pass_equities(u, reg)
    series = {s: _daily(s) for s in peers}
    have = {s: v for s, v in series.items() if v and len(v) >= 600}
    common = None
    for v in have.values():
        d = {x for x, _ in v}
        common = d if common is None else common & d
    dates = sorted(common or [])
    # membership by the estate's own causal reader, on the shared panel only
    panel = {s: [(d, dict(v)[d]) for d in dates] for s, v in have.items()}
    mem = fs.low_vol_membership(panel, n=252, q=0.2) if dates else {}
    by_date = defaultdict(set)
    for s, m in mem.items():
        for d, on in m.items():
            if on:
                by_date[d].add(s)
    reb_dates = [d for i, d in enumerate(dates) if i >= 252 + 1 and (i - 253) % REB == 0]
    turn = []
    for a, b in zip(reb_dates, reb_dates[1:]):
        A, B = by_date.get(a, set()), by_date.get(b, set())
        if A:
            turn.append(len(A ^ B) / (2 * len(A)))
    return {"pass_peers": len(peers), "with_daily_cache_600": len(have),
            "no_cache_or_short": sorted(set(peers) - set(have)),
            "shared_from": dates[0] if dates else None, "shared_to": dates[-1] if dates else None,
            **_periods(len(dates), 253),
            "bottom_quintile_size_median": sorted(len(v) for v in by_date.values())[len(by_date) // 2]
            if by_date else 0,
            "turnover_per_rebalance_median": sorted(turn)[len(turn) // 2] if turn else None,
            "rebalances_measured": len(turn)}


def cs_momentum_panel():
    """The ebkt-001 members' shared daily panel from the cache, by member name (the spawn's provider
    resolved research symbols through the universe snapshot; a member with no cache under its own
    name is counted, not guessed)."""
    cut = json.loads((ROOT / "data" / "prospecting" / "bucket_cut_v1.json").read_text(encoding="utf-8"))
    members = [i for i, b in cut["bucket_of"].items() if b == "ebkt-001"]
    have = {}
    for m in members:
        v = _daily(m)
        if v and len(v) >= 600:
            have[m] = v
    common = None
    for v in have.values():
        d = {x for x, _ in v}
        common = d if common is None else common & d
    T = len(common or ())
    return {"bucket_members": len(members), "with_daily_cache_600": len(have),
            "shared_bars": T,
            "v1_12bar_skip1": _periods(T, 13),
            "v2_12_1_month": _periods(T, 252 + 21)}


def vrp_budget():
    keys = defaultdict(set)
    rows = Counter()
    for line in read_shared_bytes(str(ROOT / "data" / "loop_state" / "bg_progress.jsonl")
                                  ).decode("utf-8", "replace").splitlines():
        if not any(s in line for s in fs.VRP_INDEX + ("SPY.US",)):
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        p = str(r.get("cell") or "").split("|")
        if p[0] not in fs.VRP_INDEX + ("SPY.US",):
            continue
        iv = p[2][1:] if len(p) > 2 and p[2].startswith("@") else "1d"
        rows[(p[0], iv)] += 1
        if rdp.is_trial(r.get("outcome")):
            keys[p[0]].add((p[1], iv))
    parks = defaultdict(list)
    for line in read_shared_bytes(str(ROOT / "data" / "loop_state" / "bg_parked.jsonl")
                                  ).decode("utf-8", "replace").splitlines():
        if "vrp_timing" in line:
            r = json.loads(line)
            parks[r.get("instrument")].append((r.get("run_on"), r.get("gap"), r.get("measured")))
    out = {}
    for s in fs.VRP_INDEX + ("SPY.US",):
        d = _daily(s) or []
        out[s] = {"trial_keys": len(keys[s]),
                  "trial_keys_by_interval": dict(Counter(iv for _, iv in keys[s])),
                  "rows_by_interval": {iv: n for (x, iv), n in rows.items() if x == s},
                  "vrp_parks": len(parks[s]), "vrp_latest_park": max(parks[s]) if parks[s] else None,
                  "daily_from": d[0][0] if d else None, "daily_to": d[-1][0] if d else None,
                  "daily_bars": len(d)}
    return out


def main():
    res = {"low_vol_panel": low_vol_panel(), "cs_momentum_panel": cs_momentum_panel(),
           "vrp_budget": vrp_budget()}
    rec = json.loads((ROOT / "data" / "trials" / "cs_momentum_first_spawn.json").read_text(encoding="utf-8"))
    res["cs_momentum"] = {k: rec.get(k) for k in ("strategy_id", "members_frozen", "retired_reason",
                                                   "streams_basis")}
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__" and len(sys.argv) == 3:
    main()


def unbalanced(symbols, n_formation, min_peers=10):
    """Rebalance dates (every REB-th trading date of the union calendar of members) at which at least
    `min_peers` members carry `n_formation` returns of their own: the panel a sort over the members
    ALIVE at each date gets, never an intersection held to its youngest member."""
    series = {s: _daily(s) for s in symbols}
    series = {s: v for s, v in series.items() if v and len(v) > n_formation}
    first_ok = {s: v[n_formation][0] for s, v in series.items()}
    cal = sorted({d for v in series.values() for d, _ in v})
    reb = cal[::REB]
    counts = [sum(1 for s in series if first_ok[s] <= d and series[s][-1][0] >= d) for d in reb]
    ok = [d for d, c in zip(reb, counts) if c >= min_peers]
    return {"members_with_history": len(series), "union_from": cal[0] if cal else None,
            "rebalances_total": len(reb), "rebalances_with_min_peers": len(ok),
            "first_rankable": ok[0] if ok else None,
            "peers_at_first_rankable": counts[reb.index(ok[0])] if ok else 0,
            "peers_median": sorted(counts)[len(counts) // 2] if counts else 0}


if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[3] == "--unbalanced":
    u = _universe()
    reg = ss.read_register(str(ROOT / ss.REGISTER))
    peers = fs.pass_equities(u, reg)
    cut = json.loads((ROOT / "data" / "prospecting" / "bucket_cut_v1.json").read_text(encoding="utf-8"))
    eb = [i for i, b in cut["bucket_of"].items() if b == "ebkt-001"]
    res = {"low_vol_unbalanced_252": unbalanced(peers, 252),
           "ebkt001_members_by_suffix": dict(Counter(m.rsplit(".", 1)[-1] if "." in m else "bare" for m in eb)),
           "ebkt001_unbalanced_12bar": unbalanced(eb, 13),
           "ebkt001_unbalanced_12_1": unbalanced(eb, 273)}
    print(json.dumps(res, indent=1))
