# AMOS external audit pack, 2026-12

Prepared 2026-12-04 by session amos-assistant, at Hussain's audit task. Files were added only. No code, test,
config, register or ruling was changed, and live-ready was not moved.

## What to audit

| Item | Value |
|---|---|
| AMOS repository | `git@gitlab.com:meridian-wealth-group/amos.git` (mirrored to GitHub from GitLab) |
| AMOS commit audited | `afd9a63a503f35b8167af8c5f18a79271a41021e` (2026-12-04 17:05:01Z), the head of `m14/kc4-spa-and-library-backtesting` and of `master` on GitLab at the time of export |
| AMOS audit branch | `audit/2026-12`: that commit plus one commit adding this `audit_pack/` folder |
| AMOS-vault repository | `git@gitlab.com:meridian-wealth-group/amos-vault.git` |
| AMOS-vault commit | `8679ed379f50dc628d985b5c2c04e51fb65e476d` (2026-12-04 16:52:18Z), the vault's `master` head at export |
| AMOS-vault branch for sessions 1 and 2 | `audit-open`, commit `015632d72e4d2af4a3668bd69183df1fa2b5585d`: the vault commit above with `04-findings/` and `05-build/` removed (30 files) and nothing else changed |
| AMOS-vault for session 3 | the default branch `master`, with the registers, handed over only for session 3 |
| Outcome-store export date | 2026-12-04 (stores read between 17:00Z and 17:10Z) |

## Contents

- `outcome_stores/`: a dated snapshot of 19 gitignored stores, one gzip file each (none split; the largest is
  8.4 MB). `MANIFEST.2026-12-04.json` gives, per store, the source path, the source's byte length and sha256,
  the row count, the first and last date, the date basis, and the redactions made.
- `test_matrix.md`: the 78-test matrix, transcribed from `governance/question_register/tests/canonical_78.json`,
  and `canonical_78.json` itself, copied byte for byte. It has not been replaced:
  `reference/tests_other_families.json` is a reference set, and `AGENT.md` line 47 says "The 78-test matrix stays
  canonical."
- `research_method.md`: the Apex research method, assembled verbatim from its sources. **DRAFT - AWAITING OWNER
  APPROVAL**, because no single definition exists.

## How the outcome stores were cleaned

Every row was scanned for credentials, tokens and account numbers: keys naming an API key, secret, password,
passphrase, credential, auth or access token, private key, account id or number, IBAN or sort code; values shaped
like an IBKR account id, a long mixed-case token, an API-key prefix or an email address. Git hashes and sha256
digests are kept as evidence. **The final scan made 0 redactions in all 19 stores.** A first, looser scan matched
status strings (`ACTIVE/QUIET/...`) and numbers like `x@0.25`; those were false matches and were not redacted.

## The 19 stores, and one interpretation

All the stores the task names exist. "The strategy registry" is read as `data/tester/registry.jsonl`, the only
store under `data/` whose name is a registry. If a different registry was meant, this item is NOT FOUND as
named.

## Deliberately left out, and why

- The evidence branch `evidence/live-stores` (the dated, hashed snapshots of the live stores the ledger cites)
  is not in this pack and is not pushed. Hussain ruled on 2026-12-04 that it stays unpushed. It holds files over
  100 MB, and `adaptive_apex/governance/backup.py` says it is never pushed.
- The vendor price cache under `data/cache/` is not included: it is bought market data, not an outcome store.
- `04-findings/` and `05-build/` are left out of the vault's `audit-open` branch until session 3, as the task
  requires.

## NOT FOUND or DRAFT

- `research_method.md` is a DRAFT AWAITING OWNER APPROVAL. Its sources are listed in the file. The tightenings of
  the four steps on 2026-11-17 and 2026-11-18 are taken from the `ask_readiness.py` docstring; their own ledger
  entries were not located in this pass.
- No item of the task is NOT FOUND, apart from the interpretation of "the strategy registry" above.
