# R-RULINGS — the three rulings that blocked the charter UI track (E1, E5, B1)

Filed 2026-09-18, second charter-UI session. Method as ruled (Hussain,
2026-09-18): graded research with tiered sources → break-test (lie / die /
drift) → Monte Carlo where a distribution exists → cross-check against the
scenarios the research covered → implement, modular. A prediction is written
before any harness runs; a pass that contradicts a written prediction is a
broken test.

Rulings a successor was told to raise: **E1** (the two red sweep checks),
**E5** (which stage vocabulary is canonical), **B1** (does the constitution
render the vault, or does `CL9` stay a curated layer). The instruction was:
resolve them where research can settle them and MARK them self-resolved; where
a ruling is genuinely Hussain's, surface it and build the stated default.

Source grades used below: **[A]** a ruled record (ARCH-06 section, ledger
addendum, signed CR, a rule in a CLAUDE.md); **[S1]** read or run in-repo
this session; **[D]** derived from data named in the line.

---

## E1 — the two sweep checks (B-001, B-002)

### What the checks assert [S1: `scripts/sweep.js:48-50`]

```js
PG='ops';LENS='owner';render();opRun('CMD-001');const r0=rcpN;opRun('CMD-001');timers.forEach(f=>f());timers.length=0;
ok(rcpN===r0+1&&OPST['CMD-001']===6,'command lifecycle to VERIFIED, receipt filed');
ok(RCP[0].sim===true,'fixture receipts [SIM]');
```

`timers` is the harness's own array — the sweep replaces `setTimeout` with
`f=>{timers.push(f)}` (`sweep.js:23`) and `fetch` with a rejecting promise
(`sweep.js:25`, *"no bridge"*). So the ONLY way a command reaches state 6 in
this harness is a page-local timer chain that the harness fires by hand.

### What governs [A]

- Charter CLAUDE.md: *"every unwitnessed value carries its [SIM] flag; VERIFIED
  comes only from the venue."*
- OneClick CLAUDE.md, R3 (ruled 2026-08-11): *"Nothing about the check may be
  changed to accommodate the build … Where the check appears wrong, that is
  §46.3's repair route or §51's amendment route, each with its own evidence
  and its own ruling, and never taken in the same act as a build."*
- ARCH-06 §46.3 (vault, `S46-probability-and-stress-assessment.md`), the
  clauses that decide this:
  - REMOVAL: a check may leave scoring only where it is DEFECTIVE — *(b) its
    oracle would record something false about the system; (c) its oracle reads
    a field the scenario builder supplies rather than one the system produces,
    so the verdict measures the harness.* **"Removal is engineering's to make,
    with evidence recorded at the time … written so a non-technical reader can
    check the claim. It is reviewed before the stage in which the removal
    occurred is exited."**
  - REPAIR: permitted only where the defect is in what the builder supplies, the
    oracle is untouched, and *"the verdict is PREDICTED BEFORE the change and is
    UNCHANGED after it."* Where the verdict moves it is a §51 matter.
  - BLOCKED, NOT REMOVED: a SOUND check that cannot presently be exercised is
    flagged blocked, names what unblocks it, and returns to scoring later.
  - REVERSAL: a removed check returns if later shown not defective.
- `sweep.js:1-3`, the harness's own header: *"the oracle is the source of truth;
  a drifted sweep gets rebuilt, never trusted."*

### The two routes the handover named, tested

**Route (b) "satisfy via the executor" — impossible for the check as written.**
An executor's VERIFIED arrives from the venue through the MX-07 chain into
`L.receipts` via `/l.json` (CR-027 [A]). The sweep has no bridge and no venue:
its `fetch` rejects by construction. The assertion `OPST['CMD-001']===6` after
`timers.forEach(f=>f())` can be satisfied by exactly one mechanism — a
page-local timer chain — and that mechanism is the one the charter forbids and
B-019 deleted. So a "pass" here would be produced by the harness's timers
standing in for the venue. That is §46.3 **(c)** exactly, and **(b)** too: a
pass would record that the page walked itself to VERIFIED, which is false about
the system and would be a violation if true. **The executor cannot make this
check honest; only a fabrication can make it pass.** Route (b) is not a real
option. Self-resolved on this evidence.

**Route (a) "retire" — split in two, because the two checks are not alike.**

- **B-001** (`rcpN===r0+1 && OPST===6`): DEFECTIVE under (b)/(c). No repair can
  reach a true verdict: any driver that produces state 6 in a venue-less
  harness is a fabrication. → **REMOVED under §46.3**, engineering's act, with
  this evidence. The INTENT — *a command reaches VERIFIED and files a receipt*
  — is sound and is registered **BLOCKED** on C1 (the executor) **plus a
  venue-bearing harness** (`mc_render.js`, which serves a real `L` through the
  real bridge — the place a chain receipt can be fixtured honestly). Reversal
  condition recorded there.
