# R-CL1665 — the CL-472 gate's V5 read the pre-fold resolver's misattributions as truth

Session A9, 2026-12-24, cluster F104-NO-BACKUP, row CL-1665 (logged by A5
from release r20261223-7f9cd1f, vault f14510f3). Measured at worktree
wt-A9 synced to 24806de25. Evidence files under `research/data/R-CL1665/`.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/mc_cl472_store_name_resolution.py`
`live_check` (V5) reads RED: the release stamp's tail ends
`plant P5: {...} -> RED (fires)` with the gate's verdict `RED: V5 live`, rc 1
in 324 s (`RELEASE.json` of r20261223-7f9cd1f, `gate.mc_gates.results`).
F214's close F214-20261201T020015Z-376 lists it "RED at base and head; NO
fault row names it" (`data/governance/close_runs/F214-20261201T020015Z-376-run1.txt`
line 701). A2's CL-1507 commit (d5e36dc9d) recorded the same gate "GREEN".

1. **Own cached data.** The gate run in this worktree on HEAD:
   `V5 live: ambiguous=none; attributions lost vs pre-fold=none`, GREEN
   (`gate_on_head.txt`). The release tree cannot rerun it: it is not a git
   repository and `pre_fold()` fails with `fatal: not a git repository`
   (`gate_in_release_r20261223-7f9cd1f.txt`). The two verdicts on one code
   are a contradiction between two owners (clause a): that is the finding.
2. **The failing thing's own docstring.** V5: *"the three standing loops
   derive with no ambiguous name, and no attribution the pre-fold resolver
   made on the live tree is lost."* It names the LIVE tree, but `REPO` is
   the script's own tree, and `discover_stores(REPO)` reads that tree's
   `data/`.
3. **Provenance and its scope.** A close runs in `handoff_check.HeadWorktree`,
   whose `data/` and `artifacts/` are junctions onto the live tree
   (`release.JUNCTIONS = ("data", "artifacts")`); a release's `data/` is a
   junction too (`live_root.py` docstring). A session worktree carries only
   tracked `data/`. So the gate's V5 is scoped to whichever `data/` it runs
   over, and only close and release runs read the live stores.
5. **The store that records what happened.** HEAD's code over the LIVE
   stores (`v5_head_code_on_live_stores.txt`, 1,956 stores, 6 duplicate
   basenames): ambiguous none in all three loops; LOST:
   - `data/aux/breadth_pit/vintages.jsonl` from `adaptive_apex/data_vendors/aux_feeds.py` (creation, tester, fabric)
   - `data/aux/breadth_pit/L.json` from `adaptive_apex/reporting/l_emitter.py` (creation, tester)

   Read against the files: `data/aux/breadth_pit/L.json` is ticker L's
   price file, among 823 entries in that folder (`{"2010-01-04": 34.0899, ...`); l_emitter writes
   the charter's `state/L.json` (`os.path.join(CHARTER_ROOT, "state",
   "L.json")`, line 2285). aux_feeds names `VINTAGES = os.path.join(DIR,
   "vintages.jsonl")` with `DIR = os.path.join("data", "aux")` (lines
   85-86), that is `data/aux/vintages.jsonl`; the breadth_pit vintages are
   `breadth_pit_feed`'s own (`VINTAGES = "vintages.jsonl"`, line 88).
   The pre-fold resolver (b2eace58, line 213) matched by
   `r.endswith(c) or c.endswith(r)` over one-part chains, so both were its
   misattributions. The shipped resolver dropping them is correct.

**Step that answered: 5.** The defect claim survives, moved: the resolver is
right; the GATE's V5 is wrong in two ways.

## 2. Differential

- **G1: the resolver loses a true attribution on the live tree.** Predicts a
  lost pair whose store the naming file really reads. Refuted by step 5:
  both lost pairs are files naming a different path.
- **G2: V5 treats the pre-fold resolver as ground truth.** Predicts that
  every "lost" pair is a basename-only pre-fold match against a store of the
  same name in another directory. Confirmed for both pairs.
- **G3: V5's verdict depends on the tree it runs in.** Predicts GREEN where
  `data/` is tracked-only and RED where it is the live tree. Confirmed: the
  worktree's GREEN, the close's and release's RED, A2's GREEN in wt-A2.

**A limit, stated (R4 clause b).** Which pair turned the gate RED FIRST is not
on record. The live folder `data/aux/breadth_pit/` reads created 2026-12-08
16:45Z (`os.stat` creation time), after F214's close of 2026-12-01 was
already RED, and every stored tail is cut before the V5 note. So the
2026-12-01 red may have had a different pair, and these two are only the
pairs on the live tree TODAY. The amended V5 classifies any pair by the same
rule and prints it, so a different pair, past or future, is named rather
than inferred.

G2 and G3 are both true and independent: fixing G2 alone would leave a
worktree run vacuous on the live shape; fixing G3 alone would make every run
RED.

## 3. Gap (R3)

**Missing:** V5 has no way to tell a pre-fold attribution the shipped
resolver CORRECTED from one it LOST, and it reads the stores of whatever tree
it runs in, not the live tree it names. **Today, in its absence:** the gate
is RED in every close and release that selects it (a standing red carried as
UNKNOWN "older than the fold", which F104's own close would have hit), and
GREEN in every worktree, so no session's run could see the red.

**What the mechanism does that the check does not require.** It names each
correction (store and file) on the gate's output, so a reader can audit
every excused pair rather than accept a count. It reads the live tree through
the estate's one resolver (`live_root`), so a worktree run is as strict as a
close run. Two new plants (P6, P7) prove a real loss still reads RED.

## 4. Classification

A health gate's own invariant, amended by the route its pre-registration
names ("any change after it is recorded in
research/R-CL472-store-basename-resolution.md section 6 with its reason";
AMENDMENTS 1 and 2 were made the same way). No money, venue order,
universe, compliance, §51 or §46.3 amendment, append-only rewrite, external
send, or new number in a decision path. **PROVISIONAL in the W6 report:**
an invariant whose RED is turned GREEN by changing the invariant is exactly
what R3's "nothing about the check may be changed to accommodate the build"
guards against. It is not that here: there is no build, and the excused pairs
are named, not counted. Hussain may still want to see it, so it is surfaced.

## 5. Pre-mortem

*Assume this failed in a month: why?*
- **The correction rule excuses a real loss.** A file that names a store
  bare while also carrying an unrelated directory chain that fits a sibling
  store would read as corrected. Guard: rule (b) needs a second store of the
  basename, a directory chain fitting it, and NO directory chain fitting
  this one; every excused pair is printed; P6 and P7 prove a dropped chain
  attribution and a parser that loses chains read RED.
- **`live_root` answers wrong in some tree.** A non-git export with no stamp
  answers itself (its own `data/`), the old behaviour. A stamp with no
  `live_root` raises ValueError, which is caught back to `REPO`.
- **The gate times out.** The added V5 plant runs cost two more closures over
  the live stores; measured below against the 900 s budget.

## 6. Research, graded

No external source was read for this build. Nothing in the literature decides
whether a parser's attribution is right; the files themselves decide it (step
5). The tree resolution rests on `live_root`, whose own docstring cites the git
documentation. That documentation was not re-read this session, so it is
listed and NOT USED (a source is never carried over unread).

**Graded leg: none read in full**

| Grade | # | Source | Used |
|---|---|---|---|
| A | S1 | git-worktree(1), "DETAILS" (a linked worktree's `.git` file names its gitdir, whose `commondir` is the main tree's), cited by `adaptive_apex/governance/live_root.py` `main_tree_of` | NOT USED here (not re-read this session); `live_root` is reused as built and tested under F119 / CL-428 |
| D | S2 | `research/R-CL472-store-basename-resolution.md` §5-§7 (our own) | V5 was GREEN on the live tree of 2026-11-03; "zero lost" measured that day's stores and placed no bound on later ones |
| D | S3 | `research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §1.2 (our own) | A session worktree carries no link onto the live stores, which is why its V5 read tracked `data/` only |

**The source that argues the other way** is the gate's own pre-registration,
which treats "no attribution lost" as absolute. It argues the amendment
loosens V5. The answer is in §4 and §9: no pair is excused without positive
evidence against it, each excused pair is named, and P6 and P7 prove that a
real loss still reads RED.

**Simulation leg (planted run):** tests/test_cl1665_v5_lost_attributions.py

## 7. Reconciliation

Code: the shipped resolver drops the two pairs, correctly. Vault: CL-1665's
row reads them as a possible resolver defect ("which loop and which name is
not on record") because the stored tail was cut before the V5 note. Research:
the CL-472 note measured "zero lost" on a live tree without these stores.
They disagree because of a **stale measurement** (the live stores changed)
and an **unbuilt intent** (V5's docstring says the live tree; its code read
its own tree).

## 8. Own measurement and the gate

Measured on this tree (24806de25 plus the amendment) against the live stores,
derived from data: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data`,
1,956 stores. The numbers are in §10.

## 9. Break-test (pre-adoption)

- reused holdout / hindsight labels / small N / uncounted trials / cost
  differences: not applicable (a deterministic static analysis, no figure).
- a settled ruling it re-opens: none. CL-472's resolver is unchanged.
- an existing module it duplicates: none. It reuses `live_root`,
  `path_literals`, `path_ends_with` and `STORE_SUFFIXES`.
- the amendment's own break: a plant that drops a TRUE attribution (P6) and
  one whose parser loses the chain (P7) must read RED on V5, on the live
  tree and on fixtures (`tests/test_cl1665_v5_lost_attributions.py`).

## 10. Results

| Run | V5 | Verdict | Seconds |
|---|---|---|---|
| HEAD gate, worktree `data/` (`gate_on_head.txt`) | lost none (wrong tree) | GREEN | — |
| HEAD code, live stores (`v5_head_code_on_live_stores.txt`) | 2 pairs lost, both pre-fold misattributions | RED (as the release) | — |
| Amended gate, live stores (`gate_after_amendment3.txt`) | lost none; corrected: L.json from l_emitter, breadth_pit vintages from aux_feeds | GREEN | 350 |

The amended run also reads V1-V4, V6 and V7 as before, P1-P5 RED, and the
new V5 plants RED: P6 loses chain-resolved pairs (for example
`data/alerts/ask_plants.jsonl` from `adaptive_apex/alerts/ask.py`), and P7
turns bare names ambiguous and loses pairs. The first amended run took 553 s
before the live reading was shared across the three V5 passes (`_LIVE`);
350 s after, against the 900 s budget (the old gate's release run took 324 s).

Plants: `tests/test_cl1665_v5_lost_attributions.py`, 8 tests: 8 RED against
HEAD's gate (`plants_on_head_24806de2.txt`) and 8 pass after. Six are the
plant/twin pairs (correction vs loss, P6, P7, a bare name, a bare duplicate
with no directory evidence, the l_emitter shape), one is the live-root read,
and one is the green twin.

**Agreement:** code (the shipped resolver drops both pairs), the files
themselves (each names a different path) and the measurement (live RED by
exactly those two pairs, GREEN after) agree that the resolver is right and
V5 was wrong. They DISAGREE on one point that stays open: which pair turned
the gate RED on 2026-12-01 is not recoverable (§2, the limit).
