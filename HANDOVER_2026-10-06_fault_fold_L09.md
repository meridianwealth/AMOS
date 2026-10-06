# HANDOVER — the fault-log fold, L09 onward

*Written 2026-10-06 by the session that folded **L08 `CR-ROW-SHAPE`**. L08 is
COMMITTED and CLOSED: repo `db23ff2`, vault `1c06f7e`. There is no uncommitted
work of mine in either tree. You are starting a cluster, not finishing one.*

---

## 0. START HERE — run these before you read anything else

In this order. Do not skip 1, and do not work from any number in this document
without re-measuring it: **every figure here was true at 2026-10-06 and other
sessions move them.**

```
py -3.14 tools/rulings_tickets.py                  # 1. rulings already GIVEN
git -C ~/Documents/AMOS-vault status --short 05-build/    # 2. whose rows are live
py -3.14 -m pytest tests/ -q                       # 3. ~26 min; record BOTH numbers
py -3.14 tools/register.py --startable             # 4. what you may start
py -3.14 tools/register_order.py --freed           # 5. BLOCKED rows that are not
```

Then read `MILESTONE_LEDGER.md` **bottom-up** for the newest entries, and the
VIEW at vault `05-build/fault-build-order.md` — its last table row is
`L09 (next)` and it names the candidate clusters.

**Step 1 is first for a reason:** open tickets are rulings Hussain has ALREADY
given from his phone that no session has written into the ledger yet. Acting as
though a decision is open when he has made it is the costliest kind of wasted
cluster.

---

## 1. WHERE YOU ARE — state at 2026-10-06, all of it re-measurable

| Question | Answer, and how I got it |
|---|---|
| Clusters folded | **L01–L08.** Addenda 580, 581, 584, 588, 589, 591, 595, 599+601 |
| Fault rows / folded / open | **112 / 23 / 89** — `py -3.14 tools/id_namespace.py --report` and `CL_DISPOSITION` |
| Suite | **6,954 passed, 8 skipped, 4 known failures.** Not 0 failures — see §2 |
| Ratchets | `FOLDED_CL_BASELINE` **23**, `UNFOLDED_CL_BASELINE` **89**, both in `tests/test_one_register.py`, both MEASURED |
| Next cluster | **L09, unchosen.** Pick it at station 2 |

### The four known failures are PRE-EXISTING and none is yours

Do not try to fix these and do not treat them as a regression you caused. Record
both numbers before and after your own work and compare:

1. `tests/test_addendum_citations_are_quote_verified.py::test_the_addendum_number_space_gains_no_new_duplicates`
2. `tests/test_fx_per_pair_cost.py::test_an_fx_failure_does_not_cost_the_crypto_blocks`
3. `tests/test_opportunity_disposition.py::test_the_live_replay_shows_fifteen_at_detection_not_twenty_two`
4. `tests/test_supersede_duplicate_orders.py::test_the_live_store_holds_one_open_order_per_condition`

**A FIFTH may appear and be nobody's fault:**
`tests/test_l_metamorphic.py::test_same_inputs_build_byte_identical_l_except_seq`
is **`CL-112`** — it asserts exclusive ownership of a shared global counter while
live emitters run. I measured the counter advancing **30032 to 30034 in six
seconds with nothing of mine running.** If it is red, check whether an emitter is
running before you believe it is you.

---

## 2. WHAT L08 LEFT OPEN — read this before you touch `done_index` or the register

### `CL-111` is LOGGED, NOT FIXED, and now LATENT. Do not read a green as closed.

`adaptive_apex/governance/done_index.py` line 284 asks `if BUILT not in status:`
against `BUILT = "BUILT"` (line 120) — a bare substring test with **no guard for
a status that declares its own state.** A row reading `**OPEN — ...** module X is
BUILT and tested` grades as a FALSE DONE.

It is green today **only because the X24 session reworded its own row `I57`**
("is BUILT and tested" → "EXISTS and is tested"). The grader is unchanged. It
will fire again the next time anyone writes BUILT descriptively in a Status cell.
Addendum 601 says this explicitly so a passing suite is not mistaken for a closed
gap.

