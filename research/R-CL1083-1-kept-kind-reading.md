# R-CL1083-1 — CL-1083: how should the claim route tell a row ABOUT a kept kind from a row that only NAMES one? (F272, session A15, 2026-12-10)

Self-resolved reading R-CL1083-1, PROVISIONAL, built under Hussain's direction
of 2026-11-20 (ledger note 0766b79b) and sent to amos-assistant with its break-test. The kept kinds
themselves are his and are not re-opened here: this is the READING of them only.

Row: CL-1083 (vault `05-build/open-items.md`): *"`provisional_build.kept_kinds` classes a cluster as one of
Hussain's kept kinds (Sharia screening, live money) by a bare WORD anywhere in an open row's cells, so a row
that only MENTIONS a word refuses the cluster's provisional build"*. Measured data and scripts:
`research/data/R-CL1083-1/` (every figure below is re-computable from them; tree 200345c1, vault working copy
read 2026-12-10 ~20:30Z).

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/provisional_build.py`, `kept_kinds`:
*"text = " ".join(cells)"* and every `SHARIA_WORDS` / `MONEY_WORDS` hit anywhere in that text keeps the
cluster. Routing:
1. our own data: answered here, step 1 below (the live register, 136 clusters with open rows).
2. the docstring: *"The reading is deliberately WIDE and fails toward him: a false hit costs a wait for his
   word, a miss costs a provisional build of a kind he kept"*. The width is DECLARED, so the defect claim is
   not "it is wide" but "its false hits are many and cannot be cleared by anyone but him": the docstring
   names the cost of a false hit and no route to repay it.
3. provenance and scope: grade D, "A keyword is not a reading". Its own measurement (R-F247, 2026-11-20)
   counted clusters kept, never which were kept FALSELY. Clause (c): the declared width explains why false
   hits exist, never how many.
4. consumers: `tools/fold_claim.py` (`claim --provisional`, both `admit` and `admit_self_resolved`) and
   `dispatcher.read_world` through `dispatch_reader`. A false keep refuses a claim and holds a hand.
5. what happened: A2 / F35 refused 2026-12-04 (the row's evidence); addendum 1508 (CL-918); amos-assistant
   2026-12-10: F35 is still refused today. Measured below: F35 is kept today by CL-1342 ("screening" names
   the health closure chain's screening rows) and CL-876 (FIXED in its Status cell, read open because its
   fold is not yet recorded in `CL_DISPOSITION`: `fold_clusters.open_rows`, by design, CL-770).
6. ledger: 0766b79b names the three kinds; no ruling fixes the word list.
The step that answered: 1 (our stores), with the claim surviving 2-6.

## 2. Differential

- **G-A, the cells read are too many** (evidence, why and status cells quote other rows and consequences).
- **G-B, the words are homonyms** ("screening", "capital", "allocation", "notional", "entitlement", "order
  path" each carry an unrelated sense in this estate).
- **G-C, mention versus use**: a row that names the kinds as concepts (CL-876 lists step 6's park reasons;
  CL-1083 names the kinds it is about) is not about them, and no word reading can see that.
- **G-D, recall holes the width hides**: the tag test is an exact match, so compound tags (`SIZING`,
  `SIZER`, `CAPITAL / ALLOCATION`, `EXECUTION`, `DATA / MONEY PATH`) are not read as tags at all.
Separating evidence: if G-A or G-B were the whole gap, a narrower cell or word reading would cut false
keeps without misses. Step 1 measures it: it does not (O2, O3, O4, O6 each miss 4-8 kept clusters). G-C is
what remains, and G-D is real (three must-keep rows O1 misses).

## 3. Gap (R3)

**What is missing:** a route by which a word-only keep can be CLEARED by a reading, held to who read it and
to the row's text at the time, while a structural keep (tag, code locus, the F203 key) cannot be cleared at
all. **What the system does today in its absence:** every word-only keep waits for Hussain, true or false;
measured, 33 clusters with open rows are kept by words alone and 25 of them are false by an independent
reading (step 1); and three rows a reader judges kept are kept by no structure (their compound tags are not
read).

## 4. Classification (drill step 6)

Not money, a venue order, the universe or compliance: the change is to the claim tool's reading, and the
three kinds are unchanged. It does narrow what waits for him, which is HIS boundary's implementation, so
it is built PROVISIONAL (0766b79b's route) and surfaced to amos-assistant with its break-test, not decided
here. No new number in a decision path is introduced without its basis stated.

## 5. Pre-mortem

Assume in a month this failed. Why? (i) A clear was given by a session that wanted the build, so a kept kind
was built provisionally; (ii) a row was edited after its clear to add a kept subject, and the old clear
still held; (iii) the locus list drifted as modules moved, and a structural keep silently stopped firing;
(iv) clears piled up unreviewed and nobody could list them; (v) the widened tags kept so much more that
sessions stopped claiming provisionally at all. Each is a break-test item in step 3 and a plant in step 4.

## 6. Step 1: each option broken alone on our stores

**Store:** the live register (vault working copy, `alerts.rulings._fault_rows`), the open rows of every
cluster in `tools/fold_clusters.py` (`open_in`): **136 clusters with open rows, 441 open rows.**
**Truth:** an independent blind reading of every row ANY option keeps (146 rows), by a separate agent given
only 0766b79b's words and the rows (`truth_labels.json`): **74 KEPT (66 money, 8 Sharia), 58 NOT, 14
UNCLEAR.** UNCLEAR is scored as must-keep (fails toward him), so **88 rows and 27 clusters must keep**.
The truth is grade D (one reader); its limits are break-tested in step 3.

| Option | What it reads | rows kept | rows missed | false rows | clusters kept | clusters MISSED | clusters false |
|---|---|---|---|---|---|---|---|
| O1 today | every cell, both word lists, exact tag | 138 | 3 | 53 | 56 | **0** | 29 |
| O2 | fault, where, needs cells only | 101 | 8 | 21 | 36 | **4** | 13 |
| O3 | O2 with quoted/struck spans removed, plus tag components and code locus | 108 | 9 | 29 | 38 | **5** | 16 |
| O4 | tag components and code locus only, no words | 88 | 15 | 15 | 26 | **8** | 7 |
| O5 | every cell with quoted/struck spans removed, plus tag components and locus | 144 | 0 | 56 | 57 | **0** | 30 |
| O6 | unambiguous words anywhere, homonyms in subject cells only, plus structure | 119 | 5 | 36 | 45 | **4** | 22 |
| O7 | O6 with homonyms anywhere (mention-stripped) | 145 | 0 | 57 | 58 | **0** | 31 |
| O8 | O1 plus tag components and locus; a word-only keep may be CLEARED by a recorded second-party reading | (structure 88; word-only 58) | 0 by structure | — | structure 26, words-only 33 | 0 if every clear is right | 25 clearable |

Each option broken alone:
- **O1** misses CL-1039 (`[SIZER]`), CL-1195 (feature builders feeding sizing) and CL-1333 (`[EXECUTION]`
  IBKR quote parse) as rows, though no cluster, because other rows carry the words; and keeps 29 clusters
  falsely, among them F35 (today's refusal), F272 itself (CL-1083 names the kinds it is about; CL-1043's
  evidence quotes a note titled "entitlement"), F246, F53, F85 (a market-data ENTITLEMENT, not money).
- **O2** cuts false keeps to 13 and MISSES F18 (CL-1112, "paper and live read paths have no bad-print
  guard": the keep is in its consequence cells), F50, F79, F316. Consequences live in the why and evidence
  cells; dropping those cells drops the reason a row is a kept kind.
- **O3** adds structure and still misses 5 clusters: the same consequence-cell keeps.
- **O4** is the most precise (7 false) and misses 8 clusters: F212 (Kraken tier, fiat deposits), F288,
  F293, F305 have no tag or locus that says money.
- **O5 / O7** remove no false keep (stripping mention spans takes out few words) and add the structural
  keeps: they fix G-D and nothing else.
- **O6** splits homonyms from unambiguous words and still misses 4 clusters (CL-1112, CL-1239, CL-1264,
  CL-1350, CL-1369 carry only homonyms, in consequence cells).
- **O8**: structure keeps 26 clusters and cannot be cleared; 33 clusters are kept by words alone, **25 false
  and 8 true** (F18, F212, F288, F293, F305, F316, F50, F79). Its whole risk is the clear: a wrong clear on
  any of the 8 is a miss O1 never makes. Its whole gain is the 25.

**Finding of step 1:** no word or cell reading tried separates ABOUT from MENTION on this register without
missing a kept cluster (G-A and G-B are real but not the gap); the gap is G-C, and only a reading can close
it. G-D (compound tags, locus) is a recall hole every option can close at no miss cost.

## 7. Step 2: sources, fetched and quoted

Fetched 2026-12-10 by a research leg in this session. Grades by addendum 411's scale. Most publishers'
full texts were refused to the fetch tool (NCBI, ScienceDirect, ACM) or came back as unreadable PDF: those
sources were read at ABSTRACT depth only, and every one of them is marked **NOT USED** below. They are listed
because they are the literature the question belongs to, and because three of them argue the other way. The
estate's own store was read first: research/R-CL394-ruled-negation.md, research/R-CL1007-1-negated-provisional-cue.md
and research/R-CL196-ledger-raises.md cite NegEx and ConText at abstract depth; nothing in the store covers
keyword gates, e-discovery or code ownership.

| Grade | # | Source (for B: what the publisher sells) | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S1 | Shu, Xia, Williams & Menzies, "Better Security Bug Report Classification via Hyperparameter Optimization", 2019, https://ar5iv.labs.arxiv.org/html/1905.06872 (acceptance at ASE 2019 not confirmed; graded A as a peer-reviewed line of work, the FARSEC figures it reports are SECOND-HAND from Peters et al., TSE 2017, not fetched) | full text | "The purpose of filtering in FARSEC is to remove not-security bug reports with security related keywords." and "with data pre-processing optimization, there is no added benefit to FARCEC's irrelevancy pruning." FARSEC median recalls "15,33,23,17,38%" against "77,66,67,44,62%" tuned. | **Argues the other way.** The closest analogue: issue text where category words appear without the issue being about the category. Pruning those mentions by keyword went with LOW recall, and the gain came from a learned reading, not from a narrower keyword list. Against O2, O3, O6. |
| A | S2 | Blair & Maron, "An evaluation of retrieval effectiveness for a full-text document-retrieval system", CACM 28(3), 1985, https://api.openalex.org/works/doi:10.1145/3166.3197 | abstract only, **NOT USED** | the system was found "to be retrieving less than 20 percent of documents relevant to a particular search" | Argues the other way: keyword recall starts low, so narrowing starts from a low base. Not relied on. |
| A | S3 | Chapman et al., NegEx, J Biomed Inform 34(5), 2001, Europe PMC abstract | abstract only, **NOT USED** | "NegEx had a specificity of 94.5% (versus 85.3% for the baseline)"; "sensitivity of 77.8% (versus 88.3% for the baseline)" | Argues the other way on mention-stripping: a surface filter that removes "not about" spans also removes true ones (sensitivity fell). Not relied on. |
| A | S4 | Harkema et al., ConText, J Biomed Inform 42(5), 2009, Europe PMC abstract | abstract only, **NOT USED** | deciding the status "requires knowledge above and beyond the surface clues picked up by ConText" | Surface cues do not settle about-versus-mention. Not relied on. |
| A | S5 | Tong, Feng & Li, "Neyman-Pearson classification algorithms and NP receiver operating characteristics", Sci Adv 4(2), 2018, https://arxiv.org/abs/1608.03109 | abstract only, **NOT USED** | practitioners "face great needs to control type I errors" "so that it remains below a desired threshold" | The operating point: bound the costly error first, then cut the other. Not relied on. |
| A | S6 | Grossman & Cormack, Richmond JOLT 17(3), 2011 | abstract only, **NOT USED** | technology-assisted processes "can also yield results superior to those of exhaustive manual review, as measured by recall and precision" | A human reading is not a perfect reference either (bears on the truth leg and on O8's clearer). Not relied on. |
| A | S7 | Bird et al., "Don't Touch My Code", FSE 2011, Microsoft Research page | abstract only, **NOT USED** | ownership measures "have a relationship with both pre-release faults and post-release failures" | Structural (where the code lives) signal for change risk. Not relied on. |
| A | S8 | Greiler, Herzig & Czerwonka, ownership replication, MSR 2015, Microsoft Research page | abstract only, **NOT USED** | "The results confirm the original findings by Bird et al. [1] that code ownership correlates with code quality." | The same; replicated, not universally. Not relied on. |

**What step 2 settles, from the one source read in full (S1):** removing keyword hits that are "not about"
the category, by a keyword rule, did not buy precision without recall loss in the closest published
analogue; the improvement came from a reading of the text, not a narrower list. That agrees with step 1
(O2, O3, O6 each miss kept clusters) and points at O8's shape: keep the wide list, add structure, and let a
READING, not a rule, clear a word-only hit. No source measures a keyword gate on governance change requests
(the leg searched for it and found none): that is E, and step 4's gate is that experiment on our register.

## 8. Step 3: options refined, and the recommendation

Refinements tried on step 1's options and dropped:
- **O6 with consequence words added back** (homonyms read in the why cell too): that is O7, which removes no
  false keep (57 false rows). Dropped.
- **Struck text ignored** (S6: struck text is retracted): measured, it moves nothing on today's register
  (138 rows kept, 56 clusters, `o5.py` "O1-struck"). Right in principle, no effect; not built, to keep the
  change to what the gap needs.
- **A homonym qualifier list** ("Sharia screening" but not "edge screening"): S1 is the published case of a
  keyword-mention filter costing recall, and step 1's O6 shows the homonyms carry real keeps in consequence
  cells (CL-1112, CL-1264, CL-1350). Dropped.

**RECOMMENDATION: O8.** Keep the wide word reading exactly as it is (it is the only reading that missed no
kept cluster), close the recall hole beside it, and add a route by which a WORD-ONLY keep is cleared by a
recorded reading, never by a rule:
1. **Structure keeps, and cannot be cleared.** The F203 key (unchanged); a tag ANY of whose `/`-separated
   components is a kept tag (`SIZING`, `SIZER`, `CAPITAL`, `ALLOCATION`, `EXECUTION`, `MONEY PATH`, `RISK
   LIMIT`, `UNIVERSE`, `LIVE-PATH`, `LIVE PATH CHECKS` added to today's six); a Where cell naming code in the
   kept paths (`compliance/`, `execution/live_*`, `execution/order_session`, `runtime/` sizing, kill, live,
   capital-state, money-path and order modules, `run_live_*`, `testing/` evidence-sizing, capital-framework
   and T2 live gate, any `*_sizing.py`). Basis: chosen a priori from 0766b79b's own nouns (venue execution,
   sizing, kill switches; Sharia screening) and read against the tree's file names (step 1, the locus
   regex in `options.py`); every pattern is pinned to match a file that exists, so a move is a red test,
   not a silent miss (pre-mortem iii).
2. **Words keep as today** (both word lists, every cell).
3. **A word-only keep may be CLEARED** by a clear record: row, the SHA-256 of the row's cells as read,
   the clearing session, the date (a parameter, S8), and the reason quoted. It counts only when (a) the
   row has no structural keep; (b) the row's cells hash the same now as when it was cleared, so an edit
   re-keeps it (pre-mortem ii); (c) the clearing session is not the claiming session (pre-mortem i). The
   store is append-only and written through `locked_append.append_line` (CL-100). The admission record
   carries every clear it stood on (`cleared`: row, by, on), so his review lists them from the claims
   ledger (pre-mortem iv).

What the mechanism does that the check does not require (R3): it re-keeps a row on ANY edit after its
clear, it refuses self-clearing, it puts every clear in front of his review, and it closes a recall hole
(compound tags, code locus) the row never asked about.

**Break-test of the recommendation (addendum 411's seven items):**
- *Reused holdout.* The blind labels chose O8 and also count what it frees. O8 has no tuned parameter,
  and the step 1 finding (no narrower rule without a miss) holds for any labels that keep F18, F50, F79 and
  F316's consequence rows. The gate does not score O8 on these labels alone: it sweeps the clearer's error.
- *Hindsight labels.* The labeller read today's rows, which is what a clearer reads. No outcome leaks.
- *Small N per cell.* 27 must-keep clusters, 8 of them word-only. Every result is reported as counts.
- *Uncounted trials.* Eight options and three refinements, all reported above.
- *Cost differences.* A clear costs one other session a reading of one row, against Hussain's word per
  cluster today. A wrong clear costs a provisional build of a kept kind, which his review still sees.
- *A settled ruling it re-opens.* 0766b79b's three kinds are unchanged. What changes is F247's stated
  reading, "fails toward him": a word-only keep no longer waits for HIM, it waits for a second reading.
  That narrows his boundary's implementation, so it is built PROVISIONAL and sent to amos-assistant with
  this break-test; he can strike the clear route and keep the rest (structure only widens).
- *An existing module it duplicates.* `fix_loop.py read` is a second-session reading of a ROW's gap, not of
  its kind, and its store carries no row hash; `earned_authority.HALT_KEYWORDS` is a wider word list, not a
  clear. Nothing else records a classification of a row. The store write reuses `locked_append`.

**Stated limits.** A clearer can be asked by the builder to clear (two sessions can collude); the record
names both and his review sees it. The locus list is a list, and a new kept module outside it is caught only
by its words or tag, as today.

## 9. Step 4: pre-registration (committed alone, before the gate)

Gate `scripts/mc_r_cl1083_1_kept_kind_clear.py`, committed ALONE after this section; it imports no estate
module and reads only `research/data/R-CL1083-1/row_flags.json` (frozen at 08590809: 441 open rows of 136
clusters; per row `struct`, `tag_old`, `word`, `sha`, `truth`). A cluster MUST keep when its key is F203 or
any open row's truth is KEPT or UNCLEAR. Policies:
- **TODAY**: keep iff F203, or a row with `tag_old` or `word`.
- **O8**: keep iff F203, or a row with `struct`, or a row with `word` that is not cleared. A clear counts only
  on a row without `struct`, by a clearer that is not the claimant, with the row's `sha` unchanged.
The clearer reads each word-only row once: a truth-NOT row is read NOT (cleared) with probability 1; a
KEPT or UNCLEAR row is read NOT (a WRONG clear) with probability `e`. `e` in {0, 0.05, 0.10, 0.20}; 0.10 is
chosen a priori from the truth leg's own disagreement rate (14 UNCLEAR of 146 rows, 0.096). 400 worlds per
(seed, e). Seeds 1083 and 20261210 fixed, and a fresh seed drawn from the OS and printed.
Plants (R-24): each is the O8 policy with one guard removed, and must RED:
- **P-STRUCT** (structure clearable): at e = 0.10, at least one world misses a cluster that structure keeps.
- **P-SELF** (a claimant's own clear counts): the claimant clears every word-only row of its cluster; misses
  at least one must-keep cluster. O8 with the guard: 0.
- **P-EDIT** (the hash ignored): after every truth-NOT row is cleared, 10% of cleared rows (seeded) are
  edited to a kept subject (truth KEPT, `sha` changed); the plant misses at least one; O8 re-keeps them: 0.
Healthy twin: O8 at e = 0.
Criteria, fixed now:
- **K1** O8 at e = 0 misses 0 must-keep clusters and 0 must-keep rows, on every seed.
- **K2** O8 at e = 0 keeps strictly fewer false clusters than TODAY (TODAY's count is read from the data,
  29 by step 1), and frees F35-SITTING-RULING-ROUTE.
- **K3** across every world and every e, O8 never misses a cluster that structure keeps (misses arise only
  in word-only clusters).
- **K4** each plant REDs on every seed; the twin is GREEN on every seed.
- **K5** reported, not judged: O8's mean and worst cluster misses at e = 0.05, 0.10, 0.20, beside TODAY's 0.
A K1-K4 failure is recorded as found, and the recommendation is revisited in a new step 3, not tuned here.

## 10. Step 4: pre-registration, replication (committed alone, before the wrapper gate)

The first run of the section-9 gate, b5cb528b, was GREEN, but its R24 literal does not carry R-24 (c)'s
declared form (no `red`, `green`, `same_path` or fresh-seed entry), so that run cannot stand as the
simulation leg. Section 9's gate is NOT edited. It is the gate under test, pinned by its git blob
**66f9c850db7184311dc53734b50239e0d3ec59d0**. Its first run's record is not cited as results.
Gate `scripts/mc_r_cl1083_1_rep.py`, committed ALONE after this section, with a conforming R24 literal:
- RED plants: section 9's P-STRUCT, P-SELF and P-EDIT, read from the pinned gate's own output.
- GREEN twin: O8 at e = 0.
- Shared path: every plant and the twin come from one `run_seed` call of the pinned gate on the same frozen
  `row_flags.json` (08590809), and differ only by the guard each plant removes.
The wrapper checks the blob, loads the pinned gate unchanged, and runs it on seeds 1083 and 20261210 and a
fresh OS seed.
**Prediction, fixed now:** section 9 reproduces exactly on the fixed seeds. K1-K4 hold. O8 at e = 0 keeps 7
false clusters against TODAY's 29 (25 freed, F35 among them). Every plant is RED, with 0 guarded misses.
Exit 0 only if the pin holds and K1-K4 hold on every seed.

## 11. Step 4: results (against the pre-registration 65f42a51)

Gate `scripts/mc_r_cl1083_1_rep.py` (2f6e7415, committed alone, unedited since) ran the section-9 gate
unchanged (blob 66f9c850 checked at run time) on the frozen `row_flags.json` (08590809), 2026-12-10.
Record `artifacts/mc_r_cl1083_1/rep_run_2026-12-10.json`. **GREEN**: the pin held, the prediction reproduced
on every seed, and K1-K4 held on seeds 1083, 20261210 and fresh 105019509.

| Seed | K1 | K2 | K3 | K4 | TODAY false clusters | O8 false (e=0) | freed | F35 freed | O8 cluster misses, mean / worst, at e = .05, .10, .20 |
|---|---|---|---|---|---|---|---|---|---|
| 1083 | pass | pass | pass | pass | 29 | 7 | 25 | yes | 0.34 / 3, 0.69 / 4, 1.43 / 5 |
| 20261210 | pass | pass | pass | pass | 29 | 7 | 25 | yes | 0.35 / 3, 0.73 / 4, 1.46 / 6 |
| 105019509 | pass | pass | pass | pass | 29 | 7 | 25 | yes | 0.31 / 2, 0.77 / 5, 1.43 / 6 |

Plants P-STRUCT, P-SELF and P-EDIT were RED on every seed, and guarded they missed 0. The twin (O8 at
e = 0) missed 0 clusters and 0 rows.

Freed on every seed (25): F108, F109, F115, F118, F130, F149, F168, F20, F217, F238, F257, F272, F276, F289,
F292, F301, F303, F304, F309, F315, F35, F53, F58, F85, F95. O8 still keeps 7 clusters falsely. Structure
keeps all 7 (a tag component or a locus), and no clear can lift a structural keep, by design. A false keep
by structure costs his word, as it does today.

**K5, the price.** Every wrong clear is a miss TODAY never makes. At the a-priori e = 0.10, O8 misses a mean
of about 0.7 kept clusters per full pass of the register (worst 5). By K3, none of them is a cluster
structure keeps. This is the trade his review is asked to see.

**Simulation leg:** scripts/mc_r_cl1083_1_rep.py (R24 literal: RED plants P-STRUCT, P-SELF and P-EDIT; GREEN twin O8 at e=0; shared path; fixed seeds 1083 and 20261210 and a fresh seed; runs the pinned section-9 gate scripts/mc_r_cl1083_1_kept_kind_clear.py). It covers the scenarios the research raised. The recall cost of mention-pruning (S1) is measured as K5's misses, and the operating point (S5) is K3's ceiling on structural misses.

**Agreement:** the three legs agree that no keyword or cell rule separates ABOUT from MENTION without a miss.
On the stores (step 1), O2, O3, O4 and O6 each miss 4-8 kept clusters. Source S1 reports that FARSEC's
keyword pruning went with recalls of 15-38%. In this gate, K1 holds only because a READING clears, not a
rule. The legs also agree that structure is a safe keep (K3; S7 and S8 say the same at abstract depth,
not relied on). They DISAGREE on the clear's price. The stores say a reader is unsure on 14 of 146 rows,
the sources give no rate for governance text, and the gate can only sweep it: 0.31 to 1.46 mean misses for
e from 0.05 to 0.20. That price is the provisional. It is stated for his review, not decided here.

## 12. Reconciliation (code, vault, research)

- **Code (what runs):** before this build `kept_kinds` read words in every cell and tags by exact match
  (`provisional_build.py` at 200345c1); measured, 29 of 136 clusters with open rows kept falsely, and the
  compound tags `[SIZER]`, `[EXECUTION]`, `[CAPITAL / ALLOCATION]`, `[DATA / MONEY PATH]` read as no tag.
- **Vault (what was ruled):** 0766b79b keeps three kinds, by subject ("anything touching Sharia screening or
  its claims ... anything changing live orders or money"), and says nothing of words. The word list is an
  engineering reading of his direction (F247, grade D), not his rule; CL-1083's row and addendum 1508 record
  that the reading fires on rows outside the kinds.
- **Research:** S1 (read in full) finds keyword-mention pruning costs recall; the abstract-only rows (NOT
  USED) point the same way and say a reading, not surface cues, settles about-versus-mention.
- **Where they disagreed, and why:** the code and the vault disagreed because the code stood for an UNBUILT
  intent: the direction keeps a SUBJECT, and nothing in the code could read a subject. The fix does not
  replace the words. It adds structure, which is subject read from the row's own tag and code locus, and a
  second session's reading, which is subject read by a reader. The research agrees with leaving the words
  wide.

Own measurement: derived from data, the live register (vault working copy, 2026-12-10) and the clusters
map at 200345c1, in `research/data/R-CL1083-1/` (step 1); measured on this tree.
