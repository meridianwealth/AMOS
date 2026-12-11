# R-CL1137 round 2 — exploration outputs (session A13, 2026-12-11)

EXPLORATION, not a gate: these runs chose what to test and were not pre-registered. Each script
imports gate 2's world (`scripts/mc_r_cl1134_1b_maturation.py`, 2982049a) unchanged; seeds are
fixed in each script, so a rerun reprints these lines. Spearman = mean over 8 worlds of the
correlation between a patch's reader value and its q (criterion (e)'s statistic).

e1.py (mixed world, no leg withheld, seeds 1134/1401/7, year 7, mean of 24 worlds):
    sign_Rd3 0.212 · raw_mean 0.268 · shrunk n/(n+4) 0.288 · post_P 0.287 · outcomes per patch 6.9

e2.py (mixed world as the gate runs it, every 3rd leg withheld, year 7):
    seed      post_P  EB
    1134      0.321   0.322
    1401      0.299   0.298
    20261211  0.123   0.132
    5         0.180   0.181
    6         0.370   0.365

e3.py (soft labels from a 2-component normal mixture fit by EM over all matured outcomes):
    mixed: 1134 0.049 · 1401 0.111 · 20261211 0.017 · 5 0.205 · 6 0.127 · 8 0.210
    zero:  1134 -0.010 · 1401 0.037 · 20261211 0.102 · 5 -0.051 · 6 0.091 · 8 0.008

e4.py (EB magnitude reader against the horizon; hand-offs continue until horizon - 3 years;
(Spearman, matured outcomes per patch) per seed 1134 / 1401 / 20261211 / 5 / 6):
    7 years   (0.322, 4.4) (0.298, 4.7) (0.132, 4.4) (0.181, 4.3) (0.365, 4.4)
    10 years  (0.451, 8.2) (0.222, 8.0) (0.307, 8.0) (0.371, 8.0) (0.520, 8.1)
    14 years  (0.537, 12.9) (0.355, 13.5) (0.499, 12.9) (0.335, 12.9) (0.408, 13.3)
