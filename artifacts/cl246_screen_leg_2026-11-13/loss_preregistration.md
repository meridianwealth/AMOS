# CL-246 — the admission setting by expected loss (pre-registration)

Written by scripts/mc_cl246_loss.py BEFORE any loss was computed. Read before it: the admission table of
addendum 1205 (fake rates, misses, SPA curves, on seeds 20261113 and 20261114) and the downstream rates
named in the module docstring. Not read before it: any value of F, R or L.

Loss L = pi0 * w * F + (1 - pi0) * R, in confirmations reaching money per arrival; F and R as the module
states. Central weights w = 1, pi0 = 0.75; varied w in {0.5, 1, 2, 4}, pi0 in {0.5, 0.75, 0.9}.
Two arms: A (the pipeline as built: judge, T1 stop-out, a T2 gate with no returns test) and B (A, then
G6-2's single look, false confirm 0.0245 and power 0.40 — not on the money path today).

Selection rule, per arm: least L at the central weights, at the HALF edge, averaged over edge shares
0.05/0.10/0.25 and seeds 20261113 and 20261114, over 7 literal levels, 11 BHY and 11 BH levels and three
marking schemes (99 settings). Flatness: every setting within 10% of the least L. Robustness: the argmin
at each of the 12 weight pairs. A fresh seed (7) is reported, not used to choose.

ONE recommendation is carried: the arm-A choice if it is also within 10% of the least L in arm B, else both
are carried with the precondition (G6-2 wired) named. No setting is adopted by this measurement.
