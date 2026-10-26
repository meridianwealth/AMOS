# R-CL395 — the void list reaches every reader that acts on the registry

*Session adaptive-apex-oneclick-prod-18, 2026-10-26. Cluster F50-PASS-CANNOT-BE-REVOKED, row CL-395 (K09, Needs a ruling: no).
Pre-registration: `artifacts/mc_cl395_void_reach/preregistration.md` (sha1 96ea3f69), written before any code.*

## 1. Route (R4, in order; the step that answered)

1. **Our own data.** `config/void_evidence.yaml` lists S-BG-7900, S-BG-7903, S-BG-17968, S-BG-17971 with the ruling quoted
   (addendum 665 section 1, "void them": *"VOID as not evidence and out of the forward book"*). `data/tester/registry.jsonl`
   holds the first two. `data/tester/t2_status.json` (as of 2026-10-26) reads both `HOLDING_AT_T1`;
   `data/tester/strategy_metrics.json` carries metrics for both.
2. **The owner's docstring.** `adaptive_apex/testing/forward_holds.py`: *"the intake refuses to admit a voided id and both
   runners skip it"* — the docstring scopes the void to intake, T0 and T1. It claims nothing for T2 or any other reader.
3. **Provenance and its scope.** The ruling's scope is the forward book as a whole; the build that honoured it (F03,
   2026-10-12) covered the readers it named. That is the gap, not an explanation of it (clause (b)).
4. **Who consumes.** Measured: 38 tracked source files name the registry path; 6 mention the void list. The acting
   consumers among the rest are listed in §3.
5. **What actually happened.** T2 pooled S-BG-7900's two paper fills into `stretch_reversion|ibkr` beside S-BG-7669
   (CHFSGD) and S-BG-7685 (CHFZAR): void evidence entered the n two non-void strategies are judged on. Below the 30-fill
   floor today, so no exchange rate has moved yet — it accrues toward the floor.
6. **The ledger.** Addendum 665 rules the void; F03 (addendum 690) built intake/T0/T1; CL-308 (addendum 884) added the
   held book. No ruling scopes the void narrower than the forward book. Answered at step 5: the defect is real.

## 2. Differential — what else could explain it

- *T2 is meant to see void ids as an observation.* Refuted: T2 does not observe, it budgets and pools; the stage-record
  refusal (R-F50-2) shows the station's own convention is to refuse a strategy out of the book before pooling.
- *The cost floor keeps them unsized, so it is harmless.* A declared guard explains the absence of a size, never the
  presence of void fills in a live pool (clause (c)); a cheaper fx schedule or a vendor fix lifts the floor.

## 3. Gap (R3)

**Missing:** one reader of the registry that applies the ruling, and anything that keeps the next reader honest.
**Today, in its absence:** T2 evaluates, budgets and pools void ids; the forward judge judges them and can write stage
events; creation feedback counts their periods in family fades and their paper returns in forward regime weights;
boundary learning turns their open lessons into decay flags that zero their instrument's odds; the metrics store
publishes their replay as measurement; proxy fidelity replays them.

## 4. Classification

K09 (one ruling honoured by some stages and not others — the CL-279 shape). Engineering: the ruling exists and is not
re-opened; no number in a decision path moves.

## 5. Options, and what the literature says about each

1. **Per-consumer checks** — patch each reader to call `voided`. Measured failure mode in the literature (§6): left to
   each relying party, most do not check.
2. **One mediating reader + a census** (chosen) — `forward_registry.read` and `registry_reader_census`.
3. **Allow-list / expiry** — strategies re-affirmed or they lapse. The registry already is the allow-list (admission at
   intake); a void is a revocation after admission. Replacing the forward stage's admission with expiry re-opens rulings
   (T-R15, the intake design) and is out of this row's scope. Its sound part — never pass when the list is unreadable —
   is adopted (§8).
4. **Tombstones** — mark the registry rows void. Rejected: raw readers ignore marks (§6), and the registry is a live
   store whose writer is intake.

## 6. Research, graded (primary sources; quotes read in the source's own text)

