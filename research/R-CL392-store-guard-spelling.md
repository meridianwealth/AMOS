# R-CL392 — the suite's live-store guard reads a store by its spelling (F22, CL-392)

Session adaptive-apex-oneclick-prod-2f, 2026-10-26. Logged by this session while building CL-391 (addendum 880, `research/R-CL391-fence-long-path.md` §6); the door assigned it to F22's owner, this session. prod-18, the guard's author, confirmed it holds no claim on the file.

## 0. The question, in plain terms

`adaptive_apex/governance/suite_store_guard.py` (CL-378) refuses a test's write into a live store under `data/` or `artifacts/`. It decides by comparing the written path's SPELLING with two spellings of each root (lexical and `realpath`). Windows has more spellings than two for one folder: an 8.3 short name (`C:\dev\ADAPTI~1\...`), an administrative share (`\\localhost\C$\...`, `\\?\UNC\localhost\C$\...`, by any name of the machine), and a junction placed anywhere else. Each reached a live store unrefused. Its long-path strip also read `\\?\UNC\...` as a relative `UNC\...` path, and `\\?\...\data.` (a different folder) as `data`.

## 1. Sources, graded

| Grade | Source | What it says, read here (quoted) | Used for |
|---|---|---|---|
| A | Microsoft, "File path formats on Windows systems" (.NET docs, read 2026-10-26) | its example "Ways to refer to the same file" lists `c:\temp\test-file.txt`, `\\127.0.0.1\c$\temp\test-file.txt`, `\\LOCALHOST\c$\temp\test-file.txt`, `\\.\c:\temp\test-file.txt`, `\\?\c:\temp\test-file.txt` and `\\.\UNC\LOCALHOST\c$\temp\test-file.txt` as one file; "Unless the path starts exactly with `\\?\` ... it is normalized" | one file has many spellings; a spelling comparison cannot be complete |
| A | Microsoft, "Naming Files, Paths, and Namespaces" (Win32 docs) | "the "\\?\" prefix ... tells the Windows APIs to disable all string parsing"; "Windows may also create a short 8.3 form of the name" | the long-path prefix is literal; short names exist where the volume makes them |
| B | CPython `os.stat` on Windows: `st_dev` is the volume serial number and `st_ino` the file index | measured in §2 on every spelling | identity is the one reading every spelling shares |
| D | this session's probes (§2) and the gate `scripts/mc_cl392_store_guard_spelling.py` (§3) | Windows' own answer | the oracle |

**COUNTER-SOURCE.** The guard's own docstring chose two spellings and "no per-open `realpath`" for COST: the hook runs on every write in the suite. That is a real constraint, carried as a measured requirement (§4), not dismissed. And `realpath` is not enough on its own: measured, it resolves an 8.3 name but returns an admin-share spelling unchanged (`\\localhost\C$\...` stays UNC), so a `realpath` fix would have left the admin shares open.

## 2. Own measurement (D)

On this machine (8.3 names enabled on C:, `dir /x` shows `ADAPTI~1`):

| Spelling of the live `data/` | `os.stat` identity | `realpath` | the guard at HEAD |
|---|---|---|---|
| plain | (5496654831156878170, 562949953661577) | itself | guarded |
| 8.3 short | same | the long path | NOT guarded |
| `\\?\` + plain | same | — | guarded (strip) |
| `\\localhost\C$\...`, `\\127.0.0.1\C$\...`, `\\<machine>\C$\...` | same | stays UNC | NOT guarded |
| `\\?\UNC\localhost\C$\...` | same | stays prefixed UNC | NOT guarded; `_norm` gives `<cwd>\unc\localhost\c$\...` |
| a junction elsewhere onto `data` | same | the target | NOT guarded |

`os.stat` costs about 4 us on a cached folder.

## 3. The fix and its gate

`_guarded` keeps the lexical test first, unchanged, so every write it already refused is refused the same way. A write the spellings place outside every root is then read by identity (`_by_identity`): the identities of the roots and carve-outs that exist are read once (retried while one is missing), and the write's folder and each folder above it are compared with them. A root's identity means guarded, unless a carve-out's (`data/health`, I02's) is met first, which means not. The answer is cached per folder against the folder's own identity, so a folder later replaced by a junction is read again. A guarded write is reported under the root's own spelling, so `_exempt_match` and the bytecode and lock rules read it exactly as before. The long-path strip now follows CL-391's rule (`_unprefixed`): it strips only a drive or `UNC\` spelling already in normal form, and never yields a relative `UNC\...`.

The gate draws a folder (`data` x2, `data/health`, a free `scratch`, the literal sibling `data.`) and a spelling (plain, 8.3, a junction outside the estate, `\\?\`, `\\?\UNC\localhost\C$`, `\\localhost\C$`). It takes Windows' answer in a planted estate with no guard, then arms OLD (pre-fold `167fdb40`) and NEW, each in its own child, since the guard's state is process-wide by design. Fixed seeds 20261026 and 7, 300 draws each:

| Guard | escapes (allowed, landed in the store) | false refusals (refused, landed outside) |
|---|---|---|
| OLD | **151** (admin share 43 + 33, junction 39, 8.3 36) | 115 (every one the `data.` sibling, read as `data` by the blind strip) |
| NEW | **0** | **0** |

I1 to I4 GREEN (4 of 4). A fresh seed 58213 (900 draws in all) was also GREEN: NEW 0 and 0, OLD 222 and 182.

## 4. Break test (adversarial, each tried against NEW)

1. **`realpath` per write as the fix.** It misses every admin-share spelling (§2) and is the per-open cost the guard's author ruled out. Rejected.
2. **Cost.** On 3,000 writes outside the roots (`cost.py`, scratch), HEAD vs NEW were 274 vs 288 and 274 vs 271 us per write into a known folder, and 437 vs 472 and 451 vs 464 us for a write into a new folder. The first NEW walked every level for a new folder (+100 us); caching each ancestor's answer brought it within noise.
3. **The carve-out reached by an alias.** A junction onto `data/health` must stay I02's: the walk meets the carve-out's identity before the root's. Pinned in the twin.
4. **A cached answer gone stale.** The cache key is the folder's path, and a hit is used only when the folder's identity is unchanged; a folder replaced by a junction has the target's identity and is read again.
5. **Two copies of the guard.** The release gate loads this file as a `-p` plugin beside the tree's copy, and both share one state on `sys`. The new keys are created with `setdefault`, so a copy armed first by an older source still works, read lexically.
6. **A missing root.** A fixtures root created after arming has no identity at install. `_ids` retries it on the next identity read.

## 5. Known gaps (each a LIMIT)

- A HARD-LINKED FILE inside a store, reached through a path outside it, is a different directory entry: the folder walk sees the outside folder and allows it. Hard links to store files are not made by the estate; reading every target file's link count per write is the cost §4 rejects.
- A path whose folder does not exist cannot be read by identity; the open fails at Windows anyway.
- A genuinely remote share is stat-ed over the network on its first write; no test writes one.
- The guard remains a tripwire on Python-level writes (PEP 578), never a security boundary.

**Agreement:** the three legs agree. The A source names six spellings of one file; the probes (D) show every one sharing one identity while the guard's spellings miss four; and the gate shows the pre-fold guard letting 151 of 239 store writes through and falsely refusing 115, where the fix does neither, on three seeds.
