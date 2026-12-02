r"""R-CL588-1 Step 1 scoring (F123 / CL-588, session A2, 2026-12-02). READ-ONLY.

Scores every J1 option on the per-world rows `research/measure_rcl588_1_options.py` wrote
(`research/R-CL588-1-data/seed_*.json`), and each option's chance of reading RED as a function of
the TRUE false-alarm rate at the measured n (exact binomial, analytic).

Options (J1 of `scripts/mc_cl490_whole_window.py`, bar 0.01 from F16's gate, R-CL490-1 item iii):
  O0  today: the point rate x/n <= 0.01, every immaterial world, every seed.
  U   the one-sided 95% Clopper-Pearson UPPER limit <= 0.01 (the bar met with confidence).
  L   RED only when an exact one-sided binomial test rejects "rate <= 0.01" at 5%.
  D   R-CL490-2's declared domain (t0_parity.VERDICT_DOMAIN_MAX_TICK_BP, addendum 1052) applied:
      the point bar on in-domain worlds only; out-of-domain worlds reported.
  DU  D, and the upper limit of U on in-domain worlds POOLED over the run's seeds.

    py -3.14 research/score_rcl588_1_options.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

from scipy.stats import beta, binom

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.testing import t0_parity     # noqa: E402

BAR = 0.01
DOM = t0_parity.VERDICT_DOMAIN_MAX_TICK_BP
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "R-CL588-1-data")


def ucl(x: int, n: int) -> float:
    return 1.0 if x >= n else float(beta.ppf(0.95, x + 1, n - x))


def l_red(x: int, n: int) -> bool:
    return x > 0 and float(binom.sf(x - 1, n, BAR)) < 0.05


def main() -> int:
    recs = sorted((json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(HERE, "seed_*.json"))),
                  key=lambda r: r["seed"])
    print(f"domain bar (t0_parity.VERDICT_DOMAIN_MAX_TICK_BP) = {DOM}")
    print("seed | n x | O0 U L | in-dom n x D | out-dom n x | alarmed worlds' tick bp")
    reds = {"O0": 0, "U": 0, "L": 0, "D": 0}
    for r in recs:
        rows = r["rows"]
        n, x = len(rows), sum(w["a2_alarm"] for w in rows)
        ind = [w for w in rows if w["tick_bp"] <= DOM]
        ni, xi = len(ind), sum(w["a2_alarm"] for w in ind)
        o0, u, l = x / n > BAR, ucl(x, n) > BAR, l_red(x, n)
        d = ni == 0 or xi / ni > BAR
        for k, v in (("O0", o0), ("U", u), ("L", l), ("D", d)):
            reds[k] += v
        ticks = sorted(round(w["tick_bp"], 2) for w in rows if w["a2_alarm"])
        print(f"{r['seed']} | {n} {x} | {'RED' if o0 else 'ok'} {'RED' if u else 'ok'} "
              f"{'RED' if l else 'ok'} | {ni} {xi} {'RED' if d else 'ok'} | {n - ni} {x - xi} | {ticks}")
    print(f"seeds RED of {len(recs)}: {reds}")
    allw = [w for r in recs for w in r["rows"]]
    ind = [w for w in allw if w["tick_bp"] <= DOM]
    xi = sum(w["a2_alarm"] for w in ind)
    xo = sum(w["a2_alarm"] for w in allw) - xi
    print(f"pooled: in-domain {xi} of {len(ind)} (UCL95 {ucl(xi, len(ind)):.4f}); "
          f"out-of-domain {xo} of {len(allw) - len(ind)} (rate {xo / max(1, len(allw) - len(ind)):.4f})")
    # one gate run = seeds 5, 77 and the day's: DU pools them
    fixed = [r for r in recs if r["seed"] in (5, 77)]
    for r in recs:
        if r["seed"] in (5, 77):
            continue
        run = [w for q in fixed + [r] for w in q["rows"] if w["tick_bp"] <= DOM]
        n3, x3 = len(run), sum(w["a2_alarm"] for w in run)
        print(f"DU run (5, 77, {r['seed']}): in-domain {x3} of {n3}, UCL95 {ucl(x3, n3):.4f} "
              f"{'RED' if ucl(x3, n3) > BAR else 'ok'}")
    n_typ = round(sum(len(r["rows"]) for r in recs) / max(1, len(recs)))
    ni_typ = round(len(ind) / max(1, len(recs)))
    print(f"\nP(RED | true rate p), n={n_typ} all worlds per seed, n={ni_typ} in-domain per seed, "
          f"{3 * ni_typ} pooled:")
    for p in (0.0, 0.002, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05):
        po0 = sum(binom.pmf(k, n_typ, p) for k in range(n_typ + 1) if k / n_typ > BAR)
        pu = sum(binom.pmf(k, n_typ, p) for k in range(n_typ + 1) if ucl(k, n_typ) > BAR)
        pl = sum(binom.pmf(k, n_typ, p) for k in range(n_typ + 1) if l_red(k, n_typ))
        pd = sum(binom.pmf(k, ni_typ, p) for k in range(ni_typ + 1) if k / ni_typ > BAR)
        n3 = 3 * ni_typ
        pdu = sum(binom.pmf(k, n3, p) for k in range(60) if ucl(k, n3) > BAR) + float(binom.sf(59, n3, p))
        print(f"  p={p:<6} O0 {po0:.3f}  U {pu:.3f}  L {pl:.3f}  D(per seed) {pd:.3f}  DU(pooled) {pdu:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
