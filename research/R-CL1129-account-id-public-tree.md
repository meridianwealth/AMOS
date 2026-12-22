# R-CL1129: the live IBKR account id is held in clear text in tracked files of a repository whose GitHub mirror is public, and nothing on the push path knows it is private (F280-ACCOUNT-ID-IN-PUBLIC-TREE)

Session A11, worktree wt-A11, 2026-12-22. Row CL-1129 (vault `05-build/open-items.md`),
audit V-105. One ask, **R-CL1129-1**: where the account id is held, and what the estate
does about the public mirror. The row marks it **YES** for Hussain: *"repository
visibility and where the account id is held are owner decisions; engineering raises
them and does not pick them"*. Dispatched RULING-HELD from batch B-2026-12-21.

**The value is never written in this note, in a commit message, or in a test.** It is
written here as U****9019 (the live-review masking rule) and measured by scripts that
read it from `config/system.yaml` and print only counts and hashes.

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `config/system.yaml` line 263:
`account_id: "U****9019"` (masked here), under the comment *"WRITTEN FROM THE LIVE
SESSION 2026-10-05 (`X03 CP-LOGIN`, addendum 573) by `scripts/ibkr_probe_prepare.py`
rather than hand-typed"*. And the push path's own docstring,
`adaptive_apex/governance/backup.py`: *"The evidence branch is NEVER pushed — it holds
strings shaped like IBKR account numbers (prod-18 §1.2)"*, while G4's
`SECRET_RULES` holds four kinds (`private_key`, `telegram_token`, `aws_key`,
`assignment`) and none of them matches an account id.

1. **Our own cached data.** Measured on this tree, section 1.1: the value occurs 23
   times in 14 tracked files at HEAD bd22c8c6, exactly the audit's 23 in 14 at
   c14bfb3e. 13 commits on the trunk added or removed it (`git log --no-textconv -S`),
   the first 2026-08-05 (126212b3), the last 2026-11-19 (68381a0e).
2. **The failing thing's own docstring.** `backup.py` says the account-number shape is
   a reason never to push the evidence branch, so the estate already treats the value
   as not-for-publication; and it says *"The secret rule is narrow by design ...
   recall against a novel secret format is not measured"*. The trunk carries the same
   value and is pushed nightly. A contradiction between two owners (the evidence
   branch's rule and the trunk's content) IS the finding (R4 clause (a)).
3. **The provenance and its scope.** The value was written by
   `scripts/ibkr_probe_prepare.py` `record_probe_values` into the tracked config at
   probe time (addendum 573). The script itself masks it on screen
   (`print(f"account       : {account_id[:2]}…{account_id[-2:]} (masked here, "`),
   so its author masked the console and wrote the clear value to a tracked file.
   The scope of "written here at probe time" was the probe, not publication.
4. **Who consumes the value.** `adaptive_apex/execution/live_factory.py:155`
   `account_id=config.get("account_id")` into `IBKRStateConfig`, read by
   `adaptive_apex/execution/live_ibkr_adapter.py:397` and sent in
   `place_order(account_id=...)`; `adaptive_apex/connectors/ibkr_state_provider.py`
   (portfolio summary and positions); `tools/ibkr_backfill.py` `_account()` (Flex
   statement check). **The live order path reads it.** Every other occurrence is
   provenance text (comments, docstrings, a harness literal, the ledger, artifacts).
5. **The store that records what actually happened.** The audit's GitHub reading
   (V-105, run S1-20261205-545f70b0, recorded on the row): `api.github.com` answered
   `"visibility": "public"`, last pushed 2026-12-09. Not re-measured here: no `gh`
   on this machine, and no API call was made. The origin itself is GitLab
   (`git remote -v`: `gitlab.com/meridian-wealth-group/amos.git`); an anonymous
   `git ls-remote` over https was answered with a credential prompt, so the GitLab
   project is **not** anonymously readable. The public copy is the GitHub mirror.
6. **The ledger.** No ruling on repository visibility or on where the id is held
   (the board reads "no ruling on the board's record for CL-1129"). The related
   rows: CL-1287 (EODHD vendor rows in the same public tree) is open and separate.
7. **External research.** Section 2.

The routing answered at step 2 and the defect claim SURVIVES: the value is held in
the clear, the push path does not know it is private, and the estate's own backup
module already says it is.

