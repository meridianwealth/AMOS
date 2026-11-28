# R-F86 (build) — retiring a health work order from the register, and the three faults underneath it

Cluster **F86-WORK-ORDER-RETIREMENT**: CL-291, CL-293, CL-294, CL-296.
Session adaptive-apex-oneclick-prod-8a, 2026-10-19, handed by Hussain at this
terminal (recorded by amos-assistant). The research leg is prod-18's
`research/R-F86-work-order-retirement.md` (addendum 766, 2026-10-16); this note
is the BUILD's: what was re-measured, what the build changed from that design
and why, the graded sources read from source, the Monte Carlo, and the
reconciliation. Pre-registered in
`artifacts/mc_f86_order_retirement/preregistration_build.md` (SHA-1
`6861ff805e653d0bbc461f4c995aef9a99999cce`, hashed before the gate's first run).

## Route (R4, re-run on 2026-10-19, HEAD e49d264)

| Step | Read | What it said |
|---|---|---|
| 1 own data | `data/health/work_orders.jsonl` (1,631 rows), `fix_loop/checker_events.jsonl` (159), `harness_ledger.jsonl` (28,672) | 161 live orders, 19 CLOSED, 628 SUPERSEDED; 113 live rows, 18 closed events, all "closed without proof" |
| 2 own docstring | `adaptive_apex/health/fix_loop.py` | *"close an open row whose detector has read GREEN on each of the last QUIET_DAYS run days"* — rows, never orders; *"the checker opens rows (nightly, from its own detectors)"* — only on a FIRING night |
| 3 provenance | `adaptive_apex/health/work_orders.py` `group_by_origin` | `order_id=f"WO-{seedf.run_on}-{counter:04d}"` with `counter = 0` per call: the id's scope is one call |
| 4 consumers | `closure_chain.latest_orders` ("Last row per order_id"), `fix_loop.checker_step` (`meta.order_id`), the closure chain (keyed on order id) | every reader assumes an id names one condition |
| 5 the store | the fix-loop rows against the orders | **10 live rows carry a `meta.order_id` that now names a different condition**; on 2026-10-18 `FX-F-MECH-GROUNDED-HC.row.future` closed `WO-2026-10-10-0003`, which is `H32.fabric.stage3_filling`'s order — FIRING on 2026-10-19 with no live order |
| 6 the ledger | addendum 766 | the four faults logged, the design break-tested on a reference, nothing built; R-F86-A raised, R-F86-1..4 provisional |

Clause (a): the register (a row says DONE) and the detector (the condition
fires) are two owners, and their contradiction is the finding — the build
names it FALSE_DONE rather than picking a side.

## Differential (step 4)

For CL-291 two gaps were separable: (i) *no key exists* from an order to a
fault, or (ii) *a key could be inferred* from the fault log's text and the
join was simply never written. The store separates them: 44 of 161 live
orders have a textual candidate, and the candidates are dominated by CL-108
and CL-291 themselves (33 each) because those rows' prose names the question
classes — a name match, not a reference. (i) is the gap; (ii) was refuted by
the measurement and the design never infers.

For CL-294: (i) the counter restarts per call, or (ii) the finding's `run_on`
is reused across nights. Both hold and compound: the fix changes the date to
the FILING night and the suffix to the condition hash, so neither can collide.

## Gap (R3)

**Missing:** a key from a condition to the fault(s) that fix it; a close for a
rowless order; a unique order id; a re-raise after a close. **What ran in
its absence:** a row closed on three quiet days whatever the register said;
17 orders stood open with nothing able to close them; one condition's close
closed another's order; a returned condition read AMBER or RED every night
with no order anywhere. **What the mechanism does that the check does not
require:** the proof is written on the order AND the row's event so the
fold reads CLOSED (a register proof beside the agent's); every close writes
`closed_on`; a re-raised order carries `reraised_from`; the class tally
rides on one receipt every night; candidates are printed for a person.

## Classification (step 6)

Inside the delegation interval: no money, no venue order, no universe or
compliance change, no §51/§46.3 amendment, no append-only rewrite (the old
ids and the 19 CLOSED rows stand; new rows are appended), no external send,
no NEW NUMBER in a decision path (QUIET_DAYS and AMBER_PERSISTENCE_DAYS are
reused, never re-chosen). R-F86-A is the one question that is Hussain's and
it is carried as a provisional with its break-test, below.

## Pre-mortem (step 7)

Assume this failed in a month. The likeliest reasons, each with what was
built against it: (1) *no key was ever declared* — coverage is forward-only
by design and `tools/order_keys.py` prints the candidates nightly; the
mechanism is useful before any key exists because CL-293, CL-294 and CL-296
act without one; (2) *a DONE-driven retirement closed something still
broken* — FALSE_DONE suppresses the close and the live-reading predicted 0
false dones while no key exists; (3) *the re-raise storms* — it uses the
inlet's own persistence (three AMBER run days) and a live order absorbs
repeats (F55); the live reading predicted 0–2 and read 0; (4) *the row and
the order disagree again* — the row's close now resolves the order by
condition, so a re-minted id cannot cross them.

## Sources (graded; the third leg)

| Grade | Source | What it establishes here | Read from source? |
|---|---|---|---|
| A | Zimmermann, T., Nagappan, N., Guo, P. J. & Murphy, B. (2012), "Characterizing and Predicting Which Bugs Get Reopened", *ICSE 2012 (SEIP)*, 1074–1083 | Reopens come from fixes marked done that did not hold: *"The bug is hard to reproduce and so the fix was made without being able to fully verify it"*; *"Bug is verified fixed in a feature of developer's branch and the fix takes too long to hit the main branch"*; the authors ask *"How can we reduce the complexity of branching, which allowed bugs to be 'verified' in the wrong branch and leading to bug reopens?"*. That is FALSE_DONE's shape: a DONE claim is not the detector's agreement, and R-F86-4's same-day rule is the "wrong branch / not yet in the build" case made explicit | **Quoted from source** (the PDF at thomas-zimmermann.com, text extracted with pypdf) |
| A | Bird, C., Bachmann, A., Aune, E., Duffy, J., Bernstein, A., Filkov, V. & Devanbu, P. (2009), "Fair and Balanced? Bias in Bug-Fix Datasets", *ESEC/FSE 2009*, 121–130 | **Argues the other way on R-F86-1.** A link between a fix and its record exists for only a fraction of fixes and that fraction is biased: *"In the apache project, 63% of the fixed minor bugs are linked, but only 15% of the fixed blocker bugs are linked."* Requiring a declared key therefore leaves most orders UNKEYED (161 of 161 today), and the unkeyed set is not a random sample. The build accepts that cost and states it (coverage forward-only; candidates printed), because the alternative — inferring the key from text — was measured here at 33 of 40 false | **Quoted from source** (the UC Davis PDF) |
| A | Reiter, R. (1977/1978), "On Closed World Data Bases", UBC TR 77-16; in Gallaire & Minker (eds.), *Logic and Data Bases*, Plenum | *"if no proof of a positive ground literal exists, then the negation of that literal is assumed true"*, which is sound only where *"it is natural to explicitly represent only positive knowledge"* — i.e. for a COMPLETE record. Hence DONE_UNCONFIRMED and an UNMEASURED last day never retire, a close with no readable date cannot be re-raised on AMBER, and a fault row's silence about an order is not a key | **Quoted from source** (the UBC technical report scan; abstract and §1 carry a text layer) |
| A | Codd, E. F. (1970), "A Relational Model of Data for Large Shared Data Banks", *CACM* 13(6), 377–387 | A primary key identifies one tuple; a reader keyed on it is only as sound as that uniqueness. CL-294's counter broke it and `latest_orders` assumed it | **CITED AND NOT QUOTED** (the UPenn copy is a CCITT scan with no text layer) |
| A | Khatoonabadi, S., Costa, D. E., Abdalkareem, R. & Shihab, E. (2023), "Understanding the Helpfulness of Stale Bot for Pull-based Development: An Empirical Study of 20 Large Open-Source Projects", *ACM TOSEM* (arXiv 2305.18150; DOI 10.1145/3624739 — the DOI page refused the fetch, so the venue is taken from the arXiv comments line) | **Argues the other way on R-F86-A / CL-293.** Closing on inactivity *"can help deal with a backlog of unresolved PRs"* but *"relying solely on Stale bot to deal with inactive PRs may lead to decreased community engagement"*. The objection is to closing on SILENCE. I54's close — kept here and offered to rowless orders — is on three MEASURED GREEN readings, never on silence (a SKIPPED night is not quiet), and the register-side staleness is named QUIET_UNMARKED rather than swallowed | **Quoted from source** (the arXiv abstract) |
| B | NIST/SEMATECH *e-Handbook of Statistical Methods* §6.3.2 (the Western Electric rules; Champ & Woodall 1987 for the false-alarm rate) | Run rules are evaluated over the recent points of the chart; *"Adding the WECO rules increases the frequency of false alarms to about once in every 91.75 points, on the average."* CL-296's re-raise therefore adds NO rule: it reuses the inlet's AMBER persistence over post-close points only. Graded B: a government handbook, not peer-reviewed, and the "after the change" reading is ours | **Quoted from source** |

## Reconciliation (step 9) — code, vault, research

- **Code vs vault.** The vault (I54's row, 2026-10-05) says *"closes it on 3 GREEN run days"* and *"closed what went quiet"*; the code closed ROWS, and 17 orders had no row — the vault described the intent, the code reached only the units that had fired once since 2026-10-06. Resolved by offering the same rule to rowless orders (A3), not by changing the rule.
- **Code vs research.** Codd's uniqueness was assumed by every reader and broken by the minting; the research says the key must be derived from identity, not from a position — A1 derives it from the condition.
- **Vault vs research.** Hussain's assignment (*"it should be in the register row saying its done"*) and Zimmermann 2012 agree that a DONE claim needs a verification beside it; Bird 2009 warns that the verification link will be sparse. Both are kept: the register is the claim, the detector is the verification, and the sparse key is declared rather than inferred.
- **Where prod-18's design was amended, and why** (the pre-registration carries each): the id's date is the FILING night (A1) because a re-raise is cut from an old finding row; the orphan rule reads "no LIVE row" (A3) because a row closed for an earlier instance leaves the order where no row would; the row closes by CONDITION (A2) because the store showed 10 rows crossed by re-minted ids; FALSE_DONE suppresses the quiet close (A4) because a named contradiction that closes anyway is a contradiction nobody repairs; the re-raise is the inlet's own rule (A5) rather than a reference copy of it.

## Measured on this tree (2026-10-19, HEAD e49d264; the own-store leg)

- 161 live orders (0 BLOCKED); 99 FIRING tonight, 17 GREEN, 34 with no receipt tonight, 8 UNMEASURED, 3 with no question ids.
- 17 OPEN orders with no row and three GREEN days (CL-293): the same 17 as 2026-10-16.
- 10 live fix-loop rows whose `meta.order_id` names another condition (CL-294's live effect); the 2026-10-18 close of `WO-2026-10-10-0003` by the wrong row.
- 19 CLOSED orders; 4 conditions fired after their close (`station.real_lessons`, `station.real_lessons_per_day` on 2026-10-15 then GREEN; `HC.false_alarms` and `H32.fabric.stage3_filling` on 2026-10-19), each ONE AMBER day: 0 re-raise under the inlet's rule, as pre-registered (0–2).
- 44 of 161 live orders have a textual candidate; the candidates are CL-108 (33) and CL-291 (33), i.e. the prose of fault rows that name question classes. 0 keys declared.
- `done_index.build_done_index()` over the whole register takes 957 s on this machine (651 rows, 172 BUILT-AND-VERIFIED), which is why `order_retirement.load_register_view` verifies only the keyed CLs' rows and reads nothing while no key is declared.

## Simulation (step 13) — `scripts/mc_f86_build_retirement.py`, record `artifacts/mc_f86_order_retirement/run_build_2026-10-19.json`

20 of 20 plants as pre-registered through the REAL `checker_step` and
`work_order_inlet` on planted estates (P1 FALSE_DONE open+AMBER; P1b/P1d
RETIRE with proof, row CLOSED; P3 QUIET_UNMARKED named; P4 split fold; P5
UNKEYED; P6/P6b/P6c/P6d the orphan; P7 unconfirmed; P8/P8b/P8c ids; P9 close
by condition; P2/P2b/P2e/P2d the re-raise). 3 of 3 mutants caught. 400 random
worlds per seed on fixed seeds 7 and 11 and fresh seed 20261019: 0 invariant
violations on `classify` (RETIRE only when quiet after DONE with no post-DONE
fire; FALSE_DONE iff DONE and a post-DONE fire; nothing DONE-class when a CL
is not DONE), 0 disagreements between `reraise_candidates` and an
independent oracle (RED/ERROR at once; AMBER on three post-close days), 10,000
random conditions to 10,000 distinct ids. Two runs byte-identical. Live
predictions held: 17 orphans (15–19), 0 false dones, 0 re-raises (0–2).

**Two of the gate's own checks were false and were found by running it:**
the inlet worlds planted bare ledger rows that `HarnessLedger.receipts()`
drops, so P2e read 0 for a reason unrelated to the rule; and the live
re-raise reading treated every CLOSED CAPABILITY finding as "found tonight"
and read 6 — a CAPABILITY finding is produced only by the nightly's own
inlet and cannot be read offline, so those are counted and named instead.

## Break-test before adopting (step 14)

- *Reused holdout:* none — no fitted parameter; QUIET_DAYS and
  AMBER_PERSISTENCE_DAYS are reused.
- *Hindsight labels:* the live predictions were written before the gate ran
  (the pre-registration's SHA-1).
- *Small N per cell:* 400 worlds per seed, three seeds; the live reading is
  one night and says so.
- *Uncounted trials:* the first gate run was RED on two of its own checks;
  both are recorded above, neither changed a plant or a prediction.
- *Cost differences:* none.
- *A settled ruling it re-opens:* I54 (DONE, ratified) — kept unchanged for
  every unkeyed and quiet-unmarked order; FALSE_DONE suppresses the close
  only where the register itself contradicts the detector, which I54 never
  addressed. R-F86-A stands raised.
- *An existing module it duplicates:* `capability_inventory --check` on
  "retire", "work order", "condition_key", "false done", "done_index":
  `done_index` verifies a row and is called, not copied; `closure_chain`
  reopens before a close and is untouched; nothing else retires an order.

**Agreement:** the three legs agree on the mechanism and disagree in one
place, which the build records rather than resolves.
- The own-store measurements show each gap live (0 keys; 17 orphans; 10
  crossed rows and one wrong close; 4 post-close returns with no order).
- The simulation shows every clause necessary and seen through the real code,
  and that the live reading matches the pre-registered predictions.
- The sources support declared-not-inferred keys (Reiter), unique ids
  (Codd), verification beside a claim (Zimmermann) and persistence after the
  change (NIST); Bird 2009 says the declared key will be sparse and biased,
  and the build accepts that as the stated forward-only floor; the Stale-bot
  study objects to closing on silence, which I54's measured-green close is
  not.
- **The disagreement:** Bird's bias means the UNKEYED set is not a random
  sample of orders, so no figure derived from keyed orders alone may be read
  as a rate for the estate. Nothing here derives one; the limit is stated.

## Rulings and provisionals

- **R-F86-A — RAISED (prod-18), carried as a self-resolved PROVISIONAL under
  addendum 718.** Whether a keyed condition that is quiet while its CL is
  NOT DONE should stay open (the assignment's third plant) or close under I54
  and be named. Recommendation: close under I54 and name it QUIET_UNMARKED
  (built). Break-test: P3 (the order closes, `closed_by` names the CL and
  why it is not DONE); the Stale-bot objection (closing on silence) does not
  reach a close on three measured greens. Alternative, if he rules against:
  one line in `checker_step` treats QUIET_UNMARKED as FALSE_DONE does
  (suppress and name) — the gate's P3 would then expect OPEN.
- **R-F86-1..4** (prod-18's): built as designed; IN FORCE, AWAITING PRESENTATION.
- **R-F86-5** (A1, the id's date is the filing night), **R-F86-6** (A2, a row
  closes by condition), **R-F86-7** (A4, FALSE_DONE suppresses the quiet
  close), **R-F86-8** (A5, the re-raise is the inlet's own persistence over
  post-close receipts; a CAPABILITY finding on reappearance): self-resolved,
  break-tested (P8/P8b, P9, P1/P1b, P2/P2b/P2e/P2d), IN FORCE, AWAITING
  PRESENTATION.

## Known gaps (carried)

- Coverage is forward-only: 161 standing orders carry no key; a key is
  declared by the session folding a fault, with the addendum named.
- 41 orders have no detector to retire on (no own receipt, UNMEASURED, or no
  question ids); no key changes that.
- A FOLDED_DONE fault (no register row) cannot retire an order by key: there
  is no row to verify against git.
- `done_index`'s same-day limit carries over.
- The 10 crossed rows and the 19 old CLOSED rows are read through
  `closed_by`; nothing rewrites them.