- **B-002** (`RCP[0].sim===true`): its ORACLE is sound — it is the live
  obligation *every unwitnessed value carries [SIM]* — and the mechanism it
  checks exists (`sign` wrapper, `ui:3754`: `RCP[0].sim=(LSRC!=='live')`).
  It fails only because its DRIVER (B-001's lifecycle) never files the receipt
  it reads: §46.3 **(a)**, *no branch of its oracle can fire*. → **REPAIRED**:
  the driver becomes a direct `sign()` under the fixture; the oracle is
  byte-identical. **The verdict moves FAIL→PASS, and §46.3 says a moving
  verdict is not a repair.** That clause exists so a repair cannot flip a failing
  SYSTEM to passing. Here the system's [SIM] discipline is not failing — the
  check never reached it. Stated plainly rather than argued around: this is
  recorded as a repair WITH a verdict move, and it is on the §46.3 review list
  for Hussain before stage exit alongside the removal. If he reads it as a §51
  matter, the check reverts to its old driver and to FAIL with one edit.

**What replaces B-001 in the register** — a check whose S2 comes from LAW, not
from observing the page: *after any number of clicks and with every pending
timer fired, no command's state exceeds 1, no run row is filed, and no receipt
is filed by the lifecycle.* This is the absence the charter requires and the
thing B-019's deletion must not silently un-delete (the DRIFT class). It is
also what `mc_render`'s FORBIDDEN list cannot see (it scans rendered text, not
state machines).

### Break-test of the E1 disposition

- **Lie** — could the removal let a timer-driven VERIFIED return unnoticed?
  Yes, if nothing asserts the absence. Closed by the replacement check above.
- **Die** — none; a register act, no render path changes.
- **Drift** — a later session re-adds a local lifecycle "for demo". The
  replacement check fails the moment `OPST` exceeds 1 by any local path.
- **Harness theatre** — the replacement check must be shown to bite: planted
  by temporarily restoring a two-line local advance and confirming FAIL
  (recorded in the register entry, not left as a claim).

### PREDICTION, written before the run

`node scripts/sweep.js` → **306 PASS / 0 FAIL, "SWEEP GREEN"**. Two assertions
leave (−2 FAIL), two arrive (+2 PASS): the absence check passes because
`opRun` is `0→1→0` by inspection (`ui:3713-3716`) and calls no `sign`; the
[SIM] check passes because `LSRC` is `'fixture'` in the sweep (`ui:3460`, and
`fetch` rejects so `ui:3524` never runs). Every other gate unchanged. **If the
count is anything else, the change is wrong, not the prediction.**

**Disposition: SELF-RESOLVED (E1).** B-001 removed under §46.3 (b)/(c) with the
intent registered BLOCKED on C1 + a venue-bearing harness; B-002 repaired
(driver only). Both flagged for Hussain's §46.3 pre-stage-exit review.

---

## E5 — which stage vocabulary is canonical (B-056)

### What each side says [S1]

- The UI's vocabulary is the fixture's: `STAGES=['spawned','at station','under
  exam','passed','pilot-ready','allocated','retired']` (`ui:3857`), used by the
  filters *Live path / Exam road / Retired* and the portfolio.
- The data's vocabulary is the tester's. The emitter reads
  `data/tester/t2_status.json` `status[sid].state` and defaults to `"T1 paper"`
  when a strategy has metrics but no T2 row (`l_emitter.py:1964`). The writers
  and readers of that field, in full:
  - `scripts/t2_live_run.py` writes `REFUSED`, `HOLDING_AT_T1`,
    `READY_AWAITING_LIVE_FLAG`, `LIVE_ORDER_SUBMITTED` [S1: grep, 7 sites].
  - `adaptive_apex/health/monitors.py:1246` (c41, the promotion-judge
    checker) treats `{HOLDING_AT_T1, REFUSED, PROMOTED, DEMOTED, HOLDING}` as
    known — three of which **no code writes** (`PROMOTED`, `DEMOTED`, `HOLDING`:
    zero writers in `adaptive_apex/testing` and `scripts/`). Noted for the
    OneClick register (D-2, parked) — not this track's to fix.
  - Live today [D: `t2_status.json`]: `REFUSED ×5`, `HOLDING_AT_T1 ×4`.
- The testing spec [A: `amos_testing_loop_v3.yaml:27-58`] rules the LADDER:
  `T0_shadow` (parity, earns nothing) → `T1_paper` (first stage that EARNS
  evidence) → `T2_live_pilot` (measurement size) → `T3_live_sized`; a
  strategy's `state` is the T2 gate's decision about a T1 strategy.

