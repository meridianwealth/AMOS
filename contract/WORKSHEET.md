# L mapping worksheet · fill in plan mode, no code (Session 1)
Generated against **ui/apex_v104.html · contract 1.7.0 · 57 top-level L keys**. Every key the UI reads
has a row. If a row is missing, the extractor's key census (scripts/extract_contract.py) will say so —
that is a charter defect, not an excuse to skip the section.

*Filled 2026-09-11 against **ui/apex_v107.html · contract 1.9.0 · 58 keys** from
`contract/backend_map.yaml` (Session 0, backend commit b0ee305). Grouped template rows split so every
key carries its own status. CR-015 (lq) is ANSWERED and CR-019 (envelopes) APPLIED in 1.9.0 — both
rows reflect the resolved state. Where the backend and the design still disagree on shape, the
design's shape stands and the row reads wrong-shape (CR filed); nothing is reconciled here. Backend
paths are relative to `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`.*

Status: **exists** (a ledger holds it) · **derivable** (computable from ledgers this session) ·
**missing** (no source — file a CR) · **wrong-shape** (source disagrees with the contract — file a CR).

## Home / money
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| money | Home hero, Trade account block | capital home | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- real zeros + ratified HZ2 goal | exists | live; total/month/pace are TRUE zeros (no live book, Stage 1); CR-009 stands for when money exists · MX-10 |
| status | Home verdict line | digest rule 1 | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- today's harness receipts (RED->attention, AMBER->watch) | exists | live; word only, per H19 |
| goal | Home panel · goal contract | H20 · H19 ambiguity | data/health/goal_contract.json (v5 RATIFIED 2026-09-11, addendum 262) | exists | |
| tasks | Home guide card, crew findings | desk decisions | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- charter contract/changes PROPOSED drafts (what waits on the owner's signature) | exists | live |
| changes | Home · what changed | digest | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- ledger addendum headers | exists | |
| heartbeats | Home tiles, alive checker | ALV-D1 measured | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- five pulse sources vs own cadences + last WATCH receipt | exists | live |
| alive | Home · system state | Alive checker | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- watcher cadence (ruled) | exists | live; median/worst say NOT REPORTING — cadence history not yet stored, never guessed |
| asOf | every page header | render_pages emit stamp | loop_progress.jsonl last row cycle_on | exists | |
| tick | poll freshness | render_pages | loop_progress.jsonl cycle_on / creation data_date | exists | |
| perf | analytics | station logging R-CL-27 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- paper book equities (labelled PAPER) | exists | live figures [SIM] until MX-10 |

## Trade terminal (CR-003 · 1.3.0)
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| positions | Positions tab, stop-exit binding | broker/book positions | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- CURRENT paper book (last row per strategy) + paper-marked attribution | exists | marks [SIM] until MX-10 |
| orders | Open orders tab | order router state | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- honest empty — nothing trades live | exists | CR-016 · MX-07/MX-08; VERIFIED-from-venue impossible today |
| fills | Fills tab (each row cites a receipt) | fill journal | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- real venue fills; rcp discloses MX-07 pending + venue id | exists | CR-017 · no rcp field anywhere; MX-07 |
| schedules | Recurring tab (CR-006) | plan store — **bounded authorisation fields required** | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- honest empty — no plans exist (law 9) | exists | CR-010 · MX-20 (re-screen per execution) |
| universe | Screener board (CR-004/005) | market data + screen cache | config/instrument_universe{,_synced,_discovered}.yaml + crypto_screening Group A/B + asset_access.asset_class_of + data/cache OHLCV | derivable | tradable derives from admission (backend already fail-closed); px/cap [SIM] until MX-10 |
| envelopes | ticket headroom, Balances tab | T-R18 governor | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- t2 budget basis + sign-off classes (CR-019 shape, sim:true) | exists | CR-019 APPLIED (1.9.0): emitter emits st/basis/headroom server-side — the backend's basis sentences are exactly what the shape wants; sim until costs witnessed · MX-08 |
| appgrid | appetite grid | R-CL-16 · P-R38 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- gated-empty per MX-12 (B1 unpurchased) | exists | CR-011 · consistent with MX-12 defer |
| compliance | screen-on-touch verdicts | P-R6 screen | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- ruled Group-B count; semantics declared | exists | C-2.1 call site real; live-order screen unexercised (one clean live fill) |
| sharia | Chapter 08 | P-R6 · R-CL-19/21 | adaptive_apex/reporting/l_emitter.py (close-out 2026-09-13) <- ruled group tuples + claim gate + registry purification (UNRESOLVED) | exists | live; override/dossiers honest absences with their record named; MX-20 |

## Components & learning (CR-001 · CR-007)
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| components | Ch02 registry (50-row census + health) | v7 inventory · H12/H31 | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- capability_matrix rows (65) + checker words | exists | live; 65 real parts, not padded to the fixture 50 |
| parts | part-level detail | v7 inventory | adaptive_apex/reporting/l_emitter.py (close-out 2026-09-13) <- per-part cadence/mtime/state table | exists | live |
| learners | learner report cards | H32 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- measured-only gate (empty until improving is measurable) | exists | positional pairing with lq per CR-015 — order is contract |
| lq | the five questions | H32 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- H32 five questions (CR-015 order) | exists | CR-015 ANSWERED+CLOSED: ['improving','disciplined','not overfitting','not frozen','forgets correctly'] |
| learned | **learning ledger — evidence + effect + receipt required (CR-007)** | learner event stream | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- EMPTY by law 10 (no receipts exist; CR-018/MX-07) | exists | live and honestly empty; entries begin when the receipt chain lands |
| checkers | crew graph, gradebook | v7 checkers | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- full_assurance_report.json checker_words (8) | exists | live |
| joints | crew graph edges (counts + medians) | H21 harmony | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- real store counts (targeting/passes/registry/t2/findings/work orders) | exists | live; NO medians emitted — no cadence store exists, joints do not pulse |
| harmony | crew findings | H21 | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- HARMONY checker word | exists | live |
| attest | attestation state | v7 ledger | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- harness receipts + append-only snapshots | exists | |
| authority | earned authority | H10/H12/H31 | data/health/authority_ladder.json (per-suite rung/recall/false-alarms) | exists | near-isomorphic |
| arch | architecture register | H18/H19 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- assurance v9 surfaces + real blockers | exists | |

## Strategies (CR-002 · 1.2.0)
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| strategies | databank + dossiers (nested records incl. metrics) | creation judge · F28 · trust report | adaptive_apex/reporting/l_emitter.py (measured 2026-09-14) <- data/tester/strategy_metrics.json (replay via registered family rules) + registry + t2 + paper book | exists | live; ten metrics MEASURED (scripts/measure_strategy_metrics.py, R1 basis in-store); exam null + verdicts [] until their stores exist |
| exams | compat shim — retire after wiring | R-CL-12/23 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- judge pass rows (G1 doors, KC1/KC4) | exists | |
| sched | scheduler table | T-R16/17 E×W×D÷F | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- honest empty — no slot store | exists | |
| stress | adversarial classes | adversarial worlds | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- honest empty — no adversarial store | exists | |
| tiers | R-CL-14 50/35/15 | ruling | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- registry + t2 states | exists | |
| trials | trial registry (the denominator) | KC4 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- pool count + judged ids + bucket clusters | exists | strongest backend match |
| verdicts | matured verdicts | tester scoring | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- honest none — no maturation store | exists | due/maturation tracking not found |
| nearmiss | near-miss register | doc contract | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- freeze near-miss + misattribution record | exists | |
| loops | analytics | R-CL-27 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- daemon + pass/admit counts | exists | |
| latency | analytics | doctrine | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- CR queue + wip + cadences | exists | |
| alloc | analytics | M-R7 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- T2 sizing decisions with basis | exists | CR-014 (exists-uncollected) |

## Markets & research
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| targeting | Ch04/04a | P-R22–40 | data/prospecting/targeting_table.json (53 rows) | exists | |
| buckets | Ch04/04a | R-CL-25/26 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- bucket_cut counts | exists | |
| kk | Ch04/04a | P-R22–40 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- creation EFFECTS register + real judge record (CR-021 corrected reading) | exists | CR-021 asks the definition (CR-015 covered lq only) |
| fabric | Ch04/04a | P-R22–40 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- targeting + table_k basis | exists | |
| edge | Ch04/04a | R-CL-25/26 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- opportunity replay counts | exists | |
| dataNeeds | Ch07 capability register | B1–B8 · P-R9 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- B-item truths | exists | |
| remedy | Ch07 capability register | P-R9 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- applied remedies (addenda) | exists | |
| gaps | gaps chapter | capability register | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- real stated gaps | exists | |

## Records & governance
| L key | Consuming surface | Cited source | Actual source (you fill) | Status | Note |
|---|---|---|---|---|---|
| effects | effect reports | digest rule 3 | loop_background EFFECTS list + judged cell records | exists | |
| escal | control charts | H33 | adaptive_apex/reporting/l_emitter.py (fan-out 2026-09-12) <- finding-class counts (H33) | exists | |
| cal | two-lane cadence | cadence ruling | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- dated clauses collected (G5, K re-rule, cadences) | exists | CR-012 (exists-uncollected) |
| workorders | Ch06a | H27/H28/H30 | data/health/work_orders.jsonl | exists | near-isomorphic fields |
| wip | Ch06a | H28 | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- H28 cap + live OPEN count | exists | live; open 75 > cap 8 is a real finding, shown as found |
| runbooks | Ch06a | H15 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- in-code RUNBOOK + measured vindication labels | exists | |
| recon | Settings · reconciliation | assurance G1–G3/G6/G10 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- five honest strings (reconciler state, named gaps, bind) | exists | CR-020 |
| drift | Ch06 drift graph (CR-008) | drift surveyor · nightly spec↔code walk | adaptive_apex/reporting/l_emitter.py (live since 2026-09-11) <- layer_map mtime (surveyed) + 6 complete clause->repo->test chains | exists | live; only complete chains drawn (CR-008); non-aligned rows wait on real work orders |
| inbox | learning points inbox | item 43 | adaptive_apex/reporting/l_emitter.py (one-shot 2026-09-14) <- SPEC-SILENT questions + top OPEN work orders (st=unread) | exists | CR-013 (exists-uncollected) |

## Emitter obligations that are NOT fields (read before wiring any of the above)
1. `tradable` on universe rows is **derived from class admission** (CA-001/CA-002), never from the
   presence of a price. A row with `screen.pass === false` must never carry an order path.
2. `schedules` entries must carry per-execution cap, count and expiry; each execution re-screens on
   touch, files its own receipt, and **pauses the plan** on screen fail or envelope breach (CR-006).
3. `learned` entries are emitted only with evidence, a named downstream effect and a receipt (CR-007).
4. Every synthetic value must be flagged so the UI can mark it `[SIM]`; `VERIFIED` comes only from the
   venue (spec acceptance: operational truth).
5. `meta.contract_version` accompanies every emit and must equal the schema version (1.9.0 today).
6. `drift.chain` rows that are not `aligned` must carry a reason and a filed work order; `surveyed`
   must be a real walk timestamp — the UI declares the graph untrustworthy when it is stale (CR-008).
7. `envelopes` rows emit `st` (open | gated | not-viable), a REQUIRED `basis` in the owner's own
   numbers, and server-computed `headroom` — the UI never derives viability (CR-019).

## Can the backend enforce the five obligations today? (Session-1 finding, from backend_map)
1. **Derived permission (universe.tradable)** — YES, structurally: class admission + Group A/B + the
   fail-closed access door already refuse rather than default. The emitter projects an existing law.
2. **Bounded standing authorisation (schedules)** — NO: no plan object exists (CR-010); precedents
   (class-scoped sign-off, G5 dated expiry) prove the shape is native, but cap+count+expiry+pause is
   net-new backend behaviour.
3. **Learning events (learned)** — PARTIAL: evidence and named effects are real per mechanism; no
   receipts exist, so under law 10 the emitter must emit nothing until CR-018/MX-07 land.
4. **[SIM] discipline** — YES: the backend's own culture (stated gaps, interim/UNMEASURED markers) maps
   directly; every market-priced value is single-witness EODHD today, so all of them ship flagged.
5. **Screen on touch (C-2.1)** — YES at the pipeline (per-decision, dated, lookahead-guarded); the
   live-order path has enforced class coverage but only one governance-clean live fill has ever
   exercised it end-to-end.


*Dated append 2026-09-16 (full-liveness mandate): contract is now **1.10.0 · 59 keys** — `receipts` added (CR-027; source adaptive_apex/reporting/l_emitter.py <- data/receipts/chain.jsonl; status exists/live) and `strategies` rows carry a measured `series` (CR-026; t1 history). The 1.9.0 statements above are history, kept.*
| inputs | records · signed-inputs list (RCP seeds from it on live) | bridge POST /input | adaptive_apex/reporting/l_emitter.py (2026-09-18, CR-030 signed) <- <charter>/state/inputs.jsonl | exists | live; an absent file is a stated TRUE zero (the bridge creates it on the first input); ids minted by the page are B-073 / A12 |
| vault | const · ARCH-06 folder, section notes, backlinks, cite edges, findings in words | tools/sectiongraph.py (the mandated parser) | adaptive_apex/reporting/l_emitter.py (2026-09-18, CR-029 signed) <- ~/Documents/AMOS-vault | exists | live; 51 sections / edges / notes / hottest / orphans; BODIES never in L - read-only GET /vault/<note> (law 1 amended) |

*Dated append 2026-09-18 (charter UI track, addendum 314): contract is now **1.11.0 · 61 keys** - `inputs` (CR-030) and `vault` (CR-029) added, rows above; `strategies[].st` is the tester's enum (CR-028); `receipts.recent[]` carries hash/prev_hash/seq; `asOf` is one date with `meta.tester_cycle`. All three signed in session.*

*Dated append 2026-09-22 (charter UI track, OneClick addendum 348): contract is now **1.12.0**. CR-031…CR-045 were signed as a batch on 2026-09-22 and the schema gained their eleven top-level keys — `runs`, `plan`, `stopouts`, `lessons`, `probes`, `posts`, `inboxState`, `learnerCards`, `failureLearning`, `crewActivity`, `partCoverage`. NINE are REQUIRED: measured against an empty root, those nine are still emitted carrying a stated absence, which is the promise each of their CRs made, so requiring them pins it. `stopouts` and `lessons` are properties only: their builders return None when the store is absent and the key is omitted, which leaves the page on its fixture, marked [SIM]. The golden fixture gained the nine in their stated-absence shape (generated from an empty-root build, not copied from a live ledger that would go stale).*