| Grade | Source | Quote | Bearing |
|---|---|---|---|
| A | Saltzer & Schroeder (1975), *Proc. IEEE* 63(9), §I.A.3(c) | "Every access to every object must be checked for authority. This principle, when systematically applied, is the primary underpinning of the protection system." | Complete mediation: the one reader, held by a census so "every" is checked, not hoped. |
| A | Saltzer & Schroeder (1975), same item | "If a change in authority occurs, such remembered results must be systematically updated." | The reader re-reads the void list on every call; nothing caches a void decision. |
| A | Liu et al. (2015), *IMC '15*, abstract and §9 | "browsers often do not bother to check whether certificates are revoked (including mobile browsers, which uniformly never check)"; "many web browsers either fail to check certificate revocation information or soft-fail" | Measured: a revocation left to each relying party (option 1) is mostly not checked. |
| A | Budd, Sievert & Schultz (1998), *JAMA* 280(3) | "in only 19 instances was the retraction noted; the remaining 280 citations treated the retracted article ... as though it were valid research" | A retraction marked on the record (option 4) is ignored by readers who go to the source: 94%. |
| A | Schneider et al. (2020), *Scientometrics* 125 | "The retraction is not mentioned in 96% (107/112) of direct post-retraction citations" | Replicates Budd at 96% (a single case; N=1 paper, 112 citations). |
| A | Bar-Ilan & Halevi (2017), *Scientometrics* 113(1) | "the vast majority of citations to retracted articles are positive despite of the clear retraction notice" | Third replication of the propagation failure. |
| B | Langley (2014), imperialviolet.org (Google Chrome engineer; his employer ships the alternative) — **argues the other way** | "So soft-fail is the only viable answer but it has a problem: it's completely useless." | Against any check that passes when the list cannot be read: adopted as the floor pin (§8). |
| B | Topalovic et al. (2012), *W2SP* — **argues the other way** | "Google has become a single point of failure for certificate validation." | Against option 2: a central mediator is a single point of failure. Answered in §8: the reader fails CLOSED. |
| B | Apache Kafka 3.7.0 docs, Log Compaction (Confluent commercialises Kafka) | "it is possible for a consumer to miss delete markers if it lags by more than delete.retention.ms" | Even the system's own guarantee says raw-log readers can miss tombstones (option 4). |

Decided on A (Saltzer & Schroeder; Liu; the three retraction studies, which agree with each other). B shaped the
fail-closed floor. No C source is leaned on.

## 7. Measured on this tree, and the simulation

**Measured** (derived from data, HEAD 4ea05819 then da54d7c6): 38 readers, 6 void-aware; after the build the census reads
OWNER 1 (on commit), MEDIATED 3 (T2, metrics, proxy fidelity name the path and read through the reader), VOID_AWARE 6,
GATE 12, DECLARED 14, FINDING 0; the judge, creation feedback and boundary learning no longer name the path at all.
The live pool `stretch_reversion|ibkr` goes from {S-BG-15164, S-BG-7669, S-BG-7685, S-BG-7900} to the first three.

**Simulated**, `scripts/mc_cl395_void_reach.py`, GREEN: five plants run the REAL consumer on a planted root (T2 `main`,
`forward_judge.run_cycle`, `family_fade_report`, `boundary_learning.run`, the metrics `main`), each with a twin whose void
list is empty and which must show the void id acted on — T2's pooled paper n reads 4 under the void and 6 in the twin;
the judge writes `demote|P-VOID|L-DIAL` only in the twin. Mutant M1 (the reader ignores the void list) is caught by all
five. P6: the census reads a planted bypassing reader FINDING and its mediated twin MEDIATED. Two runs diff empty.

## 8. Break-test before adopting

- **Reused holdout / hindsight labels / small N per cell / uncounted trials:** none — the build changes which rows a
  reader acts on, not a statistic; no trial is registered or re-judged.
- **Cost differences:** T2 resolves dials for live ids exactly as before (`resolve_book` over the same rows minus voids).
- **A settled ruling it re-opens:** none; it implements addendum 665. R-F50-2 is preserved: the void refusal runs AFTER
  the stage refusal, so a demoted void id still reads DEMOTED and `promotion_judge_check` X3 agrees (pinned by test).
  T2's new `VOID` state joins `T2_STATES`, which that check's own pin requires of any new writer state.
- **An existing module it duplicates:** none; the void list keeps one parser (`forward_holds.voided`).
- **Single point of failure (Topalovic):** the reader fails closed — an unreadable entry raises, and an acting reader
  never proceeds. **Soft-fail on a deleted file (Langley):** `voided` reads a missing file as voiding nothing; the estate
  pins the ruled set as a floor (`test_the_ruled_void_set_never_shrinks`), so a deletion turns the suite red.
- **The gate's own claims, attacked:** P1 first compared only the void id's state; a twin reading the same state through a
  different path would have passed. The pooled n (4 vs 6) is what proves the fills left the pool, so it was made the
  criterion. The census's first form missed t0/t1 (they import `voided` under an alias) — found by running it on the tree.

**Agreement:** the three legs agree. The A literature says per-consumer checks and record marks fail and mediation
works; the measurement shows the per-consumer state of this tree failing exactly that way (6 of 38, live void fills in a
live pool); the simulation shows the mediated reader removing the void id from all five acting paths while the twins
prove each path was reachable. The B sources disagree only on central mediation's failure mode, answered by failing closed.

## 9. LIMITS

- Static census: a function handed registry ROWS by a caller, or the path through an imported constant outside a gate,
  is invisible to it.
- A DECLARED observer is trusted to stay an observer; a new decision inside one is a re-classification review owes.
- Health observers (watcher freshness, monitors) still count void ids' legs: over-watching, the safe side.
- A lift has no schema: `voided` reads no lift entry. None exists.
- The census reads TRACKED files: a new reader is caught at the first suite after its commit.
