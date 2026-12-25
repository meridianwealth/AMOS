# R-CL1701 — a gate record's state names read as deciding inputs

Session A6, F197-ASK-FOUR-STEP-UNCHECKED, 2026-12-25. Row CL-1701 (K01), logged by A10 from F50 /
R-CL1239-1, handed into F197 by amos-assistant.

## Route

**The defect claim (CL-1701, vault `05-build/open-items.md`):** *"`_deciding_keys(obj)` returns True for
any dict key k with "decid" in str(k).lower(); `scope_findings` then reports 'the pre-registration
declares no deciding input and <record> carries deciding keys'."* File:
`adaptive_apex/governance/prereg_feasibility.py`, quote at b48a62ac9:
`return any(k != BLOCK and ("decid" in str(k).lower() or _deciding_keys(v)) for k, v in obj.items())`.

1. **Our own cached data.** The cited records are on disk. Measured
   (`research/data/R-CL1701/store_measure_2026-12-25.txt`): `artifacts/mc_cl1239_forward_exit.json` and
   `_run2.json` both read deciding-keys True at HEAD; `_run3.json` reads False. Run 1's trip is the 45
   `runs/0/sequential/S-n@k/UNDECIDED` keys, the same as run 2's.
   **A correction to the row:** the row says run 1 was NOT READY *"from the key
   `--plant-forced-decision`"*. "decision" holds no "decid" (d-e-c-i-s), so that key never tripped the
   reader; run 1 failed on `UNDECIDED`, like run 2. The defect claim stands; its first attribution does
   not. Pinned: `test_green_a_forced_decision_plant_never_read_as_deciding`.
2. **The failing thing's own docstring.** The module LIMITS say *"The legacy reading is by key names
   ("decid", n, n_decisions, decisions, n_dec)"*: it declares that the reading is by name. By clause (c)
   that explains the ABSENCE of a structural reading, never the VALUE: it places no bound on which
   names are misread. Not answered here.
3. **The provenance and its scope.** `scripts/mc_cl951_1_feasibility_scope.py` (gate 2a57102c) is where
   o4e was ruled (R-CL951-1, addendum 1542); its K4/P4 plant is *"a deciding key in the record (a NO
   DECISIONS cell or a `deciding` map), no declaration"* (`research/R-CL951-1-feasibility-obligation.md`
   line 220). The scope of the ruled rule is a `deciding` map. The substring was the gate's
   implementation, ported "unchanged in meaning". **Answered at step 3:** the ruled meaning is the
   `deciding` map; the substring reads wider than the meaning it implements.
4. **Who consumes.** `ask_readiness._feasibility`: F1 reads `empty_deciding` (whose `_legacy` uses the
   same substring on the PATH), F2 reads `scope_findings`. Both are consumers of the one misreading.

## Check what exists

`tools/capability_inventory.py --check deciding`: 50 modules; the library hits that read key names are
`governance/prereg_feasibility.py` only (`verify_record.py`, `health/aimed_plants.py`,
`health/f08_reopen.py` use the word in prose or their own field). No second key-name reader exists.
`tools/capability_inventory.py --check "key name"`: no library module. The fix goes in the one owner.

## Differential

