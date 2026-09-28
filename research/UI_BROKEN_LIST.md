# UI BROKEN LIST — the open defect register for `ui/apex_v107.html`

**Opened 2026-09-18.** Append-only. Correct in place by striking the wrong
text and appending a dated note — never rewrite an entry wholesale.

Every entry carries its **basis** at the moment of writing (R1): `MEASURED`
with the command that produced it, or `CARRIED` from a ledger addendum and
**not yet re-verified this session**. A carried item is a lead, not a finding.

Scope: the charter repo at `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter`.
The UI is `ui/apex_v107.html`, served by `bridge/serve.py` on 127.0.0.1:8787.
Charter law that bounds any fix: the UI never computes truth (facts flow
`state/L.json` → `GET /l.json`); `ui/` and `contract/` are not edited during an
implementation task; `VERIFIED` comes only from the venue.

---

## Baseline measured 2026-09-18

| Check | Result |
|---|---|
| `python scripts/check_contract.py` | **GREEN** — 58 live keys, matches contract 1.10.0, replay deterministic (25 rows) |
| `node scripts/sweep.js` | **RED — 2 failures** |
| emitted ledger keys | 59 in `state/L.json` |
| keys read by the UI as `L.<key>` | 56 |

---

## B-001 — sweep RED: `command lifecycle to VERIFIED, receipt filed`

**Basis: MEASURED** — `node scripts/sweep.js`, assertion at `scripts/sweep.js:49`.

The check drives `opRun('CMD-001')`, fires the pending timers, then asserts
`rcpN === r0+1 && OPST['CMD-001'] === 6` — i.e. the command walked itself to
state 6 (VERIFIED) locally and filed a receipt.

**The check cannot pass, and should not.** ~~`OPST[...]` is assigned exactly one
value anywhere in the 590KB page: `OPST[c.id]=0`. There is no code path to 6.
That path was deleted deliberately~~ — addendum 285: *"the fake queued→applied→
verified theatre is dead"* — and its absence is required by the charter's own
obligation, **"VERIFIED comes only from the venue."** A timer-driven local
advance to VERIFIED is precisely the lie the charter forbids.

*Dated correction, 2026-09-18 (same day):* the struck sentence is **wrong on
mechanism**, and the error was mine — a grep for `OPST[...] = <digit>` matched
only the initialiser and missed `opSet(id,st){OPST[id]=st;...}`. **The path to 6
was not deleted. It still exists and is unreachable**, which is a different
defect with a different fix — see [B-019]. The conclusion the entry draws (a
stale check encoding behaviour the system no longer performs) is unchanged and
now has stronger evidence: the lifecycle is provably unreachable by click.

So this is most likely a **stale check encoding deleted behaviour**, not a UI
regression. Confirming that is a separate act from fixing it: under R3 a build
and a change-to-the-check carry different evidence and different rulings, and
are never taken together.

**Status: OPEN — disposition not ruled.** Routes are (a) build item 13 (the ops
executor) so VERIFIED arrives on a real venue receipt, or (b) retire/rewrite the
assertion as a contract change with the finding recorded. Not mine to pick.

## B-002 — sweep RED: `fixture receipts [SIM]`

**Basis: MEASURED** — `node scripts/sweep.js`, assertion at `scripts/sweep.js:50`.

`ok(RCP[0].sim === true, ...)` — asserts the first receipt in the run room
carries the `[SIM]` flag. Same code block and same `opRun('CMD-001')` sequence
as B-001; it fails for the same reason the lifecycle no longer advances.

**Status: OPEN.** Almost certainly resolves with B-001 and should be ruled
together with it. Note the underlying obligation is still live and still right:
*"every unwitnessed value carries its [SIM] flag."* The flag is not the defect —
the dead fixture path that was supposed to produce the receipt is.

## B-003 — `L.alive` is emitted and nothing renders it

**Basis: MEASURED** — key-binding sweep over all 59 emitted keys against the UI
source; then `grep -oE ".{70}\balive\b.{70}" ui/apex_v107.html` → **zero
occurrences**. The word does not appear in the page at all.

`alive` is one of the 58 keys `check_contract.py` reports as live, so the
contract check passes while the value reaches no surface. A reader of the page
cannot learn what it says.

**Status: OPEN.** This is the B4/B5 orphan bind that addendum 286 listed as
remaining, now confirmed by measurement rather than carried.

## B-004 — two of `L.alive`'s three fields are placeholder strings

**Basis: MEASURED** — read of `state/L.json`:

```
alive.deadline : "5 min — 'AMOS Health Watcher' scheduled task; H76 data-freshness live"
alive.median   : "not reporting — cadence history not yet stored"
alive.worst    : "not reporting — cadence history not yet stored"
```

Distinct from B-003 and needs its own fix: binding the key to a surface would
render two honest not-reporting strings. The absence is declared rather than
faked — which is correct behaviour, not a lie — but the cadence history it needs
does not exist yet.

**Status: OPEN.** Fixing B-003 alone yields a surface that says "not reporting"
twice. Whether that is acceptable as an interim is a call, not a given.

## B-005 — `check_contract.py` is not idempotent; a second run flips INVARIANTS RED

**Basis: MEASURED** — ran `python scripts/check_contract.py` twice this session
with no intervening emit. First run: `INVARIANTS GREEN`. Second run:

```
INVARIANTS RED - 1 identity violation(s):
  P1-seq-monotonic: the emit's seq did not advance on the previous seen emit
  — a replayed or stuck emitter
```

The checker writes its own state (`state/invariant_last_seq.txt`,
`state/emit_seq.txt` both show modified in `git status`), so re-running it
without a fresh emit trips its own monotonicity invariant.

**This may be correct behaviour** — a stuck emitter is exactly what P1 exists to
catch, and nothing emitted between the two runs. But the charter tells every
session to end with this command, and a command that goes RED on its second
consecutive run is a trap: it will be read as a regression by whoever runs it
twice. Needs a ruling on which reading is intended.

**Status: OPEN — classification unresolved** (genuine invariant vs. non-idempotent
check). Not a UI defect either way; a checker-ergonomics defect.

---

## Carried from the ledger — NOT re-verified this session

Leads only. Each needs its own measurement before it earns a B-number. Source:
`MILESTONE_LEDGER.md` addenda 284 and 286 (OneClick repo).

| Lead | Source | Note |
|---|---|---|
| Item 13 — ops executor | add. 286 "REMAINING" | deferred as *"a large build to pick up fresh"*; owns B-001/B-002 |
| Item 15 — paper routing | add. 286 | **PAPER-mode only**; real-money routing stays behind the authority gate — governance, not an implementation call |
| B3 — crew narrative rebind | add. 286 | |
| C12 — real price series | add. 286 | |
| G-10 compliance fields orphaned | add. 284 | *"emitted, bound by no surface, while the sharia panel still claims 'no dossier store'"* — the bare words `held`/`purification`/`dossiers` DO appear in the page now, so this may be partly closed; the loose grep cannot tell a bind from a caption. Needs the precise check. |
| Audit coverage gap | add. 284 | 60-element cap left **42 of trade's 102 controls unclicked**; parts 9, const 2. Unclicked is not the same as working. |

---

## Entries added after 2026-09-18 go below this line

### Added 2026-09-18 — found by driving the live page in Chromium (Playwright)

Method: bridge started (`python bridge/serve.py`), page loaded at
`http://127.0.0.1:8787/` in headless chromium 1243 via Playwright 1.63.0,
landing view screenshotted at 1920x1080, DOM walked by text node. **Zero
console errors on load.** These three are visible on the landing page and no
existing check catches any of them.

## B-006 — the goal bar renders 13% while its own ledger says 0%

**Basis: MEASURED** — rendered DOM:

```html
<div class="sub">13% of the road to £100k · <u ...>about 0 months at this
pace</u> · next milestone: first verdicts Sep 16</div>
```

against `state/L.json`:

```
money = {"total": 0, "goal": 100000, "month": 0, "pace": 0}
```

`0 / 100000 = 0%`. The page says **13%**. The string "13" appears nowhere in
`L.money`, and the figure is not the milestone fraction either — `goal.milestones`
is 5 of 5 ratified, i.e. 100%, not 13%. **Source not yet traced.**

This is a **charter law 2 violation on its face** — *"The UI never computes
truth: facts flow only through state/L.json → GET /l.json"* — and it is exactly
the trace property the MC harness was built to enforce (addendum 285: *"every
output scalar traces to an input or declared constant — the deep-lie catch"*).
A scalar on the landing page traces to no input.

~~**Status: OPEN.** Trace the 13% to its source before proposing any fix; the fix
depends on whether it is a wrong-field bind (addendum 285 found one of those) or
a UI-side computation.~~

*Dated completion, 2026-09-18 (same day): **SOURCE TRACED.*** It is neither of
the two guesses above — it is a **hardcoded literal in the arithmetic**:

```js
function etaMath(){const need=100000-13420; ...}
function dialDet(){ ... const need=100000-13420; ...}
```

`13420` is the **embedded fixture's** balance — `money:{total:13420,goal:100000,
month:980,pace:18}` in the in-file `const L`. The bridge overrides `L.money` to
`{total:0,...}`, but `etaMath` and `dialDet` never read `L.money`; they carry the
fixture number inside the expression. 13420 / 100000 = 13.42% → the rendered
**13%**.

So the landing page reports £13,420 of progress toward £100k that does not
exist, and every projection built on it — months remaining, *"each extra £100/
month removes ≈N months"* — is computed from that number. It is a UI-side
computation **over a fixture constant**, which is worse than either guess.
See [B-034]; fix them together.

## B-007 — a verdict date is asserted where the ledger says none exists

**Basis: MEASURED** — same `<div class="sub">` renders `next milestone: first
verdicts Sep 16`, and the KPI tile renders `NEXT VERDICTS / Sep 16 / 41 maturing
· channel scoring begins`. The ledger says:

```
verdicts.due = "none scheduled — no verdict-maturation store exists yet
                (backend_map: due/maturation tracking not found)"
```

The page states a specific date where its own source states that no store exists
to hold one. **The date is also two days in the past** — today is 2026-09-18.

Compare C11 in addendum 286, which was ruled correct precisely for *not* doing
this: *"matured-verdicts stays an honest gate: nothing has been promoted, so no
verdict has matured — correct, not a gap."* The same absence is being rendered
honestly in one place and as a date in another.

**Status: OPEN.** Highest-severity of the three: it is a fabricated value on the
landing page, the class the charter exists to prevent.

## B-008 — "WIP cap holding" and "WIP saturated" on the same screen, from the same key

**Basis: MEASURED** — rendered DOM, both visible in one viewport:

```html
<b>335 of 8</b> ... <span>WIP cap holding</span>
<div class="f">... <b>WIP saturated:</b> 335 of 8 work orders open — the cap
is holding, so nothing new starts until one closes.</div>
```

`L.wip = {"cap": 8, "open": 335}`. Both lines read the same key and reach
opposite words. 335 open against a cap of 8 is saturation; the KPI tile calls it
"holding".

Lower severity than B-006/B-007 — the *number* is honest in both places — but it
is the A2 indicator-layer defect class returning: addendum 286 built hc()/hcw()
so *"a green light can no longer outlive a red state."* This is a caption
outliving the state it describes.

**Status: OPEN.**

### Added 2026-09-18 — Hussain's walkthrough, each item verified in Chromium

Hussain named these from his own use of the page. Each was then checked against
the live DOM and the UI source; **all confirmed**, and two of them turned out to
be wider than reported. Method as above (bridge + Playwright, headless chromium).

## B-009 — the masthead date and the greeting disagree by fifteen days

**Basis: MEASURED** — rendered on every page, two lines apart:

```
THURSDAY, 3 SEPTEMBER 2026 · PAPER EDITION · Nº 8 RECEIPTS ON FILE ...
Good afternoon, Hussain — Fri 18 September.
```

Today is Friday 2026-09-18. Root cause is in the ledger value, which carries
**two dates in one string**:

```
asOf = "Fri 18 Sep, 14:30 · tester cycle 2026-09-03"
```

The masthead renders the *tester cycle* date; the greeting renders the head of
the same string. One key, two dates, two consumers, each picking a different one.

**Status: OPEN.** The fix is upstream — `asOf` should not carry two dates — so
this is an emitter change, not a UI one.

## B-010 — the greeting hardcodes the month suffix and only works in September

**Basis: MEASURED** — `ui/apex_v107.html`, `vOwner()`:

```js
<div class="greet">${greet()}, Hussain — ${L.asOf.split(',')[0]}tember.</div>
```

`L.asOf.split(',')[0]` yields `"Fri 18 Sep"`; the literal `"tember."` is then
concatenated to make `"Fri 18 September."` **In October this renders
"Fri 18 Octtember."** — and in every month but September it is wrong.

Same class as the raw uninterpolated template chip found in addendum 284: a
string assembled by hand where a formatter belongs. Nothing catches it, because
the sweep's fake DOM never reads the greeting and the month happens to be right.

**Status: OPEN.** Latent until 1 October 2026 — then visible on every page.

## B-011 — every KPI tile on the landing page is inert

**Basis: MEASURED** — walked each tile's label to its ancestors, five levels:

```
label            onclick   cursor   tabindex  role
In the book      NONE      auto     null      null
Status           NONE      auto     null      null
Next verdicts    NONE      auto     null      null
Work orders      NONE      auto     null      null
Receipts         NONE      auto     null      null
```

Hussain reported **Work orders** and **Receipts**. It is in fact **all five**.
None has a handler, none shows a pointer cursor, and none is keyboard reachable
(no `tabindex`, no `role`) — so they fail as controls and as accessible targets
at the same time.

These are the page's headline numbers: 335 open work orders, 8 receipts. Each
names a register that exists and is reachable elsewhere in the app, so the
destination is not the missing part — the binding is.

**Status: OPEN.** Scope corrected upward from 2 tiles to 5.

## B-012 — two of the three "Everything else" rows are toast stubs

**Basis: MEASURED** — rendered handlers under `EVERYTHING ELSE — ONE TAP DEEP`:

```
"Why not real money yet?" -> moment('Opens the route page in the full build')
"What changed"            -> moment('Opens the changes page in the full build')
"System state"            -> pk(event,'status')          <- real
```

Two of three announce their own absence to the user in the words *"in the full
build"*. The third is genuine. The section header promises "one tap deep"; two
of its three taps are one tap into a toast.

**Status: OPEN.**

## B-013 — the crew health status is a hardcoded literal table

**Basis: MEASURED** — `ui/apex_v107.html`:

```js
const PROBES={
 LO:[['alive','up','beat on time'],['ready','up','budget + fresh data'],['correct','up','screens re-verified']],
 MA:[['alive','up','beat on time'],['ready','up','regime read fresh'],['correct','up','exam integrity checked']],
 PR:[['alive','up','beat on time'],['ready','up','venue link good'],['correct','wa','1 cost family at 1.3x - fix Fri']]};
```

Every state is a string literal. Nothing reads `L`. The single warning carries a
**hardcoded weekday** — `"fix Fri"` — and a hardcoded magnitude, `1.3x`. The
page renders these as `alive ✓ ready ✓ correct ✓` beside every crew.

This is the A2 defect class that addendum 286 recorded as closed: *"all 18
hardcoded health chips+colours now derived from data via hc()/hcw(); a green
light can no longer outlive a red state."* **It missed these.** A green tick
here outlives any state whatsoever, because it is not connected to one.

It also explains the shape of [B-003]: `L.alive` reaches no surface, yet the
crew page shows `alive ✓` for every crew. The tick is not reading the key.

Note the table has no `HE` row although HE (the supervisor) is rendered on the
page with probes of its own.

**Status: OPEN — highest-severity of Hussain's list.** A health indicator that
cannot go red is worse than no indicator.

## B-014 — 26 of the crew page's 43 controls are toast stubs

**Basis: MEASURED** — `nav('crew')`, then every `[onclick]` collected: **43
controls, 26 of them `moment(...)` calls**, i.e. 60%. The two repeated bodies:

```
moment('Check ran in the sandbox - pass · nothing real was touched')
moment('Read-only - look at everything, change nothing')
```

plus per-crew shadow blurbs. Distinct from B-013: that is the status *data*,
this is the page's *interaction surface*.

**Status: OPEN.**

## B-015 — the drift section is not connected to the vault

**Basis: MEASURED** — `L.drift.chain` is six rows whose clause ids are local
inventions and whose targets are all OneClick repo paths:

```
C-1.1 envelopes   -> adaptive_apex/execution/cost_registry.py
C-1.2 orders      -> adaptive_apex/execution/cost_registry.py
C-2.1 compliance  -> adaptive_apex/runtime/pipeline.py
C-3.1 money       -> adaptive_apex/execution/cost_registry.py
C-3.2 changes     -> MILESTONE_LEDGER.md
C-3.3 gaps        -> adaptive_apex/execution/cost_registry.py
```

No `C-x.y` clause id exists anywhere in the vault at `~/Documents/AMOS-vault/`,
and **no emitter reads the vault at all** — grepping `src/`, `scripts/` and
`bridge/` for a vault path returns only CSS class names (`.vault{display:grid…}`)
and prose, never a read.

The section's own header asks **"DOES THE MACHINE STILL MATCH ITS OWN
CONSTITUTION?"** The constitution is ARCH-06, which lives in the vault and is
cited as §NN. The drift walk never opens it. It reports **"6/6 chains
complete · Implementation: Every rule in force has a repo artefact behind it"** —
a total claim over six self-selected rows, three of which point at the same file.

**Status: OPEN.** Hussain's diagnosis confirmed exactly. The fix needs a ruling
on what the authority is — `tools/sectiongraph.py` already parses the vault's
§-reference graph and is the mandated tool for exactly this kind of question, so
the machinery to do it honestly exists.

## B-016 — "Do it first" resolves to a navigation or a toast, never a resolution

**Basis: MEASURED** — `ui/apex_v107.html`:

```js
function necessity(){if(HB_missed())return {t:'A part missed its heartbeat',go:"nav('home')",cost:'open now'};
 if(GIX===0)return {t:'One decision is blocking the paperwork',go:"gDo()",cost:'2 min'};return null;}
```

The button's handler is `${nec.go}` — so it is one of exactly two things:

- `nav('home')` — navigation, not a resolution. A part missed its heartbeat and
  the offered remedy is to look at the landing page.
- `gDo()` — which *does* act: `sign(g.do)` posts a real row, `GIX++`, re-render.
  Then it ends in `moment('Done · signed '+id+' · +2 evidence points')`.

~~So the button is **not** an empty stub — `gDo()` writes.~~ But **"+2 evidence
points" is an invented score**: it appears in no ledger key and nothing consumes
it. And the heartbeat branch, the one that fires when something is actually
wrong, does nothing but navigate.

~~**Status: OPEN.** Corrects Hussain's reading in one direction (the button is not
wholly a stub) and confirms it in another (its failure branch resolves nothing,
and its success branch invents a number).~~

*Dated correction, 2026-09-18 (same day):* the struck claims are **wrong, and
Hussain's original reading was right**. `gDo()` does not write — it **throws**.
Measured in the live page:

```
L.tasks.length = 0 ; GIX = 0
necessity() -> {"t":"One decision is blocking the paperwork","go":"gDo()","cost":"2 min"}
gDo()       -> THREW: Cannot read properties of undefined (reading 'do')
```

`gDo()` opens `const g=L.tasks[GIX]` and `L.tasks` is an empty array, so `g` is
`undefined` and `sign(g.do)` throws before anything is signed. The `necessity()`
branch that routes to `gDo()` is the one selected under the current ledger, so
this is the live path, not a corner. See [B-026].

I reached the wrong conclusion by reading `gDo()`'s body and not checking the
data it opens — the same mistake in kind as the B-001 correction. **Status:
OPEN — "Do it first" is a stub after all, and additionally a crash.**

## B-017 — the desk panel opens, but ends in popovers rather than a resolution

**Basis: MEASURED + Hussain's design ruling.**

Measured: `panelTog()` works — `EXPANDR[PG]=!EXPANDR[PG];render()`. The panel's
*content is real*: goal contract GC-5, the five ratified milestones read from
`L.goal.milestones`, three transitions, the desk question, and the eight-chapter
syllabus. With it open the page carries 37 controls, of which only 2 are
`moment()` stubs (the B-012 pair) and 5 are popover-only (`pk`/`spk`).

So the panel is not stubbed. **Hussain's ruling is about its shape:** it should
"lead to a resolve rather than fancy pop-ups with stubs" — at present it is a
long scroll that terminates in popovers and chapter links rather than in an
action that closes the thing it raised.

**Status: OPEN — design ruling, Hussain's to specify.** Recorded here as stated;
the target shape is not mine to choose. Note it interacts with B-016: the desk
question is the same "one decision blocking the paperwork" that `gDo()` signs.

### Added 2026-09-18 — the run room (`nav('ops')`), Hussain's walkthrough

All four items confirmed. One of them is materially different from the reported
symptom, and one of them corrects [B-001]'s stated mechanism. Method as above.

## B-018 — the run history is bound to runbooks and work orders, not to runs

**Basis: MEASURED** — `nav('ops')`, then read `RUNS` out of the live page.
Hussain reported the run history as blank. It is not blank; it is **full of the
wrong records**. `#oph` has 5 children and `RUNS.length === 6`:

```json
[{"id":"runbook","c":"No new spawns this batch","o":"documented",
  "d":"Envelope blank or exhausted; targeting table empty; data gate backlog","sim":false},
 {"id":"runbook","c":"Pass rate collapsed","o":"documented", ...},
 {"id":"runbook","c":"Everything passing (too good)","o":"documented", ...},
 {"id":"WO-2026-09-09-0003","c":"Screen-on-touch gate","o":"OPEN", ...},
 {"id":"WO-2026-09-05-0004","c":"Simplicity gate & decomposition","o":"OPEN", ...},
 {"id":"WO-2026-09-13-0005","c":"T0 parity runner","o":"OPEN", ...}]
```

**Zero of the six are runs.** Three are runbooks, three are work orders. So the
symptom and the diagnosis agree after all: the section contains no run history
whatsoever — it is blank *of runs*, while looking populated.

The binding is wrong field by field. `opHist()` renders `r.o + ' · ' + r.d`,
i.e. outcome then duration. It receives `"documented"` and `"OPEN"` where an
outcome belongs, and a **cause sentence** where a duration belongs:

```
runbook · Pass rate collapsed
documented · Deflation hurdle rose (many trials in one cluster); screens pointing a...
```

The in-file fixture `RUNS` (`run-0841 Daily screen · verified ✓ · 38 s`, four
rows, all `sim:true`) is overwritten at load. Note the replacements carry
**`sim:false`**, so none wears a `[SIM]` badge — six records that are not runs
are presented as witnessed run history.

This is the same wrong-field-bind class as addendum 285's *"it was misreading the
GROUP-B COUNT as the dossier queue"*, and as [B-006].

**Status: OPEN.** Severity above the rest of the run-room set: it is not an
absence, it is a misattribution wearing a real-data badge.

## B-019 — the command lifecycle cannot leave idle; its execution branch is dead code

**Basis: MEASURED** — clicked `CMD-001` twice through the live page and read the
state machine each time:

```
click 1: OPST=1 (requested) | button "Sign"
         toast: "Staged — the envelope is built: run.screen · risk none ..."
click 2: OPST=0 (idle)      | button "Stage"
         toast: "MX-04 executor unbuilt (Builder Track): the envelope can be
                 staged and signed for the record, but nothing EXECUTES it —
                 this stops here honestly."
RUNS.length after two clicks = 6   (unchanged — nothing was filed)
```

This answers Hussain's question — *"all of these things state that they're idle,
but why?"* — exactly. All six commands read `OPST = 0`. The guard ordering in
`opRun` makes any other resting state unreachable:

```js
function opRun(id){ ... const st=OPST[id];
 if(st>=1){moment('MX-04 executor unbuilt ...');opSet(id,0);return;}   // <- catches 1
 if(st===0){opSet(id,1); ...; return;}
 if(st===1){sign(...); opSet(id,2); setTimeout(()=>opSet(id,3),700); ...  // <- UNREACHABLE
            setTimeout(()=>{opSet(id,6); RUNS.unshift({...}); ...},5200); return;}
 if(st>=6){opSet(id,0); ...}}
```

`if(st>=1)` is evaluated before `if(st===1)`, so the execution branch — the one
that walks `requested → authorised → queued → executing → executed → verified`,
files a run and a receipt — **can never run.** So can `if(st>=6)`. A command
oscillates `idle ↔ requested` forever.

The MX-04 toast reads as a deliberate stop ("this stops here honestly"), so the
**guard** is almost certainly intended. What is not intended is leaving ~6 lines
of live timer code and a `RUNS.unshift` beneath it, reachable by nothing.

**This corrects [B-001].** I wrote there that the path to state 6 had been
deleted. It was not deleted; it was *orphaned*. B-001's conclusion survives — the
sweep asserts behaviour the page will not perform — but the fix differs: there is
dead code to remove or re-gate, not merely a check to retire.

**Status: OPEN.** Two questions, both rulings: (a) should the dead branch be
deleted, or re-gated behind the real executor when item 13 lands; (b) should six
commands that cannot execute present a `Stage`/`Sign` affordance at all, or
declare MX-04 up front rather than on the second click.

## B-020 — run-history rows wear a drill-in chevron and have no handler

**Basis: MEASURED** — every `[onclick]` on `ops` collected: **20 controls, and
not one of them is a run-history row.** Yet each of the five rendered rows ends
in `<span class="c">›</span>`:

```html
<div class="row " tabindex="0"><span class="t">runbook · No new spawns this batch
  <small>documented · Envelope blank or exhausted; ...</small></span>
  <span class="v up">✓</span><span class="c">›</span></div>
```

`tabindex="0"` makes each row focusable, and the chevron is the app's own
drill-in affordance — so the row offers a destination twice over and has none.
This is Hussain's *"five, six buttons, but they don't lead us anywhere."*

**Status: OPEN.** Blocked behind B-018: a row should not drill through to a run
that does not exist. Fix the binding first, then the destination.

## B-021 — the register is three rows, one inert, and the other two describe the page itself

**Basis: MEASURED** — rendered under `THE REGISTER — NOTHING SILENTLY LOST`:

| Row | Handler | What it reaches |
|---|---|---|
| Verify completeness | `ciilVerify()` | reconciles the **31-row coverage table** embedded in this page |
| The dormancy register | `opDefer()` | deferred mechanisms and their wake conditions |
| Machine spec, embedded | **none** | renders `in-file ✓` and a `›` chevron; no handler |

