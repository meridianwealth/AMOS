# R-CL1416 build: the boundary comparison that writes (or withholds) the cutover, and the per-tick records it needs (F336 / CL-1416, G3)

Session A5, worktree wt-A5, 2026-12-22. Cluster F336-CREATION-OFF-TABLE-SOURCE, dispatched from batch
B-2026-12-22 (Hussain, 2026-12-22: "batch approved"). CL-1431 and CL-1432 were built by A11 (addenda 1726, 1736),
and so were the O-B reader (1780) and the (b) reader (1807). R-CL1416-1 Q1 was RULED B (addendum 1757) and Q2 was
RULED (addendum 1834: *"yes for ruling 2"*, keep the 2026-09-01 pre-registration, (b) by its words, mix-standardised).
What remains on CL-1416 is G3 of `research/R-CL1416-ob-reader.md`: *"the comparison that writes the flip"*.

## Route (R4)

**The claim, with its file and quote.** `data/prospecting/cutover_preregistration.md` (2026-09-01) requires each
criterion to be *"computed over the FULL phase, no partial reads"*, and says *"the table's candidates are its rows at
each tick"*. No store records either side per tick, so no phase can be read by those words.
- Step 1 (our own data): the live `data/prospecting/targeting_table.json` and `data/loop_state/bg_data_gate.json`
  are each rewritten whole. Their writers are `targeting_table.save` (`durable_replace.write_text`) and
  `scripts/loop_background.py` (`_dr.write_text(STATE / "bg_data_gate.json", ...)`). Neither has a history file. The
  fabric ledger holds 113,111 LOOK, 1,048 FOCUS_DECISION and other events, but no event lists a tick's table rows
  (kinds counted on the live ledger, 2026-12-22). `data/prospecting/loop_progress.jsonl` holds 108 full ticks
  carrying `cycle_on`, `release` and `tick_tail`, and no membership. Backups under `D:/AMOS-backup` begin on
  2026-12-13. The evidence branch `evidence/live-stores` carries neither file.
- Step 2 (docstrings): `timeframe_label_history.py` says *"the table is overwritten daily"*. Its store records each
  table row's 1d label per day, but it landed 2026-12-11 (2de4ca16), after release r20261207-0ba5bb7, so it is not
  live. It also cannot express a tick whose table is empty, or the table's mode.
- Step 3 (provenance and its scope): the (b) reader's own LIMIT L2, *"today's table stands in for each tick's ...
  until G3 supplies per-tick membership"* (`research/R-CL1416-b-reader.md`). Gate d4d10c95 also stated *"the fabric
  keeps no table history"*.
- Step 4 (consumer): nothing consumes a comparison. `emission.carried_mode` carries a flip, and nothing writes one.
- Step 6 (ledger): addendum 1807's LEFTOVERS: *"the boundary comparison that writes the flip (G3 ...), on the O-B
  and (b) readers, with L1's settle rule `CL-1416` (BUILD)"*.

The claim survives. **Step that answered: 1**, which is also clause (b): silence is not an explanation. The table has
read `shadow` all phase because no reader existed, not because of a recorded verdict.

## Differential

- **G3-a, no comparison runner (the ledger's reading).** Building only a reader would run at 2027-01-01 on
  today's table (L2's proxy) and on the one-sweep `bg_data_gate.json`. That is a partial read the pre-registration
  forbids. Break test item 4 shows the proxy and the per-tick read giving OPPOSITE verdicts on the same world.
- **G3-b, no per-tick record (chosen; it contains G3-a).** Without a membership and a gate-verdict history, no
  runner can read a phase by the words, now or at any later boundary. The evidence that separates them is the
  live read below: by the words, 2026-Q4 is UNREAD whatever runner exists, and 2027-Q1 becomes readable only if
  the recorders are live from its first tick.

## Gap

Missing: (1) a per-tick record of the table's membership, and a per-examination record of the data gate's verdict;
(2) a reader of criterion (a), and per-day attribution for (b); (3) the act that reads a closed phase, settles it,
records it and writes the flip. In their absence, today the table stays `shadow` by default and no phase's verdict
or miss is ever recorded. The 2027-01-01 boundary would pass silently.

## Classification

This touches the universe creation hunts, a STOP class. The universe change is Hussain's ruled B (addendum 1757),
with the rule and the reading of (b) ruled in addendum 1834. The build writes the flip only on a FINAL `CUTOVER`
over a fully covered phase, which is the pre-registration's own act (*"the table's `mode` flips to `sole_source`
with `cutover_ref` naming this file plus the comparison record's id"*). It changes nothing today: 2026-Q3 and
2026-Q4 read UNREAD. **No new number** enters a decision path. The settle rule (two consecutive identical reads)
has no threshold. Built **PROVISIONAL** (ledger 0766b79b) on three readings, surfaced below. Not Sharia, not a
venue order, not money.

