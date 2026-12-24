# R-CL1638 — a `private_id` finding carries a reversible digest of the live account id

Session A2, worktree wt-A2, 2026-12-23 (~23:30Z). Cluster F280-ACCOUNT-ID-IN-PUBLIC-TREE, row CL-1638
(logged by A2 through the door, draft `research/fault_drafts/A2_private_id_hash_reversible.json`, door lines
1224de71, vault row 7beb5ac3; owner eng, no ruling needed by the row). The live value is never written here,
and neither is any digest or prefix of it.

**Gate on the build (the assistant's condition, 2026-12-23 ~23:25Z):** `backup.py`'s guard and the three
`ACKNOWLEDGED` entries are not changed until tonight's 05:30Z backup has PUSHED (confirm with
`py -3.14 scripts/run_backup.py --status`), and the edit goes to the assistant first so Hussain can give the
word in A2's session. Research and plants are fine before then. At 23:20Z `--status` read
`REMOTE_MISMATCH` RED for 2026-12-23 (the remote head after the push differed from the head pushed, `repo`):
recorded here, not this row's, and reported to the assistant.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/backup.py`, class `Hit`: *"The value is carried
only as its sha256: it is never printed or recorded."* and `private_values`: *"every caller prints, records and
compares their sha256 or their count, never the value."* The claim of the defect: for a `private_id` hit that
sha256 IS the value, because the value is a letter and eight digits.

1. Our own cached data: the tracked carriers (section 3).
2. The failing thing's own docstring: it says "never the value" and treats the sha256 as withholding; it says
   nothing about entropy. Commit-time refusal's own docstring (`private_landing_reasons`, 49ff141e, same session)
   already says *"a hash of a short id is reversible by search"*: **a contradiction between two owners inside
   one file IS the finding (clause a).**
3. Provenance and its scope: the sha256 form came from CL-727 (ruled for SHAPE-rule secrets, which are long,
   high-entropy values); CL-1129 (A2, 2026-12-22) reused it for a value the CL-727 ruling never scoped.
4. Who consumes the value: `acknowledged_by` (exact-match key), `validate_acknowledged` (REQUIRES a 64-hex
   sha256, so every ruled acknowledgement writes it into tracked code), `_registered_skip` (assignment kind only),
   `scripts/mc_cl1129_private_id_guard.py` (`value_sha256_prefix`, 12 hex of the LIVE value) and
   `scripts/mc_r_cl1629_1_ack.py` (`sha256_prefix`, 16 hex of the LIVE value's hits).
5. The store that records what happened: `artifacts/cl1129_private_id_guard/run_20261222.json`,
   `artifacts/R-CL1629-1/gate_2026-12-23.json`, `research/data/R-CL1629-1/hits_2026-12-23.json` carry prefixes.
6. The ledger: addendum 1972 carries a 16-hex prefix (A2's own); no ruling scopes the digest form for private
   values. **The step that answered: 2 (with 4), and clause (a).**

## 2. Own measurement (derived on this machine)

`py -3.14` hashlib, one core, over synthetic candidates `U%08d` (no live value read): 10^6 sha256 in 0.515 s,
so the whole 10^8 space in ~51 s on one core and ~1 s across this machine's 64 cores. A 12-hex (48-bit) prefix
leaves an expected 10^8 / 2^48 ≈ 4e-7 false candidates: as decisive as the full digest. **Derived from data**
(the timing run above, 2026-12-23, this machine).

## 3. Carriers today (tracked)

`backup.py` three R-CL1629-1 `ACKNOWLEDGED` entries (full sha256, 03841242); 16-hex prefix in
`research/R-CL1129-O2-account-home.md`, `research/R-CL1629-1-acknowledge-private-id-hits.md`,
`research/data/R-CL1629-1/*.json`, ledger addendum 1972 and vault row CL-1629; 12/16-hex prefixes in the two
artifacts above. **Exposure today:** the value itself already stood at both remote heads (R-CL1629-1 step 1) and
the GitHub mirror is private (O1), so this adds nothing the remote does not already hold. What it defeats is
every FUTURE masking: a cleaned tree would still disclose the id through code and notes.

## 4. Differential

- **G1: the digest form is wrong for low-entropy values** (the mechanism carries something recoverable). Evidence
  for: section 2; the CL-727 scope. Predicts: every new acknowledgement and every gate record re-discloses.
- **G2: the digest is fine; the defect is only that prefixes were written into notes by hand** (a practice slip,
  not a mechanism gap). Evidence against: `validate_acknowledged` REQUIRES the full digest, and the two gate
  scripts write prefixes by code; no hand was involved in those.
- **G3: the digest is needed for exactness, so the only fix is a keyed/slow digest.** Separating evidence: a
  commit's blob is immutable, so (commit, path, line) already names one line of text forever; the value digest
  adds only WHICH armed private value matched, and every armed value is the same owner's id (config, env,
  `.env`). **G1 survives; G3 is answered by the immutability argument** (tested by the twin
  `test_twin_an_exact_private_id_entry_matches_only_its_own_line`).

## 5. Gap (R3)

**Missing:** a form for a private-value finding that carries nothing recoverable. **Today:** every `private_id` /
`private_id_message` hit carries sha256(value); `validate_acknowledged` refuses an acknowledgement without it, so
the only ruled way past a hit writes the id, reversibly, into tracked code; two gate scripts publish prefixes.
**What the mechanism does that the check does not require:** it refuses, at validation, any future private-value
acknowledgement that carries a digest (so the next ruling cannot re-introduce it), and it removes the prefix
from the gate records' code path, not only from tonight's records.

## 6. Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no NEW NUMBER in a decision path.
**Touches a ruled list:** the three R-CL1629-1 entries change their digest field (to empty), not what they
acknowledge (same commit, path, line, kind, ruling, reason). Under the assistant's condition the edit waits for
the 05:30Z push and Hussain's word in A2's session: **PROVISIONAL R-CL1638-1**, routed to amos-assistant.
**Append-only records** (ledger 1972, the two artifacts) are NOT rewritten: a dated note says the prefix is
reversible and must not be repeated; history holds it anyway (section 3).

## 7. Pre-mortem — "this fix failed in a month: why?"

1. Tonight's acknowledgements stopped matching (the hit's field changed but an entry did not, or the reverse) and
   the backup refused, nights running. Guard: entries and hits change in ONE commit; the existing replay test
   `tests/test_cl727_g4_acknowledged.py` and `run_backup --dry-run` from the live tree are run before landing.