Hussain: *"it seems to be static and doesn't really materially improve our
knowledge about the system."* Confirmed on both counts.

**Static:** row 3 has no handler at all while rendering the drill-in chevron —
the same dead affordance as B-020.

**Doesn't improve knowledge:** both live rows are *self-referential*. They
reconcile and enumerate **this page's own embedded `#apex-spec`** — its coverage
table, its deferred list. Nothing in the section reaches the system the run room
is supposed to operate: no venue, no ledger, no `state/L.json` key. A register
headed "nothing silently lost" that reads only its own manifest cannot detect a
loss anywhere else.

**Status: OPEN — the shape is a ruling.** What the register should enumerate is
Hussain's to specify. Recording the measured gap: it currently answers "is this
page internally consistent?", not "is anything lost?".

### Added 2026-09-18 — the feed / decisions page (`nav('feed')`), Hussain's walkthrough

All five points confirmed, two of them more severely than reported. One item
here also **corrects [B-016] back in Hussain's favour** — see B-026.

One correction in the other direction, stated first because it changes how the
rest should be read: **the feed's CONTENT is not a stub.** `L.inbox` carries
eight genuine records — memlab decay findings naming their own soak runs
(`run-1789484137736.json`), and real work orders with lens and severity
(`WO-2026-09-09-0003 · severity 5.0`, `lens: CORRECT`,
`finding: F-MECH-CORRECT-Q2.C1`). The data is real. **Everything you can DO with
it is the stub.**

## B-022 — Read / Save / Archive change a label and nothing else, and do not survive a reload

**Basis: MEASURED** — `inboxSet` is the whole implementation:

```js
function inboxSet(i,st){L.inbox[i].st=st;render();
 moment(st==='read'?'Read':st==='saved'?'Saved to your shelf':'Archived — findable in the notebook, off the pile');}
```

In the live page: 8 items × 3 controls = **24 action spans**, all routed here.
Marking item 0 read does flip its label `unread → read`. Then:

```
=== reload, then re-read order ===
  0  unread    DECAY: nodes trending up      <- back to unread
```

There is **no POST to `/input`, no localStorage, no write of any kind** — the
mutation is to the in-memory `L` object only, so it is gone on refresh. The
toast says *"Saved to your shelf"* and *"Archived — findable in the notebook"*.
There is no shelf and no notebook entry; nothing was saved and nothing is
findable.

That last part is the sharp end: these are not silent no-ops, they are **no-ops
that report success**. Hussain's ask — *"if there is something that's not built
yet… it should state it clearly"* — is the right remedy and the opposite of what
the toasts currently do. Note the run room already has the honest form of this
("MX-04 executor unbuilt … this stops here honestly", [B-019]); the pattern
exists in the codebase and is simply not used here.

**Status: OPEN.**

## B-023 — a read item keeps its place, so read work outranks unread work

**Basis: MEASURED** — order before and after marking item 0 read:

```
before: 0 unread DECAY: nodes trending up   ...
after : 0 read   DECAY: nodes trending up   <- same position
```

`feed67()` renders `L.inbox.map((x,i)=>...)` in raw array order. Nothing sorts,
groups or partitions by `st`; there is no read/saved/archived section to move
into, and `archived` items stay on the pile too.

Hussain's framing is the correct one and worth keeping verbatim: *"when
something has been read it should go into the read section so that all of the
others that need our attention they can come first."* The page counts unread
(`L.inbox.filter(x=>x.st==='unread').length`) for its header badge — so the
distinction the sort needs is already computed, and then discarded.

**Status: OPEN.** Interacts with B-022: ordering is pointless while the state
resets on reload. Both need the same fix — somewhere to put the state.

## B-024 — no feed item can be opened

**Basis: MEASURED** — on `nav('feed')`: **9 rows, 0 with an `onclick`.**

```js
<div class="row" tabindex="0"><span class="t"><b>${x.t}</b>...<small>${[x.s1,x.s2,x.s3][k]}</small></span>...
```

Each row is focusable (`tabindex="0"`) and carries no handler. The only text
shown is whichever of `s1/s2/s3` the knowledge dial selects — the other two are
in memory and unreachable. So the item cannot be opened, and two thirds of what
the ledger says about it cannot be read at all.

This is Hussain's *"if I need to open a certain message, it doesn't open."*
Confirmed literally: there is nothing to open with.

**Status: OPEN.**

## B-025 — the learn button is on the section heading, never on an item

**Basis: MEASURED** — every `[onclick*="learn("]` on the feed page:
**exactly one, labelled `LEARN`**, belonging to the aisle heading
(`aisle([...])`), against **eight items with none**.

`feed67()` emits, per item, only Read / Save / Archive. `learn(ev,k)` is keyed
on `LX[k]` — a lesson shelf indexed by topic, not by inbox item — so there is
no per-item lesson to attach even if a button were added.

Hussain's reading is exact: *"it's funny how you're trying to elaborate the
heading, which is the learning points, but we don't have this learn button on
each feed or on every decision."* The section is titled **"Learning points — the
inbox"**; the learning affordance sits on the title and not on a single point.

Related: `finLesson(k)` ends in `EVP++` and a **"+1 evidence point"** — the same
invented currency as [B-016]'s "+2 evidence points", in no ledger key and
consumed by nothing.

**Status: OPEN.** The fix has a design question inside it — whether a lesson is
attachable per inbox item at all, or whether `LX` needs a per-item key — so the
shape is Hussain's to rule.

## B-026 — the decisions half of the page has no decisions, and its action throws

**Basis: MEASURED** — `state/L.json`:

```
tasks = []
```

`adPending()` builds the pending-decision list from `L.tasks` **plus**
`L.inbox`. With `tasks` empty, every "decision" on the page is an inbox item
wearing a decision's clothes; there are no decision records at all.

The consequence reaches [B-016]. `necessity()` selects its `gDo()` branch on
`GIX===0`, which is the current state, and `gDo()` opens `L.tasks[GIX]`:

```
L.tasks.length = 0 ; GIX = 0
necessity() -> {"t":"One decision is blocking the paperwork","go":"gDo()","cost":"2 min"}
gDo()       -> THREW: Cannot read properties of undefined (reading 'do')
```

So the page asserts **"One decision is blocking the paperwork"** when no
decision exists, and the button offered to clear it crashes on an empty array.
B-016 has been struck and corrected accordingly: Hussain's original call — that
the button is a stub — was right, and my reading of it was wrong.

**Status: OPEN.** Two defects in one: an empty key rendered as a live claim, and
an unguarded index. The guard is trivial; **why `L.tasks` is empty is not**, and
should be answered before the guard is written — an empty task list may be the
real finding.

### Added 2026-09-18 — crew feed, post actions, and the tools report cards

Hussain's third walkthrough. All points confirmed. One of them — the health
probe line — was **already answered by [B-013]** and is cross-referenced rather
than re-numbered; the answer to *"are they all dynamic?"* is **no, none of them
are**, and the same three-row literal table feeds every crew on the page.

## B-027 — the crew feed is three hardcoded posts with literal timestamps

**Basis: MEASURED** — read out of the live page:

```
[LO] t="2h"        Scanned 340 new listings overnight. 12 passed the first screen...
[PR] t="5h"        Real costs matched the budget again this week — fees measured at 0.096%...
[MA] t="yesterday" Batch 12: 8 new strategy variants entered the exam. 3 already failed...
```

Source is `let POSTS=[...]` — three literals in the page. The timestamps are the
**strings** `'2h'`, `'5h'`, `'yesterday'`: not derived from a clock, not
relative to anything, and therefore unable to age. They will read "2h" forever.
Every post has `id: null`, so none carries a receipt.

**This contradicts a ledger claim that should be corrected.** Addendum 285
records *"crew feed = real checker words (the canned verb ticker and Math.random
'beat' are dead)"*. The canned verb ticker is indeed gone from the crew diagram,
but **the feed itself is still the fixture** — the live `POSTS` array is these
three rows. The claim was narrower than it reads.

**Status: OPEN.** Hussain's *"the crew section is not dynamic either"* confirmed.

## B-028 — Reply and Quote are the same call, and "Why this?" discards the answer the data already holds

**Basis: MEASURED** — every action span on the feed page:

```
"Reply"     -> quoteP(0)
"Quote ›"   -> quoteP(0)
"Why this?" -> pk(event,'whyfeed')
"Reply"     -> quoteP(1)
"Quote ›"   -> quoteP(1)
"Why this?" -> pk(event,'whyfeed')
```

**Reply and Quote are identical** — same function, same argument. `quoteP(ix)`
sets `QUOTE=POSTS[ix]` and focuses the composer. There is no reply behaviour
distinct from quoting; two labels describe one action.

**"Why this?" is worse than a stub — it is a discard.** It routes to the shared
`PEEK.whyfeed`, one canned sentence shown identically for every post:

> "Ranked by what moves the goal: impact × urgency × your cost to act."

Meanwhile **every post carries its own `why`**, and they are all different:

```
[0] Routine finding · zero action needed · shown so silence never means hidden.
[1] Evidence-quality signal · supports trusting paper numbers.
[2] Pipeline heartbeat · kills shown as routinely as wins, by rule.
```

The per-post answer exists in the data, is specific, and is thrown away in
favour of a generic one. This is the same shape as [B-025] (the learn button on
the heading, not the item): the page has the material for the specific answer
and renders the general one.

**Status: OPEN.**

## B-029 — "Run a check now" reports a pass and a receipt without running anything

**Basis: MEASURED** — opened a crew (Make) → **"THE TOOLS — TAP ANY FOR ITS
REPORT CARD"**. **17 report cards**, each carrying the same two buttons:

```html
<button onclick="event.stopPropagation();moment('Check ran in the sandbox — pass · nothing real was touched · receipted')">Run a check now</button>
<button onclick="event.stopPropagation();moment('Read-only — look at everything, change nothing')">Look inside</button>
```

Both are pure toasts. Nothing executes, nothing is read, nothing is filed.

**"Run a check now" is the most serious stub found so far**, and worse in kind
than the rest of the set, because of what its toast asserts. It does not say
"not built". It says **"pass"** and it says **"receipted"** — a fabricated test
result and a fabricated receipt, produced by a button that ran no check. Under
the charter's own obligation (*"every unwitnessed value carries its [SIM] flag;
VERIFIED comes only from the venue"*) this is the exact prohibited act.

