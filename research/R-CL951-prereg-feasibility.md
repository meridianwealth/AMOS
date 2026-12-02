# R-CL951 — a pre-registration whose deciding input cannot hold its own decision rule

*Session A11, 2026-12-02. F259-PREREG-CRITERION-INFEASIBLE, row CL-951 (batch B-2026-12-01). The build is `adaptive_apex/governance/prereg_feasibility.py` (new) and obligations F1 and F2 in `adaptive_apex/governance/ask_readiness.py`. The plants are in `tests/test_cl951_prereg_feasibility.py`.*

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/ask_readiness.py` read R-CL803-2's ask READY although its pre-registered verdict could not pass. The row (vault `05-build/open-items.md`, CL-951) says: *"R2, the 2026-10-01 window, is 12 minutes long, and one decision needs 75 ... So R2 has 0 decisions, and the gate could only read FAIL, whatever the data said."*

1. **Our cached data.** Re-read on this tree. `py -3.14 tools/ask_readiness.py research/R-CL803-2-kraken-tif-with-fees.md` prints `READY ... read: prereg d8f39c18, results 131a3e45`. The results commit 131a3e45 carries `artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json`. Its `seeds/<seed>/deciding/<T>/cells/R2|reversal` and `R2|momentum` read `"NO DECISIONS"` on every seed. The claim is confirmed on the stores.
2. **The failing thing's own docstring.** `ask_readiness.py` LIMITS: *"It reads FORM and ORDER, never substance"*. So the docstring DECLARES that this check is absent. By clause (c), that declaration explains why nothing measured feasibility. It does not explain away the defect: a foregone verdict went to Hussain READY.
3. **Provenance and its scope.** The note's section 106 says the defect was *"found while building the gate and stated in the gate's commit (483c372b) before any scored run"*. So it was known before the run, and the route offered no move except running anyway.
4. **Consumers.** `tools/ask_readiness.py`, `tools/safe_commit.py` (prints `reading`), and `tools/assignments.py report`, where the assistant reads READY before presenting an ask.
5. **The store of what happened.** The record above, plus ledger addendum 1410 (the ask) and the row CL-964, which carries R-CL803-2's re-ask.
6. **Ledger.** No ruling covers feasibility before a run. The four-step method's rulings (fe8a297e and the 2026-11-14..19 tightenings carried in `ask_readiness`'s docstring) govern ORDER.
7. **External research.** Section 7.

**The step that answered:** step 1 confirmed the defect, and step 2 shows that no owner checks it. The defect claim SURVIVES the routing (clause b).

## 2. Differential

- **G-a: no step counts the deciding inputs before scoring.** The gate has nowhere shared to say "this input cannot decide", so a run on an infeasible criterion produces a foregone verdict.
  - Evidence for: section 106 found it before the run and ran anyway, because the pre-registration was committed and the route has no "amend before the run" stop.
- **G-b: the readiness reader cannot see an empty deciding input in the record it already stands on.** The results commit carries the record that says "NO DECISIONS". `ask_readiness` reads the commit's paths, never their content.
  - Evidence for: the plant on 131a3e45 below.
- **G-c (rejected): an author error, not a mechanism gap.** If this were a one-off, a better builder would catch it. But the builder DID catch it, and the system still carried the ask READY. So the gap is in the route, not the person.
- **G-d (rejected): "§46.3 is the repair route, so nothing is missing."** §46.3 governs repairing a SCENARIO. Here the defect is in a gate's pre-registration, before any scoring, which is where the literature puts a feasibility check (section 7).

**What separates them:** G-a and G-b are both real and both are built. G-b alone would flag the ask only AFTER the trial was spent. G-a alone would leave every gate written before it unread.

## 3. Gap

**Missing:** a reading, before the scored run, of whether each deciding input holds at least one decision by the gate's own rule. Also missing: a reading of the results' records for a deciding input that held none.

**What the system does today in its absence:** the gate runs and the conjunction reads FAIL whatever the data say. The trial is spent. `ask_readiness` prints READY, and the defect survives only if the builder writes it into the text.

**Built:**
- `prereg_feasibility.require(counts, minima)` is the gate's call before scoring. It returns the record's `feasibility` block, or raises `Infeasible`.
- `prereg_feasibility.empty_deciding(record)` reads new and legacy records.
- `ask_readiness` gains:
  - **F1:** a results record shows an empty deciding input, so the ask is NOT READY. Applies to every note.
  - **F2:** a pre-registration landing on or after `FEASIBILITY_FROM` (2026-12-03) needs a block read before scoring. PROVISIONAL R-CL951-1.

**What the mechanism does that the check does not require:**
1. It reads records of gates written before it existed. The real instance is caught on its own bytes.
2. One shared block shape, so the reader carries no per-gate code.
3. It carries a declared per-input minimum above the floor when a pre-registration states one, and refuses one below it.
4. It stops the gate itself before scoring, not only the ask after it.

## 4. Measured on our stores

**Measured on this tree, 2026-12-02. Store: git history of `research/R-CL803-2-kraken-tif-with-fees.md` and its results record.**

- **Before this build:** `py -3.14 tools/ask_readiness.py research/R-CL803-2-kraken-tif-with-fees.md` read `READY` (prereg d8f39c18, results 131a3e45).
- **After it:** the same note read at `rev=131a3e45` reads NOT READY, with F1 as its only finding. F1 names `artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json` and its `deciding/<T>/cells/R2|...` cells, which read "NO DECISIONS" on every seed. This is pinned by `test_red_plant_on_the_committed_bytes_of_r_cl803_2`.
- **Where the defect was knowable:** R2's length is in the gate's record, `R2.minutes` = 12 and `R2.seconds` = 720.98. Both were readable before scoring, from `data/health/maker_fill_windows.jsonl`.

**Exposure across every ask note on record** comes from `research/measure_cl951_empty_deciding.py`, which reads git history only and writes its record to `artifacts/cl951_prereg_feasibility/measure_2026-12-02.json`. The run was still going when this section was written, and its count is appended below when it completes.

## 5. Classification

- Not money, not a venue order, not the universe, not compliance, not a §51 or §46.3 amendment, not an append-only rewrite, not an external send.
- **New numbers.** `FLOOR = 1` is the logical edge, not a chosen threshold: a conjunction over an input with zero decisions cannot be met. `FEASIBILITY_FROM` is a date chosen a priori, the day after the build, exactly as `refetch_record.OBLIGATION_FROM` was. Neither sits in a trading decision path. Both sit in a governance reader that refuses nothing (it prints).
- **F2 adds an obligation to the ruled four-step method's reader.** That is why it is PROVISIONAL R-CL951-1, under Hussain's standing rule that a ruling never parks a build. F1 adds nothing to the method. It reads whether the method's own step 4 could decide.

## 6. Pre-mortem

*"Assume this failed in a month: why?"*

1. **A gate records emptiness under other words** (e.g. `"n_trades": 0`). F1's legacy reading misses it.
   - Mitigation: the key words are stated as a limit, and F2 makes new gates use the block.
2. **A gate calls `require` with counts from a different rule than it scores with.** The block reads FEASIBLE on an input that decides nothing.
   - Stated limit. The gate is committed alone (G1), so the counting code is reviewable.
3. **F1 fires on a record where an empty deciding cell was pre-registered as allowed.** It is a false NOT READY.
   - The asymmetry argument in `ask_readiness`'s docstring stands: a false NOT READY costs a note, and a false READY costs Hussain a decision.
4. **F2 reds every in-flight ask on 2026-12-03.** It does not: F2 reads the pre-registration's commit date, so a pre-registration committed before then is untouched.

## 7. Research, graded

The sources leg (research-leg agent, 2026-12-02) fetched through a summarising tool. **No quote below has been verified byte for byte against the page.** Each is marked UNVERIFIED, and nothing in this build rests on its exact words.

| Grade | Source | Depth | What it says (UNVERIFIED quote) | Scope |
|---|---|---|---|---|
| A | Eldridge et al. 2016, CONSORT 2010 extension to randomised pilot and feasibility trials, *BMJ* 355:i5239 | full text, first 100k chars | *"asks whether the future trial can be done, should be done, and, if so, how"* (UNVERIFIED) | Clinical trials. Feasibility is a question answered BEFORE the main trial |
| B | Center for Open Science, Registered Reports page (sells the format it advocates) | full text | Stage 1 criterion *"Whether the authors have considered sufficient outcome-neutral conditions"*, e.g. *"absence of floor or ceiling effects; positive controls"* (UNVERIFIED) | Checks method quality before data; the nearest analogue to "can this input decide at all" |
| A | Button et al. 2013, Power failure, *Nat Rev Neurosci* 14:365 | abstract only, NOT USED for any claim | — | Low N; does not cover N = 0 |
| A | Lakens 2024, When and How to Deviate From a Preregistration, *Collabra* 10(1) | abstract only, NOT USED for any claim | — | Deviations triggered by errors in the preregistration |
| A (contrary) | Rubin, *Synthese* 206:111 (arXiv 2408.12347) | abstract only, NOT USED for any claim | *"a plan, not a prison"* (UNVERIFIED) | Argues deviations cost severity. It argues against the VALUE of amending, not against checking before scoring |
| — | Chambers & Tzavella 2022; Szollosi et al. 2020 | not read (403 / login) | NOT USED | — |

**What the research supports:**
- Feasibility is established BEFORE the scored trial (A, Eldridge), and outcome-neutral checks gate the Stage-2 reading (B, COS).
- The contrary source (Rubin) is the reason F1 refuses nothing and the amendment stays the builder's act, made before outcomes are seen. A tool that amended a criterion would be the deviation he warns about.

**No source speaks directly to an empty deciding stratum.** That is a gap in the literature found, recorded rather than filled.

## 8. Reconciliation

- **Code** (what runs): `ask_readiness` reads order only and says so.
- **Vault** (what was ruled): the row asks for the check before the run.
- **Research:** feasibility is established before the trial, and outcome-neutral criteria decide whether the data can test the hypothesis at all.

**Where they disagreed, and why:** the code's LIMITS are honest, but an unbuilt intent sat behind them. The route assumed the builder would catch substance, and on R-CL803-2 the builder did and still had no stop. The reconciled picture: a gate-side count before scoring (G-a) plus a reader that sees the record (G-b).

## 9. Simulation leg, break test

**Simulation leg (planted run):** tests/test_cl951_prereg_feasibility.py

No figure, threshold or policy in a decision path moves, so no `mc_` gate is owed (FIX_DRILL step 13). The plants are the evidence:
- the RED plant on R-CL803-2's committed bytes at 131a3e45 (READY before, F1 after);
- the synthetic RED and GREEN twins;
- the F2 date edge.

**Break test (step 14):**
- **Reused holdout:** none, no data are scored.
- **Hindsight labels:** F1 reads what the record says, not the outcome.
- **Small N per cell:** this mechanism is the floor for it; a power floor is left to a declared minimum.
- **Uncounted trials:** none.
- **Cost differences:** none.
- **A settled ruling it re-opens:** F2 adds an obligation to the four-step reader. That is the PROVISIONAL R-CL951-1. F1 re-opens nothing.
- **An existing module it duplicates:** checked with `tools/capability_inventory.py` (`feasib`, `prereg`, `foregone`, `no decisions`, `power`). `research/detectability.py` bounds what a result COULD detect for strategy figures; it reads no gate record and runs no pre-scoring check. `gate_report` writes records and reads none. Nothing duplicated.

**Agreement:** code, vault and research agree that whether a criterion can be met is a question answered before scoring. They agree that the readiness reader can see the instance in the record it already stands on. They disagree on one thing: the research's contrary source warns that amending a pre-registration costs severity, while the row asks for the amendment to be made. They are reconciled by timing: before any outcome, the amendment is outcome-neutral, which is what F2's "read before scoring" enforces and F1 cannot.
