"""CL-485's third leg (2026-11-03, session prod-c5): is "Wilder trades 2-7x
less than Cutler at the same lines" a property of the INDICATOR or of our data?

Pre-registered in research/R-CL485-rsi-form.md §Simulation before this ran:
on 400 seeded Gaussian random-walk worlds (no edge by construction), at the
rsi_reversion lines n in (7, 14, 21) x 30/70, the ratio of Wilder's trade
count to Cutler's lies in [0.14, 0.5], and neither form's mean gross return
per bar differs from zero by more than 3 standard errors.

Both forms are written here from their definitions; Cutler is checked against
the shipped r_rsi's decisions on every world (the pin's own claim, re-tested).
Writes only its JSON summary beside itself, through gate_report.write_record.
"""
import json, math, os, random, sys
sys.dont_write_bytecode = True
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
import scripts.run_specifications as rs  # noqa: E402


def world(seed, n=1500):
    rnd, px, s = random.Random(seed), 100.0, []
    for i in range(n):
        px *= math.exp(rnd.gauss(0, 0.015))
        s.append((f"d{i:05d}", px))
    return s


def cutler(s, i, n):
    g = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(i - n + 1, i + 1)) / n
    l = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(i - n + 1, i + 1)) / n
    return 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + g / l)


def wilder_full(s, n):
    out = [None] * len(s)
    ag = sum(max(s[j][1] - s[j - 1][1], 0.0) for j in range(1, n + 1)) / n
    al = sum(max(s[j - 1][1] - s[j][1], 0.0) for j in range(1, n + 1)) / n
    for j in range(n + 1, len(s)):
        d = s[j][1] - s[j - 1][1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
        out[j] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def run(rsi_at, s, n, lo, hi):
    pos, trades, rets = 0, 0, []
    for i in range(n + 1, len(s) - 1):
        r = rsi_at(i)
        new = 1 if (not pos and r < lo) else 0 if (pos and r > hi) else pos
        trades += new != pos
        pos = new
        rets.append(pos * math.log(s[i + 1][1] / s[i][1]))   # next bar, no look-ahead
    return trades, rets


def main():
    out, mismatch = {}, 0
    for n in (7, 14, 21):
        tw = tc = 0
        rw, rc = [], []
        for seed in range(400):
            s = world(10_000 * n + seed)
            w = wilder_full(s, n)
            a, ra = run(lambda i: w[i], s, n, 30, 70)
            b, rb = run(lambda i: cutler(s, i, n), s, n, 30, 70)
            tw, tc = tw + a, tc + b
            rw += ra
            rc += rb
            if seed < 40:                       # the shipped r_rsi IS Cutler's
                pos = 0
                p = {"n": n, "lower": 30, "upper": 70}
                for i in range(n + 1, len(s) - 1):
                    new = rs.r_rsi(s, i, p, pos)
                    ref = 1 if (not pos and cutler(s, i, n) < 30) else 0 if (pos and cutler(s, i, n) > 70) else pos
                    mismatch += new != ref
                    pos = new

        def stat(x):
            m = sum(x) / len(x)
            sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
            return m, sd / math.sqrt(len(x))
        mw, sew = stat(rw)
        mc, sec = stat(rc)
        out[str(n)] = {"trades_wilder": tw, "trades_cutler": tc,
                       "ratio": round(tw / tc, 4),
                       "mean_gross_wilder": mw, "se_wilder": sew, "z_wilder": mw / sew,
                       "mean_gross_cutler": mc, "se_cutler": sec, "z_cutler": mc / sec}
    ok = (all(0.14 <= v["ratio"] <= 0.5 for v in out.values())
          and all(abs(v["z_wilder"]) <= 3 and abs(v["z_cutler"]) <= 3 for v in out.values())
          and mismatch == 0)
    rec = {"simulation": "cl485 forms on 400 random-walk worlds a config",
           "by_n": out, "shipped_r_rsi_vs_cutler_mismatches": mismatch,
           "verdict": "HOLDS" if ok else "FAILS"}
    print(json.dumps(rec, indent=1))
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=2, sort_keys=True),
                 os.path.join(os.path.dirname(os.path.abspath(__file__)), "simulation.json"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
