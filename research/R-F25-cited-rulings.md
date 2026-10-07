| Grade | Source | What it establishes |
|---|---|---|
| A | Sadowski, Aftandilian, Eagle, Jancin & Kumar, *"Tricorder: Building a Program Analysis Ecosystem"*, ICSE 2015 — quoted from source (PDF extracted with `pypdf`) | An "effective false positive" is a report nobody acts on; ≥10% puts an analyzer on probation and >25% gets it turned off. A widened check whose only standing finding is one nobody will act on is a check that gets muted. |
| A | Hu, Wang, Rubin & Pradel, *"An Empirical Study of Suppressed Static Analysis Warnings"*, Proc. ACM Softw. Eng. 2, FSE, Article FSE014, July 2025 — quoted from source | **Argues the other way.** Suppressions accumulate monotonically; 50.8% become useless; useless ones may hide future warnings. A suppression list is the part of a check that rots. |
| A | Harvey & Liu, *"Backtesting"*, Journal of Portfolio Management — **the authors' own published code**, `Haircut_SR.m`, fetched from `people.duke.edu/~charvey/backtesting/` and quoted line for line | The haircut is an OUTPUT of the multiple-testing correction, never a chosen constant. Disclosure: Harvey is affiliated with Man Group; the paper is peer-reviewed and the code is the authors' own, so the grade stands on the code rather than on the affiliation. |
| A | Jensen, Kelly & Pedersen, *"Is There a Replication Crisis in Finance?"*, Journal of Finance 78(5), 2023 | **Argues the other way on leg 2.** Most factors replicate (55.6% baseline on US factors), survive joint modelling and hold out of sample; the large number of observed factors *strengthens* rather than weakens the evidence. Read via the publisher's abstract and the NBER working-paper listing — **CITED AND NOT QUOTED** (Wiley returned 403), so it shapes nothing on its own and is recorded as the counterweight it is. |
| D | This estate: `scripts/loop_background.py`, `adaptive_apex/testing/intake.py`, `data/loop_state/bg_passes.jsonl`, `data/tester/registry.jsonl`, `data/tester/t2_status.json`, measured 2026-10-07 | KC4 gates promotion into paper. See leg 3. |
| D | `scripts/mc_f25_cited_rulings.py` — 120 synthetic estates plus the live tree, 11 invariants, 8 plants, verdict stable across repeats | The widened scan and its self-retiring exemption behave as claimed, and each plant alarms. |

**Agreement:** all three legs agree that the *instance* (two unregistered rulings) and the *class* (a check scoped to one of three carriers) are separate problems and that closing the first does nothing for the second. Legs 1 and 2 each carry an A-grade source arguing the other way, and in both cases the disagreement changed the design rather than being noted and ignored: leg 1 turned a suppression list into a self-retiring one, and leg 2 stopped this note recommending the parameter move its own measurement unlocks.

---

# R-F25 — two rulings bound two money-path numbers and nothing could resolve them

*Fault CL-115. Written 2026-10-07 for the fold of cluster `F25-GOV-CITED-RULINGS`.*

## 0. What the row said, and what station 1 found

CL-115: *"Two rulings cited as binding in code and config have no ledger entry, no register entry and no verbatim text."*

Re-verified against the tree rather than restated. The row is **overtaken in one respect and understated in another** — which is the ninth cluster in a row where station 1 moved a row's own figure.

**Overtaken.** Both texts were ratified the morning of this fold, in the rulings sitting (ledger addendum 619 and the dated note under it), by adoption: *"adopt that line"* and *"adopt your recommendation"*. The cluster brief in `tools/fold_clusters.py` still reads **"BLOCKED ON A RULING, AND IT IS HUSSAIN'S"** and warns *"Do not design around it, and above all do not infer the text from the numbers it is supposed to justify."* That warning was right when written and the block it describes is gone: the row's own `Needs a ruling` cell now reads `no — BOTH GIVEN 2026-10-07`. **The brief is derived from `BUILD_ORDERS.md` and is a VIEW, not the record.** A session that trusted it would have stopped with nothing done.

**Understated, and this is the load-bearing half.** The row treats this as two missing entries. The reason they were missing for 47 days is that `ARCH.orphans` — the nightly receipt whose entire job is *"every `R-FAM-N` id cited must exist in the register"* — scanned `adaptive_apex/health/*.py` plus `checkers/*.py` and nothing else (`scripts/run_health_checker.py`, `run_arch_light`). Both ids were cited from `config/system.yaml` and `adaptive_apex/runtime/`. **The receipt read GREEN throughout.** They were found by a human widening that scan by hand during F21's station 1.