### `CL-112` is LOGGED, NOT FIXED — see §1.

### Both are unfolded ON PURPOSE

Each repairs a **CHECK**, and **R3 forbids changing a check inside a build act**
(§7). They owe Seq rows. If you fold either, that is its own cluster with its own
evidence — and you may not do it in the same act as any other build.

### What L08 changed that can bite you

`Issuance.cell()` now **RAISES `RowShapeUnknown`** on a row whose width differs
from its header's, instead of returning a value from the wrong column. Only the
fault log and `retired-items.md` hold such rows; **the live Seq register is clean
and pinned clean**. Eight rows are declared in `id_registry.MISSHAPED_ROWS`
(shrink-only, both directions pinned).

**If you hit the raise: handle the row explicitly, do not catch-and-continue.**
The pattern is `ROW_UNREADABLE` in `done_index.py` — a verdict state that is
deliberately NOT folded into `NOT_CLAIMED`, because nothing was read, so
asserting "unclaimed" is a verdict presented as a reading.

**Three rows cannot be read by any tool** — `CL-15`, `CL-76`, `CL-77`. Read them
in the file by hand. `CL-76` and `CL-77` declare **THREE and TWO rulings**
respectively, which no tool could see before 2026-10-06.

---

## 3. THE SEVEN STATIONS, and the FOUR questions station 1 has earned

Method and record: VIEW at vault `05-build/fault-build-order.md`; the record is
always the addendum the worksheet row names, never the VIEW.

**1 re-verify · 2 cluster by mechanism · 3 rank · 4 rulings first · 5 research ·
6 break test · 7 fold**

### Station 1 has restated a row's own figure in 8 of 8 clusters. Assume it will.

Re-measure every figure a fault row states, from the code and stores, before you
build on it. Examples of how wrong: `CL-79`'s central figure existed four times
across four records and read four ways. `CL-80` said 18,598 where the measurement
is **38,540 of 38,540**.

### The four questions, each paid for by a cluster that lacked it

1. **Does the row RECOMMEND a remedy? Break-test the remedy first.** `CL-61`'s
   prescribed fix (tmp + `os.replace`) **failed 1,302 of 1,315 writes** on this
   machine with `PermissionError [WinError 5]`. Running the break test before the
   build is the only reason it did not ship.
2. **Does the row make an ABSENCE claim?** Two have been false. Never say
   missing or not-running without the inventory, a glob, and a newest-mtime check.
3. **Does the row cite a STORE and a FIELD?** `CL-80` named a store and a `tier`
   field and **that key does not exist** — the value reached disk as prose inside
   another string. A field grep returning zero is not an absence of the fault.
4. **Does the row you are reading PARSE?** (L08's own, and the one that found
   `CL-107`.) `tools/id_namespace.py --check` prints `!! MIS-SHAPED ROW`. A row
   that cannot be parsed can hide its own `YES` on whether a ruling is required.

### Station 4: search the ledger for the ROUTE, not only for the ruling

Three clusters were redirected by a record nobody had searched for:
- L05 — addendum 238 already specified HOW to fix that record.
- L06 — addendum 132.
- L07 — **`R-CL-05` (addendum 111) redirected the fix entirely**: the tier is
  DERIVED and unsuppliable, so what the caller owed was a truthful ORIGIN.

Use `scripts/check_claim.py`, `tools/id_namespace.py`, `tools/capability_inventory.py`,
and grep the ledger for **the mechanism's own words**, not just the id.

---

## 4. THE LESSON THAT COST THIS SESSION THE MOST

> **MEASURING A BLAST RADIUS IS NOT AUDITING IT.**

L08 measured "28 call sites read a cell BY NAME", wrote the number into the
addendum, and shipped a behaviour change to that accessor **without walking
them.** `done_index` reads `cell("Status")` over every issuance, so the refusal
turned the tool that answers "what is BUILT" into an exception — the suite went
from 4 known failures to **5 ERRORS**, and only the full suite found it.

**After you change what a shared accessor DOES, list its callers and open each
one.** There is a station for measuring and none for walking. Until the drill has
one, do it by hand and say in the addendum that you did.

