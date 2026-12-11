# R-CL1409 part 1 — the dual versioned taxonomy has no history and no importer (F327, session A15, 2026-12-11)

Row CL-1409 (vault `05-build/open-items.md`), part (1): *"No module imports `prospecting/taxonomy.py`, so no
versioned taxonomy, drift record or bloc map exists"* (C-G19). Parts (2) and (3) were built at a5c0b858.
Measured data and scripts: `research/data/R-CL1409-p1/`. Tree 018ab6d4; live stores read 2026-12-11.

## Route

Claim: P-R20's dual versioned taxonomy is never cut and never recorded. FILE and QUOTE:
`adaptive_apex/prospecting/taxonomy.py`, *"a semantic label change is a NEW snapshot version (P-R20's 'drift
is a recorded version change'), never an edit"*; its only writer, `save`, overwrites one file and has no
caller. Step 1 (our data): no taxonomy store under `data/prospecting/` (listed 2026-12-11). Step 2 (the
docstring) says what the module is FOR (the winner's-curse denominator of P-R15 and drift of P-R20). Step 3
(provenance and scope): `FABRIC_TAIL_LINKAGE = 0.85` is *"a priori 0.85, grade E"*, justified by *"tail
correlation runs roughly double the full-sample figure on this universe"*. **R4 clause (c) applies:** a
declared a-priori figure explains the absence of a measurement, never the value. Measured here (below): at
0.85 every patch is its own bloc. The defect claim survives, and a second finding joins it.

## Differential

- **G-A: no caller and no store.** `grep` for an importer of `prospecting.taxonomy` over `adaptive_apex/`,
  `scripts/`, `tools/`: none (the row's own evidence; re-read at 018ab6d4).
- **G-B: the module's store cannot record versions.** `save` writes one JSON file over the last; a history of
  versions, which P-R20 requires, cannot exist through it even with a caller.
- **G-C: the cut at the ruled-a-priori linkage is vacuous on this universe.** Measured: the strongest tail
  link between any two of 48 patch baskets is 0.787 < 0.85, so every cut gives 48 singleton blocs, no drift is
  possible, and the effective patch count equals the patch count.
Separating evidence: G-A and G-B are read from the code; G-C is measured. G-A and G-B are this row's; G-C
bears on CL-1408, where the effective patch count enters the index, and is a new number in a decision path
there, so it is reported here and NOT changed.

## Gap

Missing: a versioned, append-only record of the taxonomy cut, written by the tick, with each version's drift
(patches added, removed, moved) and with the strongest measured link beside the linkage, so a vacuous cut
reads as vacuous. Today, in its absence: no taxonomy is cut, nothing records drift, and a reader of P-R15's
"effective patch count" has nothing to read.

## Classification

Not money, not an order, not the universe, not compliance, no new number. The cut uses the module's existing
linkage (0.85, unchanged); nothing in a decision path reads the history yet (CL-1408 is where that happens).
Engineering, not an ask. The tick wiring (`scripts/run_prospecting.py`) is held by A14 (F330) and waits for its
release; the module half is built now.

## Pre-mortem

Assume in a month this failed. Why? (i) The history logged a "version" every day because bloc labels renumber
(positional labels); (ii) it recorded 48 singleton blocs for a month and everyone read that as 48 independent
patches; (iii) a torn line from a killed tick broke the reader; (iv) the daily drift count was read as signal
when it was estimation noise; (v) the cut was too slow for the daily tick. Each is answered below or stated
as a limit: (i) drift by co-membership, a plant and a twin; (ii) `strongest_link` and
`linkage_above_every_link` on every row, a plant; (iii) `locked_append.append_line` and the NUL-safe reader
`jsonl_rows.lines`; (iv) stated limit, per Onnela et al.; (v) measured, 6.6 s per pass of 1,128 pairs.

## Research

Fetched 2026-12-11 by a research leg in this session. Grades by addendum 411's scale. All four read in full
text (arXiv versions; the published versions were not read).

| Grade | # | Source (for B: what is sold) | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S1 | Mantegna, "Hierarchical structure in financial markets", Eur. Phys. J. B 11 (1999), https://arxiv.org/abs/cond-mat/9802256 | full text (arXiv v1) | "With only a few exceptions the groups are homogeneous with respect to industry and often also subindustry sectors" (p.5) | Correlation clustering recovers semantic groups: the dual taxonomy's premise. A fixed-threshold union-find is a cut of this single-linkage tree at one level. |
| A | S2 | Onnela, Chakraborti, Kaski, Kertész & Kanto, "Dynamics of market correlations: taxonomy and portfolio analysis", https://arxiv.org/abs/cond-mat/0302546 | full text (arXiv v1) | "while some of the differences can reflect real changes in the asset taxonomy, others may simply be due to noise." (§VI, p.8); "an increase in window width renders the trees more stable" (§VI) | Drift between versions is partly noise and depends on the window: record it, do not call it signal. |
| A | S3 | Laloux, Cizeau, Bouchaud & Potters, "Noise dressing of financial correlation matrices", PRL 83 (1999), https://arxiv.org/abs/cond-mat/9810255 (the authors sold risk models, Science & Finance) | full text | "if T is not very large compared to N … the empirical correlation matrix is to a large extent random" (p.1) | **Argues the other way:** a threshold on noisy pairwise estimates inherits their noise; the bloc count rests on a few extreme pairs. |
| E | S4 | López de Prado & Lewis, "Detection of false investment strategies using unsupervised learning methods", Quant. Finance 19(9) (2019), preprint SSRN 3167017 (authors at AQR and Guggenheim, asset managers) | full text (preprint, third-party mirror) | "we consider clustering the strategies and using those clusters as a proxy." (§8.1); "the algorithm requires a user-set number of clusters K, which is not necessarily optimal a priori" (§8.1) | Clusters as the effective number of trials, for STRATEGY returns, validated only on the authors' synthetic blocks; argues against a user-fixed cut. Shapes, does not decide. |

**What the research settles for this build:** record versions and drift (S1, S2), and record beside each cut
what it rests on (S3: the cut rests on the strongest pairs, so the strongest link is the honest companion
figure). What it does NOT settle, and this build does not touch: whether 0.85, 0.70 or a data-chosen cut
(S4) is right. That is CL-1408's question, where the count enters the index.

## Reconciliation

- **Code:** the cut, the effective count and a one-file `save` exist; no caller; no history.
- **Vault:** P-R20 rules a dual VERSIONED taxonomy with drift a recorded version change; P-R15 rules the
  effective patch count by correlation clustering, *"no fourth copy"*.
- **Research:** S1 and S2 support versioned correlation taxonomies; S2 and S3 warn that change and thresholds
  carry noise.
- **Where they disagree, and why:** an UNBUILT intent (the ruled history never had a writer), and an
  ASSUMPTION the measurement overturns: the 0.85 basis ("tail runs roughly double the full sample") holds for
  the instrument-level universe it was measured on, not for equal-weight PATCH baskets, whose strongest tail
  link is 0.787 (full-sample 0.786). The scope of the provenance was instruments; the use is baskets.

## Own measurement

Measured on this tree, derived from data: `research/data/R-CL1409-p1/measure.py` over the live
`data/prospecting/universe_u-2026-12-11.json` (54 patches, 48 with cached series) and `data/cache/`
(output `measure_2026-12-11.txt`): basket histories 2,630 to 11,256 days (median 9,247); tail correlation over
936 measured pairs of 1,128: median 0.359, p90 0.565, p99 0.709, max 0.787; full-sample over 1,128 pairs:
median 0.234, p99 0.655, max 0.786. Blocs: 48 at linkage 0.85 and 0.95; 39 at 0.70 (largest 9 patches). Cut on
the first half of history against the whole at 0.85: 48 and 48 blocs, 0 patches moved. One pass of
`tail_correlations` on the 48 baskets: 6.6 s.

## Simulation

**Simulation leg (planted run):** tests/test_cl1409_taxonomy_importer.py. No figure, threshold or policy moves
in this build (the linkage is unchanged and nothing decides on the history yet), so no Monte Carlo is owed.
Plants P1-P3 RED on HEAD 018ab6d4 (`research/data/R-CL1409-p1/plants_on_head_018ab6d4.out`, 5 failed), 5/5
after. The scenarios the research raised: positional relabelling read as drift (S2's noise, the twin), a cut
that groups nothing read as independence (S3, P1's `linkage_above_every_link`).

## Break-test before adopting

- *Reused holdout / hindsight labels / small N per cell / uncounted trials:* nothing is fitted or judged.
- *Cost differences:* none; no figure.
- *A settled ruling it re-opens:* none. P-R20 and P-R15 are built toward; the linkage is not changed.
- *An existing module it duplicates:* none. It reuses `tail_correlation.tail_clusters` and `tail_correlations`
  (no fourth copy), `locked_append.append_line` and `jsonl_rows.lines`. `save`/`load` are left as they are.

**Agreement:** the legs agree that the taxonomy should be versioned with drift recorded and that each cut
should carry what it rests on. The code has the cut and no history. The ruling asks for versions. S1 and S2
version correlation taxonomies. The planted run shows relabelling is not drift and a vacuous cut is flagged.
They DISAGREE on the linkage. The ruled-a-priori 0.85 cuts nothing on this universe (measured max 0.787).
S3 says any fixed threshold rests on noisy extremes, and S4 argues against a user-set cut. That
disagreement is CL-1408's to resolve, where the count is used, and is reported there.

## Stated limits

The history records drift without a noise baseline (S2). The cut uses each basket's full cached history,
the series C-O10 already uses; a window would be a new number. Baskets join on dates across calendars
(crypto seven days, equities five), as `tail_correlations` aligns them. The wiring waits on A14's F330
release of `scripts/run_prospecting.py`.

*Dated addition, 2026-12-11 (session A15):* the tick wiring landed after A14 released `scripts/run_prospecting.py`
(F330, 738b0c3b). The allocator builds each patch basket once, and C-O10's diversification and the taxonomy
read the same baskets. It cuts at the module's linkage, records a version only on drift, and prints the
bloc count and strongest link. A misuse (an empty universe, a tail-estimator refusal) is printed and the tick
goes on. Plant P4, an AST read of the runner's calls, is RED on 738b0c3b and GREEN after
(`research/data/R-CL1409-p1/plant_p4_on_head_738b0c3b.out`). Cost: one extra `tail_correlations` pass,
6.6 s a tick (measured above).
The first focused run of the wiring found two reds, both from the loop census. Once the module was on the
fabric tick's path, `history` parsed lines without the guarded reader (CL-544), and the pre-existing `save`
wrote its file in place (F98). `history` now reads through `jsonl_rows.rows`, and `save` writes through
`durable_replace.write_text`. Both census tests are green (`research/data/R-CL1409-p1/focused_wiring.txt`,
the rerun).
