# R-CL99: ARCH-06 §18's registration fields are recorded by nothing that runs

Session A5, worktree wt-A5, 2026-11-20. Cluster F24-EVIDENCE-NOT-IN-THE-TREE (CL-60, CL-99, CL-898).
Earlier work on this cluster: ledger addendum 640 and `research/R-F24-evidence-in-the-tree.md` (2026-10-08).

## 0. Where the cluster stood at the hand

F24 was built on 2026-10-08. Its Seq row L29 reads "PARTLY BUILT", and CL-60 and CL-99 still read OPEN.

- **CL-60 holds.** Measured on this tree at bacf89ae: `scripts/mc_family_collinearity.py` and `scripts/mc_fit_arms.py` exit GREEN, 6 of 6 plants are RED, and the four F24 test files have 80 collected, 80 passed. The fourth measurement was already `scripts/mc_pit_replay.py` (CL-57).
- **CL-898 was found doing that** and is built (5a180b34): a gate run without `--real` erased the artifact's measured block.
- **CL-99 is one module short.** `data/health/reach.json` of 2026-11-20 lists 123 unreached modules. `series/provenance.py` and `research/family_mechanism.py` are no longer among them. `adaptive_apex/governance/hypothesis_registry.py` still is.

The rest of this note is about that one module.

## Route (R4)

**The claim.** `config/protocol_reference.yaml`, item P1.1: *"hypothesis_registry.py is UNREACHED on the 2026-10-04 closure (ESTATE): the registry exists and no running loop opens it."*

1. **Our own data.** `reach.json` (run_on 2026-11-20) still lists the module as unreached. The claim survives.
2. **The module's own docstring.** *"THIS REGISTRY RECORDS. IT DOES NOT REFUSE."* and *"§18 ... states: 'A hypothesis is not registered until all four are populated.' Measured 2026-08-19: all four had ZERO occurrences in code."* The module is the instrument for §18's four fields. It holds them in memory and has no store.
3. **Provenance and scope.** The L29 row says the module is *"an EXCLUSIVE file of F05, not of this cluster"*. That is a statement about file ownership. F05's rows are CL-42, CL-43, CL-47, CL-56 and CL-143, and none of them asks for this module to be wired. So the reason given for not wiring it names an owner who holds no such row. That is R4 clause (a): two owners, and the gap sits between them.
4. **Who consumes the value.** Nobody. A search of `adaptive_apex/`, `scripts/` and `tools/` finds no import of the module. Seven docstrings quote its principle.
5. **The store of what happened.** See section "Measured on our stores". No live store carries any of the four fields at registration.
6. **The ledger.** Addendum 640 section 7 names the module as not wired, on the F05 ground above. No later addendum changes that.
7. External research was done after these six (the source table).

**The step that answered:** step 5. The defect is real, and it is larger than the row says.

## Differential

| Candidate gap | What it predicts | What was measured |
|---|---|---|
| **A. An import is missing.** The four fields are produced by running code and the module only needs a caller. | Some live store holds a planned count, a power and a trial count per registered trial. | False. 0 of 46,105 recent pool rows, 0 of 18,288 prediction rows and 0 of 57 pass rows hold a planned count, a power or an exploratory label. |
| **B. The module is superseded.** Later modules do its job and it should be retired with a dated record. | Each field has a running producer that writes before the result. | Half true. `trial_registry` counts tries before their answer. The judge reads a count, but at judgement. `sesoi` computes power, but only at T2. Nothing plans a sample. |
| **C. Nothing records §18's fields at registration.** The loop registers a try and records none of the four with it. | Fields appear late (after the development result) or never. | True. See the table in "Measured on our stores". |

The evidence that separates them is the time of writing. B and C differ on whether the figures exist before the result, and the stores say they do not.

## Gap

**What is missing.** A record, written when the creation loop registers a held-out batch, of §18's four fields: each one populated, or stated as unknowable with the reason.

**What the system does today without it.** It reads the trial count at judgement, after the development result. It computes power only at T2, for a strategy that has already passed creation. It plans no sample size. In the module's own words, *"every result carries confirmatory weight by omission"*.

