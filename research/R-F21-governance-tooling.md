# R-F21 — the governance tools: what a done-claim IS, whether its commit SURVIVES, how a shared ledger is STAGED, and who reads the agent's work

*2026-10-06. Cluster `F21-GOVERNANCE-TOOLING` (addendum 610's clustering):
CL-12, CL-93, CL-94, CL-101, CL-103, CL-111. Tier 1, run ALONE, because every
other session lands its work through these tools. R3 governs the whole
cluster: each row repairs a CHECK, so nothing here rides along with a build.
The full source extracts (quotes, URLs, verification notes) were gathered by a
research pass and are summarised below with their grades.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller · **C** marketing or anecdote · **E** worth
pre-registering here.

---

## 1. Station 1 — every row re-measured on this tree, and five moved

| Row | The row said | Measured 2026-10-06 | Outcome |
|---|---|---|---|
| CL-111 | one row (`I57`) grades CLAIMED-NOT-VERIFIED; the brief said two rows grade FALSE DONE | **four** rows whose Status declares OPEN (`CR-PILOT-TRADE-UNIT`, `CR-PIT-REPLAY`, `CL-93`; and `CL-95`, which declares `record`) carry BUILT in prose — and they grade **BUILT-AND-VERIFIED**, i.e. DONE, not CLAIMED-NOT-VERIFIED. `I57` was reworded and no longer fires. The brief missed the two fault-table rows | LIVE, RESTATED |
| CL-101 | `CP-SYMBOL-NS` verifies against `a01186d`, whose content was removed by `e0eef19` | no longer reproduces at HEAD (`948fce9` re-committed the code on 2026-10-05). **0 of 137** live credited commits fail a blame-survival check. The mechanism is real by reading (`_touched_since` and `_commit_touches` never ask whether content survives) and the logged instance replays exactly at revision `e0eef19` | LATENT, replayable |
| CL-103 | `stage_slice.py` drops other sessions' uncommitted addenda | confirmed by reading its 14 lines; the working tree today is a clean superset of HEAD (549 headings each) | LIVE as a tool, nothing stranded today |
| CL-12 | R-CL-27, R-CL-29, R-CL-30 are absent from `ruling_register.py`; `id_namespace` cannot resolve them | the three are absent (R-CL-28, ratified with them, is present). **But `id_namespace --check` resolves NO ruling at all** — R-PS-1 and R-CL-26 also read "NOTHING ISSUES IT" — so the row's evidence was true and non-discriminating. The nightly `ARCH.orphans` receipt was **AMBER on exactly these three ids** (harness ledger 2026-10-06), its scope the health package. Widening the orphan scan to the whole estate finds three more: **R-RGM-4** (absent deliberately, addendum 244) and **R-ECON-1 / R-ECON-2** (cited in `config/system.yaml` and `adaptive_apex/runtime/economics.py` as Hussain's rulings, with no ledger entry and no verbatim text anywhere) | LIVE, RESTATED — and a new fault, CL-115 |
| CL-93 | the cap and bound wait on X24 | **X24 is BUILT and ratified** (addendum 602): `config/delegation_interval.yaml` is live with K = 4 and eight HALT classes. Nothing reads it yet (only `tests/test_runtime_reach.py`). And the first sitting HAPPENED (addendum 611): 9 of 24 provisionals ruled, R-3 amended, R-9 overturned — so the overturn rate the receipt reports as UNMEASURED now has a first reading | RESTATED: unblocked on its values |
| CL-94 | no independent validator | true; and two peer sessions caught each other twice on 2026-10-06 (addenda 609, 610) | LIVE, governance |

**Question 6 from the brief, answered:** `test_no_row_in_the_register_is_a_false_done`
asks whether a claim is BACKED. CL-111 is about whether a claim was MADE. The
green test was structurally unable to see the fault.

## 2. Research, by row

