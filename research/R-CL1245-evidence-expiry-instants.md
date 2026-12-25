# R-CL1245: evidence expiry is judged on instants, over every live belief (F292-EVIDENCE-EXPIRY-TEXT-TIME: CL-1245, CL-1699; CL-1698 logged, OPEN)

*Session A1, worktree wt-A1, built on f2a88e055 (synced from 29864d3fb before the build), 2026-12-25. Dispatched
from batch B-2026-12-24a. `fix_loop.py take` refused the row ("not a live row in the queue (state absent)":
logged by audit R12, not checker-opened), so the cluster board governs, as for CL-1360 and CL-1286.*

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/evidence_ledger.py` at f2a88e055, `expire`:
`if str(as_of) < str(current.expires_at): return None`, so expiry orders two instants as text.

1. **Our cached data.** Not a data claim. No stored evidence ledger exists, because the ledger is in memory and
   only the scenario harness builds one.
2. **The failing thing's own docstring.** *"Expire if the item's own `expires_at` has passed."* "Passed" is a
   statement about time, and nothing in the module defines text order as time order. The docstring does not
   explain the defect away, so the claim survives.
3. **Provenance and its scope.** `sharia_expiry_from_record` hands the ledger a DATE (`EligibilityRecord.expires_on`,
   whose ruled reading is `as_of >= expires_on`, `compliance/eligibility_registry.py:197`). The only caller,
   `pipeline.py`, hands it `market_event['ts']`, an ISO instant or an epoch number (`cost_registry.as_of_date`'s
   docstring names both). Neither producer promises one offset or one textual form.
4. **Who consumes it.** `RuntimePipeline.process_market_event` → `PipelineResult.evidence_state`,
   `evidence_expires_tick` and `evidence_revisit` → the K1 scenario oracles (`apex_harness._pipeline_eval`).
   No production pipeline passes an evidence ledger: live_bot, paper_bot and replay_runner were read.
5. **What actually happened.** Reproduced on HEAD (section 4). This step answered the claim.
6. **The ledger.** No addendum rules text ordering. The defect was named in the 2 December dossier (FP26) and
   logged by audit R12 as CL-1245.

**Answered at step 5.** The defect claim stands, with its file and quote above.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check "parse instant"`: no module. `--check "utc offset"`: `series/fx_day.py`
(FX day cutoff, not a parser). `--check timestamp`: 20 modules, none exporting a strict instant reader. A Grep of
`adaptive_apex/` for `def (_)?parse_*|to_utc*|*instant*` found two private lenient `_parse_iso`
(`reporting/plan_projection.py`, `runtime/command_executor.py`). Two more were read: `DataIntegrityGate._epoch`,
which reads an offsetless value as host-local time (section 4, CL-1698), and `cost_registry.as_of_date`, which
returns the local-offset date of an aware string. **No strict instant reader exists. Each of the four answers a
different question leniently, and none refuses a naive value.** The reader therefore lives in
`evidence_ledger.py` beside the one comparison it serves. Making it shared would change the semantics of four
other callers, which is CL-1698's work, not this build's.

## 3. Differential

- **G1 (taken):** the comparison is on text. The fix parses both sides to UTC instants, with a stated date-only
  rule and refusal of invalid values. Evidence: all five constructed cases (section 4) are explained by text
  order and nothing else.
- **G2 (rejected):** "the writers should emit one canonical form". If they did, text order would be safe by RFC
  3339 §5.1's own conditions. Evidence against: the two producers already differ (a date from the eligibility
  record, an instant or epoch from the event). No canonical form is enforced anywhere, and an epoch `ts` is not
  text at all.
- **G3 (found while routing, CL-1699):** the caller's pass walks `active_for`, so a belief not in ACTIVE is never
  expired. Evidence that separates it from G1: the time comparison is correct and the item is never handed to
  it (`research/data/R-CL1245/promoted_never_expires.txt`). That makes it a second mechanism in the same caller
  block, logged as CL-1699 and built here.
