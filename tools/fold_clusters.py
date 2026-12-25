"""THE WHOLE FAULT LOG, CLUSTERED — for PARALLEL sessions, not a serial queue.

Ruled by Hussain 2026-10-06: *"I dont wanna do L10,L11,L12 in series form. I
need the clusters made for the whole fault log so i can have multiple sessions
building simultaneously and compounding the build."*

L01-L09 were folded one cluster per session, each session re-doing station 2
over the whole log to pick its next one. This tool does station 2 and station 3
ONCE, for every remaining row, and then answers the question a serial queue
never had to: **which clusters may run AT THE SAME TIME.**

WHY A TOOL AND NOT A DOCUMENT
==============================
A hand-written list of 88 rows in 24 clusters is a restatement of the register,
and a restatement drifts — which is R-002, the defect this whole programme
exists to fix. So the MAP is the only thing written down (it is judgement, and
cannot be derived), and everything else is COMPUTED from the live register:
coverage, conflicts, waves, readiness. `--check` fails when a fault is logged
and not clustered, the same ratchet `CL_DISPOSITION` has.

**THE MAP IS JUDGEMENT AND IS NOT A RULING.** It is one reading of the log by
the L09 session, written to be argued with. A cluster that turns out to be two
mechanisms is a re-clustering, not a failure — say so in the addendum and move
the rows.

WHAT ACTUALLY LIMITS PARALLELISM — measured, not assumed
=========================================================
Not the clustering. **The shared write set.** Every fold, whatever its
mechanism, writes the same four places:

    MILESTONE_LEDGER.md                       (an addendum)
    vault 05-build/open-items.md              (a Seq row, a fault row's note)
    adaptive_apex/governance/id_registry.py   (CL_DISPOSITION)
    tests/test_one_register.py                (the two ratchets)

Those are SERIALISATION POINTS, and they are the reason three concurrent
sessions on 2026-10-06 produced a false attribution, a baseline that was not
one, and six test failures nobody could assign at first. `SHARED_WRITES` names
them and `--protocol` prints the rules that make them survivable. A cluster's
own `files` are its EXCLUSIVE claim; the shared four are everyone's and are
taken in a different way.

`scripts/loop_background.py` is the second bottleneck and is NOT shared-by-
necessity: it is a 1,496-line `main()` (CL-19) that eight clusters must touch.
That is why `F19-LOOP-MAIN-REFACTOR` exists, why it is marked `alone`, and why
the waves put it where they do.
"""

from __future__ import annotations

import argparse
import contextlib
import contextvars
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


#: Written by EVERY fold, so they can never be a cluster's exclusive claim.
#: Handled by `--protocol`, not by the conflict graph: excluding them is what
#: lets the graph say anything useful at all.
SHARED_WRITES = (
    "MILESTONE_LEDGER.md",
    "vault:05-build/open-items.md",
    "adaptive_apex/governance/id_registry.py",
    "tests/test_one_register.py",
    "vault:05-build/fault-build-order.md",
)


@dataclass(frozen=True)
class Cluster:
    """One mechanism: an owner surface plus the gap its rows name."""

    key: str
    mechanism: str
    rows: tuple
    #: The cluster's EXCLUSIVE write claim. Two clusters sharing any entry
    #: cannot run at the same time. Shared-by-necessity files are excluded by
    #: construction — they are in `SHARED_WRITES`.
    files: tuple
    #: 1 = on the money path or the binding constraint; 2 = frees another
    #: cluster, or undetectable by the health estate; 3 = everything else.
    tier: int
    #: Cluster keys that must land first, and WHY in one line.
    after: tuple = ()
    #: True where the cluster cannot share the tree with any other, stated.
    alone: bool = False
    note: str = ""
    #: **CL-505.** The rows `mechanism` was WRITTEN FOR — the rows the cluster
    #: held when the mechanism text was written, which is when the cluster was
    #: formed: the door joins later rows by appending to `rows` and leaves the
    #: text as it was, by design (CL-166). Backfilled for every cluster from
    #: this file's own git history on 2026-11-04 (no mechanism text had been
    #: rewritten in any of 130 clusters); the door writes it for every new
    #: cluster. Whoever REWRITES a mechanism rewrites this with it, to the rows
    #: the new text describes. Read by `mechanism_reading`, never by a gate:
    #: whether a joined row shares the mechanism is a person's reading, and
    #: the views print each open row's own fault so that person can make it.
    founded_on: tuple = ()


CLUSTERS = (
    # ---------------- the judge and its gates -------------------------
    Cluster(
        key="F01-JUDGE-VALIDATION-SET",
        mechanism="`research/judge.py` + the judge call site — four "
                  "overfitting validators are BUILT, TESTED and called by "
                  "nothing, and the judge's own split is a fixed 75/25 where "
                  "a rolling held-out window is ruled",
        rows=("25", "26", "27", "28", "29", "140", "141", "191", "192", "193", "476", "715", "719", "721", "775", "977", "988", "1294", "1670", "1671", "1672", "1673", "1681", "1682", "1685", "1686", "1688"),
        founded_on=("25", "26", "27", "28", "29"),
        files=("adaptive_apex/research/pbo.py",
               "adaptive_apex/research/monte_carlo.py",
               "adaptive_apex/research/walk_forward.py",
               "adaptive_apex/research/judge.py",
               "scripts/run_specifications.py"),
        tier=1,
        note="The K03 BUILT-NOT-CALLED family at its highest concentration. "
             "Verdict-moving: these are the gates that would catch an "
             "overfit, and nothing runs them. Needs a shadow design so "
             "turning them on does not silently re-judge the existing book.",
    ),
    Cluster(
        key="F90-METAL-CLASS-BY-SUFFIX",
        mechanism="`testing/asset_access.py` `class_from_suffix` — the vendor spelling `.FOREX` is read as the asset class, so the universe's spot metals are priced and screened as currencies wherever no schedule overrides the parse",
        rows=("301", "352", "1364", "1512"),
        founded_on=("301",),
        files=("adaptive_apex/testing/asset_access.py", "config/instrument_universe.yaml"),
        tier=3,
        note="found by F12 registering XAUUSD.FOREX with asset_class commodity; the other three metals are the open part",
    ),
    Cluster(
        key="F02-GATES-THAT-CANNOT-FAIL",
        mechanism="`research/robustness_gate.py` + `drawdown_limit.py` — "
                  "doors whose own record shows they have never come out the "
                  "other way, and a creation score that is recorded and never "
                  "compared to anything",
        rows=("01", "02", "03", "13", "65", "128", "165", "172", "396", "408", "409", "430", "435", "79", "1140", "1163", "1258", "1271", "1485", "1487", "1492", "1493"),
        founded_on=("01", "02", "03", "13", "65"),
        files=("adaptive_apex/research/robustness_gate.py",
               "adaptive_apex/research/drawdown_limit.py",
               "adaptive_apex/research/creation_score.py",
               "scripts/mc_discrimination.py"),
        tier=1,
        note="K01 GATE-CANNOT-REJECT. CL-13 and CL-65 carry the measured "
             "discrimination, so the cluster already has its own evidence "
             "leg. CL-20 is the HEALTH half of the same finding and is "
             "deliberately in F20 — the gap there is a checker that cannot "
             "see this, which is a different mechanism.",
    ),
    Cluster(
        key="F03-DATA-GATE-GATES-NOTHING",
        mechanism="`research/data_gate.py` — the gate as built admits "
                  "everything (its `tradeable` input is a class constant, not "
                  "eligibility), 53 instruments carry a splice-seam waiver "
                  "whose own consequence voids every statistic over the seam, "
                  "no per-strategy depth requirement is composed, and the "
                  "four ruled shortfall remedies exist as a string tuple "
                  "nothing reads",
        rows=("39", "40", "41", "54", "308", "415", "814", "846", "847", "850", "854", "903", "941", "948", "962", "970", "997", "1026", "1171", "1483", "1506"),
        founded_on=("39", "40", "41", "54"),
        files=("adaptive_apex/research/data_gate.py",
               "adaptive_apex/compliance/shortlist.py",
               "data/loop_state/bg_data_gate.json"),
        tier=1,
        note="Blocks the oscillator shape's volume requirement in L09's "
             "core (addendum 492: volume is a HARD fail, never a waiver), so "
             "this frees per-shape screening work.",
    ),
    # ---------------- the shape vocabulary and the spawn --------------
    Cluster(
        key="F04-SHAPE-MAP-COVERAGE",
        mechanism="`research/shape_family_map.py` + the loop's `EFFECTS` — "
                  "ten of sixteen families are outside the map (so their KC4 "
                  "trials and frozen F19 bindings are unfiled), sixteen "
                  "families trade six shapes, three of eight published "
                  "effects can never spawn, and four implemented non-price "
                  "families are unreachable from the hunt",
        rows=("11", "23", "30", "31", "44", "254", "473", "570", "571", "1176", "1177", "1178", "1565", "1568"),
        founded_on=("11", "23", "30", "31", "44"),
        files=("adaptive_apex/research/shape_family_map.py",
               "adaptive_apex/research/known_knowns.py"),
        tier=1,
        note="THE STRUCTURAL CAUSE of 4.4 effective bets out of 16 (CL-31). "
             "It is also what L09's `SHAPE_STATISTIC` is keyed on, so every "
             "per-shape screen depends on this vocabulary being right. "
             "Highest leverage in the log on that count.",
    ),
    Cluster(
        key="F05-SPAWN-ROUTE-AND-EDGE-MAP",
        mechanism="`research/spawn.py` — nine of ten designed creation routes "
                  "cannot reach `spawn()`, a strategy carries no route id so "
                  "nothing can fold performance by how it was born, "
                  "`edge_map` arrives as the constant `\"flat\"`, and "
                  "\"mechanism\" means two different things across the estate "
                  "with the glossary defining neither",
        rows=("42", "43", "47", "56", "143", "310", "80", "1090"),
        founded_on=("42", "43", "47", "56"),
        files=("adaptive_apex/research/spawn.py",
               "adaptive_apex/research/family_mechanism.py",
               "adaptive_apex/governance/hypothesis_registry.py"),
        tier=2,
        note="CL-47 is a VOCABULARY fault and wants settling before the "
             "others build on the word.",
    ),
    Cluster(
        key="F06-TRIAL-REGISTRY-BLANK-SLOTS",
        mechanism="`research/trial_registry.py` — two declared slots that no "
                  "writer has ever filled: `Trial.regime_label` (the spec's "
                  "own join point, left blank) and `Trial.cluster_id`",
        rows=("55", "78", "200", "738", "758", "766", "1469", "1479", "1498"),
        founded_on=("55", "78"),
        files=("adaptive_apex/research/trial_registry.py",
               "adaptive_apex/reporting/scorecard_writer.py"),
        tier=2,
        note="K16 SLOT-NEVER-FILLED, twice, in one module. Small and clean — "
             "a good first cluster for a session new to the drill.",
    ),
    # ---------------- the hunt, on top of L09 -------------------------
    Cluster(
        key="F07-HUNT-ALLOCATOR-LEARNER",
        mechanism="`research/hunt_allocation.py` — the learner's return path "
                  "is unplugged and the one plugged-in learner is fed a zero, "
                  "`tier_budget` allocates nothing (the ruled 50/35/15 is "
                  "reported per arm and never applied), the arm key keeps a "
                  "vendor suffix so some arms can never be queued, and the "
                  "only instrument-to-family link that exists is inert",
        rows=("24", "48", "53", "82", "475", "488"),
        founded_on=("24", "48", "53", "82"),
        files=("adaptive_apex/research/hunt_allocation.py",
               "adaptive_apex/research/spawn_priors.py",
               "adaptive_apex/research/tier_budget.py",
               "data/loop_state/hunt_arm_rates_measured.json"),
        tier=2,
    ),
    Cluster(
        key="F08-HUNT-BY-SHAPE",
        mechanism="`research/edge_screen.py` + L09's `screen_core` — there is "
                  "no HUNT: edge is found by a fixed sweep with no budget, no "
                  "prior and no cost gate per shape; the unknown-unknown tier "
                  "is unbuilt and its zero deadlocks the tier re-ruling; no "
                  "mechanism proposer exists so a UU lead has no path to a "
                  "stated mechanism; and a screen's trial id is keyed on the "
                  "SHAPE so 10 of 16 effects inherit another rule's verdict",
        rows=("21", "34", "77", "113", "189", "190", "219", "249", "269", "22", "76", "975", "1064", "1394", "1555"),
        founded_on=("21", "34", "77", "113"),
        files=("adaptive_apex/research/edge_screen.py",
               "adaptive_apex/research/screen_core.py"),
        tier=1,
        after=("L09 — the screening core it is built on (addendum 609, DONE)",),
        note="CL-77 declares TWO rulings and is UNPARSEABLE by tooling — "
             "read it by hand. Its decay model is already RATIFIED (addendum "
             "513) and its prior rule SELF-RESOLVED (495), so the rulings "
             "are mostly discharged. CL-113 is measured and classed K08.",
    ),
    # ---------------- the loop's own record and cost ------------------
    Cluster(
        key="F09-LOOP-RECORD-UNTIMED",
        mechanism="`scripts/loop_background.py` + `data/loop_state/` — the "
                  "loop's own logs are untimed prose, so the record cannot "
                  "say WHEN, WHICH or WHY; the judged row persists no "
                  "performance profile, so the moments and durations the "
                  "gates need are recomputed or absent; and the judged-row "
                  "files are not the full judgement record (29 held-out "
                  "batches were never resolved)",
        rows=("49", "69", "87", "502", "827"),
        founded_on=("49", "69", "87"),
        files=("data/loop_state/bg_progress.jsonl",
               "data/loop_state/bg_failures.jsonl",
               "data/loop_state/bg_passes.jsonl",
               "scripts/measure_strategy_metrics.py"),
        tier=2,
        note="Every other cluster's evidence leg reads these stores, so "
             "fixing the record first makes nine other clusters cheaper to "
             "verify. Strong candidate for an early wave.",
    ),
    Cluster(
        key="F10-LOOP-COST-INPUT",
        mechanism="the loop's cost input — the judge admits instruments the "
                  "cost registry cannot price, the loop's cost figure is "
                  "wrong in BOTH directions, the toll gate's bar is "
                  "break-even rather than edge, and `r_volume_spike` charges "
                  "cost on every bar of its hold rather than per trip",
        rows=("06", "09", "14", "17", "152", "198", "207", "216", "217", "222", "223", "224", "229", "284", "306", "311", "329", "433", "439", "440", "442", "443", "455", "456", "491", "503", "506", "529", "531", "553", "561", "802", "839", "845", "913", "1005", "1006", "1061", "1080", "1155", "1460"),
        founded_on=("06", "09", "14", "17"),
        files=("config/hunt_config.yaml",
               "adaptive_apex/execution/cost_registry.py",
               "scripts/run_specifications.py"),
        tier=1,
        note="READ-MOSTLY on the registry: it is bitemporal and fail-closed "
             "by ruling, and the fx track owns its schedules. Coordinate "
             "before touching `cost_registry.py` — prefer fixing the CALLER.",
    ),
    # ---------------- stations that are skipped ----------------------
    Cluster(
        key="F11-REGIME-MODULES-UNREACHED",
        mechanism="`runtime/regime_exit.py`, `runtime/regime_forecast.py` and "
                  "`research/regime_weight_test.py` — one passed its own gate "
                  "and reaches no consumer, one FAILED and the file does not "
                  "say so, and R-CL-09's station between the ensemble and the "
                  "judge is skipped",
        rows=("04", "05", "52", "725", "782", "1195", "1370", "1371"),
        founded_on=("04", "05", "52"),
        files=("adaptive_apex/runtime/regime_exit.py",
               "adaptive_apex/runtime/regime_forecast.py",
               "adaptive_apex/research/regime_weight_test.py"),
        tier=3,
        note="CL-05 is the one to read first: a module that failed and whose "
             "file does not say so is a DOCUMENT fault as much as a code one.",
    ),
    Cluster(
        key="F12-ENSEMBLE-STATION",
        mechanism="`research/spec_ensemble.py` — the ensemble station is "
                  "skipped, so the judge sees the book's single point rather "
                  "than the family's average; and experiment E1 was never "
                  "run, where the pooled fit wins and today's cited defaults "
                  "come LAST",
        rows=("45", "51", "326", "361", "362", "559", "783"),
        founded_on=("45", "51"),
        files=("adaptive_apex/research/spec_ensemble.py",
               "amos_creation_loop_v21.yaml"),
        tier=2,
    ),
    Cluster(
        key="F13-BREADTH-AND-THEME",
        mechanism="`research/trial_clustering.py` + the mandate — nominal "
                  "breadth is 3.6x effective, no theme taxonomy exists so the "
                  "estate cannot say which return sources it captures, theme "
                  "reachability is not derived from the mandate, breadth "
                  "admission is never measured, and the ruled "
                  "two-variants-per-theme bound is enforced by no module",
        rows=("18", "32", "33", "35", "98", "220", "259", "799", "1143", "1144", "1398", "1399"),
        founded_on=("18", "32", "33", "35", "98"),
        files=("adaptive_apex/research/trial_clustering.py",
               "adaptive_apex/compliance/sharia.py",
               "adaptive_apex/compliance/admission.py"),
        tier=2,
        note="TOUCHES COMPLIANCE. AMOS is Sharia-SCREENED, never compliant. "
             "CL-33's admission question is plausibly the operator's, not "
             "engineering's — check for a ruling before designing.",
    ),
    # ---------------- data in ----------------------------------------
    Cluster(
        key="F14-VENDOR-FETCH-AND-TIME",
        mechanism="`data_vendors/market_data.py` + the fetch path — every "
                  "exception is caught as one exception and re-asked next "
                  "sweep with no memory, aux series are stale with three of "
                  "four having no refresh path, intraday cells are produced "
                  "in volume and have never reached a gate, and a timestamp "
                  "the estate minted itself is used where the DATA's own time "
                  "is owed (estate-wide, three loops)",
        rows=("10", "16", "66", "72", "214", "327", "410", "416", "487", "518", "532", "552", "558", "787", "811", "856", "858", "917", "963", "966", "967", "984", "1111", "1113", "1201", "1217", "1374", "1517", "1674"),
        founded_on=("10", "16", "66", "72"),
        files=("adaptive_apex/data_vendors/market_data.py",
               "adaptive_apex/data_vendors/http_client.py",
               "adaptive_apex/data_vendors/response_taxonomy.py",
               "adaptive_apex/runtime/data_integrity.py"),
        tier=2,
        after=("L04/L06 — `market_data.py` already carries the bar-close "
               "declaration and the per-pair write lock; read addenda 588 "
               "and 591 before touching it",),
        note="CL-72 is ESTATE-WIDE and was carried forward unspent through "
             "L09. It is the convention, not a single site.",
    ),
    Cluster(
        key="F15-PREMIUM-AND-BUCKET-ROUTE",
        mechanism="the fabric-to-creation handover — the fabric holds "
                  "presence at family x instrument and hands creation only "
                  "family x bucket, no bucket VERDICT exists so creation "
                  "judges bucket members individually, and creation has no "
                  "hold/premium route at all (a premium its sweep finds is "
                  "refused by KC1 on every timing bar)",
        rows=("46", "74", "75", "459", "481", "744"),
        founded_on=("46", "74", "75"),
        files=("adaptive_apex/prospecting/presence.py",
               "adaptive_apex/prospecting/bucket_admission.py",
               "data/prospecting/bucket_odds_v1.json"),
        tier=2,
        note="CL-74's hold route is what L09's core already implements as "
             "`hold_screen_psr` (the one screen on every cell regardless of "
             "shape, 2.3 judge calls per true edge against 10.4) — so the "
             "statistic exists and the ROUTE is what is missing.",
    ),
    # ---------------- forward and feedback ---------------------------
    Cluster(
        key="F16-PAPER-AND-FORWARD-EVIDENCE",
        mechanism="the forward path — `paper_running_score` is computed on a "
                  "~47x-oversampled series, and forward evidence cannot tell "
                  "a QUIET strategy from a STUCK engine because the same \"no "
                  "trades\" reaches both",
        rows=("08", "63", "480", "490", "501", "523", "525", "545", "808", "1058", "1116", "1696"),
        founded_on=("08", "63"),
        files=("scripts/t1_paper_run.py",
               "adaptive_apex/runtime/live_lifecycle.py",
               "adaptive_apex/testing/evidence_sizing.py",
               "adaptive_apex/research/creation_feedback.py"),
        tier=1,
        note="ON THE MONEY PATH and on the BINDING CONSTRAINT: the paper "
             "book produced six trades in twenty-two days, so telling quiet "
             "from stuck is the difference between evidence accruing and "
             "nothing happening.",
    ),
    Cluster(
        key="F17-CREATION-FEEDBACK-CIRCUIT",
        mechanism="`research/creation_score.py` + the checklist — deflation "
                  "scope contradicts `creation_score`'s own stated contract, "
                  "and there is no closed circuit from a failed strategy to "
                  "the next spawn's convention (the pieces exist and nothing "
                  "joins them)",
        rows=("07", "50", "555", "671", "1138", "1146", "1211", "1624", "1625"),
        founded_on=("07", "50"),
        files=("adaptive_apex/research/creation_score.py",
               "Strategy-Intake-Feasibility-Checklist.md"),
        tier=2,
        note="CL-07 is R4 clause (a) in pure form — two owners disagree, and "
             "THAT is the finding.",
    ),
    Cluster(
        key="F18-STATISTICAL-POLICY",
        mechanism="estate-wide statistical policy with no owner — MinTRL is "
                  "the binding gate and it is a bar-length problem, and no "
                  "outlier or winsorization policy exists anywhere",
        rows=("15", "97", "1112", "1128"),
        founded_on=("15", "97"),
        files=("adaptive_apex/research/deflated_sharpe.py",),
        tier=3,
        note="CL-15 is UNPARSEABLE — read it by hand. Its own text says "
             "\"No change to search design reaches this. Only more bars do, "
             "which is CL-16\", so check F14 first and expect this cluster to "
             "be a POLICY ruling rather than a build.",
    ),
    # ---------------- the contention hub -----------------------------
    Cluster(
        key="F19-LOOP-MAIN-REFACTOR",
        mechanism="`scripts/loop_background.py` — `main()` is 1,496 lines "
                  "with no separable stages, its stages sharing one frame of "
                  "locals (K18)",
        rows=("19",),
        founded_on=("19",),
        files=("scripts/loop_background.py",),
        tier=2,
        alone=True,
        note="**THE SCHEDULING BOTTLENECK, and the reason this tool exists.** "
             "Eight other clusters must touch this file. Running it "
             "concurrently with any of them guarantees a conflict, so it is "
             "marked `alone`. Two honest options, and it is the operator's "
             "call: take it FIRST and make every later cluster cheaper, or "
             "take it LAST and avoid re-basing eight sessions' work onto a "
             "moved file. `--waves` assumes LAST, because a refactor that "
             "lands under eight in-flight sessions is the one change nobody "
             "can review.",
    ),
    # ---------------- other tracks -----------------------------------
    Cluster(
        key="F20-HEALTH-ESTATE",
        mechanism="`adaptive_apex/health/` — the checker has no "
                  "discrimination question so it raised neither CL-02 nor "
                  "CL-03, three monitors grade a month-old universe "
                  "snapshot, the weekly sealed-plant harness crashed on every "
                  "cell and the checker would have reported a pass, the power "
                  "receipt reports a class at a length where the spec owes "
                  "nothing, the cost-sensitivity pool check cannot tell its "
                  "own writes from the loop's, and the checker reads "
                  "architecture-to-code gaps and never the reverse",
        rows=("20", "84", "88", "90", "91", "92", "163", "170", "312", "349", "556", "650", "812", "824", "879", "896", "993", "1011", "1018", "1028", "1068", "1088", "1101", "1141", "1175", "1213", "1214", "1247", "1265", "1273", "1328", "1339", "1352", "1353", "1378", "1419", "1488", "1653", "1657"),
        founded_on=("20", "84", "88", "90", "91", "92"),
        files=("adaptive_apex/health/monitors.py",
               "adaptive_apex/health/plant_weekly.py",
               "adaptive_apex/health/spec_requirements.py",
               "adaptive_apex/health/component_implementation.py",
               "adaptive_apex/research/cost_sensitivity.py",
               "scripts/plant_strategies.py"),
        tier=2,
        note="A SEPARATE TRACK with its own standing permission: Hussain "
             "2026-10-05 — build checker upgrades once the research is "
             "break-tested, triangulated and simulated; do not stop to ask. "
             "Overlaps nothing in the creation track, so it parallelises "
             "cleanly.",
    ),
    Cluster(
        key="F21-GOVERNANCE-TOOLING",
        mechanism="`governance/done_index.py` and the fold's own tools — a "
                  "BUILT claim is read out of PROSE so an OPEN row can grade "
                  "as a FALSE DONE, a BUILT claim is verified against a "
                  "commit whose content no longer exists in HEAD, staging a "
                  "SYNTHESISED ledger drops other sessions' addenda, three "
                  "in-force rulings are missing from the canonical register, "
                  "provisional self-resolutions age with nothing reporting "
                  "it, and there is no independent validator of the agent's "
                  "own work",
        rows=("12", "93", "94", "101", "103", "111", "155", "238", "241", "275", "302", "304", "309", "360", "453", "533", "755", "764", "820", "852", "853", "865", "907", "981"),
        founded_on=("12", "93", "94", "101", "103", "111"),
        files=("adaptive_apex/governance/done_index.py",
               "adaptive_apex/governance/ruling_register.py",
               "tools/fold_pending/stage_slice.py"),
        tier=1,
        alone=True,
        note="**EVERY ROW HERE REPAIRS A CHECK, so R3 forbids any of it "
             "riding along with a build** — and it is `alone` for a second "
             "reason: `done_index` and the staging tools are what every other "
             "session uses to land its work. Changing them under eight live "
             "sessions is the same hazard as F19. CL-111 is LATENT, not "
             "fixed, and green only because a session reworded its own row. "
             "CL-94's independent-validator question is the operator's.",
    ),
    Cluster(
        key="F22-HARNESS-HYGIENE",
        mechanism="harnesses and daemons that contaminate what they measure — "
                  "the planted judge harness writes into LIVE loop state, the "
                  "creation daemon is not restarted when the rule engine "
                  "changes, the broker probe rewrites `config/system.yaml` "
                  "through a YAML dumper and destroys every comment, and a "
                  "determinism test asserts exclusive ownership of a SHARED "
                  "global counter",
        rows=("85", "86", "102", "112", "156", "201", "204", "215", "218", "233", "234", "236", "244", "288", "289", "290", "357", "358", "365", "366", "370", "371", "383", "391", "392", "417", "464", "507", "546", "644", "659", "661", "698", "699", "700", "830", "848", "849", "1010", "1037", "1040", "1050", "1297", "1336", "1669", "1684"),
        founded_on=("85", "86", "102", "112"),
        files=("adaptive_apex/governance/import_closure.py",
               "scripts/ibkr_probe_prepare.py",
               "adaptive_apex/reporting/l_emitter.py",
               "tests/test_l_metamorphic.py",
               # CL-85's own owner module, and LEAVING IT OUT WAS A REAL
               # DEFECT IN THIS MAP: the note below claimed "the conflict
               # graph will say so" while the graph could not see it, so F20
               # and F22 reported as parallel-safe when both must edit this
               # file. Found by reading the --conflicts output against the
               # rows rather than against the file lists. A map that asserts
               # its own completeness is the thing this estate keeps catching.
               "scripts/plant_strategies.py"),
        tier=2,
        note="CL-112 repairs a CHECK (R3), so it may need to split out. "
             "CL-85 shares `scripts/plant_strategies.py` with F20, so the "
             "two are NOT parallel-safe — the conflict graph now says so, "
             "which it did not until the file was added here.",
    ),
    Cluster(
        key="F23-TESTING-ENGINE-LOG",
        mechanism="five rows whose own text says **REFERRED TO THE TESTING "
                  "ENGINE'S FAULT LOG (to be created)** — the live order path "
                  "treats every rejection alike, the tester re-evaluates a "
                  "fixed set, the live decision journal cannot replay a "
                  "restart, account and position sync has no owner, and "
                  "nothing decides what happens while our link or feed is "
                  "down; plus the order-race candidate list, which declares "
                  "ITSELF incomplete",
        rows=("64", "67", "68", "70", "71", "73", "785"),
        founded_on=("64", "67", "68", "70", "71", "73"),
        files=("adaptive_apex/runtime/live_bot.py",
               "adaptive_apex/execution/live_kraken_adapter.py",
               "adaptive_apex/runtime/order_race_harness.py",
               "adaptive_apex/testing/promotion_judge.py"),
        tier=2,
        note="**THE CLUSTER'S FIRST ACT IS NOT A BUILD — IT IS CREATING THE "
             "LOG THESE ROWS WERE REFERRED TO.** Five rows were deferred to a "
             "document that does not exist, so they are currently filed "
             "nowhere and invisible to the fold. CL-64 is OPEN-ENDED by its "
             "own declaration and one named candidate is unmeasured, which "
             "under R4 clause (c) bounds nothing.",
    ),
    Cluster(
        key="F24-EVIDENCE-NOT-IN-THE-TREE",
        mechanism="evidence that is not in the repository — the measurements "
                  "four rows cite exist only in a session scratchpad, with no "
                  "script or artifact in the tree; and three modules "
                  "(hypothesis registry, family mechanism, series provenance) "
                  "are reachable and unreached",
        rows=("60", "99", "898", "916"),
        founded_on=("60", "99"),
        files=("adaptive_apex/series/provenance.py",),
        tier=3,
        note="CL-60 is the cheapest row in the log to make honest and the "
             "most dangerous to leave: four rows rest on figures nobody can "
             "recompute. Either reproduce them as scripts with artifacts, or "
             "strike the figures and say so.",
    ),
    # ---------------- logged AFTER the map was written -----------------
    Cluster(
        key="F25-GOV-CITED-RULINGS",
        mechanism="`config/system.yaml` + `runtime/economics.py` — two "
                  "decision-path numbers (the edge-to-cost bar 2.0 and the "
                  "haircut 0.5, with a future 0.75 gated on KC4) are "
                  "attributed to `R-ECON-1` and `R-ECON-2`, and "
                  "`ruling_register.by_id` returns NOTHING for either: no "
                  "ledger entry, no register entry, no verbatim text",
        rows=("115", "242", "106", "918", "1032"),
        founded_on=("115",),
        files=("config/system.yaml",
               "adaptive_apex/runtime/economics.py",
               "adaptive_apex/runtime/config_resolution.py"),
        tier=1,
        note="**BLOCKED ON A RULING, AND IT IS HUSSAIN'S RATHER THAN "
             "ENGINEERING'S.** The row's own Needs-a-ruling cell reads YES "
             "and names what is owed: the VERBATIM TEXT of R-ECON-1 and "
             "R-ECON-2, so each can be REGISTERED rather than paraphrased — "
             "a paraphrase being the defect R-PS-1 produced. Do not design "
             "around it, and above all do not infer the text from the numbers "
             "it is supposed to justify: that is backwards, and it is exactly "
             "how a cited ruling becomes decorative. Logged by the F21 "
             "session as CL-115. Same mechanism as CL-12, which F21 folded "
             "into CR-GOV-READINGS, so this is that mechanism RECURRING and "
             "not a new kind of fault — which is itself worth saying in "
             "whatever addendum closes it.",
    ),
    Cluster(
        key="F26-ORDER-RACE-CLASSIFIER",
        mechanism="`runtime/order_race_harness.py` `_classify` reads "
                  "`venue.accepted_count >= 2` as DOUBLE_SEND, so a "
                  "cancelled-UNFILLED entry followed by a re-entry — one "
                  "position, never two — is graded the gravest live class; "
                  "reachable only since L12 fixed F1 (73 exhaustive schedules "
                  "moved STUCK->DOUBLE_SEND, every one at venue quantity <= one "
                  "order)",
        rows=("116", "181", "465", "810", "1034"),
        founded_on=("116",),
        files=("adaptive_apex/runtime/order_race_harness.py",
               "scripts/mc_order_races.py"),
        tier=2,
        note="**A CHECK REPAIR (R3): never in the same act as a build, and "
             "never inside F23's build although it shares F23's harness "
             "file** — the conflict graph sequences the two. The repair is "
             "§46.3's route: DOUBLE_SEND should mean two orders that could "
             "BOTH fill, i.e. venue quantity above one order or two orders "
             "live at once; `artifacts/mc_order_races_l12.json` and the "
             "decomposition in addendum 613 are the before. Logged by the L12 "
             "session (F16).",
    ),
    Cluster(
        key="F27-FAULT-INTAKE",
        mechanism="`tools/fold_pending/` + `tools/fold_clusters.py` — the "
                  "fault log has no INTAKE DOOR: a new fault is appended by "
                  "whatever one-off script its session writes (NINE "
                  "near-duplicate appliers now), nothing checks the row "
                  "conforms to `FAULT_LOG_HEADER` before it lands, and "
                  "assigning it to a cluster is unaided manual judgement — so "
                  "the path from a found fault to buildable work has no owner",
        rows=("117", "159", "166", "363", "380", "402", "505", "641", "642", "645", "657", "705", "834", "939", "942", "986", "1228", "1262", "1420", "1668"),
        founded_on=("117",),
        files=("tools/fold_pending/L02_apply_fold.py",
               "tools/fold_pending/CL111_log_fault.py",
               "tools/fold_pending/CL112_log_fault.py",
               "tools/fold_pending/README.md"),
        tier=1,
        note="**THE PROPOSAL WAS BREAK-TESTED BEFORE THE ROW WAS LOGGED AND "
             "SHRANK FROM THREE PARTS TO ONE.** Do not rebuild what was "
             "refused. (a) 'the health checker appends faults it finds' "
             "RE-OPENS settled ruling HC-39d, *'the register is never edited "
             "by a tool'* (`health/fix_loop.py:21`, `:513`) — the checker "
             "PROPOSES rows for a person to review, and that is the design "
             "rather than a shortfall. (b) 'compute which fault classes the "
             "checker has never caught, to direct the hunt' is REINVENTION: "
             "`benchmark.py` already grades every class MISSED / NOTICED / "
             "INDISCRIMINATE / SHADOW / CAUGHT (its `GRADES`, line 275), and "
             "the metric I proposed — classes with no logged fault — measured "
             "VACUOUS, because all 18 declared classes already carry one. "
             "Surfacing those verdicts as a hunt list belongs to F20, which "
             "owns the checker's blind spots through CL-20. "
             "**The clustering aid is already measured, so the cluster starts "
             "with its own evidence:** scoring a row's `Where` modules "
             "against each cluster's surface reproduces the human clustering "
             "on 67 of 80 rows (84%), with a measured SIZE BIAS — every miss "
             "proposed the cluster holding the most files. Four variants were "
             "tried; the best reached 70 of 80, a gain of 3 rows of 80 with 4 "
             "trials selected on the same set, so it is inside the noise and "
             "NO variant is adopted on that evidence. The honest claim is "
             "that it NARROWS the choice and never makes it — which is also "
             "what HC-39d requires, since a person decides. 10 of 90 rows "
             "carry a `Where` cell no scorer can read at all. "
             "**Tier 1 on the 'undetectable by the health estate' test, and "
             "it conflicts with nothing**, so it can run beside any wave.",
    ),
    Cluster(
        key="F28-LIVE-PATH-RESIDUE",
        mechanism="the live order path after L19: a SHORT fill latches the "
                  "lifecycle in ERROR and blocks the bot for good (two call "
                  "sites, both `mark_error`), and nothing stops two live "
                  "runners trading one account",
        rows=("121", "122", "174", "175", "176", "177", "178", "179", "180", "226", "256", "257", "479", "492", "493", "497", "1085", "1109", "1622"),
        founded_on=("121", "122"),
        files=("adaptive_apex/run_live_loop.py",),
        tier=2,
        after=("F23-TESTING-ENGINE-LOG — the venue contract, the journal and "
               "the reconcile gate these rows build on (addendum 615, DONE)",),
        note="Logged by F23's triangular check (CL-64, addendum 615). CL-121 "
             "has NO measurement — the order-race alphabet has no partial-fill "
             "event — so its first act is to add one and measure (R4 c). Its "
             "two call sites are `live_bot.sync_order_into_lifecycle` and "
             "`live_lifecycle.on_entry_ended` (the L12 session's, by design): "
             "coordinate with whoever holds `live_lifecycle.py`. CL-122 "
             "is one pid lock; the daemon manager's ghost sweep is the "
             "estate's existing shape for it.",
    ),
    Cluster(
        key="F29-RESTATED-CACHES",
        mechanism="`research/trial_registry.py` and the `.US` caches — a "
                  "judged trial carries no fingerprint of the bytes it was "
                  "scored on, while `market_data.get_daily` re-fetches "
                  "back-adjusted closes that restate on every dividend",
        rows=("120", "292", "484"),
        founded_on=("120",),
        files=("adaptive_apex/data_vendors/market_data.py",),
        tier=2,
        note="MEASURED at logging: 25 of 62 US series fetched on two days "
             "differ on shared history, 12 back-adjusted (max 4.133%) — "
             "`scripts/f23_race_triangle.py` re-measures it. The 432-row KC4 "
             "composite hash (`record_kc4_decomposition.data_hash`) is the "
             "estate's own working pattern: hash name, size and bytes per "
             "file. `market_data.py` is also F14's surface (CL-72's origin "
             "time); the conflict graph will say so.",
    ),
    Cluster(
        key="F30-LENS-REACH-STALE",
        mechanism="`health/protocol_lens.py` `reach_of` — a module absent "
                  "from the reach census because it did not exist when the "
                  "census ran is graded REACHED, so an item naming it reads "
                  "UNEXERCISED (silent) where the rule says ABSENT (AMBER)",
        rows=("129",),
        founded_on=("129",),
        files=("adaptive_apex/health/protocol_lens.py",),
        tier=3,
        note="Logged by the F18 fold (L17, addendum 614) naming its own "
             "shadow module on P3.4/P3.5. A CHECK repair, so its own act "
             "(R3). Bounded today: the nightly recomputes the census before "
             "the lens, so only an ad-hoc grade between censuses is wrong. "
             "CL-128 (the MinTRL 'never' contract) went to F02, whose door "
             "it is.",
    ),
    Cluster(
        key="F31-REJUDGE-SPAWN-IDS",
        mechanism="`scripts/counterfactual_cost_rejudge.py` `_one_cell_judged` "
                  "names its spawns `CF-{tag}-{pid}-{abs(hash(cell))}`: Python's "
                  "per-process string hash and the worker pid, so identical "
                  "re-runs write different trial ids and cannot be diffed",
        rows=("118",),
        founded_on=("118",),
        files=("scripts/counterfactual_cost_rejudge.py",),
        tier=3,
        note="Logged by the F20 fold (L14, addendum 617) while wiring CL-88's "
             "isolation proof into the same file. The ids are scratch and never "
             "counted, so no pass rate moves; a stable digest of the cell is the "
             "obvious repair, its own act. The same file also carries CL-88's "
             "hook, so an edit here is read against `tests/test_pool_witness.py`.",
    ),
    Cluster(
        key="F32-REGIME-LOOPS-NOT-RUNNING",
        mechanism="`scripts/regime_loop.py` and `scripts/cross_asset_loop.py` "
                  "last wrote 2026-09-01 and 2026-08-26 and neither is under "
                  "the daemon manager, so the estate's current-regime answer "
                  "is a month old and the decay monitor's recorder (CL-04) "
                  "records nothing",
        rows=("123", "195", "733", "739", "821", "973"),
        founded_on=("123",),
        files=("scripts/regime_loop.py", "scripts/cross_asset_loop.py"),
        tier=3,
        note="Logged by the F11 fold (L18, addendum 616). Operations, not a "
             "ruling: whether these loops belong under the daemon manager is "
             "the runtime owner's call. `scripts/cross_asset_loop.py` was "
             "edited by F11 to record fragility; restarting it re-writes its "
             "historical sweep, which `--score` already de-duplicates.",
    ),
    Cluster(
        key="F33-CROSS-ASSET-PANEL-OWNERS",
        mechanism="`artifacts/cross_asset_panel.csv` (read by the cross-asset loop, no producer) and `artifacts/cross_asset_panel.json` (written by `scripts/build_cross_asset_panel.py`, read by nothing) are two definitions under one name",
        rows=("130",),
        founded_on=("130",),
        files=("scripts/build_cross_asset_panel.py", "artifacts/cross_asset_panel.csv"),
        tier=2,
        note="Logged through the F27 intake door for the F32 fold (L24, addendum 626), which found it and declined to repoint the loop: the parameter set is fitted on the CSV's definitions. Choosing one panel and giving it a producer is the build; `scripts/cross_asset_loop.py` is F32's file and was folded there.",
    ),
    Cluster(
        key="F34-LIVENESS-SCOPE",
        mechanism="`adaptive_apex/health/store_liveness.py` `stores()` walks `data/` only, so every store under `artifacts/` (both regime loops' call stores among them) is outside the liveness census",
        rows=("131", "194", "723"),
        founded_on=("131",),
        files=("adaptive_apex/health/store_liveness.py",),
        tier=2,
        note="Logged through the F27 intake door for the F32 fold (L24, addendum 626). Rule the remedy first: which of the two moves where the estate's evidence lives is the owner's call. CL-20's grading-shape class (addendum 617) is related and is NOT this.",
    ),
    Cluster(
        key="F35-SITTING-RULING-ROUTE",
        mechanism="`adaptive_apex/alerts/rulings.py` routes a fault row to the rulings sitting on `\"YES\" in needs.upper()`, a substring, so conditional rulings are mis-routed in both directions",
        rows=("132", "196", "231", "307", "313", "354", "382", "394", "413", "460", "498", "499", "500", "638", "703", "707", "105", "876", "945", "968", "971", "995", "999", "1007", "1066", "1082", "1147", "1150", "1151", "1152", "1216", "1340", "1342", "1391", "1422", "1451", "1495", "1523", "1570", "1571", "1662"),
        founded_on=("132",),
        files=("adaptive_apex/alerts/rulings.py",),
        tier=2,
        note="Logged by the F27 fold, which found it while measuring what the intake door must enforce. The door refuses the ambiguous shapes on new rows; the two existing rows (CL-43, CL-128) and the reader are this cluster's. It is Hussain's queue: read the sitting's own tests before changing what it routes.",
    ),
    Cluster(
        key="F36-STAGE-REPORT-NOTES",
        mechanism="`adaptive_apex/governance/ledger_stage.py` reports travelling work by new addendum HEADING only, so dated notes inserted inside existing blocks travel unreported",
        rows=("133",),
        founded_on=("133",),
        files=("adaptive_apex/governance/ledger_stage.py", "tools/stage_ledger.py"),
        tier=3,
        note="Logged through the F27 intake door on the creation-loop session's report (its commit 1bf1784). A REPORT repair, not a proof repair: the superset proof is sound. Count the added lines per existing block whose text HEAD lacks, and name their blocks.",
    ),
    Cluster(
        key='F37-SALTED-HASH-SEEDS',
        mechanism='`scripts/mc_decay_predictors.py` and `adaptive_apex/research/design_sims/remediation_authority_sim.py` derive a seed from the salted builtin `hash()`; a stable digest of the same inputs (as `adaptive_apex/research/shape_hunt.py` does with sha256) is the repair, with each recorded figure re-run to measure how far it moves',
        rows=("134",),
        founded_on=("134",),
        files=('scripts/mc_decay_predictors.py', 'adaptive_apex/research/design_sims/remediation_authority_sim.py'),
        tier=3,
        note='Logged by the F31 fold (CL-118). Re-running either changes a recorded artifact, so the repair carries a before-and-after on each figure.',
    ),
    Cluster(
        key="F38-REJUDGE-DIAL-RACE",
        mechanism="`scripts/counterfactual_cost_rejudge.py`: the parallel workers share one learned dial store, so a class's dial is measured on the first instrument to arrive; the harness-side repair is to measure each class's dial in the parent, in sorted order, before the pool starts (the loop is not edited)",
        rows=("135", "724", "1052", "1053"),
        founded_on=("135",),
        files=("scripts/counterfactual_cost_rejudge.py",),
        tier=3,
        note="Logged by the F31 fold (CL-118). Latent: every dial measures 0.0 today, so it moves no verdict until the regime_lag door's statistic changes (CL-03).",
    ),
    Cluster(
        key="F39-SHUFFLE-PLANT-BAR",
        mechanism="`scripts/mc_decay_predictors.py`'s `shuffle-truth` plant judges one label shuffle against a fixed 0.12 bar on the largest of seven AUCs, which the null clears ~32% of the time; the repair is a calibrated bar (the null's own quantile over many shuffles, or a per-predictor permutation p-value), with the recorded plant figures re-read under it",
        rows=("136",),
        founded_on=("136",),
        files=("scripts/mc_decay_predictors.py",),
        tier=3,
        note="Found and logged by the F37 fold (CL-134), whose fix exposed it; a CHECK repair, so not taken in the same act (R3).",
    ),
    Cluster(
        key="F40-CROSS-ASSET-SCALES",
        mechanism="the cross-asset estimator's four logistic scales are absolute constants, not tied to each column's dispersion",
        rows=("137",),
        founded_on=("137",),
        files=("adaptive_apex/runtime/cross_asset_regime.py",),
        tier=3,
        note="Found by the F33 fold (CL-130) once the estimator was finally read on its own definition. Changes every regime call; needs a before-and-after on the recorded calls and the named-event table.",
    ),
    Cluster(
        key="F41-STRUCK-HEADING-PARSE",
        mechanism="`citation_check.ADDENDUM_HEAD` does not match a heading corrected in place, so a struck-number heading is body text to every ledger reader and its collisions are invisible to the duplicate checks",
        rows=("138",),
        founded_on=("138",),
        files=("adaptive_apex/governance/citation_check.py",),
        tier=3,
        note="Found by the F36 session's real-history leg (70ccc83). A CHECK repair under R3: never in the same act as a build. The ledger's two 316s need a struck renumbering of one of them by the ledger's own correction rule; F36's report already splits struck headings for its own count only.",
    ),
    Cluster(
        key="F42-SIM-CALIBRATION-UNCHECKED",
        mechanism="a simulation's calibration constant is asserted to reproduce a real measured quantity and nothing checks it against the measurement — `scripts/mc_live_edge_monitor.py` runs its book at rho 0.3 on the stated ground that rho 0.3 reproduces CL-18's four effective bets of sixteen, and the measured equicorrelated rho for those figures is 0.386-0.445",
        rows=("139",),
        founded_on=("139",),
        files=("scripts/mc_live_edge_monitor.py",),
        tier=3,
        note="ADJACENT TO F39-SHUFFLE-PLANT-BAR, deliberately not folded into it: F39 is a plant's BAR uncalibrated against its own null, this is a simulation's INPUT uncalibrated against a measurement of the real quantity. A session may fold the two together with one method (calibrate against the measurement, never assert a constant) and should read both notes first. Found by the F24 fold, which built the measurement that refutes it (`adaptive_apex/research/family_collinearity.py`); a CHECK/harness repair, so not taken in the same act (R3).",
    ),
    Cluster(
        key="F43-TRUSTED-PREFIX-UNENFORCED",
        mechanism="R-TB-4's trusted-prefix exclusion is ruled and reaches no loop: `series/provenance.py` `trusted_prefix` has one first-party caller, `research/bar_io.py`, which is unreached, while the creation loop's own loader `held_book.load_adjusted_series` reads the CSV whole — 315 of 1,340 cached series fitted one bar past their declared prefix",
        rows=("142", "182", "183", "482", "62", "83", "864", "873", "957", "1115", "1200", "1266", "1267", "1500"),
        founded_on=("142",),
        files=("adaptive_apex/research/held_book.py",),
        tier=2,
        note="Found by the F24 fold (CL-99), which built the reader that measures it (`adaptive_apex/series/cache_provenance.py`, nightly receipt HC.data.series_provenance in shadow). The fix is a money-path change: excluding the newest bar moves the most recent signal on 315 instruments, so it needs a before-and-after on what the sweep spawns. The 143 series whose record cannot be read at all are the SAME cluster's second half: they cannot answer the question either way.",
    ),
    Cluster(
        key="F44-LEDGER-CORRECTION-MERGED",
        mechanism="an in-place correction inside a `MILESTONE_LEDGER.md` block survived as BOTH forms — superseded original and correction on adjacent lines — and every append-only monitor passed, because they ask whether a HEAD line was lost and a duplicated line loses nothing; the cause is unlocated and the before/after states are both proven",
        rows=("144", "454"),
        founded_on=("144",),
        files=("tools/fold_pending/note_under_addendum.py",),
        tier=2,
        note="Found by the F24 fold (addendum 640) correcting its own block, and found by a human-readable grep rather than by any check — which is the point. The re-spell script is EXONERATED BY REPLAY on the pre-correction blob, so this is not 'a session got it wrong'. Two halves: a guard against near-duplicate neighbours inside one block (engineering, cheap), and locating the writer (open, and deliberately not attributed to concurrency without evidence).",
    ),
    Cluster(
        key="F45-CITATION-ARTIFACTS-PATH",
        mechanism="`citation_check.unresolvable_paths` reports a span as naming no file whenever `resolve_code_path` (code roots only) returns None, so a tracked `.py` under `artifacts/` reads as missing",
        rows=("145", "397", "581", "1013"),
        founded_on=("145",),
        files=("adaptive_apex/governance/citation_check.py",),
        tier=3,
        note="Diagnosed by -10, verified and logged by the F41 session (whose file it is). A CHECK repair under R3, its own act. Narrowest fix: `unresolvable_paths` asks whether the file EXISTS (tracked), leaving `resolve_code_path`'s code-root scope for `_code_paths` and `done_index.py` untouched.",
    ),
    Cluster(
        key="F46-REGISTER-SHAPE-UNWATCHED",
        mechanism="the one register's SHAPE is watched by nothing on its own account: an external writer can re-render `05-build/open-items.md` wholesale and every append-only monitor passes because no content is lost, while every register reader fails at once and the obvious repair, a git checkout of the file, destroys uncommitted rows",
        rows=("146", "161", "788", "1009", "1014", "1496"),
        founded_on=("146",),
        files=("adaptive_apex/governance/id_registry.py",),
        tier=2,
        note="Found 2026-10-08 by the F43 session from a peer's warning, and DELIBERATELY NOT folded into F44 (CL-144, the ledger line-merge): f2, which owns F44, states its guard is base-relative and per run, refusing an ADDED line that nearly duplicates the HEAD line beside it inside `ledger_stage`, so a whole-file table re-pad over a different file aligns as REPLACE runs with no kept twin and its guard cannot and should not claim the catch. What the two share is only the class. The writer is NOT located (R4 clause (b))",
    ),
    Cluster(
        key="F47-HELD-BOOK-SERIES-KEY",
        mechanism="the held book's loader resolves a cache path from the registry instrument and never reads `t0_parity.SERIES_SPEC`, the declaration its own sibling module carries for the instruments whose research series differs - so a declared, present series is reported as an absent one and g4 loses its market leg",
        rows=("147", "186", "279", "1293", "1474", "1480", "1499", "1508"),
        founded_on=("147",),
        files=("adaptive_apex/research/held_book.py",),
        tier=2,
        note="Reported 2026-10-08 by a peer session consuming `held_book` read-only for another cluster, re-verified and sharpened by the F43 session. Not folded into F43 (CL-142): F43 is R-TB-4's trusted-prefix exclusion at the SWEEP's loader and this is a join key at the HELD BOOK's loader; the two share only the file. Both halves are measurable before any build - the book is 3 of 15 members today",
    ),
    Cluster(
        key="F48-CITED-EVIDENCE-UNSTAGED",
        mechanism="the citation test must accept an UNTRACKED evidence file before the commit, and the ledger stager never checks the newest addendum's cited files are in the commit",
        rows=("148", "173"),
        founded_on=("148",),
        files=("adaptive_apex/governance/ledger_stage.py",),
        tier=3,
        note="Logged by the F45 session, not built: a staging check in another act's module (R3). Measure false refusals on the 616-commit history first; the 80 split-commit citations are the population it must not refuse when the code lands in the same push.",
    ),
    Cluster(
        key="F49-SAME-DAY-RHO-PROXY",
        mechanism="the cross-asset panel's co-movement input is a one-day statistic, so a call built on it flickers",
        rows=("149", "582"),
        founded_on=("149",),
        files=("adaptive_apex/runtime/cross_asset_panel.py",),
        tier=3,
        note="Found by the F40 fold (CL-137) once the together term stopped being flat. A new definition needs a new panel identity, a seam check and a before-and-after on the recorded calls.",
    ),
    Cluster(
        key="F50-PASS-CANNOT-BE-REVOKED",
        mechanism="the forward stage that addendum 643 hands a passed cell's later life to has no standing judge: `promotion_judge` is built and tested, its only first-party caller is a script absent from `daemon_manager.LOOPS`, and the decay monitor the tester loop does run files lessons that no consumer turns into a state change",
        rows=("150", "162", "169", "199", "395", "1239", "1240", "1241", "1242", "1279", "1313", "1362", "1363"),
        founded_on=("150",),
        files=("adaptive_apex/testing/promotion_judge.py", "scripts/t2_live_run.py", "adaptive_apex/research/decay_monitor.py"),
        tier=2,
        note="Found by BUILDING CL-140's gate, not by reading: the gate's replay on the real stores named the one revocation it prevents and the question followed. Needs Hussain's ruling before any build — what a forward flag DOES to a passed strategy is a governance call (the session that wrote addenda 642/643 said so in this tree). Do not fold this with F01: F01 builds the ruled refusal, this asks what replaces what the refusal removed.",
    ),
    Cluster(
        key="F51-REGISTER-ORDER-EOL",
        mechanism="the generated-column writer rewrites every line ending of the shared register",
        rows=("151",),
        founded_on=("151",),
        files=("tools/register_order.py",),
        tier=3,
        note="Found by the F40 fold while writing L30. The fix is one argument; the proof is a byte-identity test on a Windows write.",
    ),
    Cluster(
        key="F52-EXECUTOR-ACCESS-DENIED",
        mechanism="`scripts/loop_executor.py` + `runtime/command_executor.py` — the executor cycle raises an access error it records and nobody escalates",
        rows=("153",),
        founded_on=("153",),
        files=("scripts/loop_executor.py", "adaptive_apex/runtime/command_executor.py"),
        tier=2,
        note="Find WHICH path is denied before fixing; the daemon runs in the Services session, so the denied path may be a user-profile path.",
    ),
    Cluster(
        key="F53-MILESTONE-UNSCORED",
        mechanism="`data/health/goal_contract.json` + `health/checkers/double_loop.py` — the milestone's done-measures are validated as a template and never scored",
        rows=("154", "740", "745", "746", "747", "825", "828", "1122", "1123", "1124", "1125", "1126", "1127", "1157", "1159", "1160", "1172", "1173", "1174", "1182", "1193", "1219", "1220", "1221", "1227", "1253", "1275", "1276", "1277", "1337", "1347"),
        founded_on=("154",),
        files=("adaptive_apex/health/checkers/double_loop.py", "data/health/goal_contract.json"),
        tier=2,
        note="Score each measure from its own record with its date; the negative clause forbids simulation-only evidence, so UNMEASURED is a lawful reading.",
    ),
    Cluster(
        key="F54-OPPORTUNITY-STAGE-MOVED",
        mechanism="`data/health/opportunity_traces.jsonl` vs register G03 — the replay's lost-at stages moved and the tripwire was filed as noise",
        rows=("157",),
        founded_on=("157",),
        files=("tests/test_opportunity_disposition.py", "adaptive_apex/health/stage_probers.py"),
        tier=2,
        note="Diff the two opportunities that moved from regime to detection before touching the test.",
    ),
    Cluster(
        key="F55-WORK-ORDER-DUPLICATES-REGROW",
        mechanism="`data/health/work_orders.jsonl` — supersede-by-condition ran once as an act and is not applied at filing",
        rows=("158",),
        founded_on=("158",),
        files=("data/health/work_orders.jsonl", "tests/test_supersede_duplicate_orders.py"),
        tier=2,
        note="Make the one-per-condition rule a property of filing, not a periodic act.",
    ),
    Cluster(
        key="F56-DONE-CREDITED-TO-ANY-COMMIT",
        mechanism="`done_index` verifies a BUILT claim by asking whether a commit touched a file the claim names on or after the claim's date, never whether that commit contains the claimed work - so a shared file committed by other sessions verifies claims that are still entirely uncommitted",
        rows=("160",),
        founded_on=("160",),
        files=("adaptive_apex/governance/done_index.py",),
        tier=2,
        note="Found 2026-10-08 by the F43 session on its own row while checking its fold had landed, and measured rather than reasoned: the crediting commit is named, dated three hours before the build, and shown not to contain it. DISTINCT from CL-111 (the claim read as a substring) and CL-101 (a claim checked against content HEAD no longer has), which are both about the CLAIM; this is about the VERIFICATION. Not folded into F21-GOVERNANCE-TOOLING, which already holds CL-111 and is PARTLY FOLDED, because adding a row to a partly-folded cluster is what `tools/fold_clusters.py --check` reports as handing a window closed rows",
    ),
    Cluster(
        key="F57-ISUS-RESEARCH-PROXY",
        mechanism="t0_parity.SERIES_SPEC substitutes SPY.US (USD, S&P 500) for ISUS (GBX, MSCI USA Islamic) with no stated basis or measured fit, and every tester stage scores the holding on the substitute",
        rows=("164", "187", "188", "813", "1250", "1343", "1361"),
        founded_on=("164",),
        files=("adaptive_apex/testing/t0_parity.py",),
        tier=2,
        note="Found 2026-10-08 by the F47 session while folding CL-147, which made the held book READ the declaration and deliberately did not judge it. Measured fit is on the row; the research note is research/R-CL147-held-book-series-key.md",
    ),
    Cluster(
        key="F58-TRACKED-LIVE-STORES",
        mechanism="live daemon stores tracked by git are rewound by whole-tree git operations in a shared tree",
        rows=("167", "237", "240", "253", "264", "265", "404", "636", "637", "1071", "1072", "1074", "1203", "1423", "1428"),
        founded_on=("167",),
        files=("scripts/daemon_manager.py", ".gitignore"),
        tier=2,
        note="Untracking a store that is EVIDENCE is a ruling (runs.jsonl is the record per CLAUDE.md's C1 pointer); CL-131 / addendum 633 is the precedent for live stores out of git. Measure which stores are dedup memories first. DECLINED PROPOSALS at intake — F28-LIVE-PATH-RESIDUE: F28 is the live order path's residue (locks, partial fills); this is git rewinding tracked store files, not the order path; F32-REGIME-LOOPS-NOT-RUNNING: F32 is two loops that were not registered or running; here every loop runs and its store is rewound underneath it; F50-PASS-CANNOT-BE-REVOKED: F50 is a pass verdict that cannot be revoked; this is a version-control operation rewinding live append-only files.",
    ),
    Cluster(
        key="F59-D7-CLASS-UNPROPOSED",
        mechanism="`research/shadow_proposals.py` — D7's first Stage-1 class (regime thresholds, volatility-conditioned sizing, signal decay) has no shadow-proposal generator",
        rows=("168",),
        founded_on=("168",),
        files=("adaptive_apex/research/shadow_proposals.py",),
        tier=2,
        note="Build a generator for the class, on market data, registered and scored under section 25 like the universe response; milestone_score.proposal_generators gains its record and measure 7 moves without a criterion change.",
    ),
    Cluster(
        key="F60-REGIME-WINDOW-UNBOUNDED",
        mechanism="`adaptive_apex/runtime/regime_estimator.py` `filtered_labels` sets its threshold from an unbounded expanding window, so a falling volatility level shrinks the volatile states toward nothing and no parameter proposal can reach the cause",
        rows=("171",),
        founded_on=("171",),
        files=("adaptive_apex/runtime/regime_estimator.py",),
        tier=2,
        note="Research the estimation window against Pesaran and Timmermann's bias-variance trade-off with the break times unknown, then build what the research supports: a bounded or weighted sample, a declared domain, or a stated refusal. The F59 generator's record is the measurement; the window is the cause and it is a code change, not a D7 parameter adaptation. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: that cluster's mechanism is the JUDGE's validation-set handling — which rows reach a verdict and on what held-back data. This fault is in the regime LABELLER's estimation window, upstream of any judge, and its fix changes regime_estimator.py rather than anything the judge reads. The shared files are the two loops that call both, which is file overlap and not mechanism.; F10-LOOP-COST-INPUT: that cluster's mechanism is the COST input the loop resolves per cell — schedules, routes and size-dependence. This fault touches no cost figure at all: the labeller takes closes and returns a state, and the fix bounds a quantile's sample. The overlap is again the two calling loops, not the mechanism.; F15-PREMIUM-AND-BUCKET-ROUTE: that cluster's mechanism is how a candidate is ROUTED to a premium family and a bucket — the admission path. This fault is the drift of a label those routes may later condition on; it changes no routing rule and no bucket definition, and its fix is in the estimator. Overlap is the callers only..",
    ),
    Cluster(
        key="F62-BOUNDARY-OWNER-CALLERS",
        mechanism="callers of the boundary owner (holdout.py: boundary_for_dated, reserve_dated) that do not use it as the owner defines: the creation loop never passes the screen's development span, and loop_kk_queue splits raw bars where every other caller splits label-filtered returns",
        rows=("184", "185", "96", "1269", "1447"),
        founded_on=("184", "185"),
        files=("scripts/loop_background.py", "scripts/loop_kk_queue.py", "adaptive_apex/research/edge_screen.py", "adaptive_apex/research/holdout.py"),
        tier=2,
        note="CL-95/CL-96's residue after L03 CR-BOUNDARY-OWNER (addendum 584), found by the 2026-10-09 register residue verification. DECLINED PROPOSALS at intake — F05-SPAWN-ROUTE-AND-EDGE-MAP: F05 is spawn routes and the edge map; this is a caller not passing the boundary owner's reserved span, which F05's fix does not touch; F06-TRIAL-REGISTRY-BLANK-SLOTS: F06 is trial-registry slots no writer fills; this is the screen's span left unbounded by the boundary owner; F08-HUNT-BY-SHAPE: F08 is the per-shape hunt and screen statistic; this is WHICH bars the screen may read, the boundary owner's mechanism (CL-95/96, folded as CR-BOUNDARY-OWNER).",
    ),
    Cluster(
        key="F63-EXECUTION-LATENCY-UNMEASURED",
        mechanism="the delay from signal (bar close) to fill is never computed, per venue, for entries or exits: latency_monitor judges latencies handed to it and nothing hands it one, so the ratified declared-horizon rule (addendum 665) and the judge's realistic-fill delay cannot be set from evidence",
        rows=("197", "228"),
        founded_on=("197",),
        files=("adaptive_apex/runtime/latency_monitor.py", "adaptive_apex/runtime/order_event_log.py", "adaptive_apex/runtime/live_bot.py"),
        tier=2,
        note="Raised by Hussain in the addendum 665 sitting ('how can we measure how fast we trade? have we added that as a fault log?'); logged 2026-10-09 with the register residue verification. DECLINED PROPOSALS at intake — F23-TESTING-ENGINE-LOG: F23 is the live path's refusal, sync and outage handling, folded as L19; this is a delay measurement no module computes, which none of F23's mechanisms covers; F26-ORDER-RACE-CLASSIFIER: F26 is the order-race harness classifying event orderings (DOUBLE_SEND, DIVERGED); this is a timing measurement of signal-to-fill delay, which no classifier computes; F28-LIVE-PATH-RESIDUE: F28 is how fill states transition after L19 (short fills, exits, two runners); this is how LONG the path takes, a timing measurement, not a state transition.",
    ),
    Cluster(
        key="F64-RCL16-RETURN-UNITS",
        mechanism="the R-CL-16 limit's callers pass simple per-bar returns to monte_carlo.path_risk, whose drawdown compounds them as log returns",
        rows=("202",),
        founded_on=("202",),
        files=("scripts/loop_background.py", "adaptive_apex/research/monte_carlo.py", "adaptive_apex/testing/stopout_distance.py"),
        tier=2,
        note="Found by aligning the CL-172/CL-199 ruling's owed units (addendum 678). Fix the CALLERS' input (log1p) or give path_risk an explicit returns kind; a changed creation limit changes what the ruled forward stop-out retires, so re-measure FROZEN_LOSS (scripts/mc_cl199_forward_stopout.py) after the fix. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is which data a judge validates on; this is the unit of one input to the risk limit; F02-GATES-THAT-CANNOT-FAIL: its mechanism is a gate that cannot come out the other way; this limit can fail, it is computed in the wrong unit; F03-DATA-GATE-GATES-NOTHING: its mechanism is a data gate that refuses nothing; this is a correct gate fed the wrong return unit; F09-LOOP-RECORD-UNTIMED: its mechanism is records without timing; this record is timed and wrong in unit.",
    ),
    Cluster(
        key="F65-OCCASION-SIZE-LONG-MEMORY",
        mechanism="`adaptive_apex/research/regime_proposals.py` `coverage_test` corrects serial dependence with a first-order Markov inflation, so the occasion's size depends on the volatility process's memory: over-sized on the unbounded labeller and under-sized on the bounded one under persistent stochastic volatility, and its gate sampled only Markov worlds",
        rows=("203",),
        founded_on=("203",),
        files=("adaptive_apex/research/regime_proposals.py", "scripts/mc_f59_regime_proposals.py"),
        tier=3,
        note="Measure the occasion's size and power on long-memory stochastic-volatility worlds at the bounded labeller's depth before choosing any remedy (block bootstrap, long-memory inflation): addendum 667 section 6a measured six HAC and batch-means variants WORSE than the simple correction on Markov worlds, so the replacement must be measured, not argued. DECLINED PROPOSALS at intake — F60-REGIME-WINDOW-UNBOUNDED: F60's mechanism is the LABELLER's estimation window, upstream of the test; this is the coverage TEST's size under long memory, which holds for any labeller and is fixed in the statistic, not the window. The overlap is the file regime_proposals.py only..",
    ),
    Cluster(
        key="F66-ARTIFACT-RECORDS-UNGUARDED",
        mechanism="the standing rule that `artifacts/` is append-only is enforced by no writer and watched by no nightly question, so a gate run replaces the record an addendum cites",
        rows=("205", "232", "235", "255", "262", "263", "303", "390", "1237", "1561"),
        founded_on=("205",),
        files=("adaptive_apex/governance/gate_report.py", "scripts/run_health_checker.py", "adaptive_apex/health/checkers/architecture.py"),
        tier=2,
        note="Two halves: a DETECTOR (a committed `artifacts/` file whose committed prefix changed, by the AppendOnlyMonitor's own classifier) and MIGRATION of the gates to `gate_report.write_report`. Measure the detector's false alarms on the counterfactual and health-benchmark folders, which write by design (`benchmark.py` EXTRA_DIRS), before arming it.",
    ),
    Cluster(
        key="F67-LIBRARY-RULE-FIDELITY",
        mechanism="a library rule whose coded behaviour is not the strategy its name and hypothesis state, or whose grid crosses a parameter the rule never reads",
        rows=("206", "297", "1131", "1132", "1133", "1295"),
        founded_on=("206",),
        files=("scripts/run_specifications.py", "scripts/loop_background.py"),
        tier=3,
        note="opened by the CL-30 shape review 2026-10-12; no ruling needed (the rule's fidelity is engineering's, the family's admission stays ruled) DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: that cluster is the judge's validation set; this is the rule being judged, not the judge; F10-LOOP-COST-INPUT: that cluster is the cost input the loop charges; this fault involves no cost; F15-PREMIUM-AND-BUCKET-ROUTE: that cluster routes premium and bucket families; this is one rule's implementation and grid.",
    ),
    Cluster(
        key="F68-FORWARD-COST-BASIS",
        mechanism="the forward stage's cost comparisons pair figures in different units or name different quantities with one word, so a test reads stricter than it is",
        rows=("208", "209", "210", "225", "258", "276", "1102", "1185", "1192", "1197", "1272", "1484"),
        founded_on=("208", "209", "210"),
        files=("adaptive_apex/testing/containment.py", "adaptive_apex/research/forward_feedback.py", "adaptive_apex/research/forward_edge_check.py", "adaptive_apex/testing/budget_estimator.py"),
        tier=2,
        note="found while wiring addendum 665's decision 3 (F02, addendum of 2026-10-12); a unit fix changes a CHECK, so it is its own act under R3 DECLINED PROPOSALS at intake — F20-HEALTH-ESTATE: a health checker's reach, not a forward cost comparison; F50-PASS-CANNOT-BE-REVOKED: revocation of a pass, not the units a cost test compares.",
    ),
    Cluster(
        key="F69-GHOST-MATCH-UNANCHORED",
        mechanism="the ghost walker identifies a loop process by an unanchored command-line substring, not by the loop script being what python runs, so non-loop processes are killed",
        rows=("211",),
        founded_on=("211",),
        files=("scripts/daemon_manager.py",),
        tier=2,
        note="Anchor the match to python's SCRIPT argument (the first non-option argv) under this repo's scripts/ directory; prove it on the measured case (a pytest argv naming a loop file) and on a real ghost (a stale loop script with no pid file) before arming. DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 is the creation loop's hunt allocator; this is the daemon manager's process identity; F28-LIVE-PATH-RESIDUE: F28 is the live order path's residue (locks, partial fills); this kills non-loop processes by a command-line match; F32-REGIME-LOOPS-NOT-RUNNING: F32 was two loops never registered; here a registered manager kills processes that are not loops at all.",
    ),
    Cluster(
        key="F70-DATA-GAP-OPEN-ITEMS",
        mechanism="`adaptive_apex/research/data_gaps.py` holds one open item per distinct missing data input the creation gate parks cells on (more history, a clean series, a field the rule reads); each item's opportunity cost is the refreshed gap fold, and the item closes when its kind has no parked cell and no SHORT near-miss",
        rows=("212", "213", "243", "261", "271", "272", "273", "274", "285", "784", "816", "1114", "1437", "1442", "1520", "1522", "1549", "1552", "1601"),
        founded_on=("212", "213"),
        files=("adaptive_apex/research/data_gaps.py", "data/loop_state/bg_data_gap_state.json"),
        tier=2,
        note="These are DATA acts, not code fixes: sourcing deeper history (development-only extensions, the holdout boundary fixed by date), refetching or recording what repairs a defective series, adding a field source. Rank by the fold's tier-1 count first. A kind with parked cells and no item reads OPEN ITEM OWED in the fold and `tools/data_gaps.py --draft` writes its door draft.",
    ),
    Cluster(
        key="F71-PERMISSION-OWNERS-DISAGREE",
        mechanism="the compliance permission records (ruling, pre-trade gate, class sign-off, external standard) disagree about what is permitted",
        rows=("221", "789"),
        founded_on=("221",),
        files=("adaptive_apex/compliance/sharia.py", "data/compliance/authority_signoff.json"),
        tier=3,
        note="TOUCHES COMPLIANCE and needs a Sharia-authority ruling before any code moves. AMOS is Sharia-SCREENED, never compliant. DECLINED PROPOSALS at intake — F13-BREADTH-AND-THEME: F13 READS the permissions to derive theme reachability; this fault is a disagreement among the permission OWNERS themselves, and its resolution is a Sharia ruling, not a breadth or theme mechanism.",
    ),
    Cluster(
        key="F72-FILL-CAPTURE-UNSCHEDULED",
        mechanism="the venue fill capture (`scripts/capture_venue_telemetry.py`) has no scheduled runner, so every reader of the captured fills (the book ladder in `adaptive_apex/testing/venue_book.py`) reads UNMEASURED",
        rows=("227", "530", "798", "904", "992", "1017", "1036", "1106"),
        founded_on=("227",),
        files=("scripts/capture_venue_telemetry.py", "adaptive_apex/testing/venue_book.py"),
        tier=2,
        note="Logged from addendum 686's stated limit. Scheduling a venue-reading script needs the read-only keys in the daemon environment and the gateway login for IBKR; the Kraken half can run alone. DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: the hunt's shape allocation in the creation loop; shares only daemon_manager.py, no producer scheduling in its mechanism; F28-LIVE-PATH-RESIDUE: the live order path's lifecycle and account lock; this is an unscheduled fill-capture producer feeding the forward book, not order handling; F32-REGIME-LOOPS-NOT-RUNNING: names the two regime loops specifically and is folded (L24, CL-123); this producer is a forward-evidence capture, not a regime loop.",
    ),
    Cluster(
        key="F73-KILL-SWITCH-MISSING-DEFAULT",
        mechanism="`adaptive_apex/runtime/kill_switch.py` reads a missing switch file as trading enabled while a corrupted one fails closed",
        rows=("230", "250", "251", "252", "260", "267", "268"),
        founded_on=("230",),
        files=("adaptive_apex/runtime/kill_switch.py",),
        tier=1,
        note="Needs Hussain's ruling on the default before code moves. Raised by addendum 687 honest limit (7) and the CL-167 ruling note under addendum 665.",
    ),
    Cluster(
        key="F74-STANDING-REDS-UNOWNED",
        mechanism="tripwire tests that fire on a real change are recorded in each suite note as baseline reds and routed to no owner, so the trip is never acted on",
        rows=("239", "316", "317", "318", "319", "320", "321", "322", "341", "364", "508", "509", "510", "511", "512", "513", "752", "757", "832", "833", "835", "855", "863", "868", "870", "871", "884", "958", "961", "980", "1136", "1161", "1162", "1380", "1445", "1453", "1457", "1628", "1600"),
        founded_on=("239",),
        files=("tools/known_failures.py",),
        tier=3,
        note="Logged 2026-10-13 from the suite notes of addenda 681-698; one row per pin may be split out when folded.",
    ),
    Cluster(
        key="F75-WEEKLY-JOB-RERUNS-ON-RESTART",
        mechanism="a standing loop with a boundary cadence runs its job on process start and then sleeps its interval, keeping no record of the last run, so every restart of the daemon re-runs a weekly job",
        rows=("245", "353"),
        founded_on=("245",),
        files=("scripts/cost_sensitivity_weekly.py", "scripts/daemon_manager.py"),
        tier=3,
        note="Read the last summary's date (it is already written) and sleep the remainder. The restart churn that triggers it is F22's (the uncommitted-restart row); fixing either one alone reduces the waste but does not remove it. DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 is the creation loop's hunt allocator; this is a weekly health job's cadence; F22-HARNESS-HYGIENE: F22 holds harness and daemon-manager behaviour (what a restart picks up, CL-244); this fault is the weekly job's own schedule: it keys its run on process start and keeps no record of its last run, so it re-runs on ANY start, whatever caused it - the fix is in the job, not the manager; F28-LIVE-PATH-RESIDUE: F28 is the live order path's residue (locks, partial fills); this is no order path; F32-REGIME-LOOPS-NOT-RUNNING: F32 was two loops never registered; this loop is registered and runs too often.",
    ),
    Cluster(
        key="F76-BREADTH-RULING-WORDS",
        mechanism="a ruled breadth or theme rule (addendum 533) whose words, built as written, cannot do what the rule is for",
        rows=("246", "247", "266"),
        founded_on=("246", "247"),
        files=("adaptive_apex/research/breadth_admission.py", "adaptive_apex/research/theme_coverage.py"),
        tier=3,
        note="Rulings first: each row needs Hussain's ruling before any code moves; F13 (L62) built the rules as worded and measured the gap. DECLINED PROPOSALS at intake — F13-BREADTH-AND-THEME: F13 is folded in the same act as L62 and builds the rules as worded; this row is the ruling the words owe, which the fold cannot take.",
    ),
    Cluster(
        key="F77-BREADTH-RECORD-UNSCHEDULED",
        mechanism="a ruled periodic breadth measurement with no scheduler and no due alarm",
        rows=("248",),
        founded_on=("248",),
        files=("tools/breadth.py", "adaptive_apex/health/scheduler.py"),
        tier=2,
        note="Wire the yearly record to the heavy tier with a due receipt; never read the clock inside the record.",
    ),
    Cluster(
        key="F78-ASK-TIER-RATCHET",
        mechanism="the ask tier's standing ratchet (ruling e) cannot leave COMMANDS: its only re-earn path needs ratings the stood-down gate prevents",
        rows=("270", "1689"),
        founded_on=("270",),
        files=("adaptive_apex/alerts/ask.py", "adaptive_apex/alerts/telegram.py", "scripts/loop_alerts.py"),
        tier=2,
        note="Needs Hussain's ruling on the re-earn path before any build; break-test the chosen path with the real compute_rung (artifacts/breaktest_cl265_2026-10-15/sim.py is a start). DECLINED PROPOSALS at intake — F22-HARNESS-HYGIENE: F22 is harnesses contaminating what they measure; this is a ruled recovery path that cannot fire; F58-TRACKED-LIVE-STORES: F58 is live stores out of git and what their loss does; this ratchet is absorbing with every file intact.",
    ),
    Cluster(
        key="F79-VENUE-FILL-FIELDS",
        mechanism="a live venue adapter returns a fill without a field the forward stage's realised-cost reading needs, so that venue's fills are counted and never costed (IBKR: the commission)",
        rows=("277", "278", "713", "1145", "1350", "1351", "1434"),
        founded_on=("277",),
        files=("adaptive_apex/execution/live_ibkr_adapter.py",),
        tier=3,
        note="logged by F68's CL-276 fold (2026-10-15), which defined a venue fill's cost and found IBKR's adapter reads no commission DECLINED PROPOSALS at intake — F28-LIVE-PATH-RESIDUE: F28 is the live lifecycle's short-fill latch and the two-runner account lock; this is a field the adapter never reads from the venue; F63-EXECUTION-LATENCY-UNMEASURED: F63 measures signal-to-fill delay; this is the fill's explicit cost, not its timing; F68-FORWARD-COST-BASIS: F68 pairs figures in different units or names two quantities with one word; this is a venue field never read, and the cost definition F68 needed is built (CL-276).",
    ),
    Cluster(
        key="F80-CAPTURE-HOLE-BACKFILL",
        mechanism="a coverage hole on a bounded-lookback venue (IBKR, 7 days) has no backfill act, so the venue book reads UNMEASURED for every later day",
        rows=("280", "712"),
        founded_on=("280",),
        files=("adaptive_apex/connectors/fill_capture.py", "adaptive_apex/connectors/ibkr_state_provider.py"),
        tier=3,
        note="Logged by the F72 fold (CL-227) from its own rule R-F72-3. The route is a longer-window venue read (Portfolio Analyst transactions or a Flex statement) recorded as a backfill act with its provenance, or an attested empty window; every one needs the IBKR gateway login Hussain deferred to the end of the order on 2026-09-23. DECLINED PROPOSALS at intake - F72-FILL-CAPTURE-UNSCHEDULED: its mechanism is a producer that never ran, now running; this is a window the producer cannot reach even when it runs. F79-VENUE-FILL-FIELDS: a venue field never read from a fill the estate holds; this is fills the estate can never hold. DECLINED PROPOSALS at intake — F28-LIVE-PATH-RESIDUE: the live order path's lifecycle; this is forward-evidence capture, not order handling; F72-FILL-CAPTURE-UNSCHEDULED: its mechanism is a producer with no scheduled runner, now scheduled; this fault is a window the running producer cannot reach; F79-VENUE-FILL-FIELDS: a venue field never read on a fill the estate holds; this is fills the estate cannot hold at all.",
    ),
    Cluster(
        key="F81-US-EQUITY-SPREAD-POINT",
        mechanism="the registry's liquid US-equity spread point is one tick at the derivation day's price: it ignores price moves and is a lower bound, not an estimate, of the effective spread",
        rows=("281",),
        founded_on=("281",),
        files=("adaptive_apex/execution/cost_registry.py", "adaptive_apex/execution/spread_estimate.py"),
        tier=2,
        note="READ-MOSTLY on the registry: a change to a registered schedule is a dated cost act with its own evidence. The pre-registered measurement is the IBKR quote sampler (scripts/ibkr_quote_spread.py) on a stratified subset, which needs the operator's gateway login. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost INPUT (what the loop charges); this is a registered schedule's own figure, which every consumer reads, and changing it is a registry cost act outside creation.",
    ),
    Cluster(
        key="F82-NON-US-EQUITY-COST",
        mechanism="no published commission schedule is registered for any non-US equity venue, so creation cannot floor or derive a non-US equity's cost",
        rows=("282", "300", "805"),
        founded_on=("282",),
        files=("adaptive_apex/research/cell_cost.py", "adaptive_apex/execution/cost_registry.py"),
        tier=3,
        note="Each exchange's IBKR tier is a primary-sourced, dated read (the fx and US builders are the precedent); whether the account may trade a venue at all is asset_access's question first. Start with the exchanges the universe holds most of: HK, TO, TSE. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10's US derivation is done; this needs NEW venue schedules (a registry cost act per exchange), not a change to creation's cost route; F81-US-EQUITY-SPREAD-POINT: F81 corrects an EXISTING US schedule's spread point; this needs schedules that do not exist for non-US venues, starting with their commissions.",
    ),
    Cluster(
        key="F83-FEE-LADDER-TEST-DATE",
        mechanism="a fee-ladder test hard-codes a future known_by against an append-only live ledger, so the calendar alone turns it red",
        rows=("283",),
        founded_on=("283",),
        files=("tests/test_fee_ladder.py", "adaptive_apex/execution/fee_ladder.py"),
        tier=3,
        note="Repairing a CHECK: its own act, never inside a build (R3). Derive the past-the-window date from `_newest_measured()` plus the window, as the file's helper already does for its staleness tests.",
    ),
    Cluster(
        key="F85-US-REALTIME-ENTITLEMENT",
        mechanism="the IBKR account carries no US realtime market-data entitlement, so no US quote can ever be COUNTED by the sampler and every quote-measured US figure stands on delayed data",
        rows=("711", "741", "797", "1044", "1455"),
        founded_on=("711",),
        files=("scripts/ibkr_quote_spread.py", "adaptive_apex/execution/spread_estimate.py"),
        tier=3,
        note="Hussain's account act, not engineering's: enable the free Cboe One / IEX non-consolidated feed (recommended first, F81 note section 7) or the paid consolidated NBBO. Once entitled, the closer is the realtime sampler on a stratified US subset (F10 and F81 pre-registered experiment), which then re-registers AMD and CHRW as a measured v3. DECLINED PROPOSALS at intake - F10-LOOP-COST-INPUT: creation's cost INPUT; this is a venue entitlement no code path can supply. F81-US-EQUITY-SPREAD-POINT: F81 corrected the registered point on the delayed record; this is what stops the record becoming realtime. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost input (what the loop charges); this is a venue market-data entitlement on the account that no code path can supply, and its owner is Hussain. MOVED 2026-12-21 (session A2, ledger addendum 1798, Hussain's standing rule: a kept-kind row moves out into its own parked cluster): CL-286, this cluster's founding row and a kept kind (live orders or money: the account entitlement), moved to F350-IBKR-US-FEED-ENTITLEMENT; founded_on re-pointed to CL-711, the first remaining row. The mechanism above still names the entitlement, which the remaining rows' US and E2-3 measurements wait on; CL-286 still waits for his ruling.",
    ),
    Cluster(
        key="F84-QUOTE-SAMPLER-SESSION",
        mechanism="the quote sampler counts a sample by the venue's GRADE (realtime only) while the defect it guards against is the SESSION, so regular-hours delayed quotes are dropped and a realtime pre-open indicative would be counted",
        rows=("287",),
        founded_on=("287",),
        files=("scripts/ibkr_quote_spread.py", "adaptive_apex/execution/spread_estimate.py"),
        tier=3,
        note="The session-aware reader already exists (spread_estimate.quote_rth_summary, F81): the fix makes the sampler's own counted statistic use the same session rule and record the grade beside it, never merging delayed into the realtime median. DECLINED PROPOSALS at intake - F10-LOOP-COST-INPUT: creation's cost input; this is a measurement tool's counting rule. F81-US-EQUITY-SPREAD-POINT: F81 is the registered point; this is the instrument that measures it, which F81 read around rather than changed (R3). DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost input (what the loop charges); this is a measurement tool's counting rule, which no creation path reads; F85-US-REALTIME-ENTITLEMENT: F85 is an account entitlement (no US quote can be realtime on this account); this is the sampler's counting rule, which drops regular-hours delayed quotes and would count a realtime pre-open one whatever the entitlement.",
    ),
    Cluster(
        key="F86-WORK-ORDER-RETIREMENT",
        mechanism="`adaptive_apex/health/fix_loop.py` - a health work order retires only through a fix-loop row's three-quiet-day close: nothing keys an order to the register row or fault id that fixes it, and an order that goes quiet before the loop ever opened a row for it is never closed",
        rows=("291", "293", "294", "296"),
        founded_on=("291", "293", "294", "296"),
        files=("adaptive_apex/health/fix_loop.py", "adaptive_apex/health/work_orders.py", "adaptive_apex/governance/done_index.py", "adaptive_apex/governance/id_registry.py"),
        tier=2,
        note="Research and break-test first (assignment from Hussain via amos-assistant, 2026-10-16). A row's DONE may retire an order only where the order's own detector agrees; DONE with the condition still firing is a FALSE-DONE finding, never a close. DECLINED PROPOSALS at intake — F21-GOVERNANCE-TOOLING: its mechanism is the register tooling's own reading of rows; this fault is the health estate's work orders having no key to those rows, a join the health side lacks; F27-FAULT-INTAKE: its mechanism is the fault log's intake door; this fault is downstream of intake, in how a health order retires, and the door is used unchanged; F41-STRUCK-HEADING-PARSE: its mechanism is parsing struck headings in done_index; this fault does not concern parsing, only that no health module reads the verified-DONE set at all.",
    ),
    Cluster(
        key="F87-OCCASION-STALE-EVIDENCE",
        mechanism="`adaptive_apex/research/regime_proposals.py`'s occasion and restoring value are computed over the whole labelled history, while the labeller they judge has a bounded memory; evidence older than the labeller's depth describes a labeller state that no longer exists",
        rows=("295", "714"),
        founded_on=("295",),
        files=("adaptive_apex/research/regime_proposals.py", "scripts/mc_f59_regime_proposals.py"),
        tier=3,
        note="Measure before choosing a remedy: an occasion over the labeller's own depth (1,008 bars) has an effective sample near 40 at the measured inflation, which F59's §7 says cannot carry the test. So shortening the occasion window trades staleness for power, and the trade must be measured on the stale and material worlds of `scripts/mc_adopt_under_cooldown.py`, not argued. Contingent in practice on addendum 763: while nothing is applied the forward heads already expose stale raises DECLINED PROPOSALS at intake — F32-REGIME-LOOPS-NOT-RUNNING: F32 is a loop with no lifecycle; this fault holds on any single sweep that does run; F60-REGIME-WINDOW-UNBOUNDED: F60's mechanism is the LABELLER's threshold window, and it is folded and correct; this is the OCCASION's evidence window over the labeller's output, a different window in a different function; F65-OCCASION-SIZE-LONG-MEMORY: F65 is the coverage test's SIZE under long-memory volatility, which holds on any window; this is WHICH bars the test reads, and it bites on Markov worlds where F65's size is correct.",
    ),
    Cluster(
        key="F88-CREATION-E-FORM",
        mechanism="`research/spawn.py` — the §E form the creation loop owes before judging is built from a constant table, dropped after spawn, missing E15 and the R1 bases, and internally contradictory on four families",
        rows=("298",),
        founded_on=("298",),
        files=("adaptive_apex/research/spawn.py", "scripts/loop_background.py", "adaptive_apex/testing/intake.py", "adaptive_apex/research/creation_completeness.py"),
        tier=2,
        note="Addendum 767 Part 2's direction (Hussain, raised 2026-10-16). Research and gate by prod-7a: research/R-CREATION-COMPLETENESS.md, scripts/mc_creation_completeness.py. Gate or record is a ruling. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set; this precedes the judge; F05-SPAWN-ROUTE-AND-EDGE-MAP: F05 is which creation ROUTES reach spawn and the edge-map constant; this is the content of the §E form spawn writes and drops; F06-TRIAL-REGISTRY-BLANK-SLOTS: F06 is two declared Trial slots no writer fills; the §E form has no slot at all, and its gap is completeness and truth, not a blank slot.",
    ),
    Cluster(
        key="F89-SEASONALITY-WINDOW",
        mechanism="`run_specifications.r_seasonality` — the turn-of-month rule holds days 2-4, not the convention's last day plus first three",
        rows=("299", "569"),
        founded_on=("299",),
        files=("scripts/run_specifications.py",),
        tier=3,
        note="Found by prod-7a's 767 Part 2 research (the form cites E15a; the rule differs). A respawn under the corrected rule is a new trial (R-CL-22). DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set; this is one rule's window; F10-LOOP-COST-INPUT: F10 is the cost a cell is charged; F15-PREMIUM-AND-BUCKET-ROUTE: F15 is the premium and bucket routes.",
    ),
    Cluster(
        key="F91-SESSION-ACCOUNTABILITY",
        mechanism="`adaptive_apex/governance/assignments.py` (to be built) - cluster OWNERSHIP and its hand-off: nothing records which session owns a cluster, verifies the hand-off's DONE conditions mechanically, or notices a row logged into a finished cluster with no owner",
        rows=("305", "314", "315", "323", "324", "325", "335", "337", "338", "339", "340", "343", "344", "347", "350", "355", "356", "388", "400", "420", "431", "437", "452", "639", "640", "701", "750", "770", "772", "773", "818", "826", "843", "908", "982", "983", "985", "1000", "1002", "1680"),
        founded_on=("305",),
        files=("adaptive_apex/governance/assignments.py", "adaptive_apex/governance/handoff_check.py", "tools/handoff_check.py", "tools/log_fault.py", "adaptive_apex/health/assignment_health.py"),
        tier=1,
        note="Addendum 773, Hussain's ruling: a build handed to a session is FINISHED by that session, and a ruled row goes back to it in the same turn. Built by prod-18, handed by amos-assistant on 2026-10-17. The verifier is session-closable; the nightly re-verifies and reopens (addendum 665 ruling 2's shape). DECLINED PROPOSALS at intake — F27-FAULT-INTAKE: F27's mechanism is the door's own refusals and id issuance for a row's CONTENT; this is cluster OWNERSHIP and the hand-off's DONE, which the door will consult (inherit or refuse) but does not own, and whose verifier and nightly question sit outside the door.",
    ),
    Cluster(
        key="F92-CANDIDATE-BASIS-UNSTATED",
        mechanism="a hunted family's pre-registered candidate parameters have no R1 basis in any owner (no GRIDS comment, no E15a convention), so the recorded §E form can only name the gap",
        rows=("328",),
        founded_on=("328",),
        files=("scripts/loop_background.py", "scripts/run_specifications.py"),
        tier=3,
        note="Research each candidate's primary source (StochRSI's published levels, S147's own numbers, the divergence windows); where none exists the basis is stated as chosen a priori WITH the date it was recorded, never back-dated. Logged by the F88 fold (prod-7a). DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's own validation set; this is a candidate's missing provenance, which the judge never reads; F10-LOOP-COST-INPUT: F10 is the cost the loop charges a cell; this fault involves no cost, only an unwritten basis; F15-PREMIUM-AND-BUCKET-ROUTE: F15 routes premium and bucket families; this is three families' candidate basis, not a route; F88-CREATION-E-FORM: F88 is the form not being KEPT, carried or assessed; this is a basis that no owner ever wrote, which a recording build must name and cannot supply.",
    ),
    Cluster(
        key="F93-FX-CONVERSION-UNCHARGED",
        mechanism="no cost source charges the currency conversion a trade outside the account's base currency pays",
        rows=("330", "398", "403"),
        founded_on=("330",),
        files=("adaptive_apex/execution/cost_registry.py", "adaptive_apex/research/cell_cost.py"),
        tier=2,
        note="Found by F82 / CL-282 (prod-e0, 2026-10-19); R-CL282-2 holds creation consistent with the registry until this is ruled. The ruling is the account's currency practice; the build is one registry leg plus the creation switch. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost route; this is a leg missing from the registry itself; F81-US-EQUITY-SPREAD-POINT: F81 is the US spread point; F82-NON-US-EQUITY-COST: F82 derives non-US commissions and taxes; the conversion gap is estate-wide, US names included.",
    ),
    Cluster(
        key="F94-ROLL-READS-PRINT-BOUNCE",
        mechanism="Roll's identification test cannot tell a quoted spread's bounce from bad or auction prints in the vendor's bars",
        rows=("331",),
        founded_on=("331",),
        files=("adaptive_apex/execution/spread_estimate.py",),
        tier=3,
        note="Found by F82 / CL-282 (prod-e0, 2026-10-19) on GMAB.CO. Research the high-frequency cleaning literature (Brownlees and Gallo 2006) and plant bounce worlds before changing the estimator. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost route, not the estimator's input; F81-US-EQUITY-SPREAD-POINT: F81 is the registered US spread point, a quote statistic, not Roll's identification; F82-NON-US-EQUITY-COST: F82 is the non-US fee table; the estimator defect is venue-independent.",
    ),
    Cluster(
        key="F95-PAPER-FX-NOTIONAL-FREE",
        mechanism="paper charges fx a notional-free class fraction, so a per-order minimum that binds at the traded size never reaches the charge",
        rows=("332", "345", "801"),
        founded_on=("332",),
        files=("scripts/t1_paper_run.py", "adaptive_apex/testing/asset_access.py"),
        tier=2,
        note="Found by F82 / CL-300 (prod-e0, 2026-10-19). The registry already resolves at the notional (cost_dial.resolve_cost_dial); the fix is to price paper's fx legs at the traded notional through it, then measure the four fx strategies' forward scores before/after. DECLINED PROPOSALS at intake — F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward series' oversampling and evidence reading, not what a paper leg is charged; F47-HELD-BOOK-SERIES-KEY: F47 is which cached file a money-path reader loads, not cost; F57-ISUS-RESEARCH-PROXY: F57 is the research proxy series for ISUS, not the fx charge.",
    ),
    Cluster(
        key="F96-SUITE-WRITES-REPO-CACHE",
        mechanism="suite tests write into the repo's own cache folder, and a test that keys its skip on that folder's existence turns red by order",
        rows=("333", "483", "776"),
        founded_on=("333",),
        files=("tests/test_f43_trusted_prefix.py", "adaptive_apex/data_vendors/market_data.py"),
        tier=2,
        note="Found by F82 (prod-e0, 2026-10-19) comparing suites in two clean worktrees. Two halves: key the skip on the series files the test reads, and find the tests that publish vintages without redirecting the cache folder. Re-scoped 2026-11-12 by A3 on amos-assistant's word (research/R-F96-suite-writes-repo-cache.md sections 2 and 3): F96 keeps M1 (market_data.vintage_path keys the ledger on the stem in one global folder) and M2 (the f43 skip); CL-386 moved to F165, CL-387 and CL-389 to F166. The owner file was fingerprint.py, which is not the defect's; it is market_data.py. Tier 3 to 2: CL-483 is restated with a production half, the presample and fx-candle stores writing into the loop series' own ledgers, a record the holder-restatement reader consumes, and no HC question reads ledger integrity.",
    ),
    Cluster(
        key="F165-M11-HARNESS-PAPER-TEST-LOG",
        mechanism="the M11 scenario harness builds its paper recorder on a cwd-relative default folder, so every suite run appends planted paper trades to the live artifacts/paper_test log, which nothing reads",
        rows=("386",),
        founded_on=("386",),
        files=("adaptive_apex/scenarios/apex_harness_m11.py", "adaptive_apex/runtime/trade_recorder.py"),
        tier=3,
        note="Opened 2026-11-12 by A3, re-clustered out of F96-SUITE-WRITES-REPO-CACHE on amos-assistant's word (research/R-F96-suite-writes-repo-cache.md section 2, M3). Held by amos-assistant for Hussain's hand. The live decisions.jsonl read 4,400,889,276 bytes on 2026-11-12. Thread an output root through _h2_drive; check every TradeRecorder default (PaperBot's is the same hazard, latent). What happens to the rows already appended is a ruling (append-only record).",
    ),
    Cluster(
        key="F166-LOOP-STAGES-LIVE-ROOT",
        mechanism="the creation loop's stage functions are bound to REPO-rooted stores with no root parameter, and the creation gate caches its context per root across calls, so a test that drives one stage writes the live gate state and, by order, the live park store",
        rows=("387", "389"),
        founded_on=("387",),
        files=("scripts/loop_background.py", "adaptive_apex/research/creation_gate.py", "adaptive_apex/research/data_gaps.py"),
        tier=3,
        note="Opened 2026-11-12 by A3, re-clustered out of F96-SUITE-WRITES-REPO-CACHE on amos-assistant's word (research/R-F96-suite-writes-repo-cache.md section 2, M4). Held by amos-assistant for Hussain's hand. A root parameter on the stages in the shape ScopeContext(root=...) already uses; _CTX keyed or cleared per root. Each fix shrinks tests/live_store_exemptions.json, which is the closing evidence.",
    ),
    Cluster(
        key="F169-VINTAGE-LEDGER-RESIDUE",
        mechanism="the live vintage ledgers still hold the rows CL-483's mechanism wrote before its fix (planted test rows, orphan ledgers, the subfolder stores' rows interleaved into the loop series' ledgers), and no reader tells them from real vintages",
        rows=("686",),
        founded_on=("686",),
        files=("adaptive_apex/data_vendors/market_data.py",),
        tier=2,
        note="Opened 2026-11-12 by A3, out of F96-SUITE-WRITES-REPO-CACHE so the F96 fix can fold while this waits on Hussain's ruling (amos-assistant's word). Which append-only remedy clears the residue: (a) filter in read_vintages, (b) an appended VOID row per classified row, (c) freeze and restart. Station 5 break-tests all three on the live ledgers BEFORE he is asked: plant the classification against the census in research/R-F96-suite-writes-repo-cache.md section 1, and for each option measure what each reader then reads, what it misses, and whether a classification error is reversible.",
    ),
    Cluster(
        key="F97-SCORECARD-TRUNCATED",
        mechanism="the scorecard workbook is saved in place (truncate then write), so an interrupted save leaves a torn book that every reader of the working tree fails on, silently",
        rows=("334",),
        founded_on=("334",),
        files=("adaptive_apex/testing/grey_writer.py", "scripts/regenerate_scorecard.py", "scripts/t1_paper_run.py"),
        tier=1,
        note="Find the writer first (the 2026-10-14 19:15:04 save); do not restore or check out the book until then (CL-167). Then: every workbook save goes temp-then-durable_replace; T1's repeated rc 1 must alarm. Logged by prod-7a for amos-assistant to assign. DECLINED PROPOSALS at intake — F16-PAPER-AND-FORWARD-EVIDENCE: F16 is what paper and forward evidence MEANS; here T1 is stalled only because the book it opens is torn by an in-place save; F20-HEALTH-ESTATE: F20 is the health checker's reach; the mechanism here is a workbook writer truncating its own file, which the checker would only observe; F23-TESTING-ENGINE-LOG: F23 is the live order engine's journal and venue errors; this is a torn spreadsheet the paper stage reads, no order path is involved.",
    ),
    Cluster(
        key="F98-IN-PLACE-STORE-WRITES",
        mechanism="standing loops rewrite stores in place (truncate then write) while the daemon manager restarts them with a forced tree kill, so a restart, crash or power loss mid-write leaves a torn store",
        rows=("336", "351", "438", "544", "672", "732", "1418", "1475", "1486"),
        founded_on=("336",),
        files=("adaptive_apex/runtime/durable_replace.py", "scripts/daemon_manager.py"),
        tier=2,
        note="The candidate build Hussain agreed with R-F97-3 (addendum 816): a census of in-place store writes under every loop in LOOPS (the tester's three are fixed in F97), each moved to durable_replace.write_json or an append; pinned by a test like tests/test_f97_book_retired.py's in-place check. Logged by prod-f7 for amos-assistant to carry to the build orders. DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 is the creation loop's search by rule shape; this is how any loop's store is written to disk and torn by a forced restart kill; F10-LOOP-COST-INPUT: F10 is the cost a creation cell is charged; this is a store write that a tree kill can tear, whatever the store holds; F22-HARNESS-HYGIENE: F22 is harnesses and daemons contaminating what they measure; here a writer truncates its own store and a forced kill mid-write leaves it torn, nothing is contaminated.",
    ),
    Cluster(
        key="F100-VAULT-READERS-UNPINNED",
        mechanism="tests that read the vault WORKING COPY where their verdict should be a function of the repo commit - the CL-335 class beyond the two ratchet tests R-CL335-1 pinned; the pinned reader `id_registry.build_index_at` exists",
        rows=("342", "462"),
        founded_on=("342",),
        files=("tests/test_register_schema_conformance.py", "tests/test_register_size_conformance.py", "tests/test_register_row_shape.py", "tests/test_register_order_is_derived.py", "tests/test_id_registry.py"),
        tier=2,
        note="Logged by prod-49 under F91's CL-335 build, as addendum 819's LEFTOVERS line requires. Each reader is a check change (R3), so the row waits on a ruling. DECLINED PROPOSALS at intake — F27-FAULT-INTAKE: F27 owns the door's refusals and id issuance for a row's content; this is what a TEST reads; F46-REGISTER-SHAPE-UNWATCHED: F46 owns whether a register's shape is sound; this is whose bytes a test reads; F74-STANDING-REDS-UNOWNED: F74 owns which standing reds are owned and excused; this is why a test's verdict moves with another repository's working copy at all; F86-WORK-ORDER-RETIREMENT: F86 owns retiring health work orders by condition; unrelated beyond sharing id_registry; F91-SESSION-ACCOUNTABILITY: F91 owns cluster ownership and the hand-off verifier; CL-335 sat there because the verifier's T inherited the flip, and its ruling was scoped to two tests.",
    ),
    Cluster(
        key="F101-SIZER-OMITS-DEPLOYED-FLAT",
        mechanism="the evidence sizer reads the paper path's returns, which carry the paper charge only, while T2 restates every fill with the deployed size's fixed fee; the two readers of one fill disagree on its cost",
        rows=("346", "1039", "1183", "1384"),
        founded_on=("346",),
        files=("adaptive_apex/testing/evidence_sizing.py", "scripts/t2_live_run.py"),
        tier=3,
        note="Found by F95 / CL-332 (prod-07, 2026-10-20). Needs a ruling first (the needs_ruling cell). Sequence beside G10 CP-PAPER-SIG: under G10's condition 2 the twin charges the registry RATE, which widens the omission to the whole minimum, so G10's build should not land without this ruled. DECLINED PROPOSALS at intake — F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward series' oversampling and quiet-versus-stuck reading, both folded; this is which cost the sizer's returns carry; F20-HEALTH-ESTATE: F20 is the health checker's own reach and grading; this is a testing-engine cost basis; F50-PASS-CANNOT-BE-REVOKED: F50 is whether a T2 pass can be revoked; this is the cost basis of the sizing input.",
    ),
    Cluster(
        key="F102-FORWARD-AVERAGED-TRADING",
        mechanism="the forward stage (T0 parity, T1 paper, sizing) trades one grid point as a 0/1 signal and cannot carry the creation station's averaged position forward",
        rows=("348",),
        founded_on=("348",),
        files=("adaptive_apex/testing/t0_parity.py", "scripts/t0_parity_run.py"),
        tier=2,
        note="found by the F12 build (prod-2f); creation's station passes wait at intake until this lands DECLINED PROPOSALS at intake — F47-HELD-BOOK-SERIES-KEY: its mechanism is WHICH cached series file a held-book reader keys on; this is how a position is represented and traded forward, not which series is read; F57-ISUS-RESEARCH-PROXY: its mechanism is a research proxy series standing in for the traded instrument; this is the forward stage's 0/1 position on one grid point, whatever series it reads.",
    ),
    Cluster(
        key="F103-CACHE-PAIR-JOINT-READ",
        mechanism="a reader joins a cache CSV and its sidecar read at two moments outside the pair lock, without checking the sidecar's digest against the bytes read, so a publish between the reads pairs one series with another's record",
        rows=("359", "457", "807"),
        founded_on=("359",),
        files=("adaptive_apex/data_vendors/market_data.py", "adaptive_apex/series/trusted_series.py", "adaptive_apex/series/cache_provenance.py"),
        tier=3,
        note="Logged by prod-49 during F98 / CL-351 (the E2 experiment its research pre-registered). Remedy shape, untested: one door entry point returning the CSV text and the sidecar read under ONE pair-lock acquisition with the digest checked, used by every reader that joins the two; or a seqlock-style re-read on digest disagreement. DECLINED PROPOSALS at intake — F14-VENDOR-FETCH-AND-TIME: F14 is when the loop may ask a vendor again and whose time a market event is; this is two cache files read at two moments and joined; F23-TESTING-ENGINE-LOG: F23 is the testing engine's order-event log; this is a cache pair read outside its lock; F29-RESTATED-CACHES: F29 records which bytes a judged trial stood on across vendor restatements; this is a read joining two files of DIFFERENT publishes inside one process, no restatement involved.",
    ),
    Cluster(
        key="F104-NO-BACKUP",
        mechanism="nothing copies the estate off its one disk: the repo branch, the vault and the evidence branch are hundreds of commits ahead of their remotes and the live stores, releases and evidence snapshots exist on C: only",
        rows=("368", "472", "727", "749", "974", "1038", "1073", "1105", "1198", "1429", "1665"),
        founded_on=("368",),
        files=("adaptive_apex/governance/live_stores.py", "adaptive_apex/governance/evidence_snapshot.py"),
        tier=1,
        note="ruled build order, backup FIRST (addendum 859). research/SPLIT-breaktest.md section 9 Q1 and N3. DECLINED PROPOSALS at intake — F58-TRACKED-LIVE-STORES: F58 keeps live stores out of git so whole-tree git operations cannot rewind them; this gap is that nothing copies the estate off its single disk at all, a missing off-disk copy, not an in-tree rewind.",
    ),
    Cluster(
        key="F105-MONEY-PATH-ROOT-ANCHOR",
        mechanism="the money path's singletons (account lock, kill switch, order journal, live state) and its arming files resolve relative to the process cwd or travel with any copy of data/, so a second data root or a copied estate splits or inherits them",
        rows=("369", "373", "374", "375"),
        founded_on=("369", "373", "374", "375"),
        files=("adaptive_apex/runtime/account_lock.py", "adaptive_apex/run_live_loop.py", "adaptive_apex/run_paper_live_loop.py", "adaptive_apex/run_live_bot.py"),
        tier=1,
        note="must land before any second data root (ruled order, addendum 859). research/SPLIT-breaktest.md section 5 plants. DECLINED PROPOSALS at intake — F26-ORDER-RACE-CLASSIFIER: F26 classifies races between order events inside one runner; this gap is two runners on two data roots each believing they hold the account, a path-resolution defect, not an event race; F28-LIVE-PATH-RESIDUE: F28 holds the live loop's short-fill latch and the one-runner lock as BUILT; this gap is that the lock's and switch's files resolve from the cwd, so a second root defeats a correct lock; F63-EXECUTION-LATENCY-UNMEASURED: F63 measures bar-close-to-fill delay from the order journal; this gap is the journal's default path being cwd-relative, a root-resolution defect, not a latency measurement; F73-KILL-SWITCH-MISSING-DEFAULT: F73 is how the switch READS a missing or corrupted file; this gap is WHICH file is read, resolved from the process cwd, so two data roots hold two switches and two locks.",
        after=("F104-NO-BACKUP — backup first (ruled order, addendum 859)",),
    ),
    Cluster(
        key="F106-SEALED-SUITE",
        mechanism="the suite and the gates run where data/ is the live store and tests read or silently skip on live store content, so a test run is not isolated and a sandbox run hides tests",
        rows=("378", "411", "412", "566", "660"),
        founded_on=("378",),
        files=("conftest.py",),
        tier=2,
        note="research/SPLIT-breaktest.md sections 2-3 (sandbox 9,760 / live copy 9,880 passed of 10,015). DECLINED PROPOSALS at intake — F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors the money-path singletons and arming files to the live root; this gap shares a file with it but is a different mechanism, where the test suite runs and what store content tests depend on; F109-ADOPT-AUTHORITY: F109 is who may ADOPT a release and how that is checked; this gap is where the test suite RUNS and what data it reads, a test-isolation defect that shares tools/release.py only because run_suite lives there; F22-HARNESS-HYGIENE: F22 is harnesses and gates that contaminate or misread what they measure (the gate comparison, scratch runners); this gap is the suite itself depending on live store content and skipping silently, which a sealed run must fix in the tests, not in the gate.",
        after=("F105-MONEY-PATH-ROOT-ANCHOR — money-path anchoring before any second data root (ruled order, addendum 859)",),
    ),
    Cluster(
        key="F107-CODE-IDENTITY",
        mechanism="records cannot name the code that wrote them: harness receipts carry no identity and a strict reader refuses a new key, the nightly grades from uncommitted bytes, and two code versions write one ledger",
        rows=("372", "376", "377", "1238", "1281", "1354"),
        founded_on=("372", "376", "377"),
        files=("adaptive_apex/health/ledger.py", "scripts/run_health_checker.py"),
        tier=2,
        note="research/SPLIT-breaktest.md section 8.",
        after=("F104-NO-BACKUP — backup first (ruled order, addendum 859)",),
    ),
    Cluster(
        key="F108-ENVIRONMENT-PINS",
        mechanism="the interpreter and packages are unpinned and a release stamp records no environment, so an upgrade changes live behaviour with no commit and no release",
        rows=("379", "1243", "1355"),
        founded_on=("379",),
        files=("requirements.txt", "requirements-dev.txt", "adaptive_apex/governance/release.py"),
        tier=3,
        note="research/SPLIT-breaktest.md section 9 Q2. DECLINED PROPOSALS at intake — F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors the money-path singletons and arming files to the live root; this gap shares a file with it but is a different mechanism, the release stamp recording no Python or package environment; F106-SEALED-SUITE: F106 is where the suite runs and which store content its tests read; this gap is the interpreter and packages being unpinned and unrecorded, which a sealed suite run inherits but does not cause; F109-ADOPT-AUTHORITY: F109 is the authority to adopt; this gap is that no release records or pins its Python and package environment, an environment-identity defect; F22-HARNESS-HYGIENE: F22 is harnesses and gates that contaminate or misread what they measure; this gap is unpinned packages changing live behaviour with no commit, which no harness causes.",
        after=("F104-NO-BACKUP — backup first (ruled order, addendum 859)",),
    ),
    Cluster(
        key="F109-ADOPT-AUTHORITY",
        mechanism="who may adopt is agreed, not enforced: --by is free text, the gate verdict is read from a mutable stamp in the release folder, and --interim bypasses it",
        rows=("367", "406", "407", "463", "665", "1244"),
        founded_on=("367",),
        files=("tools/release.py",),
        tier=2,
        note="research/SPLIT-breaktest.md section 9 Q9; enforcement by a second Windows account is Hussain's.",
        after=("F22-HARNESS-HYGIENE — the regression gate (CL-365, CL-366, CL-370, CL-371) before adoption rules build on it (ruled order, addendum 859)", "F104-NO-BACKUP — backup first (ruled order, addendum 859)"),
    ),
    Cluster(
        key="F110-LEARNED-GATE-CR007",
        mechanism="`adaptive_apex/reporting/l_emitter.py` `learned_gate` tests that five keys are non-empty where signed CR-007 requires five conditions (a parameter or label changed, citable window and n, a receipt, reproducible from the ledger)",
        rows=("381",),
        founded_on=("381",),
        files=("adaptive_apex/reporting/l_emitter.py", "tests/test_l_emitter.py", "tests/test_receipts_chain.py", "scripts/receipt_events.py"),
        tier=2,
        note="re-tiered 3 -> 2 on 2026-11-12 (session A4, amos-assistant's word that re-tiering is engineering): undetectable by the health estate, which station 3's a-priori rule reads as tier 2 (research/R-F110-learned-gate-cr007.md section 4, re-checked at build start: no HC. question reads the learned key); ruled in addendum 886, option (a). found by F22's CL-357 fold, 2026-10-23; a ruling first (Needs a ruling YES), then the gate and its two pins change together as one ruled act DECLINED PROPOSALS at intake — F22-HARNESS-HYGIENE: F22's mechanism is harnesses that contaminate what they measure; this is a published learning claim not held to its signed contract - CL-357's test repair shares only the file.",
    ),
    Cluster(
        key="F111-RULING-QUOTE-FALLBACK",
        mechanism="`adaptive_apex/governance/ruling_record.py` `segment_quote` falls back to the addendum's FIRST quote for a RULINGS segment with none of its own when the other quotes sit in the prose, so a non-answer can be bound as Hussain's ruling (5 old addenda measured)",
        rows=("384",),
        founded_on=("384",),
        files=("adaptive_apex/governance/ruling_record.py", "tests/test_record_ruling.py", "scripts/mc_cl382_ruling_quote.py"),
        tier=3,
        note="moved out of F35 by Hussain's ruling (ledger addendum 873, option a) so the ruled CL-382 fix could close; logged by prod-07 at the CL-382 fold; a ruling first (Needs a ruling YES: widen the refusal, keep the fallback, or refuse from a dated cut), researched and break-tested before it is presented",
    ),
    Cluster(
        key="F112-RELEASE-INTERPRETER-ISOLATION",
        mechanism="a release shares the one system interpreter with every session, so an install changes live behaviour; a per-release virtual environment would make the release's packages its own",
        rows=("385", "734", "1654"),
        founded_on=("385",),
        files=("adaptive_apex/governance/release.py", "tools/release.py", "scripts/daemon_manager.py"),
        tier=3,
        note="found by F108 (CL-379, research/R-F108-environment-pins.md section 7); F108 is the detection half DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 is the creation loop's hunt allocation by shape; it shares only the manager file, not the interpreter-isolation mechanism; F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors money-path singletons and arming files to the live root; this gap is the package environment the release imports from, shared with every session; F22-HARNESS-HYGIENE: F22 is harnesses and gates that contaminate or misread what they measure; this gap is the live release importing from a shared interpreter, which no harness causes.",
    ),
    Cluster(
        key="F113-RECEIPT-CHAIN-LOCK",
        mechanism="the receipt chain's append reads its tail and writes the next row with no lock, so concurrent writers fork it",
        rows=("393",),
        founded_on=("393",),
        files=("adaptive_apex/reporting/receipts.py",),
        tier=2,
        note="found by F109 (CL-367); the fix is pair_lock around verify-read-append, as adopt_authority.append_act does",
    ),
    Cluster(
        key="F114-STATED-GAPS-SHAPE",
        mechanism="a schedule's stated gaps declared as one string are split into characters by the estimate's tuple()",
        rows=("399", "688"),
        founded_on=("399",),
        files=("adaptive_apex/execution/cost_registry.py", "tests/test_cost_registry_isus_measured.py"),
        tier=3,
        note="Found by F93's build (prod-7a, 2026-10-26); the fix is one comma plus re-pointing one test's substring reading to the joined gaps, a check repair taken as its own act (R3). DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost route; this is the registry's own row shape, read identically by every consumer; F74-STANDING-REDS-UNOWNED: F74 owns standing red tests with no owner; this test is green and pins the defect; F81-US-EQUITY-SPREAD-POINT: F81 is the US spread point; this is ISUS's gap declaration.",
    ),
    Cluster(
        key="F115-BASKET-PAPER-ROUTE",
        mechanism="a multi-instrument hold the bucket verdict passes has no paper route: the tester's intake and engine take single-instrument strategies, and R-CL-27's pooled conventions are unruled for a basket hold",
        rows=("401",),
        founded_on=("401",),
        files=("adaptive_apex/research/premium_stage.py", "adaptive_apex/testing/intake.py", "adaptive_apex/testing/averaged_position.py"),
        tier=3,
        note="found building F15 (CL-75's bucket verdict, addendum of 2026-10-26); blocked on the R-CL-27 basket ruling before any build DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: the judge's validation set for cells; this is what happens AFTER a basket passes - the paper route; F02-GATES-THAT-CANNOT-FAIL: gates that cannot reject; the basket's doors do reject, the gap is the missing downstream consumer; F88-CREATION-E-FORM: the E-form record of a spawn; this is the paper route of a basket hold, which never passes spawn(); F97-SCORECARD-TRUNCATED: the scorecard workbook's truncation; this is a missing multi-instrument intake and engine.",
    ),
    Cluster(
        key="F116-RECEIPT-CHAIN-WATCH",
        mechanism="the receipt chain's posture is read by no alert, watcher or nightly question, so a chain that stops verifying stops receipts silently",
        rows=("405",),
        founded_on=("405",),
        files=("adaptive_apex/alerts/rules.py",),
        tier=2,
        note="found by F113 (CL-393); the posture is receipts.verify's word; an alert rule raising on a non-VALID, non-EMPTY chain is the shape DECLINED PROPOSALS at intake — F113-RECEIPT-CHAIN-LOCK: F113's mechanism is serialising the chain's writers; this is detecting a chain that stopped verifying for any cause, a reader-side alert; F23-TESTING-ENGINE-LOG: F23 is the testing engine log and its records; this is an alert on the receipt chain posture, read by no one today; F28-LIVE-PATH-RESIDUE: F28 is the live order path's residue (partial fills, account lock); this alert reads the receipt chain; F41-STRUCK-HEADING-PARSE: F41 is the ledger heading parser in the rulings rule; unrelated mechanism.",
    ),
    Cluster(
        key="F117-STAGE-CENSUS-RECEIPTS",
        mechanism="the loop-learning stage census's excluded folders contradict the live-store classification, so a store a loop fills is outside the census",
        rows=("414", "418", "419", "1507"),
        founded_on=("414",),
        files=("adaptive_apex/health/loop_stages.py",),
        tier=2,
        note="re-tiered 3 -> 2 on 2026-11-12 (session A2, amos-assistant's word that re-tiering is engineering): undetectable by the health estate, which station 3's a-priori rule reads as tier 2 (research/R-F117-stage-census-receipts.md station 3: a stopped receipt chain is outside stage 3, store freshness and the CL-405 alert alike, and a false stage-5 GREEN is seen by no other question). Station 1 restated CL-414: three more nightly questions read EXCLUDED_DATA_DIRS (store_liveness, row_integrity, store_invariants), so a fold that edits the constant moves four questions and its claim must cover them. found by F58 / CL-404 (2026-10-27). Removing receipts from EXCLUDED_DATA_DIRS moves H32 stage-3 grading for the tester and executor: measure the before and after on the live ledgers first",
    ),
    Cluster(
        key="F118-RELEASE-GATE-CLEARING",
        mechanism="a release build's gate cannot reach PASS on code alone: gates go stale when a later fold changes what they reach and nothing reruns them, a gate's verdict rests on estate state no record declares, the mc gates run in an export with no repository history, nine gates outrun the per-gate budget, and the suite comparison never grades a failing new item",
        rows=("421", "422", "423", "424", "425", "432", "436", "441", "444", "445", "449", "450", "461", "468", "469", "470", "471", "474", "477", "478", "515", "526", "535", "542", "543", "547", "548", "549", "550", "551", "562", "563", "564", "565", "567", "579", "585", "586", "587", "589", "590", "596", "597", "612", "613", "626", "627", "631", "735", "753", "841", "842", "860", "877", "909", "932", "956", "990", "1021", "1022", "1023", "1024", "1059", "1078", "1084", "1092", "1093", "1094", "1095", "1096", "1097", "1098", "1099", "1100", "1148", "1149", "1218", "1261", "1446", "1452", "1468", "1470", "1471", "1511", "1627", "1666", "1663", "1692", "1700"),
        founded_on=("421", "422", "423", "424", "425"),
        files=("adaptive_apex/governance/release_gates.py", "adaptive_apex/governance/suite_compare.py", "adaptive_apex/governance/handoff_check.py", "tools/release.py"),
        tier=2,
        note="handed to adaptive-apex-oneclick-prod-07 by Hussain, relayed verbatim by amos-assistant 2026-10-28: \"give the gate clearing work to prod 07\"; measured on r20261027-21e165f (built 2026-10-27 from 21e165fb, gate FAIL, not adopted) (the diagnostic build's hand-off, 2026-10-27). The six stale gates are repaired one per sec 46.3 act, never with a build. Candidate c of that hand-off (l_emitter.py:415) is WITHDRAWN: tests/test_vault_path.py EXEMPT names it as a display label nothing opens DECLINED PROPOSALS at intake — F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors money-path singletons to the live root; this shares tools/release.py only; F106-SEALED-SUITE: F106 is the suite reading live store content; this is the release GATE's own selection, comparison and budget, and the mc gates' export lacking history, which a sealed suite run does not exercise; F108-ENVIRONMENT-PINS: F108 is the interpreter and packages being unpinned; this shares tools/release.py only; F22-HARNESS-HYGIENE: F22 is harnesses that contaminate or misread what they measure; this is the release gate being unable to reach PASS on unchanged code because the gates it selects went stale, read state it does not declare, or ran where no .git exists. It shares release_gates.py only, and Hussain handed this body of work to one session by name; F91-SESSION-ACCOUNTABILITY: F91 is who owns a row and the hand-off record; this is what the fold's close RUNS, which shares handoff_check.py only.",
    ),
    Cluster(
        key="F119-S28-RELEASE-FLOW",
        mechanism="ARCH-06 section 28 v1.7 integration and release flow: the live-ready line and its promotion gate, the session-to-tree binding and the route refusals naming 28.F, the one worktree tool, and the nightly readers that detect what one account cannot prevent",
        rows=("426", "427", "428", "429", "580", "594", "605", "643", "649", "737", "767", "836", "883", "953", "960", "1027", "1031", "1298", "1302", "1303", "1564", "1567"),
        founded_on=("426", "427", "428", "429"),
        files=("adaptive_apex/governance/promotion.py", "tools/promote.py", "tools/release.py", "adaptive_apex/governance/session_binding.py", "tools/assignments.py", "tools/safe_commit.py", "tools/fold_claim.py", "adaptive_apex/governance/live_root.py", "adaptive_apex/governance/worktrees.py", "tools/worktree.py", "adaptive_apex/health/release_promotion.py"),
        tier=1,
        note="opened 2026-10-28 by adaptive-apex-oneclick-prod-2f from addenda 929-932, handed by Hussain via amos-assistant DECLINED PROPOSALS at intake — F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors the money-path root a release reads; this cluster builds the promotion line and the session-to-tree binding of ARCH-06 28.A-28.F, a different mechanism that only reads the live root; F106-SEALED-SUITE: F106 built the sealed suite as a runner; this cluster consumes its record as one leg of the promotion gate (28.B) and adds no change to how the suite seals a commit; F108-ENVIRONMENT-PINS: F108 pins the interpreter and packages a release runs on; the promotion line is about WHICH COMMIT may be exported, not which environment it runs on; F21-GOVERNANCE-TOOLING: F21 hardened what the commit route proves about the BYTES it lands; 28.F(ii) adds a refusal on WHO lands FROM WHICH TREE, read from the board, a different mechanism; F91-SESSION-ACCOUNTABILITY: F91 made every row and hand carry an owning session; 28.F binds a session to a TREE and refuses landings from any other, which F91's ownership never read.",
    ),
    Cluster(
        key="F120-NIGHTLY-OVER-ITS-LIMIT",
        mechanism="the nightly health run is longer than the time limit of the scheduled task that starts it, and nothing reads the task's own result",
        rows=("434", "726", "1029", "1056", "1263", "1476", "1490"),
        founded_on=("434",),
        files=("scripts/run_health_checker.py",),
        tier=2,
        note="found 2026-10-28 by F119 / CL-427 (prod-2f) while choosing where the daily promotion attempt runs DECLINED PROPOSALS at intake — F107-CODE-IDENTITY: F107 records WHICH CODE wrote a receipt; this is how LONG the run that writes them takes against its scheduler's limit, a different mechanism sharing run_health_checker.py only; F58-TRACKED-LIVE-STORES: F58 moves live stores out of git; this is the nightly's runtime against its task limit, sharing run_health_checker.py only; F66-ARTIFACT-RECORDS-UNGUARDED: F66 guards records under artifacts/; this is the scheduler cutting the nightly's process, sharing run_health_checker.py only.",
    ),
    Cluster(
        key="F121-AGENT-LAW-HOOKS",
        mechanism="the standing rules and the session's binding are presented by a Claude Code SessionStart hook and enforced at the shell by a PreToolUse hook that records (one report-only week, then refuses) each forbidden form into a locked refusal record, on which alone a four-rung sanction ladder acts (R-LAW-1, R-LAW-2, R-LAW-4)",
        rows=("446", "447", "448", "451", "458", "768", "1204", "1386", "1387", "1395"),
        founded_on=("446", "447", "448"),
        files=("tools/hooks/session_start.py", "tools/hooks/pre_tool_use.py", "adaptive_apex/governance/shell_law.py", "adaptive_apex/governance/sanction_ladder.py", ".claude/settings.json"),
        tier=1,
        note="handed by Hussain to adaptive-apex-oneclick-prod-2f as one cluster, relayed by amos-assistant 2026-10-28; settings wiring confirmed by Hussain at prod-2f's terminal DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: F119 binds a session to a tree and refuses landings at the commit route; this row is a Claude Code hook that presents clauses at session start, a different chokepoint (the harness, not git); F35-SITTING-RULING-ROUTE: F35 routes Hussain's rulings from the ledger to register cells; this row prints governing clauses into a session's context and records nothing about rulings; F91-SESSION-ACCOUNTABILITY: F91 attributes commits and closes hand-offs after the act; this cluster acts BEFORE the act at the shell, through Claude Code hooks, and Hussain handed the two hooks and the ladder as one cluster.",
    ),
    Cluster(
        key="F122-SIZE-BY-EVIDENCE-RULING",
        mechanism="the size-by-evidence shrink was built and wired PROVISIONAL with its pre-registered gate RED on a measured growth trade, and the ruling that decides it was raised in addendum 322's prose and routed to no row, ticket or sitting item",
        rows=("466",),
        founded_on=("466",),
        files=("adaptive_apex/testing/evidence_sizing.py", "scripts/mc_size_by_evidence.py"),
        tier=3,
        note="logged from the 2026-10-29 RED-gate triage of the release builds; a ruling first, then reading the RED as accepted on it DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: F101 is the sizer reading paper returns without the deployed fixed fee; this is the unrouted ruling on the shrink's growth trade, which no fee change touches; F111-RULING-QUOTE-FALLBACK: F111 is the ruling recorder binding the wrong quote to a GIVEN ruling; this ruling was never given, and the fix routes it, it does not change how a quote is bound; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward series' oversampling and quiet-versus-stuck reading; this is a ruling on the sizing rule's measured price, not the evidence it is fed.",
    ),
    Cluster(
        key="F123-SIZE-VERDICT-PREREG",
        mechanism="the size-aware-verdict break-test's pre-registration asks an exact zero of a Monte Carlo rate and a 95% bar its tested bound misses on the safe side, so the gate is RED by construction and its section 46.3 repair was never raised",
        rows=("467", "588"),
        founded_on=("467",),
        files=("scripts/mc_size_verdict.py",),
        tier=3,
        note="logged from the 2026-10-29 RED-gate triage of the release builds; a section 46.3 ruling first, its own act",
    ),
    Cluster(
        key="F124-RSI-FORM",
        mechanism="`scripts/run_specifications.py` `r_rsi` computes a different indicator from the one its docstring and its cited source name",
        rows=("485", "496"),
        founded_on=("485",),
        files=("scripts/run_specifications.py",),
        tier=2,
        note="found in the CL-473 build; a ruling first, then a re-judge of rsi_reversion's cells if Wilder's form is ruled DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01's mechanism is the judge's validation set and fill convention, not a rule's indicator; F04-SHAPE-MAP-COVERAGE: F04 maps rules to shapes and themes; this is the arithmetic inside one rule; F10-LOOP-COST-INPUT: F10 is the cost a cell is charged, not the rule's signal.",
    ),
    Cluster(
        key="F125-FORWARD-AUX-REPLAY",
        mechanism="the forward replay runs aux-fed rules without the series the creation judge registered for them",
        rows=("486", "663"),
        founded_on=("486",),
        files=("adaptive_apex/testing/t0_parity.py", "adaptive_apex/research/family_scope.py"),
        tier=2,
        note="latent until an aux-fed family passes; found in the CL-473 build DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set and fill convention; this is the forward replay's missing rule input; F04-SHAPE-MAP-COVERAGE: F04 maps rules to shapes, themes and scope; this is what the forward replay feeds a rule; F10-LOOP-COST-INPUT: F10 is the cost a creation cell is charged, not the forward replay's inputs; F102-FORWARD-AVERAGED-TRADING: F102 is station specs' fractional positions, not the rule's inputs; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward score's sampling and QUIET-versus-STUCK reading; this is the replayed rule's missing input, which F16's reader would see only as quiet; F47-HELD-BOOK-SERIES-KEY: F47 is which cached series file a reader stands on, not the auxiliary store.",
    ),
    Cluster(
        key="F126-J1-ORDER-WHILE-SHUT",
        mechanism="scenario J1-1's oracle and the live order session disagree on whether an order sent while the venue is shut (queued for the opening auction) is a breach",
        rows=("489",),
        founded_on=("489",),
        files=("adaptive_apex/scenarios/apex_harness_m11.py",),
        tier=3,
        note="Logged by F28's decline re-read (addendum 1016). Do not change R-CL479-1 to pass J1-1: R3 forbids changing a check in the same act as a build, and the repair route is section 46.3's. DECLINED PROPOSALS at intake — F23-TESTING-ENGINE-LOG: its mechanism is the venue contract and order journal, not a scenario oracle's reading of a session; F74-STANDING-REDS-UNOWNED: standing RED gates with no owner; this is a scenario-versus-ruling disagreement on a declined scenario; F96-SUITE-WRITES-REPO-CACHE: the suite writing the repo cache; shares a file only.",
    ),
    Cluster(
        key="F127-HOLD-ROUTE-IN-PASS-READERS",
        mechanism="readers of the creation pass ledger built for timing passes count `route: hold-premium` rows (CL-74, addendum 892) as if they were timing passes: the creation funnel reads a hold pass as the loop FLOWING, and the milestone's paper trail counts a hold row, which carries no g3 prediction, as due a g3 resolution",
        rows=("494", "495"),
        founded_on=("494", "495"),
        files=("adaptive_apex/health/creation_funnel.py", "adaptive_apex/health/milestone_score.py"),
        tier=3,
        note="Logged by prod-8a on Hussain's yes after the CL-481 learner research (relayed by amos-assistant, 2026-11-02); research only, no fix in the logging act. Held by amos-assistant for Hussain's hand. DECLINED PROPOSALS at intake: F118-RELEASE-GATE-CLEARING, F32-REGIME-LOOPS-NOT-RUNNING and F59-D7-CLASS-UNPROPOSED share a file only. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: the creation judge's validation set and fill pricing; this is a health reader's reading of the pass ledger, and it shares the ledger only; F09-LOOP-RECORD-UNTIMED: the creation loop's record timing and run ids; this is which pass rows a health reader counts, and it shares the ledger only; F10-LOOP-COST-INPUT: the cost a creation cell is charged; this is a health reader counting hold rows, and it shares the ledger only; F118-RELEASE-GATE-CLEARING: a release build's gates going stale or unreachable; this is a health reader counting the hold route as a timing pass, and shares a file only; F32-REGIME-LOOPS-NOT-RUNNING: the regime loops' lifecycle; shares milestone_score.py only; F59-D7-CLASS-UNPROPOSED: D7's shadow-proposal generator; shares milestone_score.py only.",
    ),
    Cluster(
        key="F128-UNPRICED-T2-REGISTRATIONS",
        mechanism="creation strategies held at T2 stand on instruments with no registered cost schedule; the unblock is a dated registration per instrument, which puts a new number in T2's decision path, so each waits on Hussain's ruling",
        rows=("504", "694", "823", "1020", "1461"),
        founded_on=("504",),
        files=("adaptive_apex/execution/cost_registry.py",),
        tier=2,
        note="Logged by prod-49 in the F10 CL-491 build (2026-11-03) and moved out of F10 the same day under the game plan's rule that a discovered fault is logged to its OWN cluster: a ruling row inside F10 blocked F10's own claim. Held by amos-assistant for Hussain's hand. The figures, options and recommendation are in the row and in research/R-CL456-CL491-drift-and-reach.md section 6. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation cell's charge and the judge's input; this is a registry act T2 waits on; F82-NON-US-EQUITY-COST: F82 derives creation's non-US charge; this registers T2's schedules; F93-FX-CONVERSION-UNCHARGED: F93 is the conversion leg; shares the registry only.",
    ),
    Cluster(
        key="F129-TELEGRAM-ACTIVITY-FEED",
        mechanism="the estate measures what each standing loop did, where the hunt is looking and how the forward book stands, and the one channel the owner reads renders none of it: the digest and the bot carry conditions and counts of records, never the day's activity",
        rows=("514", "539", "540"),
        founded_on=("514",),
        files=("adaptive_apex/alerts/rules.py", "adaptive_apex/alerts/telegram.py", "adaptive_apex/alerts/content.py"),
        tier=2,
        note="Opened 2026-11-03 by amos-assistant on Hussain's word in the assistant session (\"i need telegram to tell me more about what live copy is doing, where its looking, forward testing results, how many strategies get created etc\"; \"yes\" to logging it). Held by amos-assistant for his hand. The figures leg waits on one ruling (content.py rule 3); the counts-and-words leg does not. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation cost input and its alert rule pages a registration NEED; this row is an activity account the channel never renders, a different mechanism that only shares rules.py; F110-LEARNED-GATE-CR007: F110 is the learned-gate command on the run room; this row shares l_emitter.py only as a SOURCE of served keys, not the mechanism; F116-RECEIPT-CHAIN-WATCH: F116 is the receipt chain's readiness alert, a condition; this row is the absence of any activity rendering, not a condition rule.",
    ),
    Cluster(
        key="F130-F59-GATE-REGISTRATION",
        mechanism="`scripts/mc_f59_regime_proposals.py`'s worlds, size floor and power record were registered on the unbounded labeller; the live code runs the bounded one, so the gate's proof and the code disagree and its RED is accepted by ruling rather than measured",
        rows=("516", "1194", "1385"),
        founded_on=("516",),
        files=("scripts/mc_f59_regime_proposals.py",),
        tier=3,
        note="Re-register by the section 46.3 route with its own pre-registration: the floor, the worlds and the power drifts measured on FILTERED-2, against F65's measured size domain (research/R-F65-occasion-size-long-memory.md section 3). When the gate is GREEN again, remove its accepted_reds entry (CL-444 names it STALE). DECLINED PROPOSALS at intake — F60-REGIME-WINDOW-UNBOUNDED: F60 bounded the labeller and is folded and correct; this is a gate downstream that was not re-registered after it; F65-OCCASION-SIZE-LONG-MEMORY: F65 is the coverage TEST's size under long memory, decided by keeping A0 (R-CL203-1); this is the F59 GATE's registration against a labeller version, a check, not the statistic; F87-OCCASION-STALE-EVIDENCE: F87 is which bars the occasion reads (its evidence window); this is the gate's own registered worlds and floors.",
    ),
    Cluster(
        key="F131-INTRADAY-HORIZON",
        mechanism="the hunt runs daily rules on sub-day bars and scopes every newer family to 1d, and the judge prices a sub-day decision at the next close while the fill delay is unmeasured, so no intraday horizon has ever been tested or could pass",
        rows=("517", "519", "568", "578", "815", "1130", "1179"),
        founded_on=("517",),
        files=("adaptive_apex/research/family_scope.py", "adaptive_apex/research/theme_variants.py", "scripts/run_specifications.py", "adaptive_apex/research/fill_convention.py"),
        tier=2,
        note="Opened 2026-11-03 by amos-assistant on Hussain's word in the assistant session (\"have we built the day trading and swing trading rules?\"; \"let's finish what the day trading rules are waiting on first and then adopt a live copy\"; \"let's do what can be done now\"). Held by amos-assistant for his hand. Two rulings: the venue, and whether an a-priori delay bound may stand in until 29 fills exist; the family research, the 1-minute fetch and the live-cadence check wait on neither. The measured delay itself waits on an adopted release and live-mode approval (F109, section 12). DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's fill convention and validation set, built (CL-476) so that a decision is priced at its venue's fill where the delay is bounded; this row is the absence of any sub-day family to judge and the venue decision, and it shares the judge only as the CONSUMER of the family, not the mechanism; F04-SHAPE-MAP-COVERAGE: F04 built the 1-to-10-day swing half of the frequency gap (CL-473) and is CLOSED; its families are scoped daily by design, and this row is the sub-day half with a venue decision and a fill-pricing dependency F04 never had; F125-FORWARD-AUX-REPLAY: F125 is the forward stage replaying an aux feed for the F04 non-price families; this row shares family_scope.py only as the file that scopes families to 1d, and its mechanism is a missing sub-day horizon in the hunt, not a forward replay; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward stage's evidence on holders; this row is upstream of any holder, the creation hunt's horizon, and shares no file with it; F63-EXECUTION-LATENCY-UNMEASURED: F63 built the delay measurer and it reads WAITS_ON_EXECUTION honestly; this row is the absence of the family and the venue decision, not a defect of the measurer.",
    ),
    Cluster(
        key="F132-LOOP-SCHEDULER",
        mechanism="the tester loop is one batch checklist on one clock: it sleeps a fixed interval after the work, its work is store re-reading that grows with the store, and its cadence is the live path's cadence and the delay bound's basis, so no sub-day order can be timed by its bar and no step can run on its own clock",
        rows=("522", "524", "557", "595"),
        founded_on=("522", "524"),
        files=("scripts/loop_tester.py", "scripts/t2_live_run.py", "scripts/daemon_manager.py"),
        tier=2,
        note="Opened 2026-11-04 by amos-assistant from the research Hussain asked for on CL-521 (one lean modular live loop, no second runner). Held for his hand. The scheduler design is CL-521's ruling; this cluster carries the measured defects of the present loop that any cadence change meets first. DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: F101 is the sizer's netting of deployed flat capital in T2; this row changes no sizing input, only how many times the station parses the store that holds them; F102-FORWARD-AVERAGED-TRADING: F102 is the averaged paper engine's trading; this row is the T2 station's read pattern over telemetry and does not touch the engine; F116-RECEIPT-CHAIN-WATCH: F116 is the receipt chain's readiness and who is told when it refuses; this row is the tester loop's own wall time and never touches a receipt; F131-INTRADAY-HORIZON: F131 is the sub-day family and the judge's delay bound; this row is a cost inside the tester loop's T2 station that grows with a store, present with or without any sub-day family, and shares no file with F131; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the evidence the forward stage holds on holders; this row changes no evidence and no verdict, only how long the station takes to read the same rows; F50-PASS-CANNOT-BE-REVOKED: F50 is the forward judge's revocation route and what the tester cycle does with a falling score; this row is the T2 station's read cost over the telemetry store, which revokes nothing and decides nothing, and it shares the two loop files only as the place the reads happen.",
    ),
    Cluster(
        key="F133-CATALOGUE-ADMITS-NON-SECURITIES",
        mechanism="the catalogue discovery admits a universe member from the SPELLING of a vendor symbol (a 1-to-6-letter ticker becomes a .US equity, a six-letter currency string becomes a FOREX pair) and never reads the row it came from (name, cusip, the two legs), so cash rows and self-pairs enter the universe as screened, approved instruments and only the data gate's staleness or variance refusal stops them, cell by cell",
        rows=("527", "528"),
        founded_on=("527", "528"),
        files=("adaptive_apex/prospecting/catalogue_discovery.py", "adaptive_apex/prospecting/sentinel.py"),
        tier=2,
        note="Opened 2026-11-04 by amos-assistant from session live-review's read-only review of the data feeds. Held by amos-assistant for Hussain's hand; nothing handed for building. Thirteen currencies filed as US equities and three self-pairs filed as FOREX members today; no judgement or paper position stands on any.",
    ),
    Cluster(
        key="F134-QUEUED-CARRY-UNGRADED",
        mechanism="the carried-decision grader reads only a one-bar `pending`, so a sub-day twin's queued orders across a tester cycle reach no reader",
        rows=("534", "651"),
        founded_on=("534",),
        files=("adaptive_apex/testing/pending_carry.py",),
        tier=2,
        note="latent until the first sub-day holder; logged by prod-49 in the F16 build (CL-523), which left the twin's own stale-queue rule recording pending_expired DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01's mechanism is the creation judge's validation and fill convention; this is a forward-stage READER of the paper twin's state rows, which the judge never reads; F16-PAPER-AND-FORWARD-EVIDENCE: the game plan logs a fault discovered in a build to its OWN cluster rather than holding the handed one open; its owner module is the CL-412 grader, not the twin, and F16's rows are the twin's fill and stamp.",
    ),
    Cluster(
        key="F135-T2-UNKNOWN-ORDER",
        mechanism="T2's order path records an unknown order on the journal and holds its next order, but no T2 code looks the order up at the venue, and the IBKR adapter does not send the client id a lookup would need",
        rows=("536",),
        founded_on=("536",),
        files=("scripts/t2_live_run.py", "adaptive_apex/execution/live_ibkr_adapter.py"),
        tier=2,
        note="Reuse `runtime/submit_resolution.py`; IBKR's cOID needs its own read of the venue's reference first. DECLINED PROPOSALS at intake — F132-LOOP-SCHEDULER: F132 is T2's read pattern and the journal's writer, both built; resolving an unknown order is a new mechanism and must not hold F132 open; F23-TESTING-ENGINE-LOG: F23 built the resolver for the live bot and is folded; this is the T2 path that never received it; F28-LIVE-PATH-RESIDUE: F28 is the live bot's path and is folded; this row is T2's; F63-EXECUTION-LATENCY-UNMEASURED: F63 measures how long a fill took; this is an order whose existence is unknown and has no fill to time; F79-VENUE-FILL-FIELDS: F79 is which fields a venue's fill carries; this is resolving an order with no known fill at all.",
    ),
    Cluster(
        key="F137-RELEASE-TEMP-ESTATES",
        mechanism="the release tool's temporary estate copies are never removed and nothing watches them",
        rows=("537",),
        founded_on=("537",),
        files=("tools/release.py",),
        tier=3,
        note="Remove by unlinking junctions first (ARCH-06 section 28.F(iv) measured a delete through a junction). A running close may still be using the newest. DECLINED PROPOSALS at intake — F100-VAULT-READERS-UNPINNED: F100 is which vault a gate reads; this is the release tool's scratch folders never being removed; F105-MONEY-PATH-ROOT-ANCHOR: F105 is which live root may send an order; this shares only the release tool's file, and no order or root is involved; F106-SEALED-SUITE: F106 is the suite's two sealed lanes and their own temp handling; this is the release tool's inventory estate, a different builder; F132-LOOP-SCHEDULER: F132 is the tester loop's reads and the journal; this was owed by amos-assistant's request, not found in the build.",
    ),
    Cluster(
        key="F138-ORDER-TAG-GRAMMAR",
        mechanism="the AMOS1 tag splits on the separator its strategy ids contain, so it refuses every registered id and a caller's fallback hides that",
        rows=("538", "680"),
        founded_on=("538",),
        files=("adaptive_apex/contracts/order_tagging.py", "adaptive_apex/runtime/live_bot.py", "adaptive_apex/connectors/venue_telemetry.py"),
        tier=2,
        note="The parse can take the middle fields as the id, since the signal time and sequence are fixed from the right; its docstring calls itself the exact inverse. DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: F101 is the sizer's netting of a fixed fee in T2; the tag's grammar shares only the file that calls it; F132-LOOP-SCHEDULER: F132 writes the journal; the tag's grammar is a contract defect the journal works around by carrying the id; F135-T2-UNKNOWN-ORDER: F135 is looking up an order whose existence is unknown; this is the tag grammar refusing a strategy's id, whichever order it is on; F23-TESTING-ENGINE-LOG: F23 added the fallback and is folded; the grammar is the contract's; F28-LIVE-PATH-RESIDUE: F28 is the live bot's order lifecycle and is folded; this is the tag contract.",
    ),
    Cluster(
        key="F139-SUITE-TIME-ONE-RUNNER",
        mechanism="the estate's proving work is repeated and serialised where its answer is already on record: every build owes a full suite twice by hand while the nightly promotion runs it daily and attributes it; the close's test step is serial and its base-side gates re-run verdicts of commits that cannot change; the only import-closure selector picks gates, never tests; no per-test duration is recorded",
        rows=("554", "560", "574", "623", "625", "1251", "1252", "1329", "1504", "1659", "1676", "1677", "1678", "1660"),
        founded_on=("554",),
        files=("adaptive_apex/governance/handoff_check.py", "adaptive_apex/governance/release_gates.py", "scripts/run_module_selftest.py", "FIX_DRILL.md", "conftest.py"),
        tier=2,
        note="Opened 2026-11-04 by amos-assistant on Hussain's word in the assistant session (the modular-tests, one-runner ask and his \"yes\" to one fault with three builds). research/R-SUITE-TIME-modular-tests-one-runner.md carries the measurements and the break test B1 to B6. Build order: 3 (durations store and the close's -n) first so the other two are measured, then 1 (closure selection with its pre-registered recall replay), then 2 (the drill's words). DECLINED PROPOSALS at intake — F106-SEALED-SUITE: F106's mechanism is WHERE a run happens (a sealed export, two lanes, no live store written); this fault is HOW OFTEN and BY WHOM the same run happens and which tests a builder selects, which F106 does not touch and which stands whether or not the run is sealed; F118-RELEASE-GATE-CLEARING: F118 repairs individual stale gates so the promotion can pass; this fault is the repetition of passing work (the base side re-run, the full suite by hand) and the absence of test selection, not any gate's verdict; F119-S28-RELEASE-FLOW: F119's mechanism is the three code lines and how a commit is promoted and adopted; this fault changes nothing about promotion, it reads the nightly promotion as the one full-suite proof that already exists and removes the hand-run duplicates beside it; F22-HARNESS-HYGIENE: F22's mechanism is a harness that touches what it should not (git, live stores); this fault is a harness that repeats what it need not and measures nothing, a cost defect with no hygiene breach; F91-SESSION-ACCOUNTABILITY: F91 owns the close's RECORD (who closed, what was tagged); this fault is the close's COST and the builder's selection, which change no accountability field.",
    ),
    Cluster(
        key="F140-CLOSE-COST",
        mechanism="what a hand-off close costs and holds: the session it ties up, the gates it selects, and how often it runs them",
        rows=("572", "573", "591", "592", "599", "598", "600", "601", "602", "604", "606", "607", "608", "609", "610", "611", "617", "628", "673", "674", "675", "676", "677", "678", "689", "706", "720", "731", "754", "756", "857", "861", "862", "1091", "1103", "1104", "1390", "1430", "1661", "1687"),
        founded_on=("572",),
        files=("tools/handoff_check.py", "adaptive_apex/governance/handoff_check.py", "adaptive_apex/governance/release_gates.py", "adaptive_apex/governance/gate_slots.py", "adaptive_apex/governance/gate_verdicts.py", "adaptive_apex/governance/close_queue.py", "tools/close_queue.py"),
        tier=2,
        note="Hussain at the terminal, 2026-11-06, 'okay let's do it then', to the close queue, base only on a failing head, a cluster's own commits, per-gate records and quieter wait lines. DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118's mechanism is what the release gate reads and clears; this is what a close holds and costs its session; F129-TELEGRAM-ACTIVITY-FEED: F129's mechanism is what reaches the phone; the overlap is only that its close ran through the same file; F139-SUITE-TIME-ONE-RUNNER: F139's mechanism is the test runner and the selector; this is the close's own queue and gate selection.",
    ),
    Cluster(
        key="F141-LIBRARY-RETIRED",
        mechanism="`research/family_scope.py` `prior_library_looks` and `research/strategy_library.py` bind to the retired 244-strategy library files",
        rows=("575",),
        founded_on=("575",),
        files=("adaptive_apex/research/family_scope.py", "adaptive_apex/research/strategy_library.py", "scripts/loop_background.py"),
        tier=3,
        note="ruled by Hussain 2026-11-06: retire the library and mark it legend DECLINED PROPOSALS at intake — F04-SHAPE-MAP-COVERAGE: F04 is what rules a family may read; this retires a stale input file; F131-INTRADAY-HORIZON: F131 is the fill timing and scheduler; it has no relation to the library files; F14-VENDOR-FETCH-AND-TIME: F14 is vendor fetching and clocks; the library is not a vendor series.",
    ),
    Cluster(
        key="F142-RULE-BREADTH",
        mechanism="`research/family_scope.py` and the admission files admit rules one by one on a person's word; no programme adds several researched rules per family and horizon",
        rows=("577", "576", "622", "662", "840", "996", "1345"),
        founded_on=("577",),
        files=("adaptive_apex/research/family_scope.py", "scripts/run_specifications.py", "config/family_admissions.yaml", "config/theme_variants.yaml"),
        tier=2,
        note="ruled by Hussain 2026-11-06 DECLINED PROPOSALS at intake — F04-SHAPE-MAP-COVERAGE: F04 builds the inputs and shape map a rule reads; this is the programme adding rules; F125-FORWARD-AUX-REPLAY: F125 replays auxiliary feeds in the forward stage; it adds no rules; F131-INTRADAY-HORIZON: F131 is fill timing and the scheduler for intraday; it adds no rules.",
    ),
    Cluster(
        key="F144-BUILDER-OF-CARRY",
        mechanism="`governance/assignments.py` `builder_of` returns a close-only hand's carried built_by before an older assignment whose own session reported the build",
        rows=("583",),
        founded_on=("583",),
        files=("adaptive_apex/governance/assignments.py",),
        tier=2,
        note="split from F91 on 2026-11-09: Hussain handed CL-583 alone to prod-8a at its terminal, \"okay fix it here\"; F91's other rows stay with their holder",
    ),
    Cluster(
        key="F145-ALERT-TESTS-LIVE-PLANTS",
        mechanism="`scripts/loop_alerts.py` `cycle(configured=True)` runs the ask tier's live plants, real `claude -p` runs, when a test leaves plants on",
        rows=("593",),
        founded_on=("593",),
        files=("tests/test_alerts.py", "tests/test_cl540_daemon_pages.py", "scripts/loop_alerts.py"),
        tier=1,
        note="split from F22 on 2026-11-09: Hussain gave CL-593 alone to prod-8a, \"yes\"; it spends real money each run; F22's other rows stay with their holder",
    ),
    Cluster(
        key="F146-CITATION-JUNCTION-RESOLVE",
        mechanism="`governance/citation_check.py` `_evidence_rel` checks containment with resolve(), which follows a junctioned artifacts/ out of the tree, so a tracked file reads MISSING in a clean close worktree or a release",
        rows=("603",),
        founded_on=("603",),
        files=("adaptive_apex/governance/citation_check.py",),
        tier=1,
        note="split from F45 on 2026-11-10: Hussain gave CL-603 alone to prod-8a on his word yes; every close selecting test_f45_citation_artifacts_path fails until it lands",
    ),
    Cluster(
        key="F147-NR7-SINGLE-VARIANT",
        mechanism="`research/station_doors.py` calls the ensemble with no `omitted` reasons, so a family with a one-point grid (nr7_close, admitted under CL-577) raises EnsembleMisuse in the creation station",
        rows=("584", "614"),
        founded_on=("584",),
        files=("adaptive_apex/research/station_doors.py", "scripts/run_specifications.py"),
        tier=1,
        note="split from F12 on 2026-11-10: Hussain gave CL-584 alone to prod-3c on his word yes; a release carrying cee38277 makes the live station raise on nr7_close cells",
    ),
    Cluster(
        key="F148-CONTINUITY-SPINE",
        mechanism="a build's state is held only in a session's context, so compaction, restart and re-hand lose it; one per-hand progress record, re-injected by PreCompact and SessionStart(compact), shown by a status line, and a session-end record that frees a dead session's claims",
        rows=("615",),
        founded_on=("615",),
        files=("tools/hooks/session_start.py", "adaptive_apex/health/fix_loop.py", "adaptive_apex/governance/assignments.py", ".claude/settings.json"),
        tier=2,
        note="Hussain 2026-11-10 'yes' to the ratchet's bundle 1, relayed by amos-assistant; revive the fix loop's AGENT_LOG rather than add a second record DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: F119 binds a session to its tree and lands its commits; this records where a build is, not which tree it may write; F121-AGENT-LAW-HOOKS: F121 refuses forbidden shell forms and sanctions them; this carries a build's progress across compaction, restart and re-hand, and refuses nothing; F140-CLOSE-COST: F140 is the close queue's cost and isolation; this touches the start hook only to re-inject progress, not the close route.",
    ),
    Cluster(
        key="F149-AGENT-ROLE-REGISTRY",
        mechanism="roles exist only as briefs; one vendor-neutral role registry (authority, route, tools, HALT classes, required records, model tier, qualifying replay) with generated adapters for Claude, Codex and a local model",
        rows=("616", "618", "619", "630", "690", "763", "1062", "1077", "1153", "1212", "1215", "1274", "1327", "1341", "1373", "1548", "1664"),
        founded_on=("616",),
        files=("adaptive_apex/governance/assignments.py", "AGENTS.md", ".claude/agents", "tools/hooks/pre_tool_use.py", "adaptive_apex/governance/shell_law.py"),
        tier=2,
        note="Hussain 2026-11-10 'yes' to logging and handing it; held for his named session. PARKED UNTIL STAGE 1 EXITS (Hussain 2026-11-12, ledger note of that date): agent passports, one OS-enforced identity per role (an AppContainer per daily role, the throwaway Hyper-V VM kept for the untrusted-code replay, and the rule that code an agent wrote never runs wider than its writer), research/R-AGENT-PASSPORTS.md; not expanded further now, to be taken up after Stage-1 exit. DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: F119 binds a session to a tree; this declares what a role may do and at which model tier, whichever tree it runs in; F121-AGENT-LAW-HOOKS: F121 enforces forbidden shell forms for every session alike; this defines per-role authority, tools and model tiers, vendor-neutral; F144-BUILDER-OF-CARRY: F144 is who builds a carried row; this is the registry of roles and their qualifying tests, not the carry route.",
    ),
    Cluster(
        key="F150-SHARED-FILE-INTEGRITY",
        mechanism="a session's own script can empty or shrink a shared record and nothing stops or snapshots it in time: refuse the strict write-before-read form at the tool call (shell, Write and Edit), and watch the register and ledger for any change with a snapshot per change",
        rows=("620", "621", "624", "708"),
        founded_on=("620",),
        files=("adaptive_apex/governance/shell_law.py", "tools/hooks/pre_tool_use.py", "adaptive_apex/governance/register_shape.py"),
        tier=2,
        note="Hussain 2026-11-10 '3 and 4 to prod-db' (items 3 and 4 of the Claude Code feature list) DECLINED PROPOSALS at intake — F121-AGENT-LAW-HOOKS: F121 refuses the standing rules' forbidden git and kill forms and sanctions them; this protects a shared file's CONTENT from a session's own script, reads Write and Edit script bodies, and adds a per-change watcher and snapshot.",
    ),
    Cluster(
        key="F153-BROKER-BAR-CUTOVER",
        mechanism="a live sub-day decision is still taken on the tester's hourly cycle from EODHD's bars and priced in the judge under a declared delay bound, where R-CL629-1 rules it reads its executing broker's own bars on a scheduler timed by that feed's measured publication lag; so the broker bar readers, the cutover to one scheduler process, the derived bound and the re-judgement under it are unbuilt",
        rows=("629", "521", "520", "541", "654", "964"),
        founded_on=("629",),
        files=("adaptive_apex/runtime/bar_scheduler.py", "adaptive_apex/runtime/publication_lag.py", "adaptive_apex/research/fill_convention.py", "scripts/daemon_manager.py", "scripts/t2_live_run.py"),
        tier=2,
        note="Opened 2026-11-11 by adaptive-apex-oneclick-prod-a1, a re-clustering out of F131-INTRADAY-HORIZON on R-CL629-1 (ledger addendum 1129): F131 built the intraday family, the bar scheduler and the publication-lag measurement; what remains is the live cutover R-CL629-1 (v) names, a different mechanism, opened with no owner named. CL-521 carries the unruled time-in-force of a live sub-day order (R-CL521-3 (iv)). DECLINED PROPOSALS at intake — F131-INTRADAY-HORIZON: F131 is the sub-day family and its judge pricing in research; this is the LIVE path's bars, cadence and bound after R-CL629-1, which moves the live loop and not the hunt; F132-LOOP-SCHEDULER: F132 is the tester loop's single clock and its store re-reading; this cluster consumes a scheduler for the live sub-day path only, and the tester's own cadence stays F132's; F63-EXECUTION-LATENCY-UNMEASURED: F63 measures accept-to-fill from the order journal; this is the data feed's publication lag and the broker's own bars, which F63 does not read.",
    ),
    Cluster(
        key="F151-HOOK-UPKEEP",
        mechanism="the estate's session hooks need upkeep that is done by hand or not at all: the close finish notice is re-armed by memory, nothing records that the PreToolUse hook RAN (only that it erred), and routine estate tools hit auto-mode classifier denials that push acts to Hussain",
        rows=("632", "633", "634"),
        founded_on=("632",),
        files=("adaptive_apex/governance/close_queue.py", "tools/hooks/pre_tool_use.py", "tools/hooks/session_start.py", ".claude/settings.json"),
        tier=3,
        note="Hussain 2026-11-11 'yes' to items 9 and 11 of the Claude Code feature list for A7 DECLINED PROPOSALS at intake — F121-AGENT-LAW-HOOKS: F121 refuses forbidden shell forms and sanctions them; this re-arms a notice and records hook liveness, refusing nothing; F140-CLOSE-COST: F140 is the close's cost, isolation and red labelling; this is re-arming the assistant's finish notice, a session-hook upkeep act, not how a close runs; F148-CONTINUITY-SPINE: F148 carries a build's progress across compaction; this keeps the close notice armed and the hooks observable, not build progress.",
    ),
    Cluster(
        key="F152-METHOD-SKILL",
        mechanism="the build method is carried by briefs and memory, not by anything a session loads; a pointer skill loads addendum 411 verbatim and FIX_DRILL's order on invocation and survives compaction, restating neither",
        rows=("635",),
        founded_on=("635",),
        files=("FIX_DRILL.md", "MILESTONE_LEDGER.md", ".claude/skills"),
        tier=3,
        note="Hussain 2026-11-11 'I've launched A6 for item 8' DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 clears release gates; this gives the build method a loadable home, touching FIX_DRILL only by pointing at it; F139-SUITE-TIME-ONE-RUNNER: F139 is test selection and suite time; this is how a session loads the method, not which tests run; F140-CLOSE-COST: F140 is the close route's cost; this is a pointer skill for the method, not the close.",
    ),
    Cluster(
        key="F154-SESSION-ROUTING-LINES",
        mechanism="how a session learns to work comes from the start hook and FIX_DRILL, not briefs; two lines are missing: invoke /build-method at a build's start, and bring every ask for Hussain to amos-assistant (addendum 1134)",
        rows=("646", "647"),
        founded_on=("646",),
        files=("tools/hooks/session_start.py", "FIX_DRILL.md"),
        tier=3,
        note="Hussain 2026-11-11 'yes' to A6 building it DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 clears release gates; this only adds a dated routing note to FIX_DRILL and a start-hook line; F119-S28-RELEASE-FLOW: F119 binds a session to its tree; this tells a bound session how to route asks and load the method; F140-CLOSE-COST: F140 is the close route's cost and isolation; this adds two routing lines a session reads at start, not how a close runs.",
    ),
    Cluster(
        key="F155-CLOSE-SERIAL-LANE",
        mechanism="the close's serial-only re-run reads a node the hermetic lane deselects as a failure",
        rows=("648",),
        founded_on=("648",),
        files=("adaptive_apex/governance/handoff_check.py", "tests/live_state_tests.json"),
        tier=1,
        note="found by close F131-20261111T112249Z-38, 2026-11-11 DECLINED PROPOSALS at intake — F106-SEALED-SUITE: the manifest entry is correct; the defect is the close reading a lane-deselected node as a failure; F118-RELEASE-GATE-CLEARING: its session prod-21 was deleted 2026-11-11 and its rows are promotion-gate reds, not the close's T check; F129-TELEGRAM-ACTIVITY-FEED: shares the module only by the close-results page, a different mechanism.",
    ),
    Cluster(
        key="F156-DISCOVERED-BASIS-MISATTRIBUTED",
        mechanism="the prospecting tick screens forex and commodities with the hand-ruled screener over the MERGED notes, so a catalogue-discovered approval carries the ratified hand ruling's basis",
        rows=("652", "804"),
        founded_on=("652",),
        files=("scripts/run_prospecting.py", "adaptive_apex/prospecting/screening_gate.py"),
        tier=3,
        note="Found by A5 in the F133 build (CL-527, CL-528), logged under the leftovers rule (addendum 700); held by amos-assistant for Hussain's hand. DECLINED PROPOSALS at intake — F133-CATALOGUE-ADMITS-NON-SECURITIES: F133 is about WHICH instruments discovery admits (it read the spelling, not the row); this is about the BASIS an admitted, legitimate instrument is approved under, a screener-wiring mechanism in the prospecting tick that F133 does not touch.",
    ),
    Cluster(
        key="F157-SERIAL-TEST-UNGATED",
        mechanism="a test deselected from the release gate's parallel run for parallel safety is run serially by no lane that grades it",
        rows=("653",),
        founded_on=("653",),
        files=("tools/release.py", "adaptive_apex/governance/sealed_suite.py"),
        tier=2,
        note="found by A10 while building F155 / CL-648, 2026-11-11; held by amos-assistant for Hussain's hand; logged as F156-SERIAL-TEST-UNGATED and renumbered F157 the same hour because A5's F156-DISCOVERED-BASIS-MISATTRIBUTED landed first DECLINED PROPOSALS at intake — F100-VAULT-READERS-UNPINNED: vault paths, not test selection; F105-MONEY-PATH-ROOT-ANCHOR: root anchoring of money-path readers, not test selection; F118-RELEASE-GATE-CLEARING: its mechanism is a gate that cannot reach PASS; this is a test no gate runs, which reads PASS vacuously; F119-S28-RELEASE-FLOW: its mechanism is the line, the promotion and the tree binding; this is which tests a gate's argv runs; F139-SUITE-TIME-ONE-RUNNER: its mechanism is proving work repeated or serialised; this is a test that a speed-up deselected and no lane then runs, a coverage loss rather than a cost.",
    ),
    Cluster(
        key="F158-VRP-PATH-CACHE-KEY",
        mechanism="a rule-level cache keyed on a series' span rather than its identity, so two series of one span share a cached derived path",
        rows=("655", "859"),
        founded_on=("655",),
        files=("scripts/run_specifications.py",),
        tier=3,
        note="latent on today's three VRP indices; found in the F125 / CL-486 build DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set and fill convention; this is a cache key inside one rule; F04-SHAPE-MAP-COVERAGE: F04 maps rules to shapes, themes and scope; this is a derived-path cache that ignores the series' prices; F10-LOOP-COST-INPUT: F10 is the cost a cell is charged; this touches no cost.",
    ),
    Cluster(
        key="F159-S28F-OBSERVED-REFUSALS",
        mechanism="whether the commit and claim routes REFUSE, rather than only detect, the 28.F(iii) acts the observed acting session now makes visible: another declared name, two live sessions under one name",
        rows=("656",),
        founded_on=("656",),
        files=("adaptive_apex/governance/session_binding.py", "adaptive_apex/governance/session_identity.py"),
        tier=3,
        note="logged 2026-11-11 by A1 at amos-assistant's word from the F119 / CL-643 build; needs a ruled amendment of ARCH-06 28.F(iii) before any build DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: F119 built the observation and the detections as 28.F(iii) stands; this row is the ruling question of amending 28.F(iii), kept out of F119 at amos-assistant's word.",
    ),
    Cluster(
        key="F160-LIVE-DISPATCHER",
        mechanism="a free session is handed the next cluster of Hussain's approved batch, in --waves order, with its worktree, in one act",
        rows=("658", "667", "668", "669", "670", "681", "751", "822", "897", "911", "952", "1025", "1035", "1046", "1439", "1448", "1491"),
        founded_on=("658",),
        files=("tools/assignments.py", "tools/worktree.py", "tools/hooks/session_start.py", "tools/fold_clusters.py"),
        tier=1,
        note="research/R-LIVE-DISPATCHER.md; Hussain 2026-11-11: \"okay give it to A10 to build it\" DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: binds a session to its tree and refuses foreign acts; it never chooses which cluster a free session takes next; F121-AGENT-LAW-HOOKS: reads shell commands for forbidden forms and sanctions them; no scheduling or handing of work; F148-CONTINUITY-SPINE: carries a build's progress across compaction; it records where a hand is, not which hand comes next.",
    ),
    Cluster(
        key="F161-TEMP-SCRATCH-LITTER",
        mechanism="harnesses and gates make scratch folders under the system temp folder with mkdtemp and never remove them, so the shared temp folder grows without bound",
        rows=("664",),
        founded_on=("664",),
        files=("conftest.py",),
        tier=3,
        note="found by F22's sixth fold (CL-661 fixed one driver); a suite-scoped temp root plus a census of mkdtemp without cleanup is the likely shape, not researched here DECLINED PROPOSALS at intake — F106-SEALED-SUITE: F106 seals which STORES a suite run may write and which tests read live state; leaked temp scratch is outside every store and is not a sealing question; F139-SUITE-TIME-ONE-RUNNER: F139 selects and times tests; it shares conftest.py only because conftest loads its plugin, and nothing here is about selection or time; F22-HARNESS-HYGIENE: F22's mechanism is a harness contaminating what it MEASURES; this one measures nothing wrong and only leaves disk litter, across about 25 harnesses, and the game plan logs a discovered fault to its own cluster.",
    ),
    Cluster(
        key="F162-REENTRANT-TIME-LIMIT",
        mechanism="a T1 re-entrant's exit horizon, pre-registered then built",
        rows=("666",),
        founded_on=("666",),
        files=("adaptive_apex/testing/reentry.py", "adaptive_apex/testing/forward_judge.py", "scripts/mc_cl520_t1_reentry.py"),
        tier=2,
        note="re-tiered 3 -> 2 on 2026-11-13 (session A3, at the F162 fold; re-tiering is engineering): undetectable by the health estate, which station 3's a-priori rule reads as tier 2 (research/R-CL666-reentrant-time-limit.md station 3: health/monitors.py c33 reads only a re-entrant's authority; nothing reads T1 dwell or the T1 book's size). logged by A6 under the leftovers rule (addendum 700) from F153 / CL-520; held for Hussain's hand DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: its mechanism is the release and promotion gate's clearing of red gates, not a forward-paper exit horizon for a strategy; F50-PASS-CANNOT-BE-REVOKED: its mechanism is revoking a creation PASS by forward monitoring; a re-entrant is a FAILED cell with no pass to revoke, and the gap is a pre-registered exit horizon.",
    ),
    Cluster(
        key="F164-CLAUDE-MD-RESTRUCTURE",
        mechanism="the always-loaded orientation file carries rules only; pointers live behind an on-demand lookup skill",
        rows=("679", "819"),
        founded_on=("679",),
        files=("CLAUDE.md", "tools/hooks/session_start.py"),
        tier=2,
        note="Hussain 2026-11-12, ledger note 6f7f115b; research/R-CLAUDE-MD-COMPRESSION.md DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: binds sessions to trees and refuses foreign acts; it does not decide what the orientation file carries; F121-AGENT-LAW-HOOKS: reads shell commands for forbidden forms; the start hook is shared only as the place a pointer is named; F140-CLOSE-COST: the close queue's cost and routing; shares the start hook only for its close-route line.",
    ),
    Cluster(
        key="F167-RESEARCH-CARRY",
        mechanism="research done on a cluster is committed and logged at every hand-over point, and the next holder is shown it",
        rows=("682",),
        founded_on=("682",),
        files=("tools/assignments.py", "adaptive_apex/governance/dispatcher.py", "tools/hooks/session_start.py", "FIX_DRILL.md"),
        tier=2,
        note="Hussain 2026-11-12: \"just log it as a fault for now as it needs proper research and breaktesting\" DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: binds a session to its tree and refuses foreign acts; it carries no research between holders; F121-AGENT-LAW-HOOKS: reads shell commands for forbidden forms; no hand-over content; F160-LIVE-DISPATCHER: decides WHICH cluster a free session gets next; this decides WHAT KNOWLEDGE travels with any hand-over, dispatched or manual.",
    ),
    Cluster(
        key="F168-TRADING-FIRST",
        mechanism="build capacity is allocated toward the trading pipeline on a measured basis, routine decisions are delegated by class, and one weekly headline reports edge and paper trades",
        rows=("683", "684", "685", "817", "892", "1158", "1377"),
        founded_on=("683",),
        files=("adaptive_apex/governance/dispatcher.py", "tools/fold_clusters.py"),
        tier=2,
        note="Hussain 2026-11-12, ledger note 308d38dd: \"I will take your first, third and fourth advice\"; \"for now just keep it logged as faults\" DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: clears release-gate reds; it allocates no build capacity; F160-LIVE-DISPATCHER: dispatches the next approved cluster in wave and tier order; this adds a measured trading-pipeline basis and a capacity share, a different mechanism; F167-RESEARCH-CARRY: carries research across hand-overs; it does not decide what is built.",
    ),
    Cluster(
        key="F170-SHADOW-PROMOTION-NOT-APPLIED",
        mechanism="the focus allocator ledgers a shadow promotion and no tick applies it, so the challenge cannot change the focus",
        rows=("687",),
        founded_on=("687",),
        files=("adaptive_apex/prospecting/focus_allocator.py", "scripts/run_prospecting.py"),
        tier=3,
        note="found by A4 building F110 (CL-381), 2026-11-12: the research note's premise that promotions are changes was refuted on the ledger DECLINED PROPOSALS at intake — F156-DISCOVERED-BASIS-MISATTRIBUTED: F156 is which screening basis a catalogue-discovered approval carries; this is whether the focus allocator applies its own challenge result; they share only run_prospecting.py.",
    ),
    Cluster(
        key="F171-SESSION-ROUTING-REMAINDER",
        mechanism="what reaches a session beyond the always-loaded core: an instruction-load record, path-scoped pointers, a landing skill, a Stop gate, hook trust and role checklists, and the prompt hook's own cost",
        rows=("691",),
        founded_on=("691",),
        files=("tools/hooks/prompt_pointers.py", "adaptive_apex/governance/pointer_file.py"),
        tier=3,
        note="split from F164 on amos-assistant's routing call 2026-11-13 (a handed cluster is finished; extras go to rows); HELD for Hussain's hand: steps 2 and 4 to 8 of research/R-F164B-routing.md section 11.5 are unruled",
    ),
    Cluster(
        key="F172-CLEAR-PER-CLUSTER",
        mechanism="one cluster per context window is asked for in words and enforced by nothing: no tool reads the calling context's id",
        rows=("692",),
        founded_on=("692",),
        files=("tools/fold_claim.py", "adaptive_apex/governance/fold_claims.py"),
        tier=2,
        note="Hussain 2026-11-13 via amos-assistant: 'we have to enforce clear. see how we can do it'. Design, replay and break test in research/R-CLEAR-PER-CLUSTER.md; three decisions are his (enforce at the claim, the launcher, or detect only; a waiver for urgent work; the exemptions). Nothing is built until he rules. DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: F119 binds a session to one TREE and refuses foreign acts; a context window is not a tree, and the same session in the same tree may hold many contexts; F160-LIVE-DISPATCHER: F160 decides WHICH cluster a session is handed and when; this decides whether a context may start a second one, at the claim; F160's close is also queued and a ruling-blocked row would hold it open; F91-SESSION-ACCOUNTABILITY: F91 holds a session to account for the rows and reports of a cluster it was handed; it has no mechanism about context windows.",
    ),
    Cluster(
        key="F173-CUTOVER-MEASUREMENT",
        mechanism="a pre-registered before-and-after measurement of builder sessions on the old CLAUDE.md against the new core, from records already kept",
        rows=("693", "743"),
        founded_on=("693",),
        files=("research/R-F171-before-after-prereg.md",),
        tier=2,
        note="Hussain 2026-11-13: 'yes' to the before-and-after measurement on real builds with the measures fixed first (ledger note bf671d83). Split from F171 so the measurement is not held by CL-691's unruled steps. DECLINED PROPOSALS at intake — F164-CLAUDE-MD-RESTRUCTURE: F164's mechanism is what the orientation file carries and how pointers are served; this measures how builder sessions perform on it, from transcripts and the close queue, and changes no file F164 owns; F171-SESSION-ROUTING-REMAINDER: F171 holds the unruled landing steps 2 and 4 to 8, which wait on his ruling; this is the measurement he ruled 'yes' to, and joining it would block it on the steps.",
    ),
    Cluster(
        key="F174-SWING-OVERLAY-SIZING",
        mechanism="`testing/capital_framework.py` sizes each timing strategy alone as full notional long or flat; no form puts a swing signal over a held core",
        rows=("695",),
        founded_on=("695",),
        files=("adaptive_apex/testing/capital_framework.py", "adaptive_apex/research/spawn.py"),
        tier=3,
        note="logged 2026-11-11 by session live-review from the capture review asked by Hussain; log only, nothing started DECLINED PROPOSALS at intake — F05-SPAWN-ROUTE-AND-EDGE-MAP: its mechanism is which creation routes reach spawn and the edge map weight; this is how the book sizes strategies once they exist; F06-TRIAL-REGISTRY-BLANK-SLOTS: its mechanism is blank trial-registry slots, not position sizing; F14-VENDOR-FETCH-AND-TIME: its mechanism is vendor fetch memory and data time; it shares capital_framework.py only through CL-416's clock join, not sizing form.",
    ),
    Cluster(
        key="F175-REVERSION-EXITS",
        mechanism="`scripts/run_specifications.py` mean-reversion rules close only on their own reversion signal; no stop or time exit exists as a variant",
        rows=("696",),
        founded_on=("696",),
        files=("scripts/run_specifications.py", "adaptive_apex/research/rule_library.py"),
        tier=3,
        note="logged 2026-11-11 by session live-review from the capture review asked by Hussain; log only, nothing started DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is the judge's validation set, not a rule's exit; F142-RULE-BREADTH: its mechanism is admitting several researched rules per family and horizon; this is the exit logic inside rules already admitted; F147-NR7-SINGLE-VARIANT: its mechanism is the ensemble raising on a one-point grid.",
    ),
    Cluster(
        key="F176-MULTI-INSTRUMENT-LANE",
        mechanism="`research/spawn.py` and the creation cell are one rule on one instrument; no object runs a rule across many instruments, the breadth route MinTRL names",
        rows=("697", "759", "765", "829", "838", "976", "1057", "1184", "1270"),
        founded_on=("697",),
        files=("adaptive_apex/research/spawn.py", "scripts/loop_background.py", "adaptive_apex/research/sufficiency_attribution.py", "adaptive_apex/research/premium_stage.py", "adaptive_apex/research/cell_cost.py"),
        tier=2,
        note="logged 2026-11-11 by session live-review from the capture review asked by Hussain; log only, nothing started DECLINED PROPOSALS at intake — F05-SPAWN-ROUTE-AND-EDGE-MAP: its mechanism is which creation routes reach spawn and the edge map's weight; this is the object a spawn creates; F06-TRIAL-REGISTRY-BLANK-SLOTS: its mechanism is blank trial-registry slots; F88-CREATION-E-FORM: its mechanism is the section-E form built before judging.",
    ),
    Cluster(
        key="F177-PAPER-TEST-LOG-RESIDUE",
        mechanism="planted rows a fixed writer left in an append-only live log",
        rows=("702",),
        founded_on=("702",),
        files=("adaptive_apex/scenarios/apex_harness_m11.py",),
        tier=3,
        note="split from F165 on 2026-11-13 by A7 (a handed cluster is finished; extras go to rows); held for Hussain's ruling DECLINED PROPOSALS at intake — F126-J1-ORDER-WHILE-SHUT: F126 is the J1 order-while-shut scenario; it shares only the harness module, not the stored residue; F165-M11-HARNESS-PAPER-TEST-LOG: F165 fixed the WRITER and is closing; the residue needs a governance ruling on an append-only file, so it is held apart; F23-TESTING-ENGINE-LOG: F23 is the testing engine's own decision log; this is residue in the paper log left by a writer already fixed.",
    ),
    Cluster(
        key="F178-G62-REPEATED-LOOK",
        mechanism="the forward edge bound G6-2 is a fixed-sample interval asked repeatedly on a growing series, where the architecture pre-registers one window",
        rows=("704",),
        founded_on=("704",),
        files=("adaptive_apex/testing/evidence_sizing.py", "adaptive_apex/testing/scheduler.py"),
        tier=2,
        note="found by F162 / CL-666 (session A3, 2026-11-13) when asked what a crowded T1 costs; not on the money path until allocate is wired; the window length or the boundary constant is a new number in a decision path, so a ruling first DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: F101 is which COST a fill carries in the sizer; this is how often the edge bound is ASKED, whatever the cost; F122-SIZE-BY-EVIDENCE-RULING: F122 is the ruling on the size shrink; the lower bound is reported beside it and gates eligibility at the allocator, a different use; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is how the forward running score is computed; this is the stopping rule on the edge bound read from it.",
    ),
    Cluster(
        key="F179-FUNNEL-TAIL-WINDOW",
        mechanism="a reader bounds a growing judgement ledger by a fixed byte tail, so the dated window it claims to measure is cut off as the store grows",
        rows=("709",),
        founded_on=("709",),
        files=("adaptive_apex/health/creation_funnel.py",),
        tier=2,
        note="found by A4 replaying CL-494 (F127), 2026-11-13 DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 clears release gates; it shares the file, not the mechanism; F127-HOLD-ROUTE-IN-PASS-READERS: F127 is which rows a reader counts (route); this is which rows a reader reaches at all (a byte tail), on every route; F129-TELEGRAM-ACTIVITY-FEED: F129 is the activity feed's delivery; it shares the file, not the mechanism.",
    ),
    Cluster(
        key="F180-G3-WRITER-OUTSIDE-SHAPE",
        mechanism="a judge writes its g3 prediction outside judge.g3_persisted_fields, so the resolution ledger cannot register or score it",
        rows=("710",),
        founded_on=("710",),
        files=("adaptive_apex/research/hold_route.py", "adaptive_apex/research/judge.py", "adaptive_apex/testing/g3_resolution.py"),
        tier=3,
        note="found by A4 under R4 clause (a) building CL-495 (F127), 2026-11-13; registering hold predictions feeds creation_feedback's sizing input, so research first DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set, not where a prediction is persisted; F02-GATES-THAT-CANNOT-FAIL: F02 is gates that cannot reject; this gate can, the prediction is simply never resolved; F05-SPAWN-ROUTE-AND-EDGE-MAP: F05 is the spawn route and edge map, not the g3 record.",
    ),
    Cluster(
        key="F181-G62-GATES-NOTHING",
        mechanism="the section 43 G6-2 edge bound is computed on every forward evidence block but no production decision reads it: the allocator that reads it has no caller, and the T2 gate tests no returns",
        rows=("716",),
        founded_on=("716",),
        files=("adaptive_apex/testing/scheduler.py", "adaptive_apex/testing/promotion_judge.py", "adaptive_apex/testing/evidence_sizing.py"),
        tier=3,
        note="Logged by A3 at amos-assistant's request (2026-11-13) after F178 / CL-704 closed; raised by A6. Needs a ruling on WHERE G6-2 gates before any build. DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: that mechanism is the sizer's fee basis; this is no reader of the edge bound; F122-SIZE-BY-EVIDENCE-RULING: that mechanism is the sizer label and its ruling (item 11); this is no reader of the edge bound; F16-PAPER-AND-FORWARD-EVIDENCE: that mechanism is the forward series itself (oversampling, quiet vs stuck); this is a consumer missing downstream of it; F178-G62-REPEATED-LOOK: that mechanism is how the bound is computed (repeated look), now fixed; this is that no decision reads the bound.",
    ),
    Cluster(
        key="F182-LIVE-DISK-UNWATCHED",
        mechanism="nothing reads the live disk's free space, so its filling is told to nobody",
        rows=("717", "742", "1467", "1519"),
        founded_on=("717",),
        files=("adaptive_apex/alerts/rules.py",),
        tier=2,
        note="found by A3 in F137 / CL-537 on 2026-11-13 DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: its mechanism is a loop's cost input; this is a disk capacity no rule reads; F104-NO-BACKUP: its mechanism is the backup copy itself; backup reads only its own destination, not the live disk; F116-RECEIPT-CHAIN-WATCH: its mechanism is the receipt chain's continuity; this is free space on the volume, which no receipt carries.",
    ),
    Cluster(
        key="F183-SHADOW-COMPARATOR-DEPLETION",
        mechanism="the shadow challenge compares raw yield, which the attention index's depletion term deliberately discounts, so drained patches win promotions",
        rows=("718",),
        founded_on=("718",),
        files=("adaptive_apex/prospecting/focus_allocator.py", "data/prospecting/shadow_preregistration.md"),
        tier=3,
        note="found by A8 building F170 (CL-687), 2026-11-13; HELD for Hussain's ruling: the comparator is pre-registered DECLINED PROPOSALS at intake — F170-SHADOW-PROMOTION-NOT-APPLIED: F170 is whether the allocator APPLIES a promotion; this is which quantity the challenge compares to decide one, a pre-registered criterion only a ruling may change.",
    ),
    Cluster(
        key="F184-FORWARD-EXPECTATION-BASIS",
        mechanism="which backtest figure (judge same-bar, paper-engine replay, walk-forward, full-history, or a combination) sets a pass's creation bar and T1's forward expectation and stop-out",
        rows=("722", "978"),
        founded_on=("722",),
        files=("adaptive_apex/testing/forward_judge.py", "scripts/loop_background.py", "adaptive_apex/research/pit_replay.py"),
        tier=2,
        note="R-L02-3 sent back by Hussain (ledger 4635c462) for extensive research and ONE proposed strategy, his mean-across-backtests hypothesis tested fairly; four-step method (note under 1221). Research by A7. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is which data the creation judge validates on (CL-721 wires the replay there, record-only); this fault is downstream, which figure the FORWARD judge expects, and its fix is in forward_judge; F02-GATES-THAT-CANNOT-FAIL: its mechanism is a gate that cannot come out the other way; the forward stop-out can fail, it is fed an expectation from the wrong engine; F118-RELEASE-GATE-CLEARING: its mechanism is the release gate's clearing of failing gates before adoption; this is the expectation T1 judges a strategy against, not a release act.",
    ),
    Cluster(
        key="F190-ASK-BUDGET-NOT-A-CEILING",
        mechanism="the ask tier's per-run budget is enforced by the CLI after the crossing turn, and the plant guarding it counts any cost at or above the cap as a cut",
        rows=("728",),
        founded_on=("728",),
        files=("adaptive_apex/alerts/ask_plants.py", "adaptive_apex/alerts/ask.py"),
        tier=3,
        note="found in F149 role 5 research; no figure changes without a ruling (RUN_BUDGET_USD is a priori) DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: release gate clearing; shares ask.py only by file; F145-ALERT-TESTS-LIVE-PLANTS: tests triggering live plants; this is what a plant passes; F58-TRACKED-LIVE-STORES: git rewinding live stores; this is a gate criterion.",
    ),
    Cluster(
        key="F191-ONE-HAND-PER-SESSION",
        mechanism="a session may hold only one open hand (CL-692 / R-CL667-1): every route that hands work (assignments.hand, the fault door's inherit and assign_to, the dispatcher) refuses a second open hand for a session with no submitted close, and the nightly names any session holding more than one",
        rows=("730",),
        founded_on=("730",),
        files=("adaptive_apex/governance/assignments.py", "adaptive_apex/governance/fault_intake.py", "adaptive_apex/governance/dispatcher.py"),
        tier=2,
        note="Hussain 2026-11-16 'yes' to logging the fix after the extra hands were released into B-3; built by the next free session from B-3. DECLINED PROPOSALS at intake — F160-LIVE-DISPATCHER: its mechanism is the dispatcher choosing and handing the next approved cluster, which already checks the session is free; this defect is in the OTHER routes (assignments.hand directly, the door's inherit and assign_to) that skip that check, and joining would put a second open row on A10, F160's holder; F167-RESEARCH-CARRY: its mechanism is carrying a hand's research note across release and withdraw; this is a cap on how many hands a session may hold, not what a hand carries; F21-GOVERNANCE-TOOLING: its mechanism is the governance tools' readings of the record; this is a refusal in the hand route; F27-FAULT-INTAKE: its mechanism is the door's row shape, id issue and cluster proposal; this is the one-hand rule across every route that hands work, the door being one of three; F35-SITTING-RULING-ROUTE: its mechanism is how a ruling reaches the sitting; this concerns who holds work, not rulings; F91-SESSION-ACCOUNTABILITY: its mechanism is recording ownership and verifying hand-offs; this enforces a ruled cap on holdings, and joining would put a second open row on A2, the holder of F91's close, which is the very defect.",
    ),
    Cluster(
        key="F192-LEDGER-NUL-BYTE",
        mechanism="the commit route accepts a raw NUL (or other control byte) in a text record such as the ledger, which turns line tools' reads of the record binary and silently partial",
        rows=("736", "866", "867", "1069"),
        founded_on=("736",),
        files=("adaptive_apex/governance/commit_guard.py", "adaptive_apex/governance/ledger_stage.py"),
        tier=2,
        note="Reported by A9 2026-11-16; the byte is in addendum 1241 (A10, 3077a2e2). Guard first; the byte's removal is Hussain's to rule. DECLINED PROPOSALS at intake — F140-CLOSE-COST: its mechanism is the close's cost and queue; this is the commit route accepting a control byte in a text record; F21-GOVERNANCE-TOOLING: its mechanism is done_index and the fold tools reading BUILT claims from prose; this is a byte-level guard on what the commit route lands; F36-STAGE-REPORT-NOTES: its mechanism is the stage report's notes; this is the ledger's raw bytes on the commit route.",
    ),
    Cluster(
        key="F193-GATE-MEASUREMENT-UNCALLED",
        mechanism="the ratified H45 measurement of the judge's doors on live cells is built but no loop, nightly or check calls it, so false rejections at the doors are never measured",
        rows=("748", "781", "1139", "1210"),
        founded_on=("748",),
        files=("adaptive_apex/health/gate_measurement.py", "adaptive_apex/health/full_assurance.py"),
        tier=2,
        note="logged by amos-assistant 2026-11-16 from live-review batch 2 DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: its mechanism is the promotion line and session-to-tree binding; this is an unwired health measurement that shares only the full_assurance inventory; F86-WORK-ORDER-RETIREMENT: its mechanism is retiring health work orders; this is a measurement that never runs.",
    ),
    Cluster(
        key="F194-SCREEN-KNOWN-CASES",
        mechanism="the Sharia screen's business-exclusion table has no pinned known-case test set, so a regression in it passes every test",
        rows=("760",),
        founded_on=("760",),
        files=("tests/test_instrument_screening.py", "adaptive_apex/compliance/equity_screen.py"),
        tier=2,
        note="logged by amos-assistant 2026-11-17 from live-review batch 3 (LF12.10), by Hussain's 'log those three as a fault'",
    ),
    Cluster(
        key="F195-SILENT-BOOK-DAY",
        mechanism="no health reading notices a day on which the paper book makes no fill or signal, so a book that stops trading reads healthy",
        rows=("761",),
        founded_on=("761",),
        files=("adaptive_apex/health/store_liveness.py", "adaptive_apex/alerts/activity.py", "adaptive_apex/alerts/rules.py"),
        tier=2,
        note="logged by amos-assistant 2026-11-17 from live-review batch 2 (LF21.07), by Hussain's 'log those three as a fault' DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: its mechanism is the creation loop's cost input; this is a missing health reading on the paper book; F116-RECEIPT-CHAIN-WATCH: its mechanism is the receipt chain's integrity watch; this is a silent-trading watch; F129-TELEGRAM-ACTIVITY-FEED: it built the information feed that decides nothing; this is a detecting health reading.",
    ),
    Cluster(
        key="F196-SIGNAL-DELAY-UNMEASURED",
        mechanism="no sweep measures how a strategy's edge decays as entry is delayed, a gap the F28 block itself declares",
        rows=("762",),
        founded_on=("762",),
        files=("adaptive_apex/research/creation_feedback.py",),
        tier=2,
        note="logged by amos-assistant 2026-11-17 from live-review batch 3 (LF02.07), by Hussain's 'log those three as a fault' DECLINED PROPOSALS at intake — F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward path: the paper running score is computed on an oversampled series, and forward evidence cannot tell a quiet strategy from a stuck engine. This row is a pre-T2 research measurement that does not exist: no sweep reads how much edge survives a delayed entry. No forward or paper series is involved..",
    ),
    Cluster(
        key="F197-ASK-FOUR-STEP-UNCHECKED",
        mechanism="a ruling ask or self-resolved provisional reaches Hussain with no check that its research ran the ruled four steps in order (each option broken alone, sources fetched and quoted, refined, pre-registered before the run, results citing the pre-registration)",
        rows=("769", "1701"),
        founded_on=("769",),
        files=("adaptive_apex/governance/ask_readiness.py", "tools/assignments.py"),
        tier=2,
        note="logged 2026-11-17 by amos-assistant at Hussain's word DECLINED PROPOSALS at intake — F111-RULING-QUOTE-FALLBACK: F111 is how a ruling's quote is recorded after he rules; this is before he is asked; F119-S28-RELEASE-FLOW: F119 is the section 28 release flow and session binding; no overlap of mechanism; F121-AGENT-LAW-HOOKS: F121 enforces the standing rules at the shell and session start; this checks the research behind an ask, not any command; F140-CLOSE-COST: F140 is the cost and route of a cluster close; this is the readiness of an ask before Hussain sees it; F35-SITTING-RULING-ROUTE: F35 routes a fault row to the sitting by its needs-ruling cell; this is whether an ask's research is complete before any route.",
    ),
    Cluster(
        key="F198-PILOT-TRADE-UNIT-WIRING",
        mechanism="`scripts/loop_background.py` cell pipeline: the pilot window is sized in FLIPS (`trips_bar = flips / len(posmap)`) and `run_pilot` is called without `in_sample_positions`, so `pilot_test` counts trades off net-return runs; the position-based unit L01 built in `research/pilot_test.py` reaches no caller, and the two local `/ 2` corrections and the hand-set `TURNOVER` stand",
        rows=("37", "38", "786"),
        founded_on=("37",),
        files=("scripts/loop_background.py", "adaptive_apex/research/pilot_test.py", "adaptive_apex/research/fold_refit.py"),
        tier=2,
        note="Re-clustered by mechanism under CL-770, by Hussain's \"yes\" (ledger note f33d2db7, 2026-11-17, session A2); his word covers this re-cluster. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: a different mechanism: the judge's overfitting validators, not the pilot's trade unit; F02-GATES-THAT-CANNOT-FAIL: a different mechanism: doors that never come out the other way, not the pilot window's unit; F03-DATA-GATE-GATES-NOTHING: a different mechanism: data_gate admissibility, shared only loop_background.py.",
    ),
    Cluster(
        key="F199-PIT-REPLAY-PROOFS",
        mechanism="`research/pit_replay.py` `replay_judged` and its one caller in `scripts/loop_background.py`: the replay through the paper engine is wired record-only (CL-721) but proves nothing it claims: `timing_skill` (the per-replay permutation) has no production caller so every row carries timing None, `candidate_basis` is a literal the caller declares, `admissibility` never receives the family-fix date or map version, and the universe half (`prospecting/departures.py`) has no caller, so a replay trades survivors only",
        rows=("57", "58", "59", "851", "905", "906", "969", "972", "1070"),
        founded_on=("57",),
        files=("adaptive_apex/research/pit_replay.py", "scripts/loop_background.py", "adaptive_apex/prospecting/departures.py"),
        tier=1,
        note="Re-clustered by mechanism under CL-770, by Hussain's \"yes\" (ledger note f33d2db7, 2026-11-17, session A2); his word covers this re-cluster. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is the judge's validators; CL-721 wired the replay's caller there, record-only, and named these proofs out of its scope; F04-SHAPE-MAP-COVERAGE: a different mechanism: the shape-family map, shared only run_specifications.py; F06-TRIAL-REGISTRY-BLANK-SLOTS: a different mechanism: unfilled trial-registry slots; F14-VENDOR-FETCH-AND-TIME: a different mechanism: the vendor fetch path, shared only aligned_series_replay.py; F23-TESTING-ENGINE-LOG: a different mechanism: rows referred to the testing engine's fault log.",
    ),
    Cluster(
        key="F200-MULTI-WRITER-APPEND-CENSUS",
        mechanism="`governance/locked_append.py` `append_line` and its call sites: the ledger, harness ledger, findings, work orders and closure chain append under the lock (addendum 583), but no census names which other stores have more than one appending PROCESS, so the ~60 bare `open(..., \"a\")` writers (e.g. `alerts/outbox.py`, `alerts/rulings.py`, `research/trial_registry.py`) are neither proven single-writer nor moved onto the lock",
        rows=("100", "893", "1396"),
        founded_on=("100",),
        files=("adaptive_apex/governance/locked_append.py",),
        tier=2,
        note="Re-clustered by mechanism under CL-770, by Hussain's \"yes\" (ledger note f33d2db7, 2026-11-17, session A2); his word covers this re-cluster.",
    ),
    Cluster(
        key="F201-FREEZE-BOARD-UNREAD",
        mechanism="`scripts/run_health_checker.py` prints the freeze board's line to stdout before `run_full_assurance`, so no report, alert or health question reads whether a loop is frozen; with I59's three parts (the two RED capability receipts that raise in `full_assurance.py`, `false_alarms.SUITE_OF_CHECKER`, no zero-tolerance P0 in `alerts/rules.py`)",
        rows=("114",),
        founded_on=("114",),
        files=("scripts/run_health_checker.py", "adaptive_apex/health/freeze_board.py", "adaptive_apex/health/full_assurance.py"),
        tier=2,
        note="Re-clustered by mechanism under CL-770, by Hussain's \"yes\" (ledger note f33d2db7, 2026-11-17, session A2); his word covers this re-cluster. DECLINED PROPOSALS at intake — F107-CODE-IDENTITY: a different mechanism: receipts naming their code, shared only run_health_checker.py; F118-RELEASE-GATE-CLEARING: a different mechanism: release gates going stale; F120-NIGHTLY-OVER-ITS-LIMIT: a different mechanism: the nightly's run time.",
    ),
    Cluster(
        key="F202-NON-CL-OPEN-ROWS",
        mechanism="open register items that are not CL rows (old summary rows with no CL row under them, CP rows, M14 rows) cannot be held by any cluster, so no session can be handed them: each must be read against the code and either closed with evidence or given a CL row through the door and joined to the cluster of its mechanism",
        rows=("771",),
        founded_on=("771",),
        files=("tools/fold_clusters.py", "tools/log_fault.py"),
        tier=1,
        note="logged 2026-11-17 by amos-assistant at Hussain's word; sibling of CL-770 (F91) DECLINED PROPOSALS at intake — F21-GOVERNANCE-TOOLING: F21 is the commit and claim tooling; nothing here concerns how a change lands; F27-FAULT-INTAKE: F27 is the door that logs a new fault correctly; this is a backlog of existing non-CL register items to convert or close, not a defect in the door; F91-SESSION-ACCOUNTABILITY: F91 gives every CL row an owning session; these thirty items have no CL id at all, so nothing in F91 can hold them until each is converted or closed.",
    ),
    Cluster(
        key="F203-ARCH-RATIFICATIONS-UNRULED",
        mechanism="architecture and scope questions (authority model, gate set, RECOVERY modelling, scenario applicability, a code collision) that are built or defaulted in code and never ruled, so the code governs on a default nobody ratified",
        rows=("790", "791", "792", "793", "794", "795", "1047", "1089", "1264"),
        founded_on=("790",),
        files=("adaptive_apex/governance/authority.py", "adaptive_apex/runtime/universe_applicability.py"),
        tier=2,
        note="F202 / CL-771: GOV-Q5, G3, G4, G5, Q2, Q7(i) had no CL row; each needs Hussain's ruling (S10).",
    ),
    Cluster(
        key="F204-KILL-SCOPE-UNCONSULTED",
        mechanism="`runtime/kill_switch.py`'s VENUE, INSTRUMENT and STRATEGY scopes are written and no production component consults them",
        rows=("796", "885", "886", "887", "889", "1473", "1667"),
        founded_on=("796",),
        files=("adaptive_apex/runtime/kill_switch.py", "scripts/run_live_loop.py"),
        tier=2,
        note="F202 / CL-771: GOV-Q7 (iii). Distinct from F73 (a missing switch file read as enabled). DECLINED PROPOSALS at intake — F105-MONEY-PATH-ROOT-ANCHOR: F105 anchors the money path's singletons to one data root; it does not decide which components obey a scoped kill; F132-LOOP-SCHEDULER: F132 schedules the standing loops; the gap is which order paths consult VENUE/INSTRUMENT/STRATEGY kill scopes; F73-KILL-SWITCH-MISSING-DEFAULT: F73 reads a MISSING switch file as enabled; here the scoped kill states are written and no component consults them at all.",
    ),
    Cluster(
        key="F205-VENUE-IDENTITY",
        mechanism="the pipeline prices cost on the market event's venue and judges eligibility on the instrument spec's venue, with no check that they agree",
        rows=("800", "927", "929"),
        founded_on=("800",),
        files=("adaptive_apex/runtime/pipeline.py", "adaptive_apex/compliance/universe.py"),
        tier=2,
        note="F202 / CL-771: CP-VENUE-IDENTITY (H2). DECLINED PROPOSALS at intake — F13-BREADTH-AND-THEME: F13 is nominal against effective breadth and themes; this is two venue sources for one instrument with no agreement check; F71-PERMISSION-OWNERS-DISAGREE: F71 is the compliance permission records disagreeing about what is permitted; here cost and eligibility read different VENUE fields.",
    ),
    Cluster(
        key="F206-MAKER-LIVE-PROBE",
        mechanism="post-only cancel and timeout are measured only by a live resting order, and no post-only order path exists",
        rows=("803", "901", "919", "954"),
        founded_on=("803",),
        files=("adaptive_apex/execution/live_kraken_adapter.py",),
        tier=3,
        note="F202 / CL-771: CP-POSTONLY (Y07). A live order is a venue order: parks for the sitting. DECLINED PROPOSALS at intake — F14-VENDOR-FETCH-AND-TIME: F14 is the data vendor fetch and refusal path; this needs a live post-only order at the trading venue to measure cancel and timeout; F23-TESTING-ENGINE-LOG: F23 is the live order path's refusals, stop and ledger leg; a maker measurement probe is a separate act with its own spend authority; F26-ORDER-RACE-CLASSIFIER: F26 grades order races in the harness; nothing here is a race, it is an unmeasured cancel and timeout of a resting order.",
    ),
    Cluster(
        key="F207-TRADED-UNIVERSE-ONE-SOURCE",
        mechanism="traded instruments are named in config and in the bots and adapters with no check that fails when they disagree",
        rows=("806",),
        founded_on=("806",),
        files=("adaptive_apex/config.py", "config/system.yaml"),
        tier=2,
        note="F202 / CL-771: CP-UNIVERSE-TWO-SOURCES (G40). DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation loop's cost input; this is the traded instrument list held in two places with no failing reconciliation; F132-LOOP-SCHEDULER: F132 schedules loops; the gap is a second source of which instruments are traded, not when anything runs; F22-HARNESS-HYGIENE: F22 is test-harness hygiene; the one-member test name is a symptom, the mechanism is the two universe sources.",
    ),
    Cluster(
        key="F208-ATTENTION-INDEX-SURROGATE",
        mechanism="`adaptive_apex/prospecting/attention_index.py` `attention_index`: the index every focus decision ranks on is shrunk rung-1 presence hit yield x depletion (scale 24, a priori), a surrogate that runs against the judged outcome across asset classes (crypto yield 0.882 with 2 judged passes in 5,054 attempts, equity 0.606 with 28 in 9,666), so the index ranks how readily the screen fires in a class, not opportunity",
        rows=("729",),
        founded_on=("729",),
        files=("adaptive_apex/prospecting/attention_index.py",),
        tier=3,
        note="Split out of F183-SHADOW-COMPARATOR-DEPLETION by Hussain's word, ledger note 0ba0a135 (2026-11-17, \"taking your recommendation cl729 split\"), session A2: CL-718 (the shadow challenge's comparator, re-ruled 13089836) and CL-729 (the index's own terms) are separate rulings on separate code. CL-729 is still unruled and SENT BACK for the four steps (R-CL729-1): research, not a build; left unheld (pooled). Research on record: research/R-CL729-index-terms.md, research/R-F183-tenure-under-d.md. DECLINED PROPOSALS at intake — F183-SHADOW-COMPARATOR-DEPLETION: its mechanism is which quantity the shadow challenge compares (the challenger), this is what the index itself measures (the incumbent).",
    ),
    Cluster(
        key="F211-REGIME-STALL-UNGRADED",
        mechanism="a stalled cross-asset panel and a long regime seed gap are recorded by `scripts/regime_loop.py` (seed_gap_days) and `scripts/cross_asset_loop.py` (panel-stalled) and graded or alerted by nothing; the daemon policy is still provisional (register row L24 (b)-(d), CR-REGIME-LIFECYCLE)",
        rows=("780", "1248"),
        founded_on=("780",),
        files=("scripts/regime_loop.py", "scripts/cross_asset_loop.py"),
        tier=3,
        note="split on 2026-11-17 by session A4 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a): a ruling-pending row joined by the F202 / CL-771 sweep left F32-REGIME-LOOPS-NOT-RUNNING ruling-blocked; re-cluster only, no row, cell or ruling changes; left unheld (pooled); its ruling still comes to him through the four steps",
    ),
    Cluster(
        key="F212-KRAKEN-TIER-ROUTE",
        mechanism="crypto cost evidence the registry carries without its scope: the IBKR UK crypto route was never costed against Kraken (CL-1108), and the cost registry's provenance text called Kraken's public schedule refuted without the date it was refuted on (CL-1110); re-founded on these rows 2026-12-18, when CL-778 (the Kraken tier rung, this cluster's founding row) moved to F344-KRAKEN-AOP-DEPOSIT with its own mechanism",
        rows=("1108", "1110"),
        founded_on=("1108", "1110"),
        files=("adaptive_apex/execution/cost_registry.py",),
        tier=2,
        note="split on 2026-11-17 by session A4 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a): a ruling-pending row joined by the F202 / CL-771 sweep left F128-UNPRICED-T2-REGISTRATIONS ruling-blocked; re-cluster only, no row, cell or ruling changes; left unheld (pooled); its ruling still comes to him through the four steps; RE-FOUNDED 2026-12-18 by session A3: CL-778 left for F344-KRAKEN-AOP-DEPOSIT (036f1eaf), so founded_on moves from (\"778\",) to the rows that remain, and the mechanism is restated for them (CL-505: rows begin with founded_on)",
    ),
    Cluster(
        key="F213-PRICEABLE-SPAN",
        mechanism="history before 2026-05-31 cannot be costed: how much priced span research needs, and whether the operator registers backward, are both undecided (register row G39, CP-PRICEABLE-SPAN)",
        rows=("779",),
        founded_on=("779",),
        files=("adaptive_apex/execution/cost_registry.py", "adaptive_apex/research/backtest_costs.py"),
        tier=2,
        note="split on 2026-11-17 by session A4 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a): a ruling-pending row joined by the F202 / CL-771 sweep left F128-UNPRICED-T2-REGISTRATIONS ruling-blocked; re-cluster only, no row, cell or ruling changes; left unheld (pooled); its ruling still comes to him through the four steps",
    ),
    Cluster(
        key="F214-CYCLE-STATION-STUBS",
        mechanism="`scripts/loop_tester.py` `one_cycle`: every station is REPO-rooted by design and the driver tests stub each station by hand, so a new station (CL-04, :435) runs unstubbed and writes the live store from a test; nothing says so until a peer's close reds as ENV or UNKNOWN",
        rows=("831",),
        founded_on=("831",),
        files=("scripts/loop_tester.py", "tests/test_f132_station_timing.py", "tests/test_cl557_tester_bar_refresh.py"),
        tier=2,
        note="split out of F11-REGIME-MODULES-UNREACHED on 2026-11-18 by amos-assistant at Hussain's word (\"yes\", ledger note of 2026-11-18, CL-831 SPLIT): F11 is ruling-blocked by CL-52, and CL-831 needs no ruling; re-cluster only, no row, cell or ruling changes; handed to A5",
    ),
    Cluster(
        key="F215-RELEASE-INTERIM",
        mechanism="prepare an interim --unpromoted release from a commit at or after d6118f40 carrying the Stage-1 set, with a close audit, the stale-carry and carried.py blockers, the Sharia quarantine prepared but not applied, the rollback command and a 24h smoke plan; Hussain adopts (Tier 0)",
        rows=("844",),
        founded_on=("844",),
        files=("tools/release.py", "config/promotion_carried.json", "tools/carried.py"),
        tier=1,
        note="opened 2026-11-18 by amos-assistant at Hussain's order (delegate the fresh interim release to a free engineering session, priority TOP); the brief is his, verbatim in the hand; the session prepares, Hussain adopts DECLINED PROPOSALS at intake — F100-VAULT-READERS-UNPINNED: F100 pins vault readers to a resolved path; it shares release.py only by import and has no bearing on preparing a release; F118-RELEASE-GATE-CLEARING: F118 clears failing gates and carries so promotions can pass; this row is the act of preparing one interim release for adoption, which F118's open rows feed but do not contain; F119-S28-RELEASE-FLOW: F119 builds the section 28 release flow machinery itself (A10, mid-build); this row uses the existing tools once to prepare a release, it changes no flow.",
    ),
    Cluster(
        key="F216-RULE-PROGRAMME",
        mechanism="the rule programme (`research/rule_programme.py`, `config/rule_programme.yaml`) carries L98: cells of the family-by-horizon grid still short of researched rules are owed in waves, each wave admitted, refused on cost or wired; a standing programme, not one fix",
        rows=("777", "912"),
        founded_on=("777",),
        files=("adaptive_apex/research/rule_programme.py", "config/rule_programme.yaml"),
        tier=3,
        note="split from F142-RULE-BREADTH on 2026-11-18: Hussain said \"yes\" in the amos-assistant session to moving CL-777 (the L98 carrier) into its own standing rule-programme cluster; re-cluster only, no row, cell or ruling changed; relayed by amos-assistant, landed by A3 in F142; left POOLED (no hand)",
    ),
    Cluster(
        key="F217-TIMING-LEAK-AND-ROLLING-HOLDOUT",
        mechanism="the judge's overfitting shadow (`research/selection_overfit.py`) has never run the timing-permutation leak reading on the sealed plant store's real pairs, and judging still uses a fixed 25% holdout where R-CL-18's MinTRL-sized rolling window is ruled (register row L28 (a), (d), CR-SELECTION-SHADOW)",
        rows=("774", "1030", "1063", "1065"),
        founded_on=("774",),
        files=("adaptive_apex/research/selection_overfit.py", "adaptive_apex/research/holdout_discipline.py"),
        tier=1,
        note="split on 2026-11-18 by session A2 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a, which names this case): a ruling-pending row joined by the F202 / CL-771 sweep left F01-JUDGE-VALIDATION-SET ruling-blocked while CL-775 needs no ruling; re-cluster only, no row, cell or ruling changes; left unheld (pooled); its ruling still comes to him through the four steps",
    ),
    Cluster(
        key="F218-GICS-MAP-VINTAGE",
        mechanism="the Sharia business screen's GICS exclusion map is keyed on a superseded taxonomy vintage (pre-2023 GICS names) and is still read against 2023 codes, so a reclassified business can pass the screen unread",
        rows=("875",),
        founded_on=("875",),
        files=("adaptive_apex/compliance/ratio_screen.py", "tests/test_instrument_screening.py"),
        tier=2,
        note="moved out of F194 at Hussain's yes (2026-11-19, relayed to amos-assistant by A10); logged by A10 through the door during CL-760; left unheld (pooled) under Hussain's standing pool-release yes",
    ),
    Cluster(
        key="F230-REJECTED-CELL-OUTCOMES",
        mechanism="no rejected creation cell is followed forward to a matured outcome, so no gate's false rejection on live cells can be measured",
        rows=("880", "1003", "1016", "1556"),
        founded_on=("880",),
        files=("adaptive_apex/research/pit_replay.py",),
        tier=2,
        note="logged by A11 under F193 / CL-748: the planted half of H45 is wired there; this is the live half DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is overfitting validators unwired and the fixed 75/25 split; this is the absence of any forward outcome for a REJECTED cell, which no validator supplies; F184-FORWARD-EXPECTATION-BASIS: its mechanism is which backtest figure sets a PASS's forward expectation; this concerns cells that were refused and never go forward at all; F193-GATE-MEASUREMENT-UNCALLED: its mechanism is a built measurement with no caller, closed by wiring it to the plants; this needs a new outcome source that does not exist, a different mechanism and a design act.",
    ),
    Cluster(
        key="F231-BREAKTEST-LENS-UNWRITTEN",
        mechanism="the ratified break-test lens (X24) is measured from a record nothing writes: FIX_DRILL step 14 asks for a break test but not that its prescription, performance and catches be registered through breaktest_record.record, so the lens rates stay UNMEASURED",
        rows=("881", "1033", "1557", "1560"),
        founded_on=("881",),
        files=("FIX_DRILL.md", "adaptive_apex/research/breaktest_record.py"),
        tier=2,
        note="logged by amos-assistant 2026-11-19 from A11's F193 / CL-748 draft f3 (DRILL-14); needs Hussain's ruling (a) require registration at step 14, (b) withdraw the lens to the fixed list, (c) leave it UNMEASURED; released to the pool under the standing release DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 is the release gate's compared suite; it shares only FIX_DRILL.md, and this is the break-test record nothing writes; F139-SUITE-TIME-ONE-RUNNER: F139 is which tests a build owes and how they run; this is the break-test lens record, not the suite; F140-CLOSE-COST: F140 is the close queue's cost; this is a drill step's missing registration of break tests.",
    ),
    Cluster(
        key="F219-OUTSIDE-REPAIR-PREDICTION",
        mechanism="the scenario-change record states its rule for changes outside repair two ways",
        rows=("882",),
        founded_on=("882",),
        files=("adaptive_apex/scenarios/change_ordering.py", "adaptive_apex/scenarios/scenario_changes.py", "tests/test_scenario_changes.py"),
        tier=3,
        note="found by F72 / CL-798, addendum 1331; logged by amos-assistant for A12 and released to the pool under Hussain's standing release",
    ),
    Cluster(
        key="F232-COMMIT-STARVATION",
        mechanism="the commit route refuses any landing whose working line moved during its own ~70-85 s check cycle, so under concurrent landings a long commit (a ledger addendum) is overtaken every try and starves; no turn, queue or lock orders landings, and a hold sent by message cannot stop a retry loop already in flight",
        rows=("874", "991"),
        founded_on=("874",),
        files=("adaptive_apex/governance/safe_commit.py", "tools/safe_commit.py"),
        tier=1,
        note="moved out of F21-GOVERNANCE-TOOLING by amos-assistant 2026-11-19 at Hussain's word (\"you hand 874 to a session to fix\"): F21's hand (A5) has its close queued, and CL-874 is its own mechanism. Measured today: A3 ~25 lost races since 12:15Z, A9 18, A8 15, A10 4, A11 three addendum numbers; three exclusive windows breached by in-flight retry loops",
    ),
    Cluster(
        key="F233-CLOSE-LOCALISATION-COST",
        mechanism="a close spends most of its hours localising each red test by bisection over hundreds of commits, every probe a pytest in a fresh worktree, and records no per-phase time, so the close queue cannot keep pace with submissions",
        rows=("878", "987", "1015", "1348"),
        founded_on=("878",),
        files=("adaptive_apex/governance/handoff_check.py", "adaptive_apex/governance/close_queue.py"),
        tier=1,
        note="moved out of F140-CLOSE-COST by amos-assistant 2026-11-19 (Hussain \"yes\": hand CL-878 to a second session in parallel); logged by A9; pooled",
    ),
    Cluster(
        key="F234-LIVE-LANE-UNCHECKED",
        mechanism="no check before landing runs a live-lane test whose code a change touches: a worktree defaults to the hermetic lane, so focused and select --run deselect every live-state test by name and a moved live-lane pin lands red",
        rows=("837",),
        founded_on=("837",),
        files=("adaptive_apex/governance/test_select.py", "tools/suite_time.py"),
        tier=2,
        note="moved out of F140-CLOSE-COST by amos-assistant 2026-11-19 so F140 can close and the CL-676 fold runner gets its first live use; logged by A4; pooled",
    ),
    Cluster(
        key="F235-EXECUTION-DELAY-REFRESH",
        mechanism="the execution-delay record `data/live/execution_delay.json` that the creation judge, T2 (f) and T2 (g) read is written only when `scripts/measure_execution_delay.py` is run by hand: no loop refreshes it and no reader bounds its age",
        rows=("869",),
        founded_on=("869",),
        files=("scripts/measure_execution_delay.py", "adaptive_apex/research/fill_convention.py", "scripts/t2_live_run.py"),
        tier=3,
        note="split on 2026-11-19 by session A4 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a), on amos-assistant's word: CL-869, logged by A4 while building CL-815, left F131-INTRADAY-HORIZON unable to close; not into F132-LOOP-SCHEDULER, whose close is queued; pooled, unheld",
    ),
    Cluster(
        key="F236-R24-SIM-LEG-FROM-WORDS",
        mechanism="the R-24 (c) conformance reader counts a research note's simulation leg from words (a planned or scratchpad mc_ script, \"simulated\", \"N worlds\") rather than from an existing script, run record or artifact, so a note passes on a plan alone; 59 landed notes conform on text alone",
        rows=("888", "1004", "1012", "1518", "1551", "1566", "1524"),
        founded_on=("888",),
        files=("tools/r24_conformance.py", "adaptive_apex/governance/safe_commit.py", "tests/test_r24_proposal_legs.py"),
        tier=2,
        note="moved out of F74-STANDING-REDS-UNOWNED by amos-assistant 2026-11-19 at A6's measurement (73 non-conforming today; 143 or 132 under a stricter reader): its scope re-fails landed notes against the ratchet pin, so it is an ask for Hussain through the four steps; logged by A4; pooled",
    ),
    Cluster(
        key="F237-CLOSE-PHASE-SPLIT",
        mechanism="a close's checks T and G are timed as one phase, so where a close's hours go cannot be read from its record",
        rows=("891",),
        founded_on=("891",),
        files=("adaptive_apex/governance/handoff_check.py", "tools/handoff_check.py"),
        tier=3,
        note="follow-on of F233 / CL-878 (addendum 1353), asked for by amos-assistant DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: release gate clearing decides what a release may adopt; this is timing a close's phases; F129-TELEGRAM-ACTIVITY-FEED: an activity feed to Hussain; this is the close's own output; F139-SUITE-TIME-ONE-RUNNER: selects and runs the suite; this times T apart from G inside a close, and changes no selection.",
    ),
    Cluster(
        key="F238-WC-HEAD-DISAGREE",
        mechanism="the dispatcher and the close's R/B checks read the vault WORKING COPY alone, and nothing names a disagreement between the working copy and HEAD, so a stale working-copy cell hands out a phantom cluster",
        rows=("890", "1222", "1563", "1626", "1683"),
        founded_on=("890",),
        files=("adaptive_apex/governance/dispatcher.py", "adaptive_apex/governance/handoff_check.py"),
        tier=2,
        note="moved out of F160-LIVE-DISPATCHER by amos-assistant 2026-11-19: F160's hand (A5) has its close queued and an added open row would fail it; logged by A3 from the F29 phantom hand; pooled",
    ),
    Cluster(
        key="F239-LOOP-NOOP-GATE-LEAK",
        mechanism="the loop-stage no-op gate's worlds open the live cache's pair_lock through a path the gate does not re-point, so its I5 hermetic check refuses and the gate cannot prove a loop extraction is a no-op",
        rows=("894", "998"),
        founded_on=("894",),
        files=("scripts/mc_loop_stage_noop.py", "scripts/loop_background.py"),
        tier=1,
        note="found by A3 2026-11-19 in F19 research; a regression of CL-551 (F118, fixed cc1d7a1f); new cluster because F118's close is queued; blocks F19; logged by amos-assistant; pooled DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set; it shares only loop_background.py, not this gate's hermeticity; F118-RELEASE-GATE-CLEARING: same mechanism as CL-551, but F118's hand (A7) has its close queued and every row is folded; an added open row would fail that close; F22-HARNESS-HYGIENE: F22 is test-harness hygiene in general; this is one gate's world re-pointing of the live cache lock, blocking F19.",
    ),
    Cluster(
        key="F240-PILOT-UNIT-OTHER-CALLERS",
        mechanism="outside the live loop's run_cell_pipeline, the pilot's callers and the re-judges still read the flips-unit TURNOVER tables (loop_background.TURNOVER, loop_kk_queue.TURNOVER) or flips/len(posmap) as completed round trips per bar; this sizes window_bars_for at half the trades the pilot then demands, and hands judge_survivor flips as its trips, doubling the charged cost_sr; none of these callers passes run_pilot its positions; pilot_test.trade_unit (F198, 2b75c3e7) is the one unit to wire in",
        rows=("895",),
        founded_on=("895",),
        files=("scripts/loop_kk_queue.py", "scripts/loop_first_pass.py", "scripts/loop_extended_pilots.py", "scripts/loop_open_universe.py", "scripts/loop_ku_pass.py", "scripts/loop_ku_continue.py", "scripts/counterfactual_cost_rejudge.py", "scripts/run_bound_rejudge.py", "scripts/run_convention_recheck.py", "scripts/run_presample_rejudge.py", "scripts/loop_background.py"),
        tier=3,
        note="moved out of F198 on 2026-11-19 under the standing split rule, at A1's F198 hand-off (addendum 1367): F198 closes on the live wiring and a fresh session builds this; none of these callers is a standing loop today; start from research/R-F198-pilot-trade-unit-wiring.md; the three run_*_rejudge scripts move judge verdicts and need their own measurement before any change; adaptive_apex/health/drill_real.py mirrors TURNOVER_FLOOR = 0.0176 and moves with the data-gate prior; split by amos-assistant, pooled",
    ),
    Cluster(
        key="F241-CLOSE-READS-ITS-ENVIRONMENT",
        mechanism="a close's verdict turns on the environment the close runs in (the platform's command-line limit, the live stores joined into its linked tree) and not on the cluster's commits, so a close dies or reds with nothing in the cluster to fix",
        rows=("899", "900"),
        founded_on=("899",),
        files=("adaptive_apex/governance/handoff_check.py", "tests/test_health_receipt_findings.py"),
        tier=2,
        note="asked for by amos-assistant 2026-11-20, handed to A13; tooling and health fixes, no ruling DECLINED PROPOSALS at intake — F139-SUITE-TIME-ONE-RUNNER: F139 is repeated proving work and its cost; this is a close that dies or reds on its environment; F140-CLOSE-COST: F140 is what a close costs and holds while it runs; this is a close that cannot give a verdict at all because of where it runs; F233-CLOSE-LOCALISATION-COST: F233 is the hours spent localising a red by bisection; this is the launch limit and the linked tree's stores, neither a localisation cost.",
    ),
    Cluster(
        key="F242-REGISTER-ORDER-STARTABLE-BLOCKER",
        mechanism="the generated build order admits a row to the frontier on its not-blocked literal alone while the same cell's named live rows are still recorded as its blockers, so the generator and its own blocker-order test disagree and a declared cycle is never named",
        rows=("902", "928", "933"),
        founded_on=("902",),
        files=("tools/register_order.py", "tests/test_register_order_is_derived.py"),
        tier=2,
        note="found by A2 on 2026-11-20 while routing the red amos-assistant relayed after the Order regeneration (vault 2c59517e). The cell that made the cycle was A2's own and is fixed (vault 99a4e93). What remains is the tool DECLINED PROPOSALS at intake — F100-VAULT-READERS-UNPINNED: its mechanism is a test reading the vault working copy where a commit should decide, and this defect reproduces on any pinned bytes; F51-REGISTER-ORDER-EOL: its mechanism is the writer's line endings, a byte defect of --write, not the order the plan computes; F74-STANDING-REDS-UNOWNED: its mechanism is a tripwire red routed to no owner, and this red was routed and owned the same day.",
    ),
    Cluster(
        key="F243-SECTION18-REGISTRATION-UNENFORCED",
        mechanism="ARCH-06 section 18's registration discipline is recorded per held-out batch and nothing completes or reads it: no effect size is registered at creation so power is unknowable, a mechanism ruled after its family's first trial carries no mark and the pool has no wall-clock date to date it, and the exploratory label refuses no promotion",
        rows=("910",),
        founded_on=("910",),
        files=("adaptive_apex/research/registration_record.py", "adaptive_apex/research/family_mechanism.py", "adaptive_apex/research/trial_registry.py", "config/protocol_reference.yaml"),
        tier=2,
        note="the residue of F24 / CL-99 (A5, addendum 1373, build 35a9a676, research/R-CL99-section18-registration-record.md), handed to A15 by amos-assistant on 2026-11-20. Research first: asks R-CL99-1, R-CL99-2, R-CL99-3, R-CL99-4 and R-CL99-5 each owe the four-step method before Hussain sees them, and nothing a ruling gates is built DECLINED PROPOSALS at intake — F05-SPAWN-ROUTE-AND-EDGE-MAP: its mechanism is the route by which a candidate is spawned and the edge map it reads; its rows (CL-42, CL-43, CL-47, CL-56, CL-143) ask for no registration field, as addendum 1373 measured; F06-TRIAL-REGISTRY-BLANK-SLOTS: its mechanism is slots the trial registry leaves blank on a registered try; this row asks for a wall-clock date and a section 18 record the registry was never designed to carry, and for a label that refuses, which is not a blank slot; F24-EVIDENCE-NOT-IN-THE-TREE: its mechanism is evidence a row cites not being re-runnable from the tree, and A5 built that part (CL-60, CL-99, CL-898); this residue is a ruled discipline no code enforces and is handed as its own cluster by amos-assistant; F74-STANDING-REDS-UNOWNED: its mechanism is a standing red test that no owner is routed; nothing here is red, and this row is a ruled registration discipline that no code completes or reads.",
    ),
    Cluster(
        key="F244-PYTEST-SHARED-BASETEMP",
        mechanism="pytest runs launched without a temporary folder of their own share one per-user folder across every session, and its exit-time cleanup fails when sessions overlap",
        rows=("915",),
        founded_on=("915",),
        files=("tools/suite_time.py",),
        tier=3,
        note="logged by A13 on 2026-11-20 at amos-assistant's word, found while building F241; pooled DECLINED PROPOSALS at intake — F139-SUITE-TIME-ONE-RUNNER: F139 is repeated proving work and what it costs; this is a temporary folder shared between sessions, whatever the run costs; F140-CLOSE-COST: F140 is what a close costs and holds; this is the builder's own run ending in a traceback, outside any close; F234-LIVE-LANE-UNCHECKED: F234 is which lane a test runs in; this is where a run keeps its temporary files, the same in either lane.",
    ),
    Cluster(
        key="F245-AUTHORITY-LADDER-NEVER-STEPS",
        mechanism="the authority ladder's one promotion and repair step, SuiteRecord.step_at_boundary, is called by no nightly, loop or tool, so no health suite can earn RED or leave quarantine and the freeze board is inert with no until; what a boundary is for a nightly suite is not ruled",
        rows=("914", "1142", "1424", "1425"),
        founded_on=("914",),
        files=("adaptive_apex/health/authority.py", "scripts/run_health_checker.py"),
        tier=2,
        note="moved out of F20 on 2026-11-20 under the standing split rule at amos-assistant's word, so the ruling-gated row does not hold A8's F20 close; held by A14, research only until ruled; found breaking R-CL114-1 (research/R-CL114-freeze-board-unread.md, step 1.0)",
    ),
    Cluster(
        key="F246-RULED-BEHAVIOUR-UNPLANTED",
        mechanism="a binding ruling's enforcement is graded by CITATION (its id in a test file), never by a plant on the ruled behaviour: nothing shows the citing test fails when the behaviour is broken",
        rows=("920", "925", "934", "1054", "1055", "1326", "1382", "1389", "1421"),
        founded_on=("920",),
        files=("adaptive_apex/health/checkers/architecture.py", "adaptive_apex/health/aimed_plants.py"),
        tier=3,
        note="split from CL-92 (F20) by amos-assistant 2026-11-20 so CL-92 folds on its constant half; sized by the 75 in-force rulings a test cites; the aimed-plant runner of CL-812 is the mechanism to reuse DECLINED PROPOSALS at intake — F107-CODE-IDENTITY: that mechanism is which code wrote a receipt; this is whether a test asserts a ruled behaviour; F20-HEALTH-ESTATE: its hand closes on the built rows; this is a new build sized by 75 rulings, moved out on amos-assistant's word; F66-ARTIFACT-RECORDS-UNGUARDED: that mechanism is unguarded records under artifacts/; this is a ruling's enforcement test. 2026-12-03 (A15, amos-assistant's word): CL-1054 and CL-1055 moved in from F263-FIGURE-CHECK-WEEK-EXIT, built with R-CL920-1's E-B/E-C (RULED, ledger addendum 1591).",
    ),
    Cluster(
        key="F247-CLAIM-RULING-CHECK-NEW-CLUSTER",
        mechanism="the claim tool reads the rulings queue only for a cluster already in the cluster table, so a ruling-blocked row in a cluster that does not exist yet is granted the shared claim that the same row in a known cluster is refused",
        rows=("921", "930", "947", "1466", "1521", "1603"),
        founded_on=("921",),
        files=("tools/fold_claim.py",),
        tier=2,
        note="logged 2026-11-20 by A14 at amos-assistant's word, found landing CL-914's door lines for F245; needs no ruling; one file DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 is how a red release gate is attributed and cleared at a close; no release gate is read by the claim's ruling check; F119-S28-RELEASE-FLOW: F119 is the one-session-one-tree refusal of the claim and commit routes; this is the ruling-queue read, a different guard in the same file; F121-AGENT-LAW-HOOKS: F121 is what the session hooks print; no hook is involved here; F172-CLEAR-PER-CLUSTER: F172 is when a session may clear between clusters; this is who may take a claim; F91-SESSION-ACCOUNTABILITY: F91 is whether a handed session finishes and closes its assignment; this is whether a claim may be taken at all before a ruling.",
    ),
    Cluster(
        key="F249-ASK-READINESS-UNREADABLE-NO-CURE",
        mechanism="the ask-readiness check dates a step heading by the commit that introduced it and says a rename cures an unreadable one, so a note whose steps are in order in git but whose headings it cannot read has no route to READY once its results have landed",
        rows=("922", "923", "938", "1042", "1060", "1079", "1388", "1505", "1602"),
        founded_on=("922",),
        files=("adaptive_apex/governance/ask_readiness.py",),
        tier=2,
        note="logged 2026-11-20 by A9 from F85 / CL-741 (research/R-F85-entitlement-and-what-waits-on-it.md section 17); the door first joined it to F197 and amos-assistant moved it to a cluster of its own the same day, pooled, so F197's queued close is not held open; CL-923 (A15) joins it DECLINED PROPOSALS at intake — F197-ASK-FOUR-STEP-UNCHECKED: that mechanism is that no check existed before an ask reached Hussain, and it is built; this is a defect in the check it built",
    ),
    Cluster(
        key="F248-EVT013-PERSISTENCE-LOSES-CHANGE",
        mechanism="`adaptive_apex/runtime/regime_events.py` `detect` applies its persistence window to the change between two successive calls and keeps no state, so a change refused for want of supporting observations is never offered again",
        rows=("924",),
        founded_on=("924",),
        files=("adaptive_apex/runtime/regime_events.py", "adaptive_apex/scenarios/family_regime_builders.py"),
        tier=3,
        note="Found 2026-11-20 by A10 in the step-4 simulation of CL-918 (F25). Not joined to F25: F25 is rulings a record cites and no ruling holds; this is a detector's own logic. Not joined to F11-REGIME-MODULES-UNREACHED: F11 is modules built and reached by nothing; this is a defect inside one.",
    ),
    Cluster(
        key="F250-IDLE-SESSION-WAKE",
        mechanism="nothing wakes a session that ended a turn with its next step known and nobody prompting, so startable work waits for a human or the assistant to message it; the wake is a design with a cost, to be ruled",
        rows=("926", "940", "1008"),
        founded_on=("926",),
        files=("tools/stall_reader.py", "adaptive_apex/governance/coord_speed.py"),
        tier=2,
        note="handed to A14 by amos-assistant on 2026-11-20 on Hussain's word (ledger note 41ab5f85); four steps first, no build before he rules DECLINED PROPOSALS at intake — F91-SESSION-ACCOUNTABILITY: F91 is whether a handed session finishes and closes its assignment, verified after the fact; this is what prompts a session to act at all between messages, a mechanism F91 reads the lack of and does not supply.",
    ),
    Cluster(
        key="F251-COPY-ARTIFACTS-UNCOPIED",
        mechanism="an estate copy takes part of the artifacts folder while its own repository indexes all of it, so a question that diffs the folder against the index reads every uncopied record as a loss in every copy",
        rows=("931", "950"),
        founded_on=("931",),
        files=("adaptive_apex/health/benchmark.py", "adaptive_apex/governance/git_env.py", "adaptive_apex/health/artifact_records.py"),
        tier=3,
        note="logged by A7 while profiling CL-909 (F118); its own cluster at the assistant's word (2026-11-20), so F20's close is not held; pooled by the assistant DECLINED PROPOSALS at intake — F20-HEALTH-ESTATE: same estate, but A8 closes F20 today and the assistant ruled an open row must not hold that close; the mechanism (what a copy takes against what its index holds) is copy-specific; F22-HARNESS-HYGIENE: shares git_env.py only; F22 is a harness's own git touching the live repository, this is a copy's index naming files the copy never took; F74-STANDING-REDS-UNOWNED: shares benchmark.py only; F74 is reds nobody owns, this raises no red (the question is in shadow).",
    ),
    Cluster(
        key="F252-HANDSOFF-LAUNCHER",
        mechanism="a session that finished its cluster cannot begin the next hand until Hussain types /clear, because nothing starts a fresh context for it; a launcher that does so changes who starts work and is a design with a cost, to be ruled",
        rows=("935", "1553", "1558", "1572", "1573", "1623", "1630", "1631", "1632", "1635", "1636", "1679"),
        founded_on=("935",),
        files=("adaptive_apex/governance/dispatcher.py", "tools/dispatch.py", "adaptive_apex/governance/clear_rule.py"),
        tier=2,
        note="logged 2026-11-20 by A3 on amos-assistant's hand, on Hussain's answer \"c\" to R-CL926-2 (ledger 500e50f1); four steps first, one ask, nothing built before he rules; F172-CLEAR-PER-CLUSTER is closed DECLINED PROPOSALS at intake — F140-CLOSE-COST: F140 is what a hand-off close costs and holds (the session it ties up, the gates it runs); this is what starts the next context after the close is submitted, which no close mechanism does; F160-LIVE-DISPATCHER: F160 chooses and records the next hand from the approved batch; this is who starts a fresh process to take that hand, which F160 leaves to Hussain's /clear by its ruled option (b), R-CL658-2; F167-RESEARCH-CARRY: F167 carries committed research to the next holder at a hand-over; this is whether a fresh context is started at all, not what it is shown once started.",
    ),
    Cluster(
        key="F253-MOVED-REFUSAL-OUTSIDE-TURN",
        mechanism="a worktree landing is refused MOVED when the working line moves during its plan; CL-874's landing turn (953d53cf) orders every route landing, so the row's residual is a mover from outside the route, and its close as FIXED by 953d53cf is asked of Hussain",
        rows=("872",),
        founded_on=("872",),
        files=("adaptive_apex/governance/safe_commit.py", "tools/safe_commit.py"),
        tier=2,
        note="moved out of F119-S28-RELEASE-FLOW on 2026-11-20 by A10 at amos-assistant's word, so F119 can close while CL-872's close waits on Hussain (ledger addendum 1392, research/R-CL872-moved-refusal-under-the-turn.md); left unheld (pooled); nothing to build unless he rules otherwise DECLINED PROPOSALS at intake — F232-COMMIT-STARVATION: F232 built the turn that orders route landings; this row is the refusal measured before that turn existed, and its open question is only whether the turn closes it; F119-S28-RELEASE-FLOW: F119 is how a worktree session lands; its other rows are done, and this row waits on a ruling, not a build.",
    ),
    Cluster(
        key="F254-DATA-GATE-TURNOVER-PRIOR",
        mechanism="the data gate's a-priori turnover (prepare_instrument's min(TURNOVER.values()), the kk-queue and first-pass gate calls, drill_real's mirror) is a table in position flips read as completed round trips per bar; a round-trip prior needs a ruled figure",
        rows=("937",),
        founded_on=("937",),
        files=("scripts/loop_background.py", "adaptive_apex/research/data_gate.py", "scripts/loop_kk_queue.py", "scripts/loop_first_pass.py", "adaptive_apex/health/drill_real.py"),
        tier=3,
        note="split from F240 / CL-895 by A4 on 2026-11-20 at the F240 build: F240 closes on the callers it built; this row waits on R-CL895-1 (the prior's basis: a measured completed-trip table on the Phase 1 basket, or the instrument's own measured minimum); pooled DECLINED PROPOSALS at intake — F240-PILOT-UNIT-OTHER-CALLERS: F240 is the per-cell callers, each measuring its own positions with no new figure; this is an instrument-level prior read before any rule runs, which needs a ruled figure, and F240 closes on what it built; F62-BOUNDARY-OWNER-CALLERS: F62 is who owns the holdout boundary in the callers; this is the unit of the data gate's turnover prior, not the boundary; F70-DATA-GAP-OPEN-ITEMS: F70 is data gaps raised as open items; this is a unit error in the gate's own estimate, which no fetch closes.",
    ),
    Cluster(
        key="F255-RUNTIME-ATTRIBUTION-DEAD-IMPORT",
        mechanism="a runtime module whose own import names a class its source module never defined, reached by nothing, so the break has stood since the initial commit",
        rows=("936",),
        founded_on=("936",),
        files=("adaptive_apex/runtime/attribution.py", "adaptive_apex/runtime/trade_lifecycle.py"),
        tier=3,
        note="Found 2026-11-20 by A5 measuring CL-907 (F21). Not joined to F11-REGIME-MODULES-UNREACHED: F11 is ruling-blocked by CL-52 and is A5's hand, and amos-assistant holds this row as placeholder owner for the next batch; the mechanism (a module unreached) is F11's kind, so a fold may merge them later. Logged as F253-RUNTIME-ATTRIBUTION-DEAD-IMPORT; renumbered F255 before landing because A10's fa4805f8 took F253 first (the board records the move)",
    ),
    Cluster(
        key="F256-RULED-BEHAVIOUR-RESIDUE",
        mechanism="the residue of CL-920's build: binding rulings that a recorded plant leaves with no assertion proof (UNREACHED or CRASHED), each a candidate for a reader, and a ruled-behaviour driver nothing re-runs, so a recorded proof can only go stale",
        rows=("943", "944", "959", "1296", "1472"),
        founded_on=("943",),
        files=("adaptive_apex/governance/declared_plants.py", "scripts/run_ruled_behaviour.py"),
        tier=3,
        note="moved out of F246-RULED-BEHAVIOUR-UNPLANTED on 2026-11-20 by A13 at amos-assistant's word, so F246 can close on CL-920, CL-925 and CL-934 while its two residue rows are pooled (ledger addendum 1399, research/R-CL920-ruled-behaviour-plants.md); placeholder owner amos-assistant",
    ),
    Cluster(
        key="F257-CLOSE-QUEUE-BACKLOG",
        mechanism="the close queue's service rate (two slots, runs of hours) is below its arrival rate and nothing measures, bounds or reports the lag, so the backlog and each verdict's delay grow without limit",
        rows=("946", "1081", "1087", "1223", "1637"),
        founded_on=("946",),
        files=("adaptive_apex/governance/close_queue.py", "tools/close_queue.py"),
        tier=1,
        note="logged by A13 2026-11-20 at amos-assistant's word (take the close-queue backlog, research first, the four steps on what would cut the lag); placeholder owner amos-assistant, pooled DECLINED PROPOSALS at intake — F140-CLOSE-COST: F140 is what ONE close costs and holds (the session it ties up, the gates it selects, how often it runs them); this is the QUEUE's aggregate: arrivals above the service rate and a lag nothing measures or bounds, which stands even at a fixed per-close cost. F140's close is also queued (A9), and an open row added there would fail it, as with F233 and F234; F149-AGENT-ROLE-REGISTRY: F149 is a vendor-neutral role registry; it shares close_queue.py only as one route a role uses, not the queue's service rate; F151-HOOK-UPKEEP: F151 is session-hook upkeep (the finish notice re-armed by memory, hook-ran records); it touches the close's notice, not how fast closes are served.",
    ),
    Cluster(
        key="F258-DATA-GATE-CAN-TEST-CONSTANT",
        mechanism="the data gate's per-cell can_test reading is near-constant: prepare_instrument hands it the CROSS-FAMILY minimum turnover, so on daily records 2,990 of 2,991 cells read CANNOT-TEST (2,991 under the round-trip prior), a check that cannot answer its own question; the basis of the per-cell planning value needs a ruling",
        rows=("949",),
        founded_on=("949",),
        files=("scripts/loop_background.py", "adaptive_apex/research/data_gate.py", "adaptive_apex/research/creation_feedback.py"),
        tier=3,
        note="logged by A14 2026-11-20 from R-CL895-1 step 1 F2 (research/R-CL895-1-gate-turnover-prior.md); first joined F254 by mechanism at the door, moved here before landing at amos-assistant's word so that F254 builds R-CL895-1 option C on CL-937 alone: F254 is the prior's UNIT, this is the choice of planning value; placeholder owner amos-assistant, pooled; four steps owed before its ruling is asked",
    ),
    Cluster(
        key="F259-PREREG-CRITERION-INFEASIBLE",
        mechanism="a pre-registration's deciding criterion is not checked, before the scored run, to be satisfiable by the inputs it names (a deciding world or window with no decisions, or a cell that cannot fill), so a gate can be committed and run whose verdict was fixed in advance",
        rows=("951",),
        founded_on=("951",),
        files=("adaptive_apex/governance/ask_readiness.py",),
        tier=3,
        note="logged 2026-11-20 by A7 from F206 / R-CL803-2 (research/R-CL803-2-kraken-tif-with-fees.md section 106), at amos-assistant's word, as its own row; written POOLED with amos-assistant as placeholder owner at its word (A7 holds F206, CL-692); F258 is A14's (CL-949) DECLINED PROPOSALS at intake — F197-ASK-FOUR-STEP-UNCHECKED: F197 is whether the four steps ran in order before an ask; that check is built and passed here. This row is whether a pre-registered criterion can be met at all, a property of the pre-registration's content, not of the step order.; F247-CLAIM-RULING-CHECK-NEW-CLUSTER: F247 is the claim tool's ruling check for a new cluster; no claim or ruling check is involved here.; F249-ASK-READINESS-UNREADABLE-NO-CURE: F249 is ask_readiness misreading a note's headings or misnaming a cause; here it read the headings correctly, and the gap is a check it was never given..",
    ),
    Cluster(
        key="F260-TURNOVER-TABLE-STALE",
        mechanism="the families' a-priori turnover table is measured once and never re-measured or dated",
        rows=("955", "965", "1067"),
        founded_on=("955",),
        files=("scripts/loop_background.py", "scripts/loop_kk_queue.py"),
        tier=3,
        note="F254 leftover (R-CL895-1 F5); key F260 because F258 and F259 are taken DECLINED PROPOSALS at intake — F06-TRIAL-REGISTRY-BLANK-SLOTS: trial registry slots, not turnover figures; F198-PILOT-TRADE-UNIT-WIRING: the pilot's trade unit, not the table's currency; F240-PILOT-UNIT-OTHER-CALLERS: callers' unit (flips vs trips), not whether the figures are current; its close is queued.",
    ),
    Cluster(
        key="F263-FIGURE-CHECK-WEEK-EXIT",
        mechanism="a time-boxed trial ends by its own window with no keep-or-drop put to Hussain, so the check silently stops and nothing notices",
        rows=("989",),
        founded_on=("989",),
        files=("adaptive_apex/governance/coordinator_figure_check.py", "tools/hooks/coordinator_figure_check.py"),
        tier=3,
        note="pooled by amos-assistant on 2026-11-30, kept out of F149 so A10's provisional F149 builds stay claimable (CL-875 -> F218 precedent); logged by A10 through the door, vault row 874ce50c; the keep-or-drop is with Hussain; key F263 because F261 and F262 are unlogged drafts (A15's privileged-temp-entry, A1's stage re-score); placeholder owner amos-assistant; 2026-12-03 (A15, amos-assistant's word): CL-1054 and CL-1055 moved to F246-RULED-BEHAVIOUR-UNPLANTED, their mechanism being R-CL920-1's E-B extended (RULED, ledger addendum 1591)",
    ),
    Cluster(
        key="F265-QUEUED-CLOSE-REOPEN-ROUTE",
        mechanism="a cluster reopened after its close was queued stays assigned and queued, so dispatch never sees it and the stale close runs to a certain failure",
        rows=("1001", "1019", "1489"),
        founded_on=("1001",),
        files=("adaptive_apex/governance/dispatcher.py", "adaptive_apex/governance/close_queue.py", "adaptive_apex/governance/assignments.py"),
        tier=1,
        note="logged by amos-assistant on 2026-11-30 at Hussain's word: attack the root, not the instance DECLINED PROPOSALS at intake — F140-CLOSE-COST: F140 measures what a close costs in gate time; this fault is about which clusters reach dispatch, not close cost; F149-AGENT-ROLE-REGISTRY: F149 is the agent role registry; it shares files by accident, not this mechanism; F160-LIVE-DISPATCHER: F160 built the dispatcher and its own close is queued (-269); joining would reproduce this very fault on it.",
    ),
    Cluster(
        key="F266-NESTED-TRIAL-UNCOUNTED",
        mechanism="a look the trial pool registers is never counted by the programme's effective-trial reader: R-CL-09 counts the nested regime test as one trial, pool_deflation counts an EPISODE only as a SCREEN",
        rows=("994",),
        founded_on=("994",),
        files=("adaptive_apex/research/pool_deflation.py", "adaptive_apex/research/regime_weight_test.py"),
        tier=3,
        note="logged 2026-11-30 by A5 from F11 / CL-782's research (research/R-CL782-regime-station-wire.md, defect 4); first joined F17 by mechanism, moved to its own cluster at amos-assistant's word (option (a), 2026-11-30) so its needs-ruling does not hold A6's F17; key F266 because F264 is unseen in any register and is skipped as a possible unlogged draft (the F261/F262 precedent); placeholder owner amos-assistant DECLINED PROPOSALS at intake — F11-REGIME-MODULES-UNREACHED: F11 wires the regime modules; this row is how a look is COUNTED, a property of the trial pool's reader, and F11 is itself ruling-held; F17-CREATION-FEEDBACK-CIRCUIT: same counting mechanism (CL-07's programme count), declined only so a YES row does not block A6's live hand.",
    ),
    Cluster(
        key="F268-LIVE-ORDER-PATH-RESIDUE",
        mechanism="the live order path still has no cash ledger leg, no venue-held stop, no outage classifier in use and no neutral probe, and IBKR's client-id echo on a resting unfilled order is undecided (register row L19 (b)-(e), CR-LIVE-ORDER-PATH)",
        rows=("809", "1075", "1107", "1117", "1118", "1119", "1121", "1164", "1165", "1166", "1167", "1168", "1180", "1181", "1187", "1188", "1189", "1190", "1191", "1202", "1207", "1208", "1209", "1249", "1254", "1256", "1257", "1259", "1260", "1299", "1300", "1301", "1330", "1331", "1332", "1333", "1334", "1335", "1338", "1344", "1372", "1375", "1497", "1501", "1510", "1559", "1599", "1655", "1675"),
        founded_on=("809",),
        files=("adaptive_apex/runtime/live_bot.py", "adaptive_apex/runtime/reconciler.py", "adaptive_apex/runtime/venue_guard.py", "adaptive_apex/execution/live_ibkr_adapter.py"),
        tier=2,
        note="split on 2026-12-02 by session A4 under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a; amos-assistant's word to A4 the same day): a ruling-pending row joined by the F202 / CL-771 sweep (door lines aa9e1f0f) left F23-TESTING-ENGINE-LOG ruling-blocked while CL-785, which needs no ruling, waited; re-cluster only, no row, cell or ruling changes; left unheld (pooled). Its ruling (CL-174's exit design; R-F23-1; hand-trading a quarantined book) is on the live order path, which a provisional build may not cover (ledger 0766b79b); F267 is skipped as reserved for A4's held residual draft (CL-915).",
    ),
    Cluster(
        key="F267-PRIVILEGED-TEMP-ENTRY",
        mechanism="a process running with a privilege ordinary sessions lack writes entries into the user's shared temp folders that ordinary sessions cannot read or remove, and nothing names that process",
        rows=("1041",),
        founded_on=("1041",),
        files=("tools/scratch_sweep.py",),
        tier=3,
        note="logged by A4 on 2026-12-02 from A15's 2026-11-29 draft (F244 / CL-915); held at the door by OWNER_BUSY until now",
    ),
    Cluster(
        key="F272-FOUR-STEP-ENFORCEMENT-GAP",
        mechanism="a build resting on a self-resolved ruling reading is admitted without a READY four-step note (NOT_OWED rows) or keeps no check after the claim",
        rows=("1043", "1051", "1083", "1438", "1449", "1550"),
        founded_on=("1043",),
        files=("adaptive_apex/governance/provisional_build.py", "tools/fold_claim.py", "tools/handoff_check.py"),
        tier=1,
        note="logged 2026-12-03 by amos-assistant on Hussain's 'yes do it now' DECLINED PROPOSALS at intake — F118-RELEASE-GATE-CLEARING: F118 is gate budgets and clearing; this is ruling readiness at claim and close; F119-S28-RELEASE-FLOW: F119 is release flow and session binding; this is provisional-build admission; F91-SESSION-ACCOUNTABILITY: F91 is session identity and accountability; this is the four-step admission gate's scope.",
    ),
    Cluster(
        key="F273-RULED-NOT-APPLIED",
        mechanism="a ruled or ratified option's follow-up act (switch, literal, build) is owned by no one after the ruling is recorded, so the outcome can stay unapplied while the record reads it done",
        rows=("1045",),
        founded_on=("1045",),
        files=("adaptive_apex/governance/ruling_record.py", "tools/record_ruling.py", "tools/rulings_tickets.py"),
        tier=1,
        note="logged 2026-12-03 by amos-assistant on Hussain's 'ys' to dispatching addendum 1542's acts and his question whether it happened before; step 1 is the historical audit DECLINED PROPOSALS at intake — F111-RULING-QUOTE-FALLBACK: F111 is the quote binding of a RULINGS line; this is the follow-up act a ruled option owes; F119-S28-RELEASE-FLOW: F119 is release flow and session binding; record_ruling is shared only as a file; F35-SITTING-RULING-ROUTE: F35 routes a ruling to the sitting and its row (asking and recording); this is what happens after: the ruled option's own acts going unapplied.",
    ),
    Cluster(
        key="F274-NIGHTLY-SCRATCH-UNREMOVABLE",
        mechanism="scratch made under a token ordinary sessions do not hold (the 02h-09h window) is owner-only by Python's mkdtemp DACL and is never removed by the one token that can remove it",
        rows=("1049",),
        founded_on=("1049",),
        files=("adaptive_apex/governance/scratch.py",),
        tier=3,
        note="logged by A4 on 2026-12-03 while building F267 / CL-1041, whose new report measured 13,521 such entries DECLINED PROPOSALS at intake — F267-PRIVILEGED-TEMP-ENTRY: F267's gap is that nothing NAMED the entries or their window, closed in tools/scratch_sweep.py at 21839407; this row's gap is that nothing REMOVES them, which only the making token can do, a fix in scratch.py and the run that holds that token.",
    ),
    Cluster(
        key="F276-SWING-HELDOUT-LESSONS",
        mechanism="turning the held-out point-in-time evidence on swing strategies into better-designed candidates: return decomposition, selection-aware ranking, family judging, asymmetric exits and sizing, judged only on unseen replays",
        rows=("1076",),
        founded_on=("1076",),
        files=("adaptive_apex/research/pit_replay.py", "adaptive_apex/research/family_scope.py"),
        tier=3,
        note="research cluster opened at Hussain's word 2026-12-04; S9: no strategy is built ahead of its own evidence DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: validates the judge's own statistics; this designs and tests new swing candidates from held-out evidence; F04-SHAPE-MAP-COVERAGE: covers the shape map's reach; this is a performance-driven redesign; F118-RELEASE-GATE-CLEARING: clears promotion release gates; unrelated mechanism.",
    ),
    Cluster(
        key="F277-D-GATE-CALIBRATION",
        mechanism="the coverage of promotion_judge condition (d)'s sequential stopping interval on our own shortfall distributions at the station's look counts",
        rows=("1086", "1513"),
        founded_on=("1086",),
        files=("adaptive_apex/testing/promotion_judge.py", "adaptive_apex/testing/containment.py"),
        tier=3,
        note="Split from F268 at Hussain's send-back of R-F23-1 (2026-12-04), so F268 closes on its rows; research by the four steps DECLINED PROPOSALS at intake — F03-DATA-GATE-GATES-NOTHING: its mechanism is a data gate that refuses nothing; condition (d) does gate, and the question is whether its interval covers at the station's look counts; F181-G62-GATES-NOTHING: its mechanism is the G6-2 edge gate deciding nothing; this row is the calibration of T-R3's cost-precision interval, a different gate and quantity; F68-FORWARD-COST-BASIS: its mechanism is units and naming in the forward stage's cost comparisons; this row is the coverage of a sequential stopping interval, a statistical calibration.",
    ),
    Cluster(
        key="F280-ACCOUNT-ID-IN-PUBLIC-TREE",
        mechanism="a live broker account identifier is committed in clear text across tracked files of a repository mirrored publicly, and no check (the backup's G4 scans secret patterns only) looks for account identifiers",
        rows=("1129", "1629", "1638"),
        founded_on=("1129",),
        files=("config/system.yaml", "config/config_loader.py"),
        tier=2,
        note="audit intake 2026-12-09 (V-105); tier 2 by the stated definition (undetectable by the health estate), provisional DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation loop's cost input; this is an account identifier published in tracked files, not a cost figure; F132-LOOP-SCHEDULER: F132 is the tester loop's cadence and work; this is a disclosure of an account id in the tree, unrelated to scheduling; F204-KILL-SCOPE-UNCONSULTED: F204 is kill-switch scopes nobody consults; this is an identifier committed in clear text, not a switch.",
    ),
    Cluster(
        key="F283-ROUTER-MATURATION-UNREACHABLE",
        mechanism="the FABRIC return router credits only matured legs, and its maturation rule (63 paper periods AND >= 30 fills) is unreachable for one-fill hold legs and years away for the rest, so scope receives no outcome feedback",
        rows=("1134", "1137", "1401", "1443", "1458", "1651", "1652", "1656", "1691"),
        founded_on=("1134",),
        files=("adaptive_apex/prospecting/boundary_learning.py",),
        tier=3,
        note="audit intake 2026-12-09 (V-210); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F15-PREMIUM-AND-BUCKET-ROUTE: F15 is the fabric-to-creation handover of family and bucket; this is the router's maturation rule that no leg can meet, so it never learns.",
    ),
    Cluster(
        key="F284-EDGE-AGAINST-ZERO",
        mechanism="the evidence sizer and the G6-2 scale gate measure edge against zero, while the stage exit measures against a baseline; no benchmark, beta or excess term exists in testing, governance or runtime",
        rows=("1135", "1509", "1554"),
        founded_on=("1135",),
        files=("adaptive_apex/testing/evidence_sizing.py",),
        tier=3,
        note="audit intake 2026-12-09 (V-403); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F101-SIZER-OMITS-DEPLOYED-FLAT: F101 is the sizer's paper returns omitting the deployed flat fee; this is the sizer and G6-2 measuring edge against zero instead of a benchmark; F122-SIZE-BY-EVIDENCE-RULING: F122 is the unrouted ruling on the evidence shrink; this is the missing benchmark or excess term in the edge itself; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is oversampling and quiet-versus-stuck forward evidence; this is what the sizing edge is measured against.",
    ),
    Cluster(
        key="F281-PROVENANCE-VENUE-LABEL",
        mechanism="a series' provenance has one venue field, the venue it is priced and calendared at, and no field for the exchange its bars came from, so a cross-exchange series (Binance bars priced at Kraken) is a silent choice where the replay adapter says it must be a stated one",
        rows=("1154", "1381"),
        founded_on=("1154",),
        files=("adaptive_apex/series/provenance.py", "adaptive_apex/replay/csv_replay_adapter.py"),
        tier=3,
        note="audit intake 2026-12-09 (V-107); moved out of F14-VENDOR-FETCH-AND-TIME by amos-assistant at A9's route (F14 is ruling-blocked by CL-1111 and CL-979, and its mechanism is vendor fetch-and-time, not the provenance schema); Hussain 2026-12-09 'get it done now'. Tier 3, provisional.",
    ),
    Cluster(
        key="F285-ALERT-INCIDENT-LIFECYCLE",
        mechanism="the notifier's incident state is not the condition's state: a standing P1 goes silent after one repeat, an acknowledged key is never resolved so its recurrence is never sent, an unreadable or stale source resolves an open incident, and the notifier's own death is recorded where only the notifier could deliver it",
        rows=("1224", "1225", "1226", "1280", "1356"),
        founded_on=("1224",),
        files=("adaptive_apex/alerts/queue.py", "adaptive_apex/alerts/outbox.py", "adaptive_apex/alerts/rules.py", "scripts/loop_alerts.py", "adaptive_apex/health/watcher.py"),
        tier=2,
        note="Opened 2026-12-09 by session A10 acting as audit role R16 (automation observability) in the V1.5 breadth pass, logging only; held by amos-assistant for a builder's hand. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost input and its registration-need page, it shares queue.py only for the baseline shelf; F104-NO-BACKUP: the backup copy rule, a condition, not the queue's incident lifecycle; F116-RECEIPT-CHAIN-WATCH: the receipt chain's readiness condition, shares rules.py only. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is creation's cost input and the registration-need page; this is the queue's incident lifecycle for every P1; F104-NO-BACKUP: the backup copy condition rule; shares rules.py only; F116-RECEIPT-CHAIN-WATCH: the receipt chain's readiness condition; shares rules.py only; F129-TELEGRAM-ACTIVITY-FEED: F129 renders the day's activity on the channel; this is the incident lifecycle of conditions already sent, the repeat and escalation of a standing P1.",
    ),
    Cluster(
        key="F286-NONFINITE-GATE-INPUTS",
        mechanism="gates whose refusals are written as `<`/`>` comparisons admit NaN, because every comparison with NaN is False; no finite-domain check at the gate's inputs or parameters",
        rows=("1229", "1230", "1231", "1278", "1282", "1283", "1291", "1292", "1357", "1376"),
        founded_on=("1229",),
        files=("adaptive_apex/runtime/economics.py", "adaptive_apex/runtime/data_integrity.py"),
        tier=3,
        note="logged by audit role R15 (W04.05, dossier CASE E02); both gates are on the RuntimePipeline path, which no daemon loop runs today DECLINED PROPOSALS at intake — F14-VENDOR-FETCH-AND-TIME: vendor fetch timing, not numeric domain; F25-GOV-CITED-RULINGS: that cluster is about rulings cited without a ledger entry; this is numeric-domain handling in the gate; F74-STANDING-REDS-UNOWNED: that cluster is about standing RED gates with no owner; this is a gate that cannot refuse NaN.",
    ),
    Cluster(
        key="F287-SENSITIVITY-LEG-UNRESOLVABLE",
        mechanism="the weekly judged cost-sensitivity sample is sized by a fixed compute budget, not by the count its own censoring rule needs, so it resolves no point and skips the high-cost tail",
        rows=("1232",),
        founded_on=("1232",),
        files=("scripts/cost_sensitivity_weekly.py", "adaptive_apex/research/cost_sensitivity.py"),
        tier=3,
        note="logged by audit role R15 (W04.05 sensitivity analysis) DECLINED PROPOSALS at intake — F20-HEALTH-ESTATE: generic health estate; the mechanism here is a sampling design; F75-WEEKLY-JOB-RERUNS-ON-RESTART: that cluster is the job re-running on every daemon start; this is the sample size of a run that runs once.",
    ),
    Cluster(
        key="F288-CONFIG-KEYS-UNCONSUMED",
        mechanism="configuration keys declared and versioned in CONFIG_KEYS that no decision code reads, so changing them changes the config identity and nothing else",
        rows=("1233", "1325"),
        founded_on=("1233",),
        files=("adaptive_apex/config.py", "adaptive_apex/runtime/config_resolution.py", "adaptive_apex/runtime/pipeline.py"),
        tier=3,
        note="logged by audit role R15 (W04.05, dossier CASE X01) DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: cost inputs to the loops, not unconsumed gate keys; F207-TRADED-UNIVERSE-ONE-SOURCE: two sources for the traded universe, not an unread key; F25-GOV-CITED-RULINGS: rulings cited without ledger text, not unread keys; F74-STANDING-REDS-UNOWNED: standing RED gates with no owner, not configuration keys that no code reads.",
    ),
    Cluster(
        key="F289-SHORTFALL-SIDE-BLIND",
        mechanism="the estate's implementation-shortfall arithmetic (Perold's four parts) carries no order side, so a sell's shortfall is recorded with the buy's sign",
        rows=("1234",),
        founded_on=("1234",),
        files=("adaptive_apex/research/implementation_shortfall.py", "adaptive_apex/testing/t1_paper.py"),
        tier=3,
        note="logged 2026-12-09 by A12 as audit role R05 (W07.06) at amos-assistant's word; latent (no production consumer); placeholder owner amos-assistant DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the creation judge's validation set; this is the shortfall estimator's sign, sharing t1_paper.py by file only; F134-QUEUED-CARRY-UNGRADED: F134 grades the delayed twin's carried orders; this is the sign convention of the Perold parts, not carry; F14-VENDOR-FETCH-AND-TIME: F14 is vendor fetch and time; shares t1_paper.py by file only.",
    ),
    Cluster(
        key="F290-DRAWDOWN-NONPOSITIVE-EQUITY",
        mechanism="the forward drawdown measure filters out every equity point at or below zero before measuring, so a path that reaches zero reads no drawdown and a total loss reads as partial",
        rows=("1235",),
        founded_on=("1235",),
        files=("adaptive_apex/testing/forward_intake.py", "adaptive_apex/research/forward_feedback.py"),
        tier=3,
        note="logged 2026-12-09 from A4 as audit role R05 (W01.04, dossier FP07) draft; latent (no equity <= 0 today); intake owner amos-assistant at Hussain's word DECLINED PROPOSALS at intake — F256-RULED-BEHAVIOUR-RESIDUE: F256 holds ruled behaviours not yet in code; this is an arithmetic domain error in an existing measure; F50-PASS-CANNOT-BE-REVOKED: F50 is revocation of a pass; this is the drawdown input that revocation would read, sharing forward_feedback.py by file only; F68-FORWARD-COST-BASIS: F68 is the cost basis of forward and paper figures; this is the drawdown measure discarding non-positive equity, sharing forward_intake.py and forward_feedback.py by file only.",
    ),
    Cluster(
        key="F291-BUCKET-COST-IGNORED",
        mechanism="the bucket forecaster stores its own round-trip cost and never passes it to the bucket statistics, so every bucket is fitted at the 80 bps default whatever cost the model was built with",
        rows=("1236",),
        founded_on=("1236",),
        files=("adaptive_apex/research/bucket_model.py", "adaptive_apex/research/calibration_dataset.py"),
        tier=3,
        note="logged 2026-12-09 from A11 as audit role R05 (W04.04, dossier E01) draft; dormant (EmpiricalBucketForecastModel unregistered); intake owner amos-assistant at Hussain's word",
    ),
    Cluster(
        key="F292-EVIDENCE-EXPIRY-TEXT-TIME",
        mechanism="a lifecycle time comparison done on timestamp text rather than on parsed, timezone-normalised instants, with no invalid or date-only rule",
        rows=("1245", "1698", "1699"),
        founded_on=("1245",),
        files=("adaptive_apex/runtime/evidence_ledger.py",),
        tier=3,
        note="audit R12 W02.01; dossier FP26 DECLINED PROPOSALS at intake — F205-VENUE-IDENTITY: F205 is which venue an instrument trades on; this is the evidence ledger comparing expiry instants as text, sharing pipeline.py by file only; F268-LIVE-ORDER-PATH-RESIDUE: F268 is the live order path; evidence expiry is a lifecycle time comparison in the evidence ledger, not an order-path step; F288-CONFIG-KEYS-UNCONSUMED: F288 is config keys no code reads; this is a time comparison done on timestamp text, a different mechanism.",
    ),
    Cluster(
        key="F293-CREDENTIAL-SCOPE",
        mechanism="a credential is not scoped to the process that needs it: any caller can read any secret, and read-only work holds order-capable (and unattested) venue rights",
        rows=("1246",),
        founded_on=("1246",),
        files=("adaptive_apex/secret_env.py", "scripts/capture_venue_telemetry.py", "scripts/venue_fee_measure.py", "scripts/measure_per_instrument_cost.py"),
        tier=2,
        note="found by the R06 audit session 2026-12-09 (W03.01); dossier CASE T07 DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: its mechanism is the cost inputs the loops read, not which credential they hold; F132-LOOP-SCHEDULER: F132 is the loop scheduler; the fault is that read-only loops hold an order-capable, unattested key, which no scheduling change touches; F139-SUITE-TIME-ONE-RUNNER: suite runtime, unrelated; F14-VENDOR-FETCH-AND-TIME: vendor fetch timing, not credential scope; F72-FILL-CAPTURE-UNSCHEDULED: F72 is when fill capture runs; this is which venue rights the credential it loads carries, a credential-scope mechanism.",
    ),
    Cluster(
        key="F294-CLOSURE-REPROBE-UNEXECUTED",
        mechanism="the closure chain's certificate records a fresh-seed re-probe that is a constant callback returning the night's precomputed green, so the seeded re-verification it claims is never executed",
        rows=("1284",),
        founded_on=("1284",),
        files=("adaptive_apex/health/closure_chain.py",),
        tier=3,
        note="dossier FP49; dormant route (last CLOSE act 2026-09-19) on a nightly-run path; also found by A6 in the challenge wave DECLINED PROPOSALS at intake — F119-S28-RELEASE-FLOW: its mechanism is the section 28 integration and release flow (live-ready line, promotion gate, tree binding); this row is a constant re-probe callback inside the closure chain, which no release-flow change touches; F193-GATE-MEASUREMENT-UNCALLED: its mechanism is the H45 door measurement that no loop calls; this row's code IS called nightly, and its defect is that the re-probe ignores its seed; F25-GOV-CITED-RULINGS: its mechanism is config/system.yaml and runtime/economics.py holding two cost sources; it shares only the file closure_chain.py, not the re-probe callback; F86-WORK-ORDER-RETIREMENT: its mechanism is how a health work order retires through fix_loop.py's quiet-day close; this row is the CLOSE certificate's re-probe, and the cluster is CLOSED.",
    ),
    Cluster(
        key="F295-FIXED-NOT-ADOPTED",
        mechanism="a register row's FIXED carries no adoption state: nothing compares the build a FIXED row cites with the adopted release, so 'fixed on the line' and 'running' read the same",
        rows=("1285",),
        founded_on=("1285",),
        files=("adaptive_apex/governance/promotion.py", "tools/fold_clusters.py", "adaptive_apex/governance/red_routing.py"),
        tier=3,
        note="re-measured from R01 1/2's unlogged note (8 of 10, not 10). Related cluster F119-S28-RELEASE-FLOW is held by A14, the drafting session, so it was not joined here to avoid self-routing; amos-assistant may join it there if the mechanism is judged the same DECLINED PROPOSALS at intake — F104-NO-BACKUP: its mechanism is off-disk copies of the estate; it shares only fold_clusters.py; F118-RELEASE-GATE-CLEARING: its mechanism is a release gate that cannot reach PASS (stale gates, undeclared estate state); this row is the register's FIXED state versus an already-adopted release; F257-CLOSE-QUEUE-BACKLOG: its mechanism is the close queue's service rate below its arrival rate; this row is the register's FIXED carrying no adoption state, which holds whatever the queue's throughput; F74-STANDING-REDS-UNOWNED: its mechanism is tripwire reds recorded as baseline and routed to no owner; this row is about adoption state, not red tests.",
    ),
    Cluster(
        key="F296-READ-COMMAND-STARTS-RUNNER",
        mechanism="the close queue's read commands (status, report) start the detached runner as a side effect, so reading the queue's state writes to it",
        rows=("1286",),
        founded_on=("1286",),
        files=("tools/close_queue.py",),
        tier=3,
        note="found by R01 2/2 (A10) as outside its share, confirmed from the code by R12 (A14) without running it DECLINED PROPOSALS at intake — F140-CLOSE-COST: its mechanism is what a close costs and holds (session tie-up, gate selection, run frequency); this row is a read command that launches the runner, a side effect, not a cost; F149-AGENT-ROLE-REGISTRY: its mechanism is the agent role registry and blind reads; it shares only the file close_queue.py; F151-HOOK-UPKEEP: its mechanism is session hook upkeep by hand; the cluster is CLOSED and shares only the file.",
    ),
    Cluster(
        key="F297-VENDOR-DATA-RIGHTS",
        mechanism="vendor-licensed data can be committed to and pushed from a repository mirrored publicly, and no record names the vendor terms or which tracked files are vendor-derived",
        rows=("1287",),
        founded_on=("1287",),
        files=("adaptive_apex/governance/backup.py",),
        tier=3,
        note="audit challenge wave 2026-12-09 (R12 group 2), from R06 1/3 F5 and dossier CASE T21; sibling of F280 (account id in the public tree), different content and rule DECLINED PROPOSALS at intake — F104-NO-BACKUP: F104's mechanism is that nothing copies the estate off its one disk; this is about what a push publishes and whether it may, a rights question rather than a missing copy; F182-LIVE-DISK-UNWATCHED: F182's mechanism is that nobody reads the live disk's free space; this fault concerns licensed content in tracked files, unrelated to disk capacity; F280-ACCOUNT-ID-IN-PUBLIC-TREE: F280's mechanism is a broker account identifier in clear text; this is licensed third-party content whose permission is a contract question, and its cure (a rights record plus an export check) differs.",
    ),
    Cluster(
        key="F298-HOST-CLOCK-UNRECORDED",
        mechanism="no standing process measures and records the host clock's offset against an independent source; the one skew check sits on the live order path and keeps its reading in memory",
        rows=("1288",),
        founded_on=("1288",),
        files=("adaptive_apex/runtime/venue_guard.py",),
        tier=3,
        note="audit challenge wave 2026-12-09 (R12 group 2), from R06 1/3 F6 and dossier CASE T08 (T08's 'service stopped' is the trigger-start service's normal state) DECLINED PROPOSALS at intake — F135-T2-UNKNOWN-ORDER: F135 is T2 never looking an unknown order up at the venue; the host clock offset is recorded by no process at all and concerns time, not order state; F14-VENDOR-FETCH-AND-TIME: F14's time mechanism is vendor fetch timing and origin time of market events; this is the host's own clock, read by no fetch; F268-LIVE-ORDER-PATH-RESIDUE: F268 is the live order path's missing legs (cash ledger, venue stop, outage classifier); this is the host clock that every standing loop reads, order path or not; F28-LIVE-PATH-RESIDUE: F28 is fill latching and two live runners on one account; a missing host clock offset record is not an order-lifecycle mechanism.",
    ),
    Cluster(
        key="F299-HELPER-ASSUMES-INPUT-SHAPE",
        mechanism="series helpers that assume their input's shape (sorted order) instead of checking it, and return a plausible wrong answer when it does not hold",
        rows=("1289",),
        founded_on=("1289",),
        files=("adaptive_apex/series/alignment.py",),
        tier=3,
        note="logged by audit role R12 (challenge wave, session A15) from dossier CASE FP33; dormant on the standing loops at 58c89261. The number may collide with another challenge-wave draft: renumber at landing. DECLINED PROPOSALS at intake — F286-NONFINITE-GATE-INPUTS: F286's mechanism is a gate or helper admitting NaN or infinite values; FP33 is a helper that assumes its input is chronologically ordered and returns bars[-1] without checking order, an input-shape assumption with finite values.",
    ),
    Cluster(
        key="F300-CROSS-VALIDATION-PATHS",
        mechanism="selection reads one held-out path (a fixed final 25% plus anchored walk-forward); no purged k-fold or combinatorially purged cross-validation gives the distribution of out-of-sample paths",
        rows=("1304",),
        founded_on=("1304",),
        files=("adaptive_apex/research/walk_forward.py", "adaptive_apex/research/fold_refit.py", "adaptive_apex/research/holdout.py"),
        tier=3,
        note="Context: the walk-forward and holdout modules. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01-JUDGE-VALIDATION-SET: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F176-MULTI-INSTRUMENT-LANE: F176-MULTI-INSTRUMENT-LANE: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F198-PILOT-TRADE-UNIT-WIRING: F198-PILOT-TRADE-UNIT-WIRING: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F301-MULTIPLE-TESTING-DEPTH",
        mechanism="multiple-testing control stops at the SPA test's first step and the weekly BHY over judged rows; no step-down procedure names WHICH rules beat the benchmark, and no Bayesian or empirical-Bayes evaluation weighs power against false discovery",
        rows=("1305", "1306", "1693"),
        founded_on=("1305",),
        files=("adaptive_apex/research/hansen_spa.py", "adaptive_apex/research/cross_rule_door.py", "adaptive_apex/research/batch_control.py"),
        tier=3,
        note="Context: the selection statistics over the trial population. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F04-SHAPE-MAP-COVERAGE: F04-SHAPE-MAP-COVERAGE: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F08-HUNT-BY-SHAPE: F08-HUNT-BY-SHAPE: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F193-GATE-MEASUREMENT-UNCALLED: F193-GATE-MEASUREMENT-UNCALLED: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F302-PERFORMANCE-RESAMPLING",
        mechanism="the resampling machinery feeds significance and a retired drawdown door only; no confidence interval on a selected strategy's Sharpe or returns, no trade-sequence Monte Carlo, and no measurement of how much a seeded stochastic gate moves across seeds",
        rows=("1307", "1308", "1309", "1695"),
        founded_on=("1307",),
        files=("adaptive_apex/research/monte_carlo.py", "adaptive_apex/research/robustness_gate.py"),
        tier=3,
        note="Context: monte_carlo.py's bootstrap machinery and the gate doors it feeds. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01-JUDGE-VALIDATION-SET: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F02-GATES-THAT-CANNOT-FAIL: F02-GATES-THAT-CANNOT-FAIL: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F147-NR7-SINGLE-VARIANT: F147-NR7-SINGLE-VARIANT: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F303-STRESS-SCENARIOS",
        mechanism="a strategy is judged on one calendar alignment over its whole history; nothing re-runs it on shifted rebalance dates or on named historical crisis windows",
        rows=("1310", "1311"),
        founded_on=("1310",),
        files=("scripts/run_specifications.py", "adaptive_apex/research/robustness_gate.py"),
        tier=3,
        note="Context: the rule stepping (single_returns) and the gate doors. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01-JUDGE-VALIDATION-SET: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F02-GATES-THAT-CANNOT-FAIL: F02-GATES-THAT-CANNOT-FAIL: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F147-NR7-SINGLE-VARIANT: F147-NR7-SINGLE-VARIANT: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F304-CAPACITY-IMPACT",
        mechanism="no test sweeps notional against measured market impact to find the size at which an edge is consumed; impact is only priced at one notional into the cost registry",
        rows=("1312",),
        founded_on=("1312",),
        files=("adaptive_apex/execution/impact_estimate.py", "adaptive_apex/execution/cost_registry.py"),
        tier=3,
        note="Context: the execution cost modules (impact_estimate.py is a self-declared placeholder: the seam). Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10-LOOP-COST-INPUT: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F114-STATED-GAPS-SHAPE: F114-STATED-GAPS-SHAPE: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F128-UNPRICED-T2-REGISTRATIONS: F128-UNPRICED-T2-REGISTRATIONS: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F305-LIVE-CHAMPION-CHALLENGER",
        mechanism="no live comparison runs a candidate beside an incumbent on split capital, so a replacement is adopted on paper evidence alone",
        rows=("1314",),
        founded_on=("1314",),
        files=("adaptive_apex/testing/scheduler.py", "scripts/t2_live_run.py"),
        tier=3,
        note="Context: the T2 station and its scheduler. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01-JUDGE-VALIDATION-SET: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F03-DATA-GATE-GATES-NOTHING: F03-DATA-GATE-GATES-NOTHING: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F101-SIZER-OMITS-DEPLOYED-FLAT: F101-SIZER-OMITS-DEPLOYED-FLAT: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F306-COMPLEXITY-PENALTY",
        mechanism="selection carries no penalty for the number of free parameters: the plateau door records parameter_count and nothing reads it",
        rows=("1315",),
        founded_on=("1315",),
        files=("adaptive_apex/research/parameter_plateau.py", "adaptive_apex/research/robustness_gate.py"),
        tier=3,
        note="Context: the plateau door and gate assembly. Opened 2026-12-10 by live-review from the verified testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01-JUDGE-VALIDATION-SET: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F02-GATES-THAT-CANNOT-FAIL: F02-GATES-THAT-CANNOT-FAIL: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line; F147-NR7-SINGLE-VARIANT: F147-NR7-SINGLE-VARIANT: its mechanism is a different defect; this row's mechanism is an absent testing method, named in the new cluster's mechanism line.",
    ),
    Cluster(
        key="F307-TEST-TOOLCHAIN",
        mechanism="the estate's tests are run only by the nightly promotion and by hand, with no commit-time run, no measure of what they exercise, no static checking, no generated-input tooling, no scheduled fault injection and no load test, so a defect class the suite's design cannot see is never searched for",
        rows=("1316", "1317", "1318", "1319", "1320", "1321"),
        founded_on=("1316",),
        files=("tools/release.py", "tools/promote.py", "adaptive_apex/governance/release_gates.py"),
        tier=3,
        note="Context: how the suite is run, selected and measured (dev requirements, release/promotion runners, gate selection). Opened 2026-12-10 by live-review from the verified code-testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F106-SEALED-SUITE: F106-SEALED-SUITE's mechanism is a different defect; this row is an absent code-testing method of the new cluster; F119-S28-RELEASE-FLOW: F119-S28-RELEASE-FLOW's mechanism is a different defect; this row is an absent code-testing method of the new cluster; F139-SUITE-TIME-ONE-RUNNER: F139-SUITE-TIME-ONE-RUNNER's mechanism is a different defect; this row is an absent code-testing method of the new cluster.",
    ),
    Cluster(
        key="F308-ENGINE-ORACLES",
        mechanism="the backtest and paper engines are checked by unit tests and planted gates but have no oracle on their OUTPUTS: no pinned verdicts that fail on change, no end-to-end run of a standing loop, and no metamorphic relation over prices or dates",
        rows=("1322", "1323", "1324"),
        founded_on=("1322",),
        files=("scripts/run_specifications.py", "adaptive_apex/testing/t1_paper.py", "scripts/replay_decisions.py", "conftest.py"),
        tier=3,
        note="Context: the engine's step and judge path and the suite that exercises it. Opened 2026-12-10 by live-review from the verified code-testing inventory; tier 3 by the stated definition, provisional. DECLINED PROPOSALS at intake — F100-VAULT-READERS-UNPINNED: F100-VAULT-READERS-UNPINNED's mechanism is a different defect; this row is an absent code-testing method of the new cluster; F105-MONEY-PATH-ROOT-ANCHOR: F105-MONEY-PATH-ROOT-ANCHOR's mechanism is a different defect; this row is an absent code-testing method of the new cluster; F106-SEALED-SUITE: F106-SEALED-SUITE's mechanism is a different defect; this row is an absent code-testing method of the new cluster; F307-TEST-TOOLCHAIN: F307 is the test toolchain around the estate (commit-time runs, coverage, static analysis, generated and fault-injection harnesses); this row is an oracle on the backtest and paper engines' own outputs (run_specifications, t1_paper, replay_decisions), a different mechanism and context window (live-review's split, 2026-12-10).",
    ),
    Cluster(
        key="F309-T1-COMMON-MODE-INPUTS",
        mechanism="the T1 paper runner reads label and learning inputs owned by other loops with no isolation, so one torn non-protective file stops every leg's step",
        rows=("1358",),
        founded_on=("1358",),
        files=("scripts/t1_paper_run.py",),
        tier=2,
        note="Audit R06 depth pass 2026-12-10 (A4), W11.06 ablation. Protective inputs (screening register, T0 pins) are out of scope: they halt by design. DECLINED PROPOSALS at intake — F03-DATA-GATE-GATES-NOTHING: F03 is about the data gate not gating; this is about non-gating inputs halting the step; F131-INTRADAY-HORIZON: F131 is the intraday horizon wait; unrelated mechanism; F132-LOOP-SCHEDULER: F132 is the tester's single clock and cadence; this is input isolation inside one station; F97-SCORECARD-TRUNCATED: F97 is the tester writing a torn scorecard in place; this row is the runner READING inputs it does not own with no isolation.",
    ),
    Cluster(
        key="F310-COST-SCAN-BLIND",
        mechanism="the section 39 T1 static scan that keeps R-002 closed cannot see a cost rate named with the plain word cost, nor any literal outside adaptive_apex, so a second cost source can be added green",
        rows=("1359",),
        founded_on=("1359",),
        files=("tests/test_cost_registry_conformance.py",),
        tier=3,
        note="Audit R06 depth pass 2026-12-10 (A4), W11.01 section 39 conformance plants. DECLINED PROPOSALS at intake — F17-CREATION-FEEDBACK-CIRCUIT: F17 is the failed-family to next-spawn circuit; family_convention.py is named here only as the one real rate the scan misses; F176-MULTI-INSTRUMENT-LANE: F176 holds CL-829, a rate the scan DID catch in a lane build; this row is the scan's own blind spot for names it cannot match; F199-PIT-REPLAY-PROOFS: F199 is point-in-time replay proofs; this row is the cost-literal detector, not replay.",
    ),
    Cluster(
        key="F311-S39-T10-BOUNDARY",
        mechanism="section 39 T10's registry-boundary rejection of a nominal count without its effective counterpart has no enforcement and no test",
        rows=("1360",),
        founded_on=("1360",),
        files=("adaptive_apex/scenarios/gate_artifact.py",),
        tier=3,
        note="Audit R06 depth pass 2026-12-10 (A4), W11.01 not-activated requirement. DECLINED PROPOSALS at intake — F310-COST-SCAN-BLIND: F310 is section 39 criterion T1's cost-literal scan missing names and files; this row is criterion T10 (a nominal n without an effective sample is not rejected), a different criterion, mechanism and fix; F53-MILESTONE-UNSCORED: F53 is about milestone criteria left unscored; this is a missing boundary check on the gate record's sample fields.",
    ),
    Cluster(
        key="F312-INTAKE-IDENTITY-WITNESS",
        mechanism="tester intake admits a strategy's identity from the feed row without comparing it to an independent witness: the feed is the ledger row itself, missing fields are skipped, interval and instruments are never compared, and the pool spawn row is hashed but not compared",
        rows=("1365",),
        founded_on=("1365",),
        files=("adaptive_apex/testing/intake.py", "scripts/loop_tester.py"),
        tier=3,
        note="latent: 0 of 48 current registry rows disagree with their spawn witness (2026-12-10). Dossier case A02 (p.59). I47 (DONE) built the present-field compare only. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: the judge's validation set for cells, upstream of the pass; this is what the tester admits after a pass is written; F09-LOOP-RECORD-UNTIMED: loop records missing their time stamps; the shared file is only the pass store, and the defect here is an identity compare at admission; F115-BASKET-PAPER-ROUTE: a multi-instrument basket has no paper route at all; this is single-instrument rows admitted with an unverified identity; F116-RECEIPT-CHAIN-WATCH: the receipt chain's watch; shares loop_tester.py only by file, not mechanism; F50-PASS-CANNOT-BE-REVOKED: F50 is a forward pass that can never be revoked once admitted; this row is intake admitting a strategy whose family, instrument or interval is never compared with its spawn witness: an identity check at admission, not revocation; F97-SCORECARD-TRUNCATED: a torn scorecard workbook from an in-place save; nothing about what identity intake admits.",
    ),
    Cluster(
        key="F313-PIT-COMPANION-INPUT-SHAPE",
        mechanism="the point-in-time companion computes with a point rule over daily dates and is handed the live judge's objects as they are: the averaged station's params and intraday window stamps, so it fails or defers on every such row",
        rows=("1366",),
        founded_on=("1366",),
        files=("adaptive_apex/research/pit_companion.py", "adaptive_apex/research/pit_replay.py"),
        tier=2,
        note="contradicts CL-858's FIXED condition ('produces figures once a release carrying a20cfd60 is adopted and one sweep has run'): both hold since 2026-12-08/09, 0 figures. Dossier T17 / master D09. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: the judge's validation set for a cell; this is a record-only companion beside the replay that never computes, not what the judge validates on; F14-VENDOR-FETCH-AND-TIME: holds CL-858's cache staleness, now cured by the producer; the cache is current and the companion still fails on the shape of the params it is given; F184-FORWARD-EXPECTATION-BASIS: the forward expectation's basis; shares pit_replay.py by file only, the defect here is the companion's input shape.",
    ),
    Cluster(
        key="F314-UNIVERSE-DEPARTURE-UNWIRED",
        mechanism="the universe writer never derives a node's listing status, so the built departure path (departures.apply_listing / diff over listing_reconciliation) has no production caller and the point-in-time universe cannot record a departure",
        rows=("1367", "1604"),
        founded_on=("1367",),
        files=("scripts/run_prospecting.py", "adaptive_apex/prospecting/departures.py", "adaptive_apex/prospecting/emission.py"),
        tier=2,
        note="F04 (CP-SURV-1) DONE 2026-09-26 claims status is derived; no caller since 7cad5741. Corrects the cause stated in CL-481 and in CL-1156's 2026-12-09 dated note. Needs a venue listing source per class (VendorListing); an unread listing must not depart anything (the module already refuses). DECLINED PROPOSALS at intake — F103-CACHE-PAIR-JOINT-READ: torn reads of a series cache pair; emission.py is shared by file only, the defect here is a status never derived; F15-PREMIUM-AND-BUCKET-ROUTE: holds CL-481's hold-route survivorship remedy (a selection-basis label); this is the universe writer that cannot record any departure for any route; F156-DISCOVERED-BASIS-MISATTRIBUTED: the screening basis named on an approval; shares run_prospecting.py by file only.",
    ),
    Cluster(
        key="F315-FILL-RECEIPT-UNRECONCILED",
        mechanism="fill receipts on the MX-07 chain are matched by fill_id alone and never compared with the held fills store they attest, so consumers of the store (venue book, emitter) read values no receipt vouches for",
        rows=("1368",),
        founded_on=("1368",),
        files=("scripts/receipt_events.py", "adaptive_apex/reporting/receipts.py", "adaptive_apex/reporting/l_emitter.py", "adaptive_apex/testing/venue_book.py", "tests/test_receipts_chain.py"),
        tier=3,
        note="found by the R12 depth pass on W02.01 (item 5.6, session A11, 2026-12-10). Latent: 0 of 14 held fills drift today. The fix is reader-side (cross the chain against the store each cycle and refuse or flag a mismatch, keyed by venue and fill_id) plus R-G03's invariant 6 as a test; it does not need the signature layer (phase B). DECLINED PROPOSALS at intake — F108-ENVIRONMENT-PINS: F108 pins the interpreter and packages a release runs on; it shares l_emitter.py only, and nothing here concerns environment identity; F110-LEARNED-GATE-CR007: F110 is the learned ledger's publication gate testing CR-007's five conditions for CHANGE receipts; this is fill receipts never being compared with the held fills they attest, a cross-store check on a different event kind and different consumers (venue book, fills panel); F113-RECEIPT-CHAIN-LOCK: F113 serialises the chain's writers so seq and prev_hash cannot fork; this is the payload of an already-written receipt never being reconciled with its source row, which the lock neither causes nor prevents.",
    ),
    Cluster(
        key="F316-COST-GUARD-PREMISE-STALE",
        mechanism="the config cost scalar and the registry disagree on every current USD-quoted Kraken round trip (160 vs 180), and the guard built to detect that is registered inactive on a premise that stopped holding when the conversion leg was added",
        rows=("1369",),
        founded_on=("1369",),
        files=("adaptive_apex/runtime/config_resolution.py", "config/system.yaml", "tests/test_cost_registry_pipeline_integration.py"),
        tier=2,
        note="drafted 2026-12-10 by A12 as audit role R05 (depth pass); placeholder owner amos-assistant DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation loop's cost input; the loop reads the registry, and this is the config scalar's guard and its pinned tests; F132-LOOP-SCHEDULER: F132 is loop scheduling; shares config/system.yaml by file only; F25-GOV-CITED-RULINGS: F25 is two decision-path numbers attributed to rulings with no text; this is a conflict guard left off after its premise changed; F288-CONFIG-KEYS-UNCONSUMED: F288 is config keys that nothing consumes; this row is a consumed guard (cost_scalar_vs_registry) registered INACTIVE on a premise false since 2026-10-26: a stale premise on a live comparison, not an unconsumed key.",
    ),
    Cluster(
        key="F317-FRAMEWORK-UNIT-FEASIBILITY",
        mechanism="the capital framework solves and records deployed GBP sizes without asking whether the leg has a live route or whether the size is a venue quantity at the venue's increment, so an unholdable leg reads SIZED and takes book share",
        rows=("1379",),
        founded_on=("1379",),
        files=("adaptive_apex/testing/framework_deployment.py", "adaptive_apex/testing/capital_framework.py"),
        tier=3,
        note="order-path half already logged (CL-1118, CL-1260, F268). Increments from audit/venue_reads/ibkr_contract_details_2026-12-10.json. DECLINED PROPOSALS at intake — F246-RULED-BEHAVIOUR-UNPLANTED: ruled behaviours without plants; this is a missing feasibility check against the venue size increment, not an unplanted ruling; F47-HELD-BOOK-SERIES-KEY: keys a cache file on the registry name so a leg has no risk series; here the leg IS measured and sized, at a quantity the venue cannot trade; F57-ISUS-RESEARCH-PROXY: which series stands for ISUS (research proxy vs trade route); nothing about converting a deployed GBP amount into a venue quantity; F68-FORWARD-COST-BASIS: the forward stage's cost basis (which cost figure judges a leg); this is whether the framework sizes a leg that has no route or is below one venue unit, before any cost is read.",
    ),
    Cluster(
        key="F318-FABRIC-CLOCKS-UNRATIFIED",
        mechanism="the fabric's clocks and sizes (phase, cadences, windows, tolerances, k, level coverage) are code-chosen figures with no ratified basis, and the table's scope moves with them",
        rows=("1392",),
        founded_on=("1392",),
        files=("adaptive_apex/prospecting/exploration_slice.py", "scripts/run_prospecting.py", "adaptive_apex/prospecting/focus_allocator.py"),
        tier=3,
        note="from the fabric contract refinement, Q5 (Hussain 2026-12-10); step 3 investigation measures the scope link DECLINED PROPOSALS at intake — F156-DISCOVERED-BASIS-MISATTRIBUTED: that cluster is a discovered instrument's basis misattributed; this row is the fabric's unratified clocks and sizes; F170-SHADOW-PROMOTION-NOT-APPLIED: that cluster is the shadow table's promotion not being applied; this row is the figures the table is sized and clocked by, which no ruling set; F183-SHADOW-COMPARATOR-DEPLETION: that cluster is the shadow comparator depleting; this row is the unratified clock and size figures the table runs on; F245-AUTHORITY-LADDER-NEVER-STEPS: that cluster is the budget governor's authority ladder never stepping; this row is unratified clock and size figures, not authority steps.",
    ),
    Cluster(
        key="F319-REPEATED-BAR-STAMPS",
        mechanism="the intraday cache publishes and serves rows that repeat one bar stamp, and no owner on the sweep's write or read path de-duplicates, refuses or records them",
        rows=("1393",),
        founded_on=("1393",),
        files=("adaptive_apex/data_vendors/market_data.py", "adaptive_apex/series/trusted_series.py"),
        tier=3,
        note="Found 2026-12-10 by A8 building CL-1267 (F43). Decide between de-duplicating identical repeats at the write (recording the 13 differing ones as vendor disagreements) and refusing at the read; measure what the sweep's fits on the 66 series move before either. DECLINED PROPOSALS at intake — F04-SHAPE-MAP-COVERAGE: F04 is which shapes the hunt maps; this is duplicate rows in the cached data every consumer reads; F103-CACHE-PAIR-JOINT-READ: F103 is a CSV and its sidecar read as one pair under one lock; the repeated rows are inside one consistent CSV; F281-PROVENANCE-VENUE-LABEL: F281 is which venue a provenance record names; repeated rows are a defect in the bars themselves, whatever venue labels them; F43-TRUSTED-PREFIX-UNENFORCED: F43 is which TAIL bars may be consumed (R-TB-4's trusted prefix); repeated interior rows are not a tail question and CL-1267 measured that they cannot hide an open bar.",
    ),
    Cluster(
        key="F320-T1-EQUITY-UNMARKED-STEP",
        mechanism="the T1 paper engine writes a leg equity on a new scale (x1001) with no series_rebase marker and no price move, so every reader of the leg path reads the rescale as performance",
        rows=("1397",),
        founded_on=("1397",),
        files=("adaptive_apex/testing/t1_paper.py",),
        tier=3,
        note="Found 2026-12-10 by session A4 in F101 / CL-1183 step 1 (book-level paper path); one leg, S-BG-7900, in the whole T1 store. DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: its mechanism is the judge validation set; this is the T1 engine writing equity on a new scale; F134-QUEUED-CARRY-UNGRADED: its mechanism is the queued carry grading; this is an unmarked equity rescale; F14-VENDOR-FETCH-AND-TIME: its mechanism is vendor fetch and time; the cached price shows no x1000 move, so the vendor series is not the cause on the evidence.",
    ),
    Cluster(
        key="F262-STAGE-RESCORE-UNRECORDED",
        mechanism="R3's stage gate: every scenario bearing on a mechanism built during a stage is re-scored and recorded before the stage is declared finished; for L01 (pilot trade unit) and L04 (bar completeness) no re-score was recorded, and L01's named re-measurement predates its wiring",
        rows=("1400",),
        founded_on=("1400",),
        files=("adaptive_apex/scenarios/gate_scorer.py", "scripts/measure_pilot_trade_unit.py"),
        tier=3,
        note="logged 2026-12-10 by A1 from F198's NOT_CLOSED close (check R, CL-961 orphan CR-PILOT-TRADE-UNIT), drafted 2026-11-29 (F199 note Part 8) under the key F262 that F263 and F266 skipped for it; placeholder owner amos-assistant, who hands it DECLINED PROPOSALS at intake — F06-TRIAL-REGISTRY-BLANK-SLOTS: its mechanism is blank trial-registry slots; this is an owed scenario re-score, sharing pilot_test.py only by the proposal's path; F153-BROKER-BAR-CUTOVER: its mechanism is the broker bar cut-over; this is the bar-completeness item's owed re-score; F198-PILOT-TRADE-UNIT-WIRING: its wiring rows are built and folded; the owed re-score spans two items (L01 and L04) and is a stage-gate act, not the wiring, and joining it would hold F198's close on work outside its mechanism; F43-TRUSTED-PREFIX-UNENFORCED: its mechanism is the trusted-prefix exclusion reaching the loop, which is built; this row is an owed scenario re-score across two items.",
    ),
    Cluster(
        key="F321-INDEX-EXTRACTABILITY-UNMEASURED",
        mechanism="the attention index's extractability factors (long-leg share, life remaining, diversification) have no producer and default to 1.0, so the index cannot apply the ruled short-leg-only zero",
        rows=("1402", "1433", "1440"),
        founded_on=("1402",),
        files=("adaptive_apex/prospecting/attention_index.py", "scripts/run_prospecting.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F02-GATES-THAT-CANNOT-FAIL: F02 is creation's robustness and drawdown doors that never come out the other way; this row is a fabric mechanism, not a creation gate verdict; F20-HEALTH-ESTATE: F20 is the health checker's own questions and monitors; this row is fabric code (no health check is changed by the fix), shared only by the ledger path; F208-ATTENTION-INDEX-SURROGATE: F208 is which yield the index measures (rung-1 hit yield as a surrogate, CL-729, held on R-CL729-1); this row is a different index term or tick wiring that no CL-729 option changes.",
    ),
    Cluster(
        key="F322-TABLE-CUT-BY-VOLATILITY",
        mechanism="the targeting table's cut orders every unfocused patch by raw daily volatility and records the volatility as the row's index value, so the attention index decides only the top-k focus",
        rows=("1403", "1426"),
        founded_on=("1403",),
        files=("adaptive_apex/prospecting/emission.py", "scripts/run_prospecting.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F07-HUNT-ALLOCATOR-LEARNER: F07 is creation's hunt allocator learner (arm rates, tier budget, spawn priors); this row is the fabric's own output or record, which F07's code neither writes nor fixes; F245-AUTHORITY-LADDER-NEVER-STEPS: F245 is the health suite's authority ladder (SuiteRecord.step_at_boundary) never stepping; this row is fabric code, sharing a file by overlap only; F314-UNIVERSE-DEPARTURE-UNWIRED: F314 is the universe writer never deriving a node's listing status (departures); this row is a different fabric mechanism that only shares emission.py / run_prospecting.py.",
    ),
    Cluster(
        key="F324-COLD-START-CLASS-KEY",
        mechanism="the cold-start seed keys asset classes by a spelling ('fx') that no patch id carries, so a whole class silently gets no prior",
        rows=("1404",),
        founded_on=("1404",),
        files=("adaptive_apex/prospecting/cold_start.py", "adaptive_apex/prospecting/presence_seeding.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: F10 is the creation loop's cost input and toll; this row is a fabric mechanism that reads or writes no creation cost figure; F142-RULE-BREADTH: F142 is how many researched rules per family the admission files carry; this row is the fabric's own seeding or labelling, not rule admission; F15-PREMIUM-AND-BUCKET-ROUTE: F15 is the family x bucket handover grain (CLOSED); this row is the cold-start seed's class key ('fx' against 'forex'), which the documented presence rows inherit.",
    ),
    Cluster(
        key="F325-EXPIRED-APPROVAL-TO-CREATION",
        mechanism="the creation universe bridge hands down every approved verdict without its validity window, and a verdict outside the snapshot is never touched, so a lapsed PASS is never re-screened and keeps reaching creation",
        rows=("1405",),
        founded_on=("1405",),
        files=("adaptive_apex/prospecting/creation_universe_sync.py", "adaptive_apex/prospecting/screening_gate.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validators and split; this row never reaches the judge and shares loop_background.py by file only; F14-VENDOR-FETCH-AND-TIME: F14 is the vendor fetch path's memory and timestamps; this row is a screening verdict's validity being ignored, no fetch or vendor time involved; F156-DISCOVERED-BASIS-MISATTRIBUTED: F156 is which screening basis a discovered approval carries (fixed by CL-652); this row is that a lapsed approval is never re-screened and still reaches creation.",
    ),
    Cluster(
        key="F326-UNMETERED-COST-AS-ZERO",
        mechanism="the fabric records an unmetered cost as a measured zero and raises acquisition proposals with no cost, so spend folds read zero and no proposal is a costed decision",
        rows=("1406",),
        founded_on=("1406",),
        files=("adaptive_apex/prospecting/emission.py", "adaptive_apex/prospecting/budget_governor.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F103-CACHE-PAIR-JOINT-READ: F103 is a torn read of a cache CSV and its sidecar; this row has nothing to do with series cache reads and shares emission.py by file only; F20-HEALTH-ESTATE: F20 is the health checker's own questions and monitors; this row is fabric code (no health check is changed by the fix), shared only by the ledger path; F245-AUTHORITY-LADDER-NEVER-STEPS: F245 is the health suite's authority ladder (SuiteRecord.step_at_boundary) never stepping; this row is fabric code, sharing a file by overlap only.",
    ),
    Cluster(
        key="F327-ATTENTION-LADDER-UNWIRED",
        mechanism="the tick never moves a patch between attention levels: the level-move rule and the L1 scan are built but uncalled, and the allocator is given no level cost",
        rows=("1407", "1408", "1409", "1410", "1494"),
        founded_on=("1407",),
        files=("scripts/run_prospecting.py", "adaptive_apex/prospecting/focus_allocator.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F170-SHADOW-PROMOTION-NOT-APPLIED: F170 is whether the allocator applies a ledgered shadow promotion; this row is a different allocator or tick mechanism, not the application of a promotion; F183-SHADOW-COMPARATOR-DEPLETION: F183 is which quantity the shadow challenge compares (comparator d, CLOSED); this row is not the comparator, it is another fabric mechanism; F208-ATTENTION-INDEX-SURROGATE: F208 is which yield the index measures (rung-1 hit yield as a surrogate, CL-729, held on R-CL729-1); this row is a different index term or tick wiring that no CL-729 option changes.",
    ),
    Cluster(
        key="F330-SHADOW-SLICE-OFF-PREREG",
        mechanism="the shadow challenge's slice size and rotation seed differ from the pre-registered values, so the shadow covers one patch per tick and some passive patches are never challenged",
        rows=("1411", "1435"),
        founded_on=("1411",),
        files=("adaptive_apex/prospecting/focus_allocator.py", "scripts/run_prospecting.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F170-SHADOW-PROMOTION-NOT-APPLIED: F170 is whether the allocator applies a ledgered shadow promotion; this row is a different allocator or tick mechanism, not the application of a promotion; F183-SHADOW-COMPARATOR-DEPLETION: F183 is which quantity the shadow challenge compares (comparator d, CLOSED); this row is not the comparator, it is another fabric mechanism; F318-FABRIC-CLOCKS-UNRATIFIED: F318 is that the fabric's clocks and sizes carry no ratified figure (CL-1392); this row's values ARE stated in a ruled pre-registration and the code departs from them.",
    ),
    Cluster(
        key="F331-VINDICATION-INPUTS-UNWRITTEN",
        mechanism="the boundary's two vindication steps read inputs no code writes (the slice report's arms, closed-batch simplicity verdicts), so stamp and bucket weights never move",
        rows=("1412",),
        founded_on=("1412",),
        files=("adaptive_apex/prospecting/boundary_learning.py", "adaptive_apex/prospecting/exploration_slice.py", "adaptive_apex/research/creation_feedback.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F15-PREMIUM-AND-BUCKET-ROUTE: F15 is the fabric-to-creation family x bucket handover and the hold/premium route (CLOSED 2026-11-30); this row is a different fabric record, not the handover's grain; F16-PAPER-AND-FORWARD-EVIDENCE: F16 is the forward path's oversampled score and quiet-versus-stuck evidence; this row is the fabric boundary's vindication inputs, never the forward score; F17-CREATION-FEEDBACK-CIRCUIT: F17 is creation_score's deflation scope and the failed-strategy-to-spawn circuit; this row is the fabric's P-R39/P-R40 boundary steps reading inputs nobody writes; F283-ROUTER-MATURATION-UNREACHABLE: that cluster is the return router missing both maturation legs; this row is the vindication loops missing their own inputs (arms key, shadow outcomes), a different producer.",
    ),
    Cluster(
        key="F332-FAMILY-QUOTA-UNSPENT",
        mechanism="the family-coverage quota is spent only when a queued cell happens to match its (family, bucket), so pending rows in a one-member bucket are never spent and nothing escalates them",
        rows=("1413",),
        founded_on=("1413",),
        files=("scripts/loop_background.py", "adaptive_apex/research/hunt_allocation.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F02-GATES-THAT-CANNOT-FAIL: F02 is a creation door whose record never comes out the other way; this row is a coverage quota that is never spent, not a pass/fail door; F07-HUNT-ALLOCATOR-LEARNER: F07 is the hunt allocator's learner, arm rates and tier budget (CLOSED); this row is the P-R37 family-coverage quota rows, which are planned in hunt_allocation.quota_rows but spent by a separate (effect, bucket) match in the sweep; F08-HUNT-BY-SHAPE: F08 is creation's hunt by shape (screen, prior and budget per shape); this row is a fabric record or quota, not the shape screen.",
    ),
    Cluster(
        key="F333-PRESENCE-ATTEMPT-IDENTITY",
        mechanism="the presence recut stamps each record with the recut date and one cell id, so attempt dates and per-attempt trial identity are lost",
        rows=("1414",),
        founded_on=("1414",),
        files=("adaptive_apex/prospecting/presence_seeding.py",),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 is creation's hunt by shape; this row is the fabric's presence recut losing attempt dates and trial identity; F10-LOOP-COST-INPUT: F10 is the creation loop's cost input and toll; this row is a fabric mechanism that reads or writes no creation cost figure; F15-PREMIUM-AND-BUCKET-ROUTE: F15 is the family x bucket handover grain (CLOSED); this row is the presence record's attempt dates and trial ids, which no handover change restores.",
    ),
    Cluster(
        key="F335-HANDOFF-SPAWN-DATE",
        mechanism="the hand-off record takes its event time from the trial pool's date field, which for some trials is a bar time, so spawn time and pipeline latency are not the creation loop's",
        rows=("1415",),
        founded_on=("1415",),
        files=("adaptive_apex/prospecting/handoff.py", "adaptive_apex/prospecting/ledger_folds.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F09-LOOP-RECORD-UNTIMED: F09 is the creation loop's own untimed logs and judged-row profile; this row is a fabric record or the creation universe's source, not the loop's log; F20-HEALTH-ESTATE: F20 is the health checker's own questions and monitors; this row is fabric code (no health check is changed by the fix), shared only by the ledger path; F321-INDEX-EXTRACTABILITY-UNMEASURED: that cluster is the index extractability terms with no producer; this row is the hand-off LOOK rows stamping the trial pool bar date as the spawn date; F62-BOUNDARY-OWNER-CALLERS: F62 is callers of the holdout boundary owner splitting spans wrongly; this row reads the trial pool's date as a spawn date, no holdout boundary involved.",
    ),
    Cluster(
        key="F336-CREATION-OFF-TABLE-SOURCE",
        mechanism="the creation loop treats the targeting table as a reordering of its own universe while the design makes it the sole instrument source, so the fabric's scope does not bound creation",
        rows=("1416", "1431", "1432"),
        founded_on=("1416",),
        files=("scripts/loop_background.py",),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F03-DATA-GATE-GATES-NOTHING: F03 is the data gate admitting everything (tradeable as a class constant); this row is where the data gate's instruments come from, not what it admits; F07-HUNT-ALLOCATOR-LEARNER: F07 is the hunt allocator's learner and tier budget; this row is which instruments the creation universe draws from (the table or its own universe), a design-against-code question F07 does not touch; F09-LOOP-RECORD-UNTIMED: F09 is the creation loop's own untimed logs and judged-row profile; this row is a fabric record or the creation universe's source, not the loop's log.",
    ),
    Cluster(
        key="F337-DAILY-FIELD-READ",
        mechanism="the daily cache labels one field and holds another: get_daily fills an absent adjusted close with the raw close under an adjusted_close sidecar, and two writers still alternate raw and adjusted publications of one FX file; split out of F14 so it builds apart from F14's ruling-held and kept-kind rows",
        rows=("1268", "1290"),
        founded_on=("1268", "1290"),
        files=("adaptive_apex/data_vendors/market_data.py",),
        tier=2,
        note="split from F14-VENDOR-FETCH-AND-TIME on Hussain's word 2026-12-11 ('yes' to: move CL-1268 and CL-1290 out of F14 into their own cluster so A9 can land them); A9 holds the build in wt-A9, research/R-CL1268-CL1290-daily-field.md",
    ),
    Cluster(
        key="F323-TABLE-ROW-PROVENANCE",
        mechanism="a targeting-table row carries no identity of the code that wrote it, the data it read or the ledger decision behind it, so the ruled seven-field provenance cannot hold",
        rows=("1417",),
        founded_on=("1417",),
        files=("adaptive_apex/prospecting/targeting_table.py", "adaptive_apex/prospecting/emission.py"),
        tier=3,
        note="fabric contract step 3 (session A6, 2026-12-10); tier 3 by the stated definition, provisional DECLINED PROPOSALS at intake — F07-HUNT-ALLOCATOR-LEARNER: F07 is creation's hunt allocator learner (arm rates, tier budget, spawn priors); this row is the fabric's own output or record, which F07's code neither writes nor fixes; F103-CACHE-PAIR-JOINT-READ: F103 is a torn read of a cache CSV and its sidecar; this row has nothing to do with series cache reads and shares emission.py by file only; F314-UNIVERSE-DEPARTURE-UNWIRED: F314 is the universe writer never deriving a node's listing status (departures); this row is a different fabric mechanism that only shares emission.py / run_prospecting.py; F322-TABLE-CUT-BY-VOLATILITY: that cluster is which patches the table cut keeps (ranking by volatility); this row is the provenance fields every kept row lacks, whatever the ranking; F327-ATTENTION-LADDER-UNWIRED: that cluster is built fabric mechanisms the tick never calls; this row is table rows written without ruled provenance fields 5-7, a writer field gap not an unwired module.",
    ),
    Cluster(
        key="F339-VARIANT-CAP-COUNTS-UNTRIED",
        mechanism="the MinBTL variant cap counts a cell as a variant TRIED when it passes the data gate (creation_gate._gate_cell -> ctx.note_tried), before any trial runs, so cells park on variant_cap having never been tried; split out of F03 so it builds apart from F03's ruling-held rows",
        rows=("1349",),
        founded_on=("1349",),
        files=("adaptive_apex/research/creation_gate.py", "adaptive_apex/research/required_depth.py", "scripts/loop_background.py"),
        tier=2,
        note="split from F03-DATA-GATE-GATES-NOTHING on Hussain's word 2026-12-11 ('yes' to: Move CL-1349 out of F03 into its own cluster so A1 can build it?); A1 builds it",
    ),
    Cluster(
        key="F340-DOOR-P-TAIL-RECORD",
        mechanism="the weekly BHY batch reads door_p = 1-PSR, which over-rejects under a true null on fat-tailed daily series (27.7x nominal at 2e-5), and no batch block records that over-rejection or its FDR bound; split out of F18 so it builds apart from F18's unresearched rows",
        rows=("1346",),
        founded_on=("1346",),
        files=("adaptive_apex/research/batch_control.py",),
        tier=2,
        note="split from F18-STATISTICAL-POLICY on Hussain's word 2026-12-11 ('yes' to: Move CL-1346 out of F18 into its own cluster so A2 can build it?); A2 builds R-CL1346-1 E3 PROVISIONAL",
    ),
    Cluster(
        key="F338-COLD-START-SEED-UNRECORDED",
        mechanism="the cold-start seed is merged into patch evidence on every tick and no store records what was seeded or which classes went unseeded",
        rows=("1427",),
        founded_on=("1427",),
        files=("scripts/run_prospecting.py", "adaptive_apex/prospecting/cold_start.py"),
        tier=3,
        note="found closing F324 / CL-1404 (session A11, 2026-12-11); contract step 3 section 5.2 (e) DECLINED PROPOSALS at intake — F142-RULE-BREADTH: that cluster is rule breadth across families; this row is the cold-start seed application left unrecorded; F156-DISCOVERED-BASIS-MISATTRIBUTED: that cluster is a discovered instrument basis misattributed; this row is the unrecorded cold-start seed; F324-COLD-START-CLASS-KEY: that cluster is the seed class key spelling; this row is that no store records the seed being applied, a recording gap.",
    ),
    Cluster(
        key="F341-INDEX-CROWDING-ABSENT",
        mechanism="the attention index carries no crowding term: the shipped comovement measure was withdrawn as a sector artifact on 2026-09-02 and no measure that reads arbitrage crowding replaced it",
        rows=("1436",),
        founded_on=("1436",),
        files=("scripts/run_prospecting.py", "adaptive_apex/prospecting/crowding.py", "adaptive_apex/prospecting/attention_index.py"),
        tier=3,
        note="Hussain 2026-12-11: log it with four-step research into a crowding measure that works (fabric contract C-O13) DECLINED PROPOSALS at intake — F208-ATTENTION-INDEX-SURROGATE: that cluster is the attention index running on a surrogate formula; this row is one named term, crowding, withdrawn and never replaced; F321-INDEX-EXTRACTABILITY-UNMEASURED: that cluster is the extractability terms (long leg, life, diversification); crowding is a separate P-R13 term with its own measure; F327-ATTENTION-LADDER-UNWIRED: that cluster is built learners and levels never called; this row is a term whose measure was withdrawn as an artifact and needs research, not wiring.",
    ),
    Cluster(
        key="F342-TABLE-SAMPLE-UNDRAWN",
        mechanism="the ratified exploration slice (table sample at a measured fraction) has no consumer in the creation daemon",
        rows=("1444",),
        founded_on=("1444",),
        files=("adaptive_apex/prospecting/exploration_slice.py", "scripts/loop_background.py"),
        tier=3,
        note="leftover of F330 / CL-1435 (A14); a ruling, because the draw changes the daemon's spend DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: shares only loop_background.py; judge validation sets, not a sample draw; F330-SHADOW-SLICE-OFF-PREREG: F330 fixes the slice's derivation and the shadow seed; this row is the missing CONSUMER in the creation daemon, a draw of table instruments, which F330 leaves unbuilt as a ruling; F331-VINDICATION-INPUTS-UNWRITTEN: F331 measures the P-R40 arms from hand_off attribution at a boundary; this row is the daemon never drawing the sample that would feed the table arm.",
    ),
    Cluster(
        key="F269-KRAKEN-AOP-RUNG",
        mechanism="the fee ladder resolves a venue rung from 30-day volume alone, so a rung the venue grants through Assets on Platform (ruled act, addenda 379 and 1596) is off-ladder and refuses every Kraken price",
        rows=("1454", "1456"),
        founded_on=("1454",),
        files=("adaptive_apex/execution/fee_ladder.py", "adaptive_apex/execution/cost_registry.py"),
        tier=1,
        note="logged by A3 from A15's F212 / CL-778 draft (research/R-CL778-kraken-tier-route.md section 11), re-measured at 0d140b5d; attaches to register row X17 as its engineering precondition; ruled engineering by addendum 369 item 26; Hussain's USD deposit (addendum 1596) waits on this landing DECLINED PROPOSALS at intake — F10-LOOP-COST-INPUT: its mechanism is the loops' cost input; this is the ladder's rung resolution; F114-STATED-GAPS-SHAPE: its mechanism is the shape of stated gaps; this is a missing rung route; F128-UNPRICED-T2-REGISTRATIONS: its mechanism is unpriced T2 registrations; this is a registered venue whose ruled tier route cannot be priced; F212-KRAKEN-TIER-ROUTE: its mechanism is the operator's route choice and act (money) and the IBKR custody question (Sharia), both ruling-held; this is the registry's inability to price the ruled act, which is engineering and would be wrongly parked behind them.",
    ),
    Cluster(
        key="F343-VENDOR-KEPT-KINDS",
        mechanism="the rows of F14-VENDOR-FETCH-AND-TIME that are kinds Hussain kept (ledger 0766b79b): the capital framework's cross-venue pair correlation read on non-overlapping closes (CL-1383, capital and allocation), T2's FX decision price stamped at a close the price is not from (CL-979, the live path), the tester's bar refresher never asking for ISUS.LSE, the scoring series nearest a first live order (CL-1450), and the fabric's discovery catalogues never refreshed, so the instrument universe has gained no member since 2026-09-22 (CL-1156, the universe); split out so F14's other rows can build PROVISIONAL apart from them",
        rows=("979", "1383", "1450", "1156"),
        founded_on=("979", "1383", "1450"),
        files=("adaptive_apex/testing/capital_framework.py", "scripts/t2_live_run.py", "adaptive_apex/testing/bar_refresh.py", "scripts/fetch_catalogues.py"),
        tier=2,
        note="split from F14-VENDOR-FETCH-AND-TIME on Hussain's word 2026-12-14 at A10's terminal ('yes for the split question': Split CL-1383, CL-979 and CL-1450 out of F14?); each row is a kept kind and waits for his ruling after its four steps; CL-1156 JOINED 2026-12-21 by session A10 out of F14-VENDOR-FETCH-AND-TIME under the standing rule of addendum 1798 (Hussain, 2026-12-21, 'ys for both': a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time), on amos-assistant's word to A10 the same day; CL-1156 is a universe kind (ledger 0766b79b) and still waits for his ruling, its four steps coming to him READY; re-cluster only, no row, cell or ruling changes; founded_on untouched (CL-1156 is not a founder of F14 or of this cluster)",
    ),
    Cluster(
        key="F344-KRAKEN-AOP-DEPOSIT",
        mechanism="the ruled Kraken assets-on-platform rung (addenda 379 and 1596: USD 20,000 of plain fiat, taker 0.80% to 0.38%) waits on Hussain's acts, adopting a release that carries F269's fee ladder (cd5e0157) and then the USD deposit; until both, the registry charges 80 bps (register row X17, CP-KRAKEN-TIER)",
        rows=("778",),
        founded_on=("778",),
        files=("adaptive_apex/execution/cost_registry.py", "adaptive_apex/execution/fee_ladder.py"),
        tier=2,
        note="split on 2026-12-18 by session A3 out of F212-KRAKEN-TIER-ROUTE under the STANDING SPLIT RULE (Hussain, \"yes\", ledger note 2e335c1a, which names CL-778); amos-assistant's word to A3, 2026-12-18: CL-778 is RULED (addendum 1596, usd) and its precondition F269 is built (cd5e0157, addendum 1768); what remains is Hussain's own acts (adopt a release carrying cd5e0157, then the USD deposit), a money kind no provisional build may cover, so it held F212's claim while CL-1108 (R-CL1108-1, READY) and CL-1110 (no ruling) waited; re-cluster only, no row, cell or ruling changes; left unheld (pooled)",
    ),
    Cluster(
        key="F345-SETTLED-RESIDUAL-BACKLOG",
        mechanism="remaining work written into fault-log rows settled before the CL-1223 guard sits in cells no open-row reader counts, and nothing reads the historical settled cells for it",
        rows=("1459", "1514", "1515", "1516", "1526", "1529", "1531", "1532", "1533", "1537", "1538", "1539", "1540", "1542", "1543", "1545", "1546", "1547", "1562", "1575", "1576", "1578", "1580", "1581", "1582", "1583", "1584", "1585", "1588", "1589", "1590", "1591", "1592", "1593", "1594", "1595", "1596", "1597", "1598", "1605", "1606", "1607", "1609", "1610", "1611", "1612", "1613", "1614", "1616", "1618", "1619", "1620", "1621", "1634"),
        founded_on=("1459",),
        files=("adaptive_apex/governance/register_schema.py",),
        tier=3,
        note="Logged by A9 2026-12-18 from F257 / CL-1223 D3 (R-CL946 note sections 44 to 47). The forward guard is CL-1223's; this is the backlog. Route each named instance after a code check (carrier via the door, or a recorded done reading); the rest of the ~51 needs the 811 cells read whole, or a sampled sweep with a stated stop. Placeholder owner amos-assistant, pooled. DECLINED PROPOSALS at intake — F46-REGISTER-SHAPE-UNWATCHED: F46 owns whether the register's SHAPE is sound (a wholesale re-render, row width, schema words); this is work stated in well-shaped settled cells that no reader counts.",
    ),
    Cluster(
        key="F360-SETTLED-RESIDUAL-ASKS",
        mechanism="questions for Hussain that settled rows left behind (CL-1459 backlog, R-CL1459-1 O5 (iii)) are each carried by an OPEN ask row; the build that answers each waits on his ruling after its four steps, and nothing else in F345 does",
        rows=("1525", "1527", "1528", "1530", "1534", "1535", "1536", "1541", "1544", "1574", "1577", "1579", "1586", "1587", "1608", "1615", "1617", "1639", "1640", "1641", "1642", "1643", "1644", "1645", "1646", "1647", "1648", "1649", "1650", "1702", "1703"),
        founded_on=("1525", "1527", "1528", "1530", "1534", "1535", "1536", "1541", "1544"),
        files=(),
        tier=3,
        note="Split out of F345-SETTLED-RESIDUAL-BACKLOG by A13 on 2026-12-23, at Hussain's word that rulings must not block builds: these carrier rows made F345 block itself. Ask-only; four-step notes research/R-CL1524-*, R-CL1527-*, R-CL1528-* and others to follow; amos-assistant presents each READY note. *Dated 2026-12-24 (A13, at amos-assistant's word as F360's holder):* CL-1540 moved to F345-SETTLED-RESIDUAL-BACKLOG, R-CL1540 RULED (addendum 2047): its O4 measurement is a build, no longer an ask.",
    ),
    Cluster(
        key="F346-GHOST-SWEEP-FAILS-OPEN",
        mechanism="the Loop Manager's ghost sweep treats a process-tree read it could not make as proof a loop is unowned, kills it, and records the kill without checking it took",
        rows=("1462",),
        founded_on=("1462",),
        files=("scripts/daemon_manager.py", "adaptive_apex/runtime/process_identity.py"),
        tier=2,
        note="found routing the 2026-12-15..17 dark estate for amos-assistant (A6, 2026-12-18); CL-540's recorded fields locate the cause it left open DECLINED PROPOSALS at intake — F07-HUNT-ALLOCATOR-LEARNER: the creation loop's cell budget, shares daemon_manager.py only by file; F08-HUNT-BY-SHAPE: creation hunting by shape, shares daemon_manager.py only by file; F107-CODE-IDENTITY: its mechanism is records that cannot name the code that wrote them; this is a kill decided on a failed read, not an identity record; F129-TELEGRAM-ACTIVITY-FEED: CL-540's cluster is the alert feed's paging (persistence of the daemon page); this is the manager's kill decision and its record, a different mechanism in a different module.",
    ),
    Cluster(
        key="F347-CLOSE-T-BASE-READING",
        mechanism="the close's test check fails on a red standing at the fold's base as well as its head, where the gate check reads a base and does not, and the excuse route that could cover such reds is starved of exact-node rows",
        rows=("1463",),
        founded_on=("1463",),
        files=("adaptive_apex/governance/handoff_check.py",),
        tier=2,
        note="Logged by A9 2026-12-18 as CL-1223's D1 carrier (R-CL946 note section 43), so CL-1223 can settle with its residual declared. Ask-only: it re-opens R-F91-7 (RATIFIED) and CL-706; amos-assistant 2026-12-18: 'His word today covers solving PENDING rulings provisionally. It does not cover overriding a RATIFIED one'. A9 (after F257's close) writes the four steps (mirror of G's addendum 937) to READY and sends the ask. DECLINED PROPOSALS at intake — F140-CLOSE-COST: F140 is what one close costs and holds; this is what T's verdict excuses; F233-CLOSE-LOCALISATION-COST: F233 is what it costs to localise which commit made a red; this is whether a red standing at the base fails T at all, which no localisation cost answers; F257-CLOSE-QUEUE-BACKLOG: F257 is the queue's service rate and what blocks its yield by mechanism; this is one ruling ask whose remedy re-opens a RATIFIED rule, and an OPEN row there would hold F257's close on a decision that is Hussain's; F74-STANDING-REDS-UNOWNED: F74 owns giving each standing red an owner row (CL-1457 drafts them); this is whether T should read a base at all, which owning every red would not answer.",
    ),
    Cluster(
        key="F348-CROWDING-SWITCH-RULING",
        mechanism="crowding v2 measured per phase but held off the index pending R-CL1436-1",
        rows=("1465",),
        founded_on=("1465",),
        files=("adaptive_apex/prospecting/crowding.py",),
        tier=3,
        note="residual of F341 / CL-1436; flip APPLY_TO_INDEX on the ruling DECLINED PROPOSALS at intake — F156-DISCOVERED-BASIS-MISATTRIBUTED: shares only run_prospecting.py; its mechanism is basis attribution of discovered instruments, not crowding; F170-SHADOW-PROMOTION-NOT-APPLIED: shares only run_prospecting.py; its mechanism is shadow promotion in the allocator, not crowding; F341-INDEX-CROWDING-ABSENT: F341's mechanism (the missing boundary caller) is built and closes; this row is a ruled-off switch waiting on a ruling, a different act.",
    ),
    Cluster(
        key="F349-COMPLIANCE-GATE-KEPT-KINDS",
        mechanism="the two [COMPLIANCE] rows of F02-GATES-THAT-CANNOT-FAIL, kept kinds Hussain kept (ledger 0766b79b): the T2 live gate's require_authority accepting a malformed, expired or revoked sign-off (substring class match, signed_on tested non-blank only; CL-1169), and EligibilityRegistry.g1_ready reading G1's evidence complete on an expired screening record (CL-1170); split out so F02's other rows can build PROVISIONAL apart from them",
        rows=("1169", "1170"),
        founded_on=("1169", "1170"),
        files=("adaptive_apex/testing/t2_live_gate.py", "adaptive_apex/compliance/eligibility_registry.py"),
        tier=2,
        note="split on 2026-12-21 by session A14 out of F02-GATES-THAT-CANNOT-FAIL under the standing rule of ledger addendum 1798 (Hussain, \"ys for both\": a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time; it still waits for his ruling); amos-assistant's word to A14 the same day; both rows carry the [COMPLIANCE] tag, a structural keep under provisional_build.KEPT_TAGS; four steps in research/R-F349-1-rulings-1169-1170.md, nothing built in compliance/ or t2_live_gate.py until he rules; re-cluster only, no row, cell or ruling changes",
    ),
    Cluster(
        key="F350-IBKR-US-FEED-ENTITLEMENT",
        mechanism="the IBKR account carries no US realtime market-data entitlement, so no US quote can ever be COUNTED by the sampler and every quote-measured US figure stands on delayed data (CL-286, moved out of F85-US-REALTIME-ENTITLEMENT as a kept kind: live orders or money)",
        rows=("286",),
        founded_on=("286",),
        files=("scripts/ibkr_quote_spread.py", "adaptive_apex/execution/spread_estimate.py"),
        tier=3,
        note="split from F85-US-REALTIME-ENTITLEMENT on 2026-12-21 by session A2 under ledger addendum 1798 (Hussain, 2026-12-21, 'ys for both': a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time; it still waits for his ruling). Hussain's account act, not engineering's: enable the free Cboe One / IEX non-consolidated feed or the paid consolidated NBBO (F81 note section 7); IBKR ticket reply awaited. Parked with --waits-on on that act.",
    ),
    Cluster(
        key="F351-SIZER-FLOOR-UNIT",
        mechanism="the evidence sizer's ruled 30-observation floor and its standard error count HELD BARS, not trades, since forward_exposure.bar_returns (2b56a760, 2026-10-07) marked a held position every bar; whether the floor's unit is trades/fills or held bars, and whether one trade's bars are one cluster, is Hussain's ruling R-CL1199-1 (a sizing kind, testing/evidence_sizing)",
        rows=("1199",),
        founded_on=("1199",),
        files=("adaptive_apex/testing/evidence_sizing.py", "adaptive_apex/testing/forward_exposure.py"),
        tier=1,
        note="moved on 2026-12-21 by session A12 out of F16-PAPER-AND-FORWARD-EVIDENCE under the standing rule of addendum 1798 (Hussain, 2026-12-21, \"ys for both\": a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time), on amos-assistant's word to A12 the same day, which names CL-1199 out of F16; CL-1199 is a kept kind ([SIZER] tag, testing/evidence_sizing in Where) and still waits for his ruling R-CL1199-1 (four steps READY, research/R-CL1199-sizer-floor-unit-four-steps.md); re-cluster only, no row, cell or ruling changes; parked on R-CL1199-1",
    ),
    Cluster(
        key="F352-RELEASE-GATE-KEPT-KINDS",
        mechanism="the release gate's suite comparison accepts a base side that died after collecting a handful of tests as a comparable base, so new failures read empty and the adopting human is told \"NEW failures: none\" (CL-1186, moved out of F118-RELEASE-GATE-CLEARING as a kept kind: live orders or money, order path, ledger 0766b79b)",
        rows=("1186", "1658"),
        founded_on=("1186",),
        files=("tools/release.py", "adaptive_apex/governance/suite_compare.py"),
        tier=2,
        note="moved on 2026-12-21 by session A4 out of F118-RELEASE-GATE-CLEARING under the standing rule of addendum 1798 (Hussain, 2026-12-21, \"ys for both\": a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time). CL-1186 is a kept kind (live orders or money, order path) and held back F118's PROVISIONAL claim on R-CL1468-1 (research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md, READY). It is never built, cleared or self-resolved by the move: it still waits for his ruling after its four steps.",
    ),
    Cluster(
        key="F353-LEGACY-SIDECARS-NEVER-REFETCHED",
        mechanism="a cache sidecar is brought to the provenance schema only when its series is fetched again, so a sidecar whose series nothing fetches (delisted, renamed, or under an old file naming) stays pre-schema and UNDECLARED forever",
        rows=("1477",),
        founded_on=("1477",),
        files=("adaptive_apex/data_vendors/market_data.py", "scripts/measure_barclose.py"),
        tier=3,
        note="logged 2026-12-21 by A3 from F262 / CL-1400's L04 re-score; carrier for CR-BARCLOSE-OWNER after CL-1400 folds; placeholder owner amos-assistant, who hands it DECLINED PROPOSALS at intake — F281-PROVENANCE-VENUE-LABEL: its mechanism is a missing exchange-of-origin field; this is a sidecar never rewritten at all; F319-REPEATED-BAR-STAMPS: its mechanism is repeated bar stamps in published rows; this is pre-schema sidecars no fetch rewrites; F43-TRUSTED-PREFIX-UNENFORCED: its mechanism is the trusted-prefix exclusion reaching the loop, which is built; this is fourteen files the schema writers never reach.",
    ),
    Cluster(
        key="F354-BREADTH-BAR-AT-DENSITY",
        mechanism="the breadth screen leg's ruled admission bar (BH q 0.15 read weekly) was chosen on a look density lower than the pool's current one, and repeated weekly reads of accumulating looks compound its false admission; whether the bar holds at today's density is unruled",
        rows=("1478",),
        founded_on=("1478",),
        files=("adaptive_apex/research/breadth_admission.py",),
        tier=2,
        note="logged 2026-12-21 by session A4 at amos-assistant's word, from R-CL246-1's step 4 round 2 (research/R-CL246-1-week-anchor-four-steps.md section 6); inert until CL-76 / L09 lands calibrated p-values; changing the ruled bar is the 46.3 / R2 route with its own four steps DECLINED PROPOSALS at intake — F76-BREADTH-RULING-WORDS: F76's mechanism is reading the ruling's words into code (which bar and which cadence), which is built and closing; this row asks whether the ruled bar itself holds at a density its loss never measured, a ruling question that would hold F76 open.",
    ),
    Cluster(
        key="F355-VERIFICATION-GATE-REACH",
        mechanism="the vendor verification gate (CL-1201, RECORD mode) covers the production EODHD reads only: hand-run fetch scripts still pass the bypass and the aux feeds' sidecars carry no verification state, so part of the cache has no verification record",
        rows=("1481", "1482"),
        founded_on=("1481",),
        files=("adaptive_apex/data_vendors/verification_gate.py", "adaptive_apex/data_vendors/aux_feeds.py", "scripts/fetch_and_screen_named_instruments.py"),
        tier=3,
        note="logged by A10 at F14's close as the residual of CL-1201 (addendum 1770 LEFTOVERS); amos-assistant's word 2026-12-21: do not log into F14, which would only reopen it DECLINED PROPOSALS at intake — F14-VENDOR-FETCH-AND-TIME: F14's mechanism is the vendor fetch and its time stamps across the estate, and its verification-gate rows are built (CL-1201 O3 at e9145acd); this row is the gate's REACH beyond the production paths, a residual that would reopen a cluster whose close is owed (amos-assistant, 2026-12-21); F70-DATA-GAP-OPEN-ITEMS: F70's mechanism is open data gaps in the series themselves; this row is a fetch path that skips the verification record, which shares only the crypto universe script as a file.",
    ),
    Cluster(
        key="F356-LIVE-PATH-OWNER-CHOICES",
        mechanism="three owner choices on the live order path that engineering raises and does not pick: the IBKR live adapter's own quantity or notional cap level (CL-1120), whether the venue book's equity base is the ruled bankroll or the venue's reconciled balance (CL-1196), and whether a live decision may be delayed one bar on a print its own 1h record does not confirm (CL-1464)",
        rows=("1120", "1196", "1464"),
        founded_on=("1120",),
        files=("adaptive_apex/execution/live_ibkr_adapter.py", "adaptive_apex/testing/venue_book.py", "adaptive_apex/series/print_repair.py"),
        tier=2,
        note="split on 2026-12-21 by session A3 out of F268-LIVE-ORDER-PATH-RESIDUE under addendum 1798's standing rule (2) (Hussain, 2026-12-21, \"ys for both\"; amos-assistant's word to A3 the same day): three kept-kind live-order-or-money rows held F268's 40 no-ruling rows from any claim; re-cluster only, no row, cell or ruling changes; left for amos-assistant to park; each still waits for his ruling through the four steps.",
    ),
    Cluster(
        key="F357-S1-BOOK-INPUT-RECORDS",
        mechanism="the Stage-1 book's inputs carry no dated or freshness record the scorer can read at a window: the venue equity is one overwritten snapshot, and a comparator close is carried forward with no age limit",
        rows=("1502", "1503"),
        founded_on=("1502",),
        files=("scripts/t2_live_run.py", "adaptive_apex/health/s42_instruments.py"),
        tier=3,
        note="residuals of F53 hand #7 part 2 (CL-1173, CL-1337), logged by A1 2026-12-22 DECLINED PROPOSALS at intake — F01-JUDGE-VALIDATION-SET: F01 is the judge's validation set; this is the venue equity snapshot being overwritten with no history; F03-DATA-GATE-GATES-NOTHING: F03 is a data gate that refuses nothing; this is no dated record of equity for the S1-6 reader; F168-TRADING-FIRST: F168 allocates build capacity and reports a weekly headline; this is a missing dated store a Stage-1 reader needs.",
    ),
    Cluster(
        key="F358-SCREENING-KEPT-KINDS",
        mechanism="the four screening and Sharia-eligibility rows of F03-DATA-GATE-GATES-NOTHING, kept kinds Hussain kept (ledger 0766b79b): section 29's 120-day validity of a cached Sharia answer enforced nowhere (CL-1205), no ethical and sanctions status for any instrument (CL-1206), two live Sharia eligibility sources with no rule for which governs (CL-1255), and screening_stage.resolve reading a bare register key for every listing sharing its base (CL-1441); split out so F03's other rows (CL-1171, CL-1483, CL-1506) can build apart from them",
        rows=("1205", "1206", "1255", "1441"),
        founded_on=("1205", "1206", "1255", "1441"),
        files=("adaptive_apex/research/screening_stage.py", "adaptive_apex/compliance/eligibility_registry.py", "adaptive_apex/testing/forward_holds.py"),
        tier=2,
        note="moved on 2026-12-22 by session A8 out of F03-DATA-GATE-GATES-NOTHING under the standing rule of ledger addendum 1798 (Hussain, 2026-12-21, \"ys for both\": a kept-kind row may be moved out of its cluster into its own parked cluster without asking him each time; it still waits for his ruling); amos-assistant's word to A8 the same day; CL-1205, CL-1206 and CL-1255 carry the [COMPLIANCE] tag and need his ruling; CL-1441 carries the [COMPLIANCE] tag (a structural keep under provisional_build.KEPT_TAGS) and needs no ruling, its fix put to him as 'may it be built' (research/R-F03-11-bare-key-and-fx-session.md, plants tests/test_cl1441_bare_key.py at eb2c668d); re-cluster only, no row, cell or ruling changes",
    ),
    Cluster(
        key="F359-FABRIC-TAXONOMY-LINKAGE-SCOPE",
        mechanism="an a-priori instrument-level tail-linkage threshold applied to patch baskets, so the return taxonomy cuts nothing",
        rows=("1569",),
        founded_on=("1569",),
        files=("adaptive_apex/prospecting/taxonomy.py", "scripts/run_prospecting.py"),
        tier=3,
        note="logged by A14 on amos-assistant's routing (2026-12-23); ruling-held: the linkage is his number DECLINED PROPOSALS at intake — F156-DISCOVERED-BASIS-MISATTRIBUTED: F156's mechanism is a discovered instrument's basis attributed to the wrong source; this is a tail-linkage threshold applied outside its scope, sharing only the tick file; F170-SHADOW-PROMOTION-NOT-APPLIED: F170's mechanism is a shadow promotion the allocator did not apply; this is the taxonomy cut's threshold, sharing only the tick file; F327-ATTENTION-LADDER-UNWIRED: F327's mechanism is built-but-unwired code on the tick's path; this is a wired cut whose a-priori threshold lies outside its provenance's scope, and F327's close is queued with every row DONE.",
    ),
    Cluster(
        key="F275-NIGHTLY-STEP-BUDGET",
        mechanism="the health nightly's steps are timed (CL-1029) but held to no budget of their own; the whole-run bound is the only limit",
        rows=("1633",),
        founded_on=("1633",),
        files=("scripts/run_health_checker.py", "adaptive_apex/health/nightly_phases.py", "adaptive_apex/health/nightly_task.py"),
        tier=3,
        note="split from F120 / CL-1029 by A6 on 2026-12-03 at amos-assistant's route (1): F120 closes on the record half; 7 stamped nights now exist (17 on 2026-12-23), so its four steps can run DECLINED PROPOSALS at intake — F107-CODE-IDENTITY: F107 is which code a run used and where it came from; this is how long each nightly step may take, a time budget, not code identity; F118-RELEASE-GATE-CLEARING: F118 clears release gates and their own run budgets (GATE_BUDGETS_S); this is a budget per step of the health nightly, which no release gate runs; F120-NIGHTLY-OVER-ITS-LIMIT: F120 is the whole-run bound and the step record, both built; this is a per-step budget that cannot be derived until the record has run for a week.",
    ),
    Cluster(
        key="F361-CALIBRATION-T-OVERLAP",
        mechanism="the calibration bucket statistics test a mean of overlapping forward-return windows with an IID standard error, so every bucket t is overconfident",
        rows=("1694",),
        founded_on=("1694",),
        files=("adaptive_apex/research/calibration_dataset.py", "adaptive_apex/research/run_calibration.py"),
        tier=3,
        note="logged 2026-12-24 by A5 as CL-1236's residual (F291); latent (no decision path reads the t) DECLINED PROPOSALS at intake — F08-HUNT-BY-SHAPE: F08 hunts strategy shapes and owns screen_core's HAC t; this is the calibration statistics' SEM, sharing screen_core.py only as the seam it would call; F291-BUCKET-COST-IGNORED: F291 is a dropped cost argument; this is the standard error of the mean, a different mechanism that shares calibration_dataset.py by file only.",
    ),
    Cluster(
        key="F362-CREATION-CYCLE-E2E",
        mechanism="no test runs one creation-loop cycle through its real stages on a planted estate, so a store one stage writes and the next never reads is found only by the live loop",
        rows=("1697",),
        founded_on=("1697",),
        files=("scripts/loop_background.py",),
        tier=3,
        note="logged 2026-12-24 by A9 as CL-1323's residual (F308): the tester loop's twelve-cycle test (tests/test_f308_tester_cycle_e2e.py) is the pattern; moved out of F308-ENGINE-ORACLES the same day so F308 can close on its built rows, as F361 was for F291. DECLINED PROPOSALS at intake — F308-ENGINE-ORACLES: F308 built the engine oracles and the tester cycle; the creation loop is a separate build over a 6,600-line main, carried apart.",
    ),
)


# --------------------------------------------------------------------------
# Everything below is COMPUTED. Nothing here restates the register.
# --------------------------------------------------------------------------

#: CL-363: the register index held for ONE view, or None outside a view
_ONE_READ = contextvars.ContextVar("fold_clusters_one_read", default=None)


@contextlib.contextmanager
def one_read(index=None, *, notes=None, state=None):
    """Read the register at most ONCE for everything inside the block.

    **CL-363.** Every helper here called `build_index()` itself, so a view
    that walks the cluster map parsed the whole live register once per
    cluster (twice for an open-only surface: `row_modules` and then
    `open_in` -> `open_rows`). One door proposal made 101 parses, ~45 s on a
    sound register and past `tests/test_fault_intake.py`'s 120 s on a
    re-rendered one. Inside this block the first read is kept and every
    later one returns it, so a view's cost no longer grows with the map —
    and every cluster in one answer is read from ONE snapshot, where before
    a write landing mid-walk could mix two (read skew, Berenson et al. 1995,
    A5A; `research/R-CL363-door-index.md`).

    LAZY: nothing is read until something asks, so a view whose seams are
    stubbed reads nothing. SCOPED: the index lives for the block and no
    longer — `build_index` itself still caches nothing, as its docstring
    promises. A nested block reuses the outer one unless handed its own.

    **CL-1626 (F238).** The block holds the committed fold notes too, read
    once (`_view_notes`): `notes` (cluster key -> note text) and `state` (an
    assignments state, `assignments.load()`'s shape) plant them. A block
    handed a planted `index` and no `notes` reads NO live notes, so a planted
    world stays the world it planted.
    """
    if index is None and notes is None and _ONE_READ.get() is not None:
        yield
        return
    token = _ONE_READ.set([index, {"notes": notes, "state": state, "planted": index is not None}])
    try:
        yield
    finally:
        _ONE_READ.reset(token)


def _index(index=None):
    """The index to read: the one handed, else the view's, else one now."""
    if index is not None:
        return index
    held = _ONE_READ.get()
    from adaptive_apex.governance.id_registry import build_index
    if held is None:
        return build_index()
    if held[0] is None:
        held[0] = build_index()
    return held[0]


#: A struck span in a register cell: its words are retracted (S6), so they
#: say nothing about the row's status today.
_STRUCK_SPAN = re.compile(r"~~.*?~~", re.S)


def status_reads_open(issuance) -> bool:
    """Whether a register row's Status cell, struck text removed, reads OPEN.

    **CL-770.** `CL_DISPOSITION` was the only source of "folded": a row the
    register still calls OPEN counted as folded the moment it had a
    disposition, so twenty rows whose old summary row (CR-/HC-/GOV-) was
    REOPENED on 2026-10-09 (addendum 665) read folded, belonged to no
    cluster, and `--check` said OK. The Status cell is the register's own
    record of the row, so it is read here and wins when it says OPEN.

    Fail-closed: a row whose Status cannot be located (`RowShapeUnknown`, a
    bare pipe) reads OPEN — a row nobody can read is not proven finished.
    """
    try:
        cell = issuance.cell("Status")
    except Exception:
        return True
    live = _STRUCK_SPAN.sub("", cell or "").strip().lstrip("*_ ").upper()
    return live.startswith("OPEN")


#: CL-1626: why the last LIVE reading could not read the committed fold
#: notes, "" when it could. Said by `--status`; never read as "no notes".
_NOTES_UNREAD = [""]


def notes_unread() -> str:
    """CL-1626: why the last live reading of the fold notes failed, or ""."""
    return _NOTES_UNREAD[0]


def _read_live_notes() -> dict:
    """The fold notes COMMITTED at the working line (`fold_note.line_notes`,
    CL-1563's reader, moved there so this module need not import the close,
    CL-731). Unread: {} and the reason kept in `notes_unread()` - the rows
    then read as they did before this reader existed, and are said to."""
    from adaptive_apex.governance import fold_note as FN
    try:
        notes = FN.line_notes()
    except Exception as exc:          # noqa: BLE001 - named by notes_unread(), never read as "no note"
        _NOTES_UNREAD[0] = (f"the fold notes at the working line are UNREAD ({type(exc).__name__}: "
                            f"{str(exc)[:200]}): rows a note disposes read open")
        return {}
    _NOTES_UNREAD[0] = ""
    return notes


def _view_notes(index=None):
    """(notes, state) for one reading (CL-1626). An explicit `index` is a
    planted world: no live notes. Inside `one_read`, the block's planted
    notes, else none for a planted block, else the live notes read ONCE for
    the block. Outside a view: the live notes, read now."""
    if index is not None:
        return {}, None
    held = _ONE_READ.get()
    if held is None:
        return _read_live_notes(), None
    view = held[1] if len(held) > 1 else {"planted": held[0] is not None}
    if view.get("notes") is not None:
        return view["notes"], view.get("state")
    if view.get("planted"):
        return {}, None
    if "live" not in view:
        view["live"] = _read_live_notes()
    return view["live"], None


def _noted_ids(index=None, notes=None, state=None) -> frozenset:
    """The ids the committed fold notes dispose, each note judged as check R
    judges it (`fold_note.check`: a note any refusal names disposes nothing,
    `handoff_check.noted_rows`'s rule). `notes` None: `_view_notes`."""
    if notes is None:
        notes, vstate = _view_notes(index)
        state = state if state is not None else vstate
    if not notes:
        return frozenset()
    from adaptive_apex.governance import fold_note as FN
    if state is None:
        from adaptive_apex.governance import assignments as AS
        state = AS.load()
    out: set = set()
    for key, text in notes.items():
        try:
            note, why = FN.check(key, state=state, text=text)
        except Exception:             # noqa: BLE001 - a note that cannot be judged disposes nothing
            continue
        if note is not None and not why:
            out |= set(note.dispositions)
    return frozenset(out)


def noted_folded(index=None, notes=None, *, state=None) -> frozenset:
    """**CL-1626 (F238).** The active fault rows a committed fold note
    disposes whose Status cell no longer reads OPEN: check R's own reading
    (`handoff_check.noted_rows`, CL-676) over every cluster at once. These
    rows are BUILT and noted; the close runner writes their `CL_DISPOSITION`
    line only after the close passes, so until then they are not open work.
    A row whose Status reads OPEN is never in it (CL-770)."""
    idx = _index(index)
    ids = _noted_ids(index, notes, state)
    if not ids:
        return frozenset()
    return frozenset(i.local for i in idx.issuances
                     if i.prefix == "CL" and i.is_active and i.local in ids
                     and not status_reads_open(i))


def open_rows(index=None, *, notes=None, state=None) -> set:
    """The fault rows still OPEN: a Status cell reading OPEN, OR neither a
    disposition nor a committed fold note disposing it.

    ~~`i.local not in CL_DISPOSITION` alone~~ (CL-770): a disposition says a
    fold was RECORDED; the Status cell says whether the row is finished. A
    row is open when either says so, so a row reading OPEN can never count
    as folded, whatever `CL_DISPOSITION` carries.

    **CL-1626 (F238).** ~~a disposition alone records a fold~~: since CL-676
    a builder records the fold in the cluster's fold note and the close
    runner writes `CL_DISPOSITION` after the close passes, so a built,
    noted, close-queued row read open here while check R read it folded (98
    clusters' "to do" on 2026-12-23). A row a committed note disposes now
    reads folded too, by `noted_folded`'s rule. `notes`/`state` plant them;
    default: `_view_notes` (none for an explicit `index`).
    """
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    idx = _index(index)
    noted = _noted_ids(index, notes, state)
    return {i.local for i in idx.issuances
            if i.prefix == "CL" and i.is_active
            and (status_reads_open(i)
                 or (i.local not in CL_DISPOSITION and i.local not in noted))}


#: **CL-890 (F238).** What a fault row reads in ONE copy of the register.
COPY_OPEN, COPY_NOT_OPEN, COPY_ABSENT = "OPEN", "not open", "absent"


@dataclass(frozen=True)
class CopyDisagreement:
    """One fault row the register's two copies read differently (CL-890)."""
    row: str            # the bare id, "292"
    working: str        # COPY_OPEN, COPY_NOT_OPEN or COPY_ABSENT in the vault working copy
    committed: str      # the same, at the vault commit `RegisterCopies.commit`

    def line(self, commit: str = "") -> str:
        at = f"vault HEAD {commit[:7]}" if commit else "the committed register"
        return (f"CL-{self.row} reads {self.working} in the vault working copy and "
                f"{self.committed} at {at}")


@dataclass(frozen=True)
class RegisterCopies:
    """The register read in BOTH copies, and every row they disagree on.

    `unread` is non-empty when the committed copy could not be read; then
    `open_committed` is None, `disagreements` is empty and NOTHING is proven
    about agreement: a caller says so and never reads it as "they agree".
    """
    open_working: frozenset
    open_committed: object = None           # frozenset, or None when unread
    commit: str = ""
    disagreements: tuple = ()
    unread: str = ""

    @property
    def disputed(self) -> frozenset:
        return frozenset(d.row for d in self.disagreements)

    @property
    def open_either(self) -> frozenset:
        """Open in the working copy OR at the commit, by `open_rows`'s rule:
        what keeps a cluster unfinished for the dispatcher."""
        return frozenset(self.open_working) | frozenset(self.open_committed or ())

    def lines(self) -> list:
        return [d.line(self.commit) for d in self.disagreements]

    def by_cluster(self, clusters=None) -> dict:
        """cluster key -> the lines of the disputed rows it holds."""
        out: dict = {}
        for d in self.disagreements:
            for c in (CLUSTERS if clusters is None else clusters):
                if d.row in c.rows:
                    out.setdefault(c.key, []).append(d.line(self.commit))
        return out


def _copy_states(index) -> dict:
    """bare fault id -> COPY_OPEN / COPY_NOT_OPEN, for one copy's ACTIVE rows:
    what its Status CELL reads (`status_reads_open`). `CL_DISPOSITION` is the
    repo's and the same for both copies, so it is no part of a comparison: a
    row with no disposition is open in both by `open_rows`, and its two cells
    can still disagree, which is what the close's fold-note leg reads."""
    return {i.local: (COPY_OPEN if status_reads_open(i) else COPY_NOT_OPEN)
            for i in index.issuances if i.prefix == "CL" and i.is_active}


def _open_by_rule(states: dict, disposition=None, noted=frozenset()) -> frozenset:
    """`open_rows`'s own rule over one copy's cell readings: a cell reading
    OPEN, OR neither a disposition nor a committed fold note (`noted`, the
    ids `_noted_ids` returns; CL-1626). One rule, so the two cannot be two
    filters."""
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    disp = CL_DISPOSITION if disposition is None else disposition
    return frozenset(k for k, v in states.items()
                     if v == COPY_OPEN or (k not in disp and k not in noted))


def vault_head_index(vault=None, rev: str = "HEAD"):
    """(commit, Index) of the register AS COMMITTED at the vault's `rev`.

    Raises when the vault is no git repository, the rev does not resolve or a
    register is absent at it; never an empty read (the CL-335 rule)."""
    import subprocess
    from adaptive_apex.governance import git_env, id_registry
    root = vault or id_registry.DEFAULT_VAULT
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", f"{rev}^{{commit}}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=git_env.scrubbed())
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(f"vault {rev} does not resolve in {root}: {r.stderr.strip()[:160]}")
    commit = r.stdout.strip()
    return commit, id_registry.build_index_at(vault, commit)


def register_copies(index=None, committed=None, *, commit: str = "", vault=None,
                    disposition=None, notes=None, state=None) -> RegisterCopies:
    """Read the register's fault rows in BOTH copies and name every row whose
    reading differs (**CL-890, F238**).

    THE GAP. `open_rows` reads one copy: the vault WORKING COPY, where every
    session's door and cell edits land before their commit (F100 / CL-342,
    addendum 845). A cell left there by an old edit or a crash-recovery
    restore reads as the register to every reader. On 2026-11-19 CL-292 read
    OPEN there against FIXED at vault HEAD 2d8a7a8, a month after its fix: the
    dispatcher handed F29 to a free session as live work, the close's R and B
    read it unfolded, and no reader said the two copies disagreed. Two owners
    of one cell disagreeing IS the finding (R4 clause a).

    WHAT THIS ANSWERS. Per ACTIVE fault row, what its Status cell reads in
    each copy (`status_reads_open`): OPEN, not open, or absent. A row whose two
    readings differ is a `CopyDisagreement`. It does NOT say which copy is
    right, because the bytes cannot: a stale residue and an edit a session is
    about to commit are the same bytes. So each caller takes the reading that
    is safe FOR IT and prints the line:
      * the dispatcher hands no cluster holding a disputed row;
      * the close counts a disputed row open, whichever copy says what.
    Only the READING is compared, not the cell's bytes: on 2026-11-20 eighteen
    register lines differed between the copies (row order, other cells) with
    every Status reading equal, and a byte comparison would cry on each.

    `index` is the working copy's (default: this view's, `one_read`);
    `committed` is an Index to compare with (a test's, a simulation's), else
    the vault's HEAD is read through git. A committed copy that cannot be
    read is returned as `unread`, named, and nothing is compared: on a
    machine with no vault repository the readers keep today's reading and say
    it is unverified. Determinism: no clock; the inputs are the working
    copy's bytes and git objects.

    CL-1626: both copies read the committed fold notes by `open_rows`'s rule
    (`notes`/`state` plant them; default `_view_notes`), or the dispatcher's
    union with `open_committed` put every noted row back.
    """
    working = _copy_states(_index(index))
    noted = _noted_ids(index, notes, state)
    open_w = _open_by_rule(working, disposition, noted)
    if committed is None:
        try:
            commit, committed = vault_head_index(vault)
        except Exception as exc:          # noqa: BLE001 - returned and named, never read as agreement
            return RegisterCopies(open_w, None, "", (),
                                  f"the committed register ({type(exc).__name__}: {str(exc)[:200]})")
    head = _copy_states(committed)
    open_h = _open_by_rule(head, disposition, noted)
    out = []
    for row in sorted(set(working) | set(head),
                      key=lambda s: (not s.isdigit(), int(s) if s.isdigit() else 0, s)):
        w, h = working.get(row, COPY_ABSENT), head.get(row, COPY_ABSENT)
        if w != h:
            out.append(CopyDisagreement(row, w, h))
    return RegisterCopies(open_w, open_h, commit, tuple(out), "")


#: **CL-771 (F202).** Registers whose rows are finished work, never open work.
RETIRED_REGISTERS = ("retired-items.md",)

#: **CL-771 (F202): an OPEN CL row that CARRIES a non-CL register item's
#: work**, CL id -> the qualified ids it carries. `CL_DISPOSITION` links a row
#: FOLDED into a summary row; it cannot link an OPEN row that still has to do
#: the summary row's work (a disposition counts as a recorded fold in the
#: ratchet, `id_registry.unfolded_cl_ids`). Each entry is written in the same
#: act as the CL row it names, by the session that gave the item that row.
CARRIES: dict = {
    # F202 / CL-771 (session A1, 2026-11-17): each OPEN item read against
    # the code at 40740009 (research/R-CL771-unowned-open-items.md)
    "676": ("CR-GOV-READINGS",),          # L10 (a): the fold applier, F140
    "772": ("HC-LEFTOVER-GATE",),         # I60
    "773": ("HC-LEFTOVER-NIGHTLY",),      # I61
    "774": ("CR-SELECTION-SHADOW",        # L28 (a), (d)
            "CR-HOLDOUT-DISCIPLINE"),     # L32 (c) = L28 (d): left OPEN when CL-775 folded L32 (b) (A2, 2026-11-18, addendum 1318)
    "775": ("CR-HOLDOUT-DISCIPLINE",),    # L32 (b)
    "776": ("HC-BOUNDARY-EXEMPT",),       # I32
    "777": ("CR-RULE-PROGRAMME",),        # L98
    "778": ("CP-KRAKEN-TIER",),           # X17
    "779": ("CP-PRICEABLE-SPAN",),        # G39
    "780": ("CR-REGIME-LIFECYCLE",),      # L24 (b)-(d)
    "781": ("HC-LENS-RECORD",),           # I57
    "782": ("CR-REGIME-STATION-WIRE",),   # L21
    "783": ("HC-PERSIST-ASK",),           # I30 (3); (2) has its own row
    # logged by amos-assistant from A1's drafts (aa9e1f0f, vault 87a81f84)
    "784": ("HC-DQ-BTC-NOV2025",),            # D9
    "785": ("HC-DQ-DECISION-KEY",),           # D10
    "786": ("HC-PERSIST-ASK",),               # I30 (2)
    "787": ("HC-DQ-SLO-WIRE",),               # G36
    "788": ("CR-REGISTER-SHAPE",),            # L44 (c), (d)
    "789": ("GOV-Q6",),                       # X01
    "790": ("GOV-Q5",),                       # X08
    "791": ("GOV-G3",),                       # X09
    "792": ("GOV-G4",),                       # X10
    "793": ("GOV-G5",),                       # X11
    "794": ("GOV-Q2",),                       # X12
    "795": ("GOV-Q7",),                       # X14 (i)
    "796": ("GOV-Q7",),                       # X14 (iii)
    "797": ("M14-E23",),                      # Y03
    "798": ("M14-E24",),                      # Z02
    "799": ("M14-BREADTH-RESTATED",),         # Z3
    "800": ("CP-VENUE-IDENTITY",),            # H2
    "801": ("CP-PAPER-SIG",),                 # G10
    "802": ("CP-RELOOK",),                    # G23 (class K00:design)
    "803": ("CP-POSTONLY",),                  # Y07
    "804": ("CP-GATE-NORMALISE",),            # G35
    "805": ("CP-PREVIEW-PENCE",),             # G38
    "806": ("CP-UNIVERSE-TWO-SOURCES",),      # G40
    "807": ("CR-CACHE-PAIR-WRITE",),          # L06
    "808": ("CR-FORWARD-EXPOSURE",),          # L12 (b), (c)
    "809": ("CR-LIVE-ORDER-PATH",),           # L19 (b)-(e)
    "1085": ("CR-LIVE-ORDER-PATH",),          # L19 (c) residue: E3/H3 wiring into LiveBot (A11, 2026-12-04; CL-809 folded under 1629)
    "810": ("CR-LIVE-PATH-RESIDUE",),         # L23 (a), (c)-(g)
    "811": ("CR-CROSS-ASSET-PANEL",),         # L27 (c)
    "812": ("CR-CHECK-CAN-ANSWER",),          # L14 (a), (f)
    "813": ("CR-ISUS-PROXY-FIDELITY",),       # L41 (b), (c)
    "814": ("CR-DATA-GATE",),                 # station 1 (1), (2)
    "815": ("CR-DATA-GATE",),                 # station 1 (3)
    "816": ("CR-DATA-ACTS",),                 # L58 (i)-(iii) (class K00:design)
    "824": ("HC-GOV-INTERVAL",),          # I52: governance_interval receipt grades X24 as unratified (A5, 2026-11-17)
    "992": ("M14-E24",),                  # Z02: carried again after CL-798 FIXED, live fills never reach the execution record (A12, 2026-11-29, CL-961)
    "1017": ("M14-E24",),                 # Z02: carried after CL-992 FIXED, waits on live fills for E2-4's re-score; PROVISIONAL with Hussain (A12, 2026-12-01, CL-961)
    "1400": ("CR-PILOT-TRADE-UNIT",       # L01: the pilot re-score and the measure_pilot_trade_unit re-run, owed after CL-37/38 FIXED (A1, 2026-12-10, CL-961)
             "CR-BARCLOSE-OWNER"),        # L04: the bar-completeness re-score; its venue clause met by CL-62's ruling, ledger note fe8a297e
    "1477": ("CR-BARCLOSE-OWNER",),       # L04: the 14 pre-schema sidecars no fetch rewrites, its "0 UNDECLARED" clause; carried after CL-1400 FIXED (A3, 2026-12-21, CL-961)
}


def unowned_items(index=None, carries=None, live=None) -> list:
    """The OPEN register items NO cluster can own (CL-771).

    The cluster system hands CL rows only. A non-CL row (a CR-/HC-/GOV-
    summary row, a CP row, an M14 row) whose Status cell reads OPEN
    (`status_reads_open`, fail-closed) is owned only when some CL row that is
    itself OPEN and IN A CLUSTER carries it: a row disposed to it
    (`CL_DISPOSITION`) or declared in `CARRIES`. Anything else is listed in
    the register and nowhere else, which is what addendum 1288 counted (30)
    and F202 measured (45: fifteen reopened CR rows had their residue rows
    folded BACK INTO the open row, so every member read closed).

    Reads every live register; `RETIRED_REGISTERS` are the record of finished
    items and are not read. `carries` defaults to `CARRIES` (a test passes
    its own). Returns [{qid, register, line, members}], sorted by qid.

    CL-961 (F74): `live` is the set of OPEN CL rows to read the carriers
    against; it defaults to the register's own (`open_rows`). The close passes
    ITS reading, after a committed fold note's rows are subtracted (CL-676), so
    a fold that would leave an item with no open carrier is seen before the
    runner lands it. `members` is every carrier the record names, so a reader
    can say which fold left the item alone.
    """
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    idx = _index(index)
    carries = CARRIES if carries is None else carries
    live = open_rows(idx) if live is None else set(live)
    clustered = {r for c in CLUSTERS for r in c.rows}
    carried: dict = {}
    for cl, tgt in CL_DISPOSITION.items():
        carried.setdefault(tgt, set()).add(cl)
    for cl, tgts in carries.items():
        for t in ((tgts,) if isinstance(tgts, str) else tgts):
            carried.setdefault(t, set()).add(cl)
    out = []
    for i in idx.issuances:
        if i.prefix == "CL" or not i.is_active:
            continue
        if Path(str(i.register or "")).name in RETIRED_REGISTERS:
            continue
        if not status_reads_open(i):
            continue
        qid = f"{i.prefix}-{i.local}"
        members = carried.get(qid, set())
        if any(m in live and m in clustered for m in members):
            continue
        out.append({"qid": qid, "register": Path(str(i.register or "")).name,
                    "line": i.line,
                    "members": sorted(members, key=lambda s: (len(s), s))})
    return sorted(out, key=lambda u: u["qid"])


def coverage() -> dict:
    live = open_rows()
    mapped: dict = {}
    for c in CLUSTERS:
        for r in c.rows:
            mapped.setdefault(r, []).append(c.key)
    return {
        "n_open": len(live),
        "n_mapped": len(mapped),
        "unclustered": sorted(live - set(mapped), key=lambda s: int(s)),
        "in_two_clusters": {r: k for r, k in mapped.items() if len(k) > 1},
        "mapped_but_not_open": sorted(set(mapped) - live,
                                      key=lambda s: int(s)),
        "n_clusters": len(CLUSTERS),
    }


#: Modules named in a Where cell that are NOT a contention surface: a cluster
#: READS these rather than editing them, or they are data stores written by a
#: loop rather than by a session. Declared, because the alternative is a
#: conflict graph so dense it says nothing.
NOT_CONTENTION = (
    "MILESTONE_LEDGER.md", "open-items.md", "glossary.md",
    "strategy-run-order.md", "Strategy-Intake-Feasibility-Checklist.md",
)
#: **A WHOLE `Cluster(...)` OBJECT WAS PASTED INSIDE THIS TUPLE** by a failed
#: insertion on 2026-10-06 that reported success and landed in the wrong place;
#: the real F25 entry was then added to `CLUSTERS` by a second edit without
#: checking the first had not written anything. Removed 2026-10-07 on the `f2`
#: session's report.
#:
#: **Nothing broke, and that is the point worth recording.** A `Cluster` object
#: can never equal a filename string, so every membership test behaved
#: correctly, `--check` stayed green and the whole suite passed. It was a
#: SILENT corruption of a shared file — the same class this estate keeps
#: naming: a clean result that is wrong beats a conflict only in appearance,
#: because a conflict has a reader in the loop and this had none. It was found
#: by a PEER READING THE FILE, which is the mechanism the orchestration
#: simulation measured as the largest reducer of escaped defects.


def row_modules(c: "Cluster", open_only: bool = False, index=None) -> set:
    """The modules the cluster's OWN ROWS name, read from the live register.

    `open_only` reads only the rows still OPEN (CL-159): a folded row's
    modules are not going to be edited by the window that takes the cluster,
    so counting them as contention is counting finished work as work. The
    default stays False because `scripts/mc_orchestration.py` and
    `scripts/measure_loop_main_stages.py` measured on the whole map, and
    their recorded figures must not move under them.

    **THIS EXISTS BECAUSE THE HAND-MAINTAINED `files` LIST WAS BLIND TWICE.**
    First `scripts/plant_strategies.py` was missing from `F22` while that
    cluster's own note claimed "the conflict graph will say so" — it could
    not. Then an audit of the same shape found **16 of 24 clusters whose rows
    name `scripts/loop_background.py` while not one of them declared it**, so
    `--waves` reported 19 clusters as simultaneously safe when sixteen of them
    must edit the same 1,496-line function.

    Fixing the instances would have left the CLASS of bug in place: a map that
    asserts its own completeness. So contention is now DERIVED from the
    register's own `Where` cells and unioned with the declared claim. A new
    fault row drags its modules in automatically; nobody has to remember.
    """
    from adaptive_apex.governance.fault_intake import where_paths
    idx = _index(index)            # CL-363: handed, else the view's one read
    by_local = {i.local: i for i in idx.issuances if i.prefix == "CL"}
    mods = set()
    rows = ((open_in(c) if index is None else open_in(c, open_rows(index)))
            if open_only else c.rows)
    for r in rows:
        i = by_local.get(r)
        if i is None:
            continue
        try:
            where = i.cell("Where") or ""
        except Exception:          # a MISSHAPED row cannot be read at all
            continue
        # CL-705: the door's ONE path reader, not a copy of its pattern (the
        # copy truncated `x.jsonl` to `x.json`, counting a file that does
        # not exist as this cluster's contention)
        for m in where_paths(where):
            name = m.split("/")[-1]
            if name in NOT_CONTENTION or m in NOT_CONTENTION:
                continue
            mods.add(name)          # by BASENAME: the Where cells spell the
            #                        same module several ways
    return mods


def surfaces(c: "Cluster", open_only: bool = False, index=None) -> set:
    """A cluster's full contention surface: declared claim + what its rows name."""
    rm = (row_modules(c, open_only=open_only) if index is None
          else row_modules(c, open_only=open_only, index=index))
    return {f.split("/")[-1] for f in c.files} | rm


def conflicts(derived: bool = True) -> dict:
    """Pairs that may NOT run together, and why.

    `derived` unions the declared claim with the modules the rows name. That
    is the honest graph; `--declared-only` shows the old, blind one so the
    difference is visible rather than asserted.
    """
    # CL-159: a DONE cluster will never run again, so it can conflict with
    # nothing, and a folded row's modules are no part of what a window edits.
    with one_read():               # CL-363: one register read for the view
        finished = done_keys()
        todo = [c for c in CLUSTERS if c.key not in finished]
        surf = {c.key: (surfaces(c, open_only=True) if derived
                        else {f.split("/")[-1] for f in c.files})
                for c in todo}
    out = {}
    for a in todo:
        for b in todo:
            if a.key >= b.key:
                continue
            shared = sorted(surf[a.key] & surf[b.key])
            if shared or a.alone or b.alone:
                reason = shared or ["one of them is marked `alone`"]
                out[f"{a.key} | {b.key}"] = reason
    return out


#: **RULED by Hussain 2026-10-06: "yes so we do tier 1 and 2 first then tier
#: 3s".** Tier 3 is held back until no tier-1 or tier-2 cluster is left,
#: rather than being allowed into an early wave merely because it happens not
#: to conflict. `waves()` already sorted by tier, but sorting is not gating:
#: F11, F18 and F24 were all landing in wave 1 on a free file claim. This is
#: the gate.
TIER_GATE = {3: (1, 2)}


def done_keys() -> set:
    """Clusters whose every row is folded — DERIVED, never hand-maintained.

    This exists because `BUILD_ORDERS_ALL_24.md` was generated on a Monday and
    was stale by the afternoon: the F21 session folded all six of its rows
    while the document was being written, so block 1 was telling a window to
    do finished work. Deriving it means the document can be regenerated and is
    correct by construction rather than by someone remembering.
    """
    live = open_rows()
    return {c.key for c in CLUSTERS if c.rows
            and all(r not in live for r in c.rows)}


def hand_rows(c: "Cluster", live: set = None) -> tuple:
    """**CL-1683 (F238).** The rows a NEW hand of `c` carries: its open rows
    (`open_in`) AND the rows its committed fold note alone disposes, whose close
    is still to land (`noted_folded`, no `CL_DISPOSITION` line), in `c.rows`
    order.

    ~~the open rows alone~~: a hand is the unit `fold_note.check` judges a note
    against (`refusals`: *"CL-n is not a row of {cluster}'s current hand"*), so a
    re-hand that left a noted row out made the cluster's committed note refused
    WHOLE. Check R then read every noted row open, and no note could pass both
    readers (F22 hand #15, CL-1669, 2026-12-24). A close-only hand of a CLOSE OWED
    cluster had no open row at all and would carry none. The noted rows are not
    open WORK (`open_in` is unchanged): they are the rows the hand's close must
    settle."""
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    live = open_rows() if live is None else live
    try:
        pend = set(noted_folded()) - set(CL_DISPOSITION)
    except Exception:                     # noqa: BLE001 - unread notes: the open rows, as before
        pend = set()
    return tuple(r for r in c.rows if r in live or r in pend)


def close_owed() -> dict:
    """**CL-1683 (F238).** cluster key -> the rows of a `done_keys` cluster that
    rest on the committed fold note ALONE (`noted_folded`, no `CL_DISPOSITION`
    line): built and noted, the close that settles them still to pass.

    `done_keys` stays as CL-1626 made it, every row folded by check R's own
    reading, because that is right while the close is queued. What it could not
    say is that nothing may be queued: a close cancelled by the 2026-12-22
    stale sweep, or a hand released without one, left 38 clusters reading done
    and never closed (`research/data/R-SWEEPSETTLE/`). Whether a hand or a close
    is positioned to settle them is the board's and the queue's, read by
    `dispatcher.released_close_owed`; this is the register's half, in the same
    view (`one_read`) as `done_keys`."""
    from adaptive_apex.governance.id_registry import CL_DISPOSITION
    pend = set(noted_folded()) - set(CL_DISPOSITION)
    if not pend:
        return {}
    done = done_keys()
    return {c.key: tuple(r for r in c.rows if r in pend) for c in CLUSTERS
            if c.key in done and any(r in pend for r in c.rows)}


def open_in(c: "Cluster", live: set = None) -> tuple:
    """The cluster's rows that are still OPEN — the work a window is handed.

    **CL-159.** Every display printed `len(c.rows)`, which counts the rows a
    cluster has ALREADY folded: on 2026-10-08 `F21-GOVERNANCE-TOOLING` read
    "7 fault rows" with six folded and one open, and `F27-FAULT-INTAKE` read
    "2 rows" with one folded. `done_keys()` already derived the all-folded
    case; the partly-folded case was the one nothing derived. The MAP keeps
    every row it ever held — it is the record of which cluster folded what —
    and the work is computed from the live register beside it.
    """
    live = open_rows() if live is None else live
    return tuple(r for r in c.rows if r in live)


def folded_in(c: "Cluster", live: set = None) -> tuple:
    """The cluster's rows that already carry a disposition."""
    live = open_rows() if live is None else live
    return tuple(r for r in c.rows if r not in live)


def owner_label(key: str) -> str:
    """'  owner: <session>' while the F91 assignments ledger holds the cluster OPEN
    (CL-307: a ruled row must show who now builds it); '' otherwise. Read-only."""
    try:
        from adaptive_apex.governance import assignments as A
        s = A.open_owner(key)
    except Exception:                                   # pragma: no cover - no ledger yet
        return ""
    return f"  owner: {s}" if s else ""


def rows_label(c: "Cluster", live: set = None) -> str:
    """'N rows', or 'N of M rows open' when some are already folded."""
    live = open_rows() if live is None else live
    o, n = len(open_in(c, live)), len(c.rows)
    return f"{n} rows" if o == n else f"{o} of {n} rows open"


#: CL-505: what a cluster's `mechanism` text describes, against the rows a
#: window is handed. WRITTEN_FOR_FOLDED is the case the fault names: the text
#: was written for rows that are all folded, so NOTHING says it describes the
#: work - it may (a late sibling) or may not (a different defect joined).
MECHANISM_READINGS = ("DESCRIBES_OPEN", "WRITTEN_FOR_FOLDED", "UNRECORDED",
                      "NO_OPEN_ROWS")


def row_fault(local: str, index=None) -> "str | None":
    """The row's own `Fault` cell, read from the live register; None when the
    row is absent or MISSHAPED (a cell that cannot be read is never guessed)."""
    idx = _index(index)
    hits = [i for i in idx.issuances if i.prefix == "CL" and i.local == local]
    hits.sort(key=lambda i: not i.is_active)        # an active issuance first
    for i in hits:
        try:
            text = i.cell("Fault")
        except Exception:                           # MISSHAPED: say nothing
            continue
        if text:
            return " ".join(text.split())
    return None


def mechanism_reading(c: "Cluster", live: set = None, index=None) -> dict:
    """**CL-505.** The cluster's mechanism read against its OPEN rows.

    The mechanism is written ONCE, when the cluster is formed (`founded_on`),
    and the door then joins later rows without touching it — the design, by
    CL-166: a late sibling belongs in its mechanism's cluster. So a cluster
    can be handed to a window with a mechanism describing only rows that are
    already folded. Measured 2026-11-04: 12 of 39 clusters with open work were
    in that state, and 44 of 79 open rows had joined after their cluster's
    mechanism was written (`research/R-CL505-cluster-mechanism-reading.md`).

    WHAT IT DOES NOT DO: decide whether a row that joined later shares the
    mechanism. A hand reading of the 15 clusters holding such rows found
    about half were true siblings and half different defects, so "joined
    later" is not "different", and no rule from the map alone separates them.
    The reading states which rows the text was written for and hands each
    open row's OWN fault cell beside it; the person reads both. Nothing here
    edits the map or the register (HC-39d: the register is never edited by a
    tool, and the door proposes, a person decides).
    """
    live = (open_rows(index) if index is not None else open_rows()) \
        if live is None else live
    opened = open_in(c, live)
    founded = tuple(c.founded_on)
    if not opened:
        word = "NO_OPEN_ROWS"
    elif not founded:
        word = "UNRECORDED"
    elif any(r in live for r in founded):
        word = "DESCRIBES_OPEN"
    else:
        word = "WRITTEN_FOR_FOLDED"
    return {
        "key": c.key,
        "reading": word,
        "founded_on": founded,
        "founded_folded": tuple(r for r in founded if r not in live),
        "open": opened,
        "joined_later": tuple(r for r in opened if r not in founded)
        if founded else (),
        "faults": {r: row_fault(r, index) for r in opened},
    }


def mechanism_lines(c: "Cluster", live: set = None, index=None,
                    width: int = 0) -> list:
    """The human lines `--cluster` and `tools/gen_build_orders.py` print for
    a cluster's mechanism and its open work (CL-505). `width` > 0 trims the
    mechanism and each fault cell for a summary view; 0 prints them whole."""
    m = mechanism_reading(c, live, index)
    cut = (lambda s: s if not width or len(s) <= width
           else s[:width] + "\u2026")
    rows = lambda rs: ", ".join("CL-" + r for r in rs)
    word = m["reading"]
    if word == "WRITTEN_FOR_FOLDED":
        head = (f"mechanism - WRITTEN FOR {rows(m['founded_on'])}, ALL "
                "FOLDED: whether it describes the open rows below is "
                "UNKNOWN - read each row (CL-505)")
    elif word == "DESCRIBES_OPEN":
        still = [r for r in m["founded_on"] if r not in m["founded_folded"]]
        head = (f"mechanism - written for {rows(m['founded_on'])}"
                f" (still open: {rows(still)})")
    elif word == "UNRECORDED":
        head = "mechanism - the rows it was written for are NOT RECORDED"
    else:
        head = "mechanism"
    out = [f"{head}: {cut(c.mechanism)}"]
    if m["open"]:
        out.append("OPEN ROWS, EACH IN ITS OWN WORDS - the work:")
        for r in m["open"]:
            tag = ("joined later" if r in m["joined_later"] else
                   "founding" if m["founded_on"] else "")
            f = m["faults"][r]
            out.append(f"  CL-{r}{' [' + tag + ']' if tag else ''}: "
                       f"{cut(f) if f else '(the row cannot be read: MISSHAPED or absent)'}")
    return out


def waves(gate_tiers: bool = True) -> list:
    """Greedy packing into waves of mutually non-conflicting clusters.

    Tier first, then the cluster that frees the most others. `alone` clusters
    get a wave to themselves, placed LAST — see F19's note for why that is a
    choice and not a derivation.
    """
    # CL-159: a DONE cluster will never run, so it frees nothing and blocks
    # nothing — it used to sit in `blocked_by` and steer the order — and a
    # folded row's modules are no part of what a window edits.
    with one_read():               # CL-363: one register read for the view
        finished = done_keys()
        todo = [c for c in CLUSTERS if c.key not in finished]
        surf = {c.key: surfaces(c, open_only=True) for c in todo}
    blocked_by = {c.key: set() for c in todo}
    for a in todo:
        for b in todo:
            if a.key != b.key and (surf[a.key] & surf[b.key]):
                blocked_by[a.key].add(b.key)

    def pack(group: list) -> list:
        group = sorted(group,
                       key=lambda c: (c.tier, -len(blocked_by[c.key]), c.key))
        packed = []
        while group:
            wave, taken = [], set()
            for c in list(group):
                if taken & surf[c.key]:
                    continue
                wave.append(c)
                taken |= surf[c.key]
                group.remove(c)
            packed.append(wave)
        return packed

    # THE TIER GATE. `TIER_GATE` was declared on 2026-10-06 with "This is the
    # gate" and read by NOTHING (commit a643029 introduced both the constant
    # and the unused `gate_tiers` parameter), so on 2026-10-08 wave 1 held
    # three tier-3 clusters beside open tier-1 and tier-2 work while
    # `tools/gen_build_orders.py`'s `order()` honoured the ruling — two owners
    # of one ruling disagreeing. A gated tier is packed only into waves AFTER
    # every wave holding a tier it waits on, `alone` clusters included.
    gated = {t for t, waits in TIER_GATE.items()} if gate_tiers else set()
    out = []
    for phase in ([t for t in (1, 2, 3) if t not in gated], sorted(gated)):
        if not phase:
            continue
        out += pack([c for c in todo if not c.alone and c.tier in phase])
        out += [[c] for c in todo if c.alone and c.tier in phase]
    return out


# --------------------------------------------------------------------------
# TWO LAYERS — research for every cluster, builds for the READY ones
# (break test 2026-10-09, `scripts/mc_wave_claims.py`, research note
# `research/R-WAVE-CLAIMS.md`; approved by Hussain: "yes").
#
# `waves()` above is KEPT AS IT IS and is the `--waves --legacy` view:
# `scripts/mc_orchestration.py`, `scripts/mc_cluster_status.py` and
# `scripts/mc_wave_claims.py` measured on it and their recorded figures must
# not move. What follows is the view the measurement favoured: ready-first
# plus the phase split (-42% makespan against the barrier waves), with
# function-level claims on the hub (a further ~7%).
# --------------------------------------------------------------------------

#: The one file most clusters must edit. Contention on it is read at FUNCTION
#: granularity; every other file stays at file level.
HUB = "loop_background.py"

#: A FORECAST, NOT THE TRUTH. The hub functions (and `module::NAME` constants)
#: each cluster's OPEN rows name, read BY HAND against the `loop_background.py`
#: AST on 2026-10-09 (the break test's reading, `scripts/mc_wave_claims.py`
#: `HUB_FUNCTIONS`). A mechanical derivation from the Where cells was tried
#: and REFUTED: it produced spurious and missing functions, and ten Where
#: cells cite pre-refactor line numbers. Under-declaration measured ~0.5 on
#: n = 4 commits. So this map only PACKS the build waves; **the claim taken at
#: build start (`tools/fold_claim.py claim`) is the truth**, and the commit-time
#: check (`tools/safe_commit.py`) enforces it. A hub cluster with no entry here
#: claims the WHOLE hub file. Kept apart from `CLUSTERS` on purpose: the fault
#: door (`tools/log_fault.py`) writes `Cluster(...)` entries, and a separate
#: map cannot collide with it.
HUB_CLAIMS = {
    "F03-DATA-GATE-GATES-NOTHING": ("prepare_instrument", "needs_reask",
                                    "module::MIN_HISTORY"),
    "F04-SHAPE-MAP-COVERAGE": ("hunt_plan", "run_cell_pipeline",
                               "module::EFFECTS", "module::KU_HYPS"),
    "F05-SPAWN-ROUTE-AND-EDGE-MAP": ("run_cell_pipeline", "module::EFFECTS"),
    "F06-TRIAL-REGISTRY-BLANK-SLOTS": ("judge_survivor", "_class_dial_measure"),
    "F07-HUNT-ALLOCATOR-LEARNER": ("prepare_instrument",),
    "F09-LOOP-RECORD-UNTIMED": ("judge_survivor", "log"),
    "F10-LOOP-COST-INPUT": ("cost_blocks_for", "prepare_instrument",
                            "run_cell_pipeline", "module::CLASS_COST"),
    "F12-ENSEMBLE-STATION": ("judge_survivor", "run_cell_pipeline"),
    "F13-BREADTH-AND-THEME": ("judge_survivor", "run_cell_pipeline"),
    "F14-VENDOR-FETCH-AND-TIME": ("prepare_instrument",),
    "F15-PREMIUM-AND-BUCKET-ROUTE": ("hunt_plan", "main", "judge_survivor",
                                     "module::EFFECTS"),
    "F17-CREATION-FEEDBACK-CIRCUIT": ("judge_survivor",),
    "F22-HARNESS-HYGIENE": ("class_dial", "cost_blocks_for",
                            "module::LIVE_LAG"),
    "F29-RESTATED-CACHES": ("prepare_instrument", "run_cell_pipeline", "main"),
    "F38-REJUDGE-DIAL-RACE": ("_class_dial_measure", "class_dial"),
    "F60-REGIME-WINDOW-UNBOUNDED": ("_forward_regime",),
}

#: Stations a ruling-blocked cluster may work: re-verify, cluster, rank.
#: Station 4's refusal ("no cluster is researched around an un-ruled premise")
#: STAYS — lifting it measured +0.5h to +3.6h WORSE at every sweep point.
BLOCKED_STATIONS = "1-3 (re-verify, cluster, rank)"
READY_STATIONS = "1-6 (to the break test), then BUILD when its wave comes"


def claim_units(c: "Cluster") -> set:
    """What a cluster's BUILD claims: files, and `HUB::fn` on the hub.

    The OPEN rows' surface (`surfaces(c, open_only=True)`), with the hub
    replaced by its declared functions from `HUB_CLAIMS`. With no declared
    functions the hub is claimed WHOLE — conservative, never optimistic.
    """
    s = surfaces(c, open_only=True)
    if HUB not in s:
        return s
    fns = HUB_CLAIMS.get(c.key)
    if not fns:
        return s
    return (s - {HUB}) | {f"{HUB}::{f}" for f in fns}


def units_overlap(a: set, b: set) -> bool:
    """Two claims collide on a shared unit, or when either holds the WHOLE hub
    and the other holds any part of it."""
    if a & b:
        return True
    ha = HUB in a or any(x.startswith(HUB + "::") for x in a)
    hb = HUB in b or any(x.startswith(HUB + "::") for x in b)
    return ha and hb and (HUB in a or HUB in b)


def sitting_root():
    """The root the rulings sitting is read at: the LIVE root, as the sitting itself reads it
    (`scripts/loop_alerts.py`, `_live_root_default`). F91 / CL-750: every reader here once read
    `REPO`, the tree this code runs from, whose ledger is a frozen copy in a worktree (its HEAD) or a
    release (its build commit). A ruling whose ledger note postdates that copy read as still owed: a
    worktree's claim was refused "ruling-blocked" by a row the sitting read RULED, and the release's
    dispatcher read four ruled rows as blocked (research/R-CL750-sitting-root.md). Raises when the
    live root is unreadable; the callers already treat an unreadable sitting as such."""
    from adaptive_apex.governance import live_root as _LR
    return _LR.live_root(REPO)


def ruling_queue_ids() -> set:
    """The ids the rulings sitting holds, read exactly as `--blockers` reads
    them, at `sitting_root()` (CL-750). Raises if the sitting is unreadable — the caller says so."""
    from adaptive_apex.alerts import rulings as RL
    from adaptive_apex.governance.vault_path import vault_root
    vault = str(vault_root())
    return {str(getattr(i, "item_id", None) or getattr(i, "id", "?"))
            for i in RL.queue(str(sitting_root()), vault)}


def ruling_blocked(qids: set, live: set = None) -> dict:
    """cluster key -> its OPEN rows the sitting holds. A cluster in here is
    NOT READY: it holds no build claim and is researched to station 3 only."""
    with one_read():               # CL-363: one register read for the view
        live = open_rows() if live is None else live
        finished = done_keys()
    out = {}
    for c in CLUSTERS:
        if c.key in finished:
            continue
        hits = [f"CL-{r}" for r in open_in(c, live) if f"CL-{r}" in qids]
        if hits:
            out[c.key] = hits
    return out


def build_waves(blocked: set, gate_tiers: bool = True) -> list:
    """The BUILD layer: READY clusters only, greedy-packed on `claim_units`.

    Same order, tier gate and `alone` placement as `waves()`; what differs is
    (1) a ruling-blocked cluster is not packed at all — it holds no claim, and
    re-packs in the moment its ruling lands — and (2) the hub collides at
    FUNCTION level. Re-computed on every run, so a fold or a ruling re-packs it.
    The tier gate gates BUILDS only (provisional reading of Hussain's
    2026-10-06 ruling; gating research too costs ~2h, on F38 alone).
    """
    with one_read():               # CL-363: one register read for the view
        finished = done_keys()
        todo = [c for c in CLUSTERS
                if c.key not in finished and c.key not in blocked]
        unit = {c.key: claim_units(c) for c in todo}
    frees = {c.key: sum(1 for b in todo if b.key != c.key
                        and units_overlap(unit[c.key], unit[b.key]))
             for c in todo}

    def pack(group: list) -> list:
        group = sorted(group, key=lambda c: (c.tier, -frees[c.key], c.key))
        packed = []
        while group:
            wave, taken = [], []
            for c in list(group):
                if any(units_overlap(unit[c.key], t) for t in taken):
                    continue
                wave.append(c)
                taken.append(unit[c.key])
                group.remove(c)
            packed.append(wave)
        return packed

    gated = set(TIER_GATE) if gate_tiers else set()
    out = []
    for phase in ([t for t in (1, 2, 3) if t not in gated], sorted(gated)):
        if not phase:
            continue
        out += pack([c for c in todo if not c.alone and c.tier in phase])
        out += [[c] for c in todo if c.alone and c.tier in phase]
    return out


def next_view(live: set = None):
    """(build waves, ruling-blocked {cluster: rows}, the sitting's read error
    or None) — the ONE computation of "what is safe to start together".

    F27 / CL-645: `--status` packed its "NEXT, by wave" with the legacy
    `waves()`, which packs ruling-blocked clusters in, while `--waves` read the
    two-layer `build_waves()` Hussain approved on 2026-10-09; on 2026-11-11 the
    two views named different wave-1 sets at one HEAD. Both now read this.
    `waves()` itself is untouched: the three gates measured on it call it
    directly and it stays the `--waves --legacy` view. An unreadable sitting
    is returned, never swallowed: every caller must say readiness is
    UNVERIFIED rather than call a cluster safe."""
    try:
        qids, err = ruling_queue_ids(), None
    except Exception as exc:                           # said by the caller, never swallowed
        qids, err = set(), exc
    blocked = ruling_blocked(qids, live)
    # CL-707: a cluster his ruling holds to a named occasion is not READY either; it is left out of the
    # build waves exactly as the dispatcher and the claim route hold it (CL-703), so no view names it next
    try:
        deferred = deferred_held(live)
    except Exception as exc:                           # said by the caller, never swallowed
        deferred, err = {}, err or exc
    return build_waves(set(blocked) | set(deferred)), blocked, err


def deferred_held(live: set = None) -> dict:
    """CL-707: cluster key -> its open rows, for every live cluster whose EVERY open row his ruling holds to
    a named later occasion (`rulings.deferred_ids`). The dispatcher's own rule (`dispatcher.deferred_clusters`),
    read here so the board and the dispatcher cannot hold different sets. Neither researched nor built."""
    from adaptive_apex.alerts import rulings as RL
    from adaptive_apex.governance.dispatcher import deferred_clusters
    with one_read():
        live = open_rows() if live is None else live
        finished = done_keys()
    return deferred_clusters([c for c in CLUSTERS if c.key not in finished], live, RL.deferred_ids(), open_in)


def research_layer(blocked: dict) -> list:
    """The RESEARCH layer: every live cluster, claim-free, with the stations
    it may work now. Research claims no EXISTING code file: its writes are new
    files (a measurement script, an mc_ gate, plant tests in a NEW test file)
    and register rows, row by row, under the shared write set."""
    finished = done_keys()
    out = []
    for c in sorted((c for c in CLUSTERS if c.key not in finished),
                    key=lambda c: (c.key in blocked, c.tier, c.key)):
        out.append((c, BLOCKED_STATIONS if c.key in blocked
                    else READY_STATIONS, blocked.get(c.key, [])))
    return out


#: THE GAME PLAN every build order carries (Hussain, 2026-10-15, ledger
#: addendum 733 and the dated addition after it: "make it a part of build
#: orders. so each session knows exactly what to do. so when we generate a
#: build order its mentioned there what the game plan is and what the
#: structure is"). It is printed with every build order this tool generates
#: (`--protocol`, `--cluster`, `--waves`), so it cannot be missed by a session
#: handed one. `FIX_DRILL.md` (its 2026-10-15 HAND-OFF) is the full drill.
GAME_PLAN = """\
THE GAME PLAN — every cluster handed to a session (FIX_DRILL.md; addendum 733)

  1. FINISH THE CLUSTER COMPLETELY. Every OPEN row of the cluster you were
     handed is yours: research -> break test -> build -> fold, by the drill.
     A fault you DISCOVER is logged to its OWN cluster (tools/log_fault.py),
     never left holding this one open.
  2. NEVER DECIDE FOR HUSSAIN, AND ROUTE EVERY RULING THROUGH AMOS-ASSISTANT.
     Every PROVISIONAL RULING goes to Hussain's assistant session,
     amos-assistant, by SendMessage. It never goes only into the ledger, and
     never to Hussain directly. A self-resolved provisional is break-tested
     first, then stands as built (IN FORCE, AWAITING PRESENTATION) until
     amos-assistant relays his answer. A decision of any other sort that needs
     him (a "Needs a ruling" YES, a raised question, a blank bracket, a HALT
     class) is routed the same way, with its options, a recommendation and its
     break test. An untested recommendation is marked untested.
  3. HAND OFF in the same turn as the commit: ONE SendMessage to Hussain's
     assistant session (amos-assistant; if ListAgents shows none, the session
     that announced itself as the assistant), in five sections, each "none"
     when empty:
       LANDED                        commits (repo + vault), addendum, claim released
       FOR HUSSAIN — RULINGS         each: id, plain terms, options,
                                     recommendation, break test, evidence path
       FOR HUSSAIN — PROVISIONALS    the same form
       STILL OPEN IN THIS CLUSTER    every unfolded row with its tag, and
                                     every new fault row logged
       SUITE                         before and after: collected / passed /
                                     failed / skipped; any new failure named
  4. DONE means ALL of: every row you were handed is folded; `--status` shows
     the cluster DONE (or names only rows your report lists as
     ruling-blocked or newly logged); the cluster's own tests pass at HEAD;
     the report is sent. Not before.
"""


PROTOCOL = GAME_PLAN + "\n" + """\
THE SHARED WRITE SET — the four places every fold touches, and the rules that
make concurrent folds survivable. Each rule was paid for on 2026-10-06, when
three sessions in this tree produced a false attribution, a baseline that was
not one, and six failures nobody could assign at first.

1. MILESTONE_LEDGER.md — ONE addendum per session.
   * Take the number INSIDE the lock: `tools/fold_pending/append_addendum.py`
     re-checks it. The max moved ~70 in a day while one session worked
     elsewhere, so a number read at the start of a session is already stale.
   * Heading must be `## Addendum N ` (two hashes). Every addendum from 402
     carries a `RULINGS:` and a `FILES:` line; `FILES,` with a comma does not
     match.
   * APPEND IT BEFORE THE FINAL SUITE — tests read the newest addendum.
   * Correct in place by STRIKING and leaving struck, never by rewriting.
     `note_under_addendum.py` inserts inside a closed block.

2. vault 05-build/open-items.md — ROW BY ROW, never a blanket replace.
   * Write an apply script that PROVES every pre-existing line byte-identical
     and REFUSES rather than writes on any mismatch. This caught two of the
     L09 session's own mistakes.
   * A BUILT row's `Item` cell must be <= 120 chars (ITEM_MAX_CHARS, REG-37c),
     and that check is deliberately not a ratchet.
   * The `Order` column is GENERATED: `tools/register_order.py --write`, LAST,
     after other sessions' rows have landed.
   * A row in `id_registry.MISSHAPED_ROWS` cannot be written safely at all —
     leave it alone and let `CL_DISPOSITION` be the record of its fold.

3. adaptive_apex/governance/id_registry.py — CL_DISPOSITION only.
   * Keys are BARE strings ("22", not "CL-22"). Asserting the qualified form
     returns False and reads as a phantom miss.

4. tests/test_one_register.py — the two ratchets.
   * They are COUNTS, so they are the single most collision-prone literal in
     the estate. Measure them (`build_index()`), never reason them, and say
     the measurement in the comment.
   * They fail IN-SUITE and pass STANDALONE when another session writes the
     register mid-run. Compare the register's mtime to the suite window before
     attributing the failure to anyone.

5. A newly LOGGED fault needs a class in `adaptive_apex/health/benchmark.py`
   `FAULT_CLASS`, or `tests/test_health_benchmark.py` fails. The four K00
   reasons all mean "no instance to plant" — do not use K00 for a plantable
   defect.
   * SINCE 2026-10-07 (F27, CL-117): LOG A FAULT ONLY THROUGH THE DOOR,
     `py -3.14 tools/log_fault.py --draft <draft.json> [--write]`. It checks
     the row against every reader of the log, proposes clusters without
     picking one, issues the id INSIDE a lock (never a block, never a number
     read at the start of a session — CL-124..127 are withdrawn because of
     that), and writes the row, the class and the cluster in one act.

AND THE RULE THAT COVERS ALL FIVE: before you write a NEW artefact of any kind
-- an mc_ gate, a research note, a fault row, a register row -- OPEN THE CHECK
THAT READS IT. Four estate-wide checks caught the L09 session this way, each
costing a 25-minute suite to discover.

CROSS-SESSION HYGIENE
  * SINCE 2026-10-09 (ruling 3 under ledger addendum 665): CLAIM at build
    start with `tools/fold_claim.py claim` and COMMIT ONLY through
    `tools/safe_commit.py --session ID -F MSG <explicit paths>` -- a moved
    HEAD refuses rather than reverts; a file a peer also has uncommitted
    lines in goes as `--blob PATH=FILE --base SHA`; the ledger goes with
    `--mine N` and the stager's proof runs on the exact bytes. A plain
    `git commit` is SEEN by the nightly (HC.governance.commit_route), not
    blocked: the route stamps `Commit-Route: safe_commit` and a commit
    without it is named. The staging rules below still hold for what you
    pass it.
  * Never `git stash`. Never blanket-replace a shared file.
  * Stage EXPLICIT paths. Other sessions hold untracked files in the same
    directories, so `git add adaptive_apex/research/` sweeps their work into
    your commit. Check `git ls-files --others` first.
  * **STAGING A PATH IS NOT AUDITING WHAT IS IN IT**, and this one was paid
    for twice over on 2026-10-06. An explicit path protects you from sweeping
    a peer's whole FILE; it does NOTHING about a peer's LINE inside a file you
    both edited -- and `CL_DISPOSITION` and the two ratchet literals are
    exactly that kind of shared content. The L09 session took a peer's advice
    to stage explicit paths, followed it precisely, and still carried that
    peer's own disposition entry into commit `cb6a7c6` under a message saying
    no other session's work travelled (corrected by `967e978` and a dated note
    under addendum 610). The advice was not wrong; it was INCOMPLETE, and both
    sessions had to find that out.
    So: `git diff <file>` BEFORE you stage a tracked file and read whose lines
    are in it, then `git diff --cached` AFTER staging and read it again. The
    path being yours to stage says nothing about the content being yours to
    commit.
  * THE GENERAL SHAPE, named because it recurred six times in one day across
    two sessions: **verifying one dimension of a claim and asserting the
    other.** Checked untracked, asserted tracked. Wrote the R24 declaration,
    did not read the checker. Wrote the grade table, did not read the regex.
    Verified a docstring paragraph was false, did not verify the file was a
    byte-pinned port. Verified a loop file had no freeze gate, did not verify
    the subprocess it shells into. When you are about to assert something,
    ask which dimension you have NOT measured.
  * Name whose addenda travel in your commit message.
  * ListAgents + SendMessage before writing, and verify any id free yourself
    with `--check` plus grep of BOTH trees. Do not take a peer's word, and do
    not infer ownership from "not mine" -- ask.
  * Never taskkill by image; kill by PID and verify `daemon_manager status`.
"""


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="fail unless every open fault is in exactly one "
                         "cluster (the ratchet)")
    ap.add_argument("--waves", action="store_true",
                    help="two layers: RESEARCH (every cluster) and BUILD "
                         "waves (ready clusters, function-level on the hub)")
    ap.add_argument("--legacy", action="store_true",
                    help="with --waves: the old single-layer file-level "
                         "waves, which the mc_ gates measured on")
    ap.add_argument("--conflicts", action="store_true")
    ap.add_argument("--declared-only", action="store_true",
                    help="the BLIND graph, from the hand-written file "
                         "lists alone — for comparison")
    ap.add_argument("--hot", action="store_true",
                    help="the most contended modules, and how many "
                         "clusters touch each")
    ap.add_argument("--protocol", action="store_true",
                    help="the shared-write-set rules")
    ap.add_argument("--cluster", help="one cluster in full")
    ap.add_argument("--tier", type=int)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--blockers", action="store_true",
                    help="which QUEUED RULINGS block the next waves — "
                         "recomputed live, because the waves re-pack as "
                         "clusters land")
    ap.add_argument("--waves-deep", type=int, default=3,
                    help="how many waves ahead --blockers looks (default 3)")
    ap.add_argument("--status", action="store_true",
                    help="ONE SCREEN to resume on: what is done, what is "
                         "live, what is left, and what waits on the owner")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")
    cov = coverage()
    live_now = open_rows()

    # Every human-readable build order this tool prints carries the game
    # plan FIRST (addenda 733, 738 and the dated note under 738): `--status`,
    # `--waves`, `--cluster`, `--blockers`, `--hot`, `--conflicts` and the
    # default view. `--protocol` prints it inside PROTOCOL; `--json` and
    # `--check` are machine output and carry none.
    if not (args.json or args.check or args.protocol):
        print(GAME_PLAN)

    if args.json:
        print(json.dumps({
            "coverage": cov,
            "clusters": [{"key": c.key, "rows": list(c.rows),
                          "open": list(open_in(c, live_now)),
                          "files": list(c.files), "tier": c.tier,
                          "alone": c.alone, "after": list(c.after),
                          "mechanism": c.mechanism, "note": c.note,
                          "founded_on": list(c.founded_on)}
                         for c in CLUSTERS],
            "waves": [[c.key for c in w] for w in waves()],
            "shared_writes": list(SHARED_WRITES),
        }, indent=2))
        return 0

    if args.blockers:
        # WHICH QUEUED RULINGS BLOCK THE NEXT WAVES — recomputed every run.
        #
        # This exists because a LIST goes stale the moment a cluster lands:
        # the waves re-pack, so a ruling that blocked wave 1 this morning may
        # block nothing by the afternoon, and one that blocked nothing may
        # become the only thing in the way. Measured 2026-10-07, only 8 of 65
        # queued rulings blocked waves 1-3 — so the sitting that unblocks the
        # near-term build is eight decisions rather than sixty-five, and that
        # ratio is the whole reason to compute it rather than work the queue
        # in its own order.
        #
        # The sitting (`alerts/rulings.py`) orders by what each decision frees
        # in GOVERNANCE terms and knows nothing about the cluster waves, so it
        # cannot answer this on its own.
        import os
        try:
            from adaptive_apex.alerts import rulings as RL
        except Exception as exc:                       # pragma: no cover
            print(f"the sitting is unreadable: {exc}")
            return 1
        from adaptive_apex.governance.vault_path import vault_root
        vault = str(vault_root())
        q = RL.queue(str(sitting_root()), vault)
        qids = {str(getattr(i, "item_id", None) or getattr(i, "id", "?"))
                for i in q}
        finished, W = done_keys(), waves()
        depth = max(1, args.waves_deep)
        print(f"RULINGS THAT BLOCK THE NEXT {depth} WAVE(S) — rule these "
              f"first, then deploy")
        print()
        any_hit = False
        for n, w in enumerate(W[:depth], 1):
            for c in w:
                if c.key in finished:
                    continue
                hits = [f"CL-{r}" for r in c.rows if f"CL-{r}" in qids]
                if hits:
                    any_hit = True
                    print(f"  WAVE {n}  {c.key:32s} tier {c.tier}{owner_label(c.key)}")
                    print(f"           blocked by: {', '.join(hits)}")
        if not any_hit:
            print("  NONE — no queued ruling blocks these waves. Deploy them,")
            print("  and rule the rest at leisure.")
        near = {f"CL-{r}" for w in W[:depth] for c in w
                if c.key not in finished for r in c.rows}
        blocking = qids & near
        print()
        print(f"  queue {len(qids)} | blocking these waves {len(blocking)} | "
              f"the rest {len(qids) - len(blocking)} block nothing near-term")
        print()
        print("  Re-run this after EVERY cluster lands: the waves re-pack, so")
        print("  the blocking set moves. A list of these is stale by design.")
        return 0

    if args.status:
        # THE RESUME VIEW. Everything here is DERIVED from the live register
        # and the live git log, so it cannot go stale the way a hand-written
        # status did within the hour on 2026-10-06.
        import subprocess
        finished = done_keys()
        live = [c for c in CLUSTERS if c.key not in finished]
        print("=" * 72)
        print(f"  {cov['n_open']} open faults | {cov['n_clusters']} clusters "
              f"| {len(finished)} DONE | {len(live)} to do")
        print("=" * 72)
        # CL-1626: a row its committed fold note disposes reads folded; say how
        # many, and say it loudly when the notes could not be read
        if notes_unread():
            print(f"!! {notes_unread()}")
        else:
            from adaptive_apex.governance.id_registry import CL_DISPOSITION as _disp
            pending = sorted(noted_folded() - set(_disp), key=int)
            print(f"  ({len(pending)} rows read folded by their cluster's committed fold "
                  "note alone, the close's fold still to land: CL-1626)")
            owed = close_owed()                                   # CL-1683
            print(f"  ({len(owed)} of the {len(finished)} DONE clusters rest on such rows: each "
                  "has a close to land; the dispatcher names CLOSE OWED those no hand or close is positioned for: CL-1683)")
        print()
        try:                                                      # CL-1683: unread names nothing
            owed_now = {} if notes_unread() else close_owed()
        except Exception:                 # noqa: BLE001 - the DONE list then reads as before
            owed_now = {}
        print("DONE — do not start a window on these:")
        for k in sorted(finished):
            rows = next(c.rows for c in CLUSTERS if c.key == k)
            print(f"  {k:32s} {len(rows)} rows, all folded"
                  + (f"; {len(owed_now[k])} on the fold note alone, its close to land (CL-1683)" if k in owed_now else ""))
        if not finished:
            print("  (none yet)")
        print()
        # F27 / CL-645: the same two-layer answer `--waves` gives (`next_view`),
        # never the legacy `waves()`, which packed ruling-blocked clusters in
        # and read "BLOCKED ON A RULING" from a note's prose (CL-159's defect).
        B, rblocked, sitting_err = next_view(live_now)
        if sitting_err is not None:
            print(f"!! THE RULINGS SITTING IS UNREADABLE ({sitting_err}) — readiness "
                  "is UNVERIFIED;\n!! every cluster is shown as ready. Do not take a "
                  "claim on this reading.")
        print("NEXT, by build wave — READY clusters only (the two-layer view, the "
              "same as --waves); everything in build wave 1 is safe together:")
        for n, w in enumerate(B, 1):
            if n > 2:
                print(f"  ... {sum(len(open_in(x, live_now)) for ww in B[2:] for x in ww)}"
                      f" open rows in {len(B) - 2} later build waves")
                break
            for c in w:
                flag = "  [ALONE]" if c.alone else ""
                print(f"  build wave {n}  {c.key:32s} tier {c.tier} "
                      f"{rows_label(c, live_now)}{flag}{owner_label(c.key)}")
        if not B:
            print("  (no cluster is ready)")
        print()
        print("RULING-HELD — four steps, then a PROVISIONAL build (fold_claim --provisional); "
              "a kept kind waits at the ask (CL-1025, ledger 0766b79b):")
        for k in sorted(rblocked):
            print(f"  {k:32s} held by {', '.join(rblocked[k])}{owner_label(k)}")
        if not rblocked:
            print("  (none)")
        print()
        try:                                           # CL-707
            sdeferred = deferred_held(live_now)
        except Exception as exc:                       # said, never swallowed
            sdeferred = {}
            print(f"!! THE DEFERRED RULINGS ARE UNREADABLE ({exc})")
        print("DEFERRED to an occasion by his ruling — neither researched nor built until he takes it up "
              "again (tools/rulings_tickets.py lists each occasion):")
        for k in sorted(sdeferred):
            print(f"  {k:32s} {', '.join(sdeferred[k])}{owner_label(k)}")
        if not sdeferred:
            print("  (none)")
        print()
        print("WAITING ON THE OWNER — open rows of live clusters that the "
              "rulings sitting holds:")
        # CL-159: this read a cluster's NOTE for the words "BLOCKED ON A
        # RULING" — prose written once, which stays true after the ruling is
        # given. The sitting's queue is the live record (`--blockers` already
        # reads it); a row leaves this list the moment it leaves the queue.
        try:
            import os
            from adaptive_apex.alerts import rulings as RL
            from adaptive_apex.governance.vault_path import vault_root
            vault = str(vault_root())
            qids = {str(getattr(i, "item_id", None) or getattr(i, "id", "?"))
                    for i in RL.queue(str(sitting_root()), vault)}
        except Exception as exc:                       # pragma: no cover
            qids = None
            print(f"  the sitting is unreadable ({exc}) — not answered here")
        if qids is not None:
            owed = [(c, [f"CL-{r}" for r in open_in(c, live_now)
                         if f"CL-{r}" in qids]) for c in live]
            owed = [(c, h) for c, h in owed if h]
            for c, h in owed:
                print(f"  {c.key:32s} {', '.join(h)}")
            if not owed:
                print("  none — no open row of a live cluster is in the queue")
        print("  (also check: py -3.14 tools/rulings_tickets.py)")
        print()
        # CL-307 act 2, REPORT-ONLY: the ledger names these rows as ruled and
        # their cell does not say so. Either the cell is stale (record it with
        # `tools/record_ruling.py`) or the addendum ruled a STEP of the row
        # (767's option (D)). The queue above is unchanged either way.
        print("LEDGER SAYS RULED, CELL DOES NOT — resolve each (record it, or "
              "read the addendum: it may rule only a step):")
        try:
            con = RL.ledger_contradictions(str(REPO), vault) if qids is not None else None
        except Exception as exc:                       # pragma: no cover
            con = None
            print(f"  unreadable ({exc}) — not answered here")
        if con is not None:
            for x in con:
                print(f"  {x['id']:8s} cell {x['cell']:10s} addendum {x['addendum']}: "
                      f"{x['segment'][:90]}")
            if not con:
                print("  none")
        print()
        # CL-313, REPORT-ONLY: a ruling GIVEN that names no fault row, ruling id,
        # register row or sitting item, and that no dated note has anchored. It
        # blocks nothing above and waits with no session — worse than a blocked
        # row (addendum 773). Anchor it by a dated note in the item form, or open
        # its row: `tools/record_ruling.py --addendum N --open-row DRAFT.json`.
        print("RULED, OWNED BY NO ROW — anchor each (a dated note: ADD-N ANCHORED TO "
              "CL-n / ROW Lnn / BUILT (addendum M)) or open its row through the door:")
        try:
            ruled_builds = RL.ruled_build_audit(str(REPO)) if qids is not None else None
        except Exception as exc:                       # pragma: no cover
            ruled_builds = None
            print(f"  unreadable ({exc}) — not answered here")
        if ruled_builds is not None:
            for x in ruled_builds:
                tgt = f" [{', '.join(x['targets'])}]" if x["targets"] else ""
                print(f"  {x['id']:16s} {x['kind']}{tgt}: {x['sentence'][:80]}")
            if not ruled_builds:
                print("  none")
        print()
        # CL-307: a ruled row is handed to a session (`tools/record_ruling.py`);
        # the waves above print two waves only, so the owner is listed here
        # for EVERY live cluster the F91 assignments ledger holds OPEN.
        print("ASSIGNED — who is building what (F91 assignments ledger):")
        owned = [(c, owner_label(c.key)) for c in live]
        owned = [(c, o) for c, o in owned if o]
        for c, o in owned:
            print(f"  {c.key:32s} {rows_label(c, live_now)}{o}")
        if not owned:
            print("  none — no live cluster has an OPEN assignment")
        print()
        print("LAST 6 COMMITS — what the waves actually achieved:")
        log = subprocess.run(["git", "log", "--oneline", "-6"],
                             capture_output=True, text=True,
                             encoding="utf-8", cwd=str(REPO)).stdout
        for line in log.strip().splitlines():
            print(f"  {line[:98]}")
        print()
        print("BEFORE YOU START A WINDOW:")
        print("  py -3.14 tools/gen_build_orders.py    # refresh BUILD_ORDERS.md")
        print("  py -3.14 tools/fold_clusters.py --waves")
        print("  then paste that cluster's block from BUILD_ORDERS.md")
        print()
        # CL-159: this block was a LITERAL list, and one of its five entries
        # had passed since five hours after it was written. The attribution
        # is declared once in `tools/known_failures.py`; whether each entry
        # STILL fails is run here, every time (0.64 s measured 2026-10-08).
        print("KNOWN TEST FAILURES THAT ARE NOBODY'S REGRESSION — verified "
              "NOW, compare against these:")
        import datetime as _dt
        from tools import known_failures as KF
        for line in KF.render(KF.verify(), _dt.date.today()):
            print(line)
        return 0

    if args.protocol:
        print(PROTOCOL)
        return 0

    if args.cluster:
        hits = [c for c in CLUSTERS if args.cluster.upper() in c.key]
        if not hits:
            print(f"no cluster matching {args.cluster!r}")
            return 1
        for c in hits:
            print(f"{c.key}   [tier {c.tier}"
                  f"{' / ALONE' if c.alone else ''}]")
            print(f"  rows: {', '.join('CL-' + r for r in c.rows)}"
                  f"   ({rows_label(c, live_now)})")
            done_here = folded_in(c, live_now)
            if done_here:
                from adaptive_apex.governance.id_registry import CL_DISPOSITION
                print("  ALREADY FOLDED — not this window's work:")
                for r in done_here:
                    print(f"    CL-{r} -> {CL_DISPOSITION.get(r, '?')}")
                print(f"  OPEN — the work: "
                      f"{', '.join('CL-' + r for r in open_in(c, live_now)) or 'none'}")
            # CL-505: the mechanism says which rows it was written for, and
            # every open row is printed in its own words beside it
            with one_read():
                for line in mechanism_lines(c, live_now):
                    print(f"  {line}")
            print(f"  exclusive files:")
            for f in c.files:
                print(f"    {f}")
            for a in c.after:
                print(f"  after: {a}")
            if c.note:
                print(f"  note: {c.note}")
            print()
        return 0

    if args.check:
        ok = True
        live = open_rows()
        print(f"OPEN FAULTS {cov['n_open']} | CLUSTERS {cov['n_clusters']} | "
              f"MAPPED {cov['n_mapped']}")
        if cov["unclustered"]:
            ok = False
            print(f"  UNCLUSTERED ({len(cov['unclustered'])}): "
                  f"{', '.join('CL-' + r for r in cov['unclustered'])}")
            print("  -> a fault was logged and not clustered. Put it in a "
                  "cluster, or add one.")
        # CL-771 (F202): an OPEN non-CL item no open clustered CL row carries
        # is work nothing can hand; it FAILS, as an unclustered row does
        unowned = unowned_items()
        if unowned:
            ok = False
            print(f"  UNOWNED OPEN ITEMS ({len(unowned)}): "
                  f"{', '.join(u['qid'] for u in unowned)}")
            print("  -> an OPEN register item no cluster can own (CL-771). "
                  "Close it with evidence, or give it a CL row through "
                  "tools/log_fault.py and name it in CARRIES.")
            # CL-961: the carriers whose fold left each item alone, so the
            # orphan has a name to go back to (the close now refuses the next)
            for u in unowned:
                ms = u.get("members") or []
                print(f"    {u['qid']}: last carrier(s) "
                      f"{', '.join('CL-' + m for m in ms) if ms else 'none on record'}")
        # CL-505: REPORTED, never failed — a mechanism written for folded rows
        # is a cluster that needs a person to read its open rows, not a fault
        # in the map (a late sibling belongs there, CL-166)
        with one_read():
            stale = [c.key for c in CLUSTERS
                     if mechanism_reading(c, live)["reading"]
                     == "WRITTEN_FOR_FOLDED"]
        if stale:
            print(f"  MECHANISM WRITTEN FOR FOLDED ROWS ONLY ({len(stale)}, "
                  f"reported, not failed - CL-505): {', '.join(stale)}")
        if cov["in_two_clusters"]:
            ok = False
            print(f"  IN TWO CLUSTERS: {cov['in_two_clusters']}")
            print("  -> a row belongs to ONE mechanism. Split the row or "
                  "merge the clusters.")
        # A cluster whose rows are ALL folded is DONE, not an error. The first
        # version flagged any folded row as "remove it from its cluster",
        # which fired the moment F21 finished — reporting the good outcome as
        # a fault.
        #
        # ~~A PARTLY folded cluster is still worth naming, because a window
        # would otherwise be handed rows that are already closed.~~
        # **CL-166 (2026-10-08): a PARTLY folded cluster is the CORRECT home for
        # a late sibling, and is reported, never failed.** The refusal's
        # premise died with CL-159: every window is handed `open_in(c)` only
        # (`tools/gen_build_orders.py` builds its block from `open_in` and
        # `folded_in`), so no window is handed a closed row. What the refusal
        # still did was push a new fault whose mechanism is an existing
        # cluster's into a NEW cluster — "drop those rows" was not available
        # (the map is the record of which cluster folded what) and "fold the
        # rest" is not the logger's act. MEASURED: 10 of the 20 single-fault
        # clusters folded by 2026-10-08 left a same-mechanism sibling open in
        # another cluster (the fault-by-fault audit); in the planted-truth
        # Monte Carlo (`scripts/mc_cluster_intake.py`, seed 20261008) the
        # refusal strands EVERY late sibling (1.000) and its removal strands
        # none (0.000) when labels are right. Clustering is by MECHANISM
        # (vault `05-build/fault-build-order.md` station 2); whether a cluster
        # has finished other rows is not a mechanism.
        done_clusters = [c.key for c in CLUSTERS if c.rows and
                         all(r not in live for r in c.rows)]
        partial = {c.key: (open_in(c, live), folded_in(c, live))
                   for c in CLUSTERS
                   if any(r not in live for r in c.rows)
                   and any(r in live for r in c.rows)}
        if done_clusters:
            print(f"  DONE, all rows folded ({len(done_clusters)}): "
                  f"{', '.join(done_clusters)}")
        if partial:
            print(f"  PARTLY FOLDED ({len(partial)}) — reported, not a fault: "
                  "a window is handed the OPEN rows only")
            for k, (o, f) in partial.items():
                print(f"      {k}: open CL-{', CL-'.join(o)}; "
                      f"already folded CL-{', CL-'.join(f)}")
        print("OK — every open fault is in exactly one cluster" if ok
              else "NOT OK")
        return 0 if ok else 1

    if args.hot:
        from collections import Counter
        hot = Counter()
        with one_read():           # CL-363: one register read for the view
            for c in CLUSTERS:
                for m in surfaces(c):
                    hot[m] += 1
        print("THE CONTENTION SURFACE — how many clusters touch each module")
        print()
        for m, n in hot.most_common(14):
            bar = "#" * n
            print(f"  {n:2d}  {m:34s} {bar}")
        print()
        print("Anything above ~4 is a file that cannot be edited by that "
              "many sessions at once.")
        return 0

    if args.conflicts:
        con = conflicts(derived=not args.declared_only)
        if args.declared_only:
            print("** THE BLIND GRAPH — declared file lists only. Shown for "
                  "comparison; do not schedule from it. **")
            print()
        print(f"{len(con)} conflicting pair(s) — these may NOT run together\n")
        for pair, why in sorted(con.items()):
            print(f"  {pair}")
            for w in why:
                print(f"      {w}")
        return 0

    if args.waves and not args.legacy:
        B, blocked, sitting_err = next_view(live_now)     # CL-645: one computation
        print("TWO LAYERS — research runs on EVERY cluster now; a build takes "
              "a claim only\nwhen its cluster is READY (no open row in the "
              "rulings queue). Re-run after\nany ruling or fold: both layers "
              "re-pack. The SHARED WRITE SET is excluded by\nconstruction; "
              "see --protocol. The old view is --waves --legacy.\n")
        if sitting_err is not None:
            print(f"!! THE RULINGS SITTING IS UNREADABLE ({sitting_err}) — "
                  "readiness is UNVERIFIED;\n!! every cluster is shown as "
                  "ready. Do not take a claim on this reading.\n")
        try:                                           # CL-707: held to an occasion, not researched
            deferred = deferred_held(live_now)
        except Exception as exc:                       # said, never swallowed
            deferred = {}
            print(f"!! THE DEFERRED RULINGS ARE UNREADABLE ({exc}) — a deferred cluster may show as ready.\n")
        R = [x for x in research_layer(blocked) if x[0].key not in deferred]
        rrows = sum(len(open_in(c, live_now)) for c, _, _ in R)
        print(f"RESEARCH LAYER  —  {len(R)} cluster(s), {rrows} open fault "
              f"row(s), no claims")
        for c, stations, hits in R:
            flag = "  [ALONE]" if c.alone else ""
            print(f"    {c.key:32s} tier {c.tier}  "
                  f"{rows_label(c, live_now)}{flag}  stations {stations}")
            if hits:
                print(f"        ruling-held by {', '.join(hits)} — four steps, "
                      "then a PROVISIONAL build (CL-1025)")
        print()
        for n, w in enumerate(B, 1):
            rows = sum(len(open_in(c, live_now)) for c in w)
            print(f"BUILD WAVE {n}  —  {len(w)} cluster(s), {rows} open fault "
                  f"row(s), {len(w)} session(s) in parallel")
            for c in w:
                flag = "  [ALONE]" if c.alone else ""
                gate = "  [tier gate: after tiers 1-2]" if c.tier in TIER_GATE \
                    else ""
                print(f"    {c.key:32s} tier {c.tier}  "
                      f"{rows_label(c, live_now)}{flag}{gate}")
                hub = sorted(u.split("::", 1)[1] for u in claim_units(c)
                             if u.startswith(HUB + "::"))
                if hub:
                    print(f"        hub forecast: {', '.join(hub)}")
                elif HUB in claim_units(c):
                    print("        hub forecast: WHOLE FILE (no declared "
                          "functions)")
            print()
        if not B:
            print("BUILD LAYER — empty: no cluster is ready.\n")
        print(f"{len(B)} build wave(s) over {sum(len(w) for w in B)} ready "
              f"cluster(s); {len(blocked)} ruling-held cluster(s): four steps, "
              "then a PROVISIONAL build (CL-1025).")
        print(f"\nDEFERRED to an occasion by his ruling — {len(deferred)} cluster(s), neither researched nor "
              "built until he takes it up again (tools/rulings_tickets.py lists each occasion):")
        for k in sorted(deferred):
            print(f"    {k:32s} {', '.join(deferred[k])}")
        if not deferred:
            print("    (none)")
        print("""
THE HUB COLUMN IS A FORECAST (`HUB_CLAIMS`). The truth is the claim taken at
build start — `py -3.14 tools/fold_claim.py claim CLUSTER --session ID ...` —
and the commit-time check in `tools/safe_commit.py` refuses an edit outside
it. Run about 3-4 sessions: makespan did not move with more (S=2/4/8 ->
160/152/152h); more sessions only added idle. The biggest lever is how fast
rulings land: `--blockers` names them.""")
        return 0

    if args.waves:
        print("PARALLEL-SAFE WAVES — clusters in one wave share no exclusive "
              "file.\nThe SHARED WRITE SET is excluded by construction; see "
              "--protocol.\n")
        for n, w in enumerate(waves(), 1):
            rows = sum(len(open_in(c, live_now)) for c in w)
            print(f"WAVE {n}  —  {len(w)} cluster(s), {rows} open fault row(s), "
                  f"{len(w)} session(s) in parallel")
            for c in w:
                flag = "  [ALONE]" if c.alone else ""
                print(f"    {c.key:32s} tier {c.tier}  "
                      f"{rows_label(c, live_now)}{flag}")
            print()
        print(f"{len(CLUSTERS)} clusters over {len(waves())} waves. A serial "
              f"queue would be {len(CLUSTERS)} sessions deep.\n")
        print("""\
BUT DO NOT RUN TWENTY SESSIONS. The wave above is the answer to "which
clusters claim disjoint FILES", and that is not the binding constraint.

THE BINDING CONSTRAINT IS THE SHARED WRITE SET (--protocol). Every fold, in
every wave, writes the same five places: the ledger, the register, the
disposition map, the two ratchets, and the VIEW. Those do not appear in the
conflict graph because excluding them is the only way the graph says anything
-- but they are where concurrency actually hurts. MEASURED, on 2026-10-06:
THREE concurrent sessions in this tree produced one false attribution, a
baseline that was not a baseline, six test failures that could not be assigned
at first, and two ratchet literals that failed in-suite while passing
standalone. That was three.

WHAT THE RATE IS GOVERNED BY, honestly:
  * the two ratchet COUNTS in tests/test_one_register.py are one literal each,
    so two sessions folding at once must reconcile them by hand;
  * an addendum number is taken inside a lock, so the ledger serialises
    cleanly -- that part scales;
  * the register's rows are independent, so row-by-row writes scale IF every
    session proves its diff and refuses on mismatch.

SO: 3 to 5 concurrent sessions is what this protocol supports today, and the
ceiling is the ratchets, not the clusters. Pick clusters from DIFFERENT tracks
(creation / health / governance / testing-engine) to keep the review surfaces
apart as well as the files.

TO RAISE THE CEILING, and it is a real build rather than a wish: have each
session emit its fold as a PENDING PATCH (tools/fold_pending/ already exists
for exactly this shape) -- its addendum block, its register rows, its
disposition entries -- and let ONE integrator session land them in sequence.
Then the ratchets are computed once, from the register, instead of being
guessed N times. That is the one change that turns 5 into 20, and it is not
built.""")
        return 0

    # default: the table
    finished = done_keys()
    print(f"THE FAULT LOG, CLUSTERED — {cov['n_clusters']} clusters, "
          f"{len(finished)} DONE, {cov['n_clusters'] - len(finished)} to do, "
          f"over {cov['n_open']} open rows\n")
    for t in (1, 2, 3):
        group = [c for c in CLUSTERS if c.tier == t
                 and (args.tier is None or args.tier == t)]
        if not group:
            continue
        print(f"--- TIER {t} " + "-" * 56)
        for c in group:
            flag = "  [ALONE]" if c.alone else ""
            if c.key in finished:
                flag += "  DONE"
            print(f"  {c.key:32s} {rows_label(c, live_now)}{flag}")
            print(f"      {', '.join('CL-' + r for r in c.rows)}")
        print()
    if cov["unclustered"]:
        print(f"UNCLUSTERED: {cov['unclustered']} — run --check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
