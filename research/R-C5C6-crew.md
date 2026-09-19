# R-C5 / R-C6 — per-crew health probes and the crew narrative, from the crews' OWN ledgers

*2026-09-19, fourth session (continued). Research → break-test → MC → build, per the
ruled method. Closes B-013 (probes: a green tick that cannot go red), B-027 (posts
with the literal stamps `'2h'`, `'5h'`, `'yesterday'`), and B-030 in part.*

## 1. What exists (measured, not recalled)

**The health estate already grades every component per lens, nightly, with a
receipt per question.** `data/health/harness_ledger.jsonl` — 7,370 receipts on
2026-09-19, ~250–400 a night, every row `{run_on, checker, component_no,
component_label, question_id, outcome, seed, inputs_note, detail, finding_id}`
(`adaptive_apex/health/ledger.py`, `CheckReceipt`). Outcomes are GREEN / AMBER /
RED / SKIPPED / ERROR. The fold rule is already ruled and cited:
`component_score` — **minimum across checkers** (Breck et al. 2017, the ML Test
Score) — "a component is as healthy as its weakest lens; averaging would let a
dead lens hide". SKIPPED contributes nothing and a lens with only skips is *not
graded*, never fine.

**Every component already belongs to a loop.** `amos_health_checker_v10.yaml`'s
`question_bank.components[n].loop`, mirrored in
`adaptive_apex/health/question_bank.COMPONENTS` (50 rows): PROSPECTING LOOP 16,
CREATION LOOP 16, TESTING LOOP 15, CROSS-CUTTING 3 (48 shared truth layer, 49
two-lane cadence, 50 the harness itself). The page's crew table
(`CREW`) is Look/prospecting, Make/creation, Prove/testing, Health/safeguards —
the same partition under other names.

**The crews write timestamped ledgers of their own.** Measured shapes:

| Crew | Ledger | Newest-row stamp field | Words the row already carries |
|---|---|---|---|
| LO Look | `data/prospecting/fabric_ledger.jsonl` (29,539 rows) | `occurred_at` (`2026-09-18 11:00`), `recorded_on` | `event`, `stage`, `findings` (a sentence), `entry_id` |
| MA Make | `data/loop_state/bg_passes.jsonl` / `bg_failures.jsonl` (16 / 3,161) | `run_on` (`2026-09-18 19:50`) | `strategy_id`, `family`, `instrument`, `interval`, `g1_state`, `g1_doors`, `final_pass`, `batch_id` |
| PR Prove | `data/tester/loop_progress.jsonl` (427) | `cycle_on` (a day) | `intake` counts, `t0_rc`/`t1_rc`/`t2_rc`, station tails |
| HE Health | `data/health/full_assurance_report.json` + the harness ledger | `run_on` | `checker_words`; the day's RED/AMBER receipt `detail` sentences |

`bg_progress.jsonl` (112,799 rows) carries **no stamp** — `{cell, outcome}` only —
so it cannot source a stamped post and is not used.

**What the page does instead.** `const PROBES` — nine literal `[lens, 'up', words]`
triples for LO/MA/PR, one hardcoded `'wa'` with `"fix Fri"`, no HE row; rendered
by `probeDots(k)` inside every `crewRow` summary. `let POSTS` — three literal
posts with `t:'2h'|'5h'|'yesterday'`, rendered by the feed page and the bell
panel; `postSteer` unshifts the operator's own signed steers into the same array
(that part is real and must survive). `CREWD.*.today` — four more narrative
literals with **no render site** (dead data). `CREWLIVE` — verbs, stats, a log
and a "next" list per crew, all literals with a random pulse: that is B-014 /
C10's surface, not this build's; recorded below, not built.

## 2. The gap, named

