# R-CL244 — the release model: the standing loops run a frozen, non-git release of a tested commit

Session adaptive-apex-oneclick-prod-c5, 2026-10-17. Ruled: ledger addendum 717 (rulings 1–4, Hussain, 2026-10-15,
"accepted", conditional on the path inventory) and addendum 783 (Hussain, 2026-10-17, *"reopen 244 and get the full
fix"*). Assigned by amos-assistant under addendum 773 (assignment `F22-HARNESS-HYGIENE#1`). Register row: fault
CL-244, REOPENED 2026-10-17 (vault a1b204e). Built by `FIX_DRILL.md`. Everything in this note is dated; the §0
pre-registration was written before any measurement in §2 onward was taken.

## 0. Pre-registration — written before the build

**The claim.** The ten standing loops in `scripts/daemon_manager.py` `LOOPS` can run from an EXPORT of one commit
placed beside the repository, sharing the live `data/` through a directory junction, with the release's stamp as
the code identity every record row carries; a weekly release (plus urgent fixes) replaces the loops' code only
through that export; and a release restarts a strategy's evaluation window only where a replay of recent days shows
its decisions change.

**What would refute the design, fixed before measuring:**
- R1. A loop that, run from the export, WRITES under the export's own files (anything not reached through a
  junction). Threshold: one such write in the dynamic inventory of §3 is a refutation of the junction set as drawn
  (the set is widened or the writer is re-pointed, never the finding dropped).
- R2. A loop that, run from the export, raises on a path it would not raise on in the tree (the junction
  changes `Path.resolve()`: a resolved data path escapes the release root). Threshold: one traceback naming a
  `relative_to` / `is_relative_to` / `commonpath` failure in a one-cycle run.
- R3. The store guard or any CL-167 reader failing OPEN from the export after the live-root setting is built (the
  2026-10-15 finding). Threshold: one NOT JUDGED row written by a release-root manager whose live root has a
  readable `.git`.
- R4. The export not reproducing its commit: any exported file whose git blob id differs from the commit's tree
  entry. Threshold: zero tolerance; the export is refused.
- R5. The replay calling a strategy's decisions CHANGED between two identical code trees (a false restart), or
  UNCHANGED when a planted decision rule differs (a missed restart). Threshold: zero of each on the planted pairs.

**Numbers fixed a priori (R1 provenance stated at each):** release id `r<yyyymmdd>-<sha7>`; inventory budget per
loop 180 s (chosen a priori: three times the manager's own 5-minute `ensure` cadence divided by the ten loops'
sequential run; the report states what ran inside it); junction set {`data`, `artifacts/breadth_pit_cache`,
`artifacts/counterfactual`} (the 2026-10-15 amendment's set, derived from the loops' known writers under
`artifacts/`; the inventory may widen it); cadence weekly plus urgent fixes (ruled); the replay window and the
"changed decision" rule are §6's, derived from the paper strategies' own look-backs before any replay is run.

**What is NOT pre-registered:** which readers need the live-root setting (that is what the inventory measures).

## 1. Route — R4, each claim with its file and its quote

| step | claim | file / quote | answered? |
|---|---|---|---|
| 1 | the loops run from the working tree | `scripts/daemon_manager.py` `start`: `subprocess.Popen([PY] + [os.path.join(ROOT, argv[0])] + argv[1:], cwd=ROOT ...)` with `ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))` | yes — the tree, by construction |
| 2 | the gate's own docstring | `adaptive_apex/governance/deploy_gate.py`: *"It cannot make an uncommitted START safe ... FAIL-OPEN: where git cannot answer, the manager behaves as it did before this module"* | the interim's declared limits, not the full fix |
| 3 | provenance and scope of the interim | R-CL244-1 (addendum 762): replace a running loop only onto COMMITTED code; scope: the tree's git status | the interim never promised a frozen code identity |
| 4 | who consumes the value | every record row's `code_hash` (`scripts/run_specifications.py` `code_hash`: `git rev-parse HEAD`, else `"unknown"`); the pid file's `git_commit`; `HC.daemon_code` | a release has no git: both would read `unknown` without the stamp |
| 5 | the store that records what happened | `data/daemon/deploy_decisions.jsonl` (2026-10-17: 107 DEFER_UNCOMMITTED, 9 RESTART, 9 START, 1 START_UNCOMMITTED); `scripts/daemon_manager.py status` 2026-10-17: eleven loops RUNNING, every one on a commit behind HEAD 8eb0050 (bd1f25b0 ×7, 3fd554b5 ×2, 2a072100 ×3 with RESTART DEFERRED on 10 uncommitted watched files) | the fault as ruled: stale by hours, one save from live |
| 6 | the ledger | addendum 717 (the ruling and the six build steps, none started); addendum 762 (the interim); addendum 783 (the reopen) | the build is owed |
| 7 | external research | §5 | — |

