"""R-CL1633 step 1: break each per-step budget option ALONE on our stores.

Input: research/data/R-CL1029/nightly_phases_2026-12-23.txt (17 stamped nights,
the output of tools/nightly_phases.py --last 30 --top 60 on the live runner.log).
Deterministic: no clock, no randomness. Prints the tables the note quotes.
"""
import re, statistics as st, sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "R-CL1029" / "nightly_phases_2026-12-23.txt"
LIMIT_S = 180 * 60          # PT3H, CL-434 (A), Hussain's act

def nights(path=SRC):
    out, cur = [], None
    for ln in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\S+T\S+Z)\s+(\S+)\s+(\d+) min", ln)
        if m:
            cur = {"night": m.group(1)[:10], "status": m.group(2), "min": int(m.group(3)), "steps": {}}
            out.append(cur); continue
        m = re.match(r"\s+(\S+)\s+(\d+) s$", ln)
        if m and cur is not None:
            cur["steps"][m.group(1)] = int(m.group(2))
    return out

def mad(xs):
    md = st.median(xs); return st.median([abs(x - md) for x in xs])

def opt_B(train, test, step, k=3.0):
    """own-spread absolute budget: median + k*1.4826*MAD, floor 60 s."""
    xs = [n["steps"].get(step, 0) for n in train]
    return test["steps"].get(step, 0) > max(60, st.median(xs) + k * 1.4826 * mad(xs))

def opt_Bmax(train, test, step, f=1.5):
    xs = [n["steps"].get(step, 0) for n in train]
    return test["steps"].get(step, 0) > max(60, f * max(xs))

def share(n, step):
    tot = sum(n["steps"].values()); return n["steps"].get(step, 0) / tot if tot else 0

def opt_D(train, test, step, k=3.0):
    """contention-normalised: the step's SHARE of the night vs its own spread."""
    xs = [share(n, step) for n in train]
    if st.median([n["steps"].get(step, 0) for n in train]) < 60:
        return False
    return share(test, step) > st.median(xs) + k * 1.4826 * mad(xs)

def main():
    ns = nights()
    steps = sorted({s for n in ns for s in n["steps"]})
    print(f"nights={len(ns)} steps={len(steps)} first={ns[0]['night']} last={ns[-1]['night']}")
    tot = [sum(n['steps'].values()) for n in ns]
    print(f"night seconds: min={min(tot)} median={st.median(tot)} max={max(tot)}  margin to PT3H: min={LIMIT_S-max(tot)} s")
    za = [n["steps"]["6za"] for n in ns]
    print(f"6za: median={st.median(za)} min={min(za)} max={max(za)} MAD={mad(za)}")
    # ---- leave-one-out false alarms on HEALTHY nights (all 17 finished, none cut) ----
    for name, fn in (("B own-spread med+3*1.4826*MAD", opt_B), ("B' 1.5 x max", opt_Bmax),
                     ("C 6za-only med+3MAD", None), ("D share med+3MAD", opt_D)):
        fa_nights, fa_steps = 0, 0
        for i, t in enumerate(ns):
            train = ns[:i] + ns[i+1:]
            if fn is None:
                hit = [s for s in ["6za"] if opt_B(train, t, s)]
            else:
                hit = [s for s in steps if fn(train, t, s)]
            fa_steps += len(hit); fa_nights += bool(hit)
            if hit: print(f"   {name}: {t['night']} fires on {hit}")
        print(f"{name}: false-alarm nights {fa_nights}/{len(ns)}, step-fires {fa_steps}")
    # ---- planted growth: one night, one step grows, rest unchanged ----
    print("planted growth (LOO, each night as the test, step x factor):")
    for step, fac in (("6za", 1.3), ("6za", 1.6), ("8", 3.0), ("6g", 5.0), ("6s", 10.0)):
        for name, fn in (("B", opt_B), ("B'", opt_Bmax), ("D", opt_D)):
            det = 0
            for i, t in enumerate(ns):
                train = ns[:i] + ns[i+1:]
                p = {**t, "steps": dict(t["steps"])}
                p["steps"][step] = int(p["steps"].get(step, 0) * fac)
                det += fn(train, p, step)
            print(f"   {step} x{fac}: {name} detects {det}/{len(ns)}")
    # ---- contention planted: every step x1.4 (H2), no step grew ----
    print("planted contention (every step x1.4, LOO):")
    for name, fn in (("B", opt_B), ("B'", opt_Bmax), ("D", opt_D)):
        fires = 0
        for i, t in enumerate(ns):
            train = ns[:i] + ns[i+1:]
            p = {**t, "steps": {k: int(v * 1.4) for k, v in t["steps"].items()}}
            fires += any(fn(train, p, s) for s in steps)
        print(f"   {name} fires on {fires}/{len(ns)} contention-only nights")
    # ---- option E: margin projection at the start of 6za ----
    order_before_6za = None
    print("E margin projection: seconds left of PT3H after each night =",
          sorted(LIMIT_S - x for x in tot)[:5], "(five tightest)")

if __name__ == "__main__":
    main()
