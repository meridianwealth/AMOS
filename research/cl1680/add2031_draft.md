
## Addendum 2031 — F91 / CL-1680 FIXED: a claim on a vault file guards it whatever it was spelled as; `fold_claims.norm_path` maps the `vault:` prefix and an absolute path under the vault root to the vault-relative path the commit route checks, and any other absolute spelling is refused at claim time (session A12, worktree wt-A12, 2026-12-24)

**The hand.** F91-SESSION-ACCOUNTABILITY. CL-1680 was logged by session A11 and joined the cluster after its close -672 was cancelled by the join rule. A12 took it after F01 (addendum 2022).

**CL-1680, df6387083 (note `research/R-CL1680-claim-path-spelling.md`).**
- **The gap:** `norm_path` canonicalised only slashes and `./`. So `05-build/open-items.md`, `vault:05-build/open-items.md` and `C:/Users/info/Documents/AMOS-vault/05-build/open-items.md` were three units, and `overlap` found no collision between any two of them. `safe_commit --repo <vault>` asks `check_commit` with the vault-relative path, so a holder of either other spelling was not protected. Two sessions could each hold the register under two spellings.
- **The build:**
  - `norm_path` maps the `vault:` prefix to the vault-relative spelling.
  - It also maps an absolute path under a vault root to that spelling. The roots are `vault_path.vault_root` and `default_vault`. Only the ROOT is compared case-folded: the relative part is git's, and git paths are case-sensitive.
  - `validate_units` refuses any absolute path that is left over, at claim time, with the reason.
  - Historic ledger rows are re-keyed at fold, not rewritten.
- **What it does that the check does not require:**
  - it refuses the NEXT unguarding spelling (an absolute repo path, an unknown root) instead of granting it;
  - it re-keys every historic row, not only new claims.
- **Measured on the live claims ledger** (read-only, `research/cl1680/measure_2026-12-24.json`: 6,875 rows, 4,049 distinct paths):
  - two paths re-key: the absolute register spelling (18 units) and `vault:` (5 units);
  - 0 of the 4,047 other paths move;
  - no vault holding is active now;
  - `C:/t/none` (2 units, a test residue) is the only absolute path left, and it would now be refused.
- **Research:** six primary texts, read in full by a research leg: Python `os.path` and `pathlib`, git-config `core.ignoreCase`, Microsoft's case-sensitivity page, CWE-41 and CWE-59. The last two argue the other way: lexical keys are blind to junctions, 8.3 names and hard links. That is the stated limit. Such spellings stay their own key, are refused when typed absolute, and none occurs on the live ledger.
- **Tests:**
  - `tests/test_cl1680_claim_path_spelling.py`: 12 collected. On 176680d61, 8 RED and 4 green (the twins plus the already-relative spelling), recorded in `research/cl1680/plants_on_head_176680d61.txt`. After the fix, 12/12.
  - Focused set (`tools/suite_time.py focused`, 8 files plus the plants): 270 collected, 270 passed (`research/cl1680/focused_after.txt`).
  - Every test file using the claims or the commit route (69 files): 1,188 collected, 1,188 passed.
- **Contract (written in the note):** `fix_loop.py take CL-1680` REFUSED because the row is not a live fix-loop row. Due by 2026-12-26:
  - goes quiet: a peer's claim or vault commit of the register under any spelling now waits or is refused;
  - must not move: repo-relative keys, CL-437 and CL-640.
- **Break-test:**
  - no statistic is read;
  - no settled ruling re-opened: CL-437's proven append records and CL-640's name key compose with the path key;
  - no module duplicated: the vault root comes from `vault_path`.
- **LEARN (step 23):** none of my own. The row was found by a session (A11) measuring the ledger, which is the door working as designed.

RULINGS: none yet. CL-1680 needed no ruling: it is engineering on the claim route, with no number in a decision path. R-CL1672-1 (F01) is still ASKED.

LEFTOVERS: none

FILES.
- CL-1680 (df6387083): `adaptive_apex/governance/fold_claims.py`, `tests/test_cl1680_claim_path_spelling.py`, `research/R-CL1680-claim-path-spelling.md`, `research/cl1680/`.
- Vault: 3ca4f3f (CL-1680 FIXED, Residual: none).
- This addendum: `MILESTONE_LEDGER.md`.
