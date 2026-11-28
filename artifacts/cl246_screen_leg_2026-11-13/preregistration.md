# CL-246 — R2's screen leg, measured before it is decided (pre-registration)

Written by scripts/mc_cl246_screen_leg.py BEFORE its first run, from the module's own
docstring and constants; the sha256 of this text is recorded in every result.

Ruling: ledger addendum 1006 (Hussain, 2026-10-30, "yes"). Both bars are Hussain's, set after
he reads the table. NO THRESHOLD IS ADOPTED BY THIS MEASUREMENT.

Fixed before the run: horizon 13 weeks; marking schemes single@4, resit@8, weekly (primary:
weekly, what the code permits today); readings literal@{0.0001,0.001,0.005,0.05},
bhy@{0.01,0.05,0.10,0.20}, bh@ the same; edge shares 0.05/0.10/0.25 at the as-passed and
half edge; rule correlation 0 and 0.5 in the KC4 pool; seeds 20261113 and 20261114.

Materiality: a reading's fake rate or miss rate is reported to 4 places; a difference
between two readings is read only where it exceeds 3 binomial se at 600 families a world
(about 0.06 at a rate of 0.5, 0.02 at 0.05). SPA power is read at 150 replications a point
(se about 0.04); a move under 0.08 is reported as no measurable move.

Invariants I1-I5 as the module states them; any RED means the table is not read.
