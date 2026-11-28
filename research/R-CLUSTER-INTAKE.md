# R-CLUSTER-INTAKE — how faults are grouped into clusters, researched, break-tested and corrected (2026-10-08)

**Asked by Hussain:** *"can you double check thoroughly fault by fault to understand if the way we are
making clusters is even correct research and confirm"*, then *"can you fix it here? no point of putting it
through the cluster loop we know is broken"*, under the standing method (graded research, reconcile code /
vault / research, break-test, Monte Carlo, only then implement).

## 1. The question and the three sources

| Source | What it says |
|---|---|
| **Vault (intended)** | `05-build/fault-build-order.md` station 2: *"CLUSTER by mechanism — the Where cell's owner module + the gap the row"* names. |
| **Code (what runs)** | `fault_intake.propose_clusters`: *"Raw overlap of basenames"*; the logger picks; `fold_clusters --check` failed any partly-folded cluster (*"drop those rows from the cluster, or fold the rest"*). |
| **Research (what works)** | below, graded. |

**Why they disagreed:** the intent was right and never enforced. The tool used the signal for SCHEDULING
(shared files) to decide MEMBERSHIP, and a check written before CL-159 (when a window was handed every row
of a cluster) went on forcing late siblings into new clusters after CL-159 made windows hand open rows only.

## 2. Sources, graded

| Grade | Source | Read | Load-bearing finding |
|---|---|---|---|
| A | Andersson & Runeson, *A replicated quantitative analysis of fault distributions*, IEEE TSE 2007 | abstract | the replication of Fenton & Ohlsson: *"a small number of modules contain a majority of the faults"* — a module-only key gives a few huge clusters and many singletons |
| A | Runeson, Alexandersson & Nyholm, ICSE 2007 (duplicate detection) | abstract | *"about 2/3 of the duplicates can possibly be found"* by a tool; the design is suggest-then-human-decide |
| A | Beyer et al. 2021 (partial fixes, across seven cited studies) | intro | many fixes *"did not actually fix the bug"* — the outcome to measure is a later fault on an already-closed mechanism |
| A1 | Chillarege et al., *Orthogonal Defect Classification*, IEEE TSE 1992 | full text | the defect type *"is implied by the eventual correction"* — mechanism is a property of the FIX, confirmable at diagnosis |
| A1 | Cataldo et al., CSCW 2006 | full text | file co-change defines COORDINATION requirements, not shared cause |
| A1 | Kasi & Sarma, *Cassandra*, ICSE 2013 | full text | conflicting tasks are SCHEDULED apart (*"appropriately schedule[s] them"*), not merged |
| A1 | Herzig & Zeller, MSR 2013 | abstract + intro | *"up to 15% of all bug fixes"* are tangled — one commit per fault |
| A1 | Wang et al., ICSE 2008 | abstract + method | execution behaviour beats text for duplicates (*"67%-93%"* vs *"43%-72%"*) — the failing invariant is the signal |
| B | Card, NDIA slides 2005 — **Q-Labs sells CMMI consulting** | full | *"Systematic problems are those that repeat"* |
| B/C | Innolution glossary on Reinertsen's U-curve — **sells Scrum training** | page | batch size has a *"flat bottom"*; no number |

**CITED AND NOT QUOTED (shape nothing):** Mays et al. 1990; Card 1998; Fenton & Ohlsson 2000 original;
Gall 1998; Zimmermann 2004; Cataldo 2008; Park et al. 2012; Reinertsen 2009 itself.

**The counter-argument read:** small batches / single-item flow (Reinertsen, B) and tangling (Herzig, A1)
— grouping delays a ready fix and mixes changes. It changes the rule: a cluster is a DIAGNOSIS and CONTEXT
unit, not a release unit; each fix ships when ready; on doubt, open new.

## 3. The fault-by-fault audit (measured, a model reader with hindsight)

`artifacts/cluster_intake_2026-10-08/fault_by_fault_audit.md`, one line per fault, 135 faults in 57
clusters: **79 SAME mechanism, 48 PARTIAL, 8 WRONG CLUSTER** (CL-16, 64, 86, 94, 115, 149, 160, 165). Only
F03, F06, F09, F16, F46, F50 are clean; F18, F21, F22, F23 are topic labels. 10 of the 20 single-fault
clusters folded by 2026-10-08 left a same-mechanism sibling open elsewhere, and CL-160's own note says it was
not joined to F21 *"because adding a row to a partly-folded cluster is what tools/fold_clusters.py --check
reports as handing a window closed rows"*.

