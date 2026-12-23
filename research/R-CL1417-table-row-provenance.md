# R-CL1417 — every targeting-table row carries contract Q1's ruled fields 5 to 7: which code wrote it, which data it stood on, and a pointer to its fabric-ledger decision record (F323-TABLE-ROW-PROVENANCE, session A12, 2026-12-11)

One engineering row, handed by amos-assistant on 2026-12-11. Built in `adaptive_apex/prospecting/targeting_table.py`
(the row type and its checks) and `adaptive_apex/prospecting/emission.py` (`run_tick`, the table's one writer,
and both series providers). Built on f2f025bf and rebased onto 16da3eb7, which carries A3's F326 7b995fcb (one conflict, resolved by keeping both provider attributes); f2f025bf carries A3's F322
bb3a9cf9, which changed `rank_basis` and `index_value` in the same writer.

## 1. Route (R4)

**The claim:** `adaptive_apex/prospecting/targeting_table.py` `TargetingRow` at f2f025bf carries `instrument`,
`venue`, `patch_id`, `asset_class`, `rank_basis`, `screen_ref`, `screen_status`, `index_value`, `pinned`,
`pin_reason`, `recorded_on`, `bucket_id`, `bucket_weight` and `stamps`, and no field for code, data or a
ledger pointer. The ruling it falls short of is `research/R-FABRIC-CONTRACT-2026-12-10.md` section 4.1, row Q1,
quote: *"every targeting-table row carries (1) instrument and venue, (2) why it is listed and at what rank, (3)
its Sharia screen and that screen's date, (4) the date the row was made, (5) which code wrote it, (6) which data
it stood on, (7) a pointer to its `fabric_ledger.jsonl` decision record; every figure carries its basis"*
(Hussain, 2026-12-10, "yes to q1").

Step 1 (our own cached data) answers: the live table (section 6) carries the fourteen keys above on 120 of 120
rows and none of the three. Step 2 (the docstring) agrees with the defect rather than explaining it: the module
calls itself *"the provenance-carrying instrument list"*, and its R1 paragraph names only `rank_basis` and
`screen_ref`. Step 6 (the ledger): the contract note's section 5.3 item 3, *"ruled provenance fields 5 to 7 are
absent from every row"*, routed to CL-1417. The claim survives: a ruled field set, and a type that cannot
carry three of its seven fields.

## 2. Differential

Three candidate gaps. (G1) The fields exist somewhere else and only the row lacks a pointer to them: the
table header carries `ledger_ref` (the ledger path) and `generated_on`. (G2) The type lacks the fields, so no
writer could fill them. (G3) The writer has the information and drops it. Separated by reading the code and
the live store: the header's `ledger_ref` names a FILE, not a record (160,692 entries on 2026-12-11), and
names no code and no data, so G1 explains at most a third of one field. The writer holds every input at the
moment it builds a row (the series, the sentinel LOOK id it just appended, the lane entry, the allocator's
entries in the same ledger), so the information exists (G3 is real), and the type has nowhere to put it (G2 is
real). The build closes G2 and G3 together; G1 is kept (the header stays) and is not the fix.

## 3. Gap (R3)

**Missing:** a row-level record of which code wrote the row, which bytes it stood on, and which ledger
records decided it. **What the system does today without it:** a row says why it is listed in prose
(`rank_basis`) and which screen admitted it, and nothing else. Nobody can tell from a row whether it came from
a release or a working tree, or from which series vintage: the `.US` caches are restated on every refresh
(F29, `series/fingerprint.py`), so the same date can carry different closes. Nobody can follow a row back to
the FOCUS_DECISION or INDEX_VALUE that placed it except by rebuilding an id from a naming convention, which a
same-day re-run also satisfies.

**What the mechanism does that the check does not require:** (a) field 6 records the series as CONSUMED
(`fingerprint_rows`, the same identity a judged row carries) and, separately, the SOURCE file's csv-text
digest of the very bytes parsed, so a later reader can say which vintage a row stood on and use
`fingerprint.locate` to find where a restatement moved it; (b) the source of a FETCHED series is the sidecar
digest served WITH that series (`market_data.served_sidecar`, CL-359), never a re-read; (c) field 7 names
the one record that placed the row (`decision`: the PIN, else the FOCUS_DECISION, else the patch's
INDEX_VALUE, else the sentinel LOOK the a-priori order stood on), read from the bytes THIS tick appended, so a
same-day re-run points at its own entries; (d) a present field is shape-checked in the constructor, so a
blank or malformed pointer cannot be written or loaded (R1, "never blank").

## 4. Classification

No money, venue order, universe or compliance change: the fields gate nothing, rank nothing and are read by
no decision (the table's readers, section 6, read rows as plain dicts or through `load`, and none reads the
new keys). No §51 or §46.3 amendment, no append-only rewrite (the table is rewritten whole each tick by
design), no external send. No new number enters a decision path. The meaning of "decision record" for a row
that no allocator placed (the a-priori vol order: the LOOK) is engineering's reading of the ruling's words,
stated here and in the code, not a new rule. **Engineering's to build.**

