# R-CL1341: RP-COORD-1's evidence lives only in transcripts the client deletes after 30 days (F149 / CL-1341, session A13, 2026-12-18)

Needs a ruling: **no** (the row's own cell). What this builds is a keeper. Scoring the block needs S3's independent
labels, and those labels, and whether a block that lost evidence can still be scored, are not built here. They are
raised through amos-assistant.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/coord_speed.py` (at 2a05d9e7): `extract` reads
`~/.claude/projects/...` transcripts directly, *"Pure but for `extract`, which reads the transcripts once"*, and
nothing keeps what it reads. `tools/coord_speed.py` re-extracts on every run.

**Step that answered: 3 (the provenance and its scope).** `BASELINE` is documented as measured on *"the four
transcripts WHOLE"*. The source's scope is those transcripts, and Claude Code deletes them after `cleanupPeriodDays`,
default 30. That is the same vendor fact `instruction_loads`' docstring cites, grade A. Step 5 (the store): the row
measured on 2026-12-10 that the baseline replays at S2 n=67 against the ruled 333.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check coord_speed` and `--check instruction_loads`: the estate already keeps a
digest of transcripts for exactly this reason (`governance/instruction_loads.py`, `keep` through `locked_append`,
keyed so it runs any number of times). This build mirrors that, and nothing else keeps coordinator events.

## 3. Differential

- **D1, no keeper (CL-1341).** Separates: delete a transcript and its events are gone from every reader. Plant 1.
- **D2 (not the gap here): the block was never scored, because S3 was never labelled.** True, but labelling needs an
  independent reader and Hussain's route (R-CL616-2). A keeper is owed whichever way that goes, because every day
  without one deletes more.
- **D3 (rejected): raise `cleanupPeriodDays`.** That is a `.claude` settings write, which is Hussain's act (addendum
  1134). It also keeps every transcript estate-wide, not just the evidence, and does nothing for what is already gone.

## 4. Gap (R3)

**What is missing:** a store of the events RP-COORD-1 is scored on that outlives the transcripts.

**What the system does today in its absence:** every reader re-extracts from disk; the baseline has already lost
266 of its 333 S2 intervals, and the block (2026-11-13 to 11-27) is losing a day each day from 2026-12-13.