### 1.1 Measured on this tree (2026-12-22, HEAD bd22c8c6, read-only)

Counted by a script that read the value from `config/system.yaml` line 263 and
printed counts only (its exact line hashes to sha256 6eba60c5d7b8058f…, the audit's).

| File | Count | Kind | May this build change it? |
|---|---|---|---|
| `config/system.yaml` | 1 | the live value, read by the order path | no: kept kind (live orders), option O2 |
| `adaptive_apex/execution/cost_registry.py` | 1 | provenance comment (line 1819) | yes, text only |
| `adaptive_apex/execution/venue_fee_notional_min.py` | 1 | docstring (line 12) | yes, text only |
| `scripts/mc_f22_harness_hygiene.py` | 1 | a harness edit literal (line 378) | yes, any account-shaped value serves |
| `tests/test_cost_band_registration.py` | 1 | comment | yes |
| `tests/test_cost_registry_conformance.py` | 1 | comment | yes |
| `tests/test_cost_registry_isus_measured.py` | 1 | docstring | yes |
| `tests/test_cost_surface.py` | 1 | comment | yes |
| `HANDOVER_2026-09-26_cost_chain.md` | 1 | a dated handover record | left: a dated record, and history keeps it anyway |
| `MILESTONE_LEDGER.md` | 3 | append-only (S6) | no |
| `STRATEGY_HISTORY.md` | 1 | append-only (S6) | no |
| `artifacts/ibkr_tier_2026-10-05/*` (3 files) | 10 | append-only raw venue replies (S6) | no |

So 8 of the 23 can be respelled forward by a text-only edit, 1 is the live value
(kept), and 14 sit in records nothing may rewrite.

**Shapes.** Every string of the shape `\b(D?U)\d{6,9}\b` at HEAD: the live value (23
in 14 files) and six synthetic fixtures (U0****01, U9*****99, U1*****78 and so on, 14
hits in 7 test and harness files). **A generic shape rule would refuse every one of
those fixtures**; a rule keyed on the exact registered value refuses none of them.

### 1.2 R-CL1129-1, the options, each broken alone

**O1 — the GitHub mirror made private (or the mirror removed).** Hussain's act on his
GitHub account; no code. *Broken alone:* it stops new readers through GitHub only;
whatever was fetched, forked or archived while public stays out (section 2, GitHub's
own text). The trunk still holds the value, so any later visibility change, a new
mirror or a shared clone re-exposes all 23. The nightly push to GitLab continues and
nothing on it knows the value is private. *What it does that nothing else can:* it is
the only option that stops the standing disclosure of what is already committed.

**O2 — the live value moved out of the tracked config** (an environment variable or an
untracked local file, the pattern `kraken:` already uses with `api_key_env_var`).
*Broken alone:* the live order path reads `ibkr.account_id` (1.0, step 4), so this
changes an input of venue order submission: a **kept kind** (live orders or money,
ledger 0766b79b), and it waits at the ask; no provisional build. `scripts/ibkr_probe_prepare.py`
writes the value into the config at every probe and must change with it, as must
`tools/ibkr_backfill.py`'s reader. It removes 1 of 23 occurrences and none of the
history.

**O3 — the push path taught that the value is private, and the text-only occurrences
respelled forward.** G4 in `backup.py` gains a rule keyed on the EXACT registered value
(read at guard time from where the live value is held; never printed, carried only as
a sha256), refusing an outgoing range that ADDS a line carrying it; and the 8
text-only occurrences are masked. *Broken alone:* it removes nothing from history and
nothing from the 14 record occurrences; it refuses only additions. The nightly push
is the estate's scheduled publication route, but not the only one: a manual
`git push` (the 2026-10-22 poisoning was published by a manual push, `backup.py`'s
own docstring) passes no guard. Its value read couples to O2: if the value leaves the
config, the guard must read the new home, or it silently guards nothing. A generic
shape rule instead would refuse the 14 fixture hits (1.1).

**O4 — history rewritten to remove the value, then force-pushed.** *Broken alone:*
refused three times over. It rewrites append-only records (S6) and every commit
since 2026-08-05; force push is refused by G1 by design; and CL-167's standing rule
forbids any act that brings in a tree from before the live stores left git. GitHub's
own text says rewritten commits stay reachable in forks and by SHA (section 2).
**It cannot be made honest; dropped.**

**O5 — accept: an account number is not a credential.** *Broken alone:* no IBKR text
saying whether the number is confidential could be read (section 2: every IBKR page
refused the fetch), so the claim that it is harmless is unsourced; and the estate's
own push module already treats the shape as not-for-publication (1.0, step 2). Doing
nothing leaves that contradiction standing.

## 2. Step 2 — the sources at each break, graded, and the stores re-read

Grades on addendum 411's scale. Each quote below was read in the page's own source
text: the GitHub Docs article from its markdown source in the `github/docs` repository
(`content/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository.md`,
19,768 bytes, fetched 2026-12-22), the two tool READMEs from their repositories' raw
files. A research leg found them first; its quotes came back through a summarising
fetch, so each one used here was re-read byte for byte in those files before use.

| # | Source | Grade | Full text | Bears on |
|---|---|---|---|---|
| S1 | GitHub Docs, "Removing sensitive data from a repository", https://github.com/github/docs/blob/main/content/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository.md | B (GitHub sells Advanced Security / Secret Protection, which includes push protection) | yes, markdown source | O1, O4 |
| S2 | gitleaks README, https://github.com/gitleaks/gitleaks/blob/master/README.md | B (open source; commercial ties not verified) | yes, raw README | O3 |
| S3 | git-secrets README, https://github.com/awslabs/git-secrets/blob/master/README.rst | B (AWS sells cloud services; the tool is free) | yes, raw README | O3 |
| S4 | Alameda County, "Where can I find the routing number and the account number on my check?", https://acgov.org/account.htm | C | yes (via the leg) | O5, the other way |
| S5 | Experian, "What can someone do with your bank account and routing numbers", https://www.experian.com/blogs/ask-experian/what-can-someone-do-with-your-bank-account-and-routing-numbers/ | C (Experian sells identity-theft monitoring) | yes (via the leg) | O5, both ways |
| S6 | IBKR security, phishing and privacy pages (.com, .ca and mirrors), https://www.interactivebrokers.com/en/general/phishing-scams.php | — | **no: every fetch answered HTTP 403. Search snippets only: abstract-only, NOT USED** | O5 |
| S7 | IBKR UK privacy notice PDF (reseller-hosted), https://www.lynxbroker.com/media/doc/IBUK/2192_IBUK_Interactive_Brokers_Group_Privacy_Notice_ENG.pdf | — | **no: body not extractable, NOT USED** | O5 |
| S8 | GH Archive and Software Heritage home pages, https://www.gharchive.org/ and https://www.softwareheritage.org/mission/ | C (own descriptions, nothing measured) | yes (via the leg) | O1 |

**At O4 (history rewrite) and O1 (what privacy can and cannot undo).** S1, verbatim:

> If you only rewrite your history and force push it, the commits with sensitive data may still be accessible elsewhere:

followed by the list *"In any clones or forks of your repository"* and *"Directly via
their commit hashes in cached views on"* GitHub; and:

> If the commit that introduced the sensitive data exists in any forks, it will continue to be accessible there.

> After you use `git-filter-repo` to remove the sensitive data and push your changes to {% data variables.product.github %}, commits are still reachable to users who know the commit SHA.

On the cost of a rewrite, S1: *"It is unfortunately easy to re-push the sensitive data
to the repository and make a bigger mess."* So O4 does not undo the disclosure and
carries its own recontamination risk: the break of 1.2 stands, from the seller's own
text (a B source writing against its own convenience, which strengthens it here).
The same text bounds O1: making the mirror private stops new readers, it does not
recall clones, forks or archives. S8 says public GitHub activity is archived
independently; it is C and event metadata only, so it is not leaned on.

**At O5 (is it a secret at all).** S1 scopes its own remedy: *"If the sensitive data is
a secret, such as a password, token, or credential, first revoke or rotate the secret.
Once the secret has been revoked or rotated and can no longer be used for access, you
generally don't need to rewrite repository history."* An account number is not a
credential and cannot be rotated by us, so S1's main remedy does not apply, and S1
also says support *"won't remove non-sensitive data"*. **The other way:** S4 and S5
say a bank account number is printed on every cheque (S5: *"the account and routing
numbers are listed at the bottom of the check"*), and S5 says that with the account
number alone *"the financial harm they can inflict is somewhat limited."* Both are C
and about US bank accounts with routing numbers; neither covers a broker id. **IBKR's
own position could not be read (S6, S7: NOT USED).** So whether the number is
sensitive is UNSOURCED either way; it is asked for through amos-assistant as
literature (addendum 1833), and the recommendation in step 3 does not rest on it.

**At O3 (a push-time rule).** S2: *"Gitleaks offers a configuration format you can
follow to write your own secret detection rules:"*, and its hook is skipped by
prepending `SKIP=gitleaks`. S3: *"``git-secrets`` scans commits, commit messages, and
``--no-ff`` merges to"* prevent adding secrets, and its README says to *"Use the
``--no-verify`` option in the event of a false positive match"*. Two things follow.
No shipped rule set knows a broker account id: each tool needs a custom pattern,
which is what O3's value-keyed rule is. And S3 scans **commit messages** as well as
patches: G4 today reads patches only (`scan_range` runs `git log -p` with a format
that prints the commit id alone), so a value written in a commit message would pass.
Both tools are bypassable by the person committing; the estate's guard runs at the
nightly push, where no flag skips it, but a manual push passes it (1.2, O3).

### 2.1 The stores, re-read at the breaks (2026-12-22, read-only)

- **The commit messages.** `git log --format=%B` over the trunk, searched for the
  value by a script printing counts only: section 4's gate records the figure; a
  message hit would mean O3 without a message scan misses a live occurrence.
- **The fixtures.** The six synthetic account-shaped strings of 1.1 are the false
  positive a shape rule would raise; a value-keyed rule cannot raise them. S2 and S3
  both take custom patterns; neither says how to avoid such fixtures, so that choice
  is ours and rests on 1.1's measurement.

**Re-read on the trunk, 2026-12-22:** of 7,644 commit messages, **1 carries the value**
(241a36e0, 2026-10-05). So a patch-only rule would have passed one real occurrence;
the message scan is needed, not decorative.

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1129-1: RECOMMEND O1 + O3 now, O2 at his word (PROVISIONAL, self-resolved for O3 only)

**Recommended, in three parts, each with its authority:**

1. **O1 — Hussain makes the GitHub mirror private** (or removes the mirror if nothing
   reads it). His act, on his account; engineering cannot and does not do it. Reason:
   it is the only option that stops the standing disclosure of what is already
   committed (1.2), and S1 says the alternatives do not recall it. It is
   reversible by him. What it cannot do (S1): recall clones, forks or archives made
   while public. **Asked, not built.**
2. **O2 — the live value moves out of the tracked config**, to an environment variable
   `IBKR_ACCOUNT_ID` read where `ibkr.account_id` is read today, with
   `scripts/ibkr_probe_prepare.py` writing the untracked home rather than the YAML.
   **A kept kind** (it changes an input of venue order submission,
   `live_ibkr_adapter.py` `place_order`): it waits for his word and is not built
   provisionally. Recommended because the canonical home is the one occurrence every
   future copy of the tree inherits.
3. **O3 — built PROVISIONAL now.** G4 in `adaptive_apex/governance/backup.py` gains a
   `private_id` rule keyed on the EXACT values held where the live value is held
   (`config/system.yaml` `ibkr.account_id` of the code repository, and
   `IBKR_ACCOUNT_ID` when set, so O2 landing later does not blind it), applied to
   every ADDED line of the outgoing range **and to every commit message in it**; the
   values are held in memory only, never printed, never recorded, carried on a hit
   as a sha256. `guard` arms it by default and records how many values armed it
   (`private_ids_armed`), so an unarmed rule is visible in the nightly record rather
   than silent. The 8 text-only occurrences of 1.1 are respelled masked, and the
   harness literal in `scripts/mc_f22_harness_hygiene.py` becomes a synthetic value.
   Nothing on the live path changes: `config/system.yaml` is untouched.

**Not recommended:** O4 (dropped, 1.2; S1 says it does not undo the disclosure) and
O5 (unsourced either way, 2; and it leaves the estate's own contradiction standing).

**What O3 does that the row's check does not require (R3).** The row asks that the
id stop sitting in clear text in tracked files. O3 (a) scans commit messages, the
occurrence a patch rule misses (one real one, 241a36e0); (b) reads the value from
where it is held rather than a shape, so the 14 synthetic fixtures never refuse a
night; (c) stays armed across O2, reading the environment as well as the YAML; and
(d) records its arming, so a value that vanished from both homes shows as 0 armed
in the backup record instead of a guard that silently guards nothing.

**Its stated limits.** It refuses ADDITIONS only: the 14 record occurrences and every
historical commit stay. It runs on the nightly push: a manual `git push` passes no
guard (the same limit the existing G4 has). `guard_range`, the replay entry other
rows' gates use, takes the values as an explicit argument and arms nothing by
default, so gates of other rows (`mc_cl368_nightly_backup.py`, `mc_cl727_g4_acknowledged.py`,
`mc_cl1073_backup_told.py`) measure exactly what they measured; this note's gate
passes the values explicitly. The value read is a substring match: a value split
across a line break, or re-encoded, passes.

### 3.2 The seven break-test items, against the recommendation

1. **Reused holdout.** No model is fitted; the gate replays the whole trunk history
   once and synthetic plants. Nothing is tuned on the replay: the rule has no
   parameter (exact value, substring).
2. **Hindsight labels.** The replay's truth is `git log -S` (which commits changed the
   value's count) and the message search of 2.1, both computed independently of the
   rule. A commit that only REMOVED the value must NOT be flagged; the truth set is
   split into adders and removers by counting the value in each commit's tree against
   its parent's.
3. **Small N per cell.** 13 commits touch the value, 1 message carries it. Small, so
   the gate is not a rate: it demands every adder flagged, and every other flagged
   commit to be one whose own patch also removes the value (section 4's (a) and (b)),
   over the whole trunk at the run, plus seeded synthetic plants (many per seed) for the
   placement of the value (line start, middle, inside quotes, in a message).
   *(Dated correction, 2026-12-22, A11: `tools/verify_claims.py` read this sentence
   WRONG against the gate's record. As first written it demanded a stricter precision
   than criterion (b) fixes, and gave step 2's commit count for the run's. The run
   flagged three moved-line commits outside the `-S` set, which (b) admits, and counted
   7,687 commits. The sentence now states what section 4 fixed; the first wording is in
   the history of this file at 8c5fb47d.)*
4. **Uncounted trials.** One rule, one design. The shape rule was measured (1.1) and
   rejected on that measurement, recorded here: that is the one other trial.
5. **Cost differences.** None in a money sense. The cost is a refused night: a
   legitimate push refused when a session writes the value into a new addendum. That
   refusal is the point; it waits for a person, as G4 already does.
6. **A settled ruling it re-opens.** CL-727 ruled G4 must not widen to shape or entropy
   tests (option 3, ledger note e0247061; `registered_ids` docstring: *"Never a shape
   or entropy test"*). O3 is an exact-value rule, not a shape rule, so it keeps that
   ruling; it does not add to `SECRET_RULES` (whose shape rules CL-727 governs) but
   beside them. CL-1073's registered-id skip applies to `assignment` hits only and
   cannot skip a `private_id` hit. The evidence branch never being pushed (F104) is
   unchanged.
7. **An existing module it duplicates.** `capability_inventory --check` for
   `account_id`, `secret_scan`, `mask`, `redact`, `backup`: the push-time secret scan
   is `backup.py` G4 and O3 extends it in place; `fill_backfill.account_hash` hashes
   the id for a store key and is not a guard. Nothing duplicated.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_cl1129_private_id_guard.py`, committed ALONE after this section and
before the build. The build (O3 of 3.1) lands after the gate; the results cite this
section's commit.

**Simulation leg:** scripts/mc_cl1129_private_id_guard.py

The graded sources that the recommendation leans on, in the drill's form (2 carries the
full table and the quotes):

| Grade | Source | Seller's interest | Leaned on for |
|---|---|---|---|
| B | GitHub Docs, "Removing sensitive data from a repository" (markdown source, S1) | GitHub sells Secret Protection / push protection | O4 dropped; O1's bound |
| B | gitleaks README | open source, commercial ties not verified | custom rules are needed |
| B | git-secrets README | AWS (cloud services); the tool is free | commit messages are scanned too |

**Agreement:** the three legs agree that the value is not for publication and that
nothing on the trunk's push path knew it: the code (`backup.py` already refuses to
push the evidence branch for holding account-number-shaped strings, yet G4 has no
rule for them), the vault (the row is OPEN and marks where the id is held as the
owner's decision), and the research (S1: a rewrite does not recall it; S2, S3: a
custom rule is how push-time scanners learn an identifier they do not ship). They
DISAGREE on one thing, and it is left open: whether the number is sensitive at all
is unsourced (IBKR's text unreadable; S4, S5 argue a bare account number is routinely
exposed). O3 does not rest on that answer; O1 and O2 are his.

**What is tested.** `backup.scan_patch_hits` / `scan_range` / `guard_range` / `guard`
with the `private_id` rule of 3.1, against (I) the real trunk and (II) seeded synthetic
worlds. The live value is read from `config/system.yaml` by the gate and passed
explicitly; it is never printed: the gate prints counts, short commit ids and
sha256 prefixes only.

**Criteria, fixed now. The healthy arm (the build) must meet every one:**

- **(a) Replay, recall.** Over the trunk at the results commit, every commit in
  `git log --no-textconv -S <value>` whose tree count of the value ROSE against its
  first parent is flagged by a `private_id` patch hit.
- **(b) Replay, precision.** Every commit flagged by a `private_id` patch hit is
  either in that `-S` set or carries, in its own `-U0` patch, a removed line with
  the value as well (a moved line, which republishes it). Any other flagged commit
  FAILS (b). In particular no commit whose only account-shaped strings are the six
  synthetic fixtures of 1.1 is flagged.
- **(c) Replay, messages.** The message scan flags 241a36e0 and no other commit
  (the figure of 2.1, 1 of 7,644, re-counted by the gate independently of the rule).
- **(d) Plants.** Per seed, 300 synthetic `-U0` patches, each carrying a random
  synthetic value (`U` + 7 or 8 random digits) at a random place in an ADDED line
  (start, middle, end, inside quotes, beside other text) of a random path: every
  one is flagged as `private_id` with the value's sha256, and none is flagged when
  the same value appears only on REMOVED lines, only masked (first two and last
  four kept, `*` between), or when a DIFFERENT synthetic value is armed.
- **(e) Guard, end to end.** Per seed, 20 throwaway repositories with a remote:
  a range adding the armed value in a file is refused with a `G4` finding naming
  `private_id`; a range carrying it only in a commit message is refused; a range
  without it is not refused by G4; `guard()` with the value in the throwaway's
  `config/system.yaml` reports `private_ids_armed` 1, with the value only in
  `IBKR_ACCOUNT_ID` reports 1, with neither reports 0 and refuses nothing for it.
- **(f) Never printed.** No `Finding.why`, no hit field, no line of the gate's own
  output or record contains any armed value (checked over every world and the
  replay).
- **(g) Other rows' gates unmoved.** `guard_range` called WITHOUT the new argument
  over the replay returns no `private_id` hit (the opt-in of 3.1).

**The planted control (RED), same path:** the build with the rule DISARMED
(`private=()` passed everywhere, the mechanism before the build). It must miss
every plant of (d) and every refusal of (e) that rests on the value. A planted arm
that flags anything makes the run INCONCLUSIVE, never PASS.

**Seeds:** fixed 1129 and 7, and a fresh seed, the run day as YYYYMMDD.
**Outcome:** PASS when the healthy arm meets (a)-(g) on every seed and the planted
arm misses every value-resting check on every seed; FAIL if the healthy arm misses
any; INCONCLUSIVE otherwise. The record goes to
`artifacts/cl1129_private_id_guard/` in the results commit.

**What a PASS does not show:** that the number is sensitive (2, unsourced), that a
manual push is guarded (it is not), or that anything already published is recalled.

## 5. Step 4c — results, against the pre-registration at 4a120973 (gate committed alone at bac26eca)

Run 2026-12-22 on this tree (live head 2b69dca1 plus the uncommitted build of 3.1, which lands
after these results under the provisional claim). Record:
`artifacts/cl1129_private_id_guard/run_20261222.json` (written through `gate_report.write_record`;
it carries the value's sha256 prefix only, and a byte search of the record for the value finds 0).
Seeds 1129, 7 and 20261222; 300 plant worlds and 20 repositories per seed.

**Outcome: PASS.**

| Criterion | Healthy arm (the build) | Planted arm (rule disarmed) |
|---|---|---|
| (a) replay recall | 10 of 10 commits whose count ROSE are flagged; `rose_missed` = [] | not run (the replay is the healthy arm's) |
| (b) replay precision | 13 commits flagged: 10 in the `-S` set, 3 outside it (393c3618, 660b60e5, 6fc9e308), each of which also REMOVES the value in its own patch (a moved line): all admitted by (b) | — |
| (c) messages | rule {241a36e0} = independent count {241a36e0}, over 7,687 commits | — |
| (d) plants | 900 of 900 added-line plants flagged with the right sha256; 0 removed-only, 0 masked, 0 other-value flags | 0 of 900 flagged (every plant missed) |
| (e) guard end to end | per seed: file 4/4, message 4/4, env-only 4/4 refused; clean 4/4 and unarmed 4/4 passed; armed counts 1, 1, 1 and 0 as pre-registered | per seed: 0 refused of 20 |
| (f) never printed | 0 leaks in hits, findings, output or record | 0 |
| (g) other gates unmoved | `guard_range` and the scans without the argument: 0 `private_id` hits over the replay | — |

**Deviation, stated.** The trunk moved between the pre-registration and the run (7,644
commits counted at step 2, 7,687 at the run); the criteria are relative to the trunk at
the run and none of them depends on the count.

**What the PASS shows, and what it does not.** It shows the rule refuses exactly the
pushes that would ADD the value, in a file or a message, passes everything else on the
real history, survives O2 by reading the environment, and never prints the value. It
does not show the number is sensitive (2, unsourced), does not guard a manual push, and
recalls nothing already published: those are O1, O2 and the literature ask.

## 6. Build and break test (after the results; the build landed at 0ef6e9b9 under the provisional claim)

Built as 3.1's O3, PROVISIONAL (`tools/fold_claim.py claim --provisional`, the note READY on
`tools/ask_readiness.py` at baf97224). `config/system.yaml` is untouched.

### Break test F280-ACCOUNT-ID-IN-PUBLIC-TREE#1
- attack the check's own claim :: "never prints the value": `adaptive_apex/governance/backup.py` `_range_findings` builds the G4 finding from kinds, paths and commit ids only, a `private_id` hit is never acknowledged or registered away (`registered_by` skips `assignment` only), and the gate's criterion (f) found 0 leaks over 900 plants, 60 repositories and the replay (`artifacts/cl1129_private_id_guard/run_20261222.json`). One limit found by the attack and stated: a value inside a BINARY diff is not read (`--no-textconv` prints "Binary files differ"), as for every G4 rule.
- include files I did not write :: the replay ran the rule over every commit of the trunk, 7,687 commits by every session (`artifacts/cl1129_private_id_guard/run_20261222.json`, `replay`).
- vary the world size :: 300 plant worlds and 20 repositories per seed on three seeds, and the whole trunk (`scripts/mc_cl1129_private_id_guard.py`, run in 3aad76d6).
- try the obvious fix and show it is wrong :: the shape rule `\b(D?U)\d{6,9}\b` refuses 14 fixture hits in 7 test and harness files at HEAD (section 1.1, measured in e881b4fa), so a shape rule would refuse ordinary nights; the exact-value rule refuses none of them (criterion (b)).
- run it where I did not write the tests :: the armed guard over the REAL outgoing range of tonight's push, `B.guard_range('.', 'ef0e478c5', 'HEAD', private=B.private_values('.', env={}))` on 193 commits at 0ef6e9b9: armed 1, no G4 finding; so the build refuses nothing the nightly is about to publish.
- reproduce on the unchanged code first :: `git archive 0ef6e9b9^` exported, `tests/test_cl1129_private_id_guard.py` run there: 13 collected, 13 failed (12 on the absent API, 1 on the tree still carrying the value).
- walk it on the AST, not on a string :: NOT PERFORMED: the rule is a substring match on diff text by design (an exact value, CL-727 forbids shapes); no source is parsed.