- **G1, the reader matches a substring, not a word** (the row's reading). Evidence for: every one of
  the 18 records that move (Measurement) carries "decid" only inside another word or after a negation.
- **G2, gates use the wrong vocabulary** (the cure A10 applied: rename the key). Evidence against:
  `UNDECIDED` is `forward_edge_check`'s ruled state and `testing/forward_exit.py` names it; a check that
  forces the estate's own state vocabulary out of records is the check being wrong, not the gate.
- **G3, the o4e opt-out rule itself is wrong** (a record with deciding keys and no declaration should
  not be a finding). Evidence against: R-CL951-1 is ratified (addendum 1542) and its P4 plant, a real
  `deciding` map, is still a finding after the fix. Re-opening it is §51's route, not this build.

Separated by the census: G1 predicts every false trip is a non-word or negated match and every true
trip is the word `deciding`; that is what the 5,024-record census shows. Diagnosis G1.

## Gap

**What is missing:** one definition of which KEY NAMES a deciding input. Both readers carried a
substring test, so a state name (`UNDECIDED`, `UNDECIDABLE`), a key that says it does not decide
(`..._not_deciding`, `..._NOT_DECIDING`), provenance (`decided_by`) or an outcome (`decided_any`,
`decided_entries`) read as a deciding input.
**What the system does today in its absence:** F2 reads an honest ask NOT READY on a name, and the only
cure is renaming the key, which under G1 costs a new pre-registration, a gate edit committed alone and a
re-run (A10 paid two). F1's legacy reader would likewise read an `UNDECIDED: {n: 0}` count as an empty
deciding input (planted; no store record has that shape today).

## Classification

Engineering. No money, venue order, universe or compliance path; no §51 or §46.3 amendment (the ruled
o4e rule is kept, and its own P4 definition is what the code now reads); no append-only rewrite; no
external send; no NEW NUMBER in a decision path (a vocabulary of one word, `deciding`, taken from the
ruled plant). Not parked.

## Pre-mortem

Assume this failed in a month:
1. A gate names its deciding map by another word (`decides_on`, `decider`, `inputs_deciding`?) and
   declares nothing, so o4e's opt-out misses it. `inputs_deciding` still reads (word `deciding`); the
   other two do not. LIMIT stated in code; the census found no such key today. The opt-out was always
   name-based (R-CL951-1 line 261 says so).
2. A negation the list lacks (`never_deciding`, `nondeciding` as one word). `nondeciding` is one word,
   not `deciding`, so it does not read: the safe side. `never_deciding` would read as deciding: a false
   NOT READY, the old failure, visible and cheap.
3. The ruled gate `mc_cl951_1_feasibility_scope.py` keeps its own substring reader; a re-run of it on its
   own plants is unchanged (its plants use `deciding` maps), so it does not drift.

## Research

No external source decides a key-name vocabulary for our own records, and none was read for this row
(addendum 1833: full text or not used). The literature that bears on HOW a key is split into words is
identifier splitting; it is named below, unread, and asked for through amos-assistant. The split built
here is the conservative one (separators and case changes only, never inside a same-case run), so
`nondeciding` and `UNDECIDED` stay one word each.

**Graded leg: none read in full**

| Grade | # | Source | Used |
|---|---|---|---|
| A | L1 | Enslen, Hill, Pollock and Vijay-Shanker 2009, "Mining source code to automatically split identifiers for software analysis", MSR 2009 (peer-reviewed; on splitting same-case runs, which this build deliberately does not do) | NOT USED (not read in full; asked for) |

 **Decided on** our ruled record (R-CL951-1's P4 definition,
addendum 1542) and our own measurement (grade D on the estate's figure scale).
**The argument the other way:** a narrower reader weakens the opt-out, since a gate can avoid o4e by
naming its deciding map anything but `deciding`. Weighed: the substring did not close that hole either
(`decisions_by_input` never held "decid"), and the cost of the wide reading is measured (two re-runs on
one ask), while the narrow reading's cost is a LIMIT with no instance in 5,024 records.

## Reconciliation

The code (substring), the vault (CL-1701's row) and the ruling (P4: a `deciding` map) disagree on what a
deciding key is. **Why:** the gate's implementation was ported with its substring; the ruling's text was
narrower than its code. An unbuilt intent, not a stale document. The reconciled picture is the ruling's
meaning, read by words.

## Measurement

**Measured on this tree, 2026-12-25. Store: every JSON record under `artifacts/` and `research/` of the
live tree (5,024 read, 34 unreadable).**
- Census of keys holding "decid": 18 distinct (`research/data/R-CL1701/decid_key_census_2026-12-25.txt`,
  script `research/data/R-CL1701/census.py`). Three name an input: `deciding` (761 in 146 files),
  `deciding_input` (9), `store_and_deciding` (2). Fifteen do not.
- HEAD reader vs fixed reader over all 5,024 (`research/data/R-CL1701/store_measure_2026-12-25.txt`,
  script `diffmeasure.py`): deciding-keys reading moves True to False on 18 records, False to True on
  none; 12 stay True. The F1 legacy reading moves on **0** records; R-CL803-2's 18 empty `R2` cells under
  `deciding` are still found (`test_green_the_legacy_f1_reader_still_catches_r_cl803_2`).
- Of the 18 moved, the F2-reachable ones (pre-registration on or after 2026-12-03) are A10's R-CL1239-1
  records (`mc_cl1239_forward_exit.json`, `_run2.json`, `research/cl1239/*.json`) and
  `mc_f50_forward_judge.json`; which other ask notes were read NOT READY on one of them was not
  re-run here (unmeasured).

**Simulation leg (planted run):** tests/test_cl1701_deciding_key_names.py — no figure, threshold or policy moves, so no `mc_` gate (drill step 13); the plants ran on HEAD b48a62ac9 and 5 RED plants failed on the defect itself, the GREEN twins' finding legs passed (`research/data/R-CL1701/plants_on_head_b48a62ac9.txt`); after the build 10/10.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable; no outcome is
  scored and no trial chosen. The vocabulary was fixed from the ruling's P4 text before the census ran;
  the census then checked it (it did not pick it).
- Cost differences: none.
- A settled ruling it re-opens: R-CL951-1 o4e. Kept: a `deciding` map with no declaration is still a
  finding (`test_green_a_deciding_map_with_no_declaration_is_still_a_finding`, through `ask_readiness`).
- An existing module it duplicates: none (Check what exists).
- Planted at the edge: `decidingInputs`, `DECIDING`, `nonDeciding`, `NOT_DECIDING`, `--plant-undecided-is-absent`.

## What the mechanism does that the check does not require

The row asks that `UNDECIDED` and a forced-decision plant not read as deciding. This also (i) fixes the
same misreading in the F1 legacy reader, which the row did not name; (ii) reads negations
(`not_deciding`, `NOT_DECIDING`, `nonDeciding`) as not deciding, the case R-CL803-2's own record carries;
(iii) gives the estate one public `names_deciding(key)` with the census-checked vocabulary pinned, so a
second reader has a definition to call rather than a substring to copy.

**Agreement:** the code, the ruling (P4) and the store census agree that the rule is about a `deciding`
map; they DISAGREE with the row only on run 1's cause (`UNDECIDED`, not `--plant-forced-decision`).

### Break test F197-ASK-FOUR-STEP-UNCHECKED#1
- attack the check's own claim :: `tests/test_cl1701_deciding_key_names.py::test_the_vocabulary_over_every_decid_key_on_the_stores` reads all 18 census keys and admits exactly the three that name an input; the negation plants `nonDeciding`, `NOT_DECIDING` and `..._not_deciding` read not deciding
- include files I did not write :: the 15 test files reading `ask_readiness` or `prereg_feasibility` (A11's `tests/test_cl951_prereg_feasibility.py` among them) run with mine: 185 collected, 185 passed (`research/data/R-CL1701/consumers_after.txt`)
- vary the world size :: every JSON record on the live stores, 5,024, HEAD reader against fixed (`research/data/R-CL1701/store_measure_2026-12-25.txt`): 18 moved True to False, 0 False to True, F1 0 moved
- try the obvious fix and show it is wrong :: `research/data/R-CL1701/obvious_fixes.txt`: a stop-list of UNDECIDED still admits 17 of 18 keys, and a word-prefix rule (any word starting "decid") admits 14, among them `decided_by`, `decided_any` and every `NOT_DECIDING`; only the whole word, un-negated, admits the three
- run it where I did not write the tests :: NOT PERFORMED (run only in wt-A6; the close's linked tree runs it at check T)
- reproduce on the unchanged code first :: `research/data/R-CL1701/plants_on_head_b48a62ac9.txt` (5 RED plants failed on b48a62ac9 on the defect itself)
- walk it on the AST, not on a string :: `adaptive_apex/governance/prereg_feasibility.py:255` walks the PARSED record (json.loads dicts and lists), never the raw text; only a key's own name is read as words, which is the unit the rule is about
