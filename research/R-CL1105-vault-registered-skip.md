# R-CL1105: the vault's nightly push refused by G4 on the CL-1073 false positive; the registered-id skip read a table the vault lacks (F104 / CL-1105)

Session A11, worktree wt-A11, 2026-12-08. Re-handed from A6 by amos-assistant. Claim F104-NO-BACKUP at 2cdaf73b
(synced to 745ca440 before building). RULED, not ruling-held: Hussain, 2026-12-08, verbatim, *"this same issue we
fixed it before but i guess you didnt do it for the vault. give it to a free builder to do it"*, recorded by
amos-assistant as option (a): extend R-CL1073-2's registered-id skip to the vault target, reading the cluster keys
from the CODE repo's committed `tools/fold_clusters.py` at the head being pushed for the repo; not option (b), a
one-off CL-727 acknowledgement. So no four steps: this note carries the drill's sections for a ruled build.

## Route (R4)

**The claim, file and quote.** `data/governance/backup/runs.jsonl` (live tree): the vault is refused on every night
stamped 2026-12-05 to 2026-12-08 (four rows; the repo pushes on each), `refusals.vault`: *"G4 secret pattern added in the outgoing range: ['assignment'] in
['05-build/open-items.md'] at commits ['3b9b28633c', '814fc0716c']"* (the 12-08 row; the 12-06 and 12-07 rows name
814fc0716c alone).

- **Step 2, the owner's docstring.** `adaptive_apex/governance/backup.py` `registered_ids`: *"Read from the HEAD
  BEING PUSHED, so a skipped value is one that same push publishes, in the clear, as a public identifier"* and
  *"Fails CLOSED: a table that cannot be read, or parsed, is the empty set, and nothing is skipped."* `guard` called
  it as `registered_ids(repo, lh)`, with `repo` the repository being pushed.
- **Step 3, the provenance and its scope.** R-CL1073-2 (research/R-CL1073-g4-refusal-silent.md) was scoped to the
  repo's hit (`tests/test_cl986_record_claim_not_alone.py`); the vault was never in its plants.
- **Step 5, the store.** Answered: the vault has no `tools/fold_clusters.py`, so `git show <lh>:tools/fold_clusters.py`
  fails, the set is empty, and the vault's own register row for CL-1073 (which quotes the test constant assigned a
  cluster key) refuses. Measured on this tree: with `registry=None` the live vault guard reads G4 (below).
- **Answered at step 5.** Defect survives: the mechanism is correct for the repo and structurally empty for the vault.

## Differential

1. **The skip's table is read from the wrong repository for the vault** (locus `backup.py::guard`). Evidence for: the
   vault has no table; the refusal names exactly the CL-1073 row's commits.
2. **The vault row holds a real secret.** Evidence against: the two hits' value hashes equal sha256 of a cluster key
   in the code repo's committed CLUSTERS (measured below: both skipped by `registered_id`, by exact hash).
3. **The rule's regex is too wide** (CL-727's option 3). Rejected by ruling (CL-727, addendum 1225) and not re-opened.

Separating evidence: (1) predicts the hits' hashes are registered ids in the code repo's table; they are.

## Gap

Missing: a way for a target without its own cluster table to name where its registered ids come from. Today, in its
absence, every vault night carrying a register row that quotes an estate id refuses the whole vault push, and the
off-site vault copy falls behind (54 commits on 2026-12-08).

## Classification

Inside the delegation interval: no money, venue order, universe, compliance, amendment, append-only rewrite or new
number. The push itself is the nightly's existing outward act, unchanged. Ruled by Hussain (option (a)).

## Pre-mortem

Assume this fails in a month: (i) the repo target's ref is renamed and the vault silently loses its registry; it then
fails CLOSED (refuses), which the CL-1073 told-path already alarms. (ii) The repo's own push is refused the same night,
so the table the vault reads is the local ref, not yet public; a cluster key is an estate identifier, not a secret,
and the ruling names *"the head being pushed for the repo"*, so this is accepted and stated. (iii) A third target
added later inherits the code registry by default; it is still exact-hash, assignment-only, and fails closed.

## Research

No new external search: the ruling settles the design, and R-CL1073-2's graded sources, read in full text there
(research/R-CL1073-g4-refusal-silent.md section 2, S1-S3), are carried with their quotes, not re-read.

