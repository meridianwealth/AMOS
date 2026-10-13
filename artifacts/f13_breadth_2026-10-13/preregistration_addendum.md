# F13 pre-registration ADDENDUM (2026-10-13) — written BEFORE any run

The first file (`preregistration.md`, sha1 in `prereg_sha1.txt`) is unchanged.
This block is added after the breadth literature returned and before
`scripts/mc_f13_breadth.py` was first run. Its sha1 is in `prereg_addendum_sha1.txt`.

## D7 · R5's never-fall on CLUSTER REPRESENTATIVES

Grounds (research note §1): small correlation eigenvalues are spreads between
near-duplicates (Plerou et al. 2002 PRE; Bouchaud-Potters 2009), so the ruled
effective rank over the full spectrum falls when a duplicate is pruned with no
source lost. Reading R-F13-2: the never-fall comparison is the SAME ruled
statistic (exp-entropy of correlation eigenvalue shares) computed over cluster
representatives — streams grouped by average-linkage hierarchical clustering on
correlation distance sqrt(0.5 x (1 - rho)), cut at rho 0.50 (the level F04's
pre-registration chose a priori as "half of addendum 533's within-theme 0.70"),
each cluster represented by the equal-weight mean of its standardised members.
The FALL rule is D2's (paired, -1.645 x paired block-bootstrap sd), applied to
this representative rank.

On D2's planted worlds:
- HONEST iff act A (rho 0.999 duplicate removed) reads FALL <= 5% (+2 se), act
  C (one member of a rho-0.85 cluster removed) reads FALL <= 5% (+2 se), and act
  B (a distinct cluster's only member removed) reads FALL >= 80%.
- If act C still FALLs above 5% the reading is DROPPED and the collision is
  reported unresolved.
- Real data, reported: the representative rank of the 16-family book vs the
  capped book on CL-18's five series.
