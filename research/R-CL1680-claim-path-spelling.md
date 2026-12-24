# R-CL1680 — a claim on a vault file guards it only under the commit route's spelling

F91-SESSION-ACCOUNTABILITY / CL-1680 (K05), session A12, worktree wt-A12, 2026-12-24. Logged through the door
by session A11 (draft `research/data/R-F247-vault-spelling/draft.json`, repro `.../repro.txt`).

## 1. Route (R4)

**The claim:** `adaptive_apex/governance/fold_claims.py` `norm_path` canonicalises only slashes and `./`:

    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p

so `C:/Users/info/Documents/AMOS-vault/05-build/open-items.md`, `vault:05-build/open-items.md` and
`05-build/open-items.md` are three units. `adaptive_apex/governance/safe_commit.py` asks
`FCL.check_commit(st, session, p, touched, new)` with `p` relative to `--repo`, so only the relative spelling
is ever checked.

1. Our own cached data: A11's repro (`repro.txt`) shows `overlap` returning `set()` for every pair and
   `check_commit` refusing only under the relative spelling. Re-measured here (s9).
2. The failing thing's own docstring: the module docstring says *"a unit is a repo-relative path (the whole
   file)"*. A vault path is not repo-relative, and nothing says what a vault claim is spelled as.
3. Provenance and scope: `tools/fold_clusters.py` `SHARED_WRITES` spells the register `vault:05-build/open-items.md`
   itself, so the estate's own table uses a spelling the commit route never checks.
4. Consumers: `check_commit` (commit route), `overlap` (claim decision, `reserved_by_waiting`), `holdings_on`,
   `handoff_check.attribute_diff`. All key on `norm_path`.

**The step that answered:** step 1, confirmed by step 4. The claim survives.

## 2. Check what exists (drill step 3)

* `tools/capability_inventory.py --check norm_path` / `--check vault_root`: the one vault-root resolver is
  `adaptive_apex/governance/vault_path.py` `vault_root` (`AMOS_VAULT`, else `~/Documents/AMOS-vault`). It is
  reused here; no second resolver is built.
* No canonicaliser for claim paths exists other than `norm_path`; `canonical_units` (CL-640) canonicalises the
  NAME part, never the path.

## 3. Differential (drill step 4)

* **(a) The canonical key is missing (K05).** One file has several keys; the fold and the commit check compare
  keys. Fix: one key per file.
* **(b) The commit route asks with the wrong spelling.** If `safe_commit --repo <vault>` asked with the
  absolute or `vault:` spelling, the relative claims (84 of 95 register rows, 292 of 315 vault units) would go
  unguarded instead.
* **Evidence that separates them:** the majority spelling on the ledger (relative) and the commit route agree;
  the minority spellings are the odd ones out. Making the route ask under all spellings would still leave
  `overlap` (the CLAIM decision) blind between two claimants. Only (a) closes both routes. (a) it is.

## 4. Gap (R3)

* **What is missing:** one key per claimed file whatever it was typed as; and a refusal, at claim time, of a
  spelling no commit is checked under.
* **What the system does today without it:** grants a claim under the absolute or `vault:` spelling beside a
  peer's relative claim, lets a peer's vault commit through under the holder's nose, and tells the claimant
  nothing.

## 5. Classification (drill step 6)

* No money, venue order, universe, compliance, §51/§46.3 amendment or external send.
* No append-only rewrite: the claims ledger is not rewritten; old rows are READ under the new key at fold.
* No new number in a decision path. **Not parked.**

## 6. Pre-mortem (drill step 7)

1. **A repo path changes key and a claim stops matching.** → Measured: 0 of 4,047 repo-relative paths on the
   live ledger change key (s9); the twin pins it.
2. **The vault moves (`AMOS_VAULT` set) and old absolute rows name the old root.** → The default home vault is
   always one of the roots read; a third location is left absolute and is refused at claim time going forward.
   Stated limit: a historic row naming a third root stays its own unit.