The station-1 question L10 earned — *does the green CHECK ask the same question as the fault?* — answers **no**.

Measured before the build, estate-wide, with the register at 104 ids:

| Scope | Files | Distinct ids cited | Orphan ids |
|---|---|---|---|
| the nightly's scope (health package) | 102 | 19 | **0 — GREEN** |
| `adaptive_apex/` entire | 571 | 107 | R-ECON-1, R-ECON-2, R-RGM-4 |
| `scripts/` | 261 | 27 | 0 |
| `tools/` | 30 | 10 | R-ECON-1, R-ECON-2 |
| `config/*.yaml` | 13 | 10 | R-ECON-1, R-ECON-2 |

So: **registering the two ids closes the instance and leaves the class exactly as it was.** R3 sends that to a build.

## 1. Leg 1 — how wide should a mechanical governance check be, and what does an exemption cost?

The widening is obvious and the exemption is not. Estate-wide, after registering the two ids, exactly one orphan remains and it will never be registered: **R-RGM-4**, whose absence is recorded in the ledger in terms (addendum 244, 2026-09-10): *"the ids' absence from `ruling_register.py` is DELIBERATE AND RECORDED — two guards refused the draft."*

Tricorder settles whether an exemption is needed at all, from source:

> *"We define an effective false positive as any report from the tool where a user chooses not to take action to resolve the report."*
> *"A rate ≥ 10% puts the analyzer on probation, and the analysis writer must show progress toward addressing the issue. If the rate goes above 25%, we may decide to turn the analyzer off immediately"*
> *"This 10% false positive threshold matches that used by other analysis platforms such as Coverity"*

A widened scan whose only standing output is R-RGM-4 — a finding nobody will ever act on, by a decision already taken and recorded — runs at a **100% effective false-positive rate**. On Tricorder's own rule it gets switched off, which leaves the estate strictly worse off than before the widening: the same blind spot, plus a muted check.

Tricorder also supplies the one point that argues *against* widening, and it is worth keeping rather than quietly dropping: *"we only display results for most analyses on changed lines by default; this keeps analysis results relevant to the code review at hand."* Google narrows scope deliberately to preserve relevance. The answer here is that relevance is preserved by the exemption, not by the narrowing — after it, the signal is exactly "an unresolvable ruling binds this estate's code", which is always actionable.

**Then the other side, and it is equally grade A.** Hu et al. measured what happens to suppression lists, from source:

> *"the number of suppressions in a project tends to continuously increase over time"*
> *"surprisingly, 50.8% of all suppressions do not affect any warning and hence are practically useless"*
> *"some suppressions, including useless ones, may unintentionally hide future warnings"*
> *"developers should be made aware of useless suppressions and the potential risk of unintentional suppressing"*

Note the finding that is easy to misread: *"false positives account for a minor proportion of suppressions"*. People do not mostly suppress wrong warnings; they suppress correct ones. An exemption list is therefore not safe merely because its entries were justified when written.

### Reconciled — and this is where the design improved on both sources

The two sources do not rank; they constrain from opposite sides. One says the exemption must exist or the check dies. The other says a plain list of exemptions rots and starts hiding things. The design that satisfies both is an exemption that **cannot outlive its reason**:

1. **Each entry quotes the record** that makes the absence deliberate — not a summary. A summarised basis is the paraphrase defect (R-PS-1, and CL-115 itself) reproduced in a second place.
2. **The receipt names every exempted id and the files citing it, every night.** Hu et al.'s "unintentional hiding" needs invisibility; naming removes it. An exemption that spreads to a new file shows up in the receipt even though it does not alarm.
3. **The entry self-retires.** `stale_exemptions` fails it the moment it stops being earned, on *either* limb — the id got registered (it now suppresses a question that has an answer), or nothing cites it any more (it suppresses nothing: the 50.8% case). A blank basis is refused outright. Both limbs are checked as a **conjunction on one id**; R-EST-15's audit is this estate's record of what reading two clauses separately costs.
4. **The data lives in `governance/`, not in the checker.** Earned the hard way — see §4.

That third point is the part neither source provides. Hu et al. recommend making developers *aware* of useless suppressions; here the suite fails on one.

## 2. Leg 2 — is a flat haircut a substitute for selection-bias control?

