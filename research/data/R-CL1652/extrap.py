"""R-CL1652-1 results: the pre-registered EXTRAPOLATION (section 4 (b)), analytic, not simulated.
Power of learning_control.verdict at c = 0.20 in W+ by phase n, with the reads' spend held at the
gate's 0.05 / 8 per read, learned finds ~ Poisson(lam_l * n), control finds ~ Poisson(lam_c * n),
and a single read at phase n (an approximation: the gate stops at the first WORKS of up to n reads, so
this UNDERSTATES power by the earlier reads). Usage: py -3.14 research/data/R-CL1652/extrap.py LAM_L"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from adaptive_apex.health import learning_control as lc
LOOKS, C = 13040, 0.20
lam_l = float(sys.argv[1])                      # the gate's learned finds a phase at c = 0.20 in W+
n_c = C * LOOKS
lam_c = n_c * (2 * 4.8e-04) / 15                # control spread equally over 15 arms, 2 good
def pois(k, m):
    return math.exp(-m + k * math.log(m) - math.lgamma(k + 1)) if m > 0 else float(k == 0)
for n in range(4, 25, 2):
    nl, nc = (LOOKS - n_c) * n, n_c * n
    pw = 0.0
    for fl in range(0, int(lam_l * n * 4) + 20):
        for fc in range(0, 25):
            if lc.verdict(fl, int(nl), fc, int(nc)) == lc.WORKS:
                pw += pois(fl, lam_l * n) * pois(fc, lam_c * n)
    print(f"phase {n:2d}: approx power {pw:.3f}")