**A second gap, measured and NOT built here.** Protocol item P1.2 asks that *"the mechanism's registration date precedes the first trial of its family on the record, and a mechanism added after a pass is marked as such"*. Nothing marks it. See "Measured on our stores", second table.

## Classification

The build writes one new store and reads nothing into a decision. No money moves, no order is placed, the universe and compliance are untouched, no architecture section is amended, no append-only record is rewritten, and nothing is sent outside. It adds no number to a decision path: the judge does not read the record.

So the build is inside the delegation interval. Four things around it are NOT, and they go to Hussain as asks (section "Asks").

## Pre-mortem

Assume this fix failed in a month. The likely reasons:

1. **The record is written and never read**, which is fault class K07. Mitigation: the note asks for the reader (R-CL99-4) and names it as open. It is not claimed closed.
2. **Every row says UNMEASURED and readers learn to ignore it.** That is the true state today, and the record's use is that the state becomes visible. The `detectable_effect` figures give each row content that differs by window.
3. **The nominal count is read as the judge's count.** The two differ by two orders of magnitude (118,384 registered trials against 694 effective trials on a recent pass). The row's basis text says which it is.
4. **A failure in the recorder stops a batch.** The seam catches every exception and logs it. A test pins that.
5. **The held-out batch is the wrong unit** for §18's "hypothesis". This is a reading, and it is asked (R-CL99-1).

## Sources

Fetched 2026-11-20 by a research-leg agent. Quotes are fragments the fetch tool reported as verbatim. Publisher pages refused in most cases, so author-hosted copies were read.

| Grade | Source | Depth read | What it says | Scope limit |
|---|---|---|---|---|
| A | Hoenig & Heisey (2001), The American Statistician 55(1) | primary | *"the observed power is determined completely by the p value and therefore adds nothing to the interpretation of results."* Also: *"It is well known that statistical power calculations can be valuable in planning an experiment."* | Single tests. About power from the OBSERVED effect. |
| A | Gelman & Carlin (2014), Perspectives on Psychological Science 9(6) | primary | *"Design calculations, whether prospective or retrospective, should be based on realistic external estimates of effect sizes."* | Argues partly the other way: a later calculation is sound if the effect size is external. |
| A | Lakens (2022), Collabra 8(1) | primary, first 100k characters | *"an a-priori power based on a smallest effect size of interest is generally preferred"*. Where none was specified, report *"a sensitivity power analysis"*. | Single designed studies. |
| A | Harvey, Liu & Zhu (2016), RFS 29(1) | primary, first 100k characters | *"Our threshold cutoffs increase through time as more factors are data mined."* | Thresholds computed retrospectively from a catalogue the paper says under-counts. |
| A (a derivation by practitioners) | Bailey & López de Prado (2014), JPM 40(5) | primary fragments | The missing information is *"the number of trials attempted"*. The N *"corresponds to the number of independent trials"*. | Needs the variance across trials, which does not exist at one trial's registration. |
| B (Arnott is at Research Affiliates, which sells index and investment strategies) | Arnott, Harvey & Markowitz (2019), JFDS 1(1) | primary fragments | *"An economic foundation should exist first"*. *"Any suspicion that the hypothesis was developed after looking at the data is an obvious red flag."* | A checklist with no measurement. It does not mention power or a count taken before the result. |
| A (one observational study). **Argues the other way.** | van den Akker et al. (2024), Behavior Research Methods 56(6) | primary, first 100k characters | *"we did not find robust evidence that preregistration prevents p-hacking and HARKing"* | 193 matched psychology studies, self-selected. |
| A. **Argues the other way.** | Chan et al. (2008), BMJ 337:a2299 | abstract | *"Unacknowledged discrepancies between protocols and publications were found for sample size calculations (18/34 trials)"* | 70 Danish trials. The protocol is what made the discrepancy detectable. |
| A venue, opinion. **Argues the other way.** | Rubin (2020), TQMP 16(4) | abstract and fragments | *"the distinction between confirmatory and exploratory analyses is problematic, and preregistration does not clarify it."* | Conditional on full open data and code. |
| A venue, opinion. **Argues the other way.** | Szollosi et al. (2020), TiCS 24(2) | preprint | *"requiring, rewarding, or promoting it ... is not worthwhile."* | About theory quality. Does not dispute that a correction needs the count. |
| E | No source measures registration-time fields in a pipeline that registers thousands of trials by machine. | none found | Two own-experiments are listed in "Limits". | |

