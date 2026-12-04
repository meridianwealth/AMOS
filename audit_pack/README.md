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

## Revision 2 (2026-12-04, after the external health check)

What changed in this revision, and why. All files are ADDED; nothing in revision 1 was edited or removed.

- **Outcome stores re-exported byte for byte.** Revision 1 parsed and re-serialised each row (text mode), so 18 of
  19 decompressed exports did not hash to their source: 12 had CRLF line endings turned into LF, and 6 differed in
  other ways (mixed endings or re-dumped JSON). The 19 new files, `outcome_stores/*.2026-12-04.r2.gz`, are each one
  read of the source: the bytes are hashed and those same bytes gzipped, with no text handling, no JSON parse and no
  redaction (revision 1's scan made 0 redactions). The revision-1 `.gz` files and `MANIFEST.2026-12-04.json` are
  KEPT and superseded; use `MANIFEST.2026-12-04.r2.json` (git blob b70f5f7bb89cda225d843d88f69459e955d5f69f). It records per store `read_at_utc`,
  `source_bytes`, `source_sha256`, `export_file`, `export_gz_bytes`, `export_gz_sha256`,
  `decompressed_sha256` (equal to `source_sha256` for all 19), row count, first and last date with their basis,
  line endings (CRLF 16, LF 1, MIXED 2) and redactions. The auditor's own check prints `19 of 19`. The stores
  were read between 18:12Z and 18:13Z on 2026-12-04, later than revision 1, so row counts are slightly higher for
  stores that grew. `harness_ledger`'s last date, 2026-12-05, is the nightly task's scheduled next run, read from
  the free-text field `detail`, not a write time.
- **Suite run:** `suite_run_2026-12-04.txt`, run on Windows with `py -3.14` through `tools/sealed_suite.py`,
  never the live tree. The result: 18,303 collected, 18,203 passed, 23 failed, 17 errors, 60 skipped; every
  failing test is listed by id with its message. Nothing was fixed or marked expected.
- **Research method decision page:** `research_method_decision.md`, the three options for Hussain and a blank
  line for his ruling. `research_method.md` is unchanged and remains a DRAFT.
- **The vault:** `master` was pushed to GitLab, fast-forward to the cited `8679ed37` (it had stood at
  `7efedde`). The audit should use `8679ed37` for session 3.
- **Repository visibility:** all four repositories, on GitHub and GitLab, read anonymously on 2026-12-04, so they
  are public. Hussain is handling visibility and credential rotation himself.