Related: **a substring is not a reference.** That same error appeared three times
in one cluster — counting `.cell(` and getting 124 when the answer is 28, matching
"BUILT" in prose (`CL-111`), and splitting on every `|` (`CL-107`). Whenever you
count occurrences of a token, ask what else that token means.

---

## 5. TRAPS THAT WILL COST YOU TIME IF YOU DO NOT KNOW THEM

### Ledger appending — the newest-heading trap

Other sessions append every few minutes. A dated note appended to the END of the
ledger **reads as belonging to whatever heading is newest.** Two tools exist:

- `tools/fold_pending/append_addendum.py <block.md> <N>` — appends an addendum,
  re-checking N **inside the lock**.
- `tools/fold_pending/append_note.py <note.md> <N>` — appends a note, and
  **REFUSES unless N is still newest.**
- `tools/fold_pending/note_under_addendum.py <note.md> <N>` — **INSERTS inside
  addendum N's own block**, under the same lock, proving every pre-existing line
  byte-identical and the heading sequence unchanged. **Required when N's block is
  already closed**, because the seam tests parse PER ADDENDUM.

### Every addendum >= 402 must carry `^RULINGS[.:]` and `^FILES[.:]`

Mine shipped with neither and three tests caught it. **`FILES,` with a comma does
not match.** `tests/test_done_index.py::test_every_addendum_from_the_baseline_carries_rulings_and_files`
is the check; `tests/test_l_metamorphic.py` also reads the newest addendum's
RULINGS line.

### Append the addendum BEFORE the final suite

Tests read the newest addendum. A post-suite append ships unchecked.

### A snapshot taken before the lock is worthless

My first check of a 34-line insertion showed **798 added / 764 removed**, because
two addenda landed between the copy and the lock. **The real check is whether the
ledger is still a byte-exact append onto HEAD** — compute that, do not diff a
snapshot.

### Concurrent sessions — the rules that have each been paid for

- **Never `git stash`.** One failed halfway on locked files and reset 59 live ledgers.
- **Never blanket-replace in a shared file.** Re-point row by row and assert only
  your rows changed.
- **Stage the ledger WHOLE** after proving it a strict append onto HEAD (`CL-103`
  forbids synthesising it) — and **name whose addenda travel** in your message.
- **`05-build/open-items.md` is usually already dirty with other sessions' rows.**
  There is no superset proof for it. The apply scripts run a git preflight that
  names what will travel; require it to ANSWER or say UNKNOWN (its first version
  read empty git output as "clean").
- **Coordinate ids before use.** Verify with `--check` AND grep both trees. Do not
  take a peer's word; I verified `CL-111` and `CL-112` free myself.
- **Never taskkill by image.** Kill by PID, then verify `daemon_manager status`.

### Shell

Bash heredocs mangle nested quotes, backslashes and em-dashes, and backticks get
command-substituted and silently deleted. **Write patch text to a `.py` file and
run it**, or use the Write tool. The interpreter is `py -3.14`; `.venv` is dead.
`tools/verify_citations.py` and `tools/id_namespace.py` reconfigure stdout to
utf-8 because the registers carry emoji and mathematics and Windows cp1252 does
not — if you write a new CLI that prints register text, do the same.

---

## 6. THE METHOD HUSSAIN RE-STATES EACH CLUSTER — expect it, apply it unprompted

He has pasted this verbatim for L05–L08. Treat it as standing:

> Proper graded research before implementation. **Primary sources first**: journal
> papers, the practitioner's own book or blog, interview transcripts. **Read at
> least one source that argues the other way.** Grade every finding — **A**
> peer-reviewed and replicated · **B** practitioner-measured but self-published by
> someone selling something (say what) · **C** marketing or anecdote · **E** worth
> pre-registering as an experiment. **Decide on A; let B shape; never lean on C.**
>
> **Reconcile the three sources rather than rank them:** the code shows what
> actually runs, the vault shows what was intended and ruled, the research shows
> what is known to work. Where they disagree, work out why.
>
> Before adopting it, check for: reused holdout, hindsight labels, small N per
> cell, uncounted trials, cost differences, a settled ruling it re-opens, an
> existing module it duplicates. **Fix what breaks; drop the fix if it cannot be
> made honest.**
>
> Keep everything modular, step by step, and do as much as you can in one shot.
> **Solve any rulings you need to solve on your own with proper research.**
> **Check context before every build** — report back when it is full, and keep
> building until then.