**What the sources settle.** Power computed from the observed effect is worthless (A). A power figure is sound when its effect size was fixed outside the data (A). The trial count is required, and no source says it must be written before the result: a complete log reconstructs it.

**What that means here.** The valuable field is the effect size fixed in advance. The count at registration adds convenience and little else. The build therefore does not invent an effect size. It records power as unknowable and states the window's sensitivity, which is Lakens's fallback.

## Reconciliation

| Source | What it shows |
|---|---|
| **Code** (what runs) | `trial_registry.register` writes a try before its answer with no §18 field. `sesoi.sesoi_record` labels power at T2. `judge` reads the family mechanism. `hypothesis_registry` runs nowhere. |
| **Vault** (what was ruled) | §18 [AMENDED v1.1] requires the four fields and says below 0.80 power a hypothesis is *"registered only as exploratory"*. R-KILL-1 rules Hansen's SPA as the significance test. CL-65 decision 2 ratifies the SESOI as a label, *"never a pass mark"*. |
| **Research** (what is known) | The effect size must be fixed outside the data. The count can be reconstructed. Advance labelling is contested. |

**Where they disagree, and why.**

- Code against vault: an **unbuilt intent**. §18's amendment dates from v1.1 and the instrument was written on 2026-08-19 and never called.
- Vault against research on `deflated_threshold`: §18 asks for a scalar threshold after deflation. R-KILL-1 later ruled a test (SPA) that has no scalar threshold before the result. The architecture text was not amended to match. This is a **stale document**, and it is asked (R-CL99-3).
- Vault against research on the count: §18 wants the count stamped at registration. The literature does not require that. Nothing is overturned. The stamp is cheap and is recorded.

## Measured on our stores

Measured on this tree and on the live stores, read-only, 2026-11-20. Derived from data: `data/trials/kc4_pool.jsonl` (last 40 MB), `data/loop_state/bg_predictions.jsonl` and `bg_progress.jsonl` (last 20 MB each), `data/loop_state/bg_passes.jsonl`, `data/tester/t2_status.json`.

| §18 field | Running producer | Where written | When |
|---|---|---|---|
| `k_eff_at_registration` | the judge's `effective_trials` | pass rows (57 of 57) | at judgement, after the development result |
| `detection_power` | `sesoi.sesoi_record` | T2 status only | after a strategy passed creation |
| `effective_n_planned` | none | nowhere | never |
| `deflated_threshold` | none as a scalar. The judge's g2 score is a ranking and the SPA is a p-value | pass rows | at judgement |

Rows searched for any key naming power, SESOI, exploratory, confirmatory, k_eff, effective_n or deflation: 46,105 pool rows (23,054 registrations), 18,288 prediction rows, 75,876 progress rows. None found.

T2 labels today: 46 strategies, 35 UNMEASURED, 11 EXPLORATORY, 0 CONFIRMATORY.

**P1.2, measured.** Each family's ruling date is the first commit of `research/family_mechanism.py` that holds its key. Its first trial is the earliest pool registration that names it. 118,384 registrations were read.

| Reading | Families |
|---|---|
| ruled before, or on the day of, its first trial | 6 |
| no trial found on the record | 7 |
| ruled AFTER its first trial, by the pool's `date` field | 22 |

**A limit on that third figure.** The pool's `date` field is the data's date for a replayed trial, so most of those 22 show 2022 dates. The pool row has no wall-clock field. Counting only first trials dated after the loop began (2026-08-28) gives 4 families ruled after: `buy_and_hold`, `martingale_dca`, `lead_lag`, `volume_spike`. Addendum 640 adds `stoch_rsi` and `vcp`. So the honest range is 6 to 22 of 35, and the record cannot say which. That is asked (R-CL99-2).

## Simulation

No figure, threshold or policy moves, so no Monte Carlo gate is owed. The record gates nothing.

What stands in for it is a plant and a twin (`tests/test_cl99_registration_record.py`). The plant: the loop's seam writes the row for a batch, which fails on the tree before this build because the seam does not exist. The twin: a recorder that raises leaves the batch untouched. `detectable_effect` is checked against the estate's own `sesoi.power_at`: the effect it returns has power 0.80 to nine decimal places at 1 and at 1,001 hypotheses.

