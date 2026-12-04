# R-CL1073: the backup's G4 refusal was graded RED for 14 nights and told to nobody; a registered id read as a secret (F104 / CL-1073), four steps for R-CL1073-1 and R-CL1073-2

Session A6, worktree wt-A6, 2026-12-04. Handed by amos-assistant (batch B-2026-12-04e, Hussain "give it to a free
builder now"). Claim F104-NO-BACKUP at b687a5dc. `scripts/fix_loop.py take 1073` refused (*"1073 is not a live row in
the queue (state absent); only the checker opens rows"*), as it did for CL-727, so the diagnosis, gap and contract
are recorded here. CL-974 and CL-1038, the cluster's other rows, are FIXED in the register (addenda 1473, 1578).

**Four-step: step 1 of 4**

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
