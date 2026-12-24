"""R-CL1652-2 step 1, analytic (session A2, 2026-12-24). No store read.
Per find, under equal rates the find is in the learned arm with probability s (the learned arm's
share of looks). Under a rate ratio rho it is s*rho/(s*rho+1-s). The expected log likelihood ratio a
find carries (KL, nats) sets how many finds any one-sided sequential test needs: about
log(1/alpha)/KL (Wald's approximation). Weeks = finds needed / finds a week, the total find rate
scaled from today's measured 0.222 a week (m1.out), which is read as the rate at the CURRENT mix.
Run: py -3.14 research/data/R-CL1652-2/m3.py"""
import math
ALPHA_SIDE = 0.025
RATE_NOW = 0.222
for s in (0.65, 0.80, 0.90, 0.95):
    for rho in (1.25, 1.5, 2.0, 3.0, 5.0):
        p1 = s * rho / (s * rho + 1 - s)
        kl = p1 * math.log(p1 / s) + (1 - p1) * math.log((1 - p1) / (1 - s))
        need = math.log(1 / ALPHA_SIDE) / kl
        weeks = need / RATE_NOW
        print(f"s {s:.2f} rho {rho:4.2f}: KL {kl:.4f} nats/find, finds needed ~{need:6.0f}, "
              f"~{weeks:6.0f} weeks ({weeks / 52:4.1f} years) at {RATE_NOW} finds/week")