- **G4 (found, logged CL-1698, NOT built):** the integrity gate reads an offsetless `ts` as host-local time. It
  is the same mechanism as this cluster (time not normalised to UTC, no date-only rule), but a different locus
  with production exposure.

## 4. Gap (R3), and the measurement on our stores

**What is missing:** a rule for what instant an `expires_at` or `as_of` names, and a refusal of a value that
names none. The expiry pass also lacks a rule that every non-terminal belief is visited.
**What the system does today without them:** it orders text, and it visits only ACTIVE beliefs.

Measured on this tree (derived from constructed fixtures; no production input exists, section 1 step 4),
`research/data/R-CL1245/plants_on_head_f2a88e055.txt` and the reproduction script run on HEAD 29864d3fb:

| expires_at | as_of | HEAD | true (UTC instant arithmetic) |
|---|---|---|---|
| 2026-12-02T00:00:00+00:00 | 2026-12-02T01:00:00+02:00 (23:00Z 12-01) | expired | not expired (early retirement) |
| same | nonsense | expired | no instant: refuse |
| same | 2026-12-01T20:00:00-05:00 (01:00Z 12-02) | kept | expired (late retirement) |
| 2026-12-02T00:00:00Z | 2026-12-02T00:00:00+00:00 | kept | expired (one instant, two spellings) |
| 2026-12-02 | 2026-12-01T23:59:59+00:00 | kept | kept (right by accident of string order) |

Also RED on HEAD: an epoch `as_of` never expired anything, since `'1796...'` sorts before `'2026'`. An aware
`datetime` object was misjudged too, because `str()` puts a space where `T` sits. `_expiry_tick` reported the
LOCAL date of an offset expiry. CL-1699: a PROMOTED or WEAKENED belief a week past expiry stays PROMOTED or
WEAKENED.

**What the mechanism does that the check does not require (R3):** it refuses an unjudgeable expiry at
`record()`, when it is written, rather than at the first pass. It reads the `date`, aware `datetime` and epoch
forms as instants. It projects `evidence_expires_tick` to the UTC day. It leaves the history untouched on a
refusal. It visits every non-terminal belief, so the retirement cascade fires for promoted and weakened ones too.

## 5. Classification

None of the delegation interval's stops apply. There is no money, venue order, universe or compliance change,
no §51 or §46.3 amendment, no append-only rewrite and no external send. There is **no new number in a decision
path**. The date-only rule "00:00 UTC" is a reading of an existing ruled discipline (`expired_on`:
`as_of >= expires_on`), with UTC chosen a priori because the estate's epoch reads are UTC. It is stated in the
docstring and pinned by a twin. No ruling is opened. RULINGS: none.

## 6. Pre-mortem

*Assume this fix failed in a month: why?*
1. A feed emits naive `ts` and a scenario with an expiring belief now raises `EvidenceInstantInvalid` mid-run.
   This is intended: a naive time names no instant, and the gate's own reading of one is host-local (CL-1698).
   The raise is loud and names the field. Mitigation: the pipeline yields to the gate whenever the gate itself
   refuses the `ts`, and raises only where the gate would wrongly pass it.
2. The Sharia date-only expiry is meant as end-of-day, not start-of-day. Rejected on the record:
   `EligibilityRecord.expired_on` is `as_of >= expires_on`, so the record is expired ON its expiry date. The twin
   `test_twin_date_only_expiry_keeps_the_eligibility_discipline` pins that.
3. Some other writer stores a malformed `expires_at` and is now refused at `record()`. Measured: the only
   `record(..., expires_at=...)` caller in the tree is `tests/test_k1_anti_vacuity_probe.py` ("2026-07-01",
   valid), and the probe passes.
4. Walking `live_for` changes a K1 verdict. No K1 builder sets `expires_at`, so `expire` returns None for every
   visited item. `tests/test_scenario_results_m11.py`, `test_m11_negative_controls.py`, `test_decline_evidence.py`
   and `test_k1_anti_vacuity_probe.py` pass, 335 of 335 with this file.

