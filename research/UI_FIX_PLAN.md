# UI FIX PLAN — research and disposition for all 66 register entries

**Opened 2026-09-18.** Companion to `UI_BROKEN_LIST.md`. Append-only, same rules.

## Governance established before any edit (verified, not assumed)

| Question | Answer | Evidence |
|---|---|---|
| May `ui/` be edited? | **Yes**, and it is edited in practice | 8 commits touch `ui/`, e.g. `14bec00 "The masthead stops lying … diff SIGNED by Hussain in session"`; the in-file `/*==LIVE-ADAPTER==*/` block at lines 3330–3370 |
| May `contract/` be edited? | **No** — propose `contract/changes/CR-###.md` and stop | CHARTER.md law 2; enforced by the `PreToolUse` hook in `settings.example.json`, which exits 2 on any path containing `/contract/` unless it is `/contract/changes/` |
| What must stay green? | `node scripts/charter_audit.js` **and** `node scripts/sweep.js` | SESSION_INSTRUCTIONS.md: *"Two gates must be green at the end of every session that writes code"* |
| Authorisation for this session's UI work | Hussain, this session: *"whatever needs building on the front end we should do it in this session"* | — |

## BASELINE measured immediately before the first edit

```
node scripts/charter_audit.js  ->  AUDIT GREEN
node scripts/sweep.js          ->  304 PASS, SWEEP RED — 2 failures
                                   (the 2 are B-001/B-002, pre-existing, ruling-blocked)
```

**No claim of "green" will be made against sweep in this session.** The honest
bar is: **304 passes stay 304 or rise, and the failure count stays at 2 or
falls.** Any other outcome is a regression and gets reverted.

## The four laws that bound every fix below

1. **One truth** — the UI never computes truth; facts arrive through `/l.json`.
2. **Contract read-only** during implementation.
4. **Word-formulas must be computable** from emitted fields alone.
11. **Every unwitnessed value carries `[SIM]`; `VERIFIED` comes only from the venue.**

A fix that invents a number to remove a stub violates law 1 and is not a fix.
Where no field exists, the correct UI change is to **state the absence**, and the
field goes on the build order.

---

## Disposition classes

| Class | Meaning | Action this session |
|---|---|---|
| **F** | Front-end fixable — the data exists in `L`, or no data is needed | **BUILD NOW** |
| **H** | Honesty fix — cannot be made to work, but can be made to stop lying | **BUILD NOW** |
| **B** | Backend missing — needs a key, store or measurement that does not exist | **BUILD ORDER** |
| **R** | Ruling — Hussain's decision, not an implementation choice | **SURFACE ONLY** |
| **W** | Writing — content that must be authored, not wired | **BUILD ORDER** |
| **✓** | Verified not a defect | none |

---

## Triage of all 66