**A research note must carry three legs and an `**Agreement:**` line.** Grade
cells are a bare `| A |`, not `| **A** |`. If a source could not be read from
source, **say CITED AND NOT QUOTED and let it shape nothing** — L07 and L08 both
had to.

**Every `scripts/mc_*.py` gate declares an `R24` literal** with `red`, `green`,
`same_path`, `seeds`.

### Break-test discipline that caught real defects

**Fifteen of this programme's own checks have come back false.** Write the
invariant, then **try to break it on a known-good world before trusting it.**
L08's attack pass alone found: a plant that was incomplete, a plant that broke the
live table with a hardcoded bound, **a plant that was a positive control
mislabelled as a plant**, and **an invariant with no plant at all**. Also: a
verdict string that claimed "GREEN with every plant RED" with **zero plants run**
— `all()` over an empty set. Make the verdict name how many ran.

---

## 7. STANDING RULES — VERBATIM, as CLAUDE.md requires of every handover

**R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any field,
parameter, threshold or figure in the same breath as the figure itself: **primary
source cited**, OR **"derived from data"** with the data named, OR **"chosen a
priori"** with the reasoning. **Never blank.** A number whose basis arrives later
is a number nobody can check at the moment it is used to decide something.
*(Ruled by Hussain, 2026-08-05. Carry verbatim into every handover document.)*

**R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same
response the evidence completes — not in a later summary. Every closed item
carries a **dated disposition**. **Check the record for an existing disposition
before raising a ruling; if one exists, do not re-ask.**
*(Ruled by Hussain, 2026-08-05. Carry verbatim into every handover document.)*

**R3 — BUILD THE GAP, NOT THE CHECK.** Applies whenever the system is found to
lack a mechanism it should have, **however the gap was found** — a scenario
failure, a reading of the code, a measurement, a review. The route is the same;
the trigger is not part of it.
**Name the gap before starting**: what is missing, and what the system does today
in its absence. A build that cannot name the gap it closes is a change, not a fix.
**Build what the gap needs, not the narrowest thing that turns a check green.**
Where a scenario found the gap, its expected behaviour is evidence of what the
mechanism is *for*; it is not the specification of the mechanism. The test:
**state what the mechanism does that the check does not require.** If there is
nothing, the build is scoped to the check and the gap is still open.
**Re-scoring does not gate the build** — once the mechanism is built and its own
tests pass, work continues. **Re-scoring gates the STAGE**: every scenario bearing
on a mechanism built during a stage is re-scored before that stage is declared
finished, and the result recorded whichever way it goes. A mechanism built and
never re-scored is an assertion that the gap is closed, not evidence of it.
**Where a build does not move the verdict, that is the finding** — the gap was
misidentified or is larger than the build. Record it rather than building again on
the same reading.
**Nothing about the check may be changed to accommodate the build.** Not the
scenario, not the threshold, not the criterion. Where the check appears wrong,
that is §46.3's repair route or §51's amendment route, each with its own evidence
and its own ruling, and **never taken in the same act as a build.**
*(Ruled by Hussain, 2026-08-11. Carry verbatim into every handover document.)*

**R4 — ROUTE BEFORE DECLARING BROKEN.**

**THE ROUTING — read in order, stop at the step that answers:**

```
1  our own cached data, before any literature
2  the failing thing's OWN docstring
3  the provenance AND ITS SCOPE
4  who CONSUMES the value
5  the store that records what actually happened
6  the ledger
7  only then external research
```

**THE THREE CLAUSES** — each found by running the routing against real defects,
because **a routing rule that always finds an explanation becomes a rule that
explains away real bugs:**

