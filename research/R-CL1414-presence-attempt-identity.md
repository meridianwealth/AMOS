# R-CL1414 — a presence record shows when each attempt happened and which trial it was

F333 `PRESENCE-ATTEMPT-IDENTITY`, row **CL-1414** ([FABRIC], C-L8), session
A1, worktree wt-A1, 2026-12-11. Row logged from the fabric contract step 3
(session A6, measured 2026-12-10). Engineering, no ruling (the row's "Needs a
ruling" cell: `no`). Handed from batch B-2026-12-11c; started on
amos-assistant's word.

## 1. Route (R4, the defect claim with its file and quote)

**The claim** (vault `05-build/open-items.md`, CL-1414): *"every recut record
carries the recut date as both first and last attempt date, and one
cell-level trial id however many attempts it counts"*. File and quote:
`adaptive_apex/prospecting/presence_seeding.py`, `recut_from_bg_progress`:
`first_attempt_on=recut_on, last_attempt_on=recut_on,` and
`trial_ids=(f"kc4-pool:cells {instrument}|{family} (already "` /
`"counted at occurrence)",),`.

- Step 1 (our cached data): `data/prospecting/presence_records.json`
  (2026-12-08 16:45): 8,717 records, all dated 2026-12-08; re-measured here on
  a fresh recut of today's ledger (section 8): 8,712 of 8,712 recut records
  carry the recut day.
- Step 2 (the failing thing's own docstring): `presence.py` says of the
  `recut` tier *"`trial_ids` cite the ORIGINAL trials the attempts already
  consumed"*, and of the field *"One KC4 trial id per attempt for `fresh`;
  the ORIGINAL trials for `recut`"*. The record's own note says *"dates span
  the ledger's life, stamped at recut"*.
- Step 3 (provenance and its scope): the pre-registration
  (`data/prospecting/presence_preregistration.md`, tier 1) rules attempt,
  hit, exclusion, aggregation and snapshot; it rules **nothing** about dates
  or trial ids. The fabric contract C-L8 asks *"n_hits of n_attempts with
  dates, data snapshot hash and one KC4 trial id per attempt"* and *"100% of
  attempts carry date, hash and trial id"*.
- Step 4 (who consumes the value): `health/backfill.py` `DATE_FIELDS` dates a
  presence row by `first_attempt_on` (no earlier field is on the record); no
  other reader reads the dates or the recut's `trial_ids`
  (grep `first_attempt_on|last_attempt_on|trial_ids` over `adaptive_apex/`,
  `scripts/`, `tools/`).
- Step 5 (the store of what happened): `data/loop_state/bg_progress.jsonl`
  carries `t`, `run_id`, `seq`, `data_as_of` on every row since
  2026-10-13T00:50:31Z (F09 / CL-69; 260,928 rows, none unstamped after the
  first stamped one) and `strategy_id` on judged rows. The KC4 pool
  `data/trials/kc4_pool.jsonl` carries a REGISTERED row for every screen
  (`edge_screen.open_screen`).
- **Answered at step 3, by clause (a):** the record's own docstring (the
  ORIGINAL trials) and the contract (one id per attempt, with dates) disagree
  with the code; and by step 5: the fields the record lacks exist on the
  source rows, unread. The code changes (G1).

## 2. Differential

1. **The recut drops what the rows carry** (reader gap). Evidence: 7,811
   attempts carry `t`; 0 records show any date but the recut's. Confirmed.
2. **The rows never carried it** (writer gap). Evidence: `mark()` in
   `scripts/loop_background.py` writes `strategy_id` only from `judged`; the
   screen and pilot marks (`mark(cell, "screen: absent", ...)`,
   `mark(cell, f"pilot: {outcome}", ...)`) drop `probe`, the screen's
   registered trial id, which is in scope at both. Confirmed for the trial id
   (6,330 stamped attempts carry no id); refuted for the time (stamped since
   CL-69).
3. **The ids exist nowhere** (an absence). Refuted: the KC4 pool holds a
   REGISTERED screen row for every stamped attempt (section 8, the join).

Both 1 and 2 hold; the build closes both.

## 3. Gap (R3)

**Missing:** per-attempt identity on a presence record: when each attempt was
written, which KC4 trial asked its question, and the data time it read.
**What the system does today:** stamps every record with the day the recut
ran, which reads as "every family was tried on 2026-12-08", and cites one
string per cell that is not a trial id; the loop writes the screen's trial
id nowhere on the attempt's row.

**What the mechanism does that the check does not require:** it records the
data time (`data_as_of`) per attempt, the one a held-out boundary is checked
against (C-G17), not only a wall date; it states how each id was found
(`row` or `joined`) so a joined id is never read as a written one (MHRA
section 6.15, traceability); it refuses a record whose dates or ids its own
attempts do not show (`PresenceRecord.__post_init__`), so the recut date
cannot return; it says UNRECORDED where an attempt has no time, never the
recut date (R4 (c)); it keeps a judged row's strategy trial beside the
screen trial, never in its place; and it carries the recut's own date as
`recorded_on`, which `health/backfill.py` reads first, so that reader's
dating does not move.

## 4. Classification

Engineering. No money, venue order, universe or compliance act; no section
51 or 46.3 amendment; the pre-registration's criteria are untouched (it rules
no dates or ids, section 1); no append-only rewrite (the presence store is
overwritten in place by design, its own writer); no external send; **no new
number in a decision path**: attempts, hits, passes and presence are
unchanged on every record (section 8, census 0 moved), and nothing ranks or
gates on the new fields.