| Grade | Source | Quote (verbatim, as read in R-CL1073 section 2) | Bears on this build |
|---|---|---|---|
| A | Basak, Cox, Reaves, Williams, "A Comparative Study of Software Secrets Reporting by Secret Detection Tools", ESEM 2023, arXiv:2307.00714 (https://arxiv.org/html/2307.00714v1) | *"false positives are due to employing generic regular expressions and ineffective entropy calculation."* | The vault's hit is the generic-assignment rule's false positive; the cure is an exact list, not a looser rule. |
| A | Meli, McNiece, Reaves, "How Bad Can It Git? Characterizing Secret Leakage in Public GitHub Repositories", NDSS 2019 (https://ndss-symposium.org/wp-content/uploads/2019/02/ndss2019_04B-3_Meli_paper.pdf) | *"strings detected by these methods are not guaranteed to be secret."* | Argues for filtering; its filters assume a random secret, so a shape filter stays rejected (CL-727 option 3). |
| B | Yelp, detect-secrets README (https://github.com/Yelp/detect-secrets); Yelp sells no scanner, a maintainer describing its own open-source tool | *"This is not meant to be a sure-fire solution to prevent secrets from entering the codebase."* | Argues the other way: any skip is a hole; kept to exact hashes of published ids, failing closed. |

**Simulation leg (planted run):** tests/test_cl1105_vault_registered_skip.py

## Reconciliation

Code (what runs): `guard` read ids from the pushed repository only. Vault (what was ruled): CL-1073's row, and now
Hussain's 2026-12-08 ruling, intend the skip for every nightly target. Research: unchanged. They disagreed because of
an **unbuilt intent**: R-CL1073-2 was built and tested on the repo alone.

## Measurement (measured on this tree)

`scripts/run_backup.py --dry-run --no-copy` from wt-A11 against the live estate, 2026-12-08: *"repo: 1 outgoing,
PASS"*, *"vault: 54 outgoing, PASS"*. The same guard called directly: with `registry=code_registry(ts, "vault")` =
(the live tree, `refs/heads/m14/kc4-spa-and-library-backtesting`): ok, acknowledged
`3b9b28633c 05-build/open-items.md:1668 registered_id` and `814fc0716c 05-build/open-items.md:1668 registered_id`;
with `registry=None` (HEAD's behaviour): `['G4']`, nothing acknowledged.

## Simulation

None: no figure, threshold or policy moves. The skip's rule (assignment kind, exact sha256, fail closed) is
CL-1073's, unchanged; only where the table is read from is new.

## Plants

`tests/test_cl1105_vault_registered_skip.py`: plant
`test_plant_a_registered_key_in_the_vault_is_skipped_by_the_code_repos_table` (RED on HEAD 2cdaf73b: `guard` takes
no `registry`), twin `test_twin_without_a_registry_the_vault_still_fails_closed` (GREEN on HEAD and after). 8 of 9 RED
on HEAD, 9 of 9 GREEN after.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply (no figure).
- A settled ruling it re-opens: none. CL-727 option 3 (shape/entropy) stays rejected; option (b) not taken.
- An existing module it duplicates: none; it reuses `registered_ids` and `registered_by` unchanged.

## What the mechanism does that the check does not require (R3)

Any target may name its registry; a missing repo, ref or table each skips nothing (three plants); the table is read
at the committed head, never the working copy (a plant); a private key is never skipped by registration (a plant);
the nightly records each skip with `by: registered_id` and no value.

**Agreement:** the code (`registry=None` refuses, the code registry passes), the store (the three refused nights name
the same commits the measurement skips) and the ruling (option (a)) agree. No leg disagrees.

### Break test F104-NO-BACKUP#1
- attack the check's own claim :: `tests/test_cl1105_vault_registered_skip.py::test_an_unregistered_cluster_shaped_value_still_refuses` and `::test_an_unreadable_registry_fails_closed` (three ways the registry can be absent: each still refuses)
- include files I did not write :: the live vault's own commits 3b9b28633c and 814fc0716c, read by `scripts/run_backup.py --dry-run --no-copy` (2026-12-08: vault 54 outgoing, PASS; both skipped by registered_id)
- vary the world size :: one planted commit in `tests/test_cl1105_vault_registered_skip.py` against the live vault's 54-commit outgoing range in `scripts/run_backup.py --dry-run --no-copy`; the same two hits, no others
- try the obvious fix and show it is wrong :: option (b), an exact acknowledgement in `adaptive_apex/governance/backup.py` ACKNOWLEDGED, cures only these two commits and refuses again on the next register row that quotes an estate id; a shape filter stays rejected (`research/R-CL1073-g4-refusal-silent.md` section 2, S2)
- run it where I did not write the tests :: the live estate, `scripts/run_backup.py --dry-run --no-copy` from wt-A11 against the live tree and live vault
- reproduce on the unchanged code first :: 2cdaf73b: 8 of 9 tests RED; the live vault guard with `registry=None` reads G4 (section Measurement)
- walk it on the AST, not on a string :: `adaptive_apex/governance/cluster_numbers.py:33` `cluster_keys` reads CLUSTERS by ast; a key in a comment or string elsewhere in the table registers nothing

### Break test F104-NO-BACKUP#2
Registered by mistake (a probe of the tool's claim-length check, 2026-12-08); a duplicate of #1 with no claim of its own.
- attack the check's own claim :: NOT PERFORMED
- include files I did not write :: NOT PERFORMED
- vary the world size :: NOT PERFORMED
- try the obvious fix and show it is wrong :: NOT PERFORMED
- run it where I did not write the tests :: NOT PERFORMED
- reproduce on the unchanged code first :: NOT PERFORMED
- walk it on the AST, not on a string :: NOT PERFORMED