**PROVISIONAL readings (self-resolved, for Hussain's confirm through amos-assistant):**
- **P1:** an UNREAD phase (not coverable by the words) is not a *"miss"* for *"a second consecutive miss is a
  finding"*. Recommendation: as built. Counting it would record a finding against the fabric's ranking that no
  data supports.
- **P2, the settle rule:** a phase is FINAL once two consecutive reads agree to the count. Later movement is kept
  as REFINE rows that never act. Recommendation: as built (see Research).
- **P3:** the pre-registration also says the comparison is *"logged as a research-lane phase-boundary event in
  the fabric ledger"*. That needs an eighth `FabricEvent` kind, which the enum's own docstring calls a governance
  act. It is logged in the pre-registration's directory only (`data/prospecting/cutover_comparisons.jsonl`), and
  the ledger half is asked, not built.

**FOR HUSSAIN, an act and not a ruling:** the recorders reach the loops only in an adopted release. For 2027-Q1 to
be readable by the words at the 2027-04-01 boundary, a release carrying this commit must be adopted BEFORE the
fabric's first tick on 2027-01-01. Otherwise 2027-Q1 is UNREAD too.

## Pre-mortem

Assume this failed within a month. Why?
- **The release lands mid-January:** 2027-Q1 reads UNREAD (coverage names the first unrecorded tick), shadow
  continues, and the failure is visible in the record. That is why the act above is surfaced now.
- **A same-day gate row is lost** (append failure): the loop logs it. Coverage catches a creation day with no
  row, but not one lost row among a day's thousands (L-G3-1).
- **The flip is written on a read that later moves:** the flip comes only after two identical reads. Later
  movement is REFINE with `verdict_would_change`, and never a second act.
- **A hand rollback is undone:** the module writes the flip once (`APPLIED`). A table reading anything but
  `shadow` is never touched.
- **The tick crashes:** both call sites are guarded, return the error into the tick's report, and never stop the
  tick or the sweep.

## Research

The rule's own sources are in the four-step notes (`research/R-CL1416-creation-sole-source.md` step 2,
`research/R-CL1416-2-cutover-power.md` section 2). What G3 adds is when a period's read is complete, which is the
settle question (L1).

| Grade | Source | Verbatim | Bears on |
|---|---|---|---|
| A | Akidau, Bradshaw, Chambers, Chernyak, Fernández-Moctezuma, Lax, McVeety, Mills, Perry, Schmidt, Whittle, "The Dataflow Model", PVLDB 8(12), 2015, https://www.vldb.org/pvldb/vol8/p1792-Akidau.pdf (Google; full text extracted with pypdf, 12 pages; read 1.3, 2.3, 3.2, 3.3.3, 3.3.4) | section 2.3: *"They are sometimes too fast , meaning there may be late data that arrives behind the watermark."*; section 3.2: *"Never rely on any notion of completeness."*; section 2.3, Accumulating: *"later results become a refinement of previous results."* | there is no completeness signal for the pool's dated rows (L1), so the act settles heuristically and records later movement as refinement (REFINE) |
| A, argues the other way | the same paper, section 2.3 and section 3.3.4 | *"They are sometimes too slow ."*; *"processing a majority of the data quickly is much more useful than processing 100% of the data more slowly."* | waiting costs latency. The settle rule waits one tick, not a fixed lag |
| NOT USED | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ | (not read: the fetch returned a browser-check page, 2026-12-22; addendum 1833, full text or not used) | would bear on P1 (deviation from a pre-registered plan). Asked for through amos-assistant if P1 needs it |

**Simulation leg (planted run):** tests/test_cl1416_g3_comparison.py

No figure, threshold or policy moves. The decision rule is the pre-registration's, as ruled in 1757 and 1834, and
its power was gated in 41e118d1 (Q2).

## Reconciliation

- **Code:** both readers exist, and `carried_mode` carries a flip. Nothing writes a flip, and nothing keeps a
  tick's membership or a gate verdict past the next write.
- **Ledger:** 1757 and 1834 rule the gated cutover and the reading of (b). 1807 names G3 with L1's settle rule as
  the open build.
- **Research:** completeness is unknowable for late-arriving records, so a decision on a period is a settled
  estimate with recorded refinement.