## 5. Pre-mortem

"This fix failed in a month: why?"
- The store grows past what the fabric pass can write each cycle. Measured:
  7.1 MB to 12.6 MB, recut 4.2 s to 7.1 s on 22,903 attempts. Linear in
  attempts; stated in section 11.
- The screen id spelling changes (`edge_screen.screen_trial_id`) and the join
  silently finds nothing. Then attempts read unidentified, counted, never
  wrong; and the writer half writes the id on the row, which needs no join.
- A join picks the wrong trial. It takes a pool row only when exactly one
  fits the cell's instrument, bar, rule and date; 0 of 10,283 joined ids are
  shared between attempts (section 8).
- A strict pool read stops the presence refresh (the CL-1155 class, a third
  time). The pool is read with `strict=False`; a missing pool reads empty.
- A reader treats UNRECORDED as a date. It is not a date string; the one date
  reader (`backfill._row_date`) reads `recorded_on` first.

## 6. Research, graded

### 6a. Graded source table

Research leg run 2026-12-11 (research-leg agent); every quote below was
fetched in that run.

| Grade | Source | Finding (verbatim) | Scope / depth |
|---|---|---|---|
| A | Bailey & López de Prado, "The Deflated Sharpe Ratio" (JPM 2014; SSRN preprint) | p.3: *"the most important piece of information missing from virtually all backtests ... is the number of trials attempted."* p.10 fn.1: *"the counter of trials cannot be turned back."* | primary, full preprint; asks for the count and the variance, no per-trial field |
| A | same, Appendix A.3 | *"the N used to compute E[max{SR_n}] corresponds to the number of independent trials"* | primary; **argues the other way:** an estimated effective N matters, not a raw per-trial log |
| A | Harvey & Liu, "Backtesting" (JPM 2015) | p.22: *"We do not observe the entire history of tests and, as such, we need to use judgment on an important input—the number of tests"*; p.17: *"needs only test statistics"* | primary, full text; **argues the other way:** a judged count suffices for the haircut |
| A | López de Prado & Bailey, "The False Strategy Theorem" (AMM 2021, R1 manuscript) | *"Even if the researcher declares the number of trials ... the theorem's hurdle may be understood as a lower bound."* | primary, manuscript; a declared count is a lower bound |
| A | Nosek et al., "The Preregistration Revolution" (PNAS 2018, manuscript) | p.6: *"'Who has observed the data?'"*; p.8: *"Sealing a holdout dataset and preregistering ... before unsealing converts postdictions ... to predictions"* | primary, manuscript; what data was seen, and when, is the question; names no field |
| B | FDA, "Data Integrity and Compliance With Drug CGMP: Q&A" (2018; a regulator, sells nothing, not peer-reviewed) | Q1.b: metadata *"could include a date/time stamp documenting when the data were acquired, a user ID ..., the instrument ID"*; Q12: *"You must document, or save, the data at the time of performance"* | primary, full text; drug records, not research trials |
| B | MHRA, "GXP Data Integrity Guidance and Definitions" Rev 1 (2018; a regulator) | §5.1: *"may be necessary to prevent recreation of a record"*; §6.15: corrections should *"provide visibility of the original record, and traceability of the correction"*; §6.13 legacy: *"an alternative control may be achieved"* | primary, full text; the nearest source to the back-fill question |
| B | W3C PROV-DM (2013; a standards body; the estate has graded it A and B, R-CL827) | §5.1.2: *"id: an identifier for an activity"*; *"startTime: an OPTIONAL time"*; §3: "-" marks an unavailable optional argument | primary, partial read; an absent time may be written as absent |
| A | Rubin, "Inference and Missing Data" (Biometrika 1976) | abstract: ignoring the missing-data process is valid under "missing at random" | abstract only; data values, not provenance fields |
| E | whether the DSR hurdle moves when the count excludes, declares-missing or imputes undated trials | — | none found; worth pre-registering (section 11) |

