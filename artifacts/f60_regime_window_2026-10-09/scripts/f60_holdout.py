"""Real-data CONFIRMATION of the simulation's choice. Pre-registered:

The depth was chosen on simulated worlds alone. Here it is compared with the
expanding labeller on each instrument's LAST THIRD of labelled bars, which the
selection never read. PASS iff BOTH:
  (1) the corrected-Kupiec occasion fires on no MORE instruments than under
      expanding, AND the pooled mean |share - 0.30| is lower;
  (2) the within-year forward-volatility ratio (the label's information
      content, volatile over calm) is not lower than expanding's by more than
      0.05 in the cross-instrument mean — chosen a priori, about a quarter of
      the ratio's excess over 1.0 (~0.2) in the whole-sample table.
Universe: the regime loop's ten (the F59 measurement), plus every other
cached series `load_prices` returns with >= 1,500 bars, reported separately
so the choice is not judged on crypto alone.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from f60_proto import label, fwd_vol, CALM  # noqa: E402
from adaptive_apex.research import regime_proposals as RP  # noqa: E402

D = int(sys.argv[1]) if len(sys.argv) > 1 else 1008


def third(lab, F):
    ks = sorted(lab)
    ks = ks[2 * len(ks) // 3:]
    hits = [0 if lab[k][0] == CALM else 1 for k in ks]
    cov = RP.coverage_test(hits, 0.30)
    fv = fwd_vol(F)
    years = sorted({k[:4] for k in ks})
    ratios = []
    for y in years:
        vv = [fv[k] for k, h in zip(ks, hits) if k[:4] == y and h and k in fv]
        cc = [fv[k] for k, h in zip(ks, hits) if k[:4] == y and not h and k in fv]
        if len(vv) >= 20 and len(cc) >= 20:
            ratios.append(np.mean(vv) / np.mean(cc))
    return {"n": len(hits), "share": sum(hits) / len(hits),
            "sig": bool(cov.get("significant")), "adj_lr": cov.get("adjusted_lr"),
            "fwd": float(np.mean(ratios)) if ratios else None}


if __name__ == "__main__":
    import scripts.run_specifications as R
    from scripts.regime_loop import PAIRS
    prices = R.load_prices()
    loop = sorted(set(PAIRS.values()))
    others = sorted(k for k, v in prices.items()
                    if k not in loop and v and len(v) >= 1500)
    out = {}
    for group, syms in (("regime_loop", loop), ("other_cached", others)):
        rows = {}
        for sym in syms:
            s = [{"ts": d, "close": v} for d, v in sorted(prices[sym].items())]
            r = {}
            for pol in (("expanding",), ("rolling", D)):
                lab, F = label(s, pol)
                if len(lab) < 900:
                    break
                r[str(pol)] = third(lab, F)
            if len(r) == 2:
                rows[sym] = r
        e, b = "('expanding',)", f"('rolling', {D})"
        sig_e = sum(r[e]["sig"] for r in rows.values())
        sig_b = sum(r[b]["sig"] for r in rows.values())
        err_e = float(np.mean([abs(r[e]["share"] - 0.3) for r in rows.values()]))
        err_b = float(np.mean([abs(r[b]["share"] - 0.3) for r in rows.values()]))
        fe = [r[e]["fwd"] for r in rows.values() if r[e]["fwd"] and r[b]["fwd"]]
        fb = [r[b]["fwd"] for r in rows.values() if r[e]["fwd"] and r[b]["fwd"]]
        verdict = (sig_b <= sig_e and err_b < err_e
                   and (np.mean(fb) >= np.mean(fe) - 0.05))
        out[group] = {"instruments": len(rows), "sig_expanding": sig_e,
                      "sig_bounded": sig_b, "abs_err_expanding": err_e,
                      "abs_err_bounded": err_b,
                      "fwd_expanding": float(np.mean(fe)) if fe else None,
                      "fwd_bounded": float(np.mean(fb)) if fb else None,
                      "fwd_pairs": len(fe), "PASS": bool(verdict), "rows": rows}
        print(group, {k: v for k, v in out[group].items() if k != "rows"})
    Path(__file__).with_name(f"f60_holdout_{D}.json").write_text(
        json.dumps(out, indent=1))
