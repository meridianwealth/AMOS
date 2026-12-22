# R-CL1129: the live IBKR account id is held in clear text in tracked files of a repository whose GitHub mirror is public, and nothing on the push path knows it is private (F280-ACCOUNT-ID-IN-PUBLIC-TREE)

Session A11, worktree wt-A11, 2026-12-22. Row CL-1129 (vault `05-build/open-items.md`),
audit V-105. One ask, **R-CL1129-1**: where the account id is held, and what the estate
does about the public mirror. The row marks it **YES** for Hussain: *"repository
visibility and where the account id is held are owner decisions; engineering raises
them and does not pick them"*. Dispatched RULING-HELD from batch B-2026-12-21.

**The value is never written in this note, in a commit message, or in a test.** It is
written here as U****9019 (the live-review masking rule) and measured by scripts that
read it from `config/system.yaml` and print only counts and hashes.

**Four-step: step 2 of 4**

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
| S1 | GitHub Docs, "Removing sensitive data from a repository" | B (GitHub sells Advanced Security / Secret Protection, which includes push protection) | yes, markdown source | O1, O4 |
| S2 | gitleaks README (`gitleaks/gitleaks`) | B (open source; commercial ties not verified) | yes, raw README | O3 |
| S3 | git-secrets README (`awslabs/git-secrets`) | B (AWS sells cloud services; the tool is free) | yes, raw README | O3 |
| S4 | Alameda County, "Where can I find the routing number and the account number on my check?" | C | yes (via the leg) | O5, the other way |
| S5 | Experian, "What can someone do with your bank account and routing numbers" | C (Experian sells identity-theft monitoring) | yes (via the leg) | O5, both ways |
| S6 | IBKR security, phishing and privacy pages (.com, .ca and mirrors) | — | **no: every fetch answered HTTP 403. Search snippets only: abstract-only, NOT USED** | O5 |
| S7 | IBKR UK privacy notice PDF (reseller-hosted) | — | **no: body not extractable, NOT USED** | O5 |
| S8 | GH Archive and Software Heritage home pages | C (own descriptions, nothing measured) | yes (via the leg) | O1 |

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