Clause (c): the interim's docstring declares what it does not do; that declares the ABSENCE of a release, and
bounds nothing about how stale the loops run. The value — all ten behind HEAD — was measured at step 5.

**The Kraken order conflict addendum 717 asks to settle before the first probe** (step 5, the stores): addendum
359 (2026-09-22) wrote *"the newest Kraken order in any estate store is 2026-07-31 ... A search of the receipts
chain, the runs ledger and the health stores finds nothing Kraken-dated in 2026-09."* That search did not read
`data/tester/`: `data/tester/probe_gbp10_result.json` (mtime 2026-09-03 17:10) records the GBP 10 round trip of
2026-09-03 with venue order ids `ODSGS7-NNLXL-GVC6W7` (buy, 59789.4) and `OFKB3I-P4OQX-7N2X4S` (sell, 59842.6),
`probe_sell_leg.json` carries the sell leg, and the venue's OWN record agrees: the fill capture's held store
(`data/forward/fills_unattributed.jsonl`, captured 2026-10-15) holds four Kraken fills after 2026-09-02 at 59789.5 /
59842.7 / 59963.1 / 59972.4. **Settled: 2026-09-03 is true, and a second pair of fills exists beside it;** 359's
sentence was a search that missed a store, not a contradiction between two records. Carried to the probe build (§7).

## 2. Station 1 — measured on this tree, 2026-10-17, HEAD 8eb0050

**The row holds, and the interim has the shape its research predicted.** `scripts/daemon_manager.py status` at
16:0x UTC: eleven loops RUNNING (the kappa collector joined `LOOPS` the same day), every one on a commit behind
HEAD — seven on bd1f25b0, two on 3fd554b5, three on 2a072100 with `RESTART DEFERRED: 10 watched file(s)
uncommitted`. `data/daemon/deploy_decisions.jsonl` for 2026-10-17 (to 16:00): DEFER_UNCOMMITTED 107, RESTART 9,
START 9, START_UNCOMMITTED 1; for 2026-10-16: 99 / 13 / 13 / 0. The creation loop's `run_start` rows
(`data/loop_state/bg_events.jsonl`): 17 on 10-13 (before the gate), 10, 12, 10, and 3 on 10-17 — the restart
churn is gone, as F22's simulation said it would be (481.8 → 25.4 restarts a week), at the price it also named
(25.4 hours a week behind HEAD on average; today every loop). No pid record and no judged row names the code
that ran beyond the tree's HEAD at launch; `scripts/run_specifications.py` `code_hash` reads HEAD at judge time,
which is not the file the loop loaded when the tree has moved under it.

**The two-sided reading.** The interim is not wrong: it is what R-CL244-1 was built to do. What it cannot do is
give the loops a code root nobody edits — that is the gap, and ruling 1's release is its mechanism.

## 3. The path inventory — addendum 717's condition, RUN rather than reasoned

### 3.1 What a junction does to a path, measured first (2026-10-17, this machine)

A directory junction (`mklink /J`, no privilege) was made from `release\data` to `repo\data` and read from
Python 3.14: `exists()` True through it; `os.path.abspath` KEEPS the release prefix; `Path.resolve()` and
`os.path.realpath` RESOLVE to the repo's path, so `rel.resolve().is_relative_to(release)` is **False** — the
R2 hazard of §0; `os.replace` and append through the junction land in the repo's file; `os.path.samefile`
True; `rmdir` of the junction leaves the target intact. Hence: containment is tested on the UNRESOLVED path
everywhere in this build, the manager's `ROOT` is `realpath` so a loop launched through `releases\current`
runs from the real folder, and the inventory's classifier does the same.

**The export must carry the commit's BYTES, not a checkout's.** This tree checks out with
`core.autocrlf=true` and `git archive` applies the same conversion: the first export of a scratch commit wrote
CRLF where the blob holds LF and the tree check refused two of two text files. `release.export` archives with
`-c core.autocrlf=false -c core.eol=lf`; every exported file's git blob id is then compared with `git ls-tree`
of the commit (`tree_check`), and a folder that disagrees is removed, never stamped.

### 3.2 The as-is inventory: the ten (now eleven) loops run from a release of HEAD, hermetic (2026-10-17)