3. **A junction, 8.3 short name or a symlinked vault spells the same file another way.** → Lexical matching
   cannot see it (s7, the source that argues the other way). It is refused at claim time as absolute, never
   granted silently. Stated limit.
4. **A relative vault path collides with a repo path of the same name.** → The repo carries no `0N-*` top-level
   directory (`git ls-files | grep ^05-build/` = 0). If one were added, the collision errs on the safe side
   (one claim guards both).
5. **Case: `05-BUILD/...` typed.** → Only the ROOT is compared case-folded; the vault-relative part is git's
   and case-sensitive, so it is kept as typed (the commit route's path is git's).

## 7. Research, graded (drill step 8)

Read in full by a research leg on 2026-12-24 (six primary texts, each the vendor's or standards body's own).
**Grade note:** addendum 411's A means peer-reviewed and replicated, and none of these is. Each is a
**primary specification**, graded A as the estate grades primary documentation (sells nothing): it settles what the tool does, not a measured effect.

| Grade | Source | Read from | What it settles here | Scope |
|---|---|---|---|---|
| A | Python `os.path` docs | https://docs.python.org/3/library/os.path.html | `normcase` *"On Windows, convert all characters in the pathname to lowercase"*, so it would fold git's case-sensitive tail as well. This is why only the ROOT is case-folded here. `realpath` *"will also resolve MS-DOS (also called 8.3) style names"*, and *"Symbolic links and junctions are now resolved on Windows"* | `realpath` needs the path on disk. A claim may name a file that does not exist yet (a new test), so it cannot be the key |
| A | Python `pathlib` docs | https://docs.python.org/3/library/pathlib.html | *"a naïve approach would make PurePosixPath('foo/../bar') equivalent to PurePosixPath('bar'), which is wrong if foo is a symbolic link"*. So `..` is not collapsed here | pure paths never touch the disk |
| A | git-config `core.ignoreCase` | https://git-scm.com/docs/git-config | git *"will assume it is really the same file, and continue to remember it as 'Makefile'"*. The stored case is git's, so the repo/vault-relative part keeps its case | silent on pathspec matching |
| A | Microsoft Learn, *Case Sensitivity* | https://learn.microsoft.com/en-us/windows/wsl/case-sensitivity | *"you can assign an attribute flag to make a directory case sensitive"*. Case-folding the root assumes the root's directories are case-insensitive (true of `~/Documents` by default) | WSL-oriented page |
| A | (argues the other way; primary documentation, sells nothing) CWE-41, *Improper Resolution of Path Equivalence* | https://cwe.mitre.org/data/definitions/41.html | one object has many names: 8.3, trailing dot or space, multiple slashes. *"The associated manipulations are intended to generate multiple names for the same object"*. A string map covers only the spellings it enumerates | written about attacker input. Its mitigation is still to canonicalise *"before being validated"* |
| A | (argues the other way; primary documentation, sells nothing) CWE-59, *Link Following* | https://cwe.mitre.org/data/definitions/59.html | hard links and junctions (CWE-65, CWE-1386) give one file names that no string rule joins | the estate's live stores are reached through junctions (S16-S17) |

**What it changed:**
* Only the known roots are mapped, and only the root is case-folded.
* Any absolute spelling left over is REFUSED at claim time, never granted (CWE-41's mitigation: validate after
  canonicalising).
* A junction, an 8.3 name, a trailing dot, or a doubled slash inside the relative tail stays its own key.
  That is the stated limit: none occurs on the live ledger (s9).

## 8. Reconciliation (drill step 9)

* **Code:** three spellings are three units; the commit route checks one.
* **Vault/ledger:** `SHARED_WRITES` (the fold table) spells the register `vault:`; CL-678 and the claim route
  exist to stop exactly the lost-row race on the register. The intent is one guard per file.
