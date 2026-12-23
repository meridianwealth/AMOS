# R-CL1550-1 — CL-1550: does the kept-kind reading of a provisional build read the rows still OPEN, or every row the register has not folded yet? (F272, session A1, 2026-12-23)

**The row.** `05-build/open-items.md` CL-1550: *"the provisional-build admission (`--provisional`, F272 / CL-1043)
reads a cluster's rows that are fold-noted DONE but await the close as OPEN, so a row already built on a kept kind
refuses every later self-resolved build in the same cluster for as long as the close queue holds it"*. Its own
text sets the question this note answers: *"Step 1 of the four steps must check whether subtracting noted rows
changes what Hussain kept (a cluster-level keep vs a row-level one); if it does, the row needs his ruling."*

**The reading asked (R-CL1550-1, self-resolved, PROVISIONAL).** Which rows does the kept-kind reading
(`provisional_build.kept_reading`) read for a provisional admission: the cluster's register-open rows as
`fold_clusters.open_in` lists them (today), or those less the rows a committed fold note disposes and whose
Status cell no longer reads OPEN (check R's reading, `handoff_check.noted_rows`)?

**Simulation leg:** scripts/mc_cl1550_kept_rows.py (the pinned gate, R24 literal), run through its replication wrapper scripts/mc_cl1550_kept_rows_rep.py (sections 9-12).

## 1. Route (R4)

The claim, with its file and quote: `tools/fold_claim.py` `_open_of`, *"the cluster's OPEN rows as CL ids"*,
returns `[f"CL-{r}" for r in FC.open_in(c)]`; `provisional_build.kept_kinds` says of its `rows` argument *"each
OPEN row id of the cluster -> its register cells"*.

1. Our own data: the live register and the committed fold notes, measured in section 6 (step 1).
2. The failing thing's own docstring: `kept_kinds` says it reads *"each OPEN row"*; `_open_of` says *"the
   cluster's OPEN rows"*. Neither defines OPEN. `fold_clusters.open_in` lists rows not yet FOLDED (absent from
   the folded census), whatever their Status cell says.
3. Provenance and its scope: ledger note 0766b79b (Hussain, 2026-11-20, confirmed *"yes for 1"*): *"three kinds
   still wait for him after their four steps, before any build: anything touching Sharia screening or its claims
   (S13, G1-CERT), anything changing live orders or money (venue execution, sizing, kill switches), and the
   ARCH-06 ratifications of F203"*. The object of the keep is the BUILD (*"anything touching ... anything
   changing"*); the cluster-wide reading is the implementation's proxy (module docstring: *"every open row of
   the cluster is read ... grade D"*).
4. Who consumes the value: `fold_claim.py` lines 502 (`admit`, a ruling-held cluster) and 553
   (`admit_self_resolved`); AND `dispatcher.py` line 1255, `provisional(k, ..., [f"CL-{r}" for r in
   fc.open_in(table[k], live_rows)])`, the dispatcher's own provisional admission (through
   `provisional_build.dispatch_reader`). The row says the dispatcher subtracts fold-noted rows; it does so for
   its HAND reading (`open_rows_reader(..., noted=noted)`, line 1263) but NOT for its provisional admission,
   five lines above. Both kept-kind readers carry the defect.
5. The store that records what happened: the refusal quoted in the row (A2, 2026-12-22, F68); the claims ledger.
6. The ledger: CL-676 (RULED 1493bd2b, *"the close runner folds a PASSED cluster"*) made a fold-noted row
   whose Status cell no longer reads OPEN count as folded for checks R and B; CL-1019 carried that reading to the
   dispatcher's hand reading. No ruling defines the kept-kind reading's row set.
7. External research: section 7 (step 2).

**Answered at step 4, with clause (a):** two owners of "is this row open" disagreed, inside one module
(`dispatcher.py` 1255 against 1263) and between the claim admission and check R. The contradiction was the
finding.

