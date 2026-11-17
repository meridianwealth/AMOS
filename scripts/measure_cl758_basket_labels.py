"""CL-758 measurement: which regime label describes a multi-name hold trial's window?

A basket nomination (`HOLD-BASKET-...`) and a `BUCKET-SCREEN-...` look read an equal-weight basket of
members over their COMMON dates. F06's label is one instrument's FILTERED composition over the window a
trial reads (`trial_registry.join_regime_label`). This script measures, on real cached daily series, the
candidate labels for such a window, READ-ONLY (it writes nothing but its stdout):

  INDEX   the estate's causal labeller (`regime_estimator.filtered_labels`) run on the basket's own
          equal-weight index (closes rebuilt from the mean of the members' daily returns);
  MODE    on each date, the state most members are in under their OWN filtered labels (ties to the
          state first in name order, so two runs agree), then joined over the window;
  POOLED  every member's own state on every window date, counted together (member-bars);
  and how far the members disagree: the mean share of members in the MODE state per date.

The members: no bucket record names its members (`bg_bucket_verdicts.jsonl` carries counts only), so
the measurement uses every instrument of one asset class that had a hold screen registered on
`--screened-on` in the live pool; the live P-R33 buckets of 2026-10-29 held 71 crypto and 70 equity
names. A proxy, stated.

Run:  py -3.14 scripts/measure_cl758_basket_labels.py --live-root C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import trial_registry as tr  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402

SUFFIX = {"crypto": ".CC", "equity": ".US"}


def members(pool: Path, screened_on: str, cls: str) -> list:
    out = set()
    with pool.open(encoding="utf-8") as fh:
        for line in fh:
            if '"HOLD-SCREEN-' not in line or screened_on not in line:
                continue
            r = json.loads(line)
            t = r.get("trial_id", "")
            if r.get("event", "").startswith("REGISTERED") and r.get("date") == screened_on \
                    and t.endswith("-1d") and t[len("HOLD-SCREEN-"):-3].endswith(SUFFIX[cls]):
                out.add(t[len("HOLD-SCREEN-"):-3])
    return sorted(out)


def series(cache: Path, sym: str) -> list:
    p = cache / (sym.replace(".", "_") + "_daily.csv")
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    head = [h.strip().lower() for h in rows[0]]
    di = head.index("date") if "date" in head else 0
    ci = next((head.index(k) for k in ("adjusted_close", "close", "value") if k in head), 1)
    out = []
    for r in rows[1:]:
        try:
            v = float(r[ci])
        except (ValueError, IndexError):
            continue
        if v > 0:
            out.append((r[di][:10], v))
    return out


def comp(label: str) -> dict:
    d = tr.parse_regime_label(label)
    n = sum(d.values())
    return {k: round(v / n, 3) for k, v in d.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--screened-on", default="2026-10-29")
    #: chosen a priori: members whose own history reaches this many bars, so the proxy basket's common
    #: window is near the live buckets' (674 and 648 development bars, about 900 common dates)
    ap.add_argument("--min-bars", type=int, default=1200)
    a = ap.parse_args(argv)
    root = Path(a.live_root)
    for cls in ("crypto", "equity"):
        names = members(root / "data" / "trials" / "kc4_pool.jsonl", a.screened_on, cls)
        lab, ret = {}, {}
        for s in names:
            ser = series(root / "data" / "cache", s)
            if len(ser) < a.min_bars:
                continue
            lab[s] = filtered_labels([{"ts": d, "close": v} for d, v in ser])
            ret[s] = {ser[i][0]: math.log(ser[i][1] / ser[i - 1][1]) for i in range(1, len(ser))}
        if len(lab) < 3:
            print(f"{cls}: {len(lab)} member series usable of {len(names)} - nothing to measure")
            continue
        common = sorted(set.intersection(*(set(ret[s]) & set(lab[s]) for s in lab)))
        # the basket's own index, from the equal-weight mean return on the common dates
        px, idx = 100.0, []
        for d in common:
            px *= math.exp(sum(ret[s][d] for s in lab) / len(lab))
            idx.append({"ts": d, "close": px})
        ilab = filtered_labels(idx)
        mode, agree = {}, []
        for d in common:
            c = Counter(lab[s][d][0] for s in lab)
            top = max(c.values())
            st = sorted(k for k, v in c.items() if v == top)[0]
            mode[d] = (st, tr.FILTERED)
            agree.append(top / len(lab))
        win = [d for d in common if d in ilab]
        if len(win) < 60:
            print(f"{cls}: {len(lab)} members, {len(common)} common dates, {len(win)} index-labelled "
                  "- the index labeller's 252-bar warm-up leaves too short a window")
            continue
        dev_n = boundary_for_dated([(d, 0.0) for d in win]).index
        dev = win[:dev_n]
        li = tr.join_regime_label(ilab, dev)
        lm = tr.join_regime_label(mode, dev)
        same = sum(1 for d in dev if ilab[d][0] == mode[d][0]) / len(dev)
        print(f"{cls}: {len(lab)} of {len(names)} members usable; {len(common)} common dates; "
              f"the index loses {len(common) - len(win)} to its warm-up; dev window {len(dev)} bars "
              f"{dev[0]}..{dev[-1]}")
        print(f"  INDEX  {li}  shares {comp(li)}")
        print(f"  MODE   {lm}  shares {comp(lm)}")
        pooled = Counter(lab[s][d][0] for s in lab for d in dev)
        tot = sum(pooled.values())
        print(f"  POOLED member-bars {tot} ({len(lab)} members x {len(dev)} bars): shares "
              f"{ {k: round(v / tot, 3) for k, v in sorted(pooled.items())} }")
        # CL-758 ruling's limit (anti-correlation): pairwise same-date correlation of members' returns
        import itertools
        import statistics as _st
        cors = []
        for x, y in itertools.combinations(sorted(lab), 2):
            xs = [ret[x][d] for d in common]
            ys = [ret[y][d] for d in common]
            try:
                cors.append(_st.correlation(xs, ys))
            except _st.StatisticsError:
                pass
        if cors:
            neg = sum(1 for c in cors if c < 0)
            print(f"  same-date return correlation over {len(cors)} member pairs: median {_st.median(cors):.3f}, "
                  f"negative {neg} ({neg / len(cors):.1%}), min {min(cors):.3f}")
        print(f"  per-date agreement INDEX vs MODE {same:.3f}; mean share of members in the MODE state "
              f"{sum(agree) / len(agree):.3f} (min {min(agree):.3f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
