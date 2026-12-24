# R-CL1365: tester intake reads a strategy's identity against an independent witness (F312-INTAKE-IDENTITY-WITNESS: CL-1365)

Session A9, worktree wt-A9, 2026-12-24. Built at base 46109f7d7 under the fold claim taken at build start
(46109f7d7: `adaptive_apex/testing/intake.py`, `adaptive_apex/testing/reentry.py`). Dispatched from batch
B-2026-12-24a. Tier 3, `eng`. This is a register row, not a fix-loop queue row: `fix_loop.py take CL-1365`
answers *"not a live row in the queue (state absent); only the checker opens rows"*. So the drill's
`diagnose`, `contract` and `prove` verbs have no row to act on, and this note carries their content.

## 1. Route (R4)

The claim is in `05-build/open-items.md`, row CL-1365: *"Tester intake verifies a strategy's identity only
against the row it was fed: in production the feed row IS the pass-ledger row ... so I47's family/instrument
compare is a row compared with itself"*.

* Step 1, our own data: the row's own measurement (A7, 2026-12-10, dossier A02), and this build's
  re-measurement on the live stores (section 4).
* Step 2, the failing thing's own docstring. `adaptive_apex/testing/intake.py` `verify`, the I47 comment:
  *"a feed row without the field has nothing to compare and says so rather than passing silently"*. The code
  under it is `if feed_v is None or str(feed_v).strip() == "": continue`, and the admitted identity is
  `str(feed_row.get("family") or "")`. It does not say so: it admits `''`. The docstring and the code
  contradict each other, and R4 (a) makes that the finding.
* Step 4, who consumes the value. `scripts/loop_tester.py` `intake_sweep` calls
  `verify(row, pool_path=POOL, passes_path=PASSES, ...)` for each `row` of `PASSES`, so the feed and the
  authority are one row. `admit` writes the identity to `data/tester/registry.jsonl`, and
  `averaged_position.forward_params` reads family, instrument and interval from it.
* Step 5, the store of what happened: section 4.
* **The claim SURVIVES, with one part already closed.** The row's interval clauses (*"`interval` defaults to
  '1d'"*) were measured on 2026-12-10. CL-1130 (F131, 2026-12-14) has since replaced that default with
  `declared_interval`, which reads the spawn record's bar size and refuses a contradiction. The replay on
  unchanged HEAD 46109f7d7 halts 48/48 of both interval mutations (section 4). The row is a **stale
  document** on that clause, and this build leaves the interval owner as it is.

## 2. Check what exists (S3)

* `tools/capability_inventory.py --check "identity witness"`: no module. `--check spec_hash`: only
  `testing/intake.py`.
* The witness already exists as data: the pool's spawn row, read by `spec_hash_from_pool` (hashed, never
  compared) and by `spawn_bar_sizes` (the bar size only, since CL-1130).
* `research/shape_family_map.py` owns CL-30's map-1 filing (`FAMILY_SHAPE`, `SHAPE_TO_FAMILY`). The witness
  reads it and does not copy it.
* `research/hold_route.py` `basket_trial_id` owns a basket's member digest. The witness recomputes it with
  that same function.
* `testing/reentry.py` `verify` is the second door. It compares family, instrument and interval across three
  rows the loop wrote, and reads no spawn row. It now runs the same compare.

## 3. Differential

* **Candidate A: the compare has no independent side.** The feed is the ledger, so any check of feed
  against ledger is vacuous. Evidence: the call site (step 4), and the replay's production mode on HEAD, where
  every mutation of the store row is admitted (section 4).
* **Candidate B: the compare exists but skips absences.** The `continue`, and the admitted value read from
  the feed. Evidence: on HEAD with a separate feed, `drop_family` is admitted 48/48 with family `''`.
* **Candidate C (rejected): the spawn row is itself unreliable as a witness.** Evidence for it: 6 of 57 pass
  rows (5 registry rows) carry a family other than their spawn row's (`stoch_rsi` against
  `rsi_reversion`, for example). Read through R4: this is CL-30, map-1's shape-keyed filing, documented in
  `shape_family_map.py`. Every one of the 6 is a map-1 spawn whose recorded shape is the rule's own declared
  shape. So the witness is reliable once it is read through the map that wrote it, and a plain equality
  would have halted 5 live strategies. This is the obvious fix, and it is wrong (section 9).
* A and B are both true and separate: A needs a second record, and B needs the admitted identity to come
  from the authority with absences refused. The build closes both.

## 4. Gap (R3), and the measurement on our stores

