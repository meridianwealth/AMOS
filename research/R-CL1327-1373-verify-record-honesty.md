# R-CL1327-1373: the ask gate trusts a verify record's `verdict` field, and its source rule reads any `research` segment as a note (F149 / CL-1327, CL-1373, session A13, 2026-12-18)

Needs a ruling: **no**; class eng. These are two engineering rows on obligation V1 (R-CL616-6 D1, ruled under addendum
1630, item 2) and R1 (R-CL616-4 D2). The ruled rule stands unchanged: a verdict that rests on a research NOTE is LEAD.
This build corrects what the code counts as a note and makes the gate read the record it trusts. CL-1327's word-only
keep ("capital") was cleared by amos-assistant on 2026-12-18 (`kept_kind_clears.jsonl`, cells ea209d822586, under
R-CL1083-1 PROVISIONAL).

## 1. Route (R4)

**CL-1373, the claim with its file and quote.** `adaptive_apex/governance/verify_record.py` (at 68220be6):
`_NOTE_SOURCE = re.compile(r"(^|[\\/])research[\\/]|...")` and, in `apply_source_rule`,
`if cls == "note" and verdict != "LEAD": return "LEAD"`. A path with a `research` segment anywhere is read as a note:
a gate's own output under `research/<dir>/`, `data/research/*.jsonl` and `adaptive_apex/research/*.py` all match. So
an honest WRONG or STALE against them is recorded as LEAD, and V1 does not hold the ask.

**CL-1327, the claim with its file and quote.** `verify_record.owed` at 68220be6 holds only on
`held[key].get('verdict') in DEFECT`. It never compares `verdict` with the checker's own `said`, never checks that a
row's `run` is one of the record's `runs`, and never re-applies the source rule. `refetch_record.owed` has the same
unchecked `run`.