`tools/release.py inventory --hermetic HEAD --budget 180`: an estate COPY (the health benchmark's own copier:
code, config, the stores without intraday bars, never `.env`) under a temp folder, commit 2b96bbe exported
beside it with junctions into the COPY (`link_to`), each loop run ONE PASS under the PEP 578 audit hook with
the vendor key carried in the child's environment only. Record:
`artifacts/release_inventory/r20261017-2b96bbe-hermetic/inventory.json` (the raw event lines and each loop's
log beside it for this first run; later runs put the raw files under the live health folder).

| loop | ended | inside (read) | writes INTO release | junction | live direct | git | outside |
|---|---|---|---|---|---|---|---|
| tester | exit 0, 51 s | 157 | 0 | 111 | 0 | 0 | 36 |
| creation | budget, 180 s | 243 | 0 | 1,029 | 0 | 0 | 2 |
| fabric | exit 0, 0.6 s | 22 | 0 | 8 | 0 | 0 | 0 |
| cost_sensitivity | budget | 147 | 0 | 10 | 0 | 0 | 6 |
| venue_fees | exit 2 → exit 0 (3.2 below) | 21 | 0 | 8 | 0 | 0 | 0 |
| executor | exit 0 | 24 | 0 | 7 | 0 | 0 | 1 |
| alerts | exit 0, 83 s | 95 | 0 | 5,038 | 0 | **2** | 18 |
| regime | exit 1 (copy's gap, below) | 58 | 0 | 0 | 0 | 0 | 0 |
| cross_asset | budget | 39 | 0 | 9 | 0 | 0 | 0 |
| fill_capture | exit 0, 4 s | 18 | 0 | 5 | 0 | 0 | 0 |
| kappa_collector | budget | 12 | 0 | 85 | 0 | 0 | 0 |

**Condition: HOLDS as to writes — no loop wrote into the frozen copy.** What the run FOUND, each a reader the
live-root setting must carry or a limit of the harness, routed one by one:

1. **alerts: two `git rev-parse` calls from the release root** (`--git-common-dir`, `--show-toplevel`) — the
   CL-167 store home (`live_stores.home`) asked from a release, exactly the 2026-10-15 finding. FIXED in this
   act: `live_stores.home` and `is_live_tree` resolve a release to its live tree through the stamp
   (`_live_tree_of`); the twin — a folder that is neither — still raises.
2. **tester and executor read `<releases>\apex_wiring_charter_v41\charter`** — `adaptive_apex/reporting/
   l_emitter.py` derived the charter as a sibling of `REPO`, which beside a release is the releases folder. Not
   in the 2026-10-15 list. FIXED in this act: the sibling of the LIVE tree the stamp names.
3. **venue_fees exit 2, "nothing asked"**: a harness limit, not the loop's — its one-shot form asks nothing
   without flags that `--continuous` implies. The inventory's one-pass map now adds them; re-run: exit 0,
   8 junction writes, nothing inside.
4. **regime exit 1, "no seed history; nothing to label"**: the copy carries no intraday bars (the copier's rule)
   and the loop seeds from them; a limit of the hermetic copy, named. Under a real release `data/` is the live
   store itself.
5. **outside paths, all read and classified**: the tester's and the counterfactual's own temp scratch
   (`proxy_fidelity_*`, `amos_gate_runs`), the user site-packages, and the alerts loop's reads of the vault's
   register (`~/Documents/AMOS-vault`, an absolute path that is the same from any root). None is a finding.
6. **the budget's blind spot**: creation, cost_sensitivity, cross_asset and the kappa collector were terminated
   at 180 s; their weekly or late branches are not in this table. The release will run under the inventory for
   a day before cutover (§4 pre-mortem 1).

### 3.3 The machine-written config files — a staleness finding, not a write finding

`config/instrument_universe_synced.yaml` is derived by the FABRIC loop — `scripts/loop_fabric.py` runs
`scripts/run_prospecting.py` in a SUBPROCESS (its line 152), which calls `adaptive_apex/prospecting/
creation_universe_sync.py` `write_synced`; a child the audit hook cannot see inside (PEP 578) — and
`config/instrument_universe_discovered.yaml` by `catalogue_discovery.py` on the same path; both
are READ by the creation loop (`scripts/loop_background.py` lines 1907 / 1917), the tester's forward holds,
the counterfactual and the health monitors. From a release the fabric would write them INTO the frozen copy
(the fabric run above exited in 0.6 s with nothing to derive, so the table does not show it), and every reader
in the release would read the release's frozen copy while the live one moves. The 2026-10-15 amendment's "two
machine-written universe config files moved under `data/`" is therefore RIGHT and is the next step of this
build (§9, R-CL244-5), not folded into this act. **The scorecard workbook is NOT moved**: its only writer is
`scripts/regenerate_scorecard.py` (a session's tool, last committed 2026-10-08), not a loop; a release reads
the committed workbook and a regenerate reaches the loops at the next release — which is the model's intent.

## 4. Differential, the gap, classification, pre-mortem

**Differential.** (a) The loops run stale because the deploy gate defers — fix the gate's deferral (narrower; it
is the designed state, R-CL244-1); (b) the loops have no frozen code identity because they run from a tree that
nine sessions edit — the release model (ruled); (c) the loops have no record of the code that ran — a stamp alone.
(a) leaves a save one restart from live; (c) records the problem without removing it. (b) is ruled and contains (c).

**The gap (R3).** Missing: a code root the loops run from that no session edits, a stamp naming it, a reader of
"where is the live tree" for the CL-167 guard, the `.env` and the ledger, a release act with ruling 1's gate, and
the window rule. Today: the loops run `ROOT = <this file's tree>`; every record row's code hash is the tree's HEAD
at the moment the judge ran, which is not the code the loop loaded.

**Classification.** Engineering, except: the cutover (the scheduled task leaving the working tree) is an operator
act taken only after Hussain has the before/after through amos-assistant (addendum 783); the first live probe
(ruling 4) is a venue order — HALT class — built with its send behind an explicit standing authorisation this
session never writes; the amendment's five specifics are PROVISIONALS presented through amos-assistant (addendum
718).

**Pre-mortem** ("assume this failed within a month: why?"): (1) a path the inventory never saw because its branch
runs weekly — the budget's blind spot, so the first release runs under the inventory for a full day before cutover;
(2) `Path.resolve()` through the junction escapes the release root and some `relative_to` raises — R2, measured in
§3 by running the real loops; (3) two managers: a session runs `ensure` from the tree after cutover and restarts the
loops onto the tree — the tree's manager must STAND DOWN once a current release exists; (4) the release's frozen
copy of `MILESTONE_LEDGER.md` is read where the live one is meant — the alerts loop's RULINGS line; (5) a release
adopted without its gate — the adopt act refuses a stamp whose gate reads UNRUN unless named `--interim`.

## 5. Research — graded

Humble & Farley 2010, Beyer et al. (Google SRE) ch. 8, Dumitraș & Narasimhan 2009, Crameri et al. 2007, Gray
1985 and Armstrong 2003 are graded in `research/R-F22-third-fold.md` §6 and CARRIED here, not re-graded.

| Grade | Source | What it says (quoted or paraphrased from the source) | Shapes |
|---|---|---|---|
| B | Humble & Farley, *Continuous Delivery*, 2010 (consultants) — carried | *"Only build your binaries once"*; a release is an immutable artefact promoted through environments, re-creatable from version control | the export is built once from one commit and never edited; `verify` holds it to that |
| B | Beyer et al., *Site Reliability Engineering* ch. 8, 2016 (Google) — carried | hermetic builds; branching at a revision *"avoids inadvertently picking up unrelated changes"*; *"the build and release process should be hermetic"* | the frozen export; the tree's peers' WIP cannot enter it |
| A | ARCH-06 §39 (this estate's own architecture, ratified) | *"The active implementation must be reproducible from a clean release manifest"* | the stamp plus the manifest IS that manifest; `tree_check` is its proof |
| A | Dumitraș & Narasimhan, Middleware 2009 — carried | upgrade failures come from *"errors in the upgrade procedure"*; Imago upgrades end to end, atomically, with the old system kept until the new is ready | adopt is a state change plus one junction re-point; rollback is the same act in reverse; the old release folder stays |
| A | Crameri et al., SOSP 2007 — carried | 8.6% mean upgrade failure rate across 50 administrators; staged, tested deployment | ruling 1's gate: the suite inside the release, compared with the last release's |
| A | Rossi et al., "Continuous Deployment of Mobile Software at Facebook", FSE 2016 *(against)* | many small pushes a day; smaller batches localise failures and shorten the fix path | **the argument against a weekly batch**: a week of commits is one batch. Taken as the reason ruling 2 carries "plus urgent fixes": an urgent fix is a release of one commit, built and gated the same way |
| B | Forsgren, Humble & Kim, *Accelerate*, 2018 (sells consulting; survey evidence) *(against)* | deployment frequency and lead time correlate with organisational performance | the price of freezing is lead time: measured below as hours-behind-HEAD under the interim (every loop today) against days-behind under weekly releases; the release model trades lead time for a known code identity, which this estate's §39 requires and the interim cannot give |
| A | Gray, Tandem TR 85.7, 1985 — carried | *"Maintenance caused one third of the remaining outages"*; most software faults are Heisenbugs | a release restart is a planned maintenance act once a week, not 288 chances a day |
| A | Armstrong, KTH thesis 2003 — carried, *against freezing in part* | Erlang keeps two versions of a module and hot-loads by an explicit act, reverting to the previous stable state | the shape of adopt / rollback with the previous release kept |
| A | Microsoft Docs, *Hard links and junctions* (reparse points) | a junction *"is a link to a directory"*, resolved by the file system, available to any user; a symbolic link needs a privilege or developer mode | the data link is a junction, not a symlink; measured in §3.1 |
| A | CPython docs, `os.path.realpath` / `pathlib.Path.resolve` | realpath *"eliminat[es] any symbolic links encountered in the path"*; since 3.8 on Windows it resolves junctions | why containment is tested on the unresolved path (R2) |
| A | git-archive(1) documentation | archive honours `export-ignore` / `export-subst` attributes and the worktree conversion of `core.autocrlf` | the `-c core.autocrlf=false` export, found by running |
| A | Dower, PEP 578, 2018 — carried | *"hooks added from Python are only for the current interpreter"* | the inventory sees a child only as a SUBPROCESS event; stated as a limit |

**Against, weighed and recorded:** continuous deployment (Rossi; Accelerate) argues for pushing every commit.
Its premise — a test gate that rejects a bad commit before it ships and a fast rollback — is what ruling 1
builds; its conclusion is not taken because this estate has no such gate today (17–21 suite failures standing,
addendum 717), nine sessions commit intermediates to one branch, and §39 asks for a manifest. The honest
reading: once the release gate is routinely green, the cadence can shorten; the mechanism does not care.

**Agreement:** *(dated addition 2026-10-19, session prod-c5, routed by prod-f7 under F74 / CL-322: the three legs
were present and the line naming where they meet was not.)* The literature leg (Humble & Farley, SRE ch. 8, §39,
Dumitraș, Crameri, Gray, Armstrong) and the measurement leg (§3's hermetic inventory: eleven loops, one pass each
under the audit hook, no write into the frozen copy once two readers were re-pointed; §8's gate, eight plants RED
twice at one sha) AGREE on the mechanism — one immutable export of one commit, a state change plus one junction
re-point to adopt, the previous release kept. They DISAGREE with the two sources argued against (Rossi; Accelerate)
on CADENCE, not on mechanism: those favour pushing every commit, and their premise, a gate that rejects a bad
commit before it ships, is what ruling 1 builds and the estate did not have (17–21 standing suite failures on the
day). The disagreement is resolved by the measurement, not by preference: the frozen weekly release is taken
because the estate measured hours-behind-HEAD under the interim against a code identity nobody could name, and
the cadence is left free to shorten once the gate is routinely green. Where code and ruling disagreed — the
CL-167 guard failing open outside git, the charter path read as a sibling of the code — the measurement found
both (§3.2) and the code was changed to the ruling.

## 6. The replay and the evaluation window — ruling 3 (built 2026-10-17, addendum 789)

**What a decision is.** The paper engine steps `t0_parity._rule_signals(family, params, series)` — date → position
signal, the same registered family rules the spec was judged with — and the fills, costs and equity follow the
signal. A replay of decisions is therefore a replay of signals: `scripts/replay_decisions.py` loads every paper
strategy in `data/tester/registry.jsonl` (15 legs today), takes each leg's series through the paper runner's own
access door (`series_spec` + `get_daily` for daily legs, `resolve_access` otherwise), and writes the last
`REPLAY_BARS` signals per leg with the code identity that produced them. On this tree: 15 of 15 legs replayed in
under a second, 30 bars each (2026-09-04 → 2026-10-16), all cached.

**REPLAY_BARS = 30, derived, not chosen:** `evidence_sizing.MIN_FORWARD_OBS` is the ruled floor of forward
observations a window is judged on, so a decision change inside the last thirty bars is one the next judgement
would feel; an older one sits in a judged past. Pinned by `tests/test_window_restart.py`.

**The reading** (`window_restart.diff_replays`): per leg, CHANGED when any signal differs on a bar both sides
replayed, UNCHANGED when none does, UNMEASURED when either side could not replay the leg (a blocked series, a
missing script) — and an UNMEASURED leg is NEVER restarted on a guess, nor counted as unchanged; it is listed.
`strategies_to_restart` lifts a leg's CHANGED to its strategy. `tools/release.py build` runs the replay INSIDE the
current release and INSIDE the candidate on the same day's cached bars and stores the reading on the candidate's
stamp (`gate.replay`); a first release, or a current release older than the replay script, reads NONE and every
window carries on. `tools/release.py adopt` then appends one row per CHANGED strategy to
`data/tester/window_restarts.jsonl` (class E) — the strategy, the date, the release, the replay's figures — and
refuses a restart whose replay shows no differing bar (`WindowRestartMisuse`): a window is never restarted on a
word.

**The window.** Every forward-path reader — the forward judge (`forward_judge.run_cycle`), the T2 gate
(`scripts/t2_live_run.py`), the proxy-fidelity reader and the paper runner's running score — now loads the T1
state rows through `window_restart.windowed`: a restarted strategy's path starts at its newest restart date (by
the row's own `last_date`, legs following their strategy by the `S|leg` prefix convention, a longer id never
mistaken for a prefix), every other path is untouched, and no row is ever deleted — the old path stays in the
state file as history. Rows written under a release carry its id (addendum 788), which is what ruling 3's
"recorded on its rows" means for a window that carries on.

**Break test** (gate invariant W, 120 seeded worlds): the reading restarts exactly the changed strategies, the
unchanged carry on, the unmeasured are never restarted, and `apply` starts a restarted window at its date while
every other path keeps every row; plants `restart-all` and `restart-none` RED.

**Limits.** The replay compares signals, not fills: a cost or fill-model change is a registry act with its own
record (addendum 677) and does not restart a window by this route. Both sides replay TODAY's cached bars — a
vendor restatement between two builds is F29's reader's business, not this one's. A leg whose series the vendor
cannot serve today reads UNMEASURED on both sides and is named in the stamp.

## 7. The weekly probe — ruling 4 (built 2026-10-17, addendum 789; the live send waits on an ARM)

`scripts/weekly_probe.py` is a standing loop (`probe_weekly`, every 604,800 s — the ruled cadence). Every cycle
runs the ratified probe sequence's PREFLIGHT and a VALIDATE-ONLY order (`scripts/crypto_probe_run.py` without
`--live`: kill switch enabled, authority sign-off covers spot crypto, balance, a validate-only AddOrder) and
records one row in `data/tester/probe_runs.jsonl` with the release id the code ran under. A LIVE GBP 10 round
trip is sent ONLY when `data/governance/probe_authorisation.json` (class K, a control) reads `armed: true` with a
person, a date and `max_gbp` exactly 10 — more is refused as above ruling 4's size, less as below the probe's —
and, where the arm names a `release_prefix`, only from a release that matches (never from the working tree). The
script never writes the arm file; no session writes it except on Hussain's word through amos-assistant: **a venue
order is a HALT class, and arming the probe is his act** (§9, R-CL244-9 as a RULING, not a provisional). Unarmed
the row reads UNARMED; armed wrongly, REFUSED and nothing sent; a failed validate-only run never reaches the live
send. `tests/test_weekly_probe.py` proves each, with a fake runner that records every argv.