Hussain's expectation is the right target and worth recording verbatim: the
button *"should basically launch a component health check by the health
checker."* That checker exists and is runnable today in the OneClick repo —
`scripts/run_full_assurance.py`, with per-component grading already built
(addendum 286's C9: *"a REAL grader … measured from the filesystem + a
test-import index"*). So the destination is real and reachable; only the wiring
is absent.

**"Look inside" is a plain stub** — `moment('Read-only — look at everything,
change nothing')` — and reaches no inspector.

**Status: OPEN — file this one above the other stubs.** A no-op is a gap; a
no-op that reports a pass is a false record.

## B-030 — every tools report card is labelled "live", in green, unconditionally

**Basis: MEASURED** — `partCard(p)` renders its summary as:

```html
<span style="color:var(--up);font-size:12px">live <span style="color:var(--faint)">›</span></span>
```

`var(--up)` is the healthy colour. The word **"live"** and that colour are
literals in the template — no branch, no data read. All 17 cards say it,
including cards whose body falls through to the honest default
(`'not measured'`, `'no per-part row in L.parts for this name'`).

So a component with no measurement at all still presents as green and live. Same
defect class as [B-013] and, again, the A2 rule addendum 286 recorded as
enforced: *"a green light can no longer outlive a red state."*

**Status: OPEN.**

## B-031 — the report-card figures and their timestamps are frozen literals

**Basis: MEASURED** — `partCard` resolves `APARTS[p] || PARTREP[p] || <honest
default>`, and `PARTREP` is hardcoded in the page:

```js
const PARTREP={
 'Sharia screen':['214 answers today','0 wrong (audited weekly)','4 ms median'],
 'Universe map':['340 listings','12 past first screen','refreshed 09:30'],
 'Attention allocator':['3 names watched','budget 71% used','rebalanced 12:15'],
 'Budget keeper':['£4.20 spent','£6 monthly cap','all receipted'],
 'Regime reader':['trending','confirmed 09:12','3 regimes known'], ...}
```

Rendered live, e.g. `340 | listings | 12 | past first screen | refreshed | 09:30`.

**"refreshed 09:30", "rebalanced 12:15", "confirmed 09:12" are string
constants.** They do not advance, and they are not marked as unmeasured — they
read as live readings taken at a time of day. `'214 answers today'` and
`'£4.20 spent'` are the same. The same pattern appears in the incident rows
(`'yesterday 14:52 recovery'`, `'yesterday 14:10 ALARM'`).

`APARTS` (from `adParts()`, measured off `L.parts`) takes precedence where a
part matches by name, so *some* cards are real — but the fallback is a fixture
rather than the honest default that sits one line further on, so a name-miss
lands in fabricated numbers instead of "not measured".

Hussain: *"the timestamps, they're static while they should be giving you live
updates on what's happening inside."* Confirmed.

**Status: OPEN.** The ordering is the fix worth arguing: `PARTREP` should sit
*after* the honest default, or be deleted, so an unmatched part says so.

## B-032 — the drift section reports a total and cannot name what is missing

**Basis: MEASURED + Hussain's requirement.**

Measured: `L.drift.chain` is six rows, **every one `"st":"aligned"`**, rendering
as *"6/6 chains complete"*, *"Implementation: Every rule in force has a repo
artefact behind it"*, *"Work orders: Nothing outstanding."*

There is therefore **no element in a non-aligned state anywhere in the data**, so
the section has never had to render one, and no breakdown exists. It cannot
currently answer any of the three questions Hussain asked of it:

1. **how much** drift there is — only a 6/6 ratio over a self-selected six;
2. **which element is missing governance** — no field distinguishes "no clause"
   from "aligned";
3. **which element has an empty code repo** — the `repo` field is a path string
   that is never checked for existence or emptiness; three of the six point at
   the same file.

This extends [B-015], which established the deeper problem: the walk never opens
the vault, so "every rule in force" is a claim over six invented clause ids
rather than over ARCH-06.

**Status: OPEN — the shape is Hussain's ruling.** Recording the requirement as
stated. Note the two halves need different sources: *governance missing* is a
vault question (`tools/sectiongraph.py` over `~/Documents/AMOS-vault/`), and
*repo empty* is a filesystem question of the kind C9's component grader already
answers in the OneClick repo.

---

### Answered, not re-numbered

**"Are the health probe symbols under Look dynamic?"** — **No.** Same
`const PROBES` literal table as [B-013]: nine hardcoded states across LO/MA/PR,
`alive ✓ ready ✓ correct ✓` rendered from string constants, one hardcoded
warning (`'1 cost family at 1.3× — fix Fri'`). Verified again on this pass; it is
the same table under every crew, and `HE` has no row at all.

### Added 2026-09-18 — the money / gaps page (`nav('gaps')`), Hussain's walkthrough

**Standing ruling recorded, Hussain, this session, verbatim:** *"if there are
any designs that don't have any wiring to do with the backend, or the backend
element of this design is missing, we create a build order for it."* Every entry
below that names an absent backend is therefore a **build-order candidate**, not
merely a defect note. That ruling applies to this whole register from here.

**The headline measurement, before the individual entries.** `gOwner2()` is the
entire money page — 5,173 characters of template. A regex for every `L.<key>`
read inside it returns:

```
['L.perf', 'L.perf.dd_now', 'L.perf', 'L.perf.dd_now', 'L.perf', 'L.perf.dd_now']
```

**One ledger key. Three references to the same value, in one row of one
section.** Every other figure on the page — every pound, percentage, count,
date and distance — is a literal typed into the page. Hussain's summing-up is
the accurate description and is recorded as the finding, not as an opinion:
*"the whole page is just a page with no anchors, and a page with no real actual
value, and it's just filled with information that's false."*

## B-033 — the money page reads exactly one ledger key

**Basis: MEASURED** — see the regex result above; `gOwner2` body, 5,173 chars.

The single live value is `L.perf.dd_now`, in the kill board's "Machine book"
row, and it is correctly guarded (`(L.perf&&L.perf.dd_now)||'drawdown not
measured — perf store absent'`). That one row is the standard the rest of the
page should be held to and is the only row that meets it.

**Status: OPEN — build order.** This is the parent entry; B-034 to B-041 are its
sections.

## B-034 — the road-to-£100k arithmetic runs on a fixture constant, not the balance

**Basis: MEASURED** — live page, `nav('gaps')`:

```
ledger says        : {"total":0,"goal":100000,"month":0,"pace":0}
page computes with : need = 100000 - 13420      <- literal, in two functions
etaMath()          : {"depOnly":73,"p50":24}
```

`13420` is the in-file fixture's balance. `etaMath()` and `dialDet()` never open
`L.money`. So the page tells the owner he is £13,420 along a £100k road when the
ledger says £0, and then prices every deposit decision off that gap — *"each
extra £100/month removes ≈N months from the certain road — arithmetic, no
promises."* The arithmetic is real; its input is invented.

This is the traced source of [B-006]'s 13%.

**Status: OPEN — build order.** Highest severity on this page: it is the number
the owner would fund a decision against.

## B-035 — the appetite table is nine hardcoded literals; the calculations come from nowhere

**Basis: MEASURED** — Hussain's question was *"I need to know where these
calculations are coming from."* The answer is that there are no calculations.
`const APPS` is the whole model:

```js
const APPS={
 careful:  {p50:30, use:'50%',  stop:'5%',  slots:2, ex:'£125', why:'Room to be wrong twice...'},
 standard: {p50:24, use:'75%',  stop:'8%',  slots:3, ex:'£187', why:'The plan as the exams sized it...'},
 assertive:{p50:20, use:'100%', stop:'10%', slots:4, ex:'£250', why:'The full examined size...'}};
```

Switching appetite, measured live:

```
Careful    p50=30  use=50%   stop=5%   slots=2  signal=£125
Standard   p50=24  use=75%   stop=8%   slots=3  signal=£187
Assertive  p50=20  use=100%  stop=10%  slots=4  signal=£250
```

**Every one of those is a string or number typed into the page.** The *"slice of
earned cap"*, the *"books"*, the *"stop-out"*, the *"concurrent families"*, and
the *"£250 signal becomes £250 at this appetite"* are all `APPS[k]` lookups. No
cap is read, no earned size is computed, nothing consults `execution/
cost_registry.py`, the T2 budget gate, or any ledger key.

The copy makes a specific claim the data cannot support: *"how much of each
**earned** cap the machine may use"* and *"the plan as the exams sized it."*
Nothing here was sized by an exam.

**Status: OPEN — build order.** The backend exists to do this properly (the cost
registry, the T2 budget gate, the paper floor rules) and is not consulted.

## B-036 — "Sign this plan" files a sentence and changes nothing

**Basis: MEASURED** — the only genuinely wired mechanism on the page, and it
still does not do what the button says:

```js
function signDial(b){const id=sign('Adjusted plan: £'+DEP+'/mo · '+APPS[APP].n+' appetite');
 b.outerHTML=`<span ...>Signed <span class="ticks" data-tk="${id}">✓</span> · the Mirror reprices tonight</span>`;}
```

`sign()` is honest — the wrapper POSTs to `/input` and reports `queued` only on
a 200, `REFUSED by ledger` on rejection, `offline — not queued` on failure, with
the comment *"'verified' is never claimed client-side."* **That mechanism is
correct and should be the model for the rest of the register.**

What is wrong is everything after it. The receipt's payload is a **free-text
sentence** — `"Adjusted plan: £1200/mo · Standard appetite"` — not a structured
plan. `DEP` and `APP` are page-local variables; nothing writes them to the
ledger, nothing reads them back, and a reload restores the defaults. The caption
promises *"repriced by the Mirror tonight"*; no such repricing is visible in any
key.

So Hussain's *"when I do sign this plan, what happens?"* has a precise answer: a
sentence is appended to `state/inputs.jsonl`, the button changes to "Signed ✓",
and **nothing else in the system changes.**

**Status: OPEN — build order.** Needs a structured input schema and a consumer.

## B-037 — the five machine meters are literals, and one contradicts the calendar

**Basis: MEASURED** — `The machine, measured — five meters, each with a lever`:

```
Productivity          '41 counted trials this cycle'        -> '41 / cycle'
Forecasting           'calibration unlocks when the 41 ...' -> 'Sep 16'   (wa)
Reactiveness          'median 3.1 s · ... caught in 41 s'   -> 'measured'
Decision intelligence 'finder–exam agreement 62% ...'       -> '62%'
Time to next milestone 'first matured verdicts, Sep 16'     -> '12 days'
```

All literals; none reads `L`. Two specific problems beyond that:

- **"12 days"** to Sep 16, rendered on 2026-09-18. The target is two days in the
  **past** and the countdown still counts forward. Same stale date as [B-007].
- **"Reactiveness: measured"** asserts a measurement — `median 3.1 s`,
  `ALV-D1 ... median 6 m 40 s`, `caught in 41 s` — from constants. Compare
  `L.alive.median`, which honestly says *"not reporting — cadence history not
  yet stored"* ([B-004]). The ledger admits the gap; the page fills it in.

**Status: OPEN — build order.**

## B-038 — the five priced gaps are literals and three of their actions are toasts

**Basis: MEASURED** — `The gaps — what's missing, what it costs`:

| Gap | Action |
|---|---|
| Crowding is unmeasured | `moment('Vendor quotes requested — the Mirror prices this gap weekly')` |
| Second venue untested | `moment('Test fire scheduled with the first live pilot')` |
| Money limits unset | `nav('home')` |
| 41 verdicts not yet mature | none |
| Family continuity unset | `moment('The continuity form lives with the scholar's pack — drafted, awaiting you')` |

Every title, subtitle and price is a literal. Three actions are toasts that
**assert facts about the world** — that vendor quotes were requested, that a test
fire is scheduled, that a continuity form has been drafted. None of those claims
is checkable from any key, and the buttons that make them do nothing.

Page-wide row count, measured: **20 rows — 7 clickable, of which 4 are `moment()`
stubs and 2 are `nav()`; 13 rows carry no action at all.**

**Status: OPEN — build order.**

## B-039 — "Data we are not capturing" is hardcoded, so a bought feed can never appear

**Basis: MEASURED + Hussain's report.** The three rows are literals:

```
'Volume discarded at the cache (B2)'   free         -> moment('One config line — queued for the Friday checkpoint, needs your tap')
'Intraday non-crypto blocked (B7)'     yours to rank -> (no action)
'Balance sheets — none (B1)'           ~£9/mo        -> (no action)
```

Hussain: *"the data we are not capturing, that's not dynamic either, because
we've just bought the all-in-one feed — it doesn't reflect over here, which it
should."* Confirmed, and the mechanism is the reason: the section cannot reflect
a purchase, a config change, or a new vendor under any circumstances, because
the gaps are typed into the page. B1 will read *"fundamentals feed undecided"*
and B7 *"stocks and FX arrive daily-only"* forever, whatever is bought.

**Status: OPEN — build order.** This section's whole purpose is to track a
changing set, and it is the one thing it structurally cannot do. Needs a
`dataNeeds`-backed render (that key is already emitted and already live).

## B-040 — "Edges we missed" is hardcoded

**Basis: MEASURED** — three literal rows: `'4-hour trend family'`,
`'Multi-asset bucket M-3'`, `'FX carry candidate'`. Only the third has an action
(`nav('home')`). Its own caption says *"Most letters show what fired. This shows
what didn't, and why — the register nobody prints."* It is not a register; it is
three sentences.

The real thing exists in the OneClick repo — `data/health/opportunity_list.json`
replayed by `adaptive_apex/health/stage_probers.py`, which answers exactly this
question with per-stage first-loss attribution.

**Status: OPEN — build order.** The backend for this one is already built.

## B-041 — the kill board is two literals and one live row

**Basis: MEASURED**:

```
Machine book   reads L.perf.dd_now, guarded, falls back to 'drawdown not measured'  <- LIVE
Sprint slice   '£150 · stop-out £120'  ->  '£23 room'                                <- literal
Live pot       '£0 behind the scholar's gate — nothing to stop'                      <- literal
```

Hussain: *"the kill board, not dynamic."* Two rows of three confirmed. The
"Sprint slice" row states a live-looking distance to a stop-out — **£23 room** —
from constants. On a board whose stated job is *"distance to every stop-out"*,
a fabricated distance is the most dangerous single value on the page.

**Status: OPEN — build order.** Note the "Machine book" row shows the correct
pattern already; the other two need the same treatment.

### Added 2026-09-18 — the records / constitution page (`nav('rules')`), Hussain's walkthrough

Hussain asked for the dynamism to be **verified, not assumed**: *"even the fact
that I say that they may be dynamic, you need to double check if they are
actually dynamic… we need to verify the source and we need to verify if it is
the correct source."* Done, and the answer splits cleanly in two.

**Genuinely dynamic, correct source — two sections.** Verified against the live
page, not inferred:

```
L.trials  = {raw: 92088, eff: 12, clusters: 2, kc4: "KC4/SPA is the judge's own door
             (hansen_spa.spa_decompose); every registered trial counts against it", zero: []}
L.effects = [["addendum 264 (2026-09-11) · freeze fix", "T1 stepped 2026-09-01 -> 09-10 ..."],
             ["addendum 265 (2026-09-11) · scorecard regeneration", "the 5 halted strategies admitted ..."],
             ["addenda 266-267 (2026-09-11) · fx schedules ratified", "4 forex strategies entered paper ..."]]
```

The **trial registry** and **effect reports** read live keys carrying real
figures and real ledger addenda. Hussain's instinct was right and they pass.

**Everything else on the page is static, and the constitution is not the
constitution.** `rOwner()` — the page body — reads **zero** ledger keys.

## B-042 — the constitution is typed into the page, and the UI never touches the vault

**Basis: MEASURED** — `rOwner()` L-reads: **NONE**. The standing rules are page
constants:

```js
const MANDATE=[['No leverage','the hard line (CA-001) — exposure never exceeds ...'], ...];
const RATIFIED=[{id:'R-CL-26',t:'12 Jun',txt:'Crypto majors treatment', ...},
                {id:'R-CL-19',t:'3 May', ...}, {id:'P-R33',t:'22 Aug', ...},
                {id:'W-R02',t:'yesterday', ...}];
```

Note `t:'yesterday'` — a literal, like [B-027]'s post timestamps.

And the decisive measurement, over the whole 590KB file:

```
grep for AMOS-vault | Documents/AMOS | 01-architecture | 03-decisions | ARCH-06
  -> NONE
```

**The UI contains no reference to the vault of any kind.** Hussain: *"It should
be connected to the vault."* It is not, anywhere — not here and not in the drift
section ([B-015]). The real governance record lives in `~/Documents/AMOS-vault/`
(ARCH-06, the DR/FIX records in `03-decisions/`), and the page presents a
hand-typed substitute under the heading **"The constitution"**.

The transparency charter is the same: three literal rows (`'Published, always'`,
`'Withheld, openly'`, `'The line we never cross'`), no data, no action. Hussain
asked me to confirm these are stubs — they are not even stubs, they are prose;
none of the three carries a handler at all.

**Status: OPEN — build order.** The largest single wiring gap in the register.

## B-043 — the approval queue is inbox items dressed as constitutional amendments, with empty diffs

**Basis: MEASURED** — the page declares `let PENDR=[{id:'P-R34', tt:'Label every
strategy by its speed', del:'Strategies carry no speed classification.',
add:'Every strategy is labelled fast / daily / slow at birth...'}, {id:'AUT-1',
...}]`. But the live-adapter overwrites it. Read from the running page:

```
PENDR = ["INBOX st=0","INBOX st=0","INBOX st=0","INBOX st=0",
         "INBOX st=0","INBOX st=0","INBOX st=0","INBOX st=0"]
```

Eight rows, **every one `id:'INBOX'`**. `adPending()` is the source:

```js
L.inbox.forEach(x=>out.push({id:'INBOX', tt:x.t, wy:x.s1, del:'', add:'', st:x.st==='unread'?0:1, src:'inbox'}));
```

`del` and `add` are **empty strings by construction**. `diffCard` renders them
into the before/after block:

```html
<div class="lbl">TODAY</div><div class="del"><i>✕</i><span></span></div>
<div class="lbl">IF YOU APPROVE</div><div class="add"><i>✓</i><span></span></div>
```

So every approval card shows **"AWAITING YOUR SIGNATURE · INBOX"**, a memlab
decay finding or a work order as its title, and a diff with nothing on either
side — while offering a button reading **"Approve — merge it."**

Same wrong-field-bind class as [B-018]. Worse in consequence: this one asks for a
signature on a change whose content is blank.

**Status: OPEN — build order.** Fix before B-044; there is no point persisting an
approval of an empty diff.

## B-044 — "Approve — merge it" signs a receipt, merges nothing, and is lost on reload

**Basis: MEASURED**:

```js
function apprR(ix,b){const p=PENDR[ix];const id=sign('Ratified '+p.id+' — '+p.tt);
 p.st=1;p.rid=id;render();moment('Merged into the constitution · '+id);}
```

Live:

```
before        : ["INBOX st=0", ...]
after apprR(0): ["INBOX st=1", ...]
after reload  : ["INBOX st=0", ...]    <- gone
```

`sign()` is honest and does POST (see [B-036]) — so a receipt genuinely lands in
`state/inputs.jsonl` reading `"Ratified INBOX — DECAY: nodes trending up"`.
Everything after that is false: **nothing is merged into anything.** `MANDATE`
and `RATIFIED` are page constants that no code writes to, no vault file is
touched, and the in-memory `st=1` dies on refresh. The toast says *"Merged into
the constitution"* and no constitution changed.

Hussain: *"I should be able to approve things that need approving from my user
interface."* The affordance exists and the receipt is real; the merge is not.

**Status: OPEN — build order.** Needs a rules store the approval writes to, and
that store should be the vault per B-042.

## B-045 — the notebook search fabricates a hit for any input, including nonsense

**Basis: MEASURED** — `nbFind()` is the whole implementation:

```js
function nbFind(){const q=(document.getElementById('nbq')||{}).value||'';
 if(!q.trim()){moment('Type an id or a word — inp-0448, V-102, trial, R-CL-26…');return;}
 el.innerHTML=`<div class="rcpr"><div class="l1"><b>${q.trim().toUpperCase().slice(0,12)}</b>record opened from the notebook — attribution, trial, verdict and harness entries all resolve here</div>
 <small>every citation on every card opens · nothing a peek cites is a dead end</small></div>`;}

```

It searches nothing. It **echoes the query back, uppercased and truncated to 12
characters**, and appends a fixed sentence claiming the record opened. Measured
live:

```
"inp-0448"                 -> INP-0448     record opened from the notebook — ... all resolve here
"zzzqqq-not-a-real-record" -> ZZZQQQ-NOT-A record opened from the notebook — ... all resolve here
"!!!!"                     -> !!!!         record opened from the notebook — ... all resolve here
```

Hussain: *"it returns exactly what I wrote… it doesn't return anything from a
certain source."* Confirmed precisely — and it is worse than empty, because it
**reports success for a record that does not exist**, and the caption asserts
*"nothing a peek cites is a dead end"* as a property of the system.

**Status: OPEN — build order.** Rank with [B-029] ("pass · receipted") as a
fabricated-result defect, not a missing-feature one.

## B-046 — the learn buttons open a static shelf, not the record they sit on

**Basis: MEASURED** — with the panel open, exactly two:

```
"LEARN" -> learn(event,'trials')
"LEARN" -> learn(event,'effects')
```

They resolve `LX['trials']` / `LX['effects']` — fixed lesson entries with three
prose depths — so both give the same text every time, regardless of what the
registry or the effect report currently says. The trial registry beside it holds
`raw 92088 · effective 12 · clusters 2`; the lesson mentions none of it.

Hussain: *"the learn part has to be dynamic and it has to be specific to the
source."* Confirmed as a gap, and it is the same shape as [B-025] (feed) and
[B-028] ("Why this?"): a general answer rendered where a specific one is
available. Three sites now share this defect and should be ruled together.

`finLesson()` also ends in `EVP++` / "+1 evidence point" — the invented currency
from [B-016].

**Status: OPEN.**

## B-047 — the trial registry's "at zero harness runs" badge says 2 while its data is empty

**Basis: MEASURED** — `rules67()`:

```js
${row('At zero harness runs', L.trials.zero.join(' · '), '2', 'wa')}
```

`L.trials.zero` is `[]`, so the row's body renders as an **empty string** while
its badge is the **literal `'2'`** and its state is the literal `'wa'` (amber).
A warning count of 2 is asserted over a list of none.

Small beside the rest, but it is [B-013]'s class inside an otherwise live
section — a hardcoded indicator on real data.

**Status: OPEN.**

## B-048 — the page overflows horizontally at phone width, panel open or closed

**Basis: MEASURED** — `nav('rules')` at 390×844 (iPhone-class):

```
panel CLOSED: scrollWidth=457  clientWidth=390  overflow=true
panel OPEN  : scrollWidth=457  clientWidth=390  overflow=true  (+67px)
desktop 1920: no overflow in either state
```

The culprit is in the header, not the panel:

```
<BUTTON.lensb> right=457  w=49  :: "▾"      (the "Viewing as: Owner ▾" control)
<SPAN.dot>     right=426  w=7
```

Two corrections to the reported symptom, both worth having:

1. **The panel does not cause it.** The page is already 67px too wide with the
   panel shut; opening it changes nothing. Hussain read the two as connected and
   they are not.
2. **It is not specific to records.** `.lensb` is in the header on every page, so
   this is a site-wide narrow-width defect that happens to be noticed here.

**Status: OPEN.** Note `verify/playwright.config.js` pins the viewport to
1920×1080 with one project, so **no gate in the estate ever renders a narrow
width** — which is why this has survived. That is itself worth a ruling.

## B-049 — the raw-record inspector presents a placeholder string as a hash

**Basis: MEASURED** — clicking a receipt calls `inspR`, which expands:

```js
JSON.stringify({record:r.id, type:..., actor:'hussain', payload:r.what,
                state:['queued','applied','verified'][r.st], ledger:'append-only',
                filed:r.t, hash:'sha256:demo…'}, null, 1)
```

**`hash:'sha256:demo…'` is a literal**, shown inside a record-integrity view, in
a section headed *"nothing is ever scrubbed."* A fabricated hash in an
append-only-ledger inspector is the single most misleading value on this page:
the whole point of the display is to let a reader verify nothing was altered.
`actor:'hussain'` is hardcoded too.

This also answers Hussain's point that a correction cannot be acted on:
`inspR` only toggles this JSON open and shut. There is no override, no re-file,
no action of any kind on a correction — the reversal stands beside the original,
as designed, and nothing can be done with it from here.

**Status: OPEN — build order.** Either compute the hash or remove the field;
showing a placeholder where an integrity proof belongs is worse than showing
nothing.

### Added 2026-09-18 — the components page (`nav('parts')`), Hussain's walkthrough

Hussain is right that the component list itself is dynamic: `L.components` is
live and real — `total: 358`, `graded: 276`, `watch: 82`, `notGraded: 0`, with a
`registry` of **358** genuine rows (`['alpha/base.py', "The alpha contract, and
the model's own declaration of identity", 'Make', 'fine', 0]`). That is the C9
census and it holds up.

**Two items below I could not fully reproduce and say so rather than assert
them** — see the note at the end.

## B-050 — Check files a receipt for a check that never runs; Try is a bare toast

**Basis: MEASURED** — `labAct` is the whole lab:

```js
function labAct(name,kind){
 if(kind==='check'){const id=sign('Component check: '+name+' — sandbox run, fresh seed 4471','component-lab');
  moment(name+' — sandbox check queued, seed 4471 · receipt '+id);}
 else if(kind==='try'){moment(name+' — read-only playground: inputs in, outputs out, nothing written');}
 else{const id=sign('Experiment pre-registered: '+name+' — parameter sweep ±20%, counted, capped at 9','component-lab'); ...}}
```

- **Try** — a `moment()` toast and nothing else. A plain stub.
- **Check** — signs a real receipt, then claims *"sandbox check queued, seed
  4471"*. **No sandbox exists and no check runs.** `4471` is a literal: every
  component, every click, forever the same "fresh seed".
- **Experiment** — signs a receipt claiming *"parameter sweep ±20%, counted,
  capped at 9"*. Those parameters are also literals; nothing is registered,
  swept or counted.

The section's own NOTE states the contract these buttons do not keep: *"Check
runs a sandboxed self-test on a fresh seed and files a receipt · Try is a
read-only playground · Experiment pre-registers a capped, counted sweep."* Only
the "files a receipt" half is true, and a receipt for work that did not happen is
worse than no receipt — it puts a false entry in an append-only ledger.

Same family as [B-029] ("pass · receipted") and [B-045] (fabricated search hit),
and more serious than either because these two **write**.

**Status: OPEN — build order.** `scripts/run_full_assurance.py` and the C9 grader
already exist in the OneClick repo; this is the same missing wire as B-029.

## B-051 — only 4 of 358 components get the lab buttons

**Basis: MEASURED** — this is the mechanism behind Hussain's *"the first roughly
5, 10, 15 components have a pop-up, then after that it disappears."*

```
L.components.sample.length   = 4
L.components.registry.length = 358
```

The lab renders **`cs.sample.map(...)`** — and only that map emits the
Check/Try/Experiment block. The full census renders from `cs.registry`, 358
rows, **with no button block at all**. So the page has a 4-row sample that
behaves like a component card and a 358-row list that does not.

Nothing is broken part-way down a list; the two lists are different lists. Once
a reader is past the sample — the contracts, evidence, governance and health
components Hussain names — every remaining component is inert by construction.

**Status: OPEN — build order.** The fix is to render the lab block per registry
row (or to make the registry row open a card that carries it), not to lengthen
the sample.

## B-052 — no component carries a learn button; all five sit on section headings

**Basis: MEASURED** — every `learn()` topic on the parts page:

```
["lab", "learners", "lab", "learners", "checkers"]
```

Five buttons, three topics, **all of them shelf headings**. Not one of the 358
components has one, so there is no way to ask what an individual part does.

Hussain: *"the learn button is missing on the component, so I can't click on the
component to understand what they are doing."* Confirmed.

This is now the **fourth** site with the same defect — [B-025] (feed items),
[B-028] ("Why this?"), [B-046] (trial registry / effect reports), and this. In
every case the specific material exists and a general lesson is rendered
instead; here the registry row already carries its own description string
(`"The alpha contract, and the model's own declaration of identity"`) and the
learn button does not use it. **These four should be ruled as one item.**

## B-053 — "nine report cards" renders "all ✓" over an empty list — and the backend is right, the UI is not

**Basis: MEASURED** — `L.learners = []`. The page renders:

```
The learners — nine report cards at a glance   LEARN
✓/✗ across the five questions; the full card lives in each learner's dossier
all ✓   ›
```

Two separate lies from one empty array:

1. **"nine report cards"** is a literal in the heading string
   (`'Learners — nine report cards × five questions (item 5)'`). There are zero.
2. **"all ✓"** is computed as
   `const bad=L.learners.filter(l=>!l[1].every(x=>x)).length;` → `0` over an
   empty array → falsy → the badge renders `'all ✓'` in the healthy colour.
   **A vacuous truth displayed as a clean bill of health.**

**Hussain asked why it is empty and what it is waiting on. The answer is on the
record, and it is to the backend's credit.** `adaptive_apex/reporting/
l_emitter.py` lists `learners` among the keys it deliberately refuses to invent:

> *"Deliberately NOT here (2026-09-12 fan-out): strategies/learners/runbooks/
> sched/stress — **their shapes demand numbers no store measures yet — emitting
> would invent them**"*

`learners` is then emitted as an **honest empty**. So the emitter is behaving
exactly as the charter requires; the UI takes that honest empty and renders it as
nine cards, all passing.

What it is waiting on, specifically: a store that measures the five questions in
`L.lq` — `improving · disciplined · not overfitting · not frozen · forgets
correctly` — which the page's own lesson text says must be *"scored from held-out
drift, update cadence, and forgetting curves — never from in-sample fit"* (H32).
No such store exists.

**Status: OPEN — build order (two parts).** The UI fix is immediate and small:
an empty list must render as "none yet", never "all ✓", and the heading must
count the array. The measurement store is a separate, larger build.

---

### Reported but NOT reproduced — stated rather than asserted

Two of Hussain's observations I could not confirm with the harness, and I am
recording that honestly rather than writing them up as findings:

- **"Padding issues when I click one of the buttons."** Clicking `Check`
  produced **no layout change at all** — `scrollHeight` 21968 before and 21968
  after, at 1920×1080. Either the shift is viewport-specific or it is in a
  state my expander did not reach. Note [B-048] found a genuine **+67px
  horizontal overflow at 390px width** that is site-wide (the header's `.lensb`
  control), which would apply on this page too and may be what was seen.
- **"Only the first couple of columns are clickable."** Not verified. The lab
  block sits inside a collapsed `shelf(...)` and my programmatic expander did
  not open it (0 button sets found after expanding), so I could not test column
  hit-areas in the opened state. **This needs either a manual check or a
  working shelf-expander in the probe before it earns a B-number.**

### Added 2026-09-18 — the strategies / databank page (`nav('strat')`), Hussain's walkthrough

Hussain asked for a **full field-by-field verification**, not a spot check:
*"check every section and then check every field… strategy, symbol, time frame,
stage, fitness, net, drawdown, max drawdown, trades, win rate, etc — everything
has to come from a verified source and that source has to trace down to the
ledger where the creation loop is storing everything."* That was done
mechanically, every column of every view against the raw ledger record, and the
result is recorded first because it is the answer to the question asked.

## B-054 — VERIFICATION RESULT: every table field traces, 0 mismatches (this one is a PASS)

**Basis: MEASURED** — a probe compared `sqVal(row, col)` against the raw
`L.strategies` record for **every row × every column × all four views**, with
the expected value recomputed independently from the ledger path:

```
Overview   : sym, tf, st, fit, net, retdd, maxdd, trades, win
Performance: net, cagr, pf, dsr, retdd, maxdd, stab
Robustness : dsr, pbo, effn, cc, stress, wig, fit
Exam       : gates, kc, f28, station, st

RESULT: 0 mismatches, 0 untraced columns
```

The provenance chain, end to end:

1. `sqVal()` reads `STR73` → overwritten at load by `adStrategies()`, which is a
   **faithful pass-through** of `L.strategies` (every field copied, nothing
   renamed, nothing invented — verified by reading it).
2. `L.strategies` is emitted by `adaptive_apex/reporting/l_emitter.py`, listed
   under *"measured 2026-09-14 (scripts/measure_strategy_metrics.py)"*.
3. `scripts/measure_strategy_metrics.py` states its own basis (R1):
   *"A REAL replay measurement, not a reconstruction… Signals come from the SAME
   registered family rules the specs were judged with (`t0_parity._rule_signals`
   — wired, not duplicated, R-002), the series from the same caches the stations
   step on, and costs from the same declared class side-costs paper charges"*,
   and declares every metric definition in the docstring (net, cagr, pf, maxdd,
   retdd, trades, win, stab, cc, fit).

**This is the one page in the register whose numbers are what they claim to be.**
The rest of this section is about what sits around them.

**Status: VERIFIED — no defect in the field bindings.**

## B-055 — the reliability gate guards one field and lets nine through

**Basis: MEASURED** — `L.strategies`, all eight rows:

```
id             st              cagr      pf       maxdd    retdd       fit
S-BG-0238      HOLDING_AT_T1   22.12%    2.31     -74.5%   1946.99     0.995   NET-UNRELIABLE
S-BG-0239      HOLDING_AT_T1   18.48%    3.91     -72.2%   665.65      0.949
BH-ISUS-001    REFUSED         10.92%    0.00     -55.2%   55.06       0.0
S-BG-7669      REFUSED         -0.70%    1.39     -28.1%   -0.66       0.934
S-BG-7685      REFUSED          2.98%    2.91     -15.6%   6.91        0.934
S-BG-7900      REFUSED         11.48%   29.99     -16.9%   245.14      1.0     NET-UNRELIABLE
S-BG-7903      REFUSED         30.80%   99.00     -36.0%   29278.87    0.999   NET-UNRELIABLE
S-BG-8878      HOLDING_AT_T1   12.11%    4.18     -44.4%   72.15       0.975
```

**Three of eight rows carry** `net: "UNRELIABLE — 54 of 9234 bars implausible
(0.6%); series likely mis-scaled or glitchy (R-A1). Net not trustworthy."`

The A1 reliability gate (addendum 286) is doing its job on `net` — and only on
`net`. `cagr`, `pf`, `maxdd`, `retdd` and `stab` are **computed from the same
equity series** and rendered as clean numbers with no flag. The consequences are
visible in the table itself: a **profit factor of 99.00** and a **return/drawdown
of 29,278.87** on S-BG-7903, and 1,946.99 on S-BG-0238 — figures that are
implausible on their face and are the mis-scaling showing through.

So Hussain's question *"is all of it accurate?"* has a two-part answer: the UI
renders the ledger faithfully ([B-054]), **but the ledger publishes derived
metrics from series its own emitter has declared untrustworthy**, and only one of
them says so. A reader sorting by PF sees 99.00 at the top with no warning.

Minor, same row set: `BH-ISUS-001` shows `fit: 0.0` in a Fitness column. The
emitter's docstring says that is deliberate — *"0.0 for the benchmark twin, which
was never judged — stated, not hidden"* — but on screen it is indistinguishable
from "judged, scored zero".

**Status: OPEN — build order, emitter side.** The gate should propagate to every
metric derived from a series it has failed, or each should carry its own.

## B-056 — the page's stage vocabulary does not match the data's, so three filters and the portfolio are always empty

**Basis: MEASURED** — the single defect behind several of Hussain's symptoms:

```
Live path filter expects : ["passed","pilot-ready","allocated"]
Exam road filter expects : ["spawned","at station","under exam"]
Retired   filter expects : ["retired"]
Portfolio            uses: st === 'allocated'
ACTUAL st values in L    : ["HOLDING_AT_T1","REFUSED"]
```

**No overlap of any kind.** Therefore:

- **"Live path", "Exam road" and "Retired" all return zero rows.** Only "All"
  works. The buttons are not stubs; they are live filters over a vocabulary the
  data stopped using.
- **The portfolio is always empty** — `const port=STR73.filter(t=>t.st==='allocated')`
  can never match. Hussain read this as a stub; it is a vocabulary mismatch.
- **Build-queue chips lose their colour meaning.** The chip colour is
  `st==='retired'?faint : st==='allocated'?up : mut`, so `HOLDING_AT_T1` and
  `REFUSED` both render muted grey — a held strategy and a refused one look
  identical.

**Status: OPEN — build order.** One fix closes all four symptoms. Needs a ruling
on which vocabulary is canonical: the tester's (`HOLDING_AT_T1`/`REFUSED`) or the
UI's — and then one of them changes.

## B-057 — the portfolio shows a merged result of +£650 over an empty holdings list

**Basis: MEASURED** — the portfolio section:

```js
${GH('The portfolio — the allocated set, merged')}
<div class="grp">${port.map(t=>row(t.n,t.alloc,t.metrics.net,'up')).join('')}
${row('Merged result','combined paper book · net +£650 · max DD -3.4% (div...')}
```

`port` is always empty (B-056), so no holdings render. The **"Merged result" row
is a literal** and renders regardless: **"net +£650 · max DD -3.4%"**.

A portfolio total over zero holdings, stated in pounds, on the page that is
supposed to show the machine trading. This is the same class as [B-041]'s
fabricated "£23 room" and [B-034]'s £13,420.

Also latent: `t.alloc` is read for the middle column and **no such field exists**
in `adStrategies()`'s output, so even a non-empty portfolio would render
`undefined` there.

**Status: OPEN — build order.** Fix before B-056, or fixing the vocabulary will
put real rows above a fabricated total.

## B-058 — the build queue is dynamic but nothing in it can be opened

**Basis: MEASURED** — the queue derives honestly from live data:

```js
${[...new Set(STR73.map(t=>t.st))].map(st=>`<span style="...">${st} · ${cnt(st)}</span>`).join('')}
```

Distinct stages, counted from the current rows. Hussain: *"maybe the information
is dynamic but I can't look at what's in the queue."* Exactly right on both
halves — it **is** dynamic, and each chip is a `<span>` with no handler, no
`tabindex` and no filter binding. You can see that N strategies are
`HOLDING_AT_T1` and cannot ask which.

**Status: OPEN.** Small fix: make the chip set the stage filter — which also
needs B-056 resolved first, since the filters it would drive are the broken ones.

## B-059 — Allocation is not a stub; it is one honest row, and a better source sits unused beside it

**Basis: MEASURED** — `L.sched` is read in 10 places and holds exactly one row:

```json
[["—", "no allocation batch has ever run",
  "scheduler exists (T-R16, adaptive_apex/testing/scheduler.py); envelope v1-micro ruled, no measurement trigger has fired yet"]]
```

So the Allocation table renders one row saying no batch has ever run, and naming
the scheduler and the reason. **That is correct behaviour, not a stub** — it
reads as inert because the honest answer happens to be "nothing yet".

The finding is next door: `L.alloc` is emitted and carries **real T2 sizing
decisions** —

```
"latest T2 sizing decisions — S-BG-0238: NOT VIABLE (floor £5444.65 vs ceiling £1000.0);
 S-BG-0239: NOT VIABLE (floor £5444.65 vs ceiling £1000.0); S-BG-8878: NOT VIABLE ..."
```

— which is exactly the material an allocation section should show, and it is not
rendered here (3 reads of `L.alloc` exist elsewhere in the page).

**Status: OPEN.** Not a stub to build, a source to point at.

## B-060 — the four capabilities Hussain asked for do not exist on this page, and three have their data already

**Basis: Hussain's requirement + MEASURED availability of the sources.**

Recorded as stated, with what each would be built from:

1. **"The amount of tries we have done."** Not on this page. The data exists and
   is already live on the records page: `L.trials = {raw: 92088, eff: 12,
   clusters: 2}`. The databank shows 8 strategies against 92,088 raw trials and
   never says so — the denominator Hussain is asking for is emitted and is one
   page away.
2. **"What the learning loop is learning from its failures."** No surface. Note
   [B-053]: `L.learners` is a deliberate honest-empty because no store measures
   it, so this one needs the measurement built first, not just a wire.
3. **"What gates are we failing."** Partly available: `L.exams.sample` carries
   per-strategy gate detail (`"G1 doors 8/8 passed"`, `"KC1 ratio -945.15"`,
   `"DSR not scored at the judge (KC4/SPA is the door)"`), and the `gates` column
   renders a ✓/✗ string per row. What is missing is the **aggregate** — which
   gate fails most often across all attempts, which is the question asked.
   `data/trials/kc4_pool.jsonl` and `adaptive_apex/research/hansen_spa.py`'s
   `spa_decompose` ("which model won, and how far short the bar was") are the
   named sources.
4. **"A shadow simulation in the front end where we calibrate the gates."** No
   surface, and this is the largest of the four — a gate-calibration sandbox
   with the reasoning behind each threshold. Nothing in the UI approaches it.
   Relevant existing machinery: `research/monte_carlo.py`, `hansen_spa.py`, and
   the shadow bench referenced in the trial registry's note.

**Status: OPEN — build orders, four separate ones.** Item 3 is the cheapest and
answers the most; item 4 is a design piece that needs Hussain's specification
before any build.

### Added 2026-09-18 — refresh behaviour, the data page, and the governance-vault pages

Hussain's stated goal for this section, recorded because it sets the bar for
every entry below: *"What I'm trying to do here is retiring the use of Obsidian
and I should be able to get what I want from the front end."* The measurements
below say how far that is from true, in numbers.

**One of his four reads is wrong and is corrected first** — see B-062.

## B-061 — a refresh always lands on home, and the persistence helper it needs is already in use next door

**Basis: MEASURED**:

```js
let PG='home', inTick=null, showWhy=false, ...

localStorage refs for PG : 0
location.hash refs       : 0
```

The current page is a plain variable initialised to `'home'`. It is never
written to storage and never reflected in the URL, so **every refresh discards
where you were**, and no page in the app can be linked to or bookmarked.

What makes this worth filing rather than shrugging at: **the page already has
the helper and already uses it for a smaller preference.** The depth dial
persists across reloads via `LS72`/`LSet72`:

```js
let KLV=+(LS72('apexklv')||1);
function klvSet(n){ ... LSet72('apexklv',KLV); ... }
```

So the reading depth survives a refresh and the page you were reading does not.

**Status: OPEN.** Small fix, two lines, using machinery that is already there.
A `location.hash` route would additionally make every page linkable, which
matters for the Obsidian-retirement goal.

## B-062 — CORRECTION: the remedy branch is not a stub; it is fully live

**Basis: MEASURED** — Hussain asked me to check and confirm. **It is live, and
it renders real content.** `L.remedy` holds two genuine entries:

```json
[["fx crosses at T1 (2026-09-11)", "cost schedule was absent (registry no-default rule)",
  "remedy APPLIED 2026-09-11: interim schedules registered + ratified (addenda 266-267)"],
 ["T1 data freeze (2026-09-01..11)", "pinned run_on froze every daily cache",
  "remedy APPLIED 2026-09-11: calendar-advance fix + H76 freshness sensor (addenda 264, 268)"]]
```

Rendered check across six pages:

```
        fx-row  freeze-row  "remedy APPLIED"
data     true      true          true
gaps     false     false         false
strat    false     false         false
crew     false     false         false
home     false     false         false
work     false     false         false
```

Both rows render on the data page, with their causes and their applied remedies
and the ledger addenda that record them. This is one of the better-wired
surfaces in the register.

The data page generally holds up: 6 rows, **1** `moment()` stub, and a genuinely
signed action (`"Rank the needs — B7 first, then B1"` → `sign(...)`). `L.dataNeeds`
is live there too, carrying B1/B2/B7/B8 with status and ranking — **which is the
key [B-039] identified as the correct source for the money page's hardcoded
"Data we are not capturing" section.** The right data is already rendering
correctly one page away from where it is faked.

**Status: NOT A DEFECT — verified live.**

## B-063 — the constitution is 17 hand-typed clauses standing in for a 51-section vault

**Basis: MEASURED** — the page's clause store:

```
CL9: 17 clauses — C-1.1, C-1.2, C-1.3, C-2.1, C-2.2, C-2.3, C-2.4, C-3.1, C-3.2,
                  C-3.3, C-4.1, C-4.2, C-5.1, C-5.2, C-5.3, C-6.1, X-1
```

The real governance record, measured with the mandated tool
(`python tools/sectiongraph.py "$HOME/Documents/AMOS-vault" report`):

```
canonical sections   51
notes with refs      61
reference edges    1080

most referenced: §46 (258x), §3 (75x), §6 (61x), §5 (49x), §18 (40x),
                 §12 (39x), §4 (39x), §1 (37x), §2 (36x), §21 (34x) ...
```

**17 invented `C-x.y` ids against 51 canonical ARCH-06 sections.** None of the 17
exists in the vault (confirmed in [B-015]); none of the 51 appears in the UI
(the whole 590KB file contains no `ARCH-06`, no `§NN`, no vault path — [B-042]).

In fairness to what is there: the clause content is **well written and
substantive** — `C-1.1` carries four genuine depth levels, a `why`, a rejected
alternative (`alt`), and a named enforcing check (`enf`). It is good writing
about the right subject. It is simply not the constitution; it is a parallel one.

And each in-force clause renders its status chip in the healthy colour, so the
page presents as green while standing on a source that is 17/51 of the real one
and shares no identifier with it.

**Status: OPEN — build order, and the largest one in the register.** This is the
blocker for Hussain's Obsidian-retirement goal: the front end cannot replace
Obsidian while it shows a hand-maintained 17-clause copy instead of the vault.

## B-064 — the graph draws 12 edges of the vault's 1,080

**Basis: MEASURED** — the const page's graph section renders:

```
THE GRAPH — LOCAL BY DEFAULT, FINDINGS IN WORDS
Local | Global | depth 1 2 3 | edges: rests-on | teaches | amends
12 nodes · 12 edges
```

Against the vault's **1,080 reference edges** across **51 sections**. The graph
shows **1.1% of the real edge count**, and the nodes it does show are the 17
invented clause ids, so the overlap with the vault's actual graph is **zero**.

Hussain: *"I can't see so many of the vault items that should be reflected over
here."* Confirmed, with the ratio.

On backlinks — *"the backlinks are working which is good but again not all of
them are working"*: the 27 `vopen(...)` targets on the page resolve correctly
within `CL9` and the 7 curriculum entries, so the link mechanism itself is
sound. What is missing is not the mechanism but the corpus: there is no
`§`-reference graph in the page at all, so every vault backlink — all 1,080 —
is absent by construction rather than broken individually.

The tool to supply it already exists and is mandated for exactly this question:
`tools/sectiongraph.py … backlinks <N>`.

**Status: OPEN — build order.** Pairs with B-063; same source, same fix.

## B-065 — the depth dial works in a clause, is clamped in the list, and changes 1–5 characters page-wide

**Basis: MEASURED** — Hussain reported that clicking the four depth modes does
nothing. The truth is narrower and more specific.

**It works in the clause detail view.** Opening `C-1.1` and cycling all four:

```
Plain      : You can only ever risk money you actually have.
Practical  : Exposure never exceeds committed capital: no margin, no borrowing, no leveraged or inverse wrappers.
Technical  : Constitutional gate. 0 leveraged instruments are representable in the order path; the ticket renders the refusal where a venue would put its leverage control.
Everything : Amended by CA-001, which separated this from the old spot-only rule: the line is leverage, not instrument type. The universe may widen by admission; the exposure ceiling never moves.

all four distinct: true       (and every one of the 17 clauses has L.length === 4)
```

That is a real, well-graded escalation and it functions.

**It does not work at page level, which is where it was being judged.** Whole-page
text length across the four modes:

```
KLV=0 Plain       5137 chars
KLV=1 Practical   5141
KLV=2 Technical   5141
KLV=3 Everything  5142
```

All four differ, but by **one to five characters out of ~5,140** — imperceptible,
which is exactly why it reads as "nothing happens". The cause is in the list
renderer, which clamps the dial to two of its four positions:

```js
<p>${c.L[Math.min(KLV,1)]}</p>          // clause LIST  — Technical and Everything
                                        //                render as Practical
<p>${c.L[KLV]}</p>                      // clause DETAIL — all four honoured
```

So **half the dial is dead in the list view by construction**, and the content it
would show already exists and is already written.

**Status: OPEN.** Cheapest high-value fix in this batch: delete the
`Math.min(KLV,1)` clamp and the dial does what its four buttons promise.

## B-066 — depth is one field of four; the explanations never change, so 72% of a clause is fixed at every reading level

**Basis: MEASURED.** Hussain's challenge to [B-065]: *"the change is just one line
in the depth — what about the explanations under why the rule exists etc."* He is
right, and this is the larger half of the defect. B-065's clamp is one line; this
is a schema gap.

**Schema audit across all 17 clauses in `CL9`:**

```
field    array  string  array-lengths
id           0      17   []
pt           0      17   []
t            0      17   []
st           0      17   []
since        0      17   []
L           17       0   [4]        <- the ONLY depth-aware field
why          0      17   []         <- "Why this rule exists"
alt          0      17   []         <- "Alternatives ruled out"
enf          0      17   []         <- "How it is enforced"
dep         17       0   [0,1,2]
hist        17       0   [1,0]      <- array of pairs; the prose inside is single
```

**`L` is depth-graded in all 17 clauses. `why`, `alt` and `enf` are single strings
in all 17 and never vary.**

**Measured on an open clause (C-1.1), full body, all four depths:**

```
Plain       519 chars
Practical   572
Technical   630
Everything  654

Plain vs Everything: identical prefix 0, identical suffix 473
=> 473 of 654 characters (72%) are IDENTICAL at the two extremes of the dial
```

The invariant 72% is precisely the explanatory material:

> *Why this rule exists* | Leverage converts a wrong opinion into a solvency
> event. Everything else in the system is recoverable. | *Alternatives ruled out*
> | Position-limit-only governance (rejected — a limit you can raise under
> pressure is not a constraint). | *How it is enforced* | `sweep: "gate: leverage
> is the line" + "no perp controls anywhere"` | A rule with no test is a wish. |
> *Amendment history* | CA-001 — the spot-only conflation was split…

So the dial swaps the opening paragraph and leaves the entire reasoning, the
rejected alternative, the enforcement and the amendment history untouched at
every level.

**The worst case is the plainest one.** A reader on **Plain** is told *"You can
only ever risk money you actually have"* and then, unchanged, gets a raw test
assertion: `sweep: "gate: leverage is the line" + "no perp controls anywhere"`.
Developer-facing strings are rendered at the reading level explicitly designed
for someone who wants none. The dial's four names — Plain, Practical, Technical,
Everything — describe a promise the data cannot keep with one graded field.

**Why this matters more than B-065:** the clamp is a one-line deletion over
content that already exists. This is **51 missing strings** (17 clauses × 3
fields) minimum, each of which has to be *written*, not wired — and written well,
because the existing `L` gradations are good and set the standard. Whoever writes
them also has to decide what "Plain" means for an enforcement line: name the
behaviour in words, or say nothing and hide the row.

This also generalises beyond the constitution. The same single-string pattern
holds wherever the page offers a depth control — see [B-025], [B-028], [B-046],
[B-052]: a general answer rendered where a specific one belongs. **The depth dial
is the fifth site of that family**, and the largest.

**Status: OPEN — build order, content not code.** Sequence: B-065's clamp first
(free, makes the existing gradation reachable), then this. Note the vault
question underneath it ([B-063]): if the constitution is to come from ARCH-06
rather than from `CL9`, these 51 strings should be written against the vault
sections, not against the 17 invented clauses — **so B-063 should be ruled before
anyone writes them**, or the writing is done twice.

---

# DISPOSITIONS — 2026-09-18 build session

Hussain, this session: *"do proper research on how to fix it and make sure we
don't make any false claims. whatever needs building on the front end we should
do it in this session, for whichever designs the backend is missing, that should
get added to the build order as well."*

Research: `research/UI_FIX_PLAN.md`. Build order: `research/UI_BUILD_ORDER.md`.

## Gate evidence — measured, before and after

```
BEFORE (recorded before the first edit)
  node scripts/charter_audit.js  ->  AUDIT GREEN
  node scripts/sweep.js          ->  304 PASS, SWEEP RED — 2 failures

AFTER (all edits applied)
  node scripts/charter_audit.js  ->  AUDIT GREEN
  node scripts/sweep.js          ->  304 PASS, SWEEP RED — 2 failures   (identical)
  python scripts/check_contract.py -> INVARIANTS GREEN · REPLAY GREEN · CHECK GREEN
  20 pages × 2 viewports in Chromium -> ZERO page errors
  horizontal overflow at 390px -> scrollWidth 390 = clientWidth 390 (was 457)
```

**No claim of "sweep green" is made.** The two failures are B-001/B-002, which
are ruling-blocked and untouched. The bar set at the start — *304 passes stay
304 or rise, failures stay at 2 or fall* — is met exactly.

**`verify/gate4.spec.js`: 9 passed, 2 failed, 1 skipped.** Both failures are
`toHaveScreenshot` **pixel diffs only** (18,819 px, ratio 0.01, on
`page-overview.png`); every functional assertion in those two tests passed. The
baselines encode the old rendering — *13% of the road*, *Sep 16*, *WIP cap
holding*, *THURSDAY, 3 SEPTEMBER 2026* — all of which were the defects. **The
baselines are NOT re-approved here.** `playwright.config.js` states they are
pinned to the owner's box and warns against "fixing" diffs; re-approving a
visual baseline is an evidence act, so it is Hussain's. The command, when he
wants it: `cd verify && npx playwright test gate4.spec.js --update-snapshots`.

## Correction to [B-065] — my own error, found while verifying

**[B-065] is wrong as filed, and the fix I made for it is inert.** I reported
that the clause list clamped the depth dial with `c.L[Math.min(KLV,1)]`. The
clamp is real, but it sits in **`vConst`, which never renders** — the page
dispatch is `X67={const:vVault,…}`, and `vConst` has exactly one occurrence in
the file, its own definition. I edited dead code.

Measured in the **live** vault view (`vVault` → `vnote`), before and after —
unchanged by my edit:

```
Plain 519 · Practical 572 · Technical 630 · Everything 654 chars — all four distinct
```

The live clause view already honoured all four levels. **So the whole of
Hussain's symptom is [B-066]**, not B-065: only `L` is depth-graded, while
`why`, `alt` and `enf` are single strings, leaving **473 of 654 characters (72%)
identical at Plain and Everything**. That is a content build (build order D1),
not a one-line fix.

The `vConst` edit is left in place with its comment, marked dead. B-065's status
becomes: **clamp corrected in an unrendered function; no user-visible change;
superseded by B-066.**

## FIXED and verified in a browser this session (34)

| # | What changed | Verified by |
|---|---|---|
| B-003 | `L.alive` bound to the crew health shelf | word "alive" now present on the page (was zero occurrences) |
| B-006 / B-034 | road figures read `L.money`; the `100000-13420` literal is gone from both `etaMath` and `dialDet` | renders **0% of the road to £100k** (was 13%) |
| B-007 | milestone and tile read `L.verdicts.due` | renders **none scheduled** (was "first verdicts Sep 16") |
| B-008 | WIP caption derived from `open` vs `cap` | renders **over the WIP cap — nothing new starts** (was "WIP cap holding" over 335-of-8) |
| B-009 | masthead reads `L.meta.emitted_at`, not the first ISO in `asOf` | **FRIDAY, 18 SEPTEMBER 2026** (was THURSDAY, 3 SEPTEMBER 2026) |
| B-010 | greeting formatted from the emit stamp | `"tember"` literal deleted — no longer breaks on 1 October |
| B-011 | all five KPI tiles navigate, keyboard reachable | `nav('gaps'/'crew'/'strat'/'work'/'rules')` on each |
| B-012 | the two "full build" toasts name what is missing | — |
| B-016 / B-026 | `gDo()` guarded; `necessity()` claims a blocking decision only when one is emitted | no longer throws on `L.tasks === []` |
| B-018 | run history no longer bound to runbooks/work orders | `RUNS.length = 0`, section states the absence (was 6 non-runs with `sim:false`) |
| B-019 | unreachable timer-driven VERIFIED branch deleted | sweep unchanged at 2 failures |
| B-020 | drill-in chevron removed with the dead rows | — |
| B-022 | inbox state persists per device via `LS72` | survives reload: `READ · 1` |
| B-023 | inbox grouped unread → read → saved → archived | `NEEDS YOU · 7 / READ · 1` after marking one read |
| B-024 | rows expand to all three emitted depths | `Plainly / With numbers / Everything` present |
| B-028 | Reply ≠ Quote; "Why this?" reads each post's own `why` | — |
| B-029 | "Run a check now" no longer claims *pass · receipted* | — |
| B-030 | report-card state derived, not the literal "live" | — |
| B-031 | `PARTREP` demoted below the honest default | an unmatched part now says "not measured" |
| B-039 | "Data we are not capturing" reads `L.dataNeeds` | a bought feed can now appear |
| B-041 | the fabricated "£23 of room" removed | states the distance is not emitted (data: build order A3) |
| B-043 | approval queue no longer filled with INBOX items | `PENDR.length = 0` (was 8 cards with blank diffs) |
| B-045 | notebook search searches 61 emitted records | `"zzzqqq-not-real"` → **No match**; `"S-BG-0238"` → the strategy; `"C-1.1"` → drift chain + clause |
| B-047 | "at zero harness runs" badge derived | reads 0, not the literal 2 |
| B-048 | narrow-width overflow fixed in CSS | **390 = 390** at iPhone width (was 457) |
| B-049 | `hash:'sha256:demo…'` removed | states the chain hash is not emitted per receipt |
| B-050 | Check / Try / Experiment write nothing | no more false receipts in an append-only ledger |
| B-051 | the lab section is labelled a 4-row sample | — |
| B-053 | learners heading counts the array; empty reads "none yet" | no longer "nine report cards … all ✓" over `[]` |
| B-056 | `stClass()` accepts both stage vocabularies | Live path / Exam road / Retired return rows again |
| B-057 | the "+£650 · max DD -3.4%" literal deleted | states nothing is allocated |
| B-058 | build-queue chips set the filter, colours via `stClass` | — |
| B-059 | `L.alloc` surfaced beside Allocation | — |
| B-061 | current page persists (`LS72` + hash route) | reload on `feed` returns to **feed** |

**One structural fix worth naming:** `feed67` existed **twice** — a base
definition and a v76 `feed67=function(){…}` override carrying a second copy of
the row markup. The override was the one rendering, and it still called
`inboxSet(index,…)` after the base moved to title keys, so every click wrote a
junk storage key and changed nothing. Both now delegate to one `inboxBody()`.
That is R-002 inside the UI file, and it is worth checking whether other `vXxx=
function(){…}` overrides hide the same duplication.

## NOT fixed — and why

- **Build order (22):** `research/UI_BUILD_ORDER.md`, tiers A–D. Each names the
  register entry, the missing key or store, and what the UI says meanwhile.
- **Rulings (5):** B-001, B-002, B-005, B-017, B-021, plus E5 (which stage
  vocabulary is canonical — `stClass` is a bridge, not an answer).
- **Not defects (2):** B-054 (field trace, 0 mismatches), B-062 (remedy branch,
  verified live).
- **B-040** deliberately left as-is: the data exists
  (`data/health/opportunity_list.json`) but inventing a key shape here would
  prejudge the CR. Build order A1.

---

## B-067 — a key the backend stops emitting silently reverts to the 2026 fixture

**Basis: MEASURED. Found by break-testing this session's own fixes** (R-UIFIX),
not by reading the page. **Not caused by any fix here** — `Object.assign` predates
them — and **more serious than anything else in this register**, because it is
silent, conditional, and reinstates the exact fabrications that were removed.

`pullL()` merged rather than replaced:

```js
Object.assign(L, j);  adApply();
```

So a key missing from `/l.json` kept its in-file fixture value and rendered as
live. Measured with the bridge on a scratch state dir, `money` removed:

```
served L has money key?   no
page L.money after merge: {"total":13420,"goal":100000,"month":980,"pace":18}
IN THE BOOK reads       : £13,420
road line reads         : 13%
```

No `[SIM]` badge, no stale marker, nothing to say a key was missing — and the two
figures are precisely [B-006]/[B-034]. **Every fix in this session would revert
the moment its key stopped being emitted.**

**Why nothing caught it.** `mc_adapter.js`'s P2 ABSENCE runs the *adapter* in Node
against a freshly built `L`; it never exercises the *page's* merge. Two harnesses,
one blind spot between them.

### Fixed — and the fix was itself revised under break-test

- **M1 (prune by delete)** exposed **27 render sites** that throw when their key
  is absent (`crew67 workorders.some`, `gaps67 escal.chart`, `rules67 trials.eff`,
  `vData remedy.map`, `vWork runbooks.map`, …). That verdict condemned M1: it
  traded a silent lie for a dead page.
- **M1b (prune to a typed empty, recursively)** shipped instead. A key absent from
  the payload is replaced by an empty of its **own declared shape** — a constant in
  the file, not invented data — and recorded in `LGONE`. Nothing throws, nothing
  shows a fixture. Top-level emptying alone still left 10 nested reads throwing
  (`L.drift.chain`, `L.money.total`, `L.goal.milestones`); the recursion closed them.

**Verified after the fix**, same probe:

```
page L.money after merge: {"total":0,"goal":0,"month":0,"pace":0}
IN THE BOOK reads       : £0
road line reads         : not set
fixture 13,420 on page? : false
```

**Gates after:** sweep 304/2 (baseline), charter_audit GREEN, mc_adapter GREEN
(N=300), **mc_render GREEN** (N=30, PR2 over 58 keys × 11 pages), check_contract
GREEN, 20 pages × 2 viewports with zero page errors.

**Status: FIXED.** Residual, stated: a neutralised numeric leaf renders `0`, which
reads as a value rather than an absence. `LGONE` records which keys are affected
so a surface can say "not emitted"; **consuming `LGONE` at each surface is not yet
done** and is carried as build-order work.

## B-068 — 27 render sites die if their key is absent (masked until now)

**Basis: MEASURED** — the M1 run above named each one. M1b stops them throwing, so
this is no longer a crash; it is now a **quality** item: those sites render an
empty shape rather than saying the key is not emitted.

**Status: OPEN — build order.** Each site should consult `lgone(key)` and state the
absence. Listed rather than silently absorbed, because M1b makes them *safe*, not
*honest*.

## B-069 — every component row opened the WRONG component's dossier, or none

**Basis: MEASURED.** Found while implementing [B-051]. Hussain's symptom — *"the
first roughly 5, 10, 15 components have a pop-up, then after that it
disappears"* — had a mechanism, and it is worse than a missing pop-up.

`vParts` renders `L.components.registry` (**365** rows) and passes each row's
index to `dossC(ci)`. `dossC` indexed **`CATALOG50`** — the 50-row hardcoded
fixture. Measured before the fix:

```
row   0 "compliance/admission.py"        -> dossC(10)  -> dossier headed "KK librarian"
row   3 "compliance/eligibility_registry" -> dossC(13)  -> dossier headed "Targeting stamper"
row  49 "health/gate_measurement.py"      -> dossC(99)  -> THREW  (no dossier)
row  60 "health/prediction_pipeline.py"   -> dossC(110) -> THREW
row 200 "runtime/lesson_ledger.py"        -> dossC(284) -> THREW
```

So the first ~50 rows opened a dossier showing **another component's** health,
authority, attestation and work orders, and every row after them opened nothing.
The rows are sorted before rendering, so which wrong component you got depended
on the sort — it was not even a consistent offset.

**Fix, and a note on how it was reached.** The obvious repair — point `dossC` at
the registry — turned the sweep from 304/2 to **303/3**: `scripts/sweep.js:449`
looks up `CATALOG50.findIndex(… 'Cost forecaster')` and passes that to `dossC`,
so the check encodes the CATALOG50-indexed contract. Under R3 a check may not be
changed to accommodate a build. **The caller was fixed instead of the callee:**
`dossC(ci)` keeps its original contract, a new `dossReg(ri)` resolves the
registry, both delegate to one `dossRow(c)`, and `vParts` calls `dossReg`. No
check was touched and the sweep returned to **304/2**.

**Verified after:** every sampled row opens its own record —
`compliance/admission.py` → `compliance/admission.py`; rows 49, 60 and 200 open
instead of throwing.

**Pinned by a new permanent check:** `mc_render.js` **PR4 IDENTITY**, which
samples across the whole table (head, quarter, middle, tail) and requires each
row's dossier title to match its own name. Proven to bite via
`--plant-dossc`, which restores the wrong index and drives 6 violations.

**Status: FIXED.** [B-051] is reframed by this: the missing lab buttons were the
visible symptom; the wrong-index bind was the defect.

---

# DISPOSITIONS — break-test pass, 2026-09-18 (second build block)

Method as ruled: graded research (`research/R-UIFIX.md`) → break-test → MC →
scenario cross-check → implement, modular, step by step.

## New permanent gate: `verify/research/mc_render.js`

`mc_adapter.js` covers the LIVE-ADAPTER block; **32 of this session's 36 fixes
are render-site changes it cannot see.** `mc_render.js` closes that: it serves a
generated ledger from a scratch `APEX_STATE_DIR` (the mechanism gate4/gate5/
replay already use), drives the real page in Chromium, and asserts through the
rendered output — so it sees inline templates that have no function to extract.

| Property | What it catches |
|---|---|
| **PR1a** FORBIDDEN | 14 fabricated literals removed this session, on any page, under any ledger — plus 2 source patterns (`}tember.`, `100000-13420`) checked with comments stripped |
| **PR1b** COMPUTED | road % must equal `round(100·total/goal)`, WIP tile and caption must follow `open`/`cap`, over N seeded money/wip shapes |
| **PR2** ABSENCE | every key removed one at a time × 11 pages: no throw, no fixture value, key recorded in `LGONE` |
| **PR2b** UNDEFINED | no page may render the literal "undefined" |
| **PR3** SENSITIVITY | change a key, the rendered text must change |
| **PR4** IDENTITY | a table row must open **its own** record, sampled head/quarter/middle/tail |

Two plants prove it bites: `--plant` (restores the `13420` constant → RED on
PR1a-src, PR1a and PR1b with the exact expected-vs-actual) and `--plant-dossc`
(restores the wrong dossier index → 6 PR4 violations).

## Found by break-testing, not by reading

- **B-067** — `pullL` merged instead of replacing, so a key the backend stopped
  emitting reverted to the 2026 fixture and rendered as live (**£13,420**, **13%**).
  Fixed (M1b, prune to a typed empty of the declared shape, recursively).
  **The first fix was wrong and the harness said so:** prune-by-delete exposed 27
  render sites that then threw — trading a silent lie for a dead page.
- **B-068** — those 27 sites, now safe but not yet honest. `LGONE` is surfaced in
  the masthead ("3 KEYS NOT EMITTED THIS TICK (MONEY, GAPS, UNIVERSE) — THOSE
  SURFACES SHOW EMPTY, NOT STALE"); per-site wording remains build-order work.
- **B-069** — every component row opened the **wrong** component's dossier
  (first ~50) or threw (the other ~315). Fixed by changing the **caller**, not
  the callee, so `scripts/sweep.js:449`'s contract was left untouched.

## Also built this block — Tier-A binds of already-emitted keys

| Item | Was | Now |
|---|---|---|
| **A6** [B-040] | 3 literal "edges we missed" rows | `L.edge` — the ruled opportunity list (22 entries replayed), crowding, the G6-2 definition, the predictor absence |
| **A7** [B-038] | 5 literal gaps, 3 toasts asserting uncheckable facts | `L.gaps` — 4 cost schedules UNMEASURED, 3 T2 budgets NOT VIABLE with real floor/ceiling figures |
| **A8** [B-012] | "there is no changes page yet" | `L.changes` — addenda 306/307/308, dated, in the existing sheet |
| **A9/A10** [B-060 1,3] | absent | `L.loops` on the strategies page: **"12 final passes / 2844 judged failures"** and **"failing doors: cost_speed_limit 479, sample_sufficiency 478, drawdown_envelope 408"** |

## Gates — measured, not asserted

```
BEFORE this block          AFTER this block
sweep    304 PASS / 2 FAIL sweep    304 PASS / 2 FAIL   (unchanged)
audit    GREEN             audit    GREEN
mc_adapter GREEN (N=300)   mc_adapter GREEN (N=300)
—                          mc_render  GREEN (PR1-PR4, 58 keys x 11 pages)
```

**One regression occurred and was cleared inside the block.** Pointing `dossC`
at the registry took sweep to 303/3. Under R3 the check may not be changed to
suit the build, so the caller was fixed instead and sweep returned to 304/2.
Recorded because it happened, not because it survived.

---

# DISPOSITIONS — 2026-09-18, third session (rulings E1 / E5 / B1, then Tier A)

Research: `research/R-RULINGS.md`. Baseline re-measured before any edit and
matched the handover exactly: sweep 304/2, audit GREEN, mc_adapter GREEN
(N=300), mc_render GREEN (PR1–PR4), check_contract GREEN on its first run.

## B-001 / B-002 — E1 RESOLVED (self-resolved; on Hussain's §46.3 review list)

*Dated disposition, 2026-09-18.* Route (b) of E1 — "satisfy via the executor" —
is **not a real option**: the sweep replaces `setTimeout` with its own `timers`
array and `fetch` with a rejecting promise (`sweep.js:23,25`), so no venue can
ever reach it; the only mechanism that could put `OPST['CMD-001']` at 6 is a
page-local timer chain, which is the lie the charter forbids and B-019 deleted.
A pass would measure the harness — ARCH-06 §46.3 (c), and (b) besides.

- **B-001 REMOVED** under §46.3 — *"Removal is engineering's to make, with
  evidence recorded at the time … reviewed before the stage … is exited."* In
  plain terms: the check could only go green if the page faked a venue
  verification. Its INTENT (a command reaches VERIFIED and files a receipt) is
  sound and is registered **BLOCKED** on C1 plus a venue-bearing harness
  (`mc_render.js`, which can fixture a chain receipt through the real bridge).
  Reversal: if a venue-less pass is ever shown possible without fabrication,
  the check returns.
- **B-002 REPAIRED** — oracle byte-identical (`RCP[0].sim===true`); its driver
  moved from the dead lifecycle to a direct `sign()` under the fixture (§46.3
  (a): no branch of its oracle could fire). **The verdict moved FAIL→PASS.**
  §46.3 says a moving verdict is a §51 matter, not a repair; stated rather than
  hidden, and on the same review. One edit reverts it.
- **Replacement check, S2 from law:** after three clicks and every pending
  timer fired, no command's state exceeds 1, `RUNS` is unchanged, `rcpN` is
  unchanged. **Proven to bite:** a scratch copy of the page with
  `setTimeout(()=>opSet(id,6),10)` restored in the stage branch fails it
  (`SWEEP RED — 1 failures`).

**Prediction recorded before the run: 306 PASS / 0 FAIL.** Measured:
**306 PASS / 0 FAIL — SWEEP GREEN.** Audit GREEN, mc_adapter GREEN;
check_contract RED on its second consecutive run with `seq` unchanged at 3602
(B-005, not a regression).

**Status: B-001 CLOSED (removed, §46.3). B-002 CLOSED (repaired). E1 self-resolved.**

## B-070 — the live records page renders the four FIXTURE receipts as verified

**Basis: MEASURED** — real bridge on a spare port, Playwright, `nav('rules')`,
`LSRC === 'live'`:

```
on screen: inp-0451  Ratified R-CL-26 — crypto majors treatment          ✓✓   12 Jun
           inp-0448  Kill switch drill — all-flat executed and reversed  ✓✓   28 Aug
           inp-0447  Reversal of inp-0446 — cancelled protect on ETH-USD ✓✓   27 Aug
           inp-0446  Paper protect £200 ETH-USD @ 2,980                  ✓✓   27 Aug
           "1 correction on file"
RCP rows : st=2 (renders as 'verified'), sim=null (no SIM badge)
L.receipts.recent : rcp:35e067b89d19, rcp:0444cd622391, … (the MX-07 chain, 8 rows)
'inputs' in L     : false
```

Two registers are being conflated and one is invented. `L.receipts` (CR-027) is
the MX-07 chain — fills and drills — and it feeds the masthead count. The list
under *"Receipts & corrections — nothing is ever scrubbed"* is `RCP`, the
**signed-inputs** register, which on the live page is still the in-file
fixture: nothing replaces it at load (`pullL` prunes `L`, not `RCP`), and the
bridge's own `state/inputs.jsonl` (25 rows) reaches no surface. So a reader is
shown a kill-switch drill and an ETH protect that never happened, each wearing
`✓✓ verified` — the exact word the charter reserves for the venue — and a
"correction on file" that is a fixture reversal.

Worse in kind than B-049 (which lived inside these same rows): that was a fake
hash on a record; this is fake records.

**Status: OPEN — build order (CR-030).** The signed-inputs ledger must flow
through `L` (charter law 1 forbids a second data route): the emitter already
reads `<charter>/contract/changes` and can read `<charter>/state/inputs.jsonl`
the same way. Emit `inputs {count, recent[]}`; seed `RCP` from it on live and
prune the fixture rows exactly as `L`'s keys are pruned (B-067's mechanism).

*Dated correction, 2026-09-18 (same session, B-070):* the entry above says
the bridge's `state/inputs.jsonl` holds "25 rows". **Wrong.** Measured: the
live ledger holds **1 row** (`inp-0001`, a session-2 smoke-test preference,
`sim:true`). The 25 was `check_contract.py`'s REPLAY row count, which replays a
fixture ledger, not the live one. The finding stands unchanged — four fixture
receipts render as verified on the live page — and the honest live list is one
row, not twenty-five.

## E5 RESOLVED (self-resolved) — B-056 closed properly, and the bridge was wrong on the spec

*Dated disposition, 2026-09-18.* The tester's vocabulary is canonical
(`research/R-RULINGS.md`). The regex `stClass` that closed B-056 on
2026-09-18 was not only a bridge: it filed `HOLDING_AT_T1` under **Live path**
because the string contains `T1`. A strategy held at T1 paper because T2 sizing
was NOT VIABLE is still on the exam road. Replaced by a declared map from the
tester's enum (the states `scripts/t2_live_run.py` writes, the checker's known
set, the emitter's default `T1 paper`) with a **visible `Unmapped` bucket** for
any state outside it. `CR-028` proposes the fixture's own words follow.

**Prediction recorded before the run:** Exam road lists the `HOLDING_AT_T1`
rows (I wrote *four*, reading `t2_status.json`), Live path empty, Retired the
`REFUSED` rows, no unmapped bucket. **Measured:** Exam road **3**, Live path
**0** (was 3, wrongly), Retired **5**, Unmapped absent, every row in exactly
one bucket. The count miss is mine: one held strategy has no metrics and is
not emitted, so `L.strategies` carries three, not four. The partition
property is what the harness pins (`mc_render` PR5; `--plant-stclass` goes RED
with the exact misfile named).

## B-041 — CORRECTION: recorded FIXED on 2026-09-18, and it was not

*Dated correction, 2026-09-18 (third session).* The FIXED table above says
*"the fabricated '£23 of room' removed — states the distance is not
emitted"*. **Measured live before any edit this session: `£23` and `£150`
both on the money page.** The earlier fix landed in the MODE SHEET's copy of
the kill board (`modeSheet()`), not in `gOwner2`'s; and `mc_render`'s
forbidden string read **"£23 of room"** while the page said **"£23 room"**,
so the harness could not see it — a forbidden string that does not match the
page is theatre. Both spellings are listed now, and the row is gone: the
board reads `L.envelopes` (per-class floor / ceiling / used / headroom / state
/ basis, emitted) and states the one distance that is not emitted (A3b).
**Status: FIXED — this time measured on the live page (`£23`: absent).**

## B-071 — the mode sheet's kill board was three literals, reachable from every page

**Basis: MEASURED** — `modeSheet()` opened on the live page:

```
Machine book   paper · limit 8% · now −1.2% — 6.8% of room     6.8%   (green)
Drill history  28 Aug — all-flat executed and reversed · time-to-flat 2.1 s measured   ✓
```

The chip that opens it sits in the header on every page. A limit, a current
drawdown, a room figure, a drill date and a measured time-to-flat — none in
any key. **Fixed:** Machine book reads `L.perf.dd_now` (the same key the
money page's board reads); Drill history reads the newest `kind:'drill'` row
on the MX-07 chain (`L.receipts.recent`, and there IS one: 2026-09-16) and
says time-to-flat is not a measured key. `mc_render` PR1a now opens the mode
sheet before scanning, so its literals are inside the gate. **Status: FIXED.**

## B-072 — "Sep 16" survived on fourteen render sites after B-007 fixed two

**Basis: MEASURED** — a text scan of every page on the live bridge found
`Sep 16` on ops, strat and gaps after B-007's fix (home tile + milestone
line). Source grep: 14 render sites on audited pages — the crew shelf
(`'Sep 16 · provisional'`, three `crew67` overrides), the road projection
(`unproven until Sep 16`, `first batch Sep 16`), the five meters
(`'Sep 16'`, `'12 days'` to a date two days past), the home rows, the investor
lens, and `CMD-004`'s subtitle. All now read `nextVerdict()` (B-007's own
helper) or an honest static description. Left as found, by ruling: three on
trade/shadow (D-1, parked) and one in the dead `PARTREP` table. Pinned by four
new forbidden phrasings. **Status: FIXED on the audited pages.**