**Step that answered: 2 (the failing thing's own docstring).** `source_class`'s docstring says *"'note' for a
research/ note or a session memory file"*. The ruled intent is a NOTE. The regex reads any folder. Step 4 (the
consumer: `ask_readiness.judge`, which presents to Hussain) confirms that the error reaches a ruling. Step 5 (the
store, section 9) measures it.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check verify_record`, `--check refetch_record` and `--check source_rule` found only
these two modules and `tools/verify_claims.py` / `tools/refetch_check.py`, their writers. No second reader of the
records exists, so the fix belongs in the two `owed` functions and in `source_class`.

## 3. Differential

- **D1, the class is too wide (CL-1373).** Separates: a WRONG said against `research/cl1057/gate_run_subday_cost.json`
  is recorded LEAD. Measured: 7 honest WRONG or STALE verdicts on the committed records are recorded LEAD.
- **D2, the gate trusts a field that no run wrote (CL-1327).** Separates: an edited or hand-written record reads
  READY. Planted in tests; on the committed records, 0 re-fetch rows have a run fault, and every verify-record
  mismatch is the D1 class drift, none an edit (section 9).
- **D3 (rejected): the checker misreads gate outputs.** Not the cause. The checker's `said` on these 7 is WRONG or
  STALE, and the record's own `why` names a real mismatch. It is the code that rewrites them.

## 4. Gap (R3)

**What is missing:** (a) a note class that means "a research note", not "any path under a folder named research";
(b) a read-time check that the record the gate trusts is the record a checker run wrote.

**What the system does today in its absence:** an honest WRONG reaches Hussain's ruling presentation as LEAD. A record
whose `verdict` was edited, or written with no run, reads READY.

**What the mechanism does that the check does not require:** the build re-derives every verdict at read time from the
checker's own `said` and `file`, so a record built under a superseded class is read as the checker gave it. It keeps
the legacy class for notes begun before `HONEST_FROM` and shows what the strict reader would hold as a fact
(`verify_not_held`), so no verdict moves under a note already in flight. It holds re-fetch rows to the same run check.

## 5. Classification

No money, venue order, universe or compliance path is touched, and no §51 or §46.3 amendment is made. No append-only
file is rewritten, no external send is made, and no new number enters a decision path. `HONEST_FROM` is a date on a
governance reader: chosen a priori as the day after this build lands (2026-12-19), as `OBLIGATION_FROM` was. The
ruled rule of R-CL616-6 D1 (a note-sourced verdict is LEAD) is kept exactly, and pinned by
`test_twin_the_ruled_note_rule_stands_a_verdict_off_a_root_note_is_lead`.

## 6. Pre-mortem

"In a month this failed." Most likely: (1) a checker cites a note in a form the root test misses (an absolute path
outside a checkout, a `#anchor`, a `:line`) and a verdict off a note reads VERIFIED. The twin covers `./`, `:12`,
`#section`, absolute checkout paths and memory paths. (2) Strict reading of an older record flags class drift as
an "edit". Guarded: strict applies only to notes begun on or after `HONEST_FROM`, whose records are written under
the new class. (3) A note in flight on the day of landing is suddenly held. Guarded by the date choice; this is why
it moved from the draft's 2026-12-15 to 2026-12-19 once the landing date was known.

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| ~~A~~ | ~~Schneier and Kelsey, *Secure Audit Logs to Support Computer Forensics*, ACM TISSEC 2(2), 1999~~ | ~~a log a reader trusts must make an edit after the fact detectable by the reader, not assumed absent~~ | ~~decides: V1 checks the record it reads (run membership, `said` vs `verdict`)~~ |
| ~~A~~ | ~~Buneman, Khanna and Tan, *Why and Where: A Characterization of Data Provenance*, ICDT 2001~~ | ~~a derived value is judged by WHERE it came from, at the granularity of the source item~~ | ~~decides: classify the cited FILE (a note vs primary evidence), not the folder it sits in~~ |
| ~~B~~ | ~~Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 6~~ | ~~an alert path that silently drops a true signal is worse than a noisy one~~ | ~~shapes: the 7 honest WRONG/STALE are the true signals dropped~~ |
| C | "trust the tool's own output field" (common practice in CI pipelines) | **ARGUES THE OTHER WAY:** re-deriving at read time duplicates logic and can drift from the writer | taken as a constraint: one function (`apply_source_rule`) serves writer and reader, so the two cannot drift |

~~These were cited from prior knowledge at abstract depth and not re-fetched this session.~~ Decide on A, let B shape,
never lean on C.

### Dated correction, 2026-12-22: the literature rows above re-graded on their FULL text (Hussain's standing rule, addendum 1833: *"can we make sure if you need access to literature you ask instead of reading abstracts"*)

