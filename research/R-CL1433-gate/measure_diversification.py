"""CL-1433 step 1, C-O10 leg: each patch's downside correlation to the held book,
measured on the live stores (research only; writes nothing to the stores).

    py -3.14 research/R-CL1433-gate/measure_diversification.py LIVE_REPO [UNIVERSE_JSON]

Patch return on a date = the equal-weight mean of its members' daily log returns
on that date (members with a cached series). The book = `held_book.load_held_book`
(every tester-ADMITTED strategy, running-score weighted: g4's own object). The
correlation = `judge.g4_correlation_to_book` (weighted mean lower-tail rho, q=0.10,
R-CL-17/18). Three arms printed per patch, all derived from data:
  A  D = 1 - clip(g4 mean lower-tail rho)          (the slot score's D, T-R16)
  B  D = 1 - clip(full-sample Pearson, same pairs) (the average, R-CL-17 refuses it)
  C  1.0                                           (the carried prior)
"""
from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.prospecting.emission import cache_only_series_provider  # noqa: E402
from adaptive_apex.prospecting.universe_graph import load as load_universe  # noqa: E402
from adaptive_apex.research.held_book import load_held_book  # noqa: E402
from adaptive_apex.research.judge import g4_correlation_to_book  # noqa: E402


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    if va <= 0 or vb <= 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def main():
    uni = sorted((REPO / "data" / "prospecting").glob("universe_u-*.json"))[-1]
    if len(sys.argv) > 2:
        uni = Path(sys.argv[2])
    snap = load_universe(uni)
    provider = cache_only_series_provider(REPO / "data" / "cache")
    book, report = load_held_book(REPO)
    print(f"universe {uni.name}: {len(snap.all_nodes)} nodes; held book "
          f"{len(book)} member(s); excluded {len(report.get('excluded', []))}")
    sums = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    members = defaultdict(int)
    for node in snap.all_nodes:
        s = provider(node)
        if not s or len(s) < 2:
            continue
        members[node.patch_id] += 1
        acc = sums[node.patch_id]
        for (d0, p0), (d1, p1) in zip(s, s[1:]):
            if p0 > 0 and p1 > 0:
                acc[d1][0] += math.log(p1 / p0)
                acc[d1][1] += 1
    rows = []
    for patch, acc in sorted(sums.items()):
        ret = {d: v[0] / v[1] for d, v in acc.items()}
        g4 = g4_correlation_to_book(ret, held_book=book)
        rho = g4.correlation_to_book
        prs = []
        for name, mret, w in book:
            common = sorted(set(ret) & set(mret))
            if len(common) >= 60:
                r = pearson([ret[d] for d in common], [mret[d] for d in common])
                if r is not None:
                    prs.append((r, w))
        pr = (sum(r * w for r, w in prs) / sum(w for _, w in prs)) if prs and sum(w for _, w in prs) > 0 else None
        rows.append((patch, members[patch], len(ret), rho, pr, g4))
    print("patch | members | days | A tail rho | A D | B pearson | B D | measured/book | reason")
    for patch, m, n, rho, pr, g4 in rows:
        dA = None if rho is None else 1 - max(0.0, min(1.0, rho))
        dB = None if pr is None else 1 - max(0.0, min(1.0, pr))
        f = lambda x: "None" if x is None else f"{x:.3f}"
        print(f"{patch} | {m} | {n} | {f(rho)} | {f(dA)} | {f(pr)} | {f(dB)} | "
              f"{g4.measured_pairs}/{g4.book_size} | {(g4.reason or '')[:80]}")
    a = [1 - max(0.0, min(1.0, r[3])) for r in rows if r[3] is not None]
    b = [1 - max(0.0, min(1.0, r[4])) for r in rows if r[4] is not None]
    print(f"patches {len(rows)}; A measured {len(a)} mean D {sum(a)/len(a) if a else float('nan'):.3f} "
          f"min {min(a) if a else float('nan'):.3f}; B measured {len(b)} mean D "
          f"{sum(b)/len(b) if b else float('nan'):.3f}; "
          f"tail premium (B D - A D) mean "
          f"{(sum(b)/len(b) - sum(a)/len(a)) if a and b else float('nan'):.3f}")


if __name__ == "__main__":
    main()