This leg exists because R-ECON-2's ratified text asserts a *reason*: the haircut stays at 0.5 *"because the haircut is still doing KC4's job of guarding against lucky backtests."* `adaptive_apex/runtime/economics.py` makes the same claim in its own words and attributes it to Harvey & Liu.

The authors' own published code settles it. `Haircut_SR.m`, quoted line for line:

```matlab
function res = Haircut_SR(sm_fre, num_obs, SR, ind_an, ind_aut, rho, num_test, RHO)
%%% 'num_test': Number of tests allowed, Harvey, Liu and Zhu (2014) find 315 factors;
%%% 'RHO': Average correlation among contemporaneous strategy returns.
...
% Calculate haircut
hc_BON = (sr_annual - sr_BON)/sr_annual;
hc_HOL = (sr_annual - sr_HOL)/sr_annual;
hc_BHY = (sr_annual - sr_BHY)/sr_annual;
```

**The haircut is an OUTPUT.** It is `(observed Sharpe − multiple-testing-adjusted Sharpe) / observed Sharpe`, computed from the observed Sharpe, the observation count, the autocorrelation, the number of tests and the average cross-strategy correlation. It is not an input and there is no constant anywhere in the method. The companion finding, consistent with the code: below roughly 0.4 Sharpe the appropriate haircut is usually **more than 50%**; above 1.0 Sharpe it is at most about **25%**.

Three consequences, and they do not all point the same way:

* **`economics.py`'s own claim is confirmed from source.** Its docstring says *"Harvey & Liu's finding is that a flat haircut is the wrong instrument for SELECTION bias, which needs a non-linear correction in the number of trials. That is KC4's job."* That is exactly what the code shows.
* **R-ECON-2's stated reason is therefore not what the primary source supports.** A fixed scalar of 0.5 cannot be "doing KC4's job", because the job is a function of the trial count and 0.5 is a function of nothing. The *decision* (keep 0.5 until KC4 gates promotions) is conservative and sound; the *reason* given for it overstates what the instrument can do. Recorded, not smoothed over — the text is his and verbatim, and the `basis` field is engineering's record of the grounds, so the honest place for this is the basis.
* **The move to 0.75 is not a single-number question.** 0.75 is defensible as an *implementation* haircut — slippage, the price moving during execution, which is what `edge_realization` actually names — and that is the only job a flat scalar can do. But on the same source, a strategy at 0.4 Sharpe deserves a haircut *above* 50%, i.e. harsher than today's 0.5, let alone 0.75. So "the trigger fired, therefore 0.75" does not follow for a weak strategy.

**And the counterweight, which cuts the other way.** Jensen, Kelly & Pedersen (grade A, *cited and not quoted*) argue the multiple-testing critique is overstated: the majority of factors replicate, survive joint modelling of all factors, hold up out of sample, and are *strengthened* by the sheer number of observed factors. On that reading the whole haircut apparatus is over-conservative and 0.75 is if anything timid. Because it could not be read from source it shapes nothing here; it is recorded so that the next session does not mistake leg 2 for a settled case against relaxing the haircut.

**What this leg decides: nothing about the number.** It decides that this note must *not* recommend one. A money-path parameter is a governance call, the primary source makes the right answer strategy-dependent rather than constant, and the honest output is a raised finding with the measurement and the literature attached.

## 3. Leg 3 — our own stores, and the limit addendum 619 left open

Addendum 619's note recorded R-ECON-2's trigger as NOT fired, and named what it had not checked:

> *"Limit put with it: callers were read, not the flow — whether library-route survivors are the only route into paper was not traced; if they are, the trigger has effectively fired and this is the place to say so."*

Traced. **The antecedent is TRUE**, and the note's own caller list was three short.

| Step | Evidence, with the quote |
|---|---|
| KC4 is a conjunct of the creation loop's `final_pass` | `scripts/loop_background.py`: `kc4 = rs.kc4_verdict(spa, alpha=rs.KC4_SIGNIFICANCE_LEVEL)` then `final = state == "PASSED" and kc4` |
| the tester admits nothing without `final_pass` | `adaptive_apex/testing/intake.py`: `if not bool(feed_row.get("final_pass")): _halt("the feed row does not claim final_pass — nothing to admit")`, and the ledger "is the authority (2026-09-18); an id that never passed cannot enter" |
| every pass row carries both flags | `data/loop_state/bg_passes.jsonl`: 23 rows, 23 `final_pass`, 23 `kc4_pass`, zero `None` |
| the book is creation-loop spawns | `data/tester/registry.jsonl` holds 15 ids; 14 are `S-BG-*` spawns; `data/tester/t2_status.json` holds 15 |
| the one exception is not a selected strategy | the 15th is `BH-ISUS-001`, a hand-registered buy-and-hold benchmark — `adaptive_apex/health/detector_changes.py` describes "hand-registered rows set aside by name". A benchmark is not chosen on backtest results, so selection bias does not apply to it |

