# R-F27 — the fault log's intake door (CL-117)

*2026-10-07, the F27 session. Folded as `L25 CR-FAULT-INTAKE`. The build is
`adaptive_apex/governance/fault_intake.py` + `tools/log_fault.py`; the gate is
`scripts/mc_fault_intake.py`; the tests are `tests/test_fault_intake.py`.*

## 1. The gap, as measured — station 1 restated the row's own figures again

CL-117 says the fault log has no intake door, and names three missing steps:
a conformance check at write time, an id nobody picks by hand, and help with
the cluster. Re-measured on 2026-10-07:

* **"NINE near-duplicate appliers"** — ten in `tools/fold_pending/` by the
  day of the fold (`L19_apply_fold.py` landed at 11:23). The undercount runs
  the other way too: of the 30 ids issued CL-100..CL-129, **every one** first
  entered the vault inside a FOLD commit, from a script that was not kept
  (vault `git log -S` per row). The routes are more numerous than the row
  says, and most are invisible.
* **The id is the live defect, not the format.** The wave-1 sessions agreed
  id BLOCKS (addendum 614). CL-128 and CL-129 were published from a block, the
  scheme was abolished, and **CL-124..CL-127 were issued to no row**. Because a
  published id is never reassigned (RFC 8141 §5), the contiguity check in
  `tests/test_one_register.py` went red and **could not pass again by any
  renumbering**. Three sessions hit it on the day of the fold.
* **The class step failed twice in two days**: CL-114 and CL-117 itself each
  took `test_health_benchmark` red, because no `FAULT_CLASS` entry was made.
  The row's own fault reproduced itself at the moment of being logged.
* **Free-text cells feed exact readers.** Owner has 18+ spellings over about
  four owners. More seriously, `Needs a ruling` is read by the rulings sitting
  (`adaptive_apex/alerts/rulings.py:127`) as `"YES" in needs.upper()`, a
  substring. **CL-43**, *"no for the record; **YES** later, if budget is
  allocated by route"*, is in Hussain's 40-item queue now. **CL-128**, *"only
  if the repair moves a verdict"*, is a conditional ruling the sitting cannot
  see. Logged through the new door as **CL-132**.
* **The clustering aid's 84% was hindsight.** It scored each row with the
  row's OWN modules already inside its cluster's surface. Scored the way a new
  row arrives (in no cluster yet, leave-one-out) over the 81 readable mapped
  rows: **top-1 49 (60%), top-3 64 (79%)**; with the leak, 62 of 81 (77%)
  here. Holdout (the 7 rows mapped after `f1d01de`): top-1 4, top-3 5 — too
  few to decide anything on.

Derived from data: `build_index()`, `benchmark.FAULT_CLASS`,
`fold_clusters.CLUSTERS`, the vault's git history, and `rulings.queue()`, all
read on 2026-10-07.

## 2. Sources, graded