* **Research:** lexical canonicalisation is sound for the spellings it knows and blind to aliases it does not
  (s7); the honest design maps the known roots and refuses the rest.
* **Where they disagree, and why:** the code lacks what the vault intended — an **unbuilt intent** (the
  `vault:` spelling was written into the table without the canonicaliser learning it).

## 9. Own measurement (drill step 10)

Measured on this tree with `py -3.14 research/cl1680/measure_cl1680.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`,
read-only; output `research/cl1680/measure_2026-12-24.json`. Derived from data, the store is
`data/governance/fold_claims/claims.jsonl` (6,875 rows, 4,049 distinct paths):

* **Paths whose key changes: two** — the absolute register spelling (18 units) and `vault:` (5 units), both to
  `05-build/open-items.md`.
* **Repo-relative paths whose key changes: none.**
* **Absolute after the fix:** `C:/t/none` (2 units, a test residue) — would now be refused at claim time.
* **Active vault holdings right now: none**, so the change re-keys no live holding.
* Plants on HEAD 176680d61: 8 RED, 4 green (`research/cl1680/plants_on_head_176680d61.txt`).

## 10. Simulation (drill step 13)

**Simulation leg (planted run):** tests/test_cl1680_claim_path_spelling.py

* **Not run.** No figure, threshold or policy moves: one string key replaces three. The plant/twin pair and the
  ledger measurement (s9) stand in.

## 11. Break-test (drill step 14)

* **Reused holdout / hindsight labels / small N per cell / uncounted trials / cost differences:** none; no
  statistic is read.
* **A settled ruling it re-opens:** none. CL-437 (proven append records never collide) and CL-640 (the name key)
  are unchanged; the path key composes with both.
* **An existing module it duplicates:** none. The vault root comes from `vault_path` (s2).

**Agreement:** the code, the vault's intent and the research agree on one key per known root and a refusal for
the rest. They disagree only on aliases (junctions, short names), which lexical keys cannot see — stated as the
limit and refused at claim time rather than resolved.

## Contract (step 11)

`fix_loop.py take CL-1680` REFUSED (*"CL-1680 is not a live row in the queue (state absent); only the checker
opens rows"*), so the contract is written here and scored by hand at the close:
- **Goes quiet:** nothing alarms today. A second session's claim on the register under any of the three
  spellings now WAITS on the first, and a peer's `safe_commit --repo <vault>` of the register is refused while
  it is held under any spelling. By 2026-12-26.
- **Must NOT move:** every repo-relative unit's key (0 of 4,047 change, s9); CL-437 and CL-640 behaviour
  (their tests); `SHARED_WRITES` and the dispatcher's `vault:` filter (untouched).

## 12. Build (drill step 17), 2026-12-24, session A12

* `fold_claims.norm_path`: the `vault:` prefix and an absolute path under a vault root map to the
  vault-relative spelling; roots from `vault_path.vault_root` and `default_vault`, compared case-folded, cached
  on the `AMOS_VAULT` value. New helpers `VAULT_PREFIX`, `_is_absolute`, `_vault_prefixes`.
* `fold_claims.validate_units`: an absolute path left absolute is REFUSED at claim time with the reason.
* **What it does that the check does not require:** the refusal of an unguarding absolute spelling (repo or
  unknown root) — the check asked only that the three register spellings agree; this stops the next spelling
  from being granted to guard nothing, and it re-keys every historic row at fold, not only new claims.

## 13. Prove (drill step 18), 2026-12-24, session A12

* Plants on HEAD 176680d61: 8 RED, 4 green (`research/cl1680/plants_on_head_176680d61.txt`); after the fix
  12/12.
* Every test file that imports the claims or the commit route (69 files): 1,188 collected, 1,188 passed.
* The focused set (`tools/suite_time.py focused`, 8 files plus the plants): 270 collected, 270 passed (`research/cl1680/focused_after.txt`).
* `fix_loop.py prove` is not run: the row is not a live fix-loop row (s Contract).