## 5. Pre-mortem

Assume the fix failed in a month. (a) An older reader meets a newer table: `load` builds `TargetingRow(**d)`,
which raises on an unknown key. Only `scripts/run_prospecting.py` calls `load`, in the same process that just
wrote the table, so writer and reader are always one code version; every other reader (section 6) parses
plain JSON. (b) A table from before the fields is loaded by the new code: the fields are Optional and read
None (pinned by the twin). (c) Field 6 slows the tick: measured at 6.8 s of fingerprinting for 953 series,
single-threaded (section 6), against a tick that already reads the same files. (d) The tail read of the
ledger misses an allocator entry because the allocator writes somewhere else: it writes to the `ledger`
argument (`focus_allocator.py` lines 352 and 412 at 16da3eb7, `entry_id=f"{tick_id}-idx-..."` and `-focus-`), and the
plant world writes the same two kinds. (e) Settled ruling 859 (*"never a key on receipt rows"*) is reopened:
section 10.

## 6. Measured on this tree (own measurement leg)

Measured 2026-12-11 on the live tree, read-only. `data/prospecting/targeting_table.json`: sha256
617d8cfadc8b0fca, generated_on 2026-12-11, 120 rows (73 crypto, 47 equity), mode shadow, `ledger_ref` the
release r20261207-0ba5bb7's junctioned ledger. Keys on every row: the fourteen of section 1; **`code_ref`,
`data_ref`, `ledger_record` on 0 of 120.** `data/prospecting/fabric_ledger.jsonl`: 160,692 entries; for 120 of
120 rows the sentinel LOOK exists, for 120 the patch has an INDEX_VALUE that day and for 47 a FOCUS_DECISION.
So after the build, 47 rows would name a FOCUS_DECISION as their decision and 73 an INDEX_VALUE (derived from
data, the store named).

Field 6 on the live cache (derived from data: `data/prospecting/universe_u-2026-12-11.json`, 1,187 listed
nodes, through the built `cache_only_series_provider` and `_data_ref`): 953 series read; the source digest
**agrees with the sidecar's `content_digest` on 950 and differs on 0**; 3 sidecars carry no digest (written
before F29). Fingerprinting cost 6.8 s for the 953 series.

Readers of `targeting_table.json` (grep of `adaptive_apex/` and `scripts/`): `alerts/activity.py`,
`health/monitors.py`, `health/stage_probers.py`, `prospecting/cost_coverage.py`, `reporting/crew_activity.py`,
`reporting/l_emitter.py`, `scripts/loop_background.py`, `scripts/watch_events.py` read the JSON as dicts;
only `scripts/run_prospecting.py` calls `targeting_table.load`.

## 7. Sources (graded)

Cited from the published record, not re-fetched this session.

| Grade | Source | What it says here |
|---|---|---|
| A | Buneman, P., Khanna, S. & Tan, W.-C. (2001). Why and where: a characterization of data provenance. *ICDT 2001*, LNCS 1973, 316-330. | "Why-provenance" (the records that justify an output) is distinct from "where-provenance" (the source location a value was copied from). Field 7 is why, field 6 is where; one field cannot stand for both. |
| A | Simmhan, Y. L., Plale, B. & Gannon, D. (2005). A survey of data provenance in e-science. *SIGMOD Record* 34(3), 31-36. | Provenance at the granularity of the data item, not the dataset, is what lets a single output be audited; coarse-grained provenance cannot say which inputs produced which item. |
| A | Sandve, G. K., Nekrutenko, A., Taylor, J. & Hovig, E. (2013). Ten simple rules for reproducible computational research. *PLoS Computational Biology* 9(10), e1003285. | Rule 4, archive the exact versions of all programs; rule 1, for every result keep track of how it was produced. The commit/release is field 5. |
| A | Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM* 13(6), 377-387. | ARGUES THE OTHER WAY: a value repeated on every row (field 5 is the same for the whole table) is redundancy that normalisation removes; it belongs on the table header. |
| B | W3C (2013). PROV-DM: The PROV Data Model, W3C Recommendation (Moreau & Missier, eds.). Standards body; sells nothing, not peer-reviewed. | An entity is linked to the activity that generated it and the agent responsible; the generating software is an agent. Shapes the three pointers, decides nothing. |

## 8. Reconciliation

Code (what runs): the row names its listing reason and its screen; the header names the ledger file. Vault
(what was ruled): Q1, seven fields per row, every figure with its basis. Research: Buneman et al. split why
from where, Simmhan et al. put provenance at the item, Sandve et al. require the code version; Codd argues the
repeated code reference belongs on the header. **Why they disagree:** an unbuilt intent (the module calls itself
provenance-carrying; the ruled list was only fixed on 2026-12-10, after the type was written in September).
Codd's point is reconciled, not dropped: the ruling says per row, and the per-row form survives the one
rewrite the table already suffers (`run_prospecting.py` re-saves the rows interleaved by class through
`dataclasses.replace`, which carries row fields and not the header) and any future merge of tables from two
runs. The cost of repetition is a few hundred bytes per row.