## 4. Break-test and Monte Carlo (`scripts/mc_cluster_intake.py`, seed 20261008, 60 worlds per cell)

Planted truth: 40 mechanisms, Pareto-skewed faults and modules, a hub file in 30% of Where cells, intake
labels wrong with probability e (owner e/2), clusters folding over time.

| e | policy | recall | precision | stranded | singleton |
|---|---|---|---|---|---|
| 0.0 | P0 today (filename overlap + PARTLY FOLDED refusal) | 0.124 | 0.286 | 1.000 | 0.892 |
| 0.0 | P1 research (join on owner + mechanism; folded clusters accept rows) | 1.000 | 0.886 | 0.000 | 0.238 |
| 0.0 | P2I + hub-weighted auto-join | 0.987 | 0.640 | 0.017 | 0.160 |
| 0.0 | P2D + automatic diagnosis re-merge | 1.000 | 0.886 | 0.000 | 0.238 |
| 0.2 | P1 | 0.572 | 0.825 | 0.475 | 0.535 |
| 0.4 | P1 | 0.288 | 0.730 | 0.660 | 0.579 |

Plants: **shuffle** (labels carry nothing) — P1 recall 0.005, RED as it must be: the rule is only as good as
its labels. **hub** (every fault cites the hub) — P0 recall 0.071, P1 unaffected 1.000.

**My proposed improvement was overturned:** the hub-weighted auto-join (P2I) costs precision 0.886 → 0.640
because hot modules own many mechanisms; the automatic diagnosis re-merge (P2D) adds nothing. Both DROPPED.

**Real-data checks, measured on the live register (2026-10-08):** scored against the audit's grouping on 125
faults — today's clusters recall 0.496 / precision 0.700; (first Where path, benchmark K-class) recall 0.035
/ precision 0.615; first path only 0.150 / 0.233; K-class only 0.155 / 0.057. **No label the estate already
records carries the mechanism** — K-classes are symptoms, the first path is not the owner. Proposer, leave-one
-out on 104 faults: raw basename overlap top-1 0.596 / top-3 0.750; hub-weighted 0.606 / 0.769 — one fault,
noise; not adopted.

## 5. Checked before adopting

- **Reused holdout:** the audit's labels were used only to EVALUATE (four keys, two proposers — six trials,
  counted), never to tune a parameter.
- **Hindsight labels:** the audit is one model reader with hindsight — it is evidence about the shape of the
  problem, not ground truth; it is NOT used to re-map existing clusters (section 6).
- **Small N:** 125 / 104 real faults; the MC carries the policy comparison.
- **Uncounted trials:** P0, P1, P2, P2I, P2D, two plants — all reported.
- **Settled ruling re-opened:** none; HC-39d (*"no tool edits"* the register) is untouched — the door still
  writes only what its invoker chose.
- **Existing module duplicated:** none — the K-class taxonomy was tried as the mechanism label and measured
  unfit, so no second taxonomy is built; `waves()` already schedules by file overlap.

## 6. What was built, and what was decided against

**Built:** (1) **CL-166** — `fold_clusters --check` reports a partly-folded cluster as open work and no
longer fails it; a window is handed `open_in` rows only (CL-159). (2) **The intake rule** in
`adaptive_apex/governance/fault_intake.py` + `tools/log_fault.py`: a draft names its `owner_module` FIRST in
Where (the label the mechanism rule needs, in a cell every reader parses — no register column added); a new
cluster while the door proposed existing ones needs a `not_joined` reason per key, written into the new
cluster's note. Pinned by `tests/test_cluster_intake_rules.py`.

**Decided against, with the reason:** an automatic mechanism matcher (no reliable labels exist yet — the
shuffle plant and the real-data check agree); hub weighting (no gain); automatic diagnosis re-merge (no
gain); **bulk re-mapping the existing clusters from the audit** — single-rater hindsight labels whose
agreement with today's map is 0.5, applied while a wave runs, would trade a known fault for an unmeasured
one. The audit's merge list stays on record for a second, independent reading between waves.

**Pre-registered (E):** missed-join rate (a singleton whose owner_module + mechanism matches another open
cluster), supplementary rate (a new fault on a closed cluster's mechanism), parallel-conflict rate — measured
once owner_module labels accumulate.

**Agreement:** the three legs agree. The research says membership by mechanism and scheduling by file
overlap; the simulation measured filename-overlap joining at recall 0.12 with every late sibling stranded,
and the mechanism rule at recall 1.0 when labels are right; the code record shows the partly-folded refusal
stranding siblings (10 of 20) — and all three agree the binding constraint is the LABEL, which is why the build
adds the label and the reason rather than a matcher.