**The contradiction with the note is the finding, not a question about who is right** (R4 clause a). Addendum 619's note listed `kc4_verdict`'s callers as `library_backtest.py`, `backtest_all_runnable.py` and `regime_weight_test.py`, and inferred from `promotion_judge.py` not calling KC4 that the trigger had not fired. Both statements about `promotion_judge.py` are true. The inference does not follow, because **the promotion judge is not the gate into paper — intake is**, and `scripts/loop_background.py`, `backtest_s023_breadth.py` and `backtest_s210_index_add.py` also call `kc4_verdict`.

So R-ECON-2 is IN_FORCE, its antecedent holds, and `config/system.yaml` still reads `edge_realization_haircut: 0.5`. **That non-conformance is raised, not resolved.** `tests/test_cl115_cited_rulings.py::test_the_haircut_still_reads_point_five_which_is_the_raised_finding` pins it on purpose, on the precedent of `test_the_undated_config_scalar_cannot_match_a_superseded_schedule`, whose own docstring says it should start failing and be retired deliberately. When Hussain rules, that test is what must change, in the same act as the value.

## 4. What broke, and the three defects this build wrote before it worked

Nineteen for this programme now, and all four below were found by **running** something, never by reading it.

1. **The exemption list, held inside `health/checkers/architecture.py`, read as an orphan citation.** An entry must quote the record naming the id, so the entry contains the id as a literal — and that file sits inside the health-package glob `ARCH.orphans` and `tests/test_f21_governance_tooling.py::test_the_nightly_orphan_receipt_scope_reads_no_orphan` both scan. **The suppression tripped the check it suppresses, and took another session's passing test red.** Fixed by moving the data to `adaptive_apex/governance/orphan_exemptions.py` — which is where the register's own home rule puts a governance record anyway (not `contracts/`, not `runtime/`; R-PS-2 draws the line). A suppression that trips its own check is not a near miss; it is the list being in the wrong layer.
2. **The scan read its own definitions, so the exemption cited itself.** With the defining file in scope, R-RGM-4 is cited by the very constant exempting it: the exemption would have been "earned" for ever and `stale_exemptions`' no-longer-cited limb could never have fired. **That is the FSE 2025 useless-suppression failure reintroduced inside the mechanism built to prevent it.** Fixed with `SCAN_SELF`, on the estate's own idiom — `health/cited_values.py`'s `scan_misnamed` skips `ruling_register.py` and itself, *"the register defines the ids and this lens quotes the case it was built on: neither is a citation"*.
3. **The checker's prose naming the two ids made it a citer of them**, which refilled the blind spot the old-scope measurement depends on and broke the test that reproduces the fault. Fixed by describing them as "the two economics-gate rulings CL-115 names" and keeping the literals in `governance/` and the ledger.
4. **The break test's own fixture id did it a third time**, under `scripts/`, and the live-estate invariant went RED on the gate's own fixture. Fixed by constructing the id at runtime rather than spelling it.

### The honest limitation, carried with the build

Those four are one property, and it is the price of the widening: **any in-scope source that writes *about* a ruling id becomes a *citer* of it.** The scan matches source text and cannot distinguish a binding reference from prose describing one. Three mitigations are in place — the self-exclusion, the `governance/` home, and the convention of not spelling ids in in-scope prose — and none is a solution. The failure mode is benign in one direction (a registered id mentioned in prose is simply not an orphan) and real in the other (a *discussion* of an unregistered id reads as a citation of it, which is a false positive the Tricorder threshold counts against this check). It is recorded here rather than papered over, and it is the first thing to re-measure if `ARCH.orphans` starts going AMBER on prose.

A second limitation, separate and governance-shaped: **R-ECON-1's ratified text contains no digit.** He asked for it *"in non technical line"*, so it says "four times", "half" and "twice over". `adaptive_apex/health/cited_values.py` answers "does the owner's text state the value the constant claims from it?" by looking for the value *in the text*, and its own docstring is explicit that it *"does not read prose numbers in the owner ('three')"*. So R-ECON-1 is a ruling a human can check in a second and a machine cannot check at all. **Teaching the lens number-words so that this registration goes green would be changing a check to accommodate a build, which R3 forbids in terms.** The limit is pinned by `test_r_econ_1s_text_states_no_digit_which_is_a_declared_limit` and the route out is a governance act — either the ruling gains a technical restatement, or the lens gains a stated number-word table — each with its own evidence and its own ruling, and never in the same act as this build.