No store projects the nightly receipts **per crew**, so the crew page's probes
cannot read one; and no projection carries a crew's newest ledger row **with its
own stamp**, so the feed cannot age. In their absence the page shows `alive ✓
ready ✓ correct ✓` for every crew from literals (a tick no state can turn red —
B-013's severity note) and three posts that will read "2h" forever.

## 3. Alternatives weighed (break-testing the obvious build)

1. **Emit the fixture's three lenses (alive / ready / correct) mapped from the
   checkers.** Breaks: "ready" has no checker; mapping CAPABILITY+PRODUCTIVE to
   it is a design choice the ledger does not make, and it would hide which lens
   failed. **Rejected** — the probes carry the checkers' own names.
2. **Fold the whole ledger history.** Breaks: a RED from a week ago would colour
   today, and a green today could not clear it — the mirror image of B-013.
   **Rejected** — only the newest `run_on` in the ledger folds; older receipts
   are history, and the day is printed on the tile.
3. **Average or majority-vote across a crew's components.** Breaks the ruled
   fold (minimum across lenses) and lets one dead component hide behind fifteen
   green ones. **Rejected** — crew band per lens = minimum across the crew's
   components of the per-component minimum; SKIPPED-only = not graded.
4. **Relative stamps ("2h") computed at emit time from `now`.** Breaks
   determinism (two same-`now` builds must be byte-identical — the metamorphic
   pin) only if `now` moves; but it also re-creates the literal's failure mode
   the moment the page is left open: a rendered "2h" ages in the browser, not
   in the store. **Rejected** — the post carries the row's own stamp field
   VERBATIM (`occurred_at`, `run_on`, `cycle_on`); the page prints it and
   nothing on the page ages it.
5. **Compose the post's words from many rows (a digest).** Breaks R1: a digest
   is a figure with no single row to check it against. **Rejected** — one post
   per crew, the newest row, and `why` names the ledger and the row's own key.

## 4. Proposal (built)

**OneClick `adaptive_apex/reporting/crew_projection.py`** (observer prefix;
reads stores only; imports the health estate's own `component_score` and
`COMPONENTS` so the fold rule is the ledger's, not a second one):

- `CREW_LOOP = {LO: PROSPECTING LOOP, MA: CREATION LOOP, PR: TESTING LOOP,
  HE: CROSS-CUTTING}` — the spec's own partition; pinned to sum to all 50.
- `probes(root)` → `{day, crews: {k: [[lens, state, words], …]}}` with
  `state ∈ ok | wa | dn | ng`; lenses in `CHECKERS` order, only those with a
  receipt for the crew that day; words carry graded/total counts, the day, and
  the WORST component's label and receipt sentence. Absent ledger → `None`
  (the key is omitted; the page states it).
- `posts(root)` → `[{w, t, tx, why, src}]`, newest row per crew, `t` verbatim
  from the row; a crew whose ledger is absent has no post and the page says so.
- Emitted as `L.probes` and `L.posts` (additive keys; **CR-036 / CR-037
  PROPOSED**), declared in `SECTION_SOURCES`.

**MC gate** `scripts/mc_crew_probes.py`: random receipt worlds (components,
lenses, outcomes, days); invariants — a RED anywhere in a crew on the graded day
gives that lens `dn`; a lens with only skips gives `ng`; an older-day RED never
colours the graded day; the crews partition the 50 components. Plant
`--plant-green-over-red` (fold with max) must go RED.

**Charter**: `probeDots` reads `L.probes`; the feed and bell read
`L.posts` beneath the session's own steers; `PROBES`, the three literal posts
and `CREWD.today` deleted; sweep +7; mc_render PR17/PR18 with
`--plant-probes` / `--plant-posts`; FORBIDDEN gains the two rendered literals,
FORBIDDEN_SRC the source-only ones.

## 5. What the mechanism does that no check requires (R3)

The tile shows the lens that failed by the checker's own name and the component
that failed it with its receipt sentence — so the operator reads *which*
question went red, not that "correct" did. The HE crew, absent from the fixture,
gets probes from the cross-cutting components. A crew with no receipts on the
graded day reads *not graded*, distinct from *fine*. The feed's stamp is the
ledger's, so a stale loop shows a stale date on the feed — the exact signal the
literal hid.

## 6. Recorded, not built

- `CREWLIVE` (verbs / stats / log / next per crew) is a second literal activity
  engine on the same row — B-014 / C10.
- `crewRow`'s `beat 8 s` literal; `CREWD.parts` names (the four "tools" per
  crew) are literals that `partCard` resolves against `APARTS`.
- Ruling to surface: whether HE's probes should also fold the estate-wide
  lenses (ARCHITECTURE, DOUBLE_LOOP, HARMONY) that receipt against component 50
  — built as: every lens with a receipt on a crew's components shows, so they
  appear under HE today; a different placement is Hussain's call.