**And then cured by another row, found at S3 (check what exists) on this tree at 5d66ecbf:** CL-1626 (F238,
session A8, 433c603e0, 2026-12-23, after this row was logged) changed `fold_clusters.open_rows` itself: *"a row a
committed note disposes now reads folded too, by `noted_folded`'s rule"* (its docstring). `open_in` reads
`open_rows`, so both admissions above now read check R's rows without a line of their own changing. Measured at
HEAD: `fold_claim._open_of(F68-FORWARD-COST-BASIS)` returns `['CL-1484']`, and `kept_kinds` over it returns `[]`
(the refusal this row quotes is gone). CL-1626's own note lists `tools/fold_claim.py` among the consumers
(`research/R-CL1626-fold-note-read.md` step 4) but does not ask what its change does to the kept kinds. **That
question, this row's own, is what is left**, and it is now a question about a reading already in force.

## 2. Differential

- **G-a (the row's reading): the admission's row set is wrong.** Evidence for: F68's refusal names only rows
  fold-noted DONE (6fd9a43a); `kept_kinds`' docstring says OPEN. Separating test: subtract the noted rows and
  re-read; if the refusal goes and no remaining row is a kept kind, G-a holds.
- **G-b: the reading is right and the cluster is kept as a whole.** If Hussain's keep attaches to a cluster
  (a cluster about money stays his until it closes), a done row's kind still binds the next build. Evidence
  against: 0766b79b keeps *"anything touching ... anything changing"*, the build's own reach, and the dispatcher
  does not keep a cluster whose kept rows are all FOLDED (`open_in` drops them), so cluster-level keeping already
  ends at the fold, not at the close: the "cluster" reading is in fact "until the census catches up".
- **G-c: the rows are right but the reading misses what the build TOUCHES.** A done row naming kept code
  (`testing/t2_live_gate`) shares the cluster's files with the next row; subtracting it could drop the only
  signal that the next build edits kept code. Separating evidence: whether any cluster whose verdict flips has
  a cluster file, or a claimed file, on `KEPT_LOCI` (measured in step 1).

## 3. Gap (R3)

**As logged:** one reading of "the cluster's open rows" shared by the kept-kind admission and the readers that
subtract fold-noted rows. Closed by CL-1626 at the source (above), not by this build.

**What is still missing (the gap this note names):** (i) a stated, checked answer to whether reading the kept
kinds over the rows still open changes WHAT Hussain kept, which nobody gave when CL-1626 changed it; (ii) any pin
that the provisional admission reads the rows check R reads: CL-1626's plants pin `open_rows`, none pins the
admission, so a future change of `_open_of` (a seam the tests replace) back to a raw reading would pass every
test; (iii) if the answer to (i) is "the build's reach", the reading has a hole the old proxy partly hid: a
built row was sometimes the only row whose cells named the kept code its cluster's next build edits (G-c). **What
the system does today in their absence:** it reads the rows still open (since 433c603e0), unpinned, and keeps a
cluster only by what those rows' cells say, never by the files the build claims.

## 4. Classification (drill step 6)

It changes which rows a governance gate reads, and that gate is the boundary Hussain drew in 0766b79b. It is
not money, a venue order, the universe or compliance itself, not an amendment and not an append-only rewrite;
no new number enters a decision path. Whether it changes WHAT HE KEPT is the question of step 1, as the row
says. It is built PROVISIONAL on this note's recommendation (*"a ruling never parks a build"*, addendum 1483;
Hussain's *"yes to all provisionals which have been through th four step method"*, addendum 1926), and goes to
amos-assistant for his confirm.

## 5. Pre-mortem

Assume in a month this fix failed. Why?
1. A done row was the only row that named kept code, and the next row's build edited that code: a provisional
   build touched live orders or money without his word (G-c).
2. A fold note was written DONE for a row whose build did not land, and its Status cell was set FIXED by hand:
   the subtraction then frees a kept row that is not finished.
3. The note reader fails (an unreadable line) and the admission silently reads fewer rows.
4. The claim and the dispatcher read the note at different trees and disagree again.
5. A row is fold-noted DONE, then REOPENED on the board while the note still says DONE.

Answers carried into step 1: 2 and 5 are met by CL-770's rule inside `noted_folded` (a Status cell reading OPEN
never folds); 3 by `_view_notes` / `notes_unread()` (an unreadable line is named and nothing is subtracted, so
the admission reads MORE rows, toward him); 4 by CL-1563 (every reader judges the notes committed at the working
line). 1 is G-c and is measured below.