The record conflict 717 asked to settle first is settled in §1 (2026-09-03 is true; the venue's own fills agree;
a second pair of fills exists beside it, unattributed — the probe build's first live cycle will read them).

## 8. Simulation and the break test — `scripts/mc_cl244_release_model.py`

**GREEN on the fixed seeds 7 and 11 and the fresh seed 20261017; twice identical (sha1 2e3a9e00df3b); six of six
plants RED, each on its own invariant** — record `artifacts/mc_cl244_release_model_2026-10-17/result.json`.

| invariant | worlds | what it holds | plant | red on |
|---|---|---|---|---|
| E export | 12 seeded repositories (random trees, LF and CRLF text, binary, a dirty working copy, excluded trees) | every exported file's bytes equal `git cat-file` of the commit's blob; nothing of the dirty copy inside; `.env` and `legend/` absent; every junction reaches the live folder | `copy-working-tree`, `archive-crlf` | E, T |
| T tamper | 12 | a file edited, added or removed after export is refused by `verify` and by `adopt`; the restored bytes verify | `no-manifest` | T |
| N inventory | 9 planted loops, 2–6 random acts each, under the REAL hook | the writes into the frozen copy are listed exactly, junction writes read JUNCTION, the git call and the `.env` read are seen, the condition is false iff a write was planted | `resolve-containment` | N |
| M manager | 180 drawn worlds + the real module | `release_action`: other code → replace, same release with changed bytes → refuse, else keep; `_stand_down` refuses start / restart / ensure from a root that is not the current release, never from the current one or a tree with no release | `fingerprint-restart`, `no-stand-down` | M |

**Two defects of the build, found by RUNNING the gate** (neither by reading): the archive pipe's unread tar padding
hung `wait()` for thirty minutes on one seed and read a broken pipe on another — drained; a scratch repository
without a `scripts/` folder raised in the builder.

**The first REAL release, built from 3ced892** (`tools/release.py build --commit 3ced892`, 2026-10-17): 2,319 files,
the folder is the commit, junctions `data` and `artifacts`, VERIFIED; its own manager's `status` reads every running
loop as `OTHER CODE (working tree)` and the tree's as not-yet-standing-down (no release adopted). **Ruling 1's gate
inside it: the suite ran in 452 s — 9,416 passed, 38 failed, 14 skipped — and reads PASS against the first
release's own baseline.** Of the 38, 9 are the tree's standing set; **29 fail ONLY in a release, all readers of git
history or of tree-only files**: `test_done_index` (8), `test_scenario_changes` (5), `test_change_ordering` (4),
`test_cl255_census_reach` (3), `test_f36_stage_report_notes` (2), and one each in the citation, artifact-record,
CLAUDE.md, register-order, executor-access and live-store tests. They are the suite asking git from a root that has
none — a property of the TEST environment, not of the loops, and the reason the gate compares a release with the
previous RELEASE's failing set (R-CL244-7), never with the tree's. Named here so the first adoption does not read
them as new; a later act may teach those readers `live_root`, which is a test-side change outside this build.

## 9. Rulings — self-resolved, PROVISIONAL, routed to amos-assistant

Addendum 783: *"the amendment as the builder's DESIGN to research, break-test and present through
amos-assistant as provisionals before cutover."* Each stands as built under addendum 718 (IN FORCE, AWAITING
PRESENTATION) once its break test is on record (§8); none is RATIFIED by this note. Each is one word to undo.