- **Where they disagree, and why:** the pre-registration (2026-09-01) presumes per-tick candidates. The code never
  kept them, an unbuilt intent. Nothing recorded since September could make up for that, so 2026-Q4 cannot be read
  by the words. That is a finding, not a reading choice.

## Measurement (derived from data, the live stores, read-only, 2026-12-22)

`py -3.14 research/data/R-CL1416/g3_live_measure.py --live <live root>`, output
`research/data/R-CL1416/g3_live_measure_2026-12-22.txt`.
- The three new stores are absent live, as expected before a release.
- **2026-Q3:** UNREAD, *"27 of 27 fabric tick(s) in the phase have no membership row (first 2026-09-04)"*.
- **2026-Q4:** UNREAD on coverage the same way. Its (b) incumbent reads sign 8,643/11,461, matching the (b)
  reader's 2026-12-21 measure to the episode.
- **Spelling:** 109 of today's 120 table symbols appear in today's gate keys, and 97 in screen episodes. The
  unmatched are new crypto listings and 3750.HK, never examined.

## Plants

`tests/test_cl1416_g3_comparison.py`: 14 collected. On HEAD 6132badf the file errors at collection (the module is
absent). With the new module dropped onto HEAD's code, 11 fail: the 7 plants (no per-day attribution in
`read_yield`, no wiring) and 4 twins that need `table_by_day`. 3 pass. Run on HEAD in a scratch export of
`git archive HEAD`. The build passes 14/14, and 40/40 with the O-B and (b) reader tests.

## Break-test before adopting

- **Reused holdout, hindsight labels:** none. The comparison reads only the phase that ended, and nothing is fitted.
- **Small N per cell:** the (b) strata are the (b) reader's refusal (an absent stratum is never 0). (a) refuses a
  table with no examined candidate.
- **Uncounted trials:** none. The rule is the pre-registered one, and Q2's clarification was KC4-counted in 1834.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It builds 1757's B, reads (b) as 1834 ruled, and adds no threshold. P1,
  P2 and P3 are readings and are surfaced.
- **An existing module it duplicates:** `timeframe_label_history` records table rows per day. It is not reused: it
  cannot record an empty tick or the mode, and it is a label store whose same-day re-run keeps the later read per
  instrument. `cutover_yield.read_yield` is reused for (b), extended with `table_by_day` and nothing else.
  `row_symbols` is reused for the spelling.

### Break test F336-CREATION-OFF-TABLE-SOURCE#5

`py -3.14 research/data/R-CL1416/breaktest_g3.py`, output `research/data/R-CL1416/breaktest_g3_2026-12-22_run1.txt`,
0 FAIL.
- attack the check's own claim :: item 1: a string "yes" is not ready; out-of-window and undated rows are excluded;
  an empty table refuses
- namesakes :: item 2: ASML.AS is not credited to an ASML.US table
- vary the world size :: item 3: 0 rows refuses; 1,000,000 gate rows in 0.55 s
- try the obvious fix and show it is wrong :: item 4: today's table as proxy FAILS (a) where the per-tick read
  PASSES, on one world
- coverage in the middle of a phase :: item 5: a missing tick on 11-01, and a creation day with no gate row
- run it where I did not write the tests :: `research/data/R-CL1416/g3_live_measure.py` on the live stores
- walk it on the AST, not on a string :: item 7: no clock or randomness; `_write_flip` has one call site, inside
  `_apply`, after the FINAL row is appended

## What the mechanism does that the check does not require (R3)

The ask is a comparison that writes the flip. The build also:
- keeps the per-tick records, so every later phase is readable, and refuses with the first missing tick named
  rather than reading part of a phase;
- settles before acting, and records late movement without acting on it;
- writes the record before the flip, and retries a failed flip from the record;
- never undoes a hand rollback;
- records a second consecutive miss as the pre-registration's finding, and keeps UNREAD apart from a miss.

**Agreement:** the code, the ledger and the research agree on a gated cutover that acts only on a complete,
settled read. The live measurement agrees that nothing changes today (both closed phases UNREAD, the table
`shadow`). They DISAGREE on one thing, and it is the finding: the pre-registration's own words cannot be met for
2026-Q4, because no per-tick record was ever kept. The first phase that can be read is the first one that begins
with these recorders live.

## LIMITS

- **L-G3-1:** a single lost gate row among a day's rows is not detected (the loop logs it).
- **L-G3-2:** the table in force on a day is the newest emitted on or before it (date granularity: neither store
  keeps a time, and no clock is read). A sweep that runs before the day's fabric tick is credited to that day's
  table.
- **L1 (carried):** the pool's `date` is not its write time. The settle rule answers it heuristically (P2), with
  refinement recorded.