```
(a) a contradiction between two owners IS the finding, not a
    question about which owner is right
(b) silence is not an explanation — the steps returning nothing is
    a defect claim SURVIVING, not one answered
(c) THE LOAD-BEARING ONE: a declared gap explains the ABSENCE of
    a measurement, NEVER THE VALUE of one. "interim, UNMEASURED"
    says no measurement exists and places no bound on the error
```

**THE FORM: A DEFECT CLAIM IS MALFORMED WITHOUT ITS FILE AND ITS QUOTE**, in the
same breath as the claim.
*(Ratified by Hussain, 2026-09-25; addendum 408 carries the authorised text,
addendum 414 is the transcription. Carry verbatim into every handover document.)*

**Clause (a) is the one L08 used twice** — `CL-107` and `CL-111` are both "two
owners disagree, and that IS the finding."

---

## 8. WHAT YOU NEVER WRITE

- **A fault row's existing words.** This is why L08 declared eight bad rows
  instead of repairing them.
- **The ledger's existing text.** `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md`,
  `artifacts/` and `CLAUDE.md` are **append-only**: strike, leave struck, append a
  dated note. Never a wholesale rewrite — the wrong text is the evidence.
- **The `Order` column** — it is GENERATED. `py -3.14 tools/register_order.py --write`,
  and regenerate it LAST, after other sessions' rows have landed.
- **Anything in `legend/`** (archived, verified dead) or `meridian-reference/`
  (never edit, never import).
- **Another session's row**, even to fix a test. L08 left `I57` alone and declared
  the resulting red instead; its owning session reworded it itself.
- **A governance decision.** Implement the stated default, mark it provisional,
  surface it. **A blank ruling bracket means HALT.**

AMOS is **Sharia-screened**, never "compliant", to anyone outside engineering.

---

## 9. OTHER SESSIONS, as of this handover

Two were live in this tree. Use `ListAgents`, then `SendMessage`, and **coordinate
ids and shared files before you write.**

- **`adaptive-apex-oneclick-prod-f2`** — holds `CL-108`–`CL-110` and row `I58
  HC-DETECTOR-REPAIR`; starting `CL-108` in `adaptive_apex/health/fix_loop.py` and
  possibly `capability.py`. It confirmed it will not touch
  `tests/test_one_register.py` or the ledger.
- **The X24 session** — owns addenda 597, 600, 602, 603, 604, row `I57`, and the
  untracked `breaktest_record.py`, `mc_breaktest_lens.py`, `mc_breaktest_record.py`,
  `mc_sitting_capacity.py`, `test_breaktest_record.py`, plus
  `cost-and-paper-build-order.md` and `health-checker-closure-build-order.md`.

**Do not infer ownership from "not mine."** I did that once in chat and was wrong;
ask the session.

---

## 10. CHOOSING L09

The VIEW's `L09 (next)` row carries the candidates. At 2026-10-06, 89 rows are
open and `scripts/loop_background.py` is still the largest group at **34**, and it
**splits by gap, not by module**. Named candidates:

- **The BUILT-AND-NEVER-CALLED overfitting gates** — `CL-26`–`CL-29` (PBO/CSCV,
  signal permutation, walk-forward, planted-leak). Verdict-moving; needs a shadow
  design.
- **The creation loop's own record** — `CL-19`, `CL-49`, `CL-55`, `CL-66`,
  `CL-69`, `CL-82`.
- **Carried forward unspent:** `CL-72`, the estate-wide origin-vs-observed
  convention.
- **`CL-111` and `CL-112`** — both logged by L08, both repair a CHECK, so each is
  its own cluster and neither may ride along with a build.
- **Read `CL-15`, `CL-76`, `CL-77` BY HAND.** `CL-76` and `CL-77` declare THREE
  and TWO rulings. They were invisible to tooling until 2026-10-06 and may be the
  highest-value rows in the log precisely because nobody could see them.

**Cluster by MECHANISM, not by module and not by id adjacency.** One cluster per
session. Stop and report at the end of it.

---

*The record for L08 is addenda **599** and **601**, and 601 carries three dated
notes appended after it — read all of them, including the one saying `CL-111` is
latent rather than fixed. The VIEW is never the record; the addendum is.*
