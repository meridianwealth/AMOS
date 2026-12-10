"""CL-1346: extra proxy-fidelity readings on rebuilt.json (deterministic, no RNG).
Holdout SR rebuilt vs stored performance.holdout.sharpe, by digest match,
charge kind and judged fill convention; and door kurtosis rebuilt vs stored
holdout kurtosis on holdout-only rows (oos_bars == 0)."""
import json, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
reb = json.loads((HERE / "rebuilt.json").read_text(encoding="utf-8"))
def rep(lab, rows):
    a = np.array([(r["holdout_sr_stored"], r["holdout_sr_rebuilt"]) for r in rows
                  if r.get("holdout_sr_stored") is not None and r.get("holdout_sr_rebuilt") is not None])
    if len(a) > 2:
        d = np.abs(a[:,0]-a[:,1])
        print(f"{lab:45s} rows {len(a):3d} corr {np.corrcoef(a[:,0],a[:,1])[0,1]:.4f} |d| median {np.median(d):.4f} q90 {np.quantile(d,.9):.4f} exact(<1e-9) {int(np.sum(d<1e-9))}")
for g in ("1d", "intraday"):
    s = [r for r in reb if r["ok"] and ((r["interval"]=="1d") == (g=="1d"))]
    rep(f"{g} all", s)
    rep(f"{g} digest match", [r for r in s if r["digest_match"]])
    for ju in sorted({r["judged_under"] for r in s}, key=str):
        rep(f"{g} judged_under={ju}", [r for r in s if r["judged_under"]==ju])
    for ck in sorted({r["charge_kind"] for r in s}, key=str):
        rep(f"{g} charge={ck}", [r for r in s if r["charge_kind"]==ck])
    rep(f"{g} digest match & next_close & proportional", [r for r in s if r["digest_match"] and r["judged_under"]=="next_close" and r["charge_kind"]=="proportional"])
    ho = [r for r in s if r["oos_bars"]==0 and r.get("stored_holdout_kurt") is not None]
    if ho:
        k = np.array([(r["stored_holdout_kurt"], r["kurt_rebuilt"]) for r in ho])
        print(f"{g} holdout-only rows {len(ho)}: kurt stored vs rebuilt corr(log) {np.corrcoef(np.log(k[:,0]),np.log(k[:,1]))[0,1]:.3f}, median ratio {np.median(k[:,1]/k[:,0]):.3f}")
