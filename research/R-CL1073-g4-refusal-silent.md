# R-CL1073: the backup's G4 refusal was graded RED for 14 nights and told to nobody; a registered id read as a secret (F104 / CL-1073), four steps for R-CL1073-1 and R-CL1073-2

Session A6, worktree wt-A6, 2026-12-04. Handed by amos-assistant (batch B-2026-12-04e, Hussain "give it to a free
builder now"). Claim F104-NO-BACKUP at b687a5dc. `scripts/fix_loop.py take 1073` refused (*"1073 is not a live row in
the queue (state absent); only the checker opens rows"*), as it did for CL-727, so the diagnosis, gap and contract
are recorded here. CL-974 and CL-1038, the cluster's other rows, are FIXED in the register (addenda 1473, 1578).

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4**

Two asks, one note, each with its own options and recommendation:
- **R-CL1073-1**: at what tier, and keyed on what, a failed or refused backup is TOLD.
- **R-CL1073-2**: whether G4 may skip a hit whose value is a registered estate identifier. This re-opens CL-727's
  ruled option 1 (Hussain "1", ledger note e0247061, addendum 1225), which rejected widening the rules.

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, file and quote.** The vault row CL-1073 (`05-build/open-items.md`): *"the refusal alarmed nowhere"* and
*"nothing reads the refusal"*.

- **Step 2, the owner's docstring.** `adaptive_apex/health/watcher.py` lines 476-493: *"Installed: no run reads
  NEVER_RUN and a 26-hour gap STALE, AMBER; a secret refused or a remote that does not hold what was pushed reads
  RED. The verdict is the module's own `reading`, never re-derived here."*
- **Step 5, the store, answered, and it CONTRADICTS the claim (clause a).** `data/health/harness_ledger.jsonl`
  carries a `WATCH.backup` RED receipt on every day 2026-11-21 to 2026-12-04 (*"backup REFUSED: 2026-12-03: a secret
  pattern in the outgoing range; nothing was pushed"*), and on 2026-11-12 to 2026-11-17 before that. The refusal WAS
  graded.
- **Step 4, who consumes the grade.** `adaptive_apex/alerts/rules.py` `evaluate()` lists 28 rule sources and none
  reads `backup` or the watcher's `WATCH.*` receipts. `data/alerts/outbox.jsonl`: 2,241 rows, 0 mention "backup".
- **Answered at step 4.** The defect survives in a narrower form: **graded, never told**. Not "nothing alarmed".

**The second claim, file and quote.** `adaptive_apex/governance/backup.py` `SECRET_RULES["assignment"]`, the hit
*"G4 secret pattern added in the outgoing range: ['assignment'] in ['tests/test_cl986_record_claim_not_alone.py'] at
commits ['be4a4175e9']"* (`data/governance/backup/runs.jsonl`, every run 2026-11-21 to 2026-12-04). The line
assigns the name `ALONE_KEY` the string F21-GOVERNANCE-TOOLING (respelled here so this note is not a G4 hit
itself): the name ends `_KEY`, the value is 22 characters of the allowed class, and no
`PLACEHOLDER` word is in it. **Answered at step 2**: the rule does exactly what its docstring says; the value is a
public cluster key, so this is a false positive of a correct rule, CL-727's class.

### 1.1 Measured on our stores (live tree, read-only, 2026-12-04 ~17:20Z)

- **Refusal history** (`runs.jsonl`, 38 runs): repo push refused 2026-10-29 to 2026-11-16 (18 runs, CL-727's two
  false positives) and 2026-11-21 to 2026-12-04 (14 runs, be4a4175e9). Vault pushed every night. 32 of 38 nights
  with no off-site copy of the code.
- **Tonight.** origin `refs/heads/m14/kc4-spa-and-library-backtesting` is 63eb0bf7 after amos-assistant's manual
  push at 16:24Z; be4a4175e9 is an ancestor of it. `backup.scan_range` over `63eb0bf7..HEAD`: 0 unacknowledged
  hits. The 05:31Z push is not at risk from this hit.
- **Every G4 hit in the branch's history.** `git log -p -U0 -G<the assignment name pattern> HEAD` (5,654 commits),
  parsed by `backup.scan_patch_hits`, shapes printed, never values. 6 hits:

| Commit | Path:line | Name | Len | Entropy (bits/char) | Classes | Cluster-key grammar | Registered key | Acknowledged |
|---|---|---|---|---|---|---|---|---|
| be4a4175e9 | tests/test_cl986_record_claim_not_alone.py:26 | ALONE_KEY | 22 | 3.75 | U d - | yes | yes | no |
| 84fdda0e9e | adaptive_apex/governance/role_adapters.py:34 | STAMP_KEY | 26 | 3.50 | U - | no | no | yes |
| 76dbb59a39 | tests/test_backup.py:127 | API_KEY | 27 | 4.75 | U l d | no | no | yes |
| 8e81ea73d0 | .env:4 | KRAKEN_KEY | 56 | 5.04 | U l d + / | no | no | no |
| 8e81ea73d0 | .env:5 | KRAKEN_SECRET | 88 | 5.48 | U l d + / = | no | no | no |
| 8e81ea73d0 | .env | (env_file) | | | | | | no |

  The three 8e81ea73 hits are the real credentials of addendum 863 (exposure accepted, "leave it"), already on the
  remote. Registered keys: 246 in `tools/fold_clusters.py` CLUSTERS, read by `cluster_numbers.cluster_keys`.
- **Alert load.** `data/alerts/outbox.jsonl` since 2026-11-20 (15 days): 741 P1 sends over 242 distinct keys (about
  16 keys a day; `clear_submit` 450, `clear_refused` 100, `addendum` 98), 47 P2. The most-sent single key: 8 sends.

### 1.2 R-CL1073-1, the options, each broken alone

| Option | What it does | Break, measured |
|---|---|---|
| T0 | Leave it: the watcher's RED receipt only | 14 nights + 6 nights RED in the harness ledger, 0 sends. Broken by the record itself. |
| T1 | P0 page on any backup RED | P0 is ruled (addendum 536) for the money path, a stuck entry, a daemon down, a zero-tolerance RED. A copy refused is none of these; a P0 for it re-tiers a ruled list. |
| T2 | P2 digest line only | The digest is one message a day from the nightly report's own words; the backup is not in the nightly report, so this needs a second source in the digest. A digest line repeats daily and is the lowest-attention channel: 47 sends in 15 days, read as a summary. |
| T3 | P1, keyed on the run stamp | 32 refused nights would be 32 distinct keys, 32 pages for 3 causes: noise of exactly the kind the outbox already carries (450 `clear_submit`). |
| T4 | P1, keyed on the state and the refusal's identity (the commits and paths it names) | 3 episodes in the record (10-29 test_backup.py; 11-11 role_adapters.py joins; 11-21 be4a4175e9) = 3 keys, 3 pages. Break: one page among ~16 P1 keys a day can be read past, and nothing re-tells a persisting episode. |

### 1.3 R-CL1073-2, the options, each broken alone

| Option | What it does | Break, measured on the 6 history hits |
|---|---|---|
| G-A | As ruled (CL-727): each reviewed false positive gets its own ACKNOWLEDGED entry with a dated ruling | Refuses all 3 real hits (good). be4a4175e9 needed an entry and never got one: 14 nights. Each false positive costs one ruling; CL-727's took 18 nights to reach. |
| G-B | G-A, plus skip an assignment hit whose value fullmatches `cluster_numbers.CLUSTER_KEY` AND is a key in the cluster table | Skips 1 of 6: be4a4175e9 only. The 3 real hits are not cluster-shaped (they carry lowercase, `+`, `/`, `=`). STAMP_KEY is not a registered key, so it still needs its entry. Break: a value that IS a registered key but is a secret would pass. A cluster key is written in `tools/fold_clusters.py` in the clear by construction, so such a value is already published in tracked code. Break 2: whose table? Reading HEAD's table admits a key registered after the commit; the key is public either way. |
| G-C | An entropy floor (skip below H bits/char) | ALONE_KEY 3.75 sits ABOVE STAMP_KEY 3.50 and is near the test plant's 4.75; any floor that passes ALONE_KEY passes a low-entropy passphrase of upper-case words joined by `-` (same character classes as STAMP_KEY). This is CL-727's rejected option 3. |
| G-D | A shape rule: skip all-uppercase-with-hyphens values | The same break as G-C: an upper-case passphrase has this shape. Option 3 again. |

## 2. Step 2 — the sources at each break, graded

Every quote below was checked verbatim against the raw full text fetched into this session's scratchpad (2026-12-04
~17:40Z): the arXiv HTML, the SRE book page, the detect-secrets README, and the NDSS PDF read with pypdf. A research
leg found the sources; its quotes came through a summariser and were re-checked, not carried.

| # | Source | Read | Grade | Quote (verbatim) | Bears on |
|---|---|---|---|---|---|
| S1 | Basak, Cox, Reaves, Williams, "A Comparative Study of Software Secrets Reporting by Secret Detection Tools", ESEM 2023, arXiv:2307.00714 (https://arxiv.org/html/2307.00714v1) | full text | A (peer-reviewed; no replication found) | *"false positives are due to employing generic regular expressions and ineffective entropy calculation. In contrast, false negatives are due to faulty regular expressions, skipping specific file types, and insufficient rulesets."* and *"Though the core Shannon entropy algorithm is correct, differentiating secrets from false positives is not always effective."* | G4's rule is a generic regex: false positives are its expected cost (G-A, G-B). Entropy does not cure them (against G-C). |
| S2 | Meli, McNiece, Reaves, "How Bad Can It Git? Characterizing Secret Leakage in Public GitHub Repositories", NDSS 2019 (https://ndss-symposium.org/wp-content/uploads/2019/02/ndss2019_04B-3_Meli_paper.pdf) | full text (pypdf) | A | *"Naively using tools from prior work, such as scanning for high entropy strings or writing regular expressions matching known secret formats, may result in high numbers of false positives as strings detected by these methods are not guaranteed to be secret."* Its Words Filter: *"a random string should not contain linguistic sequences of characters"*. | Supports filtering, but its filters assume a RANDOM secret (API keys). A words or shape filter rejects a passphrase of English words: the recall break of G-C and G-D. |
| S3 | Yelp, detect-secrets README (https://github.com/Yelp/detect-secrets) | full text | B (Yelp sells no scanner; the maintainer describing its own open-source tool) | Keyword Detector: *"This ignores the secret value, and searches for variable names that are often associated with assigning secrets"*; caveat: *"This is not meant to be a sure-fire solution to prevent secrets from entering the codebase."*; the per-line allowlist `# pragma: allowlist secret`. | **Argues the other way on entropy:** a keyword rule deliberately does NOT read the value, because low-entropy passwords are secrets too; G-C and G-D re-introduce exactly that blind spot. The baseline/allowlist is the industry form of G-A. |
| S4 | Google, *Site Reliability Engineering*, "Monitoring Distributed Systems" (https://sre.google/sre-book/monitoring-distributed-systems/) | full text | B (Google sells cloud services) | *"Every page should be actionable."* *"If a page merely merits a robotic response, it shouldn't be a page."* | A refused push needs a human act (an acknowledgement under its ruling, or a fix): actionable, so it is told (against T0). |
| S5 | the same chapter | full text | B (as S4) | **Argues the other way:** *"When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts, sometimes even ignoring a \"real\" page"* | Against T3 (one page a night) and against P0 for a non-money condition (T1). |

**Not used.** Saha et al., COMSNETS 2020 (only title and a second-hand figure reached); Amvrosiadis and Bhadkamkar,
USENIX ATC 2016 (abstract only); ISA-18.2 and EEMUA 191 (not obtainable). No source measures an exact-match
exemption against a project's own registry (G-B): **E**, worth testing on our own history, which step 4 does.

**At each break.**
- T0: S4 says an actionable condition is paged; the record shows 20 RED grades and 0 sends.
- T1, T3: S5, fatigue; the outbox already carries about 16 P1 keys a day.
- T4's break (one page read past): S5 again; the reply is the key, not the tier: one page per episode, a NEW page
  when the refusal names a new commit or path.
- G-C, G-D: S1 and S2 (entropy and shape do not separate secrets from non-secrets) and S3 (a keyword rule must not
  read the value, or low-entropy passwords escape).
- G-B: no source; S3's allowlist is the nearest form, and it is per-finding, like G-A. G-B's argument is ours: an
  exact match on an id the estate itself publishes in tracked code cannot hide a secret that is not already public.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1073-1: RECOMMEND T4, a P1 keyed on the episode (PROVISIONAL, self-resolved)

A new rule `backup_copy` in `adaptive_apex/alerts/rules.py`, joined into `evaluate()`. It reads
`governance/backup.py`'s own `reading()` over its own record, and decides nothing new.
- **Read only when installed.** It reads only when the record's folder exists, the same gate as the watcher.
- **When it tells.** A P1 when the copy off the disk did not happen or does not hold: the states REFUSED (RED or
  AMBER), REMOTE_MISMATCH, REMOTE_DRILL_FAILED, FAILED, STALE, DRILL_FAILED and STORE_DRILL_FAILED.
- **When it does not.** The three OVERDUE states and NEVER_RUN are not told: a drill not yet due-run is not a copy
  failing. They stay P3, graded by the watcher as today.
- **The key.** `backup:<state>:<12 hex of sha256 over the refusal or problem text, its stamp removed>`. One episode
  is one key. A refusal naming a new commit or path is a new key, so it is a new page.
- **The page.** It names the refusal text (kinds, paths and commits; never a value) and the first night of the
  episode. It also names the cure route: `backup.ACKNOWLEDGED` under its own ruling (CL-727), or the commit fixed.
- **Why, from steps 1 and 2.** T0 is broken by the record (20 RED grades, 0 sends) and by S4. T1 re-tiers a ruled P0
  list. T2 needs a second source and is the channel least read. T3 is S5's fatigue: 32 pages for 3 causes. T4's
  remaining break, one page read past among about 16 P1 keys a day, is stated as a limit, not cured here.
- **Provenance (R1).** The tier is chosen a priori, by analogy with rules.py's ruled P1 entries that report a
  refusal or failure with a human act owed (the receipt chain refusing its next append, the disk filling). The
  state list is derived from `backup.reading`'s own docstring states.

### 3.2 R-CL1073-2: RECOMMEND G-B, a narrowing of CL-727's option 3 that keeps its recall (PROVISIONAL, re-opens the ruled option 1 only as an addition)

G4 keeps every rule and the ACKNOWLEDGED list unchanged. It adds one skip, for an `assignment` hit whose value's
sha256 equals the sha256 of a REGISTERED cluster key.
- **The registered keys.** Read from `tools/fold_clusters.py` AS IT STANDS IN THE HEAD BEING PUSHED (`git show
  <local head>:tools/fold_clusters.py`, by `cluster_numbers.cluster_keys`), filtered to `CLUSTER_KEY`'s grammar.
- **Fails closed.** A table that cannot be read gives an empty set: no skip.
- **What is skipped is still recorded.** A skipped hit is recorded next to the acknowledged ones, as {commit, path,
  line, kind, by: "registered_id"}. A skip is visible on the run row; it is not silent.
- **No value needed.** The comparison is by hash, so the value is never held beyond what G4 already holds.
- **Why, from steps 1 and 2.** G-C and G-D are CL-727's rejected option 3, broken by S1, S2 and S3 (a keyword rule
  must not trust a value's shape; a passphrase is low-entropy and upper-case). G-A alone is what failed: the
  per-finding ruling was never asked for be4a4175e9, and nothing told anyone to ask (which R-CL1073-1 closes).
- **The recall argument.** G-B skips only a value the estate itself publishes as a public identifier in tracked
  code, in the same push. A secret equal to a registered key is already in the clear in `tools/fold_clusters.py`,
  where G4's `NAME_KEY =` rule would not see it (a cluster entry is lower-case `key=`). So the exemption opens no
  hole that the table has not already opened. Of the 6 history hits, G-B skips exactly 1 (be4a4175e9). It skips
  none of the 3 real ones, and not STAMP_KEY.
- **The limit.** It cures only the registered-id sub-class: 1 of the 3 false positives on record. STAMP_KEY's
  class, a label that is not a registered id, still needs its own ruled entry, and now it pages.

**Recommendation.** Both, together: R-CL1073-1 (T4) and R-CL1073-2 (G-B), each built PROVISIONAL, each its own ask.
One yes does not answer two.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1073_backup_told.py

The gate is committed ALONE after this section and before any build code or scored run. Fixed seeds 20261204 and
1073; one fresh seed at run time, named in the results. Every invariant is exact: one miss is RED (materiality: a
single secret skipped, or a single episode untold, is the defect itself, so no tolerance is meaningful).

**The interfaces the build will expose, named now so the gate is written against them:**
- `backup.registered_ids(repo, rev) -> frozenset`: the sha256 hex of every registered cluster key in `rev`'s
  `tools/fold_clusters.py` that fullmatches `cluster_numbers.CLUSTER_KEY`. An empty set when it cannot be read.
- `backup.registered_by(hit, ids) -> bool`: true only for an `assignment` hit whose `value_sha256` is in `ids`.
- `alerts.rules.backup_copy(root) -> (candidates, diagnostics)`.

**R-CL1073-2 (G-B) invariants:**
- **J1 recall and precision, seeded worlds.** 60 worlds per seed. Each world plants assignment hits of five
  classes:
  1. random mixed-case base64 values;
  2. hex values;
  3. upper-case passphrases (4 to 6 English words joined by `-`);
  4. values shaped like a cluster key but NOT registered;
  5. registered keys.

  Every hit of classes 1-4 refuses. Exactly the class-5 hits are skipped.
- **J2 the gate's own plants.** Two looser matchers run through J1, and each must turn it RED: (a) skip any value
  shaped like a cluster key (the grammar alone); (b) skip any value under 4.0 bits/char (G-C). If either passes J1,
  the gate cannot tell G-B from option 3.
- **J3 fails closed.** With the table unreadable (`registered_ids` given a rev without the file), the class-5 hits
  refuse.
- **J4 the real history.** Over `git log -p -U0 -G<the assignment name pattern> HEAD`, with `registered_ids` at
  HEAD:
  - PREDICTED: exactly 1 hit is skipped (be4a4175e9, tests/test_cl986_record_claim_not_alone.py:26);
  - the 3 hits of 8e81ea73 still refuse;
  - the 2 acknowledged hits are unchanged.

**R-CL1073-1 (T4) invariants:**
- **K1 told when it failed.** A seeded run record per state. Each of REFUSED (secret), REFUSED (guard),
  REMOTE_MISMATCH, REMOTE_DRILL_FAILED, FAILED, STALE, DRILL_FAILED and STORE_DRILL_FAILED gives exactly one P1
  candidate. OK, DRILL_OVERDUE, STORE_DRILL_OVERDUE, REMOTE_DRILL_OVERDUE and NEVER_RUN give none.
- **K2 one episode, one key.** The same refusal on N nights (N from 2 to 20, seeded) is ONE distinct key. A refusal
  naming a different commit is a NEW key.
- **K3 silence is not an answer.** No record folder: no candidate and no diagnostic (not installed, as the watcher).
  A folder holding an unreadable record: a diagnostic, never an empty "nothing wrong".
- **K4 the real record, replayed.** `data/governance/backup/runs.jsonl` cut after each of its 38 runs, the rule run
  on each prefix:
  - PREDICTED: 3 distinct REFUSED keys (from 10-29 on test_backup.py; from 11-11 with role_adapters.py added; from
    11-21 on be4a4175e9);
  - PREDICTED: no candidate on a prefix whose reading is OK;
  - any other state's keys are LISTED in the results, not scored (their nights were not routed here).

**Plants and twins in the test file** (`tests/test_cl1073_backup_refusal_told.py`). Each is RED on HEAD before
the build. No test line may itself be a G4 hit: planted values are built at runtime.
- P1: a refused run row gives a backup P1. TWIN: an OK row gives none.
- P2: a registered key's assignment is skipped and recorded as registered_id. TWIN: an unregistered,
  cluster-shaped value still refuses.
- P3: `evaluate()` carries the backup candidate.

## 5. Step 4c — results, against the pre-registration at c4fe085f

Gate `scripts/mc_cl1073_backup_told.py`, committed alone at 8157d7a5 (blob 3e120aaa), run after the build on the
fixed seeds 20261204 and 1073 and the fresh seed 41207. **GREEN, 19 of 19 invariants.** Record:
`artifacts/mc_cl1073_backup_told/run_2026-12-04.json`.

- **J1** (each seed): every class 1-4 value refuses, exactly the registered keys are skipped, 0 wrong.
- **J2** (each seed): the grammar-only matcher and the entropy-below-4.0 matcher each turn J1 RED. The gate tells
  G-B from option 3.
- **J3** (each seed): with no table, every registered key refuses (fails closed).
- **J4, the real history, AS PREDICTED.** 6 hits; 246 registered ids at HEAD; exactly 1 skipped, be4a4175e9
  `tests/test_cl986_record_claim_not_alone.py:26`; the 3 hits of 8e81ea73 still refuse.
- **K1**: the 8 told states give exactly one P1 each. OK, the three OVERDUE states and NEVER_RUN give none.
- **K2** (each seed, 20 episodes of 2 to 20 nights): one key per episode, and a new key when the refusal names
  another commit.
- **K3**: no record folder gives nothing; an unreadable record gives a diagnostic.
- **K4, the real record (38 runs), AS PREDICTED.** 3 REFUSED keys, first nights 2026-10-29, 2026-11-11 and
  2026-11-21. No candidate on an OK prefix. No other state occurs in the record.

**One deviation from section 4, stated.** The pre-registration named `backup_copy(root)`. It is built as
`backup_copy(root, *, now)`: `reading` needs the time, and S8 forbids reading the wall clock in a decision path.
The gate and the tests were written against the built signature.

**Plants** (`tests/test_cl1073_backup_refusal_told.py`): 9 of 10 RED on HEAD c4fe085f, where the one passing was
the twin that must refuse; 10 of 10 pass after the build.

**A correction during the build: the loop census.** The first focused run (51 files: 1019 passed, 5 failed) caught
my first wiring. `rules.backup_copy` imported `governance/backup.py`, which put that module's in-place writers into
the reach of the alerts and executor loops:
- `_put` and `store_restore_drill` (`tests/test_f98_store_writes.py`);
- `scratch.py`, part of the close machinery (`tests/test_cl731_loop_reach.py`);
- `read_records`, an unguarded JSONL reader (`tests/test_cl544_nul_tail_readers.py`).

The repair:
- `reading` and its three constants moved, whole and unchanged, into the new writer-free
  `adaptive_apex/governance/backup_verdict.py`, and `backup.py` re-exports them (`backup.reading is
  backup_verdict.reading`).
- The rule reads the record through `jsonl_rows.read_rows`. It judges the rows that parsed and names any
  unreadable piece as a diagnostic: a torn line is never silence. The plant for the unreadable record caught the
  silent version.

After the repair, the three census tests pass, and so do backup, watcher and alerts (119 of 119). The other two
failures of the first run (`test_backup.py::test_a_flipped_byte_fails_the_drill` and
`test_commit_guard.py::test_a_new_edit_and_a_move_are_not_reverts`) pass when run alone, 2 of 2. They are in no
path this build changed; their failure under the 12-minute loaded run is recorded, not explained. The gate was
re-run on the final code: GREEN 19 of 19, record unchanged.

## 6. The fix drill's sections

**Differential.**
- (i) The detector is wrong: the rule is too broad. Against it: the rule matched its documented pattern exactly,
  and S1, S2 and S3 say a generic keyword rule has false positives by design.
- (ii) The ACKNOWLEDGED route is too slow. Against it alone: it was never started for be4a4175e9, because no one
  knew.
- (iii) Graded but not told. For it: 20 RED receipts and 0 outbox sends.

(iii) is the gap that let 14 nights pass. (i) is a real sub-class, a registered id read as a value, and is
narrowed by G-B.

**Gap (R3).** Missing: a route from the backup's own verdict to a human, and a way for a registered public id not
to refuse. Today, in its absence, the watcher writes a RED receipt that nothing sends, and any `*_KEY =` line naming
a cluster key refuses the off-site push until someone notices by other means.

**What it does that the check does not require (R3).**
- The rule tells every copy-off-disk failure state, not only REFUSED.
- It keys on the episode so a persisting fault is one page, not a nightly one.
- A skipped id is recorded on the run row (`by: registered_id`), not silently passed.
- The table is read at the pushed head and fails closed.

**Classification.** Not money, a venue order, the universe or compliance. No §51 or §46.3 amendment. No append-only
rewrite. No external send by this build: the rule feeds the existing notifier. Two new choices in a decision path,
both PROVISIONAL and routed: the tier (R-CL1073-1) and the exemption (R-CL1073-2, which adds to CL-727's ruled
option 1).

**Pre-mortem: assume it failed in a month; why?**
- (a) The release the alerts loop runs does not carry the rule yet. The alerts loop reads the adopted release
  (CL-244), so nothing pages until a release with this commit is adopted.
- (b) The one page is read past among about 16 P1 keys a day (S5). It is not re-told.
- (c) A future false positive is a label, not a registered id (STAMP_KEY's class). It still refuses; it now pages,
  and needs its own ruled entry.
- (d) The cluster table moves, so `cluster_keys` cannot parse it. Then it fails closed: the refusal returns and
  pages.

**Reconciliation.**
- Code: the watcher grades, `rules.py` never reads it.
- Vault: CL-1073 said "alarmed nowhere", which is half wrong. Addendum 863's ruled option (A) asked for "two watcher
  alarms", built as receipts; telling Hussain was an unbuilt intent.
- Research: S4, an actionable failure is paged.
- They disagree on "nothing alarmed": the cause is a stale document (the row), measured against the receipts.
- On the exemption, the ruling (CL-727 option 1 over option 3) and the research (S1, S2, S3: shape and entropy
  filters lose recall) agree. G-B is not a shape filter, so it re-opens option 1 only as an addition.

**Own measurement:** measured on this tree and the live stores (section 1.1). Derived from
`data/governance/backup/runs.jsonl`, `data/health/harness_ledger.jsonl`, `data/alerts/outbox.jsonl` and the
branch history.

**Simulation leg:** scripts/mc_cl1073_backup_told.py

**Break test (the seven items).**
- **Reused holdout.** K4 and J4 replay the same record and history the options were broken on. They confirm the
  predictions; they are not out-of-sample evidence. The seeded J1 and K1 to K3 worlds are the out-of-sample leg.
- **Hindsight labels.** The episode boundaries in K4 were predicted from the refusal texts before the run.
- **Small N per cell.** 3 real false positives and 3 real hits. The recall argument for G-B does not rest on them;
  it rests on the construction: a registered key is public in the same push.
- **Uncounted trials.** One gate, one fresh seed (41207), run twice after the build: once without `--record`
  and once to its record. Both GREEN 19 of 19, with the same verdict. No other scored run.
- **Cost differences.** None: no figure moves.
- **A settled ruling it re-opens.** CL-727 option 1. G-B adds to it and keeps the per-finding list; it is routed as
  R-CL1073-2, not resolved here.
- **An existing module it duplicates.** None: it reads `backup.reading` and `cluster_numbers.cluster_keys`, and
  adds no second verdict or table reader.

**Agreement:** the three legs agree that the failure was the untold verdict: code (20 RED receipts, 0 sends), vault
(863's watcher alarms meant to reach him) and research (S4). They also agree that no shape or entropy filter may
widen G4 (CL-727 option 3 rejected; S1, S2, S3). They DISAGREE on one point: no source measures a registry-exact
exemption (G-B). That rests on our own construction and on J1 to J4, and is why R-CL1073-2 is an ask, not a
settled build.

## 7. Limits

- R-CL1073-1 does not re-tell a persisting episode, and it pages only once the release the alerts loop runs
  carries it.
- R-CL1073-2 cures 1 of the 3 recorded false positives (the registered-id class). A label like STAMP_KEY still
  needs its own ruled entry.
- `scan_range` over the WHOLE history raises MemoryError (measured this session: a `git log -p` of 5,654 commits
  read into one buffer). The nightly's range is bounded by the remote head, so only an unbounded first push would
  meet it. That is not this row's; it is named for the register.

## 8. Step 4c — results of record, at the gate committed alone (pre-registration c4fe085f)

`ask_readiness` G1 read the gate's first commit, 8157d7a5, as not alone: it also carried the gate's
NON_RECORD_SITES entry in `adaptive_apex/governance/gate_report.py`, which the commit guard REQUIRES in the same
commit as the gate. Two owners contradict. The contradiction is DRAFTED as its own fault (the door's dry run conforms, provisional id CL-1079, F249, K05; draft at C:/dev/AdaptiveApex/_drafts/A6_fault_g1_gate_alone_vs_nonrecord.json) and handed to amos-assistant to log, because F249's close is queued. The gate was
re-committed ALONE at 5aeeae78, with a docstring line and no code change (`git show 5aeeae78 --stat`: the gate
only, +4 lines of docstring).

**The run of record.** The gate at 5aeeae78, seeds 20261204, 1073 and fresh 41207: **GREEN, 19 of 19**. Its
record, `artifacts/mc_cl1073_backup_told/run_2026-12-04.json`, is byte-identical to the run in section 5:
`gate_report.write_record` accepted the same text and did not rewrite it. Every invariant and both real-data
predictions are as in section 5.

**R1, the re-fetch record.** `tools/refetch_check.py run` reads S1, S3 and S4 as SUMMARY-ONLY and S2 as
UNFETCHABLE: its checker fetches only through a summarising web tool, and could not decode the PDF. This session
read all four from raw bytes (`curl` for the three web pages, `pypdf` for the PDF). Each quote in section 2 was
matched verbatim against that text, and the matched context is in the session's transcript. The record is
committed as the checker wrote it, with no verdict changed, so R1 stays NOT READY on the checker's fetch path.
That is stated here, not cured.