**The gap:** the tester admits a strategy without reading its identity against any record the pass did not
write. **Today, in its absence,** the registry row takes whatever family, instrument and legs the pass row
carries, blanks included, and the spec hash beside them can name another strategy.

**Measured on this tree** (derived from data). The stores were read read-only from the live tree:
`data/trials/kc4_pool.jsonl` sha256/16 8b2ae15de4d28a6a, `data/loop_state/bg_passes.jsonl` a4759651543b1045
and `data/tester/registry.jsonl` 59c4aad40204a2c3. The harness is `research/data/R-CL1365/a02_replay.py`.

* There are 57 pass rows and 49 registry rows; 48 of the registry rows have a pass row. Interval keys:
  51 rows carry `interval: 1d` and 6 carry none. The row's *"all 57 historic pass rows carry no `interval`
  key"* is stale.
* Every pass row's spawn `instrument_bar_size` parses as `<instrument> <interval>`, and 57/57 instruments
  agree with it. Families: 51 equal, and the 6 CL-30 map-1 filings (`research/data/R-CL1365/measure_witness.txt`).
* The replay, as admitted/halted out of 48:

| mutation | HEAD production | HEAD separate feed | fixed production | fixed separate feed |
|---|---|---|---|---|
| control | 48/0 | — | 48/0 | — |
| drop_family | 48/0 | 48/0 (as `''`) | 0/48 | 48/0 (as the ledger's family) |
| drop_instrument | 48/0 | 48/0 (as `''`) | 0/48 | 48/0 (as the ledger's instrument) |
| family_swapped | 47/1 | 0/48 | 2/46 | 0/48 |
| instrument_swapped | 48/0 | 0/48 | 0/48 | 0/48 |
| interval_4h, interval_15m | 0/48 | 0/48 | 0/48 | 0/48 |
| instruments_injected | 48/0 | 48/0 | 0/48 | 0/48 |

  The results are in `a02_replay_head_46109f7d7.json` and `a02_replay_fixed.json`. Control admits 48/48 and
  its admitted identity is equal to the registry row (family, instrument, spec_hash, source_batch) on both
  codes, so no live strategy changes.
* The 2 fixed-production admissions are S-BG-10924 (`macd`) and S-BG-12567 (`ma_crossover`), each swapped to
  `ma_cross`, which is their own map-1 spawn family (`family_swap_admitted.txt`). This is the stated limit
  in section 11.

## 5. Classification

Not in the delegation interval. It touches no money, no venue order, no universe and no compliance. It is not
a §51 or §46.3 amendment, it is not an append-only rewrite, and it sends nothing outside. It adds **no new
number to a decision path**: it adds a refusal of rows that disagree with a record already hashed at
admission. It is an admission-integrity check on the paper tester's door (§28 identity, §46 stage
contracts), and its effect on today's stores is nil (control 48/48).

## 6. Pre-mortem

Assume the fix failed within a month. The likely reasons:

1. **A legitimate pass is halted.** A new spawn path writes a family or `instrument_bar_size` in another
   form (a multi-leg spawn other than the hold basket, or an instrument with a space in it). Mitigation:
   every live row was replayed (48/48); a halt names both sides and files the lesson, as every intake halt
   does; and a basket is read through the hold route's own id function.
2. **The pool read cost.** The pool has ~136k rows. Mitigation: `verify` now reads it ONCE (it was two
   reads before), because the spec hash, the bar size and the witness come from one row. The replay went
   from 67 s to 22 s over the same 720 calls.
3. **Map-1 rows are misread.** A row filed under map-1 from a shape that its rule does not declare is
   halted. That is the right outcome: it is CL-30's contradiction, and `bind_rule` refuses it too.
4. **The re-entry door refuses its re-runs.** `run_bound_rejudge`'s spawn writes the shape without a map
   version, and the witness reads that as rule-keyed. The `test_f153_rerun.py` suite stays green, and a twin
   is pinned.

## 7. Research, graded

The research leg was run on 2026-12-24. Full texts were used. A source read only second-hand is marked
NOT USED.

| Grade | # | Source | Read | Finding, and its scope |
|---|---|---|---|---|
| A | 1 | Saltzer, Reed & Clark, "End-to-end arguments in system design", ACM TOCS 2(4) 1984 | full | *"the end-to-end check ... must still be implemented no matter how reliable the communication system becomes"*. The checksum is *"stored with each file"* and compared with *"the checksum of the original"*. Scope: corruption in copying, not a source that was wrong when written. The spawn row is the origin's value, and the registry row is the far end. |
| A | 2 | Clark & Wilson, "A Comparison of Commercial and Military Computer Security Policies", IEEE S&P 1987 | full | Agreement between internal records is *"internal consistency"*, and a mismatch *"can be detected by an independent test"*. Separation of duty *"is effective except in the case of collusion"*. C4 requires an *"append-only"* log. Scope: people and fraud. "Collusion" read as "one writer" is our inference. |
| A | 3 | Knight, NASA CR-179835 (1986), the authors' report on the Knight & Leveson experiment | full | **Argues the other way:** *"Comparison testing will not reveal faults that cause identical wrong outputs"*, and *"unbiased errors do not, in general, cause independent failures"*. The same report also says comparison is *"a very useful and cost-effective method of fault elimination"* (about 0.995 detection in two-version systems). Scope: separately written programs, with same-base-program pairs set aside, so it gives no figure for one program writing two records. (grade as read: A for the TSE-reviewed experiment; the report itself is a grant report, and replication was not checked) |
| NOT USED | 4 | Knight & Leveson, IEEE TSE 12(1) 1986 | not readable (403 and connection refused); only a student critique was read | Not used. #3, the authors' own report, was read in its place. |
| A | 5 | Nosek et al., "The preregistration revolution", PNAS 115(11) 2018 | full (pre-publication manuscript) | A record committed before the outcome is a witness when it is held *"to an independent registry"*. *"Preregistration does not eliminate ... poor ... practices, but it does make them detectable"*. Scope: human bias. Its authors run the OSF registry. |
| A | 6 | Schneier & Kelsey, "Secure Audit Logs to Support Computer Forensics", USENIX Security 1998 (extended version) | full | An append-only log protects earlier entries against later change. It cannot vouch that an entry was true when written: *"U will write to the log whatever the attacker wants it to write."* Scope: an adversary, not honest bugs. The authors are at Counterpane (patent pending). |

**The other way:** #3 (and #2's collusion clause) argue that a witness written by the same process cannot
catch a shared wrong value. This shaped the build in three ways:

* It claims the witness is independent in time and store, never in code (the module's comment and section 11).
* It names the one place on our stores where the two records share a cause: map-1's shape-keyed family
  (CL-30).
* It does not claim that the compare proves the identity is RIGHT, only that it is the identity registered
  before the look (#5, #6).

## 8. Reconciliation

* **Code against vault.** The intake docstring (ruled 2026-08-30, correction 4) promises *"a mismatch is a
  DEFECT ... the defect is reported with both sides quoted"*, and I47 promised that absences *"say so"*.
  The code compared one row with itself and admitted absences. WHY: an **unbuilt intent**. When the
  authority moved from the workbook to the ledger (2026-09-18), the feed and the authority became one store,
  and nothing replaced the independent side the workbook had once been meant to be. The docstring itself
  records that the workbook was a render of the feed.
* **Code against research.** #1 and #2 say the check that settles correspondence compares the far end with
  the origin's own record. In this estate that origin is the spawn row, and the code had only hashed it.
  #3 overturns the assumption that two records agree because they are both right: the map-1 rows are the
  measured case where both rows of one loop carry a related, not identical, family.
* **Vault against research.** CL-30's ruling (F19: "never re-filed") keeps the map-1 spawn family as
  written. #6 says to read an append-only record as written and interpret it, never to amend it. The
  witness therefore reads map-1 through the shape, and re-files nothing.

## 9. Simulation leg

No figure, threshold or policy number moves, so step 13's MC gate is not owed. The own-measurement leg is
the replay over the live stores (section 4), on HEAD and on the fix, with identical inputs.

**Simulation leg (planted run):** tests/test_cl1365_intake_identity_witness.py

There are 10 plants, all RED on HEAD 46109f7d7, and 5 twins, GREEN on HEAD and after
(`research/data/R-CL1365/plants_on_head_46109f7d7.txt`). The plants:

* family or instrument not described by the spawn row, in production mode;
* a map-1 family on another shape;
* no family, and no instrument;
* legs injected on a single-instrument spawn;
* a feed's legs differ from the ledger's;
* a feed dropping fields is admitted under the ledger's identity;
* a basket's legs not matching its trial id's member digest;
* the re-entry door reading the spawn witness.

The twins are the agreeing row, the CL-30 map-1 filing, case and whitespace, a real basket, and a real
re-run.

**The obvious fix, and why it was wrong:** plain equality between the pass family and the spawn family.
On the live stores it would have halted 5 admitted strategies (S-BG-7903, S-BG-10696, S-BG-10924,
S-BG-12567, S-BG-14325) and every future re-ask of the 6 map-1 rows. Those strategies are right, and their
spawn rows were filed by map-1 (section 3, C).

**Scenarios the research covers that this misses:** #3's identical wrong outputs, a defect in the loop's
notion of a family written to both rows. The map-1 case is its measured instance, and two rules of one shape
under map-1 cannot be told apart (section 11).

**Agreement:** the three legs AGREE that intake admitted identities against no record the pass did not write:

* code: the feed is the ledger at the one call site, and the `continue` admits `''`;
* stores: on HEAD, production mode admits 48/48 of every non-interval mutation;
* literature: #1 and #2 put the settling check against the origin's record.

They DISAGREE on how far the witness can be trusted. #3 says a same-process witness shares failures, and the
stores show exactly one shared cause (CL-30 map-1, 6 rows). The build answers by reading that cause
through its owner map and stating the residue (2 swaps of 48 unseen), never by claiming independence.

## 10. What the build does that the checks do not require (R3)

* **Both doors run one compare.** `reentry.verify` reads the spawn witness through
  `intake.identity_disagreements`. The row named only `intake.verify`.
* **The admitted identity is the authority's.** A separate feed that drops a field is admitted under the
  ledger row's family and instrument, never `''`.
* **A basket's legs are read against the member digest its trial id carries**, through
  `hold_route.basket_trial_id`. No live basket pass exists yet. CL-401 writes them.
* **One pool read per verification instead of two**: the spec hash, the spawn bar size and the witness
  come from one row.

## 11. Leftovers

* LIMIT: under shape-family-map-1 the witness is the spawn row's SHAPE (CL-30, never re-filed by F19), so it
  cannot tell two rules of one shape apart. Measured: 2 of 48 family swaps admitted (S-BG-10924,
  S-BG-12567 to `ma_cross`). Map-2 spawns compare exactly.
* LIMIT: the spawn row and the pass row are written by one loop, so the witness is independent in time and
  store, not in code (#3). A defect in the loop's one notion of a family or instrument would be written to
  both.
* LIMIT: registry rows already admitted are not re-verified. Intake skips known ids, as before. All 48 agree
  with their witness today (control).
* LIMIT: BH-ISUS-001 is in the registry with no pass row (another route), so this door never read it, as
  before.

## 12. Break test (drill step 14)

The seven pre-adoption items:

* **Reused holdout:** none. Nothing is fitted.
* **Hindsight labels:** none.
* **Small N per cell:** stated. There are 48 live strategies and 15 mutations, on one code path. The count
  shows coverage, not independent evidence, and the map-1 cell is 6 rows.
* **Uncounted trials:** none. No strategy is scored.
* **Cost differences:** none.
* **A settled ruling it re-opens:** none.
  * CL-30 / F19 "never re-filed" is read as written, not re-filed.
  * CL-1130's interval owner is unchanged.
  * The ledger-as-authority ruling (2026-09-18) is applied: the admitted identity is now the ledger's.
* **An existing module it duplicates:** none. It reuses `shape_family_map`, `hold_route.basket_trial_id`
  and `spec_hash_from_pool`'s row.

### Break test F312-INTAKE-IDENTITY-WITNESS#1
- attack the check's own claim :: `tests/test_cl1365_intake_identity_witness.py` `test_plant_a_ledger_row_whose_family_its_spawn_record_does_not_describe_is_halted` (production mode: the mutated store row fed to itself, the shape I47's own compare could never see)
- include files I did not write :: `tests/test_f153_rerun.py` (its real re-run fixture drives the re-entry plant and twin) and `tests/test_cl401_basket_hold.py` (the real basket stage's pass, verified through the new witness)
- vary the world size :: `research/data/R-CL1365/a02_replay_fixed.json` (48 live strategies x 15 mutations over the 136k-row pool) against the one-row pools of the plants
- try the obvious fix and show it is wrong :: `research/data/R-CL1365/measure_witness.txt` (plain family equality would halt 5 admitted strategies, the CL-30 map-1 filings; section 9)
- run it where I did not write the tests :: `research/data/R-CL1365/a02_replay_fixed.json` (the live pass ledger, pool and registry, read-only; control 48/48 admitted and equal to the registry)
- reproduce on the unchanged code first :: `research/data/R-CL1365/plants_on_head_46109f7d7.txt` and `research/data/R-CL1365/a02_replay_head_46109f7d7.json` (10 plants RED; production mode admits every non-interval mutation)
- walk it on the AST, not on a string :: NOT PERFORMED (nothing here reads source text; the witness reads store rows)