- **R-CL244-2 — the data link is a directory JUNCTION for `data/` and for `artifacts/` WHOLE** (the 2026-10-15
  amendment named only the two caches under `artifacts/`). Basis: §3.1 (a junction needs no privilege and keeps
  the release prefix on the unresolved path); `artifacts/` is append-only by standing rule, so a committed record
  read live is the bytes the commit holds, and a record a release loop or an in-release gate writes lands in the
  ONE record folder rather than in a frozen copy the next release discards — a gate run inside the export would
  otherwise change the export's manifest and fail `verify`. Harm if wrong: a release reads an artifact a session
  rewrote in place (the in-place backlog `tests/test_artifact_records.py` already names those). Undo: the two-cache
  set in `release.JUNCTIONS`.
- **R-CL244-3 — a release lives at `<parent of the live tree>\releases\<release id>` with a `current` junction
  beside it**, id `r<yyyymmdd>-<sha7>`; the manager launches from the REAL folder (`realpath`), so re-pointing
  `current` never changes a running process. Basis: outside the working tree so no git act reaches it; beside it
  so a reader finds it with no setting; the state file in the live tree's `data/governance/` is the record and
  the junction is a convenience. Undo: `live_root.RELEASES_DIRNAME`.
- **R-CL244-4 — the "live root" is the release's stamp, read by one module** (`adaptive_apex/governance/
  live_root.py`), and the readers that must reach the live tree ask it: the CL-167 store home and live-tree test,
  `.env` (`secret_env`, `market_data`, the alerts loop's root), the ledger (the alerts loop reads its root's
  ledger, so its root is the live tree), the charter sibling (`l_emitter`), and the code identity every record
  row carries (`run_specifications.code_hash`, the pid record). No environment variable and no second setting:
  a file beside the code it describes. Undo: delete the stamp's `live_root` and the readers fall back to their
  own root, which is the pre-release behaviour.
- **R-CL244-5 — the two machine-written universe files leave `config/` for `data/prospecting/`** (§3.3). BUILT
  2026-10-17, phase 1 (addendum 787): `adaptive_apex/prospecting/universe_files.py` is the one owner of the path
  and of the three-way merge (hand file first, the synced file under it, discovery under both — the rule every
  reader had copied by hand); twenty readers and the two writers go through it (the creation loop's `main`, the
  tester's holds, the monitors' Q1.C2, the counterfactual, the dossiers, six gates and replays, `run_prospecting`'s
  two writes); `migrate` seeded the new files from the legacy copies byte for byte and the CL-167 ignore block was
  regenerated (class S, `live_stores.AFTER_CENSUS`). **The legacy `config/` copies are kept on disk and in git for
  now, deliberately:** the running loops loaded the OLD code, which reads `config/`; deleting the copies before they
  restart onto the committed code would silently shrink the creation loop's universe to the hand file. Phase 2 —
  the two copies leave git and disk — is taken once `scripts/daemon_manager.py status` shows every loop on a commit
  at or after the one that carried this change. The scorecard workbook is NOT moved (§3.3). Undo: `MACHINE_DIR`.
- **R-CL244-6 — the manager's release-mode rule and the stand-down** (`daemon_manager.release_action`,
  `_stand_down`): a running loop is replaced only when it runs OTHER code than the current release; the same
  release with changed bytes is refused and recorded; a root that is not the current release refuses start /
  restart / ensure and never clears a ghost; `status` and `stop` work from any root. Basis: pre-mortem 3 and 5 of
  §4; the alternative (the tree's fingerprint rule applied to a release) is the gate's plant `fingerprint-restart`.
- **R-CL244-7 — ruling 1's gate as built**: the suite run INSIDE the release, its failing nodes compared with the
  previous release's stamp; a NEW failure reads FAIL; the first release's baseline is itself; `--no-suite` reads
  UNRUN and such a release adopts only with `--interim`, said out loud. The "each changed module's simulation
  gate" clause of ruling 1 is NOT built in this act (§10) and is owed.

- **R-CL244-8 — the replay's reading** (§6): thirty bars (`MIN_FORWARD_OBS`, derived); CHANGED on any differing
  signal in a bar both sides replayed; UNMEASURED never restarts and never reads as unchanged; the restart date is
  the adoption day. Break-tested (gate W). Undo: `window_restart.REPLAY_BARS`, `diff_replays`.

**RULINGS for Hussain (not provisionals — HALT classes):**
- **R-CL244-9 — ARM the weekly probe.** The loop runs validate-only until `data/governance/probe_authorisation.json`
  carries `{"armed": true, "by": "Hussain", "on": "<date>", "max_gbp": 10, "release_prefix": "r"}`, written by a
  session on his word. Ruling 4 authorised the weekly GBP 10 round trip; what it left to "the probe build and its
  own review" is the sending — this is that review's ask. Recommendation: arm it only once the loops run from an
  adopted release (`release_prefix: "r"` enforces that), so the first live probe exercises the release model's
  path and nothing else.
- **R-CL244-10 — GO for the cutover** (addendum 783: after the before/after): `tools/release.py adopt <id> --by
  <session>` then the scheduled task "AMOS Loop Manager" re-pointed at `C:\dev\AdaptiveApex\releases\current\
  scripts\daemon_manager.py ensure`; the release's first `ensure` replaces the ten loops; the tree's manager
  stands down. The before is §2; the after is the release's `status` and its first deploy decisions.

Everything above is engineering under a ruling already given; nothing here places an order, moves money, changes
a scenario or a threshold, or touches the scheduled task.

## 10. Limits, stated

- **The cutover has not happened.** Every loop still runs from the working tree under the interim. The first
  release is built and verified, the inventory measured, the manager and the readers are ready; the scheduled
  task "AMOS Loop Manager" still runs the tree's `scripts\daemon_manager.py ensure` and is changed only after
  Hussain has the before/after through amos-assistant (addendum 783).
- **The inventory is time-bounded** (180 s a loop, a priori): four loops were terminated at the budget and their
  late branches are unmeasured; a child process's own file access is not seen (PEP 578); the hermetic copy holds
  no intraday bars, so the regime loop's one pass did not run. The first release runs a day under the inventory
  before cutover.
- **Ruling 1's "each changed module's simulation gate passing" is not built**: the gate records the suite only.
  Owed in the release script's next act, with the gate selection by import closure and a time budget stated.
- **Rulings 3 and 4 are not built in this act**: the replay and window rule (§6) and the weekly probe (§7) are
  the next commits of this build, each with its own plant.
- **The release id on record rows — BUILT 2026-10-17 (addendum 788).** `live_root.release_id_here()` reads the
  running code's own root once per process (None in the tree, the stamp's id in a release) and `stamp_row` sets
  `release` on a row unless the writer named one. Stamped: the pid record and the judged rows' `code_hash`
  (addendum 786); the tester's progress rows, every paper-engine row (`t1_paper._append`: the T1 state snapshots
  — ruling 3's *"its rows"*) and every telemetry row (trades, periods, exposure — `telemetry_store._append`); the
  fabric's cycle row; the counterfactual's summary; the venue-fee ledger; the executor's event rows; the alerts
  outbox; the regime loop's call rows; the cross-asset loop's four record shapes (sweep, bar, stall, refusal); the
  fill capture's run records; the kappa collector's run rows and summaries; the creation loop's `run_start` `code`
  field carries `<release id>:<digest>` in a release and the digest alone in the tree. `tests/test_release_rows.py`
  walks the manager's `LOOPS` table: a loop added without a stamped writer fails there by name. **What is NOT
  stamped:** rows written by one-off scripts a session runs from the tree (they are the tree's; their `code_hash`
  says so), and the judged rows' many sub-writers that take their identity from `code_hash` already.
- A release's frozen `config/` is read by the loops; a config edit reaches them at the next release — by design,
  and the two machine-written files are the exception R-CL244-5 removes.