**Scenarios the research covered that the build does not.** It fixes no effect size in advance (the main thing the A sources ask for). It does not mark an ex-post mechanism. Both are asked.

## Break-test before adopting

| Risk | Answer |
|---|---|
| Reused holdout | None. The row is written from dates alone, before any holdout return exists. |
| Hindsight labels | None. The label comes from inputs known at registration. With no power it reads UNMEASURED. |
| Small N per cell | Not applicable: nothing is estimated. |
| Uncounted trials | The row registers no trial. It reads the pool's count and adds nothing to it. |
| Cost differences | No cost is read. Power is not computed because the cost at a deployed size does not exist at creation. |
| A settled ruling re-opened | None. R-KILL-1 and R-KILL-3 stand and are quoted. CL-65 decision 2 stands: the label is never a pass mark. |
| An existing module duplicated | Checked with `tools/capability_inventory.py --check hypothesis` and `--check pre-registration`. The build reuses `hypothesis_registry.Field`, `sesoi.label`, `sesoi.ALPHA` and `sesoi.POWER_BAR`. It does not copy the pool's count: the caller passes its own read. |

One design was dropped. A first sketch computed power at a placeholder effect size. No effect size is registered at creation, so that figure would have been invented. It is recorded as unknowable.

## Triangulation

**Agreement:** code, vault and research agree that the four fields are owed at registration and that nothing recorded them, and they agree that power without an effect size fixed in advance is not a measurement. They DISAGREE on `deflated_threshold` (§18 asks for a scalar and R-KILL-1's test has none) and on whether a count stamped at registration adds anything over a complete log (§18 requires it and the literature does not). Both disagreements are recorded and asked, and neither is settled by this build.

## What is built

- `adaptive_apex/research/registration_record.py`: `build` (pure), `append`, `rows`, `summary`, `detectable_effect`. The store is `data/trials/registration_record.jsonl`, beside the pool.
- `scripts/loop_background.py`: `_registration_record`, called in `judge_survivor` inside the guard that registers the held-out batch, before `pool_ids.add`.
- `hypothesis_registry.py` gains its first reader and enters the creation loop's import closure.

**What the mechanism does that the check does not require.** The reach census would go green on a bare import. The build writes a row per batch that states the Sharpe its planned window could detect, at one hypothesis and at the pool's count.

**Not live until a release carrying it is adopted.**

## Asks (for Hussain, through amos-assistant)

Each is in force as stated until ruled.

- **R-CL99-1, the unit and the effect size.** In force: §18's "hypothesis" is the held-out batch, and no effect size is registered at creation, so power reads unknowable and the label UNMEASURED. The question: which effect size is registered at creation. Recommendation: the SESOI at the pilot size, once the four-step method has been run on it.
- **R-CL99-2, the ex-post mechanism.** Between 6 and 22 of 35 families had their mechanism ruled after their first trial. P1.2 asks that such a mechanism be *"marked as such"*. Nothing marks it, and the pool has no wall-clock field to date it. Not built.
- **R-CL99-3, the deflated threshold.** §18 asks for a scalar threshold. R-KILL-1's test has none before the result. In force: recorded as unknowable, blocking a claim. The question: amend §18's wording under §51, or rule a scalar.
- **R-CL99-4, the reader and the protocol map.** `config/protocol_reference.yaml` items P1.1 and P1.2 name `hypothesis_registry.py` and carry no exercise. Changing a check is not done in the same act as a build (R3). The question: may P1.1 name the new record and a planted exercise, as its own act.
- **R-CL99-5, the gate.** §18: an exploratory hypothesis *"cannot promote an edge through section 19"*. That is a refusal, so it is a ruling. Not built.

## Limits

- The count is nominal. It is not the effective count §18's formula describes.
- `effective_n_planned` is an upper bound, because no serial correlation is known before a return is scored.
- Rows are written only for batches registered after adoption. Nothing is backfilled.
- Two experiments no source answers, measurable on our own log later: whether a label assigned at judgement correlates with the result, and how far a count stamped at registration departs from one recomputed at judgement.
