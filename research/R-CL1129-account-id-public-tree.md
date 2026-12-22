# R-CL1129: the live IBKR account id is held in clear text in tracked files of a repository whose GitHub mirror is public, and nothing on the push path knows it is private (F280-ACCOUNT-ID-IN-PUBLIC-TREE)

Session A11, worktree wt-A11, 2026-12-22. Row CL-1129 (vault `05-build/open-items.md`),
audit V-105. One ask, **R-CL1129-1**: where the account id is held, and what the estate
does about the public mirror. The row marks it **YES** for Hussain: *"repository
visibility and where the account id is held are owner decisions; engineering raises
them and does not pick them"*. Dispatched RULING-HELD from batch B-2026-12-21.

**The value is never written in this note, in a commit message, or in a test.** It is
written here as U****9019 (the live-review masking rule) and measured by scripts that
read it from `config/system.yaml` and print only counts and hashes.

**Four-step: step 1 of 4**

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