| # | Defect | Class | Fix |
|---|---|---|---|
| B-001 | sweep: command lifecycle to VERIFIED | **R** | retire the stale check **or** build the executor — two evidence routes, never one act (R3) |
| B-002 | sweep: fixture receipts [SIM] | **R** | rules with B-001 |
| B-003 | `L.alive` bound by nothing | **F** | render the key; it is live |
| B-004 | 2 of 3 `alive` fields are placeholders | **B** | cadence-history store |
| B-005 | `check_contract.py` non-idempotent | **R** | genuine invariant vs checker ergonomics |
| B-006 | goal bar renders 13% | **F** | read `L.money`; see B-034 (same root) |
| B-007 | verdict date asserted where none exists | **F** | read `L.verdicts.due` — it already says "none scheduled" |
| B-008 | "WIP cap holding" vs "WIP saturated" | **F** | derive the caption from `cap`/`open` |
| B-009 | masthead date ≠ greeting date | **F** | parse `asOf` correctly UI-side; emitter split is the better long fix (**B**) |
| B-010 | greeting hardcodes `"tember"` | **F** | format the date |
| B-011 | all 5 KPI tiles inert | **F** | bind each to its page |
| B-012 | 2 of 3 "Everything else" rows are toasts | **H** | state "not built" honestly; routes are **B** |
| B-013 | crew probes = hardcoded table | **B** | no per-crew probe key exists; must be emitted |
| B-014 | 26 of 43 crew controls are toasts | **H**/**B** | honest labels now; shadow surfaces are **B** |
| B-015 | drift not connected to the vault | **B** | vault emitter — the largest build order |
| B-016 | "Do it first" throws | **F** | guard the empty array + honest branch |
| B-017 | desk panel shape | **R** | target shape is Hussain's |
| B-018 | run history bound to runbooks/WOs | **F** | stop the wrong bind; honest empty |
| B-019 | command lifecycle dead code | **F** | delete the unreachable branch |
| B-020 | run-history chevrons, no handler | **F** | drop the affordance (resolves with B-018) |
| B-021 | register is self-referential | **R** | what it should enumerate is Hussain's |
| B-022 | Read/Save/Archive do not persist | **F** | `LS72` local persistence now; ledger-backed state is **B** |
| B-023 | read items keep their position | **F** | sort unread first |
| B-024 | no feed item can be opened | **F** | expand the item; `s1/s2/s3` already in `L` |
| B-025 | learn on heading, not item | **B**/**W** | per-item lessons do not exist |
| B-026 | `L.tasks` empty; decisions are inbox items | **F** | guard + honest empty; why tasks is empty is **B** |
| B-027 | crew feed = 3 hardcoded posts | **B** | no crew-post store exists |
| B-028 | Reply≡Quote; "Why this?" discards `p.why` | **F** | use the per-post `why`; differentiate the two |
| B-029 | "Run a check now" fabricates pass+receipt | **H** | must stop claiming; real wiring is **B** |
| B-030 | every report card says "live" | **F** | derive from the card's own data |
| B-031 | `PARTREP` frozen literals | **F** | reorder so an unmatched part says "not measured" |
| B-032 | drift has no breakdown | **B** | with B-015 |
| B-033 | money page reads one key | — | parent of B-034…B-041 |
| B-034 | `100000-13420` hardcoded | **F** | read `L.money.total` |
| B-035 | `APPS` appetite table hardcoded | **B**/**R** | earned-cap computation does not exist |
| B-036 | "Sign this plan" has no consumer | **B** | structured input schema + consumer |
| B-037 | five machine meters are literals | **B** | measurements do not exist as keys |
| B-038 | five priced gaps are literals | **B**/**H** | honest actions now; `L.gaps` is emitted — check shape |
| B-039 | "Data we are not capturing" hardcoded | **F** | **`L.dataNeeds` is live and correct** |
| B-040 | "Edges we missed" hardcoded | **B** | `opportunity_list.json` exists in OneClick, not emitted |
| B-041 | kill board 2 of 3 literals | **B** | sprint/live-pot distances are not emitted |
| B-042 | constitution typed, no vault | **B** | with B-063 |
| B-043 | approvals = inbox items, empty diffs | **F** | stop the wrong bind |
| B-044 | "Approve" merges nothing | **B** | rules store |
| B-045 | notebook search fabricates a hit | **F** | search the live keys; say "no match" when there is none |
| B-046 | learn buttons = static shelf | **B**/**W** | with B-025 |
| B-047 | trial-registry badge "2" over empty | **F** | derive the badge |
| B-048 | +67px overflow at 390px | **F** | CSS on `.lensb` |
| B-049 | `hash:'sha256:demo…'` | **H** | remove the field; real hashing is **B** |
| B-050 | Check/Try/Experiment fabricate | **H** | stop claiming; wiring is **B** |
| B-051 | 4 of 358 get lab buttons | **F** | render per registry row |
| B-052 | no learn button on a component | **B**/**W** | with B-025 |
| B-053 | "nine report cards" / "all ✓" over empty | **F** | count the array; empty renders "none yet" |
| B-054 | field trace: 0 mismatches | **✓** | none |
| B-055 | reliability gate guards 1 of 10 | **B** | emitter-side propagation |
| B-056 | stage vocabulary mismatch | **F** | derive filters from the data's own values |
| B-057 | portfolio "+£650" over empty | **F** | delete the literal |
| B-058 | build-queue chips not clickable | **F** | bind to the filter |
| B-059 | Allocation: `L.alloc` unused | **F** | render the live key |
| B-060 | 4 absent capabilities | **B** | four build orders |
| B-061 | refresh loses the page | **F** | `LS72` + hash route |
| B-062 | remedy branch | **✓** | none — verified live |
| B-063 | 17 clauses vs 51 vault sections | **B** | vault emitter |
| B-064 | graph 12 edges of 1080 | **B** | with B-063 |
| B-065 | depth clamped in the list | **F** | delete `Math.min(KLV,1)` |
| B-066 | depth grades 1 field of 4 | **W** | 51 strings, to be written after B-063 is ruled |

### Counts

- **F — build now:** 29
- **H — honesty fix now:** 5
- **B — build order:** 24
- **R — ruling:** 5
- **W — writing:** 2
- **✓ — not a defect:** 2

*(B-033 is a parent with no separate fix. Several entries carry two classes; the
count above assigns each to its primary.)*

---

## Implementation order (highest harm first, lowest risk first within a tier)

**Tier 1 — fabricated values a decision could be made on.** B-034/B-006, B-057,
B-041-literal, B-007, B-049, B-029, B-050, B-045.
**Tier 2 — wrong binds.** B-018, B-043, B-039, B-059, B-056.
**Tier 3 — dead/broken controls.** B-016, B-019, B-020, B-026, B-011, B-058, B-065.
**Tier 4 — honesty and hygiene.** B-008, B-009, B-010, B-030, B-031, B-047,
B-053, B-023, B-024, B-028, B-051, B-003.
**Tier 5 — state and layout.** B-061, B-022, B-048.

Gates run after each tier. A tier that moves the sweep count the wrong way is
reverted before the next begins.