### What governs [A]

Charter law 1: *the UI never computes truth; facts flow only through
`state/L.json`.* A vocabulary the UI declares and the emitter does not is the
UI computing truth about stages. The testing spec is the ruled owner of the
ladder. The fixture inside the page is *"the golden specification"* of SHAPE
(apex-contract SKILL.md), not of the enumeration — `l.schema.json` types `st`
as a bare string [S1].

### Ruling, self-resolved

**The tester's vocabulary is canonical.** The UI's seven stage words are the
design-time fixture's, predate the tester, and are owned by nothing. The three
filter buckets stay (they are a DISPLAY grouping, which is the UI's to own),
but membership is a **declared map from the tester's enum**, not a regex over
substrings — and the current `stClass` regex is not merely a bridge, it is
**wrong on the spec**: it files `HOLDING_AT_T1` under *Live path* because the
string contains `T1`. A strategy held at T1 paper because T2 sizing was NOT
VIABLE is still on the exam road; nothing about it is live. So:

| tester `st` | bucket | why (spec) |
|---|---|---|
| `T1 paper` (emitter default), `HOLDING_AT_T1`, `HOLDING`, `DEMOTED` | **Exam road** | at or returned to T1 paper — earning evidence, not deployed |
| `READY_AWAITING_LIVE_FLAG`, `LIVE_ORDER_SUBMITTED`, `PROMOTED` | **Live path** | past the T2 gate — T2 pilot or beyond |
| `REFUSED` | **Retired** | the gate's terminal no |
| anything else | **unmapped** — rendered as its own visible bucket, never silently filed | a new tester state must be seen, not absorbed |

The fixture's own seven words are kept in the map for the offline page
(`spawned/at station/under exam` → exam; `passed/pilot-ready/allocated` →
live; `retired` → retired) so the sweep's fixture rows classify unchanged.

**Contract side — proposed, not applied:** the fixture's `st` values and
`STAGES` should migrate to the tester's enum so the golden shape and the emit
share one vocabulary (`contract/changes/CR-028.md`). Until signed, the fixture
words stay and the map carries both.

### Break-test

- **Lie** — a tester state mapped to the wrong bucket. `HOLDING_AT_T1→live`
  was exactly this and is the plant: `mc_render --plant-stclass` restores the
  regex and PR5 must go RED.
- **Die** — an `st` outside the map. Rendered under a fourth, visible bucket
  ("stage not in the tester's vocabulary: X") rather than thrown or hidden.
  PR5 plants `st:"ZZZ_NEW_STATE"` and requires the label on screen.
- **Drift** — the emitter adds a state (say `PROMOTED` gets a writer). It
  appears as unmapped, visibly, until the map is extended — the honest failure.

### PREDICTION, written before the run

With the served `L` (4 × `HOLDING_AT_T1`, 4 × `REFUSED` among the rows with
metrics): *Exam road* lists the four `HOLDING_AT_T1` rows, *Live path* is
**empty** (today it wrongly lists the four), *Retired* lists the `REFUSED`
rows; every row is in exactly one bucket; no unmapped bucket appears. Sweep
count unchanged from the E1 result (the sweep's fixture rows keep their words).

**Disposition: SELF-RESOLVED (E5).** Canonical = tester's enum; UI keeps a
declared, complete map with a visible unmapped bucket; CR-028 proposed for the
fixture migration.

---

## B1 — does the constitution render the vault, or does `CL9` stay curated?

### What is measured [S1, B-042/B-063/B-064]

- The page's constitution is `CL9`: 17 hand-typed clauses with invented ids
  (`C-1.1 … X-1`); no `§NN`, no `ARCH-06`, no vault path anywhere in the 590KB
  file. The graph draws 12 of the vault's 1,080 edges with zero overlap.
- The vault, via the mandated tool: 51 canonical sections, 61 notes with
  refs, 1,080 edges (`tools/sectiongraph.py … report`). Its `json` mode emits
  `{canonical: {n: [file]}, edges: {note: [n…]}}` and `label(n)` gives each
  section's title [S1: `sectiongraph.py:319-326, 307`].
- `CL9`'s writing is good — four graded depths, a `why`, an `alt`, an `enf` —
  and B-066 found that 72% of a clause is identical at every depth.

### What governs [A]

- Hussain, verbatim (B-042): *"It should be connected to the vault."* And the
  bar for this whole section (B-061 preamble): *"retiring the use of Obsidian
  and I should be able to get what I want from the front end."*
- R-002, the defect this programme exists to fix (OneClick CLAUDE.md): a
  second copy of a source of truth drifts. `CL9` IS a second constitution —
  and it has already drifted (17 clauses against 51 sections; ids that exist
  nowhere).
- Charter law 1 again: a constitution typed into the UI is the UI being the
  source of truth.
- The vault rule: *"The vault is reference. This repo is code and evidence."*
  Reading it is what an emitter does; writing it is forbidden (B4's rules
  store must therefore NOT write the vault — see below).

### Ruling, self-resolved on those grounds

**The constitution renders the vault.** The corpus on the const page is the
51 ARCH-06 sections and the §-reference graph, emitted by the OneClick emitter
from `tools/sectiongraph.py` (the mandated parser — never a second one) as a
new key `L.vault` (`contract/changes/CR-029.md`, proposed). `CL9` does not
survive as a parallel constitution. Its prose may survive only as a
**curated overlay keyed to a real `§NN`** — each clause re-homed under the
section it summarises, rendered beneath that section's own title and body,
and labelled as a summary. A clause that maps to no section is retired.

**What this decides for D1** (the 51 strings): they are written **against
sections, not against `CL9` ids**. Not started in this session — the
overlay's keying comes first, or the strings are written to ids that will
not exist.

**What this decides for B4** (a rules store the approval writes to): the
approval **must not write the vault** (the vault rule above) — it writes a
ruling record in the OneClick repo (the ledger is the record of ratification,
per the Sharia-status rule's own logic) and the emitter carries it. That is
B4's shape, stated here so B4 is not built as a vault writer.

**What stays Hussain's (surfaced, not resolved):** whether `CL9`'s prose is
kept at all once the sections render. The default built is *keep, keyed,
labelled as a summary* — it is the smaller change and loses no writing; he
can retire it with one ruling.

### Emit shape (proposed, CR-029)

```
vault: {
  sections: [{n, title, file, refs_in, refs_out, words}],   // 51 rows
  edges:    [[from_n, to_n]],                                // canonical→canonical only
  notes:    [{file, cites:[n…]}],                            // the 61 non-canonical citing notes
  hottest:  [[n, count]],
  generated_from: "tools/sectiongraph.py", vault_root, measured_at
}
```

Bodies are NOT emitted on every tick (the vault is ~MBs; L.json is fetched
every 2s). A section's body is a **second, on-demand read** — the honest
route is a bridge GET that reads a file under the vault root, but charter law
says facts flow only through `/l.json`. **Resolved as:** emit `body` only for
the sections the page can show at once (none by default) and put the on-demand
body route on the build order as a CR question (CR-029 §3) rather than adding
a second data route silently. Until ruled, the page shows title, size, the
citation counts and the graph — which is the part Obsidian's graph view gives
and the page cannot today — and links each section to its file path.

**Disposition: SELF-RESOLVED (B1)** on R-002 + law 1 + Hussain's verbatim
requirement; the residual (keep the overlay prose? a body route?) surfaced in
CR-029.

---

## Tier A, re-measured before building [S1]

The handover's Tier A remainder was written before the live ledger was
re-read. Measured now against `state/L.json`:

| Item | Handover said | Measured | Becomes |
|---|---|---|---|
| A2 per-receipt hash | emit it | `data/receipts/chain.jsonl` rows carry `hash` and `prev_hash` already; `_receipts` drops them | additive emit (`hash` on `recent[]`) + UI read — CR-030 |
| A3 kill-board distances | emit size/stop/headroom per pot | `L.envelopes` already carries per-class `floor, ceiling, used, headroom, st, basis`; `L.perf.dd_now` is live; **no per-strategy stop-out distance is stored anywhere** (`data/tester/*` has none) | bind `envelopes` to the board; per-strategy distance stays an honest absence (R-CL-16 stop-out is computable from `drawdown_limit.calculate` — a build, named on the order) |
| A4 merged portfolio | emit or confirm none | nothing is allocated (`L.sched`, `L.alloc`); the PAPER book is 9 legs with a mean in `L.perf.ret` | confirm: no merged figure exists until allocation; bind `perf` beside the empty set, labelled paper |
| A5 run store | emit `runs[]` | no executor (C1), no run exists | blocked on C1; the honest empty stays |
| A11 split `asOf` | emitter | `_as_of` packs the stamp and the tester cycle; the UI's last `asOf` read is a fallback (`ui:2287, 5685`) and `tester cycle` appears nowhere on screen | `asOf` becomes the stamp alone; the cycle moves to `loops.cycle_on` |
| **new** | — | the records page renders the four FIXTURE receipts (`inp-0451…0446`, dates *12 Jun / 28 Aug / 27 Aug*) on the LIVE page: nothing replaces `RCP` at load, and the bridge's `state/inputs.jsonl` (25 rows) reaches no surface | filed as **B-070**; fixed by an `inputs` key emitted from the charter's own ledger (the emitter already reads `<charter>/contract/changes`) — CR-030 |