## B-070 — FIXED (emitter + UI), measured live

`L.inputs` is emitted from the bridge's own ledger (OneClick
`l_emitter._inputs`, CR-030). On live `RCP` seeds from it, rows signed this
session stay on top until a tick carries them back, and the fixture rows go.
Measured after: `RCP = [inp-0001 · theme=dark · 2026-09-11 · SIM · queued]`,
fixture strings absent, `0 corrections on file`, and the venue chain listed
beneath with its hashes (`35e067b89d19… · prev 0444cd622391…`). Plant
`--plant-rcp` (seeding disabled) brings the fixture back and PR1a goes RED.

**Residual, filed as B-073:** `sign()` mints a new input's id as
`'inp-0'+rcpN`, and `rcpN` seeds from **`L.receipts.count`** — the venue
chain's row count. Two registers conflated again: the next signed input would
be `inp-09` beside the ledger's `inp-0001`. The id belongs to the bridge, which
should assign it on POST. Not changed here; build order A12.

## A2 / A3 / A4 / A11 — dispositions

- **A2** — `receipts.recent[]` now carries `hash`, `prev_hash`, `seq` (the chain
  row already had them). The records page lists the chain with short hashes;
  `inspC` shows them in full. `inspR` (signed inputs) says plainly that inputs
  are not hashed. **DONE.**