2. A two-value line: an acknowledgement covering one armed value also covers a second armed value on the same
   immutable line. Both are the same owner's id and both already on that published line: stated, not guarded.
3. A new writer (another gate script, a note) writes `hashlib.sha256(private)` again. Guard: the plant greps both
   gate scripts; a general census of `sha256(` over `private_values` callers is the follow-up, named in LEFTOVERS.
4. Someone reads `value_sha256 == ""` as "no hit". Guard: the hit's `kind` carries it; the docstring says so.

## 8. Research (graded)

Research leg run 2026-12-23 (subagent, WebFetch). **Limit carried with every quote:** WebFetch returns text
through a summarising model with a 125-character quote limit; quotes are as returned, not checked against the
PDFs by eye, and ENISA 2019's page numbers came back inconsistent (cite section numbers only).

| # | Source | Read | Grade | Finding, with scope |
|---|---|---|---|---|
| S1 | ENISA, *Pseudonymisation techniques and best practices*, Nov 2019 (enisa.europa.eu) | full, via text proxy | B (agency, self-measured Table 5; sells nothing) | §5.1.3 plain hash "generally considered weak … prone to brute force and dictionary attacks"; §4.4.1 "For small identifiers domains … a brute force attack is trivially feasible"; §6.1/Table 5 the whole 2^32 IPv4 space under SHA-256 searched in ~2 min on an 8-core laptop; §5.1.4 keyed hash: "Without the knowledge of this key, it is not possible to map"; §5.5 the secret "must never be handled in the same file" as the data; §4.3.1 a compromised key re-identifies every pseudonym. Scope: an adversary holding the dataset; nothing on key rotation or loss, nothing on slow KDFs. |
| S2 | ENISA, *Data Pseudonymisation: Advanced Techniques & Use Cases*, Jan 2021 | first 100k of 158k chars: **partial** | B | §4.2.1 "a plain cryptographic hash function … is typically not sufficient"; §3.7 "storing the key in a single, well-guarded location is unreliable"; §2.2 with a MAC "Recovery might be an issue". Partial read: shapes only. |
| S3 | Hashcat v6.2.6 benchmark, RTX 4090 (Chick3nman gist) | primary, 100k of 129k | B (practitioner-measured; seller interest NOT determined) | SHA2-256 21975.5 MH/s; HMAC-SHA256 9387.1 MH/s; scrypt N=16384 7126 H/s. Derived (linear, not measured): 10^8 candidates in ~5 ms (SHA-256), ~4 h (scrypt at that N). Scope: one consumer GPU. |
| S4 | FTC OT blog, "No, hashing still doesn't make your data anonymous", 2024-07-24 | full | C | "Companies should not act or claim as if hashing personal information renders it anonymized." Unsourced time figure. |
| S5 | Felten (FTC), "Does Hashing Make Data 'Anonymous'?", 2012-04-22 | full | C | Hash "along with a suitably generated secret, and then protect the secret". |
| S6 | OWASP Password Storage Cheat Sheet | full | C | Pepper stored separately (vault/HSM); "Peppers cannot be changed without knowledge of" the inputs: rotation needs the originals. Scope: passwords with random salts. |
| S7 | Google Ads Customer Match formatting (support.google.com/google-ads/answer/7474263) | full | C (vendor; sells ad matching) | **Argues the other way:** unkeyed SHA-256 "the industry standard for one-way hashing" "to keep your data secure". Scope: matching with a party that already holds the identifiers; no claim against an enumerating outsider. |
| S8 | Meta Conversions API customer-information parameters | full | C (vendor; sells ad matching) | **Argues the other way:** "Hashing required" for email, phone, dob, zip; "for matching purposes only". Same scope as S7. |
| — | Demir, Kumar, Cunche, Lauradoux, "The Pitfalls of Hashing for Privacy", IEEE COMST 20(1) 2018, doi 10.1109/COMST.2017.2747598 | **NOT USED**: every HAL route returned a bot challenge | (would be A) | To be asked of amos-assistant (full-text rule, addendum 1833); nothing in this note rests on it. |
| — | AEPD-EDPS, *Introduction to the hash function as a personal data pseudonymisation technique*, 2019 | **NOT USED**: PDF fetched, could not be opened | (B) | As above. |

