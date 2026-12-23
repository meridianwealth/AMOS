# R-CL1602 — ask_readiness G1 read any file beside a gate in its commit as a breach of "committed alone", so a gate committed with its own message file (CL-1602) or with the NON_RECORD_SITES entry the commit guard requires (CL-1079) could not reach READY without a ceremonial re-commit and a full re-run (F249)

Session A11, worktree wt-A11, 2026-12-23. Cluster F249-ASK-READINESS-UNREADABLE-NO-CURE (owner A11, handed by
amos-assistant). Rows: CL-1602 (logged by A4 under F118 / CL-1468) and CL-1079 (logged by A6 under F104 /
CL-1073, OPEN since 2026-12-04, same code, same gap). Both are register rows, so `scripts/fix_loop.py take`
does not apply; the drill's sections are kept here, as for CL-1042 and CL-1060 (addenda 1579, 1607).

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/ask_readiness.py`, `judge`, G1:
`alone = re.compile(r"scripts/mc_[A-Za-z0-9_]+\.py")` and `other = [x for x in ch if not alone.fullmatch(x)]`,
each `other` path a finding *"the gate ...'s commit ... also carries ...; the gate is committed alone"*.

1. **Our own data.** `py -3.14 tools/ask_readiness.py research/R-CL1468-2-j5-moving-level-four-steps.md` at
   its round-2 results (cccd34fd) reads the sole G1 finding *"G1: the gate
   scripts/mc_rcl1468_2_census_window.py's commit 86bb2c5c also carries
   research/cl1468/commit_msg_gate_repair.txt; the gate is committed alone"* (reproduced on this tree by the
   live-store plant, see Simulation). The gate commit 8157d7a5 (CL-1073) carries
   `adaptive_apex/governance/gate_report.py` (+9 lines) beside `scripts/mc_cl1073_backup_told.py`.
2. **The failing thing's own docstring.** G1: *"each gate was first committed strictly after the
   pre-registration and strictly before the results, in a commit carrying nothing but gate scripts, and was
   not edited again before the results"*. The module header states the purpose of the step-4 order: *"the
   gate script is committed ALONE after it"*, so the gate's bytes are fixed before any scored run.
3. **Provenance and its scope.** The rule came from Hussain's four-step method (addendum 411 shape; CL-769
   build). Its scope is *what a result could depend on*: CL-762's pre-registration "carried the module it
   evaluated". A message file is not code; the NON_RECORD_SITES entry is consumed by the commit guard's
   census, not by the gate.
4. **Who consumes the value.** amos-assistant (an ask is presented only READY), `tools/assignments.py
   report`, and `handoff_check` check A through CL-1043 (a NOT READY note fails its cluster's close).
5. **The store of what happened.** Git: 86bb2c5c carries exactly the gate and its message file
   (`git show --stat`), whose text is the commit message less the commit route's trailers; A4's cure was
   c5213cd7 (docstring only) and a third 10-hour run.
6. **The ledger.** No ruling sets G1's admission rule; CL-1079 has been OPEN since 2026-12-04, no disposition.
   **Clause (a) answers:** two owners contradict. `adaptive_apex/governance/commit_guard.py` *"declare it in
   NON_RECORD_SITES in this same commit"* REQUIRES a second file in a new temp-writing gate's commit, and G1
   forbids any second file. The claim SURVIVES as a defect.

## Differential

- **H1 (the gap is G1's reading).** G1 cannot tell a file that can change the gate's run from one that
  cannot; it reads every extra path as a breach. Evidence for: both real commits carry exactly one extra
  path of a class that cannot change the run; the gate bytes are byte-identical to the re-commit's
  predecessor apart from a docstring (c5213cd7).
- **H2 (the gap is the builders' commit habit).** Builders should commit message files elsewhere and land
  the table entry separately. Separating evidence: the commit guard REQUIRES the table entry in the same
  commit (CL-1079), so H2 cannot be true of that class; and safe_commit's `-F MSG` reads a file the builder
  keeps in their own tree, which `--paths` then sweeps when its directory is named. H2 explains how CL-1602
  arose but leaves CL-1079 unexplained.
- **H3 (the gap is the commit guard's).** The guard should accept the table entry in a later commit.
  Separating evidence: the guard's census compares HEAD with the commit; a gate landing without its
  declaration is a NEW finding at that commit, by design (CL-390). Moving it would weaken a live guard to
  suit a readiness reading.

H1 is taken: it alone explains both rows.

## Gap (R3)

- **Missing:** a reading, from git, of which extra paths in a gate's commit are PROVEN unable to change what
  the gate runs.
- **What the system does today in its absence:** every extra path is a G1 finding; the only cure is a
  no-op code re-commit of the gate, alone, and a full re-run of the scored test (10 hours for R-CL1468-2's
  round 3; a re-commit for CL-1073 at 5aeeae78). The re-commit proves nothing the first commit did not.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an append-only
rewrite, not an external send. **Is it a NEW NUMBER in a decision path?** No number: the change is an
allow-list of two classes, each proven from git, and every other path stays a finding. G1 is a readiness
reading that refuses nothing itself (module LIMITS: *"The verdict is printed, not stored, and refuses
nothing"*). Engineering, no ruling (the row says `needs_ruling: no`; CL-1079 likewise).

## Pre-mortem

Assume this fix failed in a month. Why?
1. A builder named a DATA file the gate reads "commit_msg_*.txt" and the gate read it: guarded — the file
   must equal the commit message less trailers, and the gate's source must not name its path or file name.
   A gate that builds the name at run time is a stated limit.
2. A NON_RECORD_SITES change smuggled a behaviour change: guarded — the module text outside the table must
   be identical, existing entries unchanged and none removed, new or changed keys only for gates this commit
   carries, and the gate's source must not name NON_RECORD_SITES.
3. safe_commit's trailer shape changes (a new trailer key, or one placed elsewhere): the reader fails
   closed (a NOT READY, as today), never a false READY; a planted twin holds the prose-after-message case.
4. A census moves a READY note to NOT READY: measured, see below.

## Research (graded)

Read in full where marked; a research-leg agent fetched and quoted them (2026-12-23); grades are A/B/C/E of
addendum 411.

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| A | Saltzer & Schroeder 1975, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), https://web.mit.edu/Saltzer/www/publications/protection/Basic.html | full text, sections I.A-B | *"Base access decisions on permission rather than exclusion."*; a permission design *"tends to fail by refusing permission, a safe situation"* | an allow-list of proven classes, not a deny-list or broad rule; design guidance, not a measurement |
| A | Sandve, Nekrutenko, Taylor & Hovig 2013, "Ten Simple Rules for Reproducible Computational Research", PLoS Comput Biol 9(10):e1003285, https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285 | full text | *"Even the slightest change to a computer program can have large intended or unintended consequences."* | what must be fixed is the code state that produced a result; silent on non-code files |
| B (against) | SLSA v1.2, "Verifying artifacts" (OpenSSF community specification; sells nothing, not peer-reviewed), https://slsa.dev/spec/v1.2/verifying-artifacts | full page | *"Any unrecognized `externalParameters` SHOULD cause verification to fail."*; and *"The package ecosystem MAY allow an approved list of `externalParameters` to be ignored during verification"* | the strict side: anything unrecognised fails, which rules out a broad rule; it still permits a narrow approved list |
| — | Nosek, Ebersole, DeHaven & Mellor 2018, "The preregistration revolution", PNAS 115(11):2600, doi 10.1073/pnas.1708274114 | NOT USED: full text unreachable (403, reCAPTCHA); not leaned on | — | would bear on reporting deviations transparently; to be supplied through amos-assistant if wanted |

No source addresses git commit hygiene directly; none says how to prove a class inert. That proof is ours
(the two git-read conditions above), and the sources give no figure for it.

## Reconciliation

- **Code** (what runs): G1 admits only `scripts/mc_*.py`; the commit guard requires a NON_RECORD_SITES
  entry in the gate's own commit; safe_commit inserts `Commit-Route: safe_commit` inside the message's final
  paragraph and appends `Commit-Session` / `Session-Observed`.
- **Vault** (what was ruled): the four-step method asks for the gate committed ALONE, meaning its bytes are
  fixed before any scored run; CL-1079 and CL-1602 both record the re-commit as proving nothing.
- **Research**: fail-safe defaults (A) and SLSA (B) both say unrecognised extras fail and an approved list
  is permitted.
- **Why they disagree:** an UNBUILT INTENT. The intent (gate bytes fixed, nothing a result depends on moved)
  was encoded as a path pattern, which is a proxy: it is stricter than the intent for inert files, and the
  commit guard, built later (CL-390), made one inert file mandatory. The reconciled picture: keep the
  pattern for code, admit by proof, show every admission.

## Measured on this tree

Derived from data: every `research/R-*.md` at c5213cd7b, read by `AR.check` with the shipped module
(before) and the fixed module (after), `research/data/R-CL1602/census_g1_other.py`; rows in
`research/data/R-CL1602/census_before_c5213cd7b.jsonl` and `census_after_c5213cd7b.jsonl`.

- **Before:** 1,010 notes, 0 errors, 204 READY. 25 notes carry a G1 "also carries" finding; for one,
  R-CL1468-2 (86bb2c5c, the message file), it is the sole finding. The other 24 carry code, the note itself,
  artifacts or tests beside the gate, which the fix leaves as findings.
- **After:** 1,010 notes, 0 errors, 205 READY. **Two notes moved, none READY to NOT READY:**
  R-CL1468-2 NOT READY -> READY (the message-file finding gone; A4's round-2 result cccd34fd stands);
  R-CL780-2 loses *"G1: the gate scripts/mc_cl780_2_panel_alarm.py's commit 81050ecf also carries
  adaptive_apex/governance/gate_report.py"* (the CL-1079 shape, the gate's own NON_RECORD_SITES entry) and
  stays NOT READY on its V1 finding alone (no verify record), which is not this row's.
- CL-1079's own instance (8157d7a5, CL-1073) is not read at any rev today: the gate was re-committed alone
  at 5aeeae78, so its newest commit by the results is that one. The scratch plant carries the shape.

## Simulation

**Simulation leg (planted run):** tests/test_cl1602_g1_admits_inert_files.py

The plants are the simulation of this reading (no figure, threshold or policy moves, so no `scripts/mc_*`
gate; the drill's step 13 applies where one does). `tests/test_cl1602_g1_admits_inert_files.py`, 14 tests:
in a scratch git repository, the two RED shapes (a message file; the gate's own table entry) and CRLF; nine
GREEN twins (a second script; a text file that is not the message; a message continuing in prose; a message
file the gate reads; a message file that is code; gate_report edited outside the table; an entry keyed to
another gate; an existing entry changed; a gate that reads the table); the reader-less judge reads as
before; and the live store, R-CL1468-2 at cccd34fd. On c5213cd7b (HEAD, shipped module): 4 failed, 10
passed (the 4 RED plants failed; every twin green). After: 14 passed.

**Obvious fix, refuted by the twins:** "admit any non-.py file outside the code roots", run against the
nine twins (`research/data/R-CL1602/obvious_fix.py`, output `obvious_fix.txt`): 3 failed, 6 passed. It
admits a text file that is not the message, a message continuing in prose, and a message file the gate
reads.

## Break test (before adopting)

- **Reused holdout:** none; no data split.
- **Hindsight labels:** the admission is read from the gate's commit as committed; nothing later is read.
- **Small N per cell:** two real instances (86bb2c5c, 8157d7a5); the census counts how many commits this
  reaches.
- **Uncounted trials:** one design built; the obvious broader rule is recorded as refuted, above.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none found; the four-step method's "alone" is kept for every path that
  could change a run.
- **An existing module it duplicates:** `commit_guard` reads the census, not admission; `ask_readiness.pins`
  (CL-1060) excuses a gate under test, not a co-committed file. No duplicate.

### Break test F249-ASK-READINESS-UNREADABLE-NO-CURE#2

Attack the check's own claim: G1 claims the gate's bytes are fixed by a commit that changes nothing else a
result depends on. Performed: a commit-message file beside the gate changes nothing of the kind and read as
a breach (RED plant, HEAD); with the fix it is admitted and SHOWN, and each way a co-committed file could
change the run (code, a file the gate reads, a table the gate reads, a table edit beyond the entry) keeps
its finding (twins).

**Agreement:** code, vault and research agree that only what cannot change the run may ride with the gate;
they disagreed only on the proxy (a path pattern) for that, and the build replaces the proxy with a proof
for two classes. Where they still disagree: SLSA would also reject an approved item it cannot recognise at
verification; a message-file rule tied to safe_commit's present trailer shape fails closed if that shape
changes, which is the same direction.

## Limits

- A gate that builds a file name at run time could read a "message file" without naming it; the equality to
  the commit message is the guard there.
- Only safe_commit's trailer shapes are read (trailer lines within the message's final paragraph).
- A LEGACY-set removal the commit guard requires (*"remove it from that census's LEGACY set in this same
  commit"*) is not admitted: no instance measured.

## RULINGS

RULINGS: none yet; none needed. No figure, threshold or ruling moves.