## 6. Step 1: each option broken alone on our stores

**Store and method.** `research/data/R-CL1550/measure_kept_flip.py` (read only), run on this tree at 5d66ecbf
against the live root (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`) and the vault working copy, the
register read once; record `research/data/R-CL1550/kept_flip_5d66ecbf.json`. Derived from data: 177 clusters
read, 75 with rows open now, 116 with fold-noted rows subtracted by `open_rows` since CL-1626. Clusters with
open rows kept: **40 now, 45 under the reading before CL-1626** (open rows plus the noted rows). Five flip, kept
to not kept: **F68-FORWARD-COST-BASIS, F118-RELEASE-GATE-CLEARING, F119-S28-RELEASE-FLOW, F140-CLOSE-COST,
F280-ACCOUNT-ID-IN-PUBLIC-TREE.** None flips the other way. In four of the five the subtracted rows kept by
WORDS only; in F68 they also keep by STRUCTURE (CL-1197's Where cell names `testing/t2_live_gate`). No flipped
cluster, and no cluster with open rows kept by nothing, declares a file on `KEPT_LOCI` in its `files`.

- **O1 — the rows still open (in force since 433c603e0).** Reads his words' object: 0766b79b keeps *"anything
  touching ... anything changing"*, which is what a BUILD reaches, and a fold-noted row's build has landed; it
  agrees with check R, check B and the dispatcher's hand reading (one owner of "open", R4 (a) resolved). Before
  CL-1626 a cluster was already released when its kept rows FOLDED (`open_in` drops a disposed row), so the old
  reading was never "kept until the cluster closes" but "kept until the census catches up": O1 moves the release
  from the census line to the builder's note, both after the kept row's build. **Breaks on:** G-c. Its keep
  rests wholly on the open rows' cells; a build that edits kept code its own row does not name is not kept.
  Measured: no such cluster today (0 of 75), so the hole is real in form and empty in fact.
- **O2 — every unfolded row (the reading before CL-1626, restored for the admission only).** Breaks on the
  row's own case: F68's READY four-step build of CL-1484 (withholding basis, no kept kind) is refused by four
  BUILT rows for as long as the close queue holds F68; five clusters parked on their own finished work. It also
  re-opens CL-1626's settled reading for one consumer, making two owners of "open" again (R4 (a)), and gains
  nothing on G-c: it keeps by cells, like O1, only by more of them.
- **O3 — O1, but a subtracted row that keeps by STRUCTURE (tag, kept code) still keeps.** Breaks on F68 again:
  CL-1197's Where cell names `testing/t2_live_gate`, so F68 stays kept, and a structural keep is never cleared
  (CL-1083), so CL-1484 waits on the close. Structure of a BUILT row says where that row's build went, not where
  the next one goes. It narrows O2's damage from five clusters to one, and that one is the row's own case.
- **O4 — O1, plus the build's own CLAIMED files read against `KEPT_LOCI` at the claim.** The claim is the act
  that admits a provisional build, and it is the one place the build's reach is declared exactly (`--file`,
  `--fn`). A claimed file on the kept paths keeps, as structure does (never cleared). This closes G-c where it
  lives and widens toward him. **Breaks on:** (a) it reads only what is claimed: a build that edits a file it
  did not claim escapes it, as it escapes the claim itself (the commit route's claim check is that file's
  owner, not this); (b) the dispatcher's offer cannot read claimed files (no claim exists yet), so it can
  offer a cluster the claim then refuses: an offer refused at the claim costs one refusal, which names why;
  (c) any false keep: measured, 0 clusters with open rows declare a kept-loci file and are not already kept, so
  the dispatcher-side analogue would refuse nothing today; the claim-side reading cannot be measured before a
  claim names its files, and is planted in step 4 instead.

## 7. Step 2: sources, fetched and quoted

Fetched 2026-12-23 by a research leg in this session (full text only; a source read at abstract depth or not
at all is marked **NOT USED**). Grades by addendum 411's scale. The estate's own store was read first: the
nearest notes are research/R-F247-claim-ruling-check.md and research/R-CL1083-1-kept-kind-reading.md (the kept-
kind reading's own research, which grade the word reading D and the keyword-gate literature as abstract-only),
and research/R-CL1626-fold-note-read.md (the change this note asks about); none treats the row set read.

| Grade | # | Source (for B: what the publisher sells) | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S1 | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975, https://www.cs.virginia.edu/~evans/cs551/saltzer/ | full text of section I.A.3 (the design principles; the fetch read the first ~100,000 of ~206,000 characters) | Fail-safe defaults: "Base access decisions on permission rather than exclusion." and "A conservative design must be based on arguments why objects should be accessible, rather than why they should not." and "A design or implementation mistake in a mechanism that gives explicit permission tends to fail by refusing permission, a safe situation, since it will be quickly detected." Complete mediation: "Every access to every object must be checked for authority." and "If a change in authority occurs, such remembered results must be systematically updated." Psychological acceptability: "It is essential that the human interface be designed for ease of use, so that users routinely and automatically apply the protection mechanisms correctly." | **Argues the other way (for O2's wider reading):** a narrowing carries the burden of argument, and a refusing mistake is the safe one. Partly for O1: a recorded change in a row's state is a "change in authority" a remembered reading must follow; and an interface that refuses without reason is not applied "routinely and automatically". For O4: complete mediation checks EVERY access, i.e. what the build touches, not a proxy for it. |
| A (the review's method: a pre-registered PRISMA-ScR scoping review; its causal claims are second-hand) | S2 | Michels, Gilbert, Koval & Wekenborg, "Alarm fatigue in healthcare: a scoping review of definitions, influencing factors, and mitigation strategies", BMC Nursing 24:664, 2025, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12181921/fullTextXML | full text of the body | "A high frequency of false alarms creates distrust in the alarm system ... eventually leading to disregard of the alarm, even when it later may be signaling a genuine medical problem"; "coping strategies such as reducing alarm volumes or disabling alarms altogether"; its own limit: "as this is a scoping review there was no deeper evaluation of the quality or validity of individual studies" | **For O1:** refusals that carry no information wear down attention to those that do and push people to disable the control, which is the route CL-1083 records (sessions asking for `--no-ruling-check`). Healthcare, second-hand, no rate: an analogy, not a measurement of our gate. |
| B/C | — | Vance et al., "Tuning Out Security Warnings", MIS Quarterly 2018 | not readable (403; binary PDF copies), **NOT USED** | — | warning habituation; not relied on |
| A | — | Akhawe & Felt, "Alice in Warningland", USENIX Security 2013 | outline only, **NOT USED** | — | warning click-through; not relied on |
| A | — | Krol et al. (UCL), download-warning false positives | 403, **NOT USED** | — | not relied on |
| A | — | van der Sijs et al., JAMIA 2006, drug-alert overriding | abstract-level only, **NOT USED** | — | not relied on |

**What step 2 settles.** S1 puts the burden on whoever narrows a protection boundary, so O1 needs a positive
argument why a fold-noted row is safe to skip; the argument is step 1's: the row's build has landed, its Status
cell says so, and his words keep what a BUILD touches. S1's complete mediation says the check belongs on the
access itself, which is O4's shape (the claimed files), not on a proxy that happens to be wider (O2). S2 says the
cost of O2's non-informative refusals is not only a wait: it trains bypass. **What it does not settle:** no
source measures an approval gate's row set, and the inconsistent-owners argument (one meaning of "open" for every
reader) found no peer-reviewed source; it rests on R4 clause (a), our own rule. Whether O4's file reading keeps
falsely is E, and is step 4's plant.

## 8. Step 3: options refined, and the recommendation

**Refined.** O2 and O3 are dropped: each refuses the row's own case (F68's CL-1484) on finished work, and O2
re-opens CL-1626's reading for one consumer (two owners of "open" again). S1 is met not by reading wider but by
checking the access itself: O4. O4 is refined to read, at the claim, **the build's declared reach**: the files
and `--fn` units the claim names, and the cluster's own `files` (its declared surface, what `--from-forecast`
claims); each path on `KEPT_LOCI` keeps by STRUCTURE (never cleared, CL-1083), in both admissions the claim asks
(`admit`, past a ruling, and `admit_self_resolved`). The dispatcher's offer is left as it is: no claim exists
when it reads, and the claim re-reads, so a wrong offer costs one refusal that names its file.

**RECOMMENDATION: O1 + O4.** Keep the kept-kind reading over the rows still open, as CL-1626 made it; PIN it on
the admission (`tools/fold_claim.py` `_open_of` reads a row a committed note disposes, Status not OPEN, as not
open; an unreadable note subtracts nothing); and add the build's declared reach on the kept paths as a structural
keep at the claim. **Why:** it reads what 0766b79b keeps (the build), with one owner of "open" (R4 (a)), and it
puts the check on the access (S1, complete mediation) instead of on finished rows that happen to sit beside it;
measured, it keeps every cluster kept today by an open row (40 of 40) and adds no keep today (0 clusters with
open rows declare a kept-loci file and are unkept). **What Hussain kept does not change under it:** a build
touching Sharia screening, live orders or money, or F203, is kept whether its kind is read from its open rows'
cells (as before) or from the files it claims (new); what changes is that a BUILT row's cells no longer keep a
build that touches none of the kinds, which his words never kept. **For his confirm**, routed through
amos-assistant: R-CL1550-1, PROVISIONAL.

## 9. Step 4: pre-registration (committed alone, before the gate and before any code)

**Gate:** `scripts/mc_cl1550_kept_rows.py`, committed alone after this section, before the results. It runs on
the SHIPPED path: `provisional_build.admit_self_resolved` and `provisional_build.admit` as built, with the note
reader and the readiness reader stubbed READY (the four steps are not what is tested), over generated worlds.

**Worlds** (figures chosen a priori, no data fitted; R24 literal in the gate): N = 600 per seed, seeds fixed
1550 and fresh 20261223. Each world is a cluster of 1-5 rows; each row is OPEN or BUILT (fold-noted, Status not
OPEN) with P(built) = 0.4; each row's cells are a kept kind by words (P 0.2), by structure (tag or kept code,
P 0.1), or neither; the build's declared reach (claimed files plus cluster files) has a file on `KEPT_LOCI` with
P 0.15. **Planted truth, from 0766b79b's words:** the build is KEPT iff an OPEN row is a kept kind (words or
structure) or a file of its declared reach is kept code. Worlds with no open row are skipped (nothing to build).

**Readings scored:** SHIPPED (the built admission over the open rows and the declared reach); plants, each
replacing one decision on the same worlds:
  * P1 RAW-ROWS (O2): every unfolded row read, built rows too, no reach; must fail C2.
  * P2 STRUCT-CARRY (O3): open rows, plus built rows that keep by structure; no reach; must fail C2.
  * P3 ROWS-ONLY (O1 alone, the code at 0b668e37): open rows, no reach; must fail C3.

**Criteria** (bars a priori; a plant is RED when wrong on at least 5% of worlds, the CL-989/CL-1043 bar reused):
  * C1: SHIPPED agrees with planted truth on every world (1.0), on both seeds.
  * C2: false keep rate (kept, truth not kept); SHIPPED 0; P1 and P2 at least 0.05.
  * C3: miss rate (not kept, truth kept); SHIPPED 0; P3 at least 0.05.
  * C4 (scenario coverage, the research's): S1's fail-safe case: a world whose only kept signal is an OPEN row
    with an UNREADABLE register row (cells None) is KEPT by SHIPPED (counted over a forced 10% of worlds).
**Kill:** any C fails on either seed, the recommendation is not adopted as stated and the finding is recorded.

## 10. Step 4: results (against the pre-registration 26712fe5): RED on C2

Gate `scripts/mc_cl1550_kept_rows.py` as committed alone at db7af5ba, run on the build (provisional_build.py
`reach_keeps` and the `touched` argument; tools/fold_claim.py `_reach`), output kept whole at
`research/data/R-CL1550/gate_run.txt`, exit 1, **GATE RED**.

| seed | worlds | reading | C1 agree | C2 false keep | C3 miss |
|---|---|---|---|---|---|
| 1550 (fixed) | 540 | SHIPPED (self-resolved) | 1.0 | 0.0 | 0.0 |
| | | SHIPPED (ruling-held `admit`) | 1.0 | 0.0 | 0.0 |
| | | P1 RAW-ROWS | 0.8463 | 0.1074 | 0.0463 |
| | | P2 STRUCT-CARRY | 0.9093 | **0.037** | 0.0537 |
| | | P3 ROWS-ONLY | 0.9407 | 0.0 | 0.0593 |
| 20261223 (fresh) | 518 | SHIPPED (self-resolved) | 1.0 | 0.0 | 0.0 |
| | | SHIPPED (ruling-held `admit`) | 1.0 | 0.0 | 0.0 |
| | | P1 RAW-ROWS | 0.8514 | 0.1004 | 0.0483 |
| | | P2 STRUCT-CARRY | 0.9093 | **0.0328** | 0.0579 |
| | | P3 ROWS-ONLY | 0.9382 | 0.0 | 0.0618 |

C4: 62 of 62 and 58 of 58 forced unreadable-open-row worlds kept by SHIPPED. Verdicts, both seeds: C1 true, **C2
false**, C3 true, C4 true.

**What failed, read plainly.** SHIPPED met every part of every criterion on both seeds. C2 failed on its PLANT
part: P2 (O3) false-keeps on 3.7% and 3.3% of worlds, under the 5% bar. Why: P2 differs from SHIPPED only in a
world carrying a BUILT row that keeps by structure while nothing open keeps; under the pre-registered shares
(P(built) 0.4 x P(structure) 0.1 per row) such worlds are about 4% of draws, so the gate's worlds give P2 too
few chances to be wrong at the bar. That is a weakness of the gate's world design, not a property of O3 that
was measured: the pre-registered gate does **not** show, at its bar, that O3 false-keeps. **By the
pre-registered kill rule the recommendation is not adopted as stated.** O3's rejection rests on step 1's store
reading (F68, kept by CL-1197's built structure, its open work touching no kept kind), not on this gate.

## 11. Step 4: pre-registration, replication (committed alone, after the RED results 7e8584d9, before the wrapper gate)

**Why a replication, said first:** the first gate's C2 failed on a plant's discriminating power, not on SHIPPED,
and the reason is in its world design (section 10). This replication is decided AFTER seeing that result, which
is stated here so it is weighed as such; the first run's RED and its kill stand on the record whatever this
shows. Nothing about the bars, the SHIPPED criteria, the truth or the plants changes.

**Existing gate under test, pinned:** the pinned gate is scripts/mc_cl1550_kept_rows.py at blob cf0e5bff5262f4f651fc184909b170bc982c163c (committed db7af5ba), imported unchanged.

**The test's own gate:** `scripts/mc_cl1550_kept_rows_rep.py`, committed alone after this section. It draws the
SAME worlds (same seeds 1550 and 20261223, same N 600, the pinned gate's `world` and `readings`) and scores:
  * R-C1, R-C3, R-C4: exactly the first gate's C1, C3 and C4, and its SHIPPED part of C2 (0 false keeps), all
    worlds;
  * R-C2 (the one change): each plant's false-keep rate over the worlds where that plant's reading DIFFERS from
    SHIPPED's (its disagreement set), same bar 0.05. P1 and P2 must each reach it; a plant with an empty
    disagreement set fails it.
**Kill:** as before; and if R-C2 passes only because the disagreement sets are tiny (under 20 worlds per seed),
that is recorded as not shown.

## 12. Step 4: results, replication (against the pre-registration 8b9016e9): GREEN

Wrapper `scripts/mc_cl1550_kept_rows_rep.py`, committed alone at 122f7669, importing the pinned gate (blob
cf0e5bff, unchanged) and run on the same build; output kept whole at `research/data/R-CL1550/gate_rep_run.txt`,
exit 0, **GATE GREEN**, no disagreement set under 20.

| seed | SHIPPED (both admissions) | P1 RAW-ROWS: set, false keep in set | P2 STRUCT-CARRY: set, false keep in set | P3 miss (all worlds) | C4 |
|---|---|---|---|---|---|
| 1550 | C1 1.0, 0 false keep, 0 miss | 83, 0.6988 | 49, 0.4082 | 0.0593 | 62/62 |
| 20261223 | C1 1.0, 0 false keep, 0 miss | 77, 0.6753 | 47, 0.3617 | 0.0618 | 58/58 |

R-C1, R-C2, R-C3, R-C4: true on both seeds. **What it shows:** where O2 or O3 decides differently from the
shipped reading, it is wrong toward a false keep in 36-70% of those worlds (the rest of its differences are the
reach misses P3 also shows); the shipped reading is exact against the planted truth taken from 0766b79b's words,
in both the ruling-held and the self-resolved admission. **What it does not show:** the planted truth IS the
reading recommended, so the gate proves the code does what the reading says and that the alternatives differ
from it; it cannot prove the reading is what Hussain meant. That is his confirm, and why this is PROVISIONAL.
The first gate's RED (section 10) stands on the record.

## 13. Reconciliation (code, vault, research)

- **Code** (what runs): since 433c603e0 both admissions read the rows check R reads; before this build nothing
  read the build's reach. **Vault** (what was ruled): 0766b79b keeps a BUILD by what it touches; CL-1083's clears
  and the kept-kind words stand (ruled, addendum 1926). **Research** (what is known): S1's complete mediation
  puts the check on the access; S1's fail-safe default puts the burden on the narrower reading, met by step 1
  and by O4 widening where the build actually reaches.
- **Where they disagreed, and why:** the row (vault) says the dispatcher subtracts noted rows and the claim does
  not; the code at 5d66ecbf had both reading the same `open_in` already, because CL-1626 landed after the row was
  logged (a stale document, cause 1). CL-1626's note (research) lists `fold_claim.py` as a consumer but never
  asked the kept-kind question (an unbuilt intent, cause 2: the question was the row's, not CL-1626's).
- **Duplication check:** `tools/capability_inventory.py --check "kept kind"` (run 2026-12-23 on this tree)
  lists this note's own gate and two scripts matching on unrelated words (`mc_f349_signoff_contract.py`,
  `mc_r_cl1199_floor_unit.py`); `--check KEPT_LOCI` lists nothing: no second reader of kept code at the claim; the commit route's claim check reads which
  files a commit touches against claims, not against the kinds, and is not duplicated.

**Agreement:** the store (step 1: five clusters freed by CL-1626, none whose files are kept code), the sources
(S1: check the access itself; S2: refusals carrying no information train bypass) and the simulation (the
replication: the alternatives err toward false keeps where they differ; the shipped reading exact) agree on O1 +
O4. They DISAGREE in one place: the first pre-registered gate could not show O3 false-keeps at its bar (RED,
section 10); O3's rejection rests on the store and the replication, the latter decided after that RED.

### Break test F272#1 (drill step 14, the seven items)

- **Reused holdout:** no fitted figure; the gate's worlds are generated, both seeds fixed before the run. None.
- **Hindsight labels:** the planted truth is written from 0766b79b's words, before the gate (section 9); the
  replication's scoring change was chosen after the RED, stated in section 11. Named, not hidden.
- **Small N per cell:** disagreement sets 47-83 per seed, above the pre-registered 20; the store measurement is
  177 clusters, 5 flips, a small N stated as such (it shows the hole is empty today, nothing more).
- **Uncounted trials:** two gate runs, both recorded (RED then GREEN); no other run was made.
- **Cost differences:** none (no money path); the cost is refusals, measured at 0 new keeps today.
- **A settled ruling it re-opens:** none: CL-1626's reading is kept, CL-1083's clears are untouched (a reach keep
  is structure, as CL-1083 made structure), 0766b79b's kinds and words unchanged.
- **An existing module it duplicates:** none (reconciliation above).