## 7. Research, graded

| Grade | Source | Full text read | What it says that bears on this |
|---|---|---|---|
| SUMMARY-ONLY (would be A: IETF standards-track consensus) | RFC 3339, *Date and Time on the Internet: Timestamps* (2002), sections 5.1, 4.2, 4.3 | no: the fetch returned short exact quotes plus paraphrase, capped at 125 characters a quote | **Argues the other way:** section 5.1 says timestamps *"may be sorted as strings"*, but only with the same zone, the same form (all "Z" or all "+00:00") and the same fractional digits. Our producers meet none of those conditions. Section 4.3: "-00:00" *"differs semantically"* from "Z". It shaped the differential (G2) and decided nothing. |
| A | Python 3 `datetime` documentation, section "Aware and naive objects" (normative language documentation, docs.python.org 3.15.3) | yes for that section, verbatim (the first ~40k of the page's 131k characters came back verbatim; the rest was seen only as a summary and is not relied on) | *"An aware object represents a specific moment in time that is not open to interpretation."* *"A naive object does not contain enough information to unambiguously locate itself relative to other date/time objects."* This decided the refusal of naive values. |
| D (own measurement on this interpreter) | Python 3.14.3, `research/data/R-CL1245/interpreter_checks.py` / `.txt` | n/a | The doc's comparison and `timestamp()` passages came back as a summary only, so they were measured instead. Naive vs aware order comparison raises TypeError. `fromisoformat` accepts "Z" and reads a bare date as a NAIVE datetime. The gate's `_epoch` reads naive and date-only values as host-local: -3600 s on 2026-07-01, 0 s on 2026-12-02 (CL-1698). |
| NOT USED | RFC 9557 (which updates RFC 3339) | no | Not read. It extends suffix syntax and was not needed for ordering. |

No B or C source was used. Decided on A (the Python documentation's aware/naive section) and D. RFC 3339's full text is freely published; the quote cap belonged to the fetch, so its row stays SUMMARY-ONLY until it is re-read in full.

## 8. Reconciliation

- **Code** (what runs): text order, plus a visit of ACTIVE beliefs only.
- **Vault and ruling** (what was intended): the eligibility discipline keys expiry on `expires_on`, as a date,
  with `>=`. The ledger's docstring says SHARIA expiry is DERIVED from that record, never restated. *Why code and
  vault disagree:* **an unbuilt intent.** The ledger took the derived value as an opaque string and never
  carried the record's comparison rule with it. The build carries the rule: a date-only expiry reached at 00:00
  UTC of its day.
- **Research** (what is known): text order is valid only under one offset and one form (RFC 3339 §5.1). A naive
  value is not an instant (Python docs).
- **A contradiction carried (R4 (a)):** the integrity gate reads the same naive or date-only `ts` as host-local,
  and the ledger now refuses it. The two owners disagree, and that is the finding, logged as CL-1698, OPEN in
  this cluster.

## 9. Simulation leg

No figure, threshold or numeric policy moves, so no `mc_` gate is owed under step 13. The policy that moves is
which values count as instants and which beliefs the pass visits. Both are enumerated in the test file's plants
rather than sampled: four offset and spelling cases, epoch, `datetime`/`date` objects, seven refused forms,
three refused expiries, and the pipeline's three paths (kept, expired, malformed `ts`), plus PROMOTED and
WEAKENED either side of expiry. Every scenario the research covers is decided or stated as a limit: mixed
offsets, mixed forms, unknown offset (-00:00 parses as a zero offset; see the LIMIT in section 11).

**Simulation leg (planted run):** tests/test_cl1245_evidence_expiry_instants.py (an exhaustive case list, not
sampled; no figure moves, so no mc_ gate)

## 10. Plants, build, proof

`tests/test_cl1245_evidence_expiry_instants.py`, 28 collected.
- CL-1245: 19 RED plants and 5 GREEN twins on HEAD f2a88e055
  (`research/data/R-CL1245/plants_on_head_f2a88e055.txt`, 19 failed, 5 passed).
- CL-1699: 2 RED plants and 2 GREEN twins, run on the tree before the visit changed. The visit code was HEAD's;
  only the CL-1245 comparison differed (`research/data/R-CL1245/plants_cl1699_before_change.txt`, 2 failed,
  2 passed).
- Built: 28 passed. With the four evidence-consuming test files: 335 collected, 335 passed.
- Focused set: `research/data/R-CL1245/focused.txt`.
- Blind read (step 16): not owed, because the row is not in the queue and so not in its top quarter.

## 11. Break-test (step 14)

- Reused holdout: none, nothing was fitted.
- Hindsight labels: none.
- Small N per cell: none, nothing is estimated.
- Uncounted trials: one design. G2 (canonical writers) was rejected in section 3.
- Cost differences: none, no cost path.
- A settled ruling it re-opens: none. The eligibility discipline is carried, not changed.
- An existing module it duplicates: none fits (section 2). The four lenient readers answer other questions.
  Unifying them is CL-1698's work.

**LIMIT:** "-00:00" (RFC 3339 §4.3's "offset unknown") is accepted as a zero offset, because Python parses it
as UTC. No producer of ours emits it.

**Agreement:** all three legs AGREE that expiry is a statement about instants. The code's docstring says
"passed", the ruled eligibility discipline compares dates with `>=`, and the research says text order holds
only under one offset and one form, which our producers do not meet. They DISAGREE in two places. The code
carried the derived Sharia expiry as an opaque string without its rule (an unbuilt intent, now carried). The
integrity gate reads an offsetless `ts` as host-local while the ledger now refuses it (CL-1698, logged, OPEN in
this cluster). The pass's ACTIVE-only visit (CL-1699) was found by routing and is built.

### Break test F292-EVIDENCE-EXPIRY-TEXT-TIME#1
- attack the check's own claim :: `tests/test_cl1245_evidence_expiry_instants.py` (the row says an unparseable as_of "expires every item"; a fix that merely KEEPS it would pass a "does not expire" check, so the plant demands a refusal AND an untouched history, `test_plant_unparseable_as_of_is_refused_and_records_nothing`)
- include files I did not write :: `research/data/R-CL1245/focused.txt` (tests/test_k1_anti_vacuity_probe.py, test_scenario_results_m11.py, test_m11_negative_controls.py and test_decline_evidence.py, written by other sessions, pass)
- vary the world size :: `research/data/R-CL1245/breaktest_checks.txt` (10,710 cases: 3 expiry forms x 105 offsets from -12:00 to +14:00 x 17 placements x ISO and epoch as_of; built wrong 0, HEAD text rule wrong 5,284)
- try the obvious fix and show it is wrong :: `research/data/R-CL1245/breaktest_checks.txt` (parsing with the integrity gate's own reader places a July date-only or naive value -3600 s from 00:00 UTC on this host, so the obvious fix carries CL-1698 in)
- run it where I did not write the tests :: `research/data/R-CL1245/focused.txt` (89 files, 1733 collected, 1732 passed, the 1 red PEER-of-F108)
- reproduce on the unchanged code first :: `research/data/R-CL1245/plants_on_head_f2a88e055.txt` (19 plants failed and 5 twins passed on f2a88e055)
- walk it on the AST, not on a string :: `research/data/R-CL1245/breaktest_checks.txt` (an ast walk of adaptive_apex/, scripts/, tools/ and tests/: one evidence expiry caller, adaptive_apex/runtime/pipeline.py:1595; the other `.expire(` at pipeline.py:1564 and tests/test_k3_anti_vacuity_probe.py:333 are the approval ledger's; the only non-test `expires_at=` writer is the ledger itself)