Not retrieved: Bailey, Borwein, López de Prado & Zhu 2014 (403/404); López de
Prado 2018 (book); 21 CFR Part 11's own text.

### 6b. What the sources settle, and what they leave

Settled (A): every trial, failures included, enters the count, and the
counter never runs back; data seen before a look turns a prediction into a
postdiction. Settled only in regulated record-keeping (B, FDA and MHRA): a
record carries its time and an id, written when the act happens, never
recreated later, and a correction keeps the original visible. Open: no
finance source requires a time or id per trial for the count to be valid
(Harvey & Liu argue a judged count suffices); no source addresses
back-filling a missing time or id. **Decided on A, shaped by B:** the count
is unchanged (A); the per-attempt time and id are written at the act from
now on and, for the past, only READ from records written at the act (the
pool's REGISTERED rows), never recreated, and each joined id says it was
joined (B). Times are never back-filled; an absent time is written as
UNRECORDED (PROV-DM's unavailable marker, B).

## 7. Reconciliation

- **Code** (what runs): the recut stamps the recut date and one cell string;
  `mark()` writes `t`/`run_id`/`seq`/`data_as_of` on every row since CL-69
  but the screen's trial id on none.
- **Vault** (what was ruled): C-L8 asks dates and one trial id per attempt;
  the pre-registration rules no dates or ids; the record's own docstring
  says the recut cites the ORIGINAL trials.
- **Research** (what is known): the count needs every trial (A); per-trial
  time and id are a record-keeping norm (B), not a statistical requirement.
- **Why they disagree:** an unbuilt intent. The recut predates CL-69 (it was
  written when no row carried a time) and was never revisited when the rows
  gained one; the screen's id was put on the pool, not on the progress row.
  Not a stale document and not an overturned assumption.

## 8. Own measurement (measured on this tree, 2026-12-11)

Script `research/measure_cl1414_presence_attempts.py`, output
`artifacts/cl1414_presence_attempts/measure_20261211.json`; join probes
`artifacts/cl1414_presence_attempts/join_probe_20261211.txt`. Derived from
data: the live tree's `data/loop_state/bg_progress.jsonl` (115,056,132 bytes)
and `data/trials/kc4_pool.jsonl`, copied once and read by both recuts.

- Census: the recut at base 4d6d5780 and this tree's, over the same bytes:
  8,712 records each, **0 moved** in (attempts, hits, passes, present,
  snapshot).
- Attempts 22,903: dated 7,811; `data_as_of` 7,808; screen trial id 10,283
  (all `joined` today: no row carries `trial_id` until the writer half lands);
  `strategy_id` 1,481; ids shared by two attempts 0; unidentified 12,620, all
  unstamped.
- The 12,620: 11,942 dated cell keys with NO pool row carrying the effect as
  its rule segment; consistent with, not verified per row against, CL-113's
  finding that before 2026-10-07 the screen id carried no rule (*"10 of 16
  effects found the FIRST effect's id already in the pool ... registering no
  trial of their own"*, `edge_screen.screen_trial_id`); and 678
  non-continuous cells whose key carries no date.
- Records: first attempt dated on 1,228 (UNRECORDED 7,484); last dated on
  5,166 (UNRECORDED 3,546), 2026-10-13 to 2026-12-11. Old recut: 8,712 of
  8,712 dated the recut day.
- Multi-attempt records 5,524; with one id per attempt 868 (old: 0 by
  construction).
- Store 7,102,453 to 12,623,888 bytes; recut 4.24 s to 7.09 s; save/load
  round trip equal.
- **The obvious join was wrong three times before it was right** (the probe
  file keeps all four): keyed on the attempt's wall date, on its data date,
  and on the date part, it matched 0 of 6,330, because the pool spells the
  instrument with its bar size (`SCREEN-NOKSEK.FOREX 15M-...`). Keyed on the
  cell's own instrument, bar size, effect and date it matches exactly one for
  6,330 of 6,330 stamped, 1,481 of 1,481 judged and 2,472 unstamped.

## 9. Simulation

**Simulation leg (planted run):** tests/test_cl1414_presence_attempt_identity.py

No figure, threshold or policy in a decision path moves (census 0 moved), so
no MC is owed (drill step 13); the whole-store census of section 8 stands in
its place. Scenario coverage against the research's cases:
- a time recorded at the act: `test_plant_attempt_dates_come_from_the_attempts_not_the_recut`,
  `test_plant_each_attempt_carries_the_data_time_it_read`;
- an id per trial, the counter never back: `test_plant_one_trial_id_per_identified_attempt_never_a_cell_citation`;
- a record never recreated, a join traced: `test_plant_an_unnamed_attempt_joins_its_one_registered_screen`,
  `test_plant_an_ambiguous_or_undated_join_names_no_trial`, `test_plant_an_id_without_its_basis_is_refused`;
- an absent time written as absent: `test_plant_unstamped_attempts_read_unrecorded_never_the_recut_date`,
  `test_plant_undated_history_then_stamped_attempts`,
  `test_plant_an_unstamped_row_after_a_stamped_one_unanchors_the_last_date`;
- written at the time of performance: `test_plant_every_attempt_mark_in_the_loop_writes_its_trial_id`,
  `test_plant_mark_writes_the_trial_id_onto_the_row`;
- the count unchanged: `test_twin_counts_and_presence_do_not_move`.

## 10. Break-test, the seven items

- Reused holdout: none; no look is taken, outcome labels only (P-R35).
- Hindsight labels: the join is keyed on the cell key and the pool row, both
  written before the recut; no outcome enters the key. Unique-or-nothing.
- Small N per cell: N/A; a census of the store.
- Uncounted trials: none added; the build makes the counted ones visible.
  The 11,942 attempts with no pool row of their own rule are reported as
  unidentified, never given another effect's id.
- Cost differences: none.
- A settled ruling it re-opens: none. The pre-registration's criteria are
  untouched and its five dated sections stand; CL-1155's vocabulary contract
  still holds (`test_twin_the_writer_vocabulary_contract_still_holds`).
- An existing module it duplicates: none. `cell_prediction.parse_cell_key`
  is reused for the symbol, effect and bar; its date read takes a
  10-character date only, so the 15m date is read beside it (no caller reads
  its date today, a latent limit, section 11). `look_ledger` and `long_leg`
  filter screen trials but join none to a cell.

**Agreement:** the three legs agree that the record should name each
attempt's time and trial and that the count must not move: the vault asks
for it (C-L8), the store already holds it (the rows and the pool), and the
record-keeping sources (B) say a record is written at the act and never
recreated. Where they part: the finance sources (A) say a judged count is
enough for deflation and ask for no per-trial field, so the build is a
record-keeping and audit gain, not a change to any statistic; and the B
sources warn against recreating records, so past times are never filled in
and past ids are only joined to rows written at the time, each marked
`joined`.

## 11. Stated limits, carried

- 12,620 of 22,903 attempts (all written before 2026-10-13) carry no id, and
  7,484 records have an UNRECORDED first date. They cannot be recovered
  without guessing; the record says so.
- The store grows linearly with attempts (12.6 MB today).
- `parse_cell_key` drops a `YYYY-MM-DD HH:MM` date (latent: no caller reads
  it). Not changed here.
- C-G17's held-out check is now computable per attempt (`data_as_of`) but is
  not computed here; the held-out calendar join is its own build.
- Grade E, not run: how far the DSR hurdle moves with undated trials
  excluded, declared or imputed.
- The writer half (screen trial id written on the row) lands in a second
  commit once `scripts/loop_background.py` is free (held by A9 / F332 at
  build time); until then the join carries every stamped attempt.

*Dated note, 2026-12-11 (session A1):* the writer half landed after A9
released `scripts/loop_background.py`: `mark()` takes `trial_id` and writes
it on the row, and the screen, pilot and judged marks pass `probe` (assigned
unconditionally at loop-body level before all three, so no earlier
iteration's id can reach a mark). The two plants
(`test_plant_every_attempt_mark_in_the_loop_writes_its_trial_id`,
`test_plant_mark_writes_the_trial_id_onto_the_row`) were RED on 0f3aba67. New
attempts carry `trial_id_basis` "row"; section 11's last limit is closed.

### Break test F333-PRESENCE-ATTEMPT-IDENTITY#1
- attack the check's own claim :: `tests/test_cl1414_presence_attempt_identity.py::test_plant_the_record_refuses_a_span_its_attempts_do_not_show` (a record handed the recut date with attempts that show another is refused, so the claim is enforced by the type, not by the recut's good behaviour)
- include files I did not write :: `artifacts/cl1414_presence_attempts/measure_20261211.json` (the live bg_progress.jsonl, 115 MB, and kc4_pool.jsonl, both written by the creation loop)
- vary the world size :: `research/measure_cl1414_presence_attempts.py` (fixtures of 1 to 3 rows in the plant file; the live store's 22,903 attempts over 8,712 records)
- try the obvious fix and show it is wrong :: `artifacts/cl1414_presence_attempts/join_probe_20261211.txt` (the obvious joins, by wall date, data date and date part, matched 0 of 6,330; the right key is the cell's own instrument, bar, effect and date)
- run it where I did not write the tests :: `tools/suite_time.py focused --scanners` (2,874 collected, 2,864 passed; the reds named OWN 1 fixed, PEER 5, ENV 3, ledger addendum 1740's dated note)
- reproduce on the unchanged code first :: commit 4d6d5780 (15 of 17 RED) and commit 0f3aba67 (the 2 writer plants RED)
- walk it on the AST, not on a string :: `tests/test_cl1414_presence_attempt_identity.py::test_plant_every_attempt_mark_in_the_loop_writes_its_trial_id` (walks every mark() call in scripts/loop_background.py and classifies its literal outcome prefix)