The sources read in full, grade first (the same rows as above, in the form `tools/r24_conformance.py` reads):

| Grade | Source | Read |
|---|---|---|
| B | S1 ENISA 2019, *Pseudonymisation techniques and best practices* (agency report, sells nothing; Table 5 self-measured) | full text, two passes via a text proxy |
| C | S4 FTC 2024, S5 Felten 2012, S6 OWASP, S7 Google Ads, S8 Meta (C: never leaned on) | full text |

**Simulation leg (planted run):** tests/test_cl1638_private_digest.py

**What is decided on, and how.** No A source was read in full, so nothing is DECIDED on literature alone: the
decision rests on our own measurement (section 2, which agrees with S1's Table 5 and S3 by order of magnitude)
and on the immutability argument (section 4, G3), which needs no literature. B shapes it: S1/S2 say the
replacement for a plain hash of a small domain is a keyed hash whose key is held apart from the data, and S1
§4.3.1, S2 §3.7 and S6 name that design's own failure modes (key compromise re-identifies everything, a single
key location is unreliable, rotation needs the originals). S7/S8 argue the other way only for MATCHING with a
party that already holds the value; that is not our threat (an outsider reading the tree).

**The options weighed:**
- **(A) HMAC-SHA256 with a key held where the value is held** (the live tree's `.env`). Keeps a value-exact
  acknowledgement. Costs: a new secret to create (Hussain's act), every acknowledgement and every test needs the
  key, and a lost or rotated key leaves every private_id acknowledgement unmatched, so the backup REFUSES until
  re-acknowledged (S6: rotation needs the originals). It buys nothing the location does not already give (G3).
- **(B) a slow unkeyed KDF** (scrypt/argon2). No source assesses it for a 10^8 space; S3-derived ~4 h on one GPU
  at OWASP-like settings is a delay, not a mask. Dropped: it cannot be made honest as "withheld".
- **(C) no digest for the private kinds** (S1 §5.3's random/MAC family is not needed because nothing has to be
  matched by value). Exactness from the immutable (commit, path, line, kind); nothing to lose, rotate or leak.
  **Recommended (PROVISIONAL R-CL1638-1).** Break-test: section 11, and pre-mortem 2 (a two-value line).

## 9. Reconciliation

- **Code** (what runs): sha256 for every kind; required by the validator.
- **Vault / record** (what was ruled): CL-727 ruled EXACT acknowledgements, keyed by the value digest, for
  SHAPE-rule secrets; R-CL1629-1 extended acknowledgement to `private_id` "EXACTLY, like any other kind". Neither
  ruled the digest as a mask for a low-entropy value. **Why they disagree: an assumption carried out of its
  scope** (CL-727's high-entropy values), not a stale document.
- **Research:** section 8.

## 10. Simulation leg

No figure, threshold or policy moves: the change is the FORM of a field, not a number. No new MC is owed; the
existing gates `scripts/mc_cl1129_private_id_guard.py` and `scripts/mc_r_cl1629_1_ack.py` are re-run after the
build (their `wrong_hash` check reads the digest and is updated with the build).

## 11. Break-test (seven items)

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable (no
measurement is adopted). **A settled ruling it re-opens:** CL-727 (exact acknowledgement) is kept — exactness
moves from the digest to the immutable location for these two kinds only; R-CL1629-1's three entries keep what
they acknowledge. **An existing module it duplicates:** none — no keyed-digest or pseudonymisation module exists
(`capability_inventory --check hmac` and `--check pseudonym`: no module; the three `hmac.new` uses are venue
request signing).

## 12. Agreement

**Agreement:** the three legs AGREE that a plain sha256 of the id is no mask: our measurement (~51 s for the
whole space on one core, section 2), the B sources (S1 §4.4.1, §5.1.3, Table 5; S2 §4.2.1), and the code's own
later docstring (`private_landing_reasons`: "a hash of a short id is reversible by search"). They DISAGREE on the
remedy: the literature's remedy is a keyed hash (S1 §5.1.4), because its use cases must still MATCH by value;
ours need not, because a commit's line is immutable, so the location alone is exact (G3, the twin). The
disagreement is a difference of use, not of fact: where matching by value is needed, (A) would be the answer.
**And the vault/code disagreement** (CL-727's digest form used outside its high-entropy scope) is an assumption
carried out of scope, now named.

## 13. The build, prepared and not applied (2026-12-23 ~23:50Z)

Built as bytes from HEAD by `research/data/R-CL1638/make_build.py` into `*.new` beside it, NOT written over the
live files, under the assistant's condition. It changes: `backup.py` (`Hit` docstring; `PRIVATE_KINDS`; the two
private-kind hits carry ""; `validate_acknowledged` refuses a digest on a private-kind entry and still requires
one on every other kind; the three R-CL1629-1 entries' digest field to ""; `private_values` docstring),
`scripts/mc_cl1129_private_id_guard.py` (no `value_sha256_prefix`; `wrong_hash` reads ""),
`scripts/mc_r_cl1629_1_ack.py` (no `sha256_prefix`; its own validator and entries take ""; its `sha`
perturbation arm still perturbs), and the two tests of `tests/test_cl1129_private_id_guard.py` that pinned
the digest (edited by function identity). Proof against the prepared bytes:
`research/data/R-CL1638/run_against_new.py`, record `proof_against_new.txt`.
**Result (2026-12-24 ~00:00Z):** the plants, the edited `test_cl1129` copy, `test_cl727`, `test_cl1629`,
`test_cl1073` and `test_backup` against the prepared `backup.py`: 82 collected, 78 passed, 2 skipped, 2 failed.
The two failures are the gate-script plants, which read the LIVE `scripts/` (HEAD bytes, not yet replaced);
both prepared `*.new` gate scripts carry no `sha256_prefix` (grep count 0). Every other plant and both twins pass.

**Plants on HEAD 1224de71:** `tests/test_cl1638_private_digest.py` 8 collected, 7 failed, 1 passed. The six
plants fail as they should. Twin 1 (`test_twin_an_exact_private_id_entry_matches_only_its_own_line`) is ALSO
red on HEAD, because HEAD refuses the digest-less form; twin 2 (shape-rule entries keep their digest) is green on
HEAD and after. Stated, not hidden.

**An own regression found and fixed on the way (S1):**
`tests/test_cl727_g4_acknowledged.py::test_the_ruled_list_is_valid_and_names_exactly_the_two_routed_findings`
has been red on HEAD since 03841242 (A2's R-CL1629-1 entries; the test still named only the two CL-727
entries). Edited by function identity to name all five entries with their own rulings: the file 14 passed,
1 skipped on HEAD code. The drill step skipped at 03841242 was step 18's focused set, which would have run it.

**To apply (after the 05:30Z push is confirmed and Hussain's word in A2's session):** copy each `*.new` over
its file, run `tools/suite_time.py select --base <base> --run`, the two gates, `run_backup --dry-run` from the
live tree, then land through `safe_commit`.

## 14. Applied and proved (2026-12-24 ~00:20Z; Hussain "do it" at A2's terminal, 2026-12-23 ~23:37Z)

Applied the `*.new` bytes (rebuilt from fd7c4545: identical) and landed them at 2a24301e. Two more found on the way:
`tests/test_cl1629_ack_private_id.py`'s plant also pinned the digest form (edited by function identity), and the
CL-1129 gate could not rerun since O2 (its `live_value` read `env={}`, so 0 values; now read as the build reads
it). `run_backup --dry-run` with this code: repo 361 outgoing PASS, vault 85 outgoing PASS. Gates, `--fresh
20261224`: `mc_r_cl1629_1_ack` PASS (`artifacts/R-CL1638/gate_r_cl1629_1_after.json`), `mc_cl1129_private_id_guard`
PASS, wrong_hash 0, leaks 0 (`artifacts/R-CL1638/gate_cl1129_after.json`); neither record carries a digest prefix
of the value (checked by a prefix search, not printed). Focused: 185 collected, 182 passed, 2 skipped, 1 failed
(the CL-1629 plant, then fixed); the four private-id test files after: 40 collected, 38 passed, 2 skipped.

**The tracked prefixes left in place, and why:** six files carry a digest prefix (two `artifacts/` records,
append-only by S6; three research notes and data files; one fault draft). History holds every one, so masking
them forward changes nothing a reader of the remote can recover, and would re-owe V1 on the notes. Not rewritten.