The rows above were cited at abstract depth and are struck. A source now counts only where its full text was read (fetched in full, or extracted locally from the author's PDF; nothing committed). Each NOT USED row was sent to amos-assistant on 2026-12-22 (msg 533b4d19) for Hussain to supply, and no claim, option or recommendation rests on it.

| Grade | Source | Full text? Passage | Use |
|---|---|---|---|
| A | Schneier B. and Kelsey J., *Secure Audit Logs to Support Computer Forensics*, ACM TISSEC 2(2) 1999; author's PDF https://www.schneier.com/wp-content/uploads/2016/02/paper-auditlogs.pdf (12 pp., sha256 f5ef6023f630) | FULL TEXT. Abstract: *"impossible to undetectably modify or destroy"*; Introduction: the protocols *"guarantee detection"* of deletion, not its prevention | decides: V1 checks the record it reads, so an edit is detected by the reader |
| A | Buneman P., Khanna S. and Tan W.-C., *Why and Where: A Characterization of Data Provenance*, ICDT 2001; author's PDF https://homepages.inf.ed.ac.uk/opb/papers/ICDT2001.pdf (15 pp., sha256 cdf5161cc9d4) | FULL TEXT. Introduction: *"where-provenance requires us to identify locations in the source data. Where-provenance is important for understanding the source of errors in data"* | decides: classify the cited FILE, the location, not the folder |
| B | Beyer et al. (eds.), *Site Reliability Engineering*, O'Reilly 2016 (Google, which sells cloud operations), ch. 6, https://sre.google/sre-book/monitoring-distributed-systems/ | FULL TEXT. "Bigtable SRE: A Tale of Over-Alerting": *"we often missed the problems that actually affected users"*; "Alerting": *"Effective alerting systems have good signal and very low noise."* | shapes: the 7 honest WRONG/STALE are true signals dropped. The struck row's "worse than a noisy one" is NOT in the text and is withdrawn |

The build is unchanged: both decisions stand on the full-text A rows.


## 8. Reconciliation

- **Code (what runs):** the folder-wide class, and a gate that reads only `verdict`.
- **Vault and ledger (what was ruled):** R-CL616-6 D1 (addendum 1630, item 2): *"a verdict resting on a research/
  note or a memory file is LEAD"*, and the verifier's record holds the ask.
- **Research:** classify by source item, and let the reader detect edits.

They disagree. **Cause: unbuilt intent.** The ruling says NOTE, but the regex was written for the folder. The gate
was ruled to rest on the checker's run, but it reads only the field.

## 9. Measured on our stores

**Measured on this tree** (wt-A13 at 68220be6), all committed `research/*.verify.json` and `research/*.refetch.json`,
read-only:

| reading | value |
|---|---|
| verify records / claims with a checker `said` | 73 / 2,796 |
| verdicts that move, legacy class → root-form class | 444 in 45 records: 437 LEAD→VERIFIED, 6 LEAD→WRONG, 1 LEAD→STALE |
| records `record_faults` reads with faults, if read strict | 44 of 73, every one the class drift above (LEAD where the checker said VERIFIED), none an edit or a missing run |
| re-fetch records / with a run fault | 68 / 0 |

The 7 WRONG/STALE are the defects the row names: it counted 5 at 2026-12-10; 7 now. They stay unheld on their notes,
which were begun before `HONEST_FROM`, and are shown as `verify_not_held` facts. The 44 strict-read faults are why
strict must not reach a record built under the legacy class.

## 10. Contract

- **Goes quiet:** an honest WRONG/STALE against primary evidence recorded LEAD, on notes begun from 2026-12-19; an
  edited or run-less verify or re-fetch row reading READY.
- **Must not move:** every ask_readiness verdict on a note begun before 2026-12-19, the LEAD rule for a root note and a
  memory file, and `tests/test_cl616_*` pins.
- **By:** the first note begun on or after 2026-12-19 that carries a verify record.

## 11. Plants

`tests/test_cl1373_verify_record_honesty.py` (10 tests). On HEAD 68220be6 (a `git archive` copy run in the
scratchpad), 7 fail: every plant, plus the twin that calls the new `strict` reader. The 3 twins on unchanged behaviour
pass. After the build, 10 of 10 pass.

**Simulation leg (planted run):** tests/test_cl1373_verify_record_honesty.py

No figure or threshold in a trading decision path moves, so no Monte Carlo gate is owed (drill step 13). The
planted run and the store replay of section 9 are the leg.

## 12. Break-test before adopting (drill step 14)

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no fitted
  figure). The replay is every committed record, not a sample.
- **A settled ruling it re-opens:** R-CL616-6 D1. It is kept, and the twin pins it. The rejected alternative,
  "never rewrite WRONG on a note", WOULD re-open it, so it is not built and is raised in the W6 report.
- **An existing module it duplicates:** none. It extends the two owners in place, and writer and reader share
  `apply_source_rule`.

## 13. Triangulation

**Agreement:** all three legs agree. The ruling names a NOTE, the research classifies by source item and has the
reader detect edits, and the store shows 7 true defects dropped by the folder class and 0 edits today. The legs
disagree on one point: the store shows no edit has happened, so CL-1327's half is prevention, not repair. It is
built anyway, because the gate is what presents to Hussain and the check costs no checker run.
