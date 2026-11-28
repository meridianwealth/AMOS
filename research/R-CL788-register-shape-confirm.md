# R-CL788 — the fault log's splitters, and R-F46-1 / R-F46-2 taken through the four steps

Session A4, worktree wt-A4, 2026-11-20. Cluster **F46-REGISTER-SHAPE-UNWATCHED**, row **CL-788**
(the only open row; it carries register row L44 (c) and (d), `CR-REGISTER-SHAPE`).
Dispatched from batch B-9; ruling-blocked by CL-788 (d). Under Hussain's direction of 2026-11-20
(ledger note 0766b79b: *"they should get built on with provisional rulings using four step
methods and then i will be looking at them once done"*), the ask is taken through the four steps
here and the recommended option is built PROVISIONAL once this note reads READY on
`tools/ask_readiness.py`. Not a kept kind: no Sharia screening, no live order or money, no F203
ratification.

**Four-step: step 3 of 4**

*(The marker above reads step 3 until the gate lands: the commit route admits a note whose **Simulation leg:** names a gate not yet in the tree only under that marker, and the pre-registration must land before the gate. `tools/ask_readiness.py` reads the steps from the headings, not from this marker. It turns to step 4 in the results commit.)*

Measured at wt-A4 HEAD ab50dd97 against vault afb16f1 (`C:\Users\info\Documents\AMOS-vault`) and
the live alert store `data/alerts/outbox.jsonl` of the live tree.

## 1. The row, its two parts, and the route (R4)

**The claim, with its file and quote.** CL-788 (vault `05-build/open-items.md`, the CL-788 row):
*"The rulings reader still splits the fault log with its own `line.split(" \| ")` rather than the
register's cell parser, so a cell holding ' \| ' would mis-route a row; and R-F46-1/2 are still
self-resolved provisionals with no confirm."* The code it names,
`adaptive_apex/alerts/rulings.py:249`: `c = [x.strip() for x in line.split(" | ")]`.

* **(c)** the splitter — engineering, no ruling owed (the row's ruling cell: *"(d) only"*).
* **(d)** Hussain's confirm of R-F46-1 (the register-shape alarm: tier P1, keyed on register and
  content hash) and R-F46-2 (escape content pipes as `\|`), both self-resolved and provisional
  under addendum 669; listed in the standing backlog at ledger line 83581 (*"None is RATIFIED by
  this act"*); no later ledger line names either as confirmed (grep of `R-F46-1|R-F46-2` past line
  83581: none).

**Route.** Step 1 (our own data) answered: `research/measure_cl788_fault_log_splitters.py` run on
the live fault log, and the outbox read for every `register_shape:` key. Step 2 (the docstring):
`_fault_rows` says *"one owner of the split, shared by the queue and the watch"* — it owns the
split for its two consumers but is not the register's owner of a cell; `id_registry._cells` is
(*"One row's cells, splitting on UNESCAPED pipes only"*). Clause (a) applies: two owners of one
cell boundary, and they disagree on planted rows (§2). Step 4 (consumers): `_fault_rows` feeds
`routing`, `conditional_watch`, `deferred_watch`, `ledger_contradictions` and `_fault_log_items`
(the sitting's queue).

## 2. Station 1 — measured on our stores

**The splitters, live** (956 fault rows; 43 carry 114 escaped pipes; the register's parser reads
every row at 10 cells — no bare in-cell pipe today):

| splitter | rows routed unlike `_cells` (id, Needs a ruling, Status) |
|---|---|
| `alerts/rulings.py` `_fault_rows` | 0 |
| `governance/ruling_record.py` `row_cells` (the ruling WRITER) | 0 |
| `governance/role_cases.py` `candidates` | 0 |
| `scripts/backfill_external_discoveries.py` `split_row` | **1 (CL-306)** — it honours backticks, not `\|`; CL-306 has 32 backticks and 2 escapes, and its Needs/Status read shifted columns |
| `health/struck_list.py` `_cells` | 43 if pointed at the fault log — but it reads `cost-and-paper-build-order.md`, 87 rows, 0 escapes: not a fault-log reader |

**The splitters, planted** (truth known by construction):

| plant | `_cells` | rulings / ruling_record / role_cases |
|---|---|---|
| GREEN twin, as rows are written today | 10 cells | routed right |
| RED re-render with unpadded separators (`a\|b\|c`) | 10 cells, right | **1 cell: the row is DROPPED** from `_fault_rows` (`len(c) >= 10` fails) — an OPEN ruling row silently leaves the sitting's queue |
| RED bare `\|x\|` inside a cell (absolute value) | 12 cells: `cell()` refuses | 12 cells: **routed by shifted index** — Needs and Status read from the wrong columns |
| RED bare ` \| ` inside a cell | 11 cells: refuses | 10 cells read whole, wrong cell holds the text — routed right only by luck of position |
| GREEN escaped ` \| ` | right | right (the space-padded split never sees `\|`) |

So the row's own words understate it: the live defect class is not only "a cell holding ' | '
would mis-route a row" but **"a re-rendered row vanishes from the queue with nothing said"** —
which is R4 clause (b): silence where an answer is owed. `UNREADABLE` is already a queued class
(`rulings.py:157`, `QUEUED_CLASSES = frozenset({OWED, PROVISIONAL, UNREADABLE})`); a row the
reader cannot read today never reaches it.

**R-F46-1's alarm, every firing on record** (`data/alerts/outbox.jsonl`, 23 rows, six keys,
2026-10-09 to 2026-11-13):

| key (hash) | first sent | what happened |
|---|---|---|
| retired-items `c0bf2efa502d` | 10-09 10:25 | sent, resolved 10:28 |
| open-items `d7170dc4efd5` | 10-13 07:58 | sent, resolved 08:21 |
| open-items `1a0e925dba07` | 10-15 16:09 | sent, resolved 10-16 10:11 |
| open-items `ab22c777b8d5` | 10-16 10:11 | sent, resolved 10:14 |
| open-items `f11d60b55538` | 10-18 09:23 | sent; the P1 24 h repeat 10-19 09:24; resolved 09:34 |
| open-items **`e3b0c44298fc`** | 11-10 09:48 | sent (msg 558), resolved 09:52; **then 11-13 15:24 delivered as `repeat`, count 2 (msg 594), resolved 15:26** |

`e3b0c44298fc` is the SHA-256 of the empty string: `register_shape.diagnose("")` reads
`UNPARSEABLE` with that hash. Two separate emptyings of the fault log, three days apart, share one
key, so the second reached the operator labelled as a repeat of a condition resolved three days
earlier — and a mute set on the first would have silenced it. On 11-13 the same emptying paged
**twice**: `register_shape:open-items.md:e3b0…` (repeat) and
`shared_file:register-open-items:20261113T152141…` (F150 / CL-621's loss alarm, P1), both 15:24.
The five other keys behaved as R-F46-1 says (*"one re-render is one alert, however long it
stands"*, with the queue's single 24 h P1 repeat).

**R-F46-2, today.** 43 rows carry 114 escapes (three rows at addendum 669; sessions have written
the escape since). Every escape-aware reader reads all 956 rows at the header's width; the shape
watch reads all four registers SOUND.

## 3. Differential and the gap (R3)

Candidate gaps for (c), and what separates them:

1. *The splitter mis-routes a cell holding a bare pipe* (the row's reading). Separated by the
   plants: true, but the register's parser refuses such a row too, so swapping splitters alone
   turns a mis-route into a silent drop unless the refusal is surfaced.
2. *The reader drops a row it cannot read, saying nothing* (found here). The plants show a
   re-rendered row leaves the queue today; nothing the reader returns names it.
3. *No gap — the shape watch already alarms on any re-render.* Separated by the outbox: the watch
   fires per REGISTER (one P1), and is resolved when the register is repaired; the queue's
   readers in the meantime route on whatever rows they can split, and the watch does not say which
   OPEN ruling rows the queue lost. Both are needed.

**The gap, named.** The fault log's row reader in the rulings queue is not the register's cell
parser, and when it cannot read a row it drops it in silence. Today, in its absence: escaped rows
route right only because the split needs spaces; a bare pipe routes by shifted index; an unpadded
re-render drops every damaged OPEN row from the sitting's queue, `conditional_watch`,
`deferred_watch` and `ledger_contradictions`, with the shape alarm the only signal.

**Classification.** (c) touches no money, venue order, universe or compliance; no §51 / §46.3
amendment; no append-only rewrite; no external send; no new number in a decision path. Engineering.
(d) is Hussain's confirm, taken here through the four steps under 0766b79b.

**Pre-mortem — the fix failed in a month; why?** (i) The writer (`ruling_record.row_cells`, which
must keep `\|` bytes when it rejoins a row) was switched to an UN-escaping reader and rewrote
escaped rows bare — so the writer's split must stay byte-preserving. (ii) A row now yielded as
UNREADABLE floods the sitting on a mass re-render — one register-level alarm became 900 asks.
(iii) The id cell itself is damaged, so an UNREADABLE row cannot be named.

## 4. Step 1 — every option broken alone, on our stores

The ask has two parts; each option is broken on its own.

### R-F46-1 (the register-shape alarm)

| option | break, measured | verdict |
|---|---|---|
| **1a confirm as built** (P1; key = register + content hash) | Breaks on the empty register: `e3b0c44298fc` is every emptying's key; 11-10 and 11-13 were two incidents under one key, the second sent as `repeat` count 2 and mutable by the first's mute. Double page on 11-13 with F150's `shared_file` alarm. Holds on the five re-render keys. | breaks on one class (loss) |
| **1b P1, keyed on register + hash + incident** (a new key each time the register goes from SOUND to not-SOUND) | Fixes the empty-hash collision. Does not fix the double page on a loss. Needs the incident boundary, which the outbox already records (`resolved` row): no new store. On record, 10-16 10:11 `1a0e…` resolved in the same second `ab22…` was sent: a damaged register edited again while still damaged. 1a paged twice for it; 1b would page once only if the register never read SOUND between them, which the outbox cannot show (it records keys, not verdicts) — unmeasured. No SOUND → not-SOUND flap shorter than 3 days is on record (the e3b0 pair). | breaks on the double page; the merge is unmeasured |
| **1c P1 as built, but a register that is EMPTY or has LOST lines is F150's, not this alarm's** (`register_shape` yields no candidate when `shared_watch` has an open event for that register, or when the content is empty) | Removes the collision (the empty hash is never keyed) and the double page. Leaves the five re-render keys exactly as they fired. Break: a register emptied while the shared watcher is not running would page from nothing — `shared_watch` must be read alive (its own liveness rule), else this alarm keeps the case. | holds if F150's liveness is read |
| *1c, measured further (added before step 2's commit)* | `governance/shared_watch.py` was first committed 2026-11-10 16:30Z (f6b1a25e); its first copy of `register-open-items` is 2026-11-11 12:32Z and its four loss events start 2026-11-11 (`data/governance/shared_watch/events.jsonl`). **The 11-10 09:48 emptying predates the watcher: under 1c without the liveness fallback it would have paged NOTHING.** Its heartbeat (`heartbeat.json`, stamp 2026-11-20T17:01:34Z, 45,570 polls) is the liveness to read. The watcher is itself supervised: `scripts/daemon_manager.py:216` runs it as `shared_watch`, and `alerts/rules.py`'s P0 `daemon:{name}` rule has paged `daemon:shared_watch` (4 outbox rows), so a dead watcher is not silent — but a P0 "daemon down" does not say a register was emptied, which is why the fallback keeps the shape alarm when the heartbeat is stale. The 11-17 17:58 loss (1653 → 1651 lines) paged `shared_file` alone; the register stayed SOUND, so 1c changes nothing there. | 1c holds only with the fallback |
| **1d demote to P2 (nightly receipt)** | The five re-renders were each repaired within 3 to 23 minutes of the page except `1a0e…` (18 h) and `f11d…` (24 h); a nightly receipt arrives hours after every register reader has failed. R-F46-1's basis (Ctrl+Z while the tab is open) stands on this record. | breaks |

### R-F46-2 (escape content pipes)

| option | break, measured | verdict |
|---|---|---|
| **2a confirm** | 43 rows, 114 escapes, all read at width by every escape-aware reader; shape watch SOUND on all four registers. One reader mis-reads one escaped row: `backfill_external_discoveries.split_row` on CL-306 (it honours backticks, not `\|`). That is the reader's defect, not the escape's. | holds |
| **2b revert to bare pipes** | 43 rows would read at more than 10 cells: `cell()` refuses all 43, `_fault_rows` routes them by shifted index, and an Obsidian re-render tears them (the 2026-10-08 incident). | breaks |
| **2c rewrite the prose to carry no pipe** (`abs(x)` for `\|x\|`) | Of the 114 escapes, many sit inside verbatim code quotes (CL-788's own `line.split(" \| ")`); rewriting them breaks R4's form rule (*"A DEFECT CLAIM IS MALFORMED WITHOUT ITS FILE AND ITS QUOTE"*) and S6's correct-in-place rule for rows already written. | breaks |

### (c) the splitter — options carried for completeness (engineering, not part of the ask)

| option | break | verdict |
|---|---|---|
| **c1** `_fault_rows` reads through `id_registry._cells`, and a row not at the header's width is yielded as UNREADABLE with its id (not dropped) | Pre-mortem (ii): a mass re-render would queue every row UNREADABLE. Measured guard: today 0 such rows; on a re-render the register alarm already fires. Bound by yielding the UNREADABLE rows as ONE queue item per register naming the ids, not one each — to be settled in step 3. | holds with the bound |
| **c2** swap the split only (`_cells`), keep dropping short rows | Plant: the unpadded re-render reads RIGHT under `_cells` (10 cells), but a bare-pipe row (12 cells) still routes by shifted index unless dropped — and if dropped, silent. | breaks (silence) |
| **c3** leave it (latent) | The unpadded-separator plant drops an OPEN ruling row today. | breaks |

## 5. Step 2 — research at each break, graded, quoted from full text

Read by a research leg (this session, 2026-11-20) at each break of section 4. **Reading depth,
stated:** S7 and S8 (PDFs) were read page by page; the other pages were fetched in full and the
quotes were extracted by the fetch tool from that full text — they are quoted as returned and were
not re-checked byte for byte here. Earlier notes are not carried over unread: R-F46's own sources
(GFM, Cvach 2012) are re-read or marked below.

| # | Source | Grade, and why | Full text |
|---|---|---|---|
| S1 | GitHub Flavored Markdown Spec, §4.10 "Tables (extension)", https://github.github.com/gfm/ | A — the published normative spec | yes |
| S2 | RFC 9413, "Maintaining Robust Protocols" (Thomson, Schinazi, IAB, 2023) | A — published RFC (informational) | yes |
| S3 | RFC 1122 §1.2.2 "Robustness Principle" (Braden 1989) — **argues the other way on Q2** | A — Internet standard | partial: the opening of §1.2.2 only |
| S4 | Prometheus Alertmanager, overview page, https://prometheus.io/docs/alerting/latest/alertmanager/ | B — the vendor's specification of its own tool; open source (CNCF), sells nothing directly; describes a design, measures nothing | yes |
| S5 | Prometheus Alertmanager, "Configuration" (`inhibit_rule`, `repeat_interval`) | B — as S4 | yes (100k of 111k characters) |
| S6 | Google, *Site Reliability Engineering*, ch. "Monitoring Distributed Systems" | B — practitioner text; Google sells cloud and SRE services; anecdote, not measured | yes |
| S7 | HSE, "Better alarm handling", Chemicals Sheet No 6 (CHIS6, 3/00) | A− — regulator guidance from the Milford Haven investigation; not peer-reviewed | yes, 4 pages |
| S8 | NIH ORF Technical News Bulletin 122, "Alarm Management", May 2022 | C — a secondary explainer of ISA-18.2; shapes nothing | yes |
| S9 | MITRE ATT&CK for ICS, T0878 "Alarm Suppression" — **argues the other way on suppression** | C — curated knowledge base; adversarial suppression only | yes |

**NOT USED** (only an abstract, a refusal or a paywall reached): Cvach 2012 (PMC served a browser
check; Europe PMC 500/403) — so R-F46-1's own citation of it is **not re-read and not leaned on
here**; Joint Commission SEA 50 (403); ANSI/ISA-18.2 and EEMUA 191 (paywalled — S7 and S8 only
cite them); SINTEF YA-711 and the IOGP report (404).

### 5.1 At the breaks of R-F46-1 (1a to 1d)

* **1a's collision and 1b (a recurrence after a clear).** No source read here states that a
  recurrence after a clear must carry a new identity; ISA-18.2 is where that rule would live and it
  was not reachable. S5 implies only that a NEW firing breaks repeat suppression: *"Notifications
  are not repeated if any new alerts have fired or any firing alerts have resolved"*. **So 1b's
  premise is unsourced (grade E at best), and the 1a break stands on our own measurement alone** —
  the two emptyings under `e3b0c44298fc`.
* **1c (one alarm muting another).** Inhibition is a documented design: S4, *"Inhibition is a
  concept of suppressing notifications for certain alerts if certain other alerts are already
  firing."*; S5, *"An inhibition rule mutes an alert (target) matching a set of matchers when an
  alert (source) exists that matches another set of matchers."* Duplicate pages are named
  unnecessary by S6: *"Are other people getting paged for this issue, therefore rendering at least
  one of the pages unnecessary?"* and *"Every page should be actionable."* **The over-mute risk**
  is S5's own rule: if *"all the label names listed in `equal` are missing from both the source
  and target alerts,"* then *"the inhibition rule will apply."* — an inhibition whose join key is
  absent mutes everything. **The other way:** S9, *"Adversaries may target protection function
  alarms to prevent them from notifying operators of critical conditions."* (C; adversarial, not a
  failed suppressor). **No source read addresses a DEAD suppressor** — the case 1c's liveness
  fallback exists for; that fallback rests on our measurement (the 11-10 emptying predates the
  watcher), not on literature.
* **1d (demote to a nightly report).** S7, the flood that preceded an explosion: *"In the last 11
  minutes before the explosion the two operators had to recognise, acknowledge and act on 275
  alarms."*; and among EEMUA's quick fixes it lists *"re-engineer repeating alarms;"* and
  *"suppress alarms from out-of-service plant;"*. These argue against duplicates, not against
  timeliness; nothing read argues a damaged register can wait a night. 1d's break (repair times of
  3 to 23 minutes on record) stands on our data.
* **Fatigue** (why the double page matters): S6, *"When pages occur too frequently, employees
  second-guess, skim, or even ignore incoming alerts"* (B); S8, *"resulting in an operator
  unintentionally missing or ignoring important alarms because they are overwhelmed by the number
  of alarms."* (C). No peer-reviewed measurement was reachable (Cvach NOT USED).

### 5.2 At the breaks of R-F46-2 (2a to 2c) and of (c)

* **2a / 2b.** S1: *"Include a pipe in a cell's content by escaping it, including inside other
  inline spans:"* (Example 200: `\|` inside a code span renders as a pipe). So the escape is the
  spec's form, and a bare pipe — even inside backticks — splits the cell: 2b reverts to a form the
  spec itself reads as an extra cell. This also settles `backfill_external_discoveries.split_row`
  (it keeps a pipe inside backticks): **it is the reader that departs from the spec**, not CL-306.
* **(c) and the silent drop.** S1 is lenient about width: *"If there are a number of cells fewer
  than the number of cells in the header row, empty cells are inserted."* … *"If there are
  greater, the excess is ignored:"* — the renderer never refuses a row, which is exactly how a
  shifted index passes in silence. S2 argues for refusing loudly: *"negative consequences to
  interoperability accumulate over time if implementations silently accept faulty input."* (§2)
  and *"Tolerating unexpected input instead conceals problems, making it harder, if not
  impossible, to fix them later."* (§4.2), conceding *"Problems in other implementations can
  create an unavoidable need to temporarily tolerate unexpected inputs."* (§4). **The other way:**
  S3, *"Be liberal in what you accept, and conservative in what you send."* Scope: S2 and S3 are
  about network protocols; carrying them to an internal register is our reading.

## 6. Step 3 — the options refined, and the RECOMMENDATION

Every option here was broken in step 1 (section 4); refining added no new option, only bounds on
1c and c1, each measured in step 1.

**RECOMMENDATION for R-F46-1: confirm the tier (P1) and the content-hash key for a RE-RENDER, and
refine with 1c — the shape alarm yields no candidate for a register whose content is EMPTY or for
which `shared_watch.open_events` holds an open loss event, PROVIDED the caller's daemon liveness
reads `shared_watch` alive; when it does not (or liveness is not supplied), the shape alarm keeps
the case exactly as built.** Reasons, from steps 1 and 2:
* 1a's five re-render keys behaved as ruled (one page per re-render, the single 24 h P1 repeat);
  the tier's basis — a repair in 3 to 23 minutes on record — breaks 1d.
* 1a's one break is the LOSS class: the empty hash `e3b0c44298fc` collided two incidents, and on
  11-13 the same loss paged twice. Since F150 (CL-621) a loss is the shared-file alarm's, keyed on
  the file and the copy before the loss — a key that does NOT collide across incidents. Inhibition
  (S4, S5) is the documented design for exactly this, and S6 names the second page unnecessary.
* The fallback exists because no source covers a dead suppressor and our own store shows the
  11-10 emptying predates the watcher. It reads the liveness the P0 `daemon:` rule already reads
  (`daemons_down`'s `daemon_alive`, rules.py:1091) — **no new number**: not a heartbeat age of our
  choosing. S5's over-mute rule is met by keying the inhibition on the same register only (the
  watcher's `register-<name>` file matched to the shape alarm's register), never by absence.
* 1b is not taken: its premise is unsourced (step 2) and, with 1c, the only collision on record
  (the empty hash) never reaches the key. **Residual, stated:** with the watcher DEAD, an emptied
  register still keys on `e3b0…` — but then the P0 `daemon:shared_watch` pages beside it.

**RECOMMENDATION for R-F46-2: confirm (2a).** The escape is the spec's form (S1, Example 200), 43
rows and 114 escapes read at width in every escape-aware reader; 2b re-creates the 2026-10-08
damage class and 2c breaks R4's quote rule and S6.

**The engineering part (c), refined: c1 with its bound.** `_fault_rows` reads each row through
`id_registry._cells` (the register's parser — not a copy) and yields only rows at
`FAULT_LOG_HEADER`'s width, as `handoff_check.open_fault_rows` already does; a row NOT at width is
no longer dropped in silence nor routed by a shifted index: `_fault_log_items` raises ONE
`UNREADABLE` queue item per register naming every such row's id (the pre-mortem's flood bound —
one item, not one per row; `UNREADABLE` is already a queued class, rulings.py:157). The ruling
WRITER `ruling_record.row_cells` is left alone: it must keep `\|` bytes when it rejoins a row
(pre-mortem (i)). What the mechanism does that the check does not require: it names the lost rows,
so a re-render's damage reaches the sitting by id rather than only as one register alarm, and it
retires the shifted-index route for every consumer of `_fault_rows` (earned_authority,
provisional_build, the watches), not only the queue.

**Out of this build, to be logged through the door as leftovers:** `scripts/backfill_external_
discoveries.py` `split_row` mis-reads CL-306 today (keeps a pipe inside backticks, against S1);
`handoff_check.open_fault_rows` drops a mis-shaped row in silence.

## 7. Step 4 — Pre-registration (fixed before any code of the build or the gate is written)

Gate **`scripts/mc_cl788_fault_rows_and_loss_page.py`**, committed ALONE after this section and
before any scored run. Seeds fixed **788, 789**, 300 worlds each; a fresh seed by `--seed`. No
clock is read; a world is determined by (seed, index). The gate calls the SHIPPED functions —
`rulings._fault_rows`, `rulings.routing`, the new `rulings.misshaped_fault_rows(vault)` (a list of
`(id, line_no, cells)` for every `| **CL-` row not at `FAULT_LOG_HEADER`'s width) and
`rules.register_shape(root, vault=..., daemon_alive=...)` — on a temp vault per world.

**Reader worlds.** A synthetic fault log of 20 to 60 rows, each at the header's 10 cells, its
Needs-a-ruling cell drawn from the classes `ruling_cell` reads (`**YES** — …`, `no`, a RULED cell
citing an addendum, `—`), Status from {OPEN, ~~OPEN~~ FOLDED, DONE}; in 0 to 30 % of rows one
cell carries an escaped pipe (` \| ` or `\|x\|`); then 0 to 5 rows are DAMAGED, each by one of:
(d1) unpadded separators (`a|b|c`), (d2) a bare ` | ` inside a cell, (d3) a bare `|x|` inside a
cell. Truth is the row as generated, before damage.
* **G1 no mis-route:** every row the shipped `_fault_rows` yields routes as its truth on (id, the
  `ruling_cell` class of Needs, Status) — **0** mis-routes.
* **G2 no silent loss:** every damaged row is either yielded and routed as its truth, or named by
  `misshaped_fault_rows` — **0** lost.
* **G3 nothing else moves:** every UNDAMAGED row's `routing` entry is identical shipped and under
  the HEAD reader — **0** differences. And on a copy of the LIVE fault log (956 rows at vault
  afb16f1 or later), `routing` is identical shipped and HEAD — **0** differences.

**Alarm worlds.** A register state from {SOUND, RE-RENDERED (non-empty, a table fingerprint
changed), EMPTY}, × an open `shared_watch` loss event for that register {yes, no}, × daemon
liveness for `shared_watch` {alive, dead, not supplied}; `RS.watch` and `SW.open_events` are fed
the world through the shipped functions' own inputs (temp vault and temp `data/governance/
shared_watch` store).
* **G4 the rule:** with the watcher ALIVE and the register EMPTY or carrying an open loss event,
  `register_shape` yields **no** candidate for it; in every other world it yields exactly what the
  HEAD rule yields, key included — **0** violations.
* **G5 materiality, one page per loss:** in every world with the watcher alive and an open loss
  event, the P1 pages from `register_shape` + `shared_file_loss` together number **1** shipped,
  and **2** under the plant in every such world where the register is not SOUND.

**PLANTS (same path), each must read RED:** (P-A) `_fault_rows` replaced by its text at HEAD
ab50dd97 (`line.split(" | ")`, `len(c) >= 10`): G1 or G2 RED. (P-B) `register_shape` replaced by
its text at HEAD ab50dd97 (no liveness, no loss read): G4 and G5 RED. The shipped run is the GREEN
twin; it must PASS on both fixed seeds and on one fresh seed.

REPORTED, not gated: the count of damaged rows by damage kind and how each was handled (yielded
right / named); the live file's 43 escaped rows' routing.

**Pinned by tests, not the gate:** the flood bound (one `UNREADABLE` queue item per register
however many rows are mis-shaped), and the writer `ruling_record.row_cells` unchanged.
**Materiality, stated:** every gated clause is a count with tolerance 0; G5 is the one effect
claim, and it is a per-world equality, so no standard error is owed.

**Sources the build leans on, by grade** (the step 2 table's rows, grade first; nothing new):

| Grade | Source | Leaned on for |
|---|---|---|
| A | S1 GFM §4.10 | the escape is the spec's form; a renderer never refuses a row (why silence is possible) |
| A | S2 RFC 9413 | refuse loudly rather than tolerate in silence (the UNREADABLE item) |
| B | S4, S5 Alertmanager (CNCF open source, sells nothing directly) | inhibition as design; the absent-key over-mute rule (key the inhibition on the register) |
| B | S6 Google SRE book (Google sells cloud) | a second page for one issue is unnecessary |

**Simulation leg:** scripts/mc_cl788_fault_rows_and_loss_page.py (the gate pre-registered above;
its R24 literal names plants P-A and P-B and the shipped GREEN twin).

**Agreement:** (as of step 3, before the results) the code (what runs: `_fault_rows` splits on
`" | "` and drops short rows; `register_shape` keys every loss on `e3b0…`), our measurement (the
plants and the outbox's 23 rows) and the research (S1, S2, S4 to S6) agree on the reader and on
inhibiting the loss page. They DISAGREE on one point: the vault's R-F46-1 reads *"one re-render is
one alert, however long it stands"* for every damage, and the store shows a loss is not a
re-render — two incidents under one key, and a second alarm owns losses since F150. Nothing read
covers a dead suppressor; that clause rests on our measurement alone. The results section will
restate this line against the gate.

## 8. Step 4 — Pre-registration AMENDED, before the gate is written or any run (2026-11-20, same session)

**What was wrong with section 7, found before any code:** it made the gate score the SHIPPED
functions, including `rulings.misshaped_fault_rows`, which does not exist until the build. A
provisional build may start only once this note reads READY (ledger 0766b79b; `governance/
provisional_build.py`), and READY needs results — so section 7 could never be satisfied before
the build it is meant to admit. The four steps simulate the RECOMMENDATION before it is built, as
A2's provisional notes do (`research/R-CL941-junk-first-bar.md`, its step-4 gate). **Section 7
stands struck in substance by this one; its worlds, seeds, clauses and plants are kept; only what
each clause is scored ON changes.**

Gate **`scripts/mc_cl788_fault_rows_and_loss_page.py`** (same path), committed ALONE after this
section and before any run. Seeds **788, 789**, 300 worlds each, fresh by `--seed`. It carries
two REFERENCE policies written from section 6, and imports HEAD's real functions as the plants:
* **REF-reader (c1):** cells by `id_registry._cells` (imported, not copied); a `| **CL-` row at
  `FAULT_LOG_HEADER`'s width is yielded; any other is NAMED as mis-shaped (id read by
  `_cells(line)[0]`, falling back to the `**CL-n**` token at the line's start).
* **REF-alarm (1c):** HEAD's `rules.register_shape(root, vault=…)` called unchanged, then its
  candidate for a register DROPPED iff `daemon_alive.get("shared_watch") is True` and (the
  register's text is empty, or `shared_watch.open_events(root)` holds an event whose `file` is
  `register-<the register's stem>`). Nothing else is dropped.

The clauses, scored on the references (HEAD's functions as plants):
* **G1** every row REF-reader yields routes as its truth (id, `ruling_cell` class of Needs,
  Status) — **0** mis-routes;
* **G2** every damaged row is yielded and routed right, or named — **0** lost;
* **G3** every undamaged row routes identically under REF-reader and HEAD's `_fault_rows` — **0**
  differences; and on a copy of the LIVE fault log, **0** differences over all its rows;
* **G4** with `shared_watch` alive and the register EMPTY or carrying an open loss event,
  REF-alarm yields no `register_shape:` candidate; in every other world it yields exactly HEAD's
  candidates, keys included — **0** violations (a world's register state is checked: RE-RENDERED
  and EMPTY worlds must read not-SOUND on `register_shape.diagnose`, SOUND worlds SOUND, or the
  world is reported as malformed and counted a failure);
* **G5** in every world with `shared_watch` alive and an open loss event, P1 candidates from
  REF-alarm plus HEAD's `shared_file_loss(root)` number **1**; under P-B, **2** in every such world
  whose register is not SOUND.
* **P-A** HEAD's `rulings._fault_rows` in REF-reader's place: G1 or G2 must read RED. **P-B**
  HEAD's `rules.register_shape` unwrapped: G4 and G5 must read RED. GREEN twin: the references.

**After the build** (not part of this gate, which is not edited again): tests hold the shipped
`_fault_rows`, `misshaped_fault_rows` and `register_shape(…, daemon_alive=…)` EQUAL to the two
references on the gate's own worlds, plus the flood bound and the writer pin of section 7.

## 9. Step 4 — Results of the gate as pre-registered (run 1, 2026-11-20): FAIL on the reference

Run at e1fef80b (the gate as committed, unedited), live vault `C:\Users\info\Documents\AMOS-vault`.
Fixed seeds 788 and 789, 300 worlds each; fresh seed 20261120, 300 worlds. Printed verbatim:

```
seeds [788, 789], 300 worlds each; damaged rows 1436
  REPORTED d1 unpadded: {'yielded right': 0, 'named': 0, 'lost': 482}
  REPORTED d2 bare ' | ': {'yielded right': 0, 'named': 489, 'lost': 0}
  REPORTED d3 bare |x|: {'yielded right': 0, 'named': 465, 'lost': 0}
REF  G1 mis-routes 0, G2 lost 482, G3 undamaged diffs 0, live: 963 rows, 0 named, 1 diffs
REF  G4 violations 0, malformed worlds 0, G5 worlds 112, not one page 0
P-A  mis-routes 489, lost 971
P-B  G4 violations 95, two pages 72 of 72 not-SOUND loss worlds
PLANTS RED (as they must)
FAIL: G2 482 lost; G3 0 + 1 live difference(s)
```
```
seeds [20261120], 300 worlds each; damaged rows 784
  REPORTED d1 unpadded: {'yielded right': 0, 'named': 0, 'lost': 262}
  REPORTED d2 bare ' | ': {'yielded right': 0, 'named': 256, 'lost': 0}
  REPORTED d3 bare |x|: {'yielded right': 0, 'named': 266, 'lost': 0}
REF  G1 mis-routes 0, G2 lost 262, G3 undamaged diffs 0, live: 963 rows, 0 named, 1 diffs
REF  G4 violations 0, malformed worlds 0, G5 worlds 43, not one page 0
P-A  mis-routes 256, lost 518
P-B  G4 violations 42, two pages 25 of 25 not-SOUND loss worlds
PLANTS RED (as they must)
FAIL: G2 262 lost; G3 0 + 1 live difference(s)
```

**The alarm half (R-F46-1's 1c) PASSES** on all three seeds: G4 0 violations, 0 malformed worlds,
G5 one page in every alive-with-loss world; P-B RED on both clauses. **The reader half (part (c),
c1 as section 6 wrote it) FAILS G2 and G3.** By R3 that is the finding, and the gate is not
changed to meet it. The two causes, each read off the code, not inferred:

1. **G2 — c1 inherited HEAD's row SELECTOR.** `ref_reader` keeps a line only if
   `line.startswith("| **CL-")` — the same test as `rulings._fault_rows` (rulings.py:247). A d1
   re-render (`|**CL-n**|…|`, no padding anywhere, the gate's d1) is skipped before it is split,
   so it is neither yielded nor named: every d1 row lost (482 and 262). Section 6 named the WIDTH
   check as the cure and never looked at the selector in front of it. Station 1's d1 plant kept the
   padded prefix, which is why step 1 read d1 as "10 cells, right" under `_cells` and did not see
   this. **Step skipped: step 1 broke c1 on a plant whose prefix was not damaged.**
2. **G3 live — `_cells` UNESCAPES.** One live row moves: CL-306, whose Status cell carries
   `\|first fill - touch\|`. HEAD's space-split keeps the written bytes `\|`; `_cells` returns `|`
   (id_registry.py:3391, *"if s[k] == "\\" and k + 1 < len(s) and s[k + 1] == "|": cur.append("|")"*).
   The routing CLASS is the same (NOT_OWED both); the Status TEXT differs, and G3 scores the text.
   The synthetic worlds escape only cells 1 to 6, which route never reads, so only the live leg
   could see this. A consumer that rejoins or displays a cell would see different bytes — the
   hazard section 6 named for the writer (pre-mortem (i)) applies to every consumer of
   `_fault_rows`, not only `ruling_record.row_cells`.

**Agreement, restated against run 1:** code, measurement and research still agree on the alarm
(1c) and on the escape being the spec's form (S1). They now DISAGREE on the reader: the research
(S1) says `\|` renders as `|`, so unescaping is the spec's reading; the gate's "nothing else moves"
says the bytes consumers see today must not change. Section 10 resolves it for the bytes.

## 10. Step 4 — Pre-registration AMENDED a second time, before the gate is edited or run again (2026-11-20, same session)

**This is the reader policy's SECOND trial, declared (uncounted trials, step 14).** Run 1 stands
in section 9 as recorded. The clauses G1 to G5, the worlds, the damage kinds, seeds 788 and 789,
300 worlds, plants P-A and P-B and REF-alarm are ALL unchanged. Only REF-reader changes, in two
places, each answering one cause of section 9:

* **Selector:** a line is a fault row iff it matches `^\|\s*\*\*(CL-\d+)\*\*` (the gate's own
  `_ID`), not `startswith("| **CL-")`. Then, as before, at `FAULT_LOG_HEADER`'s width it is
  yielded, otherwise NAMED.
* **Bytes:** cells are split by `id_registry._cells` (the register's parser, unescape-aware, so a
  `\|` never splits a cell) and each cell is then RE-ESCAPED to its written form
  (`cell.replace("|", "\|")`), so a consumer reads the same bytes HEAD gives it for every row
  HEAD reads at width. Why bytes and not the rendered text: no consumer of `_fault_rows` reads a
  pipe's meaning, `routing` and the queue display the text, and the writer rejoins it; keeping
  bytes moves nothing a consumer can see (G3), and the spec's rendering stays a renderer's job.

The gate script is edited in `ref_reader` ONLY, committed alone after this section and before
run 2. Run 2: fixed seeds 788 and 789, then ONE fresh seed fixed here, **1788**, 300 worlds. The
verdict is run 2's, both legs; if run 2 fails, the reader part goes to the hand-off as a finding
and is not amended a third time in this note.

The build's tests (section 8, last paragraph) then hold the shipped `_fault_rows` and
`misshaped_fault_rows` equal to THIS REF-reader.

*(Dated addition, 2026-11-20, after run 2, wording only: the gate this section amends is `scripts/mc_cl788_fault_rows_and_loss_page.py`, the one section 8 names; its path is written here because `tools/ask_readiness.py` reads the gate from the pre-registration's own text (G1). Nothing above is changed.)*

## 11. Step 4 — Results of run 2 (the gate as amended in section 10, ed8fd8c3): PASS

Run at ed8fd8c3, live vault `C:\Users\info\Documents\AMOS-vault`. Printed verbatim:

```
seeds [788, 789], 300 worlds each; damaged rows 1436
  REPORTED d1 unpadded: {'yielded right': 482, 'named': 0, 'lost': 0}
  REPORTED d2 bare ' | ': {'yielded right': 0, 'named': 489, 'lost': 0}
  REPORTED d3 bare |x|: {'yielded right': 0, 'named': 465, 'lost': 0}
REF  G1 mis-routes 0, G2 lost 0, G3 undamaged diffs 0, live: 965 rows, 0 named, 0 diffs
REF  G4 violations 0, malformed worlds 0, G5 worlds 112, not one page 0
P-A  mis-routes 489, lost 971
P-B  G4 violations 95, two pages 72 of 72 not-SOUND loss worlds
PLANTS RED (as they must)
PASS
```
```
seeds [1788], 300 worlds each; damaged rows 719
  REPORTED d1 unpadded: {'yielded right': 244, 'named': 0, 'lost': 0}
  REPORTED d2 bare ' | ': {'yielded right': 0, 'named': 251, 'lost': 0}
  REPORTED d3 bare |x|: {'yielded right': 0, 'named': 224, 'lost': 0}
REF  G1 mis-routes 0, G2 lost 0, G3 undamaged diffs 0, live: 965 rows, 0 named, 0 diffs
REF  G4 violations 0, malformed worlds 0, G5 worlds 50, not one page 0
P-A  mis-routes 251, lost 495
P-B  G4 violations 49, two pages 35 of 35 not-SOUND loss worlds
PLANTS RED (as they must)
PASS
```

Every gated clause holds on both fixed seeds and the pre-registered fresh seed; both plants bite.
Unpadded re-renders are now READ RIGHT (not merely named); bare-pipe rows are NAMED, never routed
by shifted index; the live log (965 rows) routes identically, bytes included. **Counted trials,
stated:** the alarm policy ran once and passed; the reader policy ran twice (section 9 failed,
recorded), and passed on its second, pre-registered before the run.

**Agreement, restated against the gate:** code, our measurement and the research now agree on
both halves. The one disagreement section 9 opened (spec rendering vs bytes consumers see) is
resolved for the bytes: the spec (S1) governs the SPLIT, and the written bytes are what a consumer
reads. The disagreement of section 7 stands as the ruling's: R-F46-1 as worded makes a loss a
re-render; the recommendation (1c) inhibits the shape page for a loss the shared-file alarm owns,
and the gate shows one page per loss with the watcher alive, two without the refinement. Nothing
read covers a dead suppressor; the fallback keeps today's page there.

**The build this admits** (provisional under ledger 0766b79b, R-F46-1 and R-F46-2 still to be
confirmed by Hussain): `rulings._fault_rows` and a new `rulings.misshaped_fault_rows` equal to the
section 10 REF-reader; `_fault_log_items` raising ONE `UNREADABLE` item per register naming the
mis-shaped rows; `rules.register_shape(…, daemon_alive=…)` equal to REF-alarm, its caller passing
the liveness `daemons_down` already reads. Tests hold each equal to its reference on the gate's
worlds, plus the flood bound and the writer pin.

*(Dated addition, 2026-11-20, wording only: these are the results of the pre-registration at commit 8925c925 (section 10), which amends 36a0d78e (section 8); the gate as run is scripts/mc_cl788_fault_rows_and_loss_page.py at ed8fd8c3.)*