- **A3** — the money page's board binds `L.envelopes`; the per-strategy
  stop-out distance is a stated absence (**A3b** on the build order: R-CL-16 via
  `research/drawdown_limit.calculate` per paper leg). **Bind DONE; A3b open.**
- **A4** — resolved as *confirm none should exist until something is
  allocated*: the paper book (`L.perf`) is shown beside the empty allocated
  set, labelled paper, never as the portfolio. **DONE.**
- **A11** — `asOf` is one date; the tester cycle is `meta.tester_cycle`
  (`loops.cycle_on` went CHECK RED: the schema closes `loops`). **DONE at the
  emitter**; no UI consumer read the cycle.
- **A5** — blocked on C1; the honest empty stays. **Not started, by finding.**

## Gates after this tier

```
sweep          306 PASS / 0 FAIL — SWEEP GREEN
charter_audit  GREEN  (went RED on 5 checks when inputs/vault were added to the FIXTURE:
                       a fixture key is a contract key. Reverted; they arrive from the emit
                       alone and are deleted outright when absent; the three CRs indexed)
mc_adapter     GREEN (N=300)
mc_render      GREEN — PR1–PR5; --plant-stclass RED (2), --plant RED (5); --plant-rcp: below
check_contract GREEN on a fresh emit (seq 3669); RED on its second consecutive run (B-005)
```