### CL-111 — read the claim from the declared word, not from prose

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Chapman et al. 2001, *J Biomed Inform* 34(5) (NegEx) | a term's PRESENCE does not mean it is asserted; scope and negation need explicit handling; NegEx reached specificity 94.5%, PPV 84.5% where presence alone could not | a substring test over a Status cell is presence-without-scope; the robust fix is a declared slot, not a better regex |
| A | Herzig, Just & Zeller 2013, ICSE — **argues the other way** | 33.8% of 7,000+ issue reports misclassified by their own declared type field | the leading word removes the PARSING error, not the DECLARATION error — so it is read as the claim to VERIFY, never as the verdict (which `done_index` already does by checking git) |
| A | Bird et al. 2009, FSE | link data between records is systematically biased | same direction as Herzig: a declared field is evidence, not truth |

**Bearing:** the vocabulary is CLOSED — an unknown leading word (`record`,
`measurement`) is NOT a claim and never falls back to the substring; a row that
declares not-built and mentions BUILT is reported by `part_built()`, not
graded done and not silenced.

### CL-101 — a commit verifies a claim only if its content survives

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Śliwerski, Zimmermann & Zeller 2005, MSR (SZZ) | line provenance via annotate/blame is the field's primitive for "which commit's content is this" | `git blame -w -M` at the graded revision |
| A | Kim et al. 2006, ASE; Davies, Roper & Wood 2014; Rodríguez-Pérez et al. 2018, *IST* 99; Rosa et al. 2021, ICSE — **the limits** | plain blame misattributes on cosmetic change, moves and refactors; B-SZZ precision 0.39, recall 0.69 against a developer oracle; refactoring-aware RA-SZZ did NOT help (recall 0.45) | the bias runs mostly toward a commit reading GONE (a refusal a human reads — the safe direction for a done-verifier), and less often toward FALSE SURVIVAL through trivial lines (a blank, a bracket, an import) |
| B | git-blame documentation (the tool's authors; sells nothing) | `-w` ignores whitespace; `-M` follows in-file moves | both used; `-C` (cross-file copies) not used — it would credit a commit with lines in a file it never touched |

**Bearing, and what our own data added:** survival counts only SUBSTANTIVE
lines (a word, not an import). Measured on planted repositories
(`scripts/mc_f21_governance_tooling.py`): WITHOUT that filter, a hand revert
that leaves a blank line and an import, and a full rewrite, both read as
surviving — **6 of 6 such worlds wrong**; WITH it, 0. The research named the
mode; the simulation measured it here.

### CL-103 — prove a superset, then stage the whole ledger

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Shapiro et al. 2011, SSS (CRDTs) | an append-only log is a grow-only set; its correct merge is the UNION | HEAD-plus-my-slice is a projection, not a union — the stranding is the projection |
| A | Brun, Holmes, Ernst & Notkin 2011, FSE | 33% of 399 merges the VCS called clean were build or test conflicts | a superset proof shows nothing was DROPPED, not that the result is coherent — a duplicate heading is checked separately, and the suite remains the coherence check |
| B | gitattributes `merge=union` documentation | union "leaves lines in random order … do not use this if you do not understand the implications" | the stager never reorders or merges; it proves and stages the file as written |
| A | Herzig & Zeller 2013, MSR; Herzig, Just & Zeller 2016, EMSE — **argues the other way** | tangled commits: up to 15% of fixes, 16.6% of files mis-associated | committing a peer's addendum tangles attribution and could commit half-written text — so the stager NAMES every travelling addendum and REFUSES one missing its RULINGS/FILES seam unless named; losing a ratification for three days is worse than a named tangle |

### CL-94 — who reads the agent's work (Hussain's to rule; researched for the sitting)

| Grade | Source | Finding |
|---|---|---|
| A (regulatory text) | Federal Reserve SR 11-7 (2011), attachment | effective challenge is "critical analysis by objective, informed parties"; "validation should be done by people who are not responsible for development or use"; independence "should be judged by actions and outcomes" |
| A | Knight & Leveson 1986, IEEE TSE; Eckhardt & Lee 1985, IEEE TSE — **argues against "two instances catch each other"** | independently written versions fail coincidentally far beyond independence; correlated failure is expected even from truly independent development |
| A | Panickssery, Bowman & Feng 2024, NeurIPS | LLM self-recognition correlates linearly with self-preference |
| A | Kim et al. 2025, ICML | across 350+ models, when two err they agree 60% of the time; stronger models' errors correlate even across providers |
| A | McIntosh et al. 2014 MSR / 2016 EMSE; Bacchelli & Bird 2013 ICSE | human review helps by COVERAGE and PARTICIPATION, not by existing; it finds fewer defects than expected |
| A | Just et al. 2014, FSE | 73% of 357 real faults couple to planted mutants — an outcome-graded oracle the author does not control |

### CL-93 — the sitting's cap and the provisionals' age

| Grade | Source | Finding |
|---|---|---|
| A | Ancker et al. 2017, *BMC Med Inform Decis Mak* 17:36 | acceptance fell 30% per extra reminder per encounter; not related to total workload — supports a PER-SITTING cap, and argues against re-presenting an item |
| A | Parasuraman & Manzey 2010, *Human Factors* | complacency grows under multi-task load |
| A — **contested** | Danziger et al. 2011 PNAS, against Weinshall-Margel & Shapard 2011 PNAS and Glöckner 2016 JDM | sequence-position "decision fatigue" is not settled; K = 4 must not rest on it — and it does not: it was MEASURED (addendum 602) |
| A (theory) | Arrow & Fisher 1974, QJE | quasi-option value: irreversible items first (applying it to queue order is an inference) |

## 3. Own measurement (leg 2) — derived from data on this tree

* **391** register rows read; **138** carry the token BUILT; **134** declare
  it as their leading word; the other **4** are CL-111's. No Status today
  leads with a struck span (the reader handles one anyway, by the ledger's own
  strike rule).
* **137** BUILT-AND-VERIFIED verdicts before the fix: every credited commit
  still owns a line at HEAD by blame (0 false gone), and after the fix **133**
  verify, **0** are false dones, the 4 are NOT-CLAIMED and listed. The index
  takes ~23 s against ~12 s before (blame is ~0.2 s per file).
* CL-101's logged instance at `e0eef19`: the pre-F21 rule credits `a01186d`;
  the F21 rule refuses (neither `a01186d` nor `e0eef19` owns a line there) and
  at HEAD names `948fce9` as the later surviving commit.
* The last 60 real ledger commits replayed pairwise through the stager:
  **0 refused** — no false alarm on legitimate history.

## 4. Simulation (leg 3) — `scripts/mc_f21_governance_tooling.py`

Seed 20261006, fresh seed 20261007, both GREEN. Each leg runs the pre-F21 and
the F21 reader on the same worlds:

| Leg | Worlds | Pre-F21 errors | F21 errors | Plant |
|---|---|---|---|---|
| CL-111 status cells | 4,000 | 1,545 | 0 | `--plant-substring` RED |
| CL-101 git repos (8 event kinds × 6) | 48 | 30 | 0 | `--plant-no-survival` RED |
| CL-103 ledgers (5 event kinds) | 1,000 | 1,995 peer addenda dropped | 0 | `--plant-slice` RED |

**Did the design miss a scenario the research covered?** Checked one by one:
whitespace reformat (Kim 2006) — survives, by `-w`; in-file move — survives,
by `-M`; trivial-line false survival (B-SZZ) — refused, by the substantive
filter; cross-file move — NOT followed, stated: a commit whose content moved to
another file reads gone in the old one, the safe direction; delete-only or
move-only commits — cannot show provenance and never verify by survival,
stated; a clean union that is incoherent (Brun 2011) — only the duplicate
heading is caught here, the rest is the suite's; a peer's half-written addendum
(Herzig & Zeller) — refused unless named; a declared field that is itself wrong
(Herzig 2013) — not caught by reading and not claimed to be: the backing check
is what catches a false BUILT.

## 5. Break test before adopting

* **Reused holdout / hindsight labels:** the replay of CL-101 uses the logged
  instance — hindsight — so the gate also runs eight event kinds the log never
  produced, and the CL-111 leg generates shapes beyond the four live rows.
* **Small N per cell:** the CL-101 leg is 6 repos per event kind; every event's
  truth is constructed, so the claim is deterministic per kind, not a rate.
* **Uncounted trials:** none — no statistic is selected.
* **Cost differences:** index time doubles to ~23 s; the done-index tests take
  ~135 s for 31 tests. Accepted, stated.
* **A settled ruling re-opened:** none. The day-grained limit (2026-09-25) is
  KEPT — survival is checked only among the first day's commits, so a later
  day's edit to a busy file can never stand in for a reverted build.
* **An existing module duplicated:** none. The superset proof IMPORTS
  `classify_text_change` (I58's append-only classifier); the leading-word rule
  is the one `tools/register.py` `_is_settled` already applies; the ruling
  lookup reads `ruling_register.by_id`.
* **Dropped:** nothing had to be dropped. One gate world was WRONG and was
  fixed, not the stager: the first CL-103 run numbered synthetic addenda from
  1, below the seam era (402), and reported 216 errors that were the world
  being off-domain.

## 6. Reconciliation — code, vault, research

* **CL-111:** the vault's design (`done_index` docstring, REG-36a: "read from
  a column and not from prose") and the research agree; the CODE disagreed —
  an intent written and not built. The code changes.
* **CL-101:** the ledger's own stated limit (two commits on one day) was
  narrower than the defect; R4 clause (c) — a declared gap bounds an absence,
  never a value — is why it could not be read as covering it.
* **CL-103:** the vault README documented the slice as INTENDED; the research
  (G-Set union) and two sessions' practice (`05a29b9`, FIX_DRILL step 20)
  disagree with it. A stale document: struck, not rewritten.
* **CL-12:** the register self-declares partial; the overlay records four
  ratified together; the code cites all four. The register was the stale owner.
* **CL-93:** the row's blocker was RESOLVED by another act (X24) and the row
  did not hear of it — exactly `register_order --freed`'s shape.
* **CL-94:** the estate's practice (concurrent peers catching each other) is
  real but the research says it is not INDEPENDENCE; both are recorded.

**Agreement:** all three legs agree on CL-111, CL-101 and CL-103 — the
literature names the failure mode, our stores measure it (4 rows, 1 replayed
revert, 11 historical stranded addenda), and the simulation shows the pre-F21
reader failing and the F21 reader not. They DISAGREE on one point, and it is
recorded rather than smoothed: the research says blame's dominant error is
false-gone, while our 137 live verdicts show 0 false-gone — this repo's
commits are rarely reformatted, so the literature's rate does not transfer
here, and the refusal path stays for the day it does.

## 7. Rulings

* **CL-94 — SELF-RESOLVED PROVISIONALLY as `R-F21-1`, for Hussain's sitting.**
  Engineering introduces no new reader. (1) The same-model reader — FIX_DRILL
  step 16's blind read and the concurrent peers — is KEPT and DECLARED NOT
  INDEPENDENT in SR 11-7's sense (Knight & Leveson; Panickssery; Kim 2025): it
  catches slips, not shared blind spots. (2) The in-interval substitute is
  METHOD diversity judged by outcome, which SR 11-7 allows: planted faults
  whose oracle the agent does not control, harvested from the real log
  (`adaptive_apex/health/benchmark.py`; Just 2014). (3) A different model
  family, or any external review, sends the estate's code off the machine —
  HALT class 6, his. (4) A scheduled human reader is his time — his.
  **Classification:** inside the interval; it decides nothing in a HALT class
  and leaves both HALT options to him. **E, pre-registered:** one planted-fault
  set through a same-model reader, a different-family reader and the plant
  check; catch rate and the overlap of misses — run only if he rules (3).
* **CL-115 (logged here): R-ECON-1 and R-ECON-2** are cited as his rulings in
  code and config with no ledger entry and no verbatim text anywhere. Not
  registered: a register entry needs his formulation (a paraphrase is the
  defect R-PS-1 produced). Raised for his formulation.
* **CL-93:** no ruling owed — K and the HALT list are ratified (X24). The
  remaining half routes items into the sitting, which SENDS to his phone; an
  external send is HALT class 6, so the routing is built only on his word, on
  row `I52`.