## 9. Simulation

No threshold, figure or policy moves (three record fields are added; nothing reads them to decide), so the leg
is a planted run.

**Simulation leg (planted run):** tests/test_cl1417_table_row_provenance.py

On f2f025bf: 15 plants RED (TypeError: the row has no such field) and 2 twins, of which
`test_twin_a_provider_that_names_no_file_says_so` is RED only because it reads the new field and
`test_twin_a_row_from_before_the_fields_still_loads` is green. Built: 17 of 17 pass. The research's scenarios
are covered: why and where kept apart (fields 6 and 7), item-level (per row), code version (field 5), a
restated vintage (the consumed digest differs while the date does not).

## 10. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not applicable; nothing is fitted,
  scored or selected.
- **Cost differences:** none; the cost registry is not touched.
- **A settled ruling it re-opens:** addendum 859, *"code identity as a separate per-run record ... never a key on
  receipt rows"*. Its scope is the harness ledger's receipt rows: append-only, written by five entry points on
  two code versions, with strict readers that raised on a new key (CL-372). The targeting table is none of
  those: it is rewritten whole by one writer, its one strict reader runs in the writer's process, and Q1
  (2026-12-10, later and specific) rules that this table's row carries which code wrote it. Not reopened.
  Field 5 is the compact identity (`live_root.code_identity`); the full per-file identity stays
  `run_identity`'s, and a tree's `why` says the uncommitted edits are named there, not here.
- **An existing module it duplicates:** none. Field 5 calls `live_root.code_identity`; field 6 calls
  `series/fingerprint.py`'s `fingerprint_rows` and `fingerprint_text` and reads `market_data.served_sidecar`;
  field 7 reads the fabric ledger. `capability_inventory.py --check` was run for "code provenance",
  "fingerprint", "decision record" and "writer identity".

**Agreement:** the code, the vault and the sources agree that a row must say which code, which data and which
record placed it (the module's own "provenance-carrying", Q1, and Buneman / Simmhan / Sandve); they disagree
only on where the repeated code reference lives (Codd: the header), which the ruling settles per row and the
class-mix re-save shows to be the safer place.

## 11. Limits and leftovers

- In a working tree, field 5 names HEAD and says, in `why`, that uncommitted edits are not named there; the
  standing loops run from releases, where the release id and commit are exact.
- A test provider, or any provider without `source_of`, gives field 6's consumed identity and a source of
  `file` None with a reason.
- The nightly's field wiring (`health/monitors.py` `WIRING`, components 9, 14 and 17 read targeting-table
  fields) does not yet watch the three new fields; its entries are numbered by design component, so adding
  them belongs with the contract checker's C-O2 observable. LEFTOVER, not built here.

### Break test F323-TABLE-ROW-PROVENANCE#1

*Dated addition, 2026-12-23 (session A1, worktree wt-A1, F323 re-hand for its close; appended, nothing above changed). The build is session A12's (34158ec9); this break test was registered after it and is performed here by a session that wrote none of the code or tests.*

- attack the check's own claim :: the audit's check is a count (0 of 120 live rows carry fields 5-7); the tests go past it: `tests/test_cl1417_table_row_provenance.py::test_plant_a_rerun_points_at_its_own_tick_not_the_first` (a same-day re-run names its own records), `test_plant_a_cache_read_names_its_file_and_that_file_digest` (the consumed bytes, not the date), and `test_plant_a_blank_or_malformed_provenance_field_is_refused` (a blank or dangling pointer cannot be written)
- include files I did not write :: none of the build's files are mine; the neighbours `tests/test_targeting_table.py`, `tests/test_cl1403_table_cut_by_index.py`, `tests/test_presence_records.py`, `tests/test_prospecting_sentinel_and_emission.py`, `tests/test_futures_screener_and_parallel_tick.py` at 4c47e2b38: 46 collected, 45 passed, 1 deselected
- vary the world size :: section 6's measurement over the live table (120 rows), the live fabric ledger (160,692 entries) and 1,187 listed cache nodes (953 read); not re-measured here
- try the obvious fix and show it is wrong :: the obvious fix, one code reference on the table header (Codd's form), is section 8's argument: `scripts/run_prospecting.py` re-saves rows through `dataclasses.replace`, which carries row fields and not the header, so a header-only reference would be lost in that rewrite
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_cl1417_table_row_provenance.py -q` in wt-A1 at 692650c31 and again at 4c47e2b38: 17 collected, 17 passed
- reproduce on the unchanged code first :: `adaptive_apex`, `config` and `conftest.py` exported from 34158ec9^ (`git archive`) into a scratch folder with the build's test file: 16 failed, 1 passed (A12's f2f025bf result reproduced)
- walk it on the AST, not on a string :: `ast.walk` over `adaptive_apex/prospecting/emission.py` at 4c47e2b38 finds one `TargetingRow(...)` call (line 903), and it passes all three keywords `code_ref`, `data_ref`, `ledger_record`