| Grade | Source | What it says, quoted where read from source | Used for |
|---|---|---|---|
| A | Anvik, Hiew & Murphy, *Who should fix this bug?*, ICSE 2006, 361–370 | a classifier that *"suggests a small number of suitable developers"*; precision 57% (Eclipse) and 64% (Firefox), *"less positive"* on gcc. Quoted from the published abstract (FLOSShub record) | a triage aid is a SHORT LIST at roughly 60% precision, which is exactly what our measured 60% top-1 says |
| A | Jonsson, Borg, Broman, Sandahl, Eldh & Runeson, *Automated bug assignment: ensemble-based machine learning in large scale industrial contexts*, Empirical Software Engineering 2016 | stacked generalisation over 50,000+ reports in five projects at two companies, accuracy *"from 50% to 89% when large training sets are used"*. Read from the Lund University publication record; the full text was not read | **THE OTHER WAY**: with enough data, automation might DECIDE. Our 81 rows across 35 clusters are nowhere near "large" training sets, and the clusters are new every day |
| A | Parasuraman & Manzey, *Complacency and Bias in Human Use of Automation*, Human Factors 52(3) 2010, 381–410 | *"Automation bias occurs in both naive and expert participants, cannot be prevented by training or instructions, and can affect decision making in individuals as well as in teams."* (abstract, TU Berlin repository) | why the door shows THREE candidates and their measured hit rate, and REQUIRES the invoker to name one: an instruction to "check the suggestion" would not stop a top-1 being rubber-stamped |
| A | Breck, Polyzotis, Roy, Whang & Zinkevich, *Data Validation for Machine Learning*, SysML 2019; replicated in kind by Schelter et al., *Automating large-scale data quality verification*, VLDB 2018 (Deequ) | validation against a schema at INGESTION, deployed *"as an integral part of TFX"* across hundreds of pipelines. CITED, abstract read; the replication is CITED AND NOT QUOTED and shapes nothing | check a row against what its consumers read BEFORE it lands, rather than after a 25-minute suite |
| B | CVE Program, *CNA Operational Rules* v4.0, effective 2024-08-08 (a standards body's rule; it sells nothing, and it is a governance rule, not a measurement) | §4.5.3.5 *"CNAs MUST reject unused or unpublished CVE IDs."* §4.5.3.8 *"CNAs MUST reject published CVE IDs and CVE Records that become redundant after the change."* (extracted from the PDF) | the withdrawn-id design: an id issued to nobody is declared and kept, never reissued |
| B | PostgreSQL documentation, *Sequence Manipulation Functions* (the vendor's own documentation, free software) | *"PostgreSQL sequence objects cannot be used to obtain 'gapless' sequences."* A gapless sequence needs every issuer serialised | a GAP is normal for any concurrent issuer; what a check must catch is an UNDECLARED gap |
| B | Thomson & Schinazi, RFC 9413 (IAB, 2023), quoting Postel, RFC 760 (1980) | Postel: *"an implementation should be conservative in its sending behavior, and liberal in its receiving behavior."* 9413 §4.1: tolerance *"enters a pathological feedback cycle"* | **THE OTHER WAY** (Postel): readers should tolerate odd rows. 9413 answers it for readers. The door is the SENDER, and both texts agree a sender must be strict |

## 3. Reconciling code, vault and research — not ranking them

* **Code vs vault, HC-39d.** The ruling says *"The register is governance and
  no tool edits it"*, and every applier in `fold_pending/` is a tool that
  edits it. That is a contradiction (R4 clause a), and the code's own reading
  resolves it: `health/register_rows.py` states the posture as *"This renders
  rows; a person reviews and commits them"*, addressed to EMITTERS (the
  checker, the gate runs) that decide unattended what a row says.
  **SELF-RESOLVED reading, for Hussain's confirm:** HC-39d governs emitters.
  A person-invoked door that writes only cells its invoker authored keeps it.
  Pinned by `test_nothing_unattended_can_call_the_door`: nothing under
  `adaptive_apex/`, and no loop or runner in `scripts/`, imports the door.
* **Vault vs research, on the gap.** Addendum 614 called the block scheme
  wrong and proposed weakening the check to "parsed equals carried". CVE and
  PostgreSQL agree a gap is normal and must be DECLARED. So the check is
  repaired to: no SILENT gap, plus no withdrawn id ever issued. That is
  stronger than 614's proposal and equal to contiguity except for declared
  withdrawals.
* **Research vs measurement, on the aid.** Anvik's 57–64% and our 60% agree.
  Jonsson's 89% needed large stable label sets; ours has 35 clusters and adds
  some daily. Parasuraman says a single suggestion anchors. So: three
  candidates, the hit rate printed beside them, the choice the invoker's.

## 4. Break test — what was tried, counted, and refused

* **Six scoring variants are now counted** for the proposer: four by the
  logging session, plus IDF weighting and TF-IDF text cosine here, both
  PRE-REGISTERED with an adoption bar of +2 SE (about 9 rows of 81). IDF
  gained 1 row at top-1 and 2 at top-3: noise. Text cosine LOST, at 36 (44%)
  and 50 (62%). The union of module and text lists reached 73 (90%), but it
  shows up to six candidates and was a seventh, post-hoc trial: **not
  adopted**. Raw overlap stands.
* **Hindsight labels:** found and corrected above (84% → 60%).
* **Small N per cell:** the 7-row holdout is reported and decides nothing.
* **A settled ruling re-opened?** HC-39d, reconciled above. And the cluster's
  own note refuses two earlier proposals; neither is rebuilt. The checker
  still never appends (a), and no hunt list is computed (b).
* **Duplicated module?** `fold_clusters.row_modules` and `NOT_CONTENTION` are
  REUSED by the proposer, not re-implemented. `id_registry._cells` is the
  round-trip parser. `locked_append._lock` is the lock primitive.
* **Cost differences:** none; the door is governance tooling off the money
  path.
* **The defect my own first build had:** the vault file is CRLF (879 of 880
  lines), and git stores it LF under `autocrlf`. The first door refused to
  find the header at all. The fix takes each inserted row's ending from the
  row before it, and `test_the_door_writes_all_three_places_in_one_act` pins
  the CRLF count.

## 5. Simulation leg — `scripts/mc_fault_intake.py`

On copies of the real three files, seeds 20261007 and 7. Two runs gave
identical simulation, plant and replay legs.

* **Race, 8 real processes at once.** The door: 8 of 8 rows, 0 duplicate ids,
  0 gaps, every pre-existing line byte-identical, on both seeds. The OLD route
  (the id read at session start, an mtime guard on its own read only): **6 and
  7 duplicate ids, and on seed 20261007 one row LOST with every process
  exiting 0**. The old route's mtime guard did not see a concurrent write — a
  silent lost update, worse than the duplicate CL-117 describes.
* **Issuance, simulated** (parameters CHOSEN A PRIORI from what this estate
  measured: 10 sessions a day per ListAgents, about 10 faults a day per
  CL-100..129 over three days, sessions of 1–6 h, blocks of 5): id-at-start
  gives **3.6 collisions a day**; blocks give **0 collisions but about 40
  withdrawn ids a day**; the door gives 0 and 0.
* **Plants:** all 14 RED (the 12 validation rules, a writer that skips the
  door, a failed vault write), and all 14 healthy twins GREEN.
* **Replay** of the 26 real rows logged since CL-100: 2 would be refused
  (CL-100 `EVIDENCE_UNDATED`, CL-128 `RULING_CELL`). **The replay
  UNDER-counts.** It reads `FAULT_CLASS` as it is today, so the class gaps
  that took CL-114 and CL-117 red are invisible to it, having been patched
  since.

**Agreement:** all three legs agree on the id. Every concurrent issuer must
either serialise or declare its gaps (PostgreSQL, CVE §4.5.3.5). The measured
estate did neither (CL-124..127). The race shows the old route both colliding
and silently losing a row, while the door does none of these. They agree on
the cluster aid as a short list at about 60% (Anvik 57–64%, our 60%
leave-one-out). Jonsson's contrary 89% is reconciled by training-set size,
not dismissed. They agree that validation belongs before the write (Breck et
al. at ingestion; RFC 9413 and Postel both strict for a sender). **Where they
do not reach:** the replay cannot see defects patched after the fact. Nothing
here measures whether the door is USED: a session can still hand-roll a row,
and only the mtime guard notices one that races the door.

## 6. What is not done

* **Fold appliers stay hand-rolled.** `L..._apply_fold.py` writes Seq rows and
  fold notes, a different act with its own shape. The duplication CL-117
  names is closed for LOGGING only.
* **Existing rows are not rewritten.** `--audit` reports that 49 would fail
  at least one rule (38 undated evidence cells). The door refuses new rows and
  touches no old one, by the append-only rule.
* **The sitting's substring read** is CL-132, its own act and Hussain's queue.
* **Seq labels** (L15, L16 and L20 are absent) have the same hand-issued
  shape. Nothing reads them for contiguity, so they are NOT logged as a
  defect; recorded here.
