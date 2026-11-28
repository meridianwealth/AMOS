"""CL-704 break-test on the REAL path (scratch, session A3, 2026-11-13).

Leg 1: the real _evidence_sizing -> eligibility_from_evidence, every bar, on
       sample paths, agrees bar-for-bar with the vectorised arithmetic (so the
       MC's A0 is the code), and shows whether the code gates on the floor.
Leg 2: all holders (fresh, from n=2), nulls, zero drag; normal and t(3) tails;
       A0 as shipped (no floor gate), A0 with floor, A1 anytime-valid with a
       PLUG-IN variance (the real path has no known sigma), A2 single look 1260.
"""
import math, sys
import numpy as np
sys.path.insert(0, ".")
from adaptive_apex.testing.evidence_sizing import _evidence_sizing, Z_95
from adaptive_apex.testing.scheduler import eligibility_from_evidence

H, FLOOR, RHO, A1S = 1260, 30, 100.0, 0.025

def vec(r):
    n = np.arange(1, r.shape[1] + 1)
    s = np.cumsum(r, 1); s2 = np.cumsum(r * r, 1)
    m = s / n
    var = np.maximum((s2 - n * m * m) / np.maximum(n - 1, 1), 1e-300)
    sd = np.sqrt(var)
    a0 = (m - Z_95 * sd / np.sqrt(n) > 0) & (n >= 2)
    b = np.sqrt((n + RHO) * (np.log((n + RHO) / RHO) + 2 * math.log(1 / A1S)))
    a1 = ((s - sd * b) / n > 0) & (n >= FLOOR)
    return n, a0, a1

def first(mask):
    hit = mask.any(1)
    return np.where(hit, mask.argmax(1) + 1, -1)

def leg1(rng):
    bad = 0; early = 0
    for _ in range(6):
        r = rng.standard_normal(300) * 0.01
        _, a0, _ = vec(r[None, :])
        for k in range(2, 301):
            es = _evidence_sizing(list(r[:k]))
            ok, _ = eligibility_from_evidence(es.as_record())
            if ok != bool(a0[0, k - 1]):
                bad += 1
            if ok and es.status == "UNSIZED_BELOW_FLOOR":
                early += 1
    print(f"leg1: real vs vectorised disagreements={bad}; eligible while UNSIZED_BELOW_FLOOR bars={early}")

def wilson(k, n):
    p = k / n; z = 1.96; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h

def leg2(rng, dist, N=4000):
    if dist == "normal":
        r = rng.standard_normal((N, H))
    else:
        r = rng.standard_t(3, (N, H)) / math.sqrt(3.0)
    n, a0, a1 = vec(r)
    floor = n >= FLOOR
    one = (r[:, :1260].mean(1) - Z_95 * r[:, :1260].std(1, ddof=1) / math.sqrt(1260)) > 0
    arms = {"A0 shipped (no floor gate)": first(a0) > 0,
            "A0 with floor": first(a0 & floor) > 0,
            "A0 first 30 bars only": first(a0[:, :FLOOR - 1]) > 0,
            "A1 plug-in var": first(a1) > 0,
            "A2 one look 1260": one}
    for k, v in arms.items():
        p, lo, hi = wilson(int(v.sum()), N)
        print(f"  {dist:6s} {k:28s} {p:.4f} [{lo:.4f},{hi:.4f}]")

def leg3(rng, dist, N=2000, mu=0.0, step=21):
    """After the F178 build: the BUILT evidence_sizing -> eligibility_from_evidence,
    asked monthly from the floor, at the window close and 12 months past it. Before the
    close every look is refused by construction (g62_lower_95 is None), so monthly looks
    lose nothing that daily looks would find."""
    from adaptive_apex.testing.evidence_sizing import evidence_sizing, G62_WINDOW_BARS
    L = G62_WINDOW_BARS + 252
    looks = sorted(set(range(FLOOR, L + 1, step)) | {G62_WINDOW_BARS, L})
    hits = 0
    for _ in range(N):
        if dist == "normal":
            r = rng.standard_normal(L) * 0.01 + mu
        else:
            r = rng.standard_t(3, L) / math.sqrt(3.0) * 0.01 + mu
        r = list(r)
        for k in looks:
            if eligibility_from_evidence(evidence_sizing(r[:k]).as_record())[0]:
                hits += 1
                break
    p, lo, hi = wilson(hits, N)
    print(f"  leg3 built {dist:6s} mu={mu:<7} {p:.4f} [{lo:.4f},{hi:.4f}] of {N}")


if __name__ == "__main__":
    rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 704)
    if "--built" in sys.argv:
        for d in ("normal", "t3"):
            leg3(rng, d)
        leg3(rng, "normal", N=500, mu=0.001)
    else:
        leg1(rng)
        for d in ("normal", "t3"):
            leg2(rng, d)