**What the mechanism does that the check does not require:** `keep` appends only events not already kept (by
`extract`'s own de-duplication key), and every reader of the tool reads kept plus on-disk, merged, so a transcript
deleted after `keep` loses nothing. An unparseable kept line is skipped and never invents an event.

## 5. Classification

No money, order, universe or compliance path; no §51 or §46.3 amendment; no append-only rewrite; no new number in a
decision path. A new LIVE store, `data/governance/coord_events.jsonl`, written only by the tool's `keep` through
`locked_append`; the store-write censuses pass (section 11).

## 6. Pre-mortem

"In a month this failed." (1) Nobody runs `keep`, so it decays again. The same limit stands on `instruction_loads`.
It is run once at landing, and the W6 asks amos-assistant to run it at each sitting until a scheduler carries it.
That is a LIMIT in LEFTOVERS. (2) The kept text holds a message with a secret in it. It stays out of git under the
live tree, as the transcripts did; S11 forbids logging credentials, and the coordinator's messages carry none by
rule. (3) The transcript format changes. `extract` would read zero new events, which `keep` reports as `added 0`,
never as a pass.

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| ~~A~~ | ~~Claude Code settings documentation, `cleanupPeriodDays` (vendor; cited as grade A in `instruction_loads.py`)~~ | ~~transcripts older than the period are deleted; default 30 days~~ | ~~decides: evidence on transcripts must be kept elsewhere~~ |
| ~~A~~ | ~~Nosek et al., *The preregistration revolution*, PNAS 115(11), 2018~~ | ~~a pre-registered analysis must be reproducible from the data it was registered on~~ | ~~decides: keep the block's data before it is gone~~ |
| ~~B~~ | ~~Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 26 "Data Integrity"~~ | ~~retention is a property you build, not one you assume~~ | ~~shapes: mirror the estate's one existing keeper~~ |
| C | "the transcripts are there when you need them" (practitioner assumption) | **ARGUES THE OTHER WAY** | refuted by the row's own measurement (S2 n 67 of 333) |

~~Cited from prior knowledge at abstract depth; not re-fetched this session.~~

### Dated correction, 2026-12-22: the literature rows above re-graded on their FULL text (Hussain's standing rule, addendum 1833: *"can we make sure if you need access to literature you ask instead of reading abstracts"*)

The rows above were cited at abstract depth and are struck. A source now counts only where its full text was read (fetched in full, or extracted locally from the author's PDF; nothing committed). Each NOT USED row was sent to amos-assistant on 2026-12-22 (msg 533b4d19) for Hussain to supply, and no claim, option or recommendation rests on it.

| Grade | Source | Full text? Passage | Use |
|---|---|---|---|
| A (vendor primary documentation) | Claude Code settings reference, `cleanupPeriodDays`, https://code.claude.com/docs/en/settings-reference.md (read 2026-12-22, sha256 4f566b6ea6aa) | FULL TEXT. *"Set how many days Claude Code keeps session transcripts and other application data ... before deleting them"*; *"The sweep deletes transcripts without showing a message"*; **Default**: `30` | decides: evidence on transcripts must be kept elsewhere |
| B | Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 26, https://sre.google/sre-book/data-integrity/ | FIRST HALF verbatim (the fetch returned 39,948 of 83,303 characters; the rest is not relied on). "Backups Versus Archives": *"No one really wants to make backups; what people really want are restores."* "Challenges of Maintaining Data Integrity Deep and Wide": *"replication and redundancy are not recoverability."* | shapes: mirror the estate's one existing keeper |
| NOT USED | Nosek B.A., Ebersole C.R., DeHaven A.C. and Mellor D.T., *The preregistration revolution*, PNAS 115(11) 2018, https://doi.org/10.1073/pnas.1708274114 (PMC5856500) | not read (PNAS and Europe PMC 403, PMC reCAPTCHA) | none |

**What carries the decision the struck Nosek row carried** (keep the block's data before it is gone): the vendor row above (it is deleted, silently, after 30 days) and the ruled forward block it serves. The build is unchanged.


## 8. Reconciliation

- **Code:** reads transcripts only.
- **Vault and ledger:** RP-COORD-1 is ruled (addendum 1185), with baseline figures fixed.
- **Research:** retention must be built, and a pre-registered analysis needs its data.

They disagree. **Cause: unbuilt intent.** The ruling scores a block on data the code never kept.

## 9. Measured on our stores

Measured at landing by running `tools/coord_speed.py keep` on the live tree; the counts are in the addendum. The
row's own reading of 2026-12-10 stands as the before: baseline S2 n=67 (ruled 333), the oldest assistant transcript
starting 2026-11-06.

## 10. Contract

- **Goes quiet:** losing an event already kept when its transcript is deleted.
- **Must not move:** every figure in `tests/test_cl616_coord_speed.py` (14 collected, 14 passed, before and after);
  the extraction rule; `score_block`.
- **By:** the next `keep` run after each transcript deletion.

## 11. Plants

`tests/test_cl1341_coord_events_kept.py` (6 tests). On 2a05d9e7, 6 fail (the functions do not exist); after the
build, 6 pass. Store-write censuses (`test_f98_store_writes`, `test_cl544`, `test_cl731`, `test_f200_append_census`,
`test_cl1065_readback_census`, `test_cl123`): 81 collected, 81 passed.

**Simulation leg (planted run):** tests/test_cl1341_coord_events_kept.py

No figure, threshold or policy moves, so no Monte Carlo gate is owed (drill step 13).

## 12. Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable. Nothing is
  scored here.
- **A settled ruling it re-opens:** none. The figures and rules of RP-COORD-1 are untouched.
- **An existing module it duplicates:** it mirrors `instruction_loads`' keep and shares no rows with it. Their records
  differ: that one keeps hashes of instruction files, this one keeps message events.

## 13. Triangulation

**Agreement:** all three legs agree. The ruling needs the block's data, the research says retention is built, and the
store shows it already lost. They disagree on one point, whether the block can still be scored on what remains (the
row reads S2 p75 338 min on the remainder, above the bar). That is not settled here; it is raised.

### Dated note, 2026-12-22 (session A13): Nosek et al. 2018 read in FULL TEXT, supplied by Hussain (via amos-assistant), rule 1833

The NOT USED row above (PNAS and Europe PMC 403, PMC reCAPTCHA) is lifted only for what follows. Hussain supplied the PDF, `C:\Users\info\OneDrive\READING LIST FOR EDGE\ALERTING\nosek-et-al-2018-the-preregistration-revolution.pdf` (sha256 6ead1981c9ecb746, NOT committed). A read-only leg of this session read it locally in full: 7 of 7 pages, PNAS 115(11):2600-2606. Nothing was fetched.

| Grade | Source | Full text: what it says | Use |
|---|---|---|---|
| C | Nosek B.A., Ebersole C.R., DeHaven A.C. and Mellor D.T., *The preregistration revolution*, PNAS 115(11) 2018 | A peer-reviewed PERSPECTIVE with no measurement of its own. Its authors say there is "not yet sufficient experimental evidence establishing its superiority for reproducibility" (p2602). Three authors are employed by the Center for Open Science, which runs the OSF preregistration registry the paper promotes (pp2600, 2605). It does **NOT SUPPORT** the struck claim: it never says a pre-registered analysis must be reproducible from the data it was registered on, and says nothing about keeping raw data. What it says must be kept is the registration and its results: "preregistrations and the results of the analysis plans are permanently preserved and accessible for review" (p2603). On sealed data: "Sealing a dataset and preregistering the outcomes of the discovery process before unsealing converts postdictions... to predictions for the holdout dataset" (p2604). | None for the struck decision. It does not carry "keep the block's data before it is gone". |

**What moves:** nothing. The struck row's decision already rests on the vendor row (the data is deleted, silently, after 30 days) and on the ruled forward block, as the correction above says. The full text confirms the struck citation was wrong, not merely unread: Nosek is about committing to the analysis before the outcomes are seen, not about retaining the data. The build and Agreement are unchanged.