*Dated correction, 2026-09-18 (same session, B-070 and the "Gates after this
tier" block):* the sentence "Plant `--plant-rcp` (seeding disabled) brings the
fixture back and PR1a goes RED" was written BEFORE the plant was run, and it
was **wrong**: measured, the planted run stayed **GREEN**. Cause, in the
harness, not the page: PR1a read the rendered text of the HOME page only (plus
the mode sheet), and the fixture receipts render on the RECORDS page. A
forbidden string on a page the scan never visits is theatre — the same class
as the "£23 of room" spelling above, one level up. PR1a's first trial now
walks every page in `PAGES` before scanning. Re-measured below.

**Re-measured after widening PR1a:** full run GREEN (PR1–PR6, 60 keys × 11
pages, 51 vault sections); `--plant-rcp` → RED, four violations, each naming a
fixture receipt on screen. `--plant-vault` → RED (51 of 51 sections missing).
`--plant-stclass` → RED (2), `--plant` → RED (5). Every plant now bites.

# DISPOSITIONS — 2026-09-18, rulings given and the signed CRs applied

Hussain ruled one by one (OneClick addendum 314): **E1 ratified** ("Ratify
both"); **CR-028, CR-029, CR-030 SIGNED**, CR-029 with both residuals — the
curated 17-clause layer KEPT, keyed to a §NN and labelled a summary; a
read-only, local-only body route ALLOWED.

Applied, measured:

- contract **1.11.0**, 61 fixture keys (`inputs`, `vault` declared as typed
  empties), `l.schema.json` regenerated with `strategies[].st` as the tester's
  enum (declared in the extractor — an enum cannot be derived by example);
  the demo `STR73` rows and `STAGES` migrated (10 words); `ST_MAP` lost the
  design-time words. Sweep's version pin moved with the signed bump.
- **charter law 1 amended** (CHARTER.md, CLAUDE.md): one read-only exception,
  `GET /vault/<note>.md`, verbatim display only, never parsed into a fact,
  never cached in `L`, never written. Bridge route added (traversal refused,
  `.md` only, under the vault root). The const page shows a section's body
  verbatim, escaped, unrendered — measured live: §46, 26,246 characters,
  "46.3 REGISTRATION" on screen, contract 1.11.0 in the emit.
- census documents (SKILL, SESSION_INSTRUCTIONS, FIRST_SESSIONS, WORKSHEET,
  CHARTER index) moved to 61 / 1.11.0; charter_audit GREEN again.

Gates: sweep 306/0 · audit GREEN · mc_adapter GREEN · mc_render GREEN
(PR1–PR6 incl. the body check) with `--plant-body` RED (1) · check_contract
GREEN on the fresh emit ("matches contract 1.11.0, 62 required keys").

**Still open from this track:** keying the 17 curated clauses to their §NN
(content research — D1 prep, now unblocked), B3 (drift against the vault),
B4 (rules store; not a vault writer), A3b, A12, Tier C.

# DISPOSITIONS — 2026-09-18, Tier B closed: clauses keyed, drift walks the vault, approvals write to the ledger

Method as ruled: research graded from the vault's own lines, predictions
written before each harness run, a plant for every new property.

## Clause keying (CR-029 signed: "kept, keyed") — DONE

Each of the 17 curated clauses now carries `sec` (an ARCH-06 section), `rec`
(a charter record) and `key_basis` (the vault line found, verbatim). Measured:
**13** summarise a section (§3, §12 ×4, §18, §29, §31, §35, §43, §46, §51,
X-1→§3), **3** rest on a charter record only (C-1.2 CA-002, C-2.1 the
screen-on-touch obligation, C-5.1 law 7 — no ARCH-06 section states them;
searched 2026-09-18), **1** rests on nothing found: **C-5.2 "Weight follows
importance"** — a page-design preference pinned by one sweep check. Per
CR-029's signed text it is **retired** (kept on the record, marked, never
deleted). C-2.3's enforcing check named the sweep assertion E1 removed; it
now names the replacement. Pinned: `mc_render` PR7 (`--plant-key` → RED,
"C-6.1 keyed to §99, which the vault does not carry").

## B3 — drift against the vault (B-015 / B-032) — DONE

The drift section reported "6/6 chains complete" over six invented ids. The
emitter now WALKS the vault: per canonical section, the code files citing
`§N` (adaptive_apex / scripts / tools — 528 files), the test files citing it
(318), the packages the RATIFIED governance register maps to it, and a state
in words. Measured live, 51 sections: **29 implemented and pinned · 6
implemented but pinned by no test (§11, §12, §20, §22, §24, §50) · 9 governed
by the register only · 7 cited by no repo artefact (§26, §38, §42, §45, §47,
§48, §49).** Limit stated in the emit: prose citations ("section 46") are not
counted. The six hand-declared CR-008 chains stay, labelled as what they are.
Pinned: PR8 (`--plant-walk` → RED, every uncited section named as missing).
The first PR8 draft read the records page; the panel lives on HOME's desk
panel — corrected, recorded.

## B4 — the rules store an approval writes to (B-044) — DONE, and a blindness found

**The store is the bridge's own append-only inputs ledger** (charter law 6),
projected by the emitter; nothing new was built to hold it and nothing writes
the vault. A PROPOSED CR becomes an inbox row with a REAL diff (`TODAY:` /
`IF SIGNED:` from the CR's own "What changes"); the approval card is built
from that; "Approve" files a receipt whose payload names the CR, the toast
says **nothing is merged here** — the CR's status line and the ledger addendum
are the record — and the emitter reads the filed signature back from the
ledger on the next tick so it survives a reload.

**Found on the way, fixed, tested:** `_cr_counts` read a CR's FIRST LINE for
"PROPOSED", and every real CR carries its status on line 3 — so no real draft
ever reached the owner's task list or the approval queue. The queue was blind
by construction, which is why B-043 saw only inbox items in it.

Pinned: PR9 (a served PROPOSED CR must become a card with its IF SIGNED text,
approving it must file `Ratified CR-…` and must never claim a merge;
`--plant-merge` → RED). Forbidden: "Merged into the constitution".

## Gates after Tier B

```
sweep          306 PASS / 0 FAIL — GREEN
charter_audit  GREEN
mc_adapter     GREEN (N=300)
mc_render      GREEN — PR1–PR9; plants key/walk/merge each RED
check_contract GREEN (contract 1.11.0, 62 required keys)
OneClick suite 4,528 passed / 7 skipped / 1 failed = test_l_metamorphic byte-identical
               (passes in isolation; the live-store flake, addendum 312 correction)
```

# DISPOSITIONS — 2026-09-19, rulings E2/E3/E4/C7/C8 built (OneClick addendum 317)

- **B-005 / E2 — CLOSED.** `gen_invariants.py` (the generated checker's
  source, not the generated file — the first edit went into the generated
  file and was overwritten by the next contract check, recorded here): an
  UNCHANGED seq prints "seq unchanged since the last check (N) — no new emit,
  not a regression" and stays GREEN; a LOWER seq measured RED. Two
  consecutive `check_contract.py` runs: GREEN, GREEN.
- **B-017 / E3 — CLOSED.** The desk panel's claim tiles route to the page that
  owns them: money and pace → the money page, system state → crew, "Why not
  real money yet?" → the records page's authority record (no route page
  exists; said in the title). Popovers that only explain provenance stay.
  PR11 (the money tile lands on `gaps`).
- **B-021 / E4 — CLOSED.** The run-room register enumerates the emit's own
  absences: keys not emitted this tick (`LGONE`), values the emit declares as
  not reporting / store absent (measured live: 13 values across heartbeats,
  gaps, alive, workorders, nearmiss, verdicts), vault sections no code cites.
  The page's self-check stays beneath, labelled as such. PR10
  (`--plant-register` → RED: "money deleted from the emit but the register
  reads 'every declared key arrived'").
- **B-035 / B-036 / B-037 / C7 — earned cap built as ruled.** Earned = the
  class envelope's ceiling where the T2 gate says VIABLE, else £0; the
  appetite's use% is a declared a-priori fraction; per-class rows carry the
  gate's basis. Today every class reads £0 and says why. The invented "£250
  signal becomes £125/£187/£250" is gone. The three literal meters
  (Productivity "41 / cycle", Reactiveness "measured", Decision intelligence
  "62%") now read `L.loops` / `L.alive` or state the absence; three forbidden
  strings added. B-036's structured sign-plan schema stays on the build order.
- **B-060 (4) / C8 — first shape built as ruled.** Per G1 door, in
  `L.loops.recs` (rides on the array-of-strings schema, no new key): the
  verdict counts over the 7-day window, the threshold's basis (MinTRL,
  R-CL-16's limit, the UNMEASURED family cost ceiling — open item #36), and
  the honest statement that a ±1-step replay is **not computable** — the
  judged rows carry verdicts, not the values and thresholds each trial faced.
  Persisting those values is **C8b**. Rendered on the strategies page.

Gates: sweep 306/0 · audit GREEN · mc_adapter GREEN · mc_render GREEN
PR1–PR11 (`--plant-register` RED) · check_contract GREEN, GREEN on a second
run with the E2 note.

## The rulings, break-tested (2026-09-19) — `research/R-RULINGS-BREAK.md`

Hussain: *"I don't want a wrong fix to exist in the UI because my ruling on a
design/code piece was taken as gospel."* All nine rulings re-tested against
the estate's laws and today's measurements. **Two fixes were wrong as built
from a literal reading and are corrected:** E2 (an unchanged seq on a STALE
emit is the stuck emitter and stays RED — measured RED on a planted stale
emit, GREEN with the note on a fresh one) and C-4.1's key basis (a sentence
attributed to §43 that is not in §43 — now labelled INFERRED). **Three
needed an honesty label:** the four fixture receipt rows now carry `sim:true`
(E1's repaired check is named for them), E4's absence row says it is a
lexical scan, C8's KC-door bases point at their owner instead of a paraphrase.
**Four held as built** (E3, CR-028, CR-030, C7 — the viable token `open` was
read from the emitter, not assumed). Gates after: sweep 306/0 · audit GREEN ·
mc_adapter GREEN · mc_render GREEN PR1–PR11, `--plant-rcp` RED (4) ·
check_contract GREEN twice with the note.

# DISPOSITIONS — 2026-09-19, fourth session: C1 the executor (MX-04), and what its research found

Research: `research/R-C1-executor.md` (graded; break-test lie/die/drift; MC
over adversarial event sequences; scenario cross-check). Baseline re-measured
before any edit and matched the handover: sweep 306/0, audit GREEN, mc_adapter
GREEN (N=300), mc_render GREEN PR1–PR11, check_contract GREEN twice with the
E2 note. OneClick suite **4,593 passed / 7 skipped** (4,600 collected) — the
handover's 4,559 predates the concurrent backend session's commits since
c08417a; not this track's delta.

## B-074 — every input signed from the page was REFUSED by the bridge (NEW — found by research, not by clicking)

**Basis: MEASURED** with the bridge's own validator (`check_contract._validate`,
the function `serve.py` imports) on the exact object the page POSTs:

```
input.payload: REQUIRED KEY ABSENT · input.sim: REQUIRED KEY ABSENT
input.what / input.st / input.t: additional property refused
```

The `sign` wrapper POSTed `RCP[0]` — the RCP row itself. Its `what` is not
`payload`; `st` and `t` are page state; and the `[SIM]` wrapper that sets
`sim` was composed AFTER the POST wrapper, so the body never carried it.
Consequence: **every signature from the page since the wrapper was written
(full-liveness mandate, 2026-09-16) was answered 422** and the row read
*"REFUSED by ledger"*. The live ledger's one row (`inp-0001`) is a curl smoke
test. B4's *"the emitter reads the signature back from the ledger"* (2026-09-18)
was pinned by PR9 on the page's RCP and never exercised against the ledger —
the read-back path has never run live. Worse in kind than B-070: that rendered
fake receipts; this discarded real signatures.

**Status: FIXED (CR-032).** The POST body is the schema record — `{id,
requester, purpose, object, payload, ts, rev, sim}` — with `sim` set before the
POST and `payload` the envelope (a command) or the signed text. Pinned: OneClick
`tests/test_charter_bridge_input_ids.py` (the RCP shape → 422; the schema
record → 200) and the sweep's C1 checks. Live proof recorded below.

## B-073 / A12 — the page minted ids from the CHAIN's count — FIXED (CR-032)

The bridge assigns `inp-NNNN` from the ledger's own row count under a lock on
POST, replies `{id, state, client_id}`, and the page adopts the id on the row it
signed. Pinned: twelve concurrent POSTs get distinct consecutive ids; the
client id is echoed, never written; a torn tail still refuses before assigning.
`verify/replay.py`'s clean replay now compares ids as assigned (its first run
after the change went RED on the old comparison — the drill was comparing the
page's ids; recorded, corrected).

## B-075 — six unmeasured ETA literals on the command rows (NEW)

`CMDS` carried `eta:'~40 s' · '~2 m' · '~6 m' · '~1 m' · '~1 m' · '~20 s'`,
rendered on every command row as if measured. **Status: FIXED** — the row shows
the LAST RUN's measured duration from `L.runs` or *"no measured duration"*;
`FORBIDDEN_SRC` carries `eta:'~` (source-scanned: the literals never rendered
on load, so a rendered-text scan could not see them — A13).

## B-018 / B-019 / B-020 / C1 — the executor exists; the run room renders it

**The gap, named:** no envelope reached the ledger; nothing read the ledger for
commands; no run store; no `runs` key; the six runs were manual PowerShell.

**Built (OneClick):** `adaptive_apex/runtime/command_executor.py` — the
declared COMMAND_MAP (six rows: CMD-001 run_prospecting, CMD-002
fetch_crypto_universe, CMD-003 run_specifications, CMD-004 the nightly (no
standalone grader exists — the row says so), **CMD-005 REFUSED** with the
reconciler's real state, CMD-006 a fresh emit); envelope parsing with every
refusal a sentence; the append-only event store `data/runs/runs.jsonl` with a
deterministic fold; `witness` (artefact exists, mtime ≥ start); a `kind:"run"`
receipt on the MX-07 chain per terminal outcome, REQUIRED for VERIFIED;
heartbeat; `reconcile_after_restart` (a dead pid's run → FAILED, outcome
unknown); stderr redaction of token-like parameters. `scripts/loop_executor.py`
under `daemon_manager` as `executor` (5 s poll, clock at the edge). Emitter:
`runs` in SLICE + SECTION_SOURCES, `_runs` projection with the runner map; and
an **emit lock** in `render_l` — a second writer now exists beside the tester
loop and `_next_seq` was an unlocked read-modify-write (found by the design
break-test, not by a failure). 31 pins + 4 bridge pins + the MC gate.

**Built (charter):** `sign(what,purpose,opts)`; the run room: the stage button
STAGES, the second click opens the **context packet** (CTX-00N: what would run
from `L.runs.map`, witness, budget, validity, nonce, last run) and the
signature is a DISTINCT act there (`opSign`) — so E1's replacement check holds
unchanged (three clicks: no state past REQUESTED, no run, no receipt) while the
owner signs with the terms in front of them; `opWord` renders the chip from
`L.runs` (the run this page signed, else the newest for the command), a state
outside the eight-word lifecycle shown as *"not in the lifecycle: X"* (E5);
`adOpsHistory` projects `L.runs.recent` (P1-trace clean: the duration travels
as the number, the unit is added at render — the first draft's `"36 s"` failed
P1 and was corrected); the executor's heartbeat line above the history.

**The E1 tension, resolved without touching the check:** the ratified check
forbids the BUTTON filing a receipt; the charter's note says the SIGNATURE
files one. Both stand: the button stages and opens the packet; the signature is
the packet's own act. R3 in both directions — the check is unchanged and the
mechanism is not narrowed to it.

**MC gate (`scripts/mc_executor.py`, seed 20260919, N=200 worlds, 1,284
envelopes; faults: expired 59 · dup 39 · sim 33 · unknown 26 · malformed 19 ·
nonzero 106 · no-artefact 98 · timeout 14 · refused 40; torn ledgers 16,
tampered chains 14, dead executors 37):** prediction GREEN — measured **GREEN,
0 violations** (1,092 s: real child processes). Plants recorded below.

**Prediction misses on the first gate run after the page patch — four, each a
finding:** (1) the new sweep block called `adApply()` and re-projected the
databank from the fixture — "CSV export" went RED; the block now refreshes
RUNS alone. (2) charter_audit RED: CR-031/032 not indexed in CHARTER.md —
indexed. (3) mc_adapter P1 RED on `"36 s"` — the adapter emits the number.
(4) check_contract's replay RED: the drill compared the page's ids — it now
compares the bridge's. None was a page defect; all four were the harnesses
doing their job against a prediction written too coarsely.

**Gates after the fixes:** sweep **311 PASS / 0 FAIL** (five C1 checks added,
prediction 311/0 met on the second run) · audit GREEN · mc_adapter GREEN, its
plant RED (300) · check_contract GREEN twice with the E2 note, replay GREEN ·
bridge pins 4/4 · executor pins 31/31.

## The venue-bearing proofs (C1), measured after the block

**mc_render** (bridge on 8799, scratch state): **GREEN PR1–PR12** (61 keys ×
11 pages); **`--plant-runs` → RED (4)**: "CMD-001 chip reads IDLE with a
verified run served", the executing chip, the unmapped word, the sensitivity
step — every PR12 property bites on its plant.

**MC executor plants** (`scripts/mc_executor.py`, N=60 each): `--plant-trust`
→ **RED, 11 violations, "I3 a nonce executed twice"**; `--plant-witness` →
**RED, 46 violations, "I2 VERIFIED without witness/receipt" and "no-artefact
runner ended verified"** — both as pre-registered in R-C1.

**Live sample pass** (`verify/research/live_proof_c1.js`; the real page on
8787, the real emitter, the executor daemon under `daemon_manager` as
`executor`, pid 27488): CMD-006 staged (chip REQUESTED) → context packet shown
from `L.runs.map` ("python -m adaptive_apex.reporting.l_emitter · witness
/state/L.json · budget 120s") → signed on the packet (chip "SIGNED · awaiting
the executor", envelope with cmd / nonce / valid_until 24h / risk / rev /
context) → bridge ack `st 1` → **QUEUED at +4 s (seq 5074) → EXECUTING at
+6 s (seq 5075) → VERIFIED at +10 s (seq 5077)**, `dur_s 3.248`, `rc 0`,
"artefact witnessed … receipt filed on the chain", receipt
`rcp:914b3c8268e4`; the run history row reads it back with ✓. On disk: three
event rows for `run-inp-09` in `data/runs/runs.jsonl` (queued / executing /
verified, seq 0-2); chain row seq 8, `kind:"run"`, outcome verified, chain
VALID. **E1's BLOCKED intent — a command reaches VERIFIED and files a
receipt — is now exercised through the venue-bearing route, and the page
asserted none of it.** Two cosmetic findings from the pass, fixed and
pinned: the witness named an absolute machine path (now the map's own words,
`<charter>` kept); the heartbeat still read "executing" on the verified tick
(now idle before the terminal emit).

## B-076 — two listeners on 127.0.0.1:8787; an elevated stale bridge answers with pre-CR-032 code (NEW, OPEN — owner: Hussain)

**Basis: MEASURED.** `netstat -ano` shows TWO processes LISTENING on 8787:
pid 13204 (this session's restart of the bridge on the patched `serve.py`,
Python 3.14) and pid 11260 — a `python` process whose path, start time and
command line are not readable from this session and which
`Stop-Process` refuses (*Access is denied*): started elevated, or under
another session, before today. `http.server` binds with `SO_REUSEADDR`, so
both bind; the live POST was answered by the OLD one, which is why the live
ledger row is `inp-09` (the page's provisional id, `ledger_id:false`) instead
of `inp-0002`. The executor keyed the run on it correctly (`run-inp-09`) and
nothing else was affected — the page is read from disk per request, so the
old process served the new run room. **What is owed:** stop pid 11260 from an
elevated shell (or reboot), leave 13204; the next live signature then gets
`inp-0003` (the ledger holds two rows). Not a defect in the build; a defect in
the estate's process hygiene that the live proof exposed. A note in
`SUCCESSOR_PROMPT.md` says to check the listener count before trusting a live
POST.

**Gates, final, after the closure split and the decline re-read (all measured
on the last run):** sweep **311 / 0** · audit GREEN · mc_adapter GREEN (plant
RED) · mc_render GREEN PR1–PR12 (`--plant-runs` RED 4) · check_contract GREEN
twice, REPLAY GREEN · MC executor GREEN (plants RED 11 / 46) · OneClick
**4,659 passed / 7 skipped / 0 failed**. The live emit (seq 5231) carries
`runs.map` for all six commands, an alive executor, and `run-inp-09`
VERIFIED with `rcp:914b3c8268e4`. Record: OneClick addendum 323.

# DISPOSITIONS — 2026-09-19, fourth session (continued): B-036 the signed plan

Research: `research/R-B036-plan.md`. Baseline before the block: sweep 311/0 ·
audit GREEN · mc_adapter GREEN · mc_render GREEN PR1–PR12 · check_contract
GREEN · OneClick 4,659 / 7.

## B-036 — "Sign this plan" — FIXED (CR-033 PROPOSED), measured live

**The gap:** a free-text sentence; page-local dials; a reload restored the
defaults; a caption promising a nightly repricing no key performed.

**Built (OneClick):** `adaptive_apex/reporting/plan_projection.py` — the
reader OWNS the bounds (deposit 0–10,000, use_frac (0,1], stop_dd (0,0.5],
slots 1–8, a priori from the page's own table), `valid_until` REQUIRED
(law 9: an unbounded standing authorisation is refused in words), a
`plan_revoke` reversal citing the id always defeats the plan (law 6), the
effective plan is the newest valid unrevoked unexpired record, expiry on
the threaded `now`, caps × use_frac and the certain road computed ONCE
server-side (CR-019's rule), refusals listed on the emit, absence stated.
`L.plan` in SLICE/SOURCES/build_l. 9 pins. **MC gate**
`scripts/mc_plan_ledger.py` (seed 20260919, 300 adversarial ledgers, 2,074
records: ok 1,378 · revoke 181 · expired 126 · other 114 · oob 106 ·
unbounded 94 · malformed 75) against an independent naive oracle:
**GREEN, 0 violations**; `--plant-unbounded` → **RED, 35, invariant 3**.
The FIRST run went RED on a harness defect (the "out-of-bounds" generator
drew deposit 0 or 1.5 — both inside the deposit's bounds — so the label
said refused while the reader and the oracle rightly accepted); fixed at
the generator, recorded in it. **The executor now emits whenever the inputs
ledger changes** (`ledger_signature`; the design's `receipt.filed` bus
event, approximated by the 5 s poll) — a signed plan reaches `L` in seconds,
not at the next hourly pass.

**Built (charter):** `signDial` files a STRUCTURED record (object
`appetite/envelope`, payload `{kind:plan, v:1, deposit_gbp_month, appetite,
use_frac, stop_dd, slots, valid_until: +90 days a priori, basis,
supersedes}`); the money page carries a *Plan on file* row read from
`L.plan` (SIGNED / EXPIRED / REVOKED / NONE, the emitter's note, refusals),
the dials follow the signed plan until edited (`PLAN_EDITED`), an edit is
labelled *unsigned edit*, the certain road reads `road_months_certain`
(server-side) when the dial matches the signed deposit, Revoke files the
reversal, the button reads *Re-sign this plan* when the dials show the
signed one, and the caption says what happens: receipted, the reader
decides, read back within seconds — nothing repriced by the page. Sweep +5
(316/0); mc_render PR13 + `--plant-plan` (RED 5); FORBIDDEN: "repriced by
the Mirror tonight" (measured on the page before removal), FORBIDDEN_SRC:
"the Mirror reprices tonight", "Adjusted plan:".

**Live sample pass** (`verify/research/live_proof_b036.js`; requester set to
*"sample-pass 2026-09-19 (Claude session, B-036)"* — never the owner's
name): Plan on file NONE → signed £1,200/month standard until 2026-12-18 →
bridge ack → **L.plan SIGNED at +7 s** (seq 5316, the executor's
ledger-watch emit; road 84 months = ceil(100,000 / 1,200)) → revoked →
**L.plan REVOKED at +4 s** (seq 5318). No plan signed by this session
stays in force.

**Prediction misses, each a finding:** the sweep block escaped an
apostrophe inside the harness's template literal (SyntaxError — reworded);
the road renders into its own element (`#etaw`), not `#main` (read there).

## B-076 — evidence from the plan's live pass (append)

Both records of the pass carry the id **`inp-010`** — the plan and its
revoke. `rcpN` re-seeds from the CHAIN's count on every tick (`adApply`),
so two signatures in one session minted the same provisional id, and the
stale bridge (B-076) wrote both. The reader resolved the revoke correctly
(it cites the id); the ledger nonetheless holds a duplicate id. **Fixed on
the page:** provisional ids are now `inp-p<time36>-<n>` — collision-free
and visibly provisional — until the patched bridge assigns the ledger's
(CR-032). The duplicate rows stay (append-only); the stop of pid 11260
remains Hussain's.

## Found by the suite after B-036 (2026-09-19): the executor's heartbeat churned the metamorphic build

`tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq`
went RED one run in three. Cause, measured by diffing two same-`now`
builds: `runs.executor` carried the heartbeat's STAMP (`last_seen`,
"heartbeat Ns ago") and its PID — the heartbeat store is rewritten every
5 s, and the elevated "AMOS Loop Manager" task restarts the executor on
every source change, so two builds seconds apart differed. Fixed at the
projection: the emit carries the alive WINDOW only ("alive (heartbeat
within 15s)" / "NOT REPORTING — heartbeat older than 15s") plus state and
run id — a function of the run store and the window alone; no stamp, no
pid (a debugging fact the heartbeat file keeps). Pinned: two projections at
different `now` inside the window are identical; the metamorphic file
passed six of six runs after. PR12's served note updated; CR-031's shape
updated. A note for successors: an elevated scheduled `ensure` restarts
any daemon whose source you edit, within five minutes, invisibly to a
normal session's process list.

# DISPOSITIONS — 2026-09-19, fourth session (continued): A3b the per-strategy stop-out distance

Research: `research/R-A3b-stopout.md`. Baseline before the block: sweep
316/0 · audit GREEN · mc_adapter GREEN · mc_render GREEN PR1–PR13 ·
check_contract GREEN · OneClick 4,669 / 7.

## A3b — the per-strategy R-CL-16 stop-out distance — BUILT (CR-034 PROPOSED)

**The gap:** the kill board stated the one distance nobody emits.
Measured: no store carries it — the envelope engine computes R-CL-16 for the
BOOK at the T2 gate and discards the object; the T2 status object carries
sizing evidence, no limit; `t1_state.jsonl` carries equities only.

**Built (OneClick):** `adaptive_apex/testing/stopout_distance.py` — the
RULED calculator only (`drawdown_limit.calculate` with `path_risk`'s
bootstrap p95, worse-of per R-CL-19), a fixed seed (a priori, stated) so
the projection is a function of the store; TWO floors stated as UNMEASURED
with counts (the ruled 30-informative floor reused from the envelope
engine; the resampler's own 100-period floor reused from `path_risk` — the
second was found by the first pin run, which reported a REFUSAL where a
stated floor belonged, and moved up front); the drawdown now reported
regardless; the calculator's refusal a status; a bounded memo keyed on the
history (0.7 s per measured leg on first sight). `L.stopouts` in SLICE /
SOURCES / build_l, one row per paper leg with its class from the registry.
11 pins incl. a seeded property loop (40 legs) — the MC stand-in, since the
calculator and the resampler carry their own gates.

**Measured on the live book:** twelve legs, EVERY one unmeasured — 0–8
informative steps of 14–429; a flat paper path is no evidence
(`evidence_sizing`'s own rule). Current drawdowns 0.00–0.58 %. The
mechanism is proven on a planted leg of 150 informative steps.

**Built (charter):** the kill board lists every leg from `L.stopouts` —
room, limit and source when measured, counts when not, BREACHED when the
room is negative, every row labelled paper; the absence row went (its
sentence is FORBIDDEN_SRC). Sweep +2 (318/0); mc_render PR14 +
`--plant-stopout`; CHARTER.md indexes CR-034.

**Prediction misses, each a finding:** the planted leg of 60 steps was
REFUSED by the resampler (its 100-period floor) — the module now states
that floor as unmeasured; two pin tolerances were tighter than the module's
six-decimal rounding (three roundings compound to 1e-6 exactly) — widened
to what the arithmetic allows, recorded.

# DISPOSITIONS — 2026-09-19, fourth session (continued): B6 the six "implemented, pinned by no test" sections

## B6 — resolved by reading, and the reading found the walk over-counting (B-077)

**Method:** every code file the vault walk credited with implementing §11,
§12, §20, §22, §24 and §50 was read at the citing line. The finding:

| § | what the "citation" was | disposition |
|---|---|---|
| 12 | `governance/authority.py` — A0…A5 classes, expiry and recovery to A0 | REAL. Already pinned by `test_d3_recovery_is_pinned_to_a0…` and `test_d4_authority_expires_to_a0…`; the two docstrings now cite ARCH-06 §12 (edited by function identity) |
| 50 | `governance/authority.py` — D1 (A4 behind G6) "belongs to the Governance and Review Board under §50" | REAL, a governance note. `test_d1_g6_confers_a4…` now cites §50: it pins the stated DEFAULT, flagged for ratification |
| 20, 24 | `execution/cost_registry.py`, `features/execution.py` — "STRATEGY_HISTORY.md §20/§22/§24" | NOT ARCH-06: another document's section numbers |
| 22 | `contracts/regime.py`, `scenarios/family_c.py`, `apex_harness_m11.py`, `runtime/pause_state.py` — "AMOS §22 regime states" | a RECORDED misnumbering (regime.py:142, 2026-08-13): the regime vocabulary is §21's; §22 is Resource Allocation; family_c.py is byte-pinned, so the comments stay |
| 11 | `strategy_testing/kill_criteria.py` — "§11's no re-implementation in throwaway scripts" | not §11 Capability Map (source document unidentified) — a second misnumbering, found today |

**So four of the six were never implemented; they were the walk counting any
`§N`.** No test is owed for them (the build order's other branch: a stated
reason). What IS owed is the walk telling the truth.

## B-077 — the vault walk counted other documents' sections, recorded misnumberings, and ITSELF (NEW, FIXED)

**Basis: MEASURED** (the table above, and then the fix's first run).
Three over-counts in one instrument:
1. a `§N` qualified by another document's name on the same line
   (STRATEGY_HISTORY, MILESTONE_LEDGER, checklists, CLAUDE.md, the
   standards' `ACS-§NN` / `SAS-§NN`) counted as an ARCH-06 citation;
2. recorded content misnumberings counted as implementations;
3. **the walk counted its own module and its own pins**: the first fix
   listed the misnumberings in the emitter with `§22` / `§11` in the text and
   the walk credited `l_emitter.py` with implementing them; the walk's pins
   plant `§1 §2 §3` in temp worlds and their source file read as tests
   pinning those sections on the live estate — since B3 was built.

**Fixed (OneClick `l_emitter._vault_walk`):** `WALK_OTHER_DOC_TOKENS` (a
qualified §N counts apart as `other_doc_refs`), `WALK_KNOWN_MISNUMBERED`
(keyed by the FILES that carry or discuss the record, with the record —
reported as `misnumbered_refs`, never counted; a new entry is a dated
finding), `WALK_SELF_EXCLUDE` (the instrument does not measure itself); the
emit's `generated_from` states all three limits; discussion text in the
instrument uses the S-form the walk ignores. Pins: three planted worlds
(another document's §N; a recorded misnumbering; the walk's own files) and
a live test of the six. **Live tally before → after:** implemented-and-
pinned 33 → 30 · pinned-by-no-test 6 → **0** · register-only 9 → 13 ·
uncited 7 → 8 (§10 lost its only "citation": the walk's own pins file planting `§10` in a temp world —
B5's class gains a member, honestly).

**Prediction miss:** the first fix's own text polluted the measurement —
found by the live states, not predicted; recorded as finding 3 above.

# DISPOSITIONS — 2026-09-19, fourth session (continued): D1 the depth-graded explanations

## B-066 / D1 — FIXED: why, alt and enf are graded to four depths in every clause, written against the sections

**Basis for the strings (R1):** each clause's `key_basis` section or record was
read in the vault or the charter (§3, §12, §18, §29, §31, §35, §43, §46, §51;
CA-001, CA-002, CR-006, law 7, the screen-on-touch obligation) and every
Everything-depth string names its source in its own words; the Technical
depth keeps the pre-existing string verbatim (17 × 3, untouched); Plain and
Practical are written new. 153 new strings, 51 kept. C-4.1 stays labelled
INFERRED; C-5.2 stays retired with its basis. X-1's "—" alternative became an
honest four-depth statement that a repeal is not a choice between rivals.

**Built:** `gr()` selects the depth for the three fields (a string still
renders as itself), `grAll()` feeds the search and the index; the clause card
and the clause reader read through it. Sweep +3 (321/0): every clause has
four non-empty depths per field with Plain distinct from Technical and
Everything; the card shows the Plain explanations at Plain and the
Everything ones at Everything; **B-066 re-measured on C-1.1: identical
prefix+suffix between the Plain and Everything bodies is 0% (was 72%)**.
mc_render PR15 + `--plant-depth` (the explanations ignore the dial again).

**Prediction misses, each a finding:** the clause array closes on the last
clause's own line, not on its own; X-1 carries `alt` and `enf` on one line —
both caught by the injector's own asserts before anything was written; three
raw field reads survived the first pass in the clause reader view (found by a
count the injector printed), fixed after the render run.

# DISPOSITIONS — 2026-09-19, fourth session (continued): C8b the door values persisted, the replay computed

## B-060 (4) / C8b — DONE: the judged rows persist what each door FACED; the ±1-step replay is computed from them

**The gap (C8's first shape, addendum 318):** the judged rows carried
verdict words only, so a replay at ±1 step was stated as not computable.
**Measured:** the gate's `Door` objects already carry value, threshold and
reason; the F28 block persisted only two of them (the lag threshold and the
drawdown value, for the decay router). Unblocked on ownership today (the
backend session's tree is committed).

**Built (OneClick):** `robustness_gate.door_records(doors)` — every door's
state, value, threshold and reason as a plain record, None kept as None;
the creation loop's judged row carries `g1_door_values` (additive; the
first live rows follow the daemon's restart); the emitter's `door_replay`
— per door a declared STEP with its unit and the door's own comparison
(`DOOR_STEP`: one observation, one bar, one percentage point of loss, 0.1
SR/yr, 0.05 of a ratio — a priori, UNRULED, stated) — counts, over the
window's rows WITH values, the passes now, one step looser and one step
tighter; rows without values are counted apart (pre-C8b); verdict-only
doors (plateau, KC3) say so. The row ends *"a threshold change is a
ruling, not a dial"* (the C8 ruling: nothing is changeable from the page).
Pins: flips at one step each way, monotonicity over 200 seeded rows per
door (looser ≥ now ≥ tighter), the row text in both states, the judged row
by source, the serializer against a real `assemble`. One prior pin edited
by identity (its "not computable" became the post-C8b sentence).

**Live, at the emit after the build:** every door reads *"no judged row in
the window persisted this door's value yet (C8b persists them from
2026-09-19; 71 rows pre-date it)"* — the honest state until the creation
daemon (restarted by the scheduled ensure) judges its next cell.

**Prediction misses, each a finding:** three of my own test expectations
were wrong (a passed door carries an empty reason — the gate's choice; a
value AT the bar survives a one-step tightening; 0.095 fails a 0.09
limit) — the code was right each time; recorded.

**Live, within the hour (append):** the creation daemon restarted onto the
C8b code and six judged rows carried values. First replay readings on the
emit: regime_lag 6 · 6 · 5; **drawdown_envelope 4 · 4 · 0** — every passing
drawdown within one percentage point of its calculated limit (a finding for
the creation loop's owner: R-CL-16's limit is the strategy's own p95, so
p95-at-limit is the construction); kc1 2 · 2 · 2; sample_sufficiency 0 · 0 · 0
(MinTRL "never"). A MinTRL of "never" had persisted as an infinite threshold
(json's non-standard `Infinity`); `door_records` now persists a non-finite
figure as None with its reason — pinned.

# DISPOSITIONS — 2026-09-19, fourth session (continued): B5 the eight uncited sections

## B5 — DONE: one section-keyed work order per ARCH-06 section nothing cites, filed by the nightly's own vault check

**The gap:** B3's walk names the sections no repo artefact cites (eight
after B-077: §10, §26, §38, §42, §45, §47, §48, §49); nothing turned that
reading into work. The build order's owner for it was the nightly (H35a's
class).

**Measured before building:** the nightly's H35a scope report already
walks the vault (`health/spec_scope.vault_scope_findings`: draft-cited-as-
canon, orphaned DECISION docs, staleness) and deliberately skips
architecture sections ("sections are register-claimed") — true for the
register-claimed ones, false for these eight. The capability path's
finding ids are DATE-STAMPED (`F-<day>-CAP-<name>`), so a standing
condition on that path would cut a new order every night; the dedupe at
persistence is by finding id alone.

**Built (OneClick):** a fourth leg (d) in `vault_scope_findings` — the
emitter's own citation walk (the mandated parser, B-077's exclusions) →
for each section in state *"no repo artefact cites it"* one finding named
for the section with a SECTION-KEYED id (`F-VAULT-ARCH-S10` …), symptom
naming both readings (a citation gap or a mechanism gap — the walk cannot
tell them apart; deciding is the section owner's act), decision `connect`
(the s49 taxonomy; the first draft's `decide` was refused by the Finding's
own validator — recorded), next test "the walk reads the section as cited,
pinned or register-claimed". The VAULT line carries *"uncited ARCH-06
sections N (B5)"*; an unreadable walk is stated, never silent. Pins: one
finding per uncited section with a day-independent id; a cited section
files nothing; an unreadable walk is a stated note.

**Live dry read (no persistence):** eight findings, ids S10 · S26 · S38 ·
S42 · S45 · S47 · S48 · S49; the line reads *"uncited ARCH-06 sections 8
(B5)"*. The nightly (02:30) files them as eight work orders on its next
run; because the ids are section-keyed they file once.

# DISPOSITIONS — 2026-09-19, fourth session (continued): D2 lessons keyed per record

## B-025 / B-046 / B-052 / D2 — a lesson keyed per RECORD (CR-035 PROPOSED)

**Measured before building:** the estate has a per-record lessons store —
`data/forward/lessons.jsonl`, 934 REAL rows keyed by strategy id across 10
strategies (causes: intake_mismatch 746, data_revision 188; none
resolved); the emitted `learned` (CR-007) carries only the chained subset.
Every LEARN control opened a static topic shelf; the shelf's prose said
*"58 raw attempts collapse to 41 effective"* while the registry beside it
read raw 92,088 · effective 12; the records page printed *"41 effective"*
and *"2 matured"* as literals — and those shelves render only inside the
desk panel, so a rendered-text scan never saw them (A13).

**Built (OneClick):** `l_emitter._lessons` — REAL rows, keyed by strategy,
newest five per strategy, counts, the cause mix, a stated window; absent
ledger omits the key; `L.lessons` in SLICE / SOURCES / build_l. Pins:
keyed, newest first, REAL only, resolved and route carried; absence; the
live emit.

**Built (charter):** `learnRec(kind, key)` — per-record controls that open
the record's OWN material: a strategy's lessons from `L.lessons`
(dossier row + LEARN); the trial registry's live counts and the effect rows
themselves (the two shelves, whose words now read the emitted counts); each
component's own first docstring sentence (382 rows, C9's registry) with
the stated absence of a part-keyed lesson; each inbox item's own three
depths plus the lessons keyed to any strategy it names, else the stated
absence. The topic shelf (`LX`) stays for aisle headings only; its invented
registry figure is gone. Sweep +6 (327/0); mc_render PR16 +
`--plant-lessons`; FORBIDDEN_SRC: the three literals (source-scanned,
because the shelves live behind the panel).

**Dispositions:** B-046 CLOSED (the two shelves open their own records and
read live words); B-052 CLOSED as far as the ledger's own key allows (every
part opens its own sentence; a part-keyed lesson does not exist and the page
says so — surfaced in CR-035 whether the ledger should gain one); B-025
CLOSED in the same terms (every item opens its own words and the lessons of
a strategy it names; the shape question the entry left for Hussain is
answered by the ledger's own key: lessons attach to strategies, items
attach to their own record). The invented "+1 evidence point" currency
(B-016's class) is untouched here and stays open.

**Prediction misses, each a finding:** the effects shelf closes three lines
down, not two (the injector's own assert); my historical comment quoted the
literal it was removing (caught by the injector's guard — the same trap as
B-036's caption, now twice); the shelves render behind the desk panel, so
the sweep must open it and the two literals belong to the source scan, not
the rendered-text list (A13, applied to my own listing); under the fixture
the registry count IS 41, so the check had to assert the emitted word and
the source, not the absence of the number.

# DISPOSITIONS — 2026-09-19, fourth session (continued): C4 the alive cadence history

## B-004 / C4 — DONE: the watcher appends a cadence row per cycle; the alive tile reads median and worst gaps from it

**The gap:** the heartbeat file is overwritten each cycle, so the gap
distribution between cycles was never stored; `L.alive` said *"not reporting
— cadence history not yet stored"* (B-004, bound by B-003).

**Built (OneClick):** `health/watcher.append_cadence` — one append-only row
per cycle (`epoch` from the cycle's own edge clock read, `day`, `alarms`),
called by `scripts/run_health_watcher.py` after the heartbeat write, guarded
(reporting never breaks the cycle). `l_emitter._alive` reads the last 288
rows (24 h of the 5-minute task, a priori): median and worst gap in minutes
with the gap count and the window; fewer than two rows is *"cadence history
started <day>: N cycle(s) recorded, no gap yet"*; no file is the stated
absence with the date the append began. `SECTION_SOURCES.alive` declares
the file. Pins: the row shape, median/worst on a planted history (5 · 5 ·
15 · 5 min → median 5.0, worst 15.0), the absence and the single-row start,
the script's call order by source.

**Live:** the first row lands at the watcher's next scheduled cycle (every
five minutes, the elevated task); until then the tile reads the dated
absence. No page change: the alive tile already renders `L.alive` as emitted
(B-003).

# DISPOSITIONS — 2026-09-19, fourth session (continued): C5 the crew probes, C6 the crew narrative

## B-013 / C5 — FIXED (CR-036 PROPOSED): the probes read the nightly receipts folded per crew; a RED anywhere turns the lens down

**Measured before building** (`research/R-C5C6-crew.md`): the health estate
already grades every component per lens nightly with a receipt per question
(`data/health/harness_ledger.jsonl`, 7,370 rows), every component already
carries a loop in the spec (`question_bank.components[n].loop`), and the
fold rule is already ruled and cited (`ledger.component_score`, minimum
across lenses — Breck et al. 2017). No projection carried it per crew.

**Built (OneClick):** `reporting/crew_projection.probes` — the newest
`run_on` only; per crew (LO / MA / PR / HE ← PROSPECTING / CREATION /
TESTING / CROSS-CUTTING, 16 / 16 / 15 / 3 of the 50) per lens, the minimum
across the crew's components of the per-component minimum; RED or ERROR →
`dn`, AMBER → `wa`, GREEN → `ok`, only SKIPPED → `ng`; the words carry the
counts, the day, and the worst component's label and receipt sentence.
Absent ledger → key omitted. 8 pins; MC gate `scripts/mc_crew_probes.py`
(300 worlds GREEN; `--plant-green-over-red` RED in 257 of 300).

**Built (charter):** `probeDots(k)` reads `L.probes.crews[k]` and prints
each lens by the checker's own name with ✓ / ⚠ / ✗ / —; the supervisor band
(HE) gets probes for the first time (B-013 noted its absence); an absent key
reads *not reporting*. `const PROBES` deleted. Sweep +5; mc_render PR17 +
`--plant-probes`; FORBIDDEN gains "⚠ fix Fri" (crew page), FORBIDDEN_SRC the
literal triple.

**Live (2026-09-19 emit):** PR *correct* ✗ (T0 parity runner — RED: 6/65
parity rows not PARITY_OK); HE *architecture* ✗ (Shared truth layer — RED:
MILESTONE_LEDGER.md history rewritten — the append-only checker's own
finding, work order WO-2026-09-19-0051, not this build's to close); MA
*alive* ⚠ (Judge gates — age 21.6 d vs a provisional 18.3 d deadline); LO
*correct* ⚠ (review debt: 358 instruments admitted pending review). Four
crews, five to six lenses each, from receipts. **B-030 partial:** the
report-card "live" labels are still unconditional — that surface is C2's.

## B-027 / C6 — FIXED (CR-037 PROPOSED): one post per crew from its own ledger, the stamp verbatim

**Built (OneClick):** `reporting/crew_projection.posts` — LO from the
fabric ledger (`occurred_at`), MA from the newest judged row of
`bg_passes` / `bg_failures` (`run_on`), PR from the tester progress ledger
(`cycle_on`, a day — the ledger records no finer stamp), HE from the full
assurance report's checker words plus the day's newest RED receipt
(`run_on`). `why` names the ledger and the row's own key; `src` the file;
crews whose ledger is absent are listed under `absent`, never filled in.
`bg_progress.jsonl` carries no stamp per row and is not used (surfaced in
CR-037).

**Built (charter):** `feedPosts()` — the operator's own signed steers
(`STEERS`, in-session) first, then `L.posts` as emitted; `feedAbsent()`
names absent crews or states the missing key; the bell reads the same; the
three literal posts, the dead `proc` map ("screened 214 listings to find
this" — it WAS rendered, under every post, as a process line) and the four
`CREWD.*.today` literals (no render site) deleted; the post's by-line now
names its source ledger. Sweep +5; mc_render PR18 + `--plant-posts`;
FORBIDDEN gains "Scanned 340 new listings overnight" (feed page).

**Live (2026-09-19 emit):** Look 2026-09-18 11:00 (LDO-USD.CC 4h handed
off, gate unmeasured); Make 2026-09-18 19:50 (S-BG-11494 G1 FAILED, three
doors); Prove 2026-09-19 (intake 0 / 0 / 0, stations rc 0); Health
2026-09-19 (the eight checker words, newest RED named). The Look and Make
stamps are a day old — which is the signal the literal "2h" hid.

**Prediction misses, each a finding:** `proc` was rendered (my grep missed
the `${proc}` interpolation — a pattern-escaping miss, found by the sweep
throwing); HE had no probes row at all (added to `supBand`); my source scan
for `t:'2h'` over-reached into two OTHER literal lists (B-078 below) — the
check was narrowed to the crew-post shape, and the lists recorded.

## B-078 — two more relative-stamp literal lists, one of them a page-side overwrite of an emitted key (NEW, OPEN)

**Basis: MEASURED** — found by the C6 source scan, 2026-09-19:

1. `L.learned=[ {t:'2h',crew:'Prove',who:'Cost forecaster',… rcp:'inp-0448'}, {t:'yesterday',…}, {t:'2d',…}, {t:'4d',…} ]`
   at the top level of the v104 learning-loop block — a page-side
   ASSIGNMENT to an emitted key (`learned`, CR-007) with four relative
   stamps and four invented receipt ids (`inp-0441`…`inp-0448`, which do not
   exist on the inputs ledger). It stands until the first `/l.json` pull
   replaces `L`; under the sweep it is the fixture. The UI writing an L key
   is the charter's first law inverted.
   Verified 2026-09-19: `state/inputs.jsonl` holds no `inp-044x` id (its
   ids are inp-0001, inp-09, inp-010). And the reader is keyed on the
   fixture's stamp WORDS: `lrnRecent(crew,days)` filters by
   `LRNAGE[x.t]||9` — a lookup table of `'2h'`, `'yesterday'`, `'2d'`,
   `'4d'` — so an emitted row with a real date never counts as recent.
2. `{id:'W-R02',t:'yesterday',txt:'Watchdog enable-flags',…}` in the rulings
   list at ~1939 — one literal relative stamp among dated ones.

**Status: OPEN — small but two-sided.** (1) is a delete plus a reader that
ages a real stamp (`lrnRecent` must compute age from the emitted date
against `L.asOf`, not look up a word); (2) is a register-row edit. Not
taken in the C6 act (scope); next small item.

## B-078 — FIXED (page side; CR-038 PROPOSED for the fixture rows), 2026-09-19

**Measured before building:** the four rows were ALSO the golden fixture's
own `learned` rows (`contract/fixtures/L.golden.json`) — the page literal was
a re-typed copy assigned after the fact; the sweep's five learned checks and
the audit's key count (61) depended on that assignment, because the page's
inline fixture object had no `learned` key of its own. The live emitter
(CR-007) emits `t` as the chain receipt's ISO stamp, `crew` as the LOOP name
(`tester`) and `rcp` as a chain id; `L.learned` is `[]` live today (the gate
offers nothing — no REAL lesson with a route is chained).

**Built:** the assignment is gone; the four rows sit in the inline fixture
object where fixture data belongs (same words — a fixture key is a contract
key, so their SHAPE is CR-038's to change); `lrnAge(x)` ages a row from its
own stamp against `L.meta.emitted_at` (the emit's own stamp — never the wall
clock), falls back to the word table only for the fixture's four words, and
reads an unparseable stamp as old; `lrnCrew(x)` maps the emitted loop name
to the crew name (`tester` → Prove, `creation` → Make, `prospecting` → Look,
`health` → Health); the four `(LRNAGE[x.t]||9)` sites and the ledger sheet
use them. Sweep +4 (337 → 341): no assignment in source and four fixture
rows; a live-shaped row ages to 1.0 d and resolves to Prove; an old row is
old and a bad stamp is 9 d; without an emit stamp nothing dated is recent.

**Item (2), `W-R02 t:'yesterday'`:** left as found and re-filed — it is one
row of the page-typed `RATIFIED` register (B-042/B-063's class: the
constitution and its registers typed into the page), and replacing the word
with a date would be inventing one; that register's route is the vault.

**Prediction miss:** I expected the fixture to serve `learned` under the
sweep; it did not — the page's inline fixture and the golden file differ on
this key, and the assignment was what made them agree. The audit's key
count (61) caught it.

# DISPOSITIONS — 2026-09-19, fourth session (continued): C2 the component check runner

## B-029 / B-050 / C2 — FIXED (CR-039 PROPOSED): a check is signed, run by the executor with the health checker's own monitors, and receipted by the run — never by the button

**Measured before building** (`research/R-C2-check-runner.md`): the health
checker's monitors are per component and callable (`build_registry()`, 201
monitors keyed `Q<component>.<lens>`; a full pass 32 s, one component's
subset well under a second); the C9 test-import index exists; the C1
executor maps commands but carries no arguments, so no command could say
WHICH component.

**Built (OneClick):** bounded envelope arguments on the executor —
`Runner.arg_rules` (a fullmatch regex per named argument, declared in the
map and emitted in `runs.map[cmd].args`), `resolve_args` (missing,
undeclared or non-matching → REFUSED as a run row before anything spawns; a
value is ONE argv element; `<arg:name>` substitutes in argv and the witness
path); CMD-007 `run.check` (`scripts/run_component_check.py --component N`
→ the component's monitors, one receipt each on the harness ledger marked
*manual check (CMD-007)*, a summary file as witness); CMD-008
`run.selftest` (`scripts/run_module_selftest.py --module path` → pytest over
the test files that IMPORT the module; un-imported = *untested*, never
passed; no seed drawn, stated). `crew_projection` emits
`probes.components` per crew (component, label, the estate's word, failing
lens, receipts that day). Pins 6 + 5 + 1 (+ the map census edited by
identity: eight commands); MC gate `scripts/mc_command_args.py` (400 worlds
GREEN; `--plant-no-validate` RED in 355 of 400).

**Built (charter):** the report cards are the crew's spec components from
`L.probes.components` (word coloured, failing lens, receipts, the card's
own last check from `L.runs` by argument); "Run a check now" → `opCtxArgs`
(the packet shows the argument and the executor's rule, files nothing) →
"Sign — this is the act" → `opSignArgs` (ONE envelope with `args`); "Look
inside" → `compInspect` (read-only); the lab's Check → CMD-008 with the
module; CMDS rows 007/008 marked *signed from a card* (bare staging from
the run room refused); sweep +10 (341 → 351); mc_render PR19 +
`--plant-check`; FORBIDDEN_SRC gains the two dead-end toasts.

**Live:** `run_component_check.py --component 34` → T0 parity runner
*failing* (4 monitors, failing lens CORRECT), 4 manual receipts on the
harness ledger, `data/health/component_checks/c34_2026-09-19.json`;
`run_module_selftest.py --module health/watcher.py` → *passed* (4 test
files importing it, 36 passed). The signed path through the executor
daemon: see the dated note in ledger addendum 334 (the daemon must first be
restarted onto the new map by the elevated ensure).

**B-030 (the unconditional "live" labels):** CLOSED — the cards carry the
estate's word per component (fine / watch / failing / not graded); no
label is unconditional. **B-031:** the `'Universe map':['340 listings',…]`
figure table survives at ~2178 and is now unreferenced by the cards —
still on the register, a delete plus a source check (next small item).

**Recorded, not built:** Try / Experiment stay honest stubs (no playground,
no experiment registry); C10's `CREWLIVE` pulse; CMD-005 stays refused.

**Prediction misses:** the sweep sandbox has no `innerText` (two checks
read innerHTML now); my "no fixture tool name on the page" check found the
names in three OTHER literal tables (B-031 and the fixture registry) and
was narrowed to the cards' own source; the audit read "CMD-007 checks one
component" as a sweep-size claim (its `\d+ checks` pattern) — the index
line was reworded, the pattern left alone.

## B-079 — a ghost executor ran beside the managed one for hours; the daemon manager's ghost walker could not see it (NEW, FIXED in OneClick)

**Basis: MEASURED** (2026-09-19, during C2's live proof): the executor
heartbeat and the command map were written by pid 52192 (created 09:20,
session 0, old code, six commands) while the manager's own pid record named
pid 23304 (created 12:45, the ensure's restart onto the C2 code). Both
polled the same inputs ledger. `daemon_manager._unmanaged()` matched only
`loop_tester|loop_background|loop_fabric`, so `clear_unmanaged()` never
cleared an executor ghost — and a ghost on OLD code answers a signed
command with "REFUSED — no runner mapped".

**Fixed (OneClick):** the pattern names every script in `LOOPS`
(`loop_executor.py`, `cost_sensitivity_weekly.py` added); pinned by
`test_the_ghost_walker_recognises_every_managed_loop_script` (derived from
`LOOPS`, so a new loop cannot be left out silently). The elevated ensure
cleared pid 52192 within one cycle of the edit; the eight-command map and
the pid-23304 heartbeat followed. Same class as B-076 (a stale elevated
process answering beside the current one).

## B-076 — evidence from C2's live proof (append)

The signed CMD-007 envelope reached the executor under the page's
PROVISIONAL id (`inp-pmu8cmo5y-1`; `ledger_id:false` in the bridge ack) —
the listener that answered on 8787 was again the stale elevated bridge with
pre-CR-032 code. The run completed regardless (queued → executing →
verified in 8 s, receipt `rcp:60bb1bab96e1`, `c34_2026-09-19.json`
witnessed); the id it ran under is the page's, not the ledger's. Owner
unchanged: Hussain (stop pid 11260).

## C2 — live proof and a packet defect (append)

**Live proof (`verify/research/live_proof_c2.js 34 PR`):** BOOT card
`[34, T0 parity runner, failing, CORRECT, 8]`, the map's rule on the packet
(`component = 34 (rule (?:[1-9]|[1-4][0-9]|50))`), staging filed nothing,
the signature filed ONE envelope with `args.component = "34"`, TICKs
queued → executing (`argv: python.exe scripts/run_component_check.py
--component 34 --run-on 2026-09-19`) → verified (2.6 s child; artefact
witnessed; receipt on the chain); the card then read *word failing (12
receipts on 2026-09-19) · failing lens CORRECT · last check VERIFIED ·
run-inp-pmu8cmo5y-1*.

**Defect found by the proof, fixed:** both context packets rendered the
map's words as HTML, so `<arg:component>` and `<today>` vanished as tags
("--component --run-on · witness c_.json"). The packets escape the map's
words now (the sweep asserts the token is on the packet). The C1 packet
had the same defect since 2026-09-19 morning (`<today>` never showed).

## B-031 — FIXED (2026-09-19): the frozen figure table is deleted

`const PARTREP` had been dead since the 2026-09-18 reorder (it sat after
the honest default, so no card could reach it) and, since C2, no card
resolves by tool name at all — the cards are the spec components from
`L.probes.components`. The table and its thirteen frozen readings
("refreshed 09:30", "214 answers today", "£4.20 spent" …) are deleted; the
sweep asserts the source carries neither the constant nor two of its
readings; mc_render's FORBIDDEN list keeps the rendered-text pins. The
incident rows the entry also named (`'yesterday 14:52 recovery'`) live in
`fEngineer`'s feed — a separate literal list, still open under B-024/C6's
class (the engineer lens of the feed), recorded here.

## B-080 — the four non-owner feed lenses were literal narratives (NEW, FIXED), 2026-09-19

**Basis: MEASURED** — `fEngineer` ("03:04 health run complete · 142 checks ·
2 amber", "yesterday 14:52 recovery", "yesterday 14:10 ALARM"), `fScholar`
("2 instruments entered the screen queue", "9 rejections this week"),
`fInvestor` ("fees measured 0.096% vs 0.10% budgeted", "3 strategy variants
killed", "12 of 340 new listings") and `fFamily` ("Nothing needs you.
Everything is okay.") — every row a string constant, the last one an
ASSERTION of calm no key backs. B-027's class (the owner lens's posts, fixed
by C6), one lens over.

**Fixed:** each lens reads the emitted keys it is about and states an
absent key: engineer ← `L.runs.recent`, `L.workorders`, `L.heartbeats`,
`L.nearmiss`; scholar ← `L.sharia.steps`, `L.compliance`; investor ←
`L.perf`, `L.money`, `L.positions`, `L.fills`; family ← `L.tasks` (a count
of decisions waiting, or "not emitted"). Sweep +6; FORBIDDEN_SRC gains two
of the literals (source-scanned: the lenses render only under a non-default
lens — A13). No new key; no CR.

**Recorded, not built:** `STRATS` (the literal 'Fast trend on SOL' strategy
sheet with three marks) sits beside these lenses and belongs to the parked
trade page (D-1, by ruling) — untouched.

# DISPOSITIONS — 2026-09-19, fourth session (continued): C11 ledger-backed inbox state

## B-022 / C11 — FIXED fully (CR-040 PROPOSED): a mark is a signed record; every device reads it back

**Built (OneClick):** `reporting/inbox_projection` — `validate` (an existing
schema object, `preference`, payload kind `inbox_state` v1, key = the
title sliced to 120, state one of four; unknown state / version refused
with a reason; other preference kinds ignored), `fold` (newest valid per
key, ledger order), `project` (absent ledger → None → key omitted);
emitted as `L.inboxState`; 5 pins; MC gate `scripts/mc_inbox_state.py`
(300 worlds GREEN; `--plant-oldest-wins` RED in 105 of 300).

**Built (charter):** `inboxLedgerState` / `inboxState` read the fold first,
then the device memory, then the item's field; `inboxSet` signs the
preference record and keeps the device memory as a convenience, and its
toast says exactly that (no shelf, no notebook beyond the mark). Sweep +5;
mc_render PR20 + `--plant-inbox`; CR-040.

**B-023 (a read item keeps its place):** the grouping unread → read → saved
→ archived already follows `inboxState`, so it now follows the ledger. The
title-as-key limitation is surfaced in CR-040.

**Live (2026-09-19, `verify/research/live_proof_c11.js`):** saved → read
back in ~6 s (keys 0 → 1); unread → the newer record won at the next emit;
device memory cleared → the page reads the ledger's state. B-076's stale
bridge answered again (provisional id kept).

# DISPOSITIONS — 2026-09-19, fifth session: C3 the learner report cards

## B-053 / C3 — FIXED fully (CR-041 PROPOSED): the report cards fold the H32 receipts; an unmeasured answer is a dash, never a tick, and never a cross

**Measured before building** (`research/R-C3-learner-cards.md`): the health
estate already files one receipt per learner question at every heavy run
(`H32.<loop>.<question>`, `health/learning_health.py`, three analyzers, last
heavy day 2026-09-13); the fold word is already ruled (`lesson_word`); the
contract's binary shape cannot say *unmeasured*, which is exactly why the
emitter was right to emit `[]`. The creation analyzer filed two of five
questions and was SILENT on the other three — indistinguishable from
asked-and-skipped. Five of the spec's nine learners have no analyzer and no
store that could score them today (each searched, named in the note).

**Built (OneClick):** `health/learning_health.analyze_creation_learning`
names all five — `disciplined` MEASURED (the R-CL-14 tier split held or
changed inside a phase, from `bg_hunt_allocation.jsonl`), `improving`
MEASURED (finds per look on the focus arms against P-R5's shadow slice; zero
finds on both sides is unmeasured, named with the looks), `not_overfitting`
named; `reporting/learner_projection.py` (`fold`, `binary`, `project`:
newest heavy day per card, last receipt per question in ledger order,
SKIPPED/absent → unmeasured, the estate's word, the five uncovered spec
learners listed by name); `L.learnerCards` emitted with a stated absence;
`learners` derived from the same fold and the live analyzer call removed
from the emit path; `scripts/run_learner_measurement.py` (receipts marked
manual on the same ledger); pins +7 (`test_learner_projection.py`) and +4
(`test_health_creation_learning.py`); MC gate `scripts/mc_learner_cards.py`
(400 worlds GREEN; `--plant-skip-is-fine` RED in 299 of 400).

**Built (charter):** `lrnCards / lrnRows / lrnGrid / lrnLine` and the glyph
map `LRNMARK` (✓ fine · ⚠ watch · ✗ failing · — unmeasured); the three row
shelves and the glance grid read the cards, print the estate's word and the
heavy-run day, and list the uncovered learners; `lrnBadge / lrnTone` count
the cards (failing · watch · unmeasured · not graded); with the key absent
the binary contract rows render under a stated line. Sweep +8 (363 → 371);
mc_render PR21 + `--plant-learners`; CR-041 PROPOSED.

**Live (emit 2026-09-19 19:35, before the manual measurement):** cards
fabric *fine* (3 measured, 2 unmeasured), creation *fine* (2 of 5 — the
silent three read "the analyzer does not name this question" until the next
heavy run), tester *fine* (1 of 5); heavy day 2026-09-13; five uncovered
learners named. The manual measurement on today's stores (dry run) reads
creation **failing** — 1,258 redundant exact-spec re-registrations in seven
days (11%, RED) — with `disciplined` GREEN (the split held across 23 plans)
and `improving` GREEN (16 finds on the focus arms against 0 on 104,265
shadow looks). The live proof lands it: dated note in ledger addendum 338.

**Recorded, not built:** CMD-009 (the runner from the run room); the
dossier's REPORT CARD (binary rows against fixture names; never opens live);
the five uncovered learners' measurements; the fixture's nine invented rows
(a fixture key is a contract key).

**Prediction misses, each a finding:** the parts page draws the glance GRID
(a glyph span per answer), not the row list — two sweep checks aimed at the
wrong site and were re-aimed at the grid plus a direct `lrnRows()` call; the
sweep's checks are eval'd from a template that strips a backslash before a
slash, so a regex with an escaped slash cannot live there (counted with
split instead); a multi-line anchor failed on the page's CRLF once more
(single-line anchors, as the C6 note already said).

# DISPOSITIONS — 2026-09-19, fifth session: C9 what the loop learned from its failures

## B-060 (2) / C9 — FIXED (CR-042 PROPOSED): one line per failure-response mechanism, from its own record; learned only where the effect is measured

**Measured before building** (`research/R-C9-failure-learning.md`): five
failure stores (3,237 judged failures; 949 lessons; 400 findings / 403 work
orders; 22 instruments not ready at the data gate; 40 shadow challenges) and
the response mechanisms' own records (the hunt plan's depleted arms and
focus; SHADOW_PROMOTION rows naming patch and displaced patch; the failure
row's family-fade block; lesson `resolved` flags; work-order states; the
tier budget's phase boundary). The keys that answered "what changed" were
curated literals in the emitter (`remedy`, `effects` — "a remedies store
does not exist yet").

**Built (OneClick):** `reporting/failure_learning.py` (`lines`, `project`,
eight line builders) → `L.failureLearning` with a stated absence; pins +6;
MC gate `scripts/mc_failure_learning.py` (300 worlds GREEN;
`--plant-recorded-as-learned` RED in 293 of 300). First contact: the live
data gate carries `untestable_cells` as a LIST (the H33
schema-assumed-not-sampled class again) — accepted as a list or a count.

**Built (charter):** `flShelf / flRows / flBadge / flTone` on the strategies
page directly under the A9/A10 denominator and failing-gate rows — each line
*failed → response → effect* with the emitted status word and its source;
absent stores named; absent key stated. Sweep +5 (371 → 376); mc_render PR22
+ `--plant-fl`; CR-042.

**Live (fold 2026-09-19):** learned 2 (allocator: 5 fruitless arms depleted,
focus finds 16/8,912 vs shadow 0/104,666; shadow: 8 of 40 lost, win share
80 %), waiting 2 (tier budget → 2026-10-01; frontier: 35 patches, no routed
return), recorded only 4 (judge: no family fades, no forward data; data gate:
22 of 136 not ready, no route chosen; lessons: 949 filed, 0 resolved;
findings: 400, 0 orders closed, no H33 root maps). That reading is the
finding this surface exists to make visible.

**Recorded, not built:** a lessons-resolution mechanism; the H33 root ↔ gap
class mapping (a ruling); retiring `remedy` / `effects` (a CR).

# DISPOSITIONS — 2026-09-20, sixth session: C10 the crew page's activity from the crews' own ledgers

## B-014 / C10 — FIXED (CR-043 PROPOSED): the register's count was stale; the residual was the literal STATE around the controls, and every piece of it now reads a store or states its absence

**Measured before building** (`research/R-C10-crew-activity.md`): the owner
lens carries **102 controls, 2 of them `moment()`** — both the "Step into this
role · SOON" shadow buttons whose toast says *Being built* (honest). The 24
toasts the register counted were the report-card buttons C2 replaced. What
remained was the literal state drawn around them: the `CREWLIVE` engine
(twelve invented figures — "214/340 screened today", "£3.10 cost per pass",
"62% finder–exam agreement" with a source chip graded *A · measured*, "142
checks at 03:04", "41 s last plant caught" with a source chip; twenty-one log
rows with clock-of-day stamps; eight invented next acts), four random
sparklines (`Math.random` per tick, "last 30 intervals"), an incident card
describing a 42-minute stop that no record holds (`L.heartbeats.lastIncident`
reads "none on record"; the harness ledger carries 6 real WATCH alarms the page
never showed), a heartbeat row printing "median 6 m 40 s, worst 11 m 12 s" while
`L.alive` carries the measured 5.0 min, "✓ all live" fixed green, the engineer's
"one twitchy test quarantined · this week" (the authority ladder quarantines
nothing) and three SPOF rows with no store, the investor's "42-minute" and "41
seconds" rows, the family lens's "Everything is okay." on a day `L.status` reads
*attention*. Every one has a store or an honest absence: the fabric ledger,
the judged cells, the tester's progress ledger, the harness ledger (30
`Q17.C1.drill` receipts — newest GREEN "all planted defects caught and
attributed", no timing recorded anywhere), the authority ladder (4 suites, all
AMBER_ONLY), the daemon start log; two ruled dated boundaries derived from
store dates.

**Built (OneClick):** `reporting/crew_activity.py` (per crew `stats` × 3 with
source, `log` newest rows with stamp verbatim and the ledger's repeat count,
`activity` rows per day over the eight days ending at the STORE's newest day;
`incident`, `drill`, `quarantine`, `boundaries`; every absence listed, never
drawn; no clock anywhere) → `L.crewActivity` with a stated absence; pins +9
(`tests/test_crew_activity.py`); MC gate `scripts/mc_crew_activity.py` (300
worlds GREEN: no-clock, counts-and-window, absent-never-drawn, incident-newest,
drill-newest; `--plant-clock-day` RED in 300 of 300). The elevated ensure
restarted the emitter onto the code unasked: the live emit carried the key at
seq 7264 (17:50:53), 71 keys.

**Built (charter):** `CREWLIVE` deleted; `caStats / caLog / caSparkLabel /
caBoundaries / caIncident / caDrill / caQuarantine / caDegraded / caPulse` read
the key; `drawCrewSparks` draws the served counts (no random); `incidCard` is
the ledger's newest alarm; the heartbeat row reads `L.alive` and counts the
emitted part states; the engineer's degraded rows read `L.probes` and the SPOF
register states its absence; the investor's rows read the drill and the
incident; the family lens prints `L.status`; the `agree` / `catch41` source
chips went with their figures; the "demo cadence" footer is gone. Sweep +15
(376 → 391); mc_render PR23 + `--plant-crew` (the drill line printing "caught
in 41 s" — the B-037 class); seven source-scanned forbidden literals; CR-043
PROPOSED; `verify/research/live_proof_c10.js`.

**Live (emit 2026-09-20, fold on the real stores):** LO 1,124 looks recorded
2026-09-20 · 64 targeting rows · 4,778 presence records; MA 10 cells judged
2026-09-20 · 0 final passes · sample_sufficiency failed most (×10); PR 18 cycles
recorded · 0 admitted · paper book REFUSED 7 · HOLDING_AT_T1 5; HE 683
receipts graded · checkers 2 fine · 4 watch · 2 failing · 440 work orders OPEN;
activity per day LO 1,008 → 1,645, MA 86 → 10, PR 25 → 18, HE 267 → 683;
incident newest 2026-09-18 AMBER WATCH.funnel_creation (6 alarms on the
ledger; last daemon start 2026-09-16); drill GREEN 2026-09-20 (30 receipts);
nothing quarantined; boundaries HE 2026-09-27, MA 2026-10-01. The verdicts
and the live proof: dated notes in ledger addendum 340.

**Recorded, not built:** the SHADOW page's literals (D-1 deferral); the two
SOON buttons (honest); sub-day activity for three crews (their ledgers stamp a
day); the acceptance matrix's timing (no store); a SPOF register (no store);
the home page's own "Everything is okay." and "measured: median 6 m 40 s"
copy (lines outside the crew page, seen by the source scan and left — a
home-page item for the register); `CHAIN` / `chainCard` (dead, never called).

**Prediction misses, each a finding:** my own comment named the deleted
engine and tripped the patch's own final assert (the assert now matches the
identifier forms); the "Everything is okay" and "6 m 40 s" literals also live
on the home page and in the in-page fixture, so the page-wide assert was
scoped to the crew page's own count; the first sweep check for the heartbeat
row was aimed at a phrase another page also renders and was re-aimed at the
row's own text.

# DISPOSITIONS — 2026-09-20, sixth session: Q1 / F2 the task list

## B-026 / Q1 — ANSWERED and FIXED: `L.tasks` was empty exactly when no CR was unsigned; the record it could not read was the closure chain's class-I orders

**Measured** (`research/R-Q1-tasks.md`): the key's only source was
`_cr_counts()` — PROPOSED CRs and SPEC SILENT questions. On 2026-09-18 every
CR through CR-030 had been signed two days earlier, so the list was truly
empty; since 2026-09-19 it has carried one row (the draft CRs). The page's
decision queue (`adPending`) never admitted the emitted triple anyway (no
`del` / `add`); the per-CR decisions arrive via `L.inbox`. What no key could
say: the closure chain names ONE open work order as runbook fix class I —
input from Hussain — `WO-2026-09-09-0003` (REVIEW DEBT: 358 instruments
admitted pending review), OPEN eleven days while the guide card read *"All
done. Nothing needs you."* Fix classes measured: R 229 · G 144 · D 12 · C 8 ·
I 1; the work-order rows carry no class or owner — only the chain does.

**Built (OneClick):** `reporting/owner_tasks.py` — a contract triple per OPEN
order whose NEWEST chain row is class I (D / R are the operator's page acts,
C / G Claude Code's — never emitted); `_tasks(root)` composes them beside the
CR tasks; pins +4; MC gate `scripts/mc_owner_tasks.py` (300 GREEN;
`--plant-any-class` RED 203/300). Live composition on 2026-09-20: two tasks —
the review-debt order and the thirteen draft CRs.

**Built (charter):** no page change (the guide card renders `L.tasks[GIX]`
as served); sweep +2 (391 → 393); CLAUDE.md pointer.

**Recorded, not built:** a richer task shape (`src`, `id`, `class`) is a CR;
`guide()`'s "Next check: Friday 17:00." is a home-page literal (F13).

# DISPOSITIONS — 2026-09-20, sixth session: Q2 / F3 per-part measurement coverage

## B-031 / Q2 — MEASURED and BUILT (CR-044 PROPOSED): 112 of the registry's 388 parts are named by a capability the health estate grades; the rest are measured by no graded capability

**Measured** (`research/R-Q2-part-coverage.md`): three ladders per part,
each from its own record — tested (a test imports it: 280 of 388, the
census's own grade), named (an exact implementation ref of one of the 70
capability-matrix rows the CAPABILITY checker grades: **112 of 388** — Health
54 of 91, Look 35 of 61, Make 11 of 116, Prove 12 of 120), receipted (a
module-keyed CAPABILITY receipt on the ledger's newest day: 3). The fifty
spec components all carry a graded receipt daily but no record maps a
module to a component, so that cannot count. `adParts()` / `APARTS` on the
page are dead since C2 (nothing reads them).

**Built (OneClick):** `reporting/part_coverage.py` (`named_by_matrix`,
`receipted_modules`, `coverage`, `project` — the census taken as already
built, one scan; an absent matrix or ledger reads null on its ladder, never
0) → `L.partCoverage`; pins +5; MC gate `scripts/mc_part_coverage.py` (300
GREEN; `--plant-substring` RED 56/300 — a name match is not a reference).

**Built (charter):** `pcRow()` under the flat registry's note on the LIVE
parts page (`vParts=function`, the v98 redefinition — the earlier `function
vParts` and the first `crew67` are overridden definitions that render
nowhere; the row was placed in each dead site once before the live one was
found, which is the finding below); sweep +4 (393 → 397); mc_render PR24 +
`--plant-cov` (the page computing `total − tested` as the named count);
CR-044 PROPOSED and indexed; `verify/research/live_proof_f3.js`.

**Prediction misses, each a finding:** the page carries THREE overridden
definitions on this path — `function vParts` (3382), `crew67=function`
(3229) and its own later redefinition — so a patch aimed at "the parts page
function" landed twice in dead code; `String(vParts).includes(...)` in the
sweep's own environment was what located the live one. Recorded as build
order F16 (the dead definitions are a deletion with a source check).

# NEW ENTRIES — 2026-09-22, seventh session: found by THE WALKER on its first run (F40)

*Each was found by `verify/walk/mc_walk.js` on the two pages already audited most — home and crew — and
then verified by reading the site it named. None was found by reading the code, in this session or the five
before it. `research/R-F40-walker.md` §8 carries the same list with its provenance.*

## B-081 — the home page COMPUTES "723 hand-offs on the record", and the sum adds units that do not add

**Basis: MEASURED** — the walker's provenance check: the token `723` appears in no leaf of the served
ledger. `cwFindings()` runs

```js
J.reduce((a,b)=>a+b.n,0)   // J = cwJoints(), n parsed out of each joint's own sentence
```

over `L.joints`, whose four rows count **120 targeting rows**, **17 passes**, **13 strategies at the T2
gate** and **573 findings**. 120+17+13+573 = 723. Two defects in one: the UI computes a total (charter law
1 — the page re-projects, it never re-derives), and the total is meaningless, adding targeting rows to
findings. The same sentence also prints "4 joints", which is honest (`J.length`).

**Status: OPEN.** Fix: emit the figure if it means something, or print the four counts as they are.

## B-082 — the home page's engineer lens still carries the fictional incident C10 removed from the crew page

**Basis: MEASURED** — the walker's temporal diff: `42` and `1.3` do not move under either perturbation.

```
Paper trader stopped silently, 42 min   cause: enable flag outside the ruled set
Cost model   one family at 1.3× — re-price lands   Fri
```

C10 (2026-09-20) replaced exactly these rows on the CREW page with `caIncident()` and `caDegraded()`,
reading the harness ledger's own alarms and `L.probes`. The home page keeps its own copies, which that walk
never saw. The walker's heading check names the same section independently: **LAST INCIDENT — ROOT CAUSE ON
RECORD** reads no key of the crew domain.

**Status: OPEN.** Fix: the two rows read `L.crewActivity.incident` and `L.probes`, as the crew page does.

## B-083 — the crew page states a 15-minute deadline while the emitted deadline is 5 minutes

**Basis: MEASURED** — the walker's temporal diff: `15` is static in the sentence *"a heartbeat on its
deadline — silence for 15 min and this page screams"*, while `L.alive.deadline` reads *"5 min — 'AMOS Health
Watcher' scheduled task; H76 data-freshness live"*. The prose contradicts the key rendered two lines above
it.

**Status: OPEN.** Fix: the sentence reads `L.alive.deadline`, or drops the figure.

## B-084 — the crew page's bell badge reads 0 until the feed page has been rendered

**Basis: MEASURED** — the walker renders pages in a fixed order; on a fresh load of the crew page the badge
reads `0` while `L.posts.posts` carries four crew posts. `cOwner()` reads the module-level `POSTS`, and only
`feedPosts()` ever fills it — so the count is right only for an operator who visited the feed first.

**Status: OPEN.** Fix: the badge calls `feedPosts()` (or reads `L.posts.posts.length`) rather than a cache
another page fills.

## B-085 — "0 implemented but pinned by no test" is a dead filter: the state it looks for does not exist

**Basis: MEASURED** — the page filters the vault walk for the state `implemented, pinned by no test`; the
emitter's vocabulary is `implemented and pinned` (30), `governed by register only — no code cites it` (13),
`no repo artefact cites it` (8). No section can ever carry the state the page asks for, so the figure is
structurally 0 and reads as a measured zero. B-077 recorded the same class from the other side (the walk
over-counting); this is the page's half.

**Status: OPEN.** Fix: the page uses the emitter's own vocabulary, or the emitter emits the state the page
names.

## B-086 — the crew page's investor lens is four literal rows under a crew heading

**Basis: MEASURED** — the walker's heading check: **THE FOUR LOOPS — EACH CHECKED BY THE NEXT** reads no
served value of the crew domain; its four rows ("Look — finds and screens / cannot create strategies /
separated") are literals. B-080 fixed this class on the FEED page's four non-owner lenses; the crew page's
investor lens was not covered.

**Status: OPEN.** Fix: the rows read `L.joints` and `L.probes`, as the owner lens does.

## THE CENSUS — what the walker says about the twenty pages, 2026-09-22

The first full walk (20 pages × 5 lenses, **1,549** findings recorded as the starting baseline - 966
static numbers, 389 unsourced figures, 176 headings a section cannot answer, 18 toast-only controls, and
**zero** dead controls or unpopulated claims once the last two precision fixes landed) puts the
remaining work where the register always suspected it was, and measures it for the first time:

| Page | Findings | Audited before? |
|---|---|---|
| look | 580 | **no** (D-1) |
| const | 255 | yes |
| trade | 142 | **no** (D-1) |
| edge | 95 | **no** (D-1) |
| chart | 80 | **no** (D-1) |
| strat | 75 | yes |
| settings | 60 | **no** (D-1) |
| ops | 50 | yes |
| analytics | 45 | **no** (D-1) |
| sharia | 40 | **no** (D-1) |
| parts, work | 30 each | yes |
| data, gaps, rules, feed, home, crew, calendar | 15 or fewer each | yes |

Eight of the ten pages deferred by D-1 carry the eight largest counts outside `const`. That is the census
the ten-page walk starts from, and the reason F40 was built before F31.

## B-085 — STRUCK, 2026-09-22, the same day it was written

~~"0 implemented but pinned by no test" is a dead filter: the state it looks for does not exist.~~

**Wrong, and corrected before anything was built on it.** The emitter's vocabulary DOES carry
`implemented, pinned by no test` (`l_emitter.py`, the vault walk's state ladder); no section holds it
*today* because B-077 fixed the walk's over-counting and every implemented section is now pinned. The page
asks a legitimate question and gets a legitimate zero.

**What the walker actually found is a limit of its own temporal diff**, and that is the finding worth
keeping: **a count that is legitimately zero cannot be distinguished from a literal zero by movement** —
neither moves when the ledger changes. Measured on the first full census: 25 of 966 static findings (3%)
are zero-valued, so the ambiguity is small and bounded, but it is real. Recorded in
`research/R-F40-walker.md` §9 as a stated limitation; such findings are judged, never assumed.

**Status: CLOSED as not-a-defect.** The register keeps the struck text: the diagnosis was only possible
because the wrong claim was still here to compare against.

# DISPOSITIONS — 2026-09-22, seventh session: the five real defects the walker found

## B-081, B-082, B-083, B-084, B-086 — FIXED in one act (F41–F46)

Each was the same class — a literal, or a page-side computation, standing where a key already carries the
fact — so each fix is the same shape: read the key.

| Entry | Was | Now |
|---|---|---|
| B-081 | `J.reduce((a,b)=>a+b.n,0)` printed "723 hand-offs" by adding targeting rows to findings | the sentence states the joint count and says the four counts *"measure different things and do not add"*; no total is computed |
| B-082 | the home engineer lens carried the 1.3× cost row, the "quarantined test" row and the 42-minute incident C10 had already removed from the crew page | `caDegraded()` (reads `L.probes`) and `caIncident()` (reads the harness ledger's own newest alarm) — the same readers the crew page uses |
| B-083 | *"silence for 15 min and this page screams"* beside an emitted deadline of 5 min | the sentence prints `L.alive.deadline`, or states it is not emitted |
| B-084 | the bell badge read `POSTS`, a cache only the feed page fills, so a fresh crew page showed 0 of 4 | it calls `feedPosts()` — the same projection the feed uses |
| B-086 | the crew page's investor lens was four literal rows under a crew heading | the rows are `L.joints`, each hand-off with its own sentence; absent, it says so |

**Pinned:** sweep +7 (402 → 409), each check planting a value and reading it back at the site, plus two
negative checks that the removed literals cannot return. **Verified:** the walker's own census — the six
findings are gone and no new finding appeared on any of the twenty pages.

*Dated note, 2026-09-22 (B-081, the second site):* the first fix landed on `cwFindings()` and the walker's
re-run still carried "723 hand-offs" — the crew panel's own header computes the identical sum. Both sites
now state the joint count and that the four counts do not add. The finding is a method note as much as a
fix: **a defect found at one site is a defect to search for**, and the census is what proves it gone.

## B-087 — the golden fixture violates two identities the live emit satisfies

**Basis: MEASURED** — `python scripts/check_contract.py --fixture`, 2026-09-22:

```
INVARIANTS RED - 2 identity violation(s):
  I6-drift-refs-resolve: an aligned drift row cites a repo artefact or test that does not exist on disk
  P4-strategies-on-book: a databank strategy has no leg on the paper book
```

Verified **pre-existing**: the same two appear when the pre-bump schema and fixture are restored and the
check is re-run, so they are not a consequence of the 1.12.0 bump. The live emit satisfies both.

The fixture is the page's offline fallback and the charter calls it "the golden specification", so a
fixture that breaks an identity the live estate keeps is a document promising something the machine does
not do. Either the fixture's drift rows cite artefacts that must exist, or the identity does not hold for a
fixture and says so.

**Status: OPEN** (build order F49).

*Dated note, 2026-09-22 (F22, the fixture's eleven keys):* the bump makes nine keys REQUIRED of the emit.
The page's EMBEDDED fixture does not carry them, so an offline page states their absence — which is honest
and needs no invented data, and the charter audit (which counts the fixture's own keys) is unaffected.
Recorded as build order **F48** rather than filled in: giving eleven keys plausible fixture values would be
inventing exactly the kind of data this whole register exists to remove.

## B-088 — the trade page overflows by 112px at phone width (B-048's class, returned)

**Basis: MEASURED** — the walker's new overflow check at 390px, 2026-09-22:

```
trade|owner     the page is 112px wider than the viewport
trade|engineer  the page is 112px wider than the viewport
```

Eighteen other page × lens combinations are clean at 390. B-048 recorded exactly this class in September
(*"a +67px horizontal overflow at 390px, present on every page"*), fixed it in CSS and measured once by
hand; X2 recorded that **no gate renders a narrow viewport**, so nothing would catch its return. It
returned, on the one page the register never audited (trade is a D-1 page).

~~**Status: OPEN** (build order F53).~~ The gate that finds it now exists: `node verify/walk/mc_walk.js
--width 390`, with its own baseline and a plant that must go RED.

*Dated correction and close, 2026-09-22, the same day:* **the heading above is wrong and is left standing
so it can be compared against.** The overflow is not a phone-width defect. Running the wide walk after the
overflow check existed showed the SAME two sites RED at **1600px, by 46px** - the narrow run found it
first, but the page was never clean at any width. Two causes, one class, each measured before it was
touched (three probes, `scrollWidth` against `innerWidth` and the offending element's own rect):

| Width | Row | Needs | Has | Cause |
|---|---|---|---|---|
| 1600px | `.ottabs`, the ticket's tab row | 368px | 300px | the `reduce-only . always` chip (56px + a 20px gap) sat in a `nowrap` flex row that fits its four tabs and `Pro` with 8px to spare |
| 390px | `.utab`, the page's own tab strip | 500px | 386px | seven tabs in a `nowrap` row with neither wrap nor scroll |

**Fixed as F53, 2026-09-22.** The chip left the tab row for its own line, still right-aligned - it is a
constitutional status note, not a tab. The tab strip scrolls (`overflow-x:auto`, tabs held at their
natural width). Neither alternative was taken and both are recorded because they are the traps: putting
`overflow-x:auto` on `.ottabs` would have **clipped the Pro popup**, an absolutely positioned descendant,
and `flex-wrap:wrap` would have dropped the chip to a second line and taken the row's bottom border with
it, leaving the active tab's ink bar under the wrong line.

**A third cause was found by searching the site rather than stopping at the first hit.** With both strips
fixed the page still ran **2px** past a 390px viewport - above the walker's 1px sub-pixel tolerance, and
the tolerance is a check, so it does not move. `.hlskin` carried `margin:0 -2px;padding:0 2px`, a bleed so
the skin's background reaches the page edge. `#main` has no side padding at any width, so the bleed
painted 2px OUTSIDE the page container at both edges - off-canvas, showing nothing - while scrolling the
document by 2. Removing it is a no-op for every child (the margin and padding cancel) and the page now
measures **0px of overflow at 1600 and at 390, under both lenses**.

## B-089 — the page kept a rulings register of its own, and one capital letter hid it

**Basis: MEASURED** — the render gate, strengthened for F13, 2026-09-22.

`const RATIFIED` held **five rulings** rendered on the rules page as *"Ratified by you — each one a
signed diff in its day"* (owner lens) and *"YOUR RULINGS ON RECORD"* (scholar lens):

```
R-CL-26  12 Jun     Crypto majors treatment
R-CL-19  3 May      Gold-backed tokens
P-R33    22 Aug     Bucket seeding at checkpoints
W-R02    yesterday  Watchdog enable-flags
T-R01    today      The disclosure rule
```

No ledger key carries a rulings register. `L.sharia.override` says so in its own words — *"today a ruling
changes only via a dated ledger addendum signed in session"*. Two rows are stamped `yesterday` and
`today`, so the page asserted rulings ratified on whatever day it was opened.

**This is B-070 at a second site.** B-070 removed four fixture *receipts* that rendered as verified, and
the forbidden literal written to keep them out — `crypto majors treatment` — has never matched, because
the page writes `Crypto` with a capital C and the test was an exact substring. The gate that exists to
catch exactly this has read GREEN over it since the day the entry was written.

**Fixed 2026-09-22 (F13).** The rows are gone; both shelves state the absence; the scholar lens renders
`L.sharia.steps`, the screen ladder the ledger does carry. Pinned by `scripts/sweep.js` — *the page keeps
no ruling register of its own*. The matching hole is closed for all 57 entries at once: a **distinctive**
phrase (three or more words, eight or more characters) is now compared with case and punctuation runs
normalised, while a short code token still requires an exact match. `research/R-F13-home-literals.md` §7
and §8.

## B-090 — the walker cannot see a relative date, a short date, or a claim with no number in it

**Basis: MEASURED** — the walker's own census, before and after F13, 2026-09-22.

Twenty pages by five lenses, and `rules|owner`, `rules|scholar` and `home|family` reported **identical
findings before and after** B-089's five fabricated ruling rows were deleted and the family lens's
unconditional *"Everything is okay."* was bound to `L.status`. It saw none of it:

| Missed | Why |
|---|---|
| `yesterday`, `today` as dates | a relative stamp carries no digits, and the provenance check reads numbers |
| `12 Jun`, `3 May`, `22 Aug` | a date with no year is not matched as a figure |
| "Everything is okay." | a qualitative claim about the whole estate names no key and sits beside no ratio, so neither the claims check nor the contradictions check applies |

The third is the register's own most common defect class, which makes it the one worth building.

**Status: OPEN** (build order **F55** — an eighth walker check: a claim about state that names no key).
The other two are recorded as stated limitations of the six text checks rather than as separate rows.

## B-091 — a plant run overwrote the walker's census, so the committed census held a planted finding

**Basis: MEASURED** — 2026-09-22, while assembling the before/after proof for F16.

`verify/walk/mc_walk.js` wrote `verify/walk/census/census.json` on every run, including a `--plant` run.
The standing habit is to finish a gate sweep with the plants, so **whatever census is committed after
that carries the planted defect**. The census committed with F13 held the heading plant's row
(`crew|owner :: headings :: THE CONSTITUTION, CLAUSE BY CLAUSE`), and the first F16 comparison against it
reported that row as a change the deletion had caused. It had not.

The baseline was never at risk — `--baseline` is a separate, deliberate flag — and no gate verdict was
wrong. What was wrong is the census, which is the input to a page walk and the thing a later session
compares against.

**Fixed 2026-09-22 (F16).** A plant run no longer writes the census: the census is the page's state, and
a plant is not the page. The contaminated census is replaced in the same act by a clean run.

## B-092 — the golden fixture asserted ten alignments nothing enforces, and held holdings for strategies it does not carry

**Basis: MEASURED** — `python scripts/check_contract.py --fixture`, 2026-09-28.

The contract's own reference L was not a lawful L. Two identities the live emit satisfies were RED on it:

| Identity | What the fixture did |
|---|---|
| `I6-drift-refs-resolve` | ten `aligned` drift rows citing `governor/envelope.py`, `router/side_guard.py`, `screen/touch.py`, `judge/gates.py`, `registry/trials.py`, `ledger/append.py`, `render_pages.py` — **module names from an earlier architecture, none of which exists** — and `test` fields that are prose, not paths |
| `P4-strategies-on-book` | its only strategy is `FIX-1`; its two positions were attributed to `M12-3 · slot 1` and `G-07 · slot 2`, strategies the fixture does not carry, with £132 and £24 of invented gain |

**Fixed 2026-09-28 (F49).** The aligned rows are now the live chain's six, verbatim: the estate's own nightly
derivation, citing files that exist, with the prose after a space where `I6` reads the path. Five clauses
lose their aligned row, because naming the enforcing file for each is the drift survey's job and inventing
one is the defect. The eight non-aligned rows stay, covering the other five status values the page renders.
The positions became one flat seed keyed to `FIX-1`. Both violations were re-planted and both went RED.

Two snapshots of a past live emit were removed from the same file in the same act: `plan` carried a
`signed_at` of 2026-09-19 and `inboxState` carried live counts and a real input id. Both now state an
absence.

## B-093 — the render gate had been RED for six days, and the defect was in the gate

**Basis: MEASURED** — 2026-09-28, reproduced against the **committed** page as well as the working copy.

```
PR1a ... PR2-gone key "learnerCards" absent from the emit but not recorded in LGONE (B-067)
MC-RENDER RED — 1 violation(s)
```

PR2 already exempts a key the page's fixture never declared — such a key has no stale value to leak. A
probe said every input pointed at PASS: `LFIX` set, 61 entries, `learnerCards` **not** among them,
`L.learnerCards` undefined. The exemption was simply not being reached:

```js
const declared = (typeof LFIX !== "undefined" && LFIX) ? LFIX.has(kk) : true;
```

`LFIX` starts as `null` and is populated only when the adapter first runs. Across seventy keys, each with a
reload and an eleven-page walk, one loses the race — and the ternary then falls through to **`true`**,
demanding a record for a key it would otherwise exempt.

**`true` is the wrong default for "not known yet".** Fixed 2026-09-28: PR2 waits for the adapter, bounded
at four seconds, and a page whose adapter never runs is reported as **that** — a finding about the adapter —
rather than defaulted past. An unevaluable check is a finding, not a pass, which is the rule the identity
checker already states in its own words.

**A fix that was attempted and reverted, recorded because the reason matters.** Filling the page's embedded
fixture with the ten missing keys looked like the obvious repair. It made things worse: the adapter *empties*
a key the fixture declares and *deletes* one it does not, so all ten stopped reaching the page's
stated-absence paths and six checks went RED, including PR23 and PR24. **A key's presence in the fixture
changes how the adapter treats its absence.** F48's decision stands, now for a measured reason rather than
an assumed one.