Related, and measured: the value lens finds **0 pairs** for R-ECON at all, because `min_edge_to_cost` and `edge_realization_haircut` live in `config/system.yaml` and as `KeySpec` call arguments in `config_resolution.py`, and the lens reads module-level numeric constants under `adaptive_apex/` and `scripts/`. A *config-value* lens is the obvious successor and is deliberately **not** built here: it is its own mechanism with its own research, and on the evidence above its first finding would be R-ECON-1 reading UNBACKED for a reason that is a governance question rather than a code defect.

## 5. The three sources, reconciled

| Source | What it said | Reconciliation |
|---|---|---|
| **the code** | `config/system.yaml` and `economics.py` cite R-ECON-1/2 as binding, and `economics.py:119` asserts R-ECON-2 *"is PENDING_TRIGGER"* — a **register status claimed for a ruling the register did not hold at all** | The citation was right and the status claim was unresolvable. Now registered; the status is IN_FORCE with a mechanical condition, which is R-COV-16's shape, because PENDING_TRIGGER means "not yet ratified" and R-ECON-2 is ratified. `economics.py`'s own stated reason — *"KC4 IS NOT BUILT: R-KILL-2 leaves its parameters unruled"* — is **stale**: R-KILL-2 is ruled (alpha 0.05, block 5.0, 10,000 resamples) and KC4 is built |
| **the vault / ledger** | CL-115's row named the gap precisely and split the owners correctly (Hussain the formulation, engineering the entry). Addendum 619 supplied both texts, and its note left the flow untraced and said so | The row and the addendum were both honest about their limits, and both limits were real. The note's caller list was incomplete; its *inference* from that list was the error, and its own named limit is what sent this session to the flow |
| **the research** | A mechanical check must be wide enough to see the carriers and must not be mutable by a rotting suppression list; a flat haircut cannot substitute for a trials-based correction | Shaped the build in two places it would otherwise have got wrong: the exemption is self-retiring rather than a list, and this note recommends no number for the haircut |

## 6. What was built

* `adaptive_apex/governance/ruling_register.py` — R-ECON-1 and R-ECON-2, IN_FORCE, text **proven byte-equal** to addendum 619's ratified blocks by the apply script before anything was written. `LEDGER_FORMULATION` with the adoption named in `ratified_by`, on R-COV-18's and R-KILL-7's precedent: he saw and adopted these exact words, which is stronger than R-COV-18 and still not authorship.
* `adaptive_apex/governance/orphan_exemptions.py` — the exemption record, its research, and the rule for adding one.
* `adaptive_apex/health/checkers/architecture.py` — `ORPHAN_SCAN_GLOBS`, `scan_paths`, `estate_orphan_citations` (id-keyed), `stale_exemptions`. `orphan_citations` is **byte-unchanged** and still serves its three callers, pinned by `test_the_original_path_keyed_scan_is_untouched`.
* `scripts/run_health_checker.py` — `ARCH.orphans` now runs at 878→883 files instead of 102, names its exemptions every night, and goes AMBER on a stale one.
* `tests/test_cl115_cited_rulings.py` — 23 tests.
* `scripts/mc_f25_cited_rulings.py` — 11 invariants, 8 plants, 42 checks over 120 synthetic estates plus the live tree; **every plant RED**, clean run GREEN, verdict identical across repeats. Two plants were initially GREEN because they planted nothing, which is the "GREEN with zero plants run" failure this programme has already recorded once; both were rewired to reach the live check.

## 7. What is NOT closed

* **R-ECON-2's consequent is unapplied and that is Hussain's.** The trigger is measured TRUE, the config reads 0.5, and leg 2 says the right value is strategy-dependent rather than 0.75-by-default. Raised; nothing moved.
* **`economics.py`'s PENDING_TRIGGER claim and its stale R-KILL-2 premise** are corrected in the register's basis, not in that file. Editing it is a separate act on a file in this cluster's exclusive set and belongs with whatever applies the ruling.
* **A config-value lens** — §4.
* **The in-scope-prose-is-a-citation property** — §4, with its three mitigations and no solution.
