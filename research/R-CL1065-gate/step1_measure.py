"""R-CL1065 step 1: held-out wear on the live stores, read-only, stdout only (session A10, 2026-12-04).

A judged row's held-out test is g1's `sample_sufficiency` door (MinTRL from sharpe(held), observations=len(held),
scripts/loop_background.py 2631-2640, 2837, 2880); every other g1 door and KC4 SPA read the development window.
Per (instrument, interval) this counts the judged candidates that used the held-out cut, in run order, the pass
rate of the held-out door by order of use, and the judged final passes, against the judge's false-pass rate on
honest NULL plants (data/plants/verdicts_<seed>.jsonl with truth_<seed>.json).
"""
import collections
import glob
import json
import pathlib
import sys

LIVE = pathlib.Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")


def rows(p):
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def held_door(r):
    return ((r.get("g1_doors") or {}).get("sample_sufficiency"))


def main():
    judged = [(r, False) for r in rows(LIVE / "data/loop_state/bg_failures.jsonl")] + \
             [(r, True) for r in rows(LIVE / "data/loop_state/bg_passes.jsonl")]
    print("judged rows", len(judged), "passes", sum(1 for _, p in judged if p))
    door = collections.Counter(str(held_door(r)) for r, _ in judged)
    print("held-out door (sample_sufficiency):", dict(door))
    win = collections.defaultdict(list)
    for r, p in judged:
        key = (r.get("instrument"), r.get("interval") or "?")
        win[key].append((str(r.get("run_on") or ""), held_door(r), p))
    for k in win:
        win[k].sort()
    uses = sorted((len(v) for v in win.values()), reverse=True)
    print("windows (instrument, interval)", len(win), "| uses: max", uses[0], "median", uses[len(uses) // 2],
          "| windows with >=10 uses", sum(1 for u in uses if u >= 10), ">=50", sum(1 for u in uses if u >= 50))
    # held-out door pass rate by order of use (1st, 2-5, 6-20, 21-100, >100)
    bands = [(1, 1), (2, 5), (6, 20), (21, 100), (101, 10 ** 9)]
    for lo, hi in bands:
        n = ok = fin = 0
        for v in win.values():
            for i, (_, d, p) in enumerate(v, 1):
                if lo <= i <= hi and d in ("PASSED", "FAILED"):
                    n += 1
                    ok += d == "PASSED"
                    fin += p
        print(f"  use #{lo}-{hi if hi < 10**9 else 'inf'}: n {n} held-out door PASSED {ok} ({ok / n:.3%})" if n else
              f"  use #{lo}-{hi}: none", f"final passes {fin}" if n else "")
    # NULL plants: the judge's false-pass rate on honest noise
    nul_n = nul_final = nul_door_n = nul_door_ok = 0
    for vf in sorted(glob.glob(str(LIVE / "data/plants/verdicts_*.jsonl"))):
        seed = pathlib.Path(vf).stem.split("_")[1]
        tf = LIVE / "data/plants" / f"truth_{seed}.json"
        if not tf.exists():
            continue
        truth = json.loads(tf.read_text(encoding="utf-8"))
        cls = {v.get("symbol"): v.get("class") for v in truth.values() if isinstance(v, dict)}
        for r in rows(pathlib.Path(vf)):
            c = cls.get(r.get("symbol"))
            if str(c).upper() != "NULL" or r.get("trap", "none") != "none":
                continue
            nul_n += 1
            nul_final += bool(r.get("final"))
            d = (r.get("g1_doors") or {}).get("sample_sufficiency")
            if d in ("PASSED", "FAILED"):
                nul_door_n += 1
                nul_door_ok += d == "PASSED"
    print("NULL plants (honest):", nul_n, "final passes", nul_final,
          "| held-out door PASSED", nul_door_ok, "of", nul_door_n)
    # wear reading per window: uses, observed final passes, expected false passes at the NULL rate
    rate = (nul_final / nul_n) if nul_n else None
    top = sorted(win.items(), key=lambda kv: -len(kv[1]))[:12]
    print("top windows by uses: (instrument, interval) uses | held-out door passes | final passes | expected false finals at NULL rate")
    for k, v in top:
        print(" ", k, len(v), sum(1 for _, d, _ in v if d == "PASSED"), sum(p for _, _, p in v),
              round(len(v) * rate, 2) if rate is not None else "n/a")
    tot_final = sum(1 for _, p in judged if p)
    print("all windows: observed finals", tot_final, "expected false finals at NULL rate",
          round(len(judged) * rate, 1) if rate is not None else "n/a", "(rate", rate, ")")


if __name__ == "__main__":
    sys.exit(main())
