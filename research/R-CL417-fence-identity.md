# R-CL417 — the write fence reads its allowed roots by spelling (F22, CL-417)

Session adaptive-apex-oneclick-prod-f7, 2026-10-28. Row logged by prod-18 on 2026-10-27 (F106 / CL-411 fold); handed in F22-HARNESS-HYGIENE, its one open row.

## 0. The question, in plain terms

`adaptive_apex/research/write_fence.py` (CL-85) is an ALLOWLIST: while armed, a Python-level write outside its allowed roots is refused. It decides by the written path's SPELLING after `abspath` and `realpath` of the parent. `adaptive_apex/governance/suite_store_guard.py` (CL-378, a DENYLIST over the live stores) decides by spelling first and then, since CL-392, by the IDENTITY of the folders a write passes through. So the two owners of "is this the same folder" disagree (R4 clause (a): the contradiction is the finding), and every sealed hermetic run fails `tests/test_suite_store_guard.py` `test_plant_a_store_reached_by_another_spelling_is_refused` with the fence's refusal instead of the store guard's.

**The gap (R3, named before the build):** the fence has no reading of path identity at all. Today, a write through any spelling Windows routes via the SMB redirector to a folder INSIDE a root is refused and recorded as a lead, a permanent false red, and no write escapes (fail-closed).

## 1. Sources, graded

| Grade | Source | What it says (quoted or read) | Used for |
|---|---|---|---|
| A | Microsoft, "File path formats on Windows systems" (.NET docs; quoted in `research/R-CL392-store-guard-spelling.md` §1) | "Ways to refer to the same file": `c:\temp\test-file.txt`, `\\127.0.0.1\c$\temp\test-file.txt`, `\\LOCALHOST\c$\temp\test-file.txt`, `\\.\UNC\LOCALHOST\c$\temp\test-file.txt` ... | one folder has many spellings, so a spelling comparison is incomplete by construction |
| A | Microsoft, `GetFinalPathNameByHandle` (Win32 API docs) | volume GUID paths "are not created for network shares"; the DOS name of a handle opened through the redirector is `\\?\UNC\server\share\...` | why `realpath` (which calls it) cannot turn an admin-share spelling into the drive spelling: the handle IS a redirector handle |
| A | Linux kernel, "Landlock LSM: kernel documentation" (normative) | "All access rights are tied to an inode and what can be accessed through it"; rights "are checked and tied to file descriptors at open time" | precedent: a filesystem ALLOWLIST is decided by object identity of the hierarchy, not by the path string |
| A | MITRE CWE-41 "Improper Resolution of Path Equivalence" with children CWE-42 (trailing dot) and CWE-58 (8.3); CWE-40 (UNC share) | an access decision on one spelling that misses an equivalent spelling is a named weakness class | the class this row is in, on the allowlist side (here the miss is fail-closed) |
| A | PEP 578 (normative) | audit hooks are "not a sandbox" | the fence stays a tripwire; a race is a LIMIT, not a defect of this fold |
| A | Python docs, `os.path.samefile`: compares `st_dev` and `st_ino` | Windows: volume serial and file index | the identity reading both owners share |
| B (no seller; CPython core developers in tracker threads) | bpo-33935 (samefile with `st_ino` 0), bpo-40095 (ReFS id mismatch), python-list 2020-08 (`st_ino` changing per call on a mapped network drive) | "The OS allows the file ID to be 0 if the filesystem doesn't support file IDs"; stat on Windows "is just an approximation" | **COUNTER-SOURCE**: identity is not reliable on every file system |
| A | Tsafrir, Hertz, Wagner, Da Silva, "Portably solving file TOCTTOU races with hardness amplification" (FAST 2008, best paper; ACM TOS 4(3)) | the name-to-object mapping "is mutable by design, and might therefore change between a status check and a subsequent operation" | **COUNTER-SOURCE**: any check-then-open, by name or by identity, is racy |

**Reconciling the counter-sources.** An unstable or zero `st_ino` can only make an identity match FAIL, which keeps today's refusal: the safe direction for an allowlist. The danger is a false MATCH, which an unreliable id could produce in principle. So the design must not rest on one identity comparison alone (§3: the matched folder is RE-SPELT in the root's own local spelling and that spelling is re-read by the ordinary rule, junctions resolved locally). The TOCTTOU source argues that no user-level check is a boundary. PEP 578 already says so, and the fence's docstring carries it, so this is a LIMIT and not a new defect.

**What each source leg contributes.** The code (`write_fence._norm`, `suite_store_guard._by_identity`) shows the disagreement. The vault row says what was intended: one notion of one file. The research says identity is how allowlists are done (Landlock) and where identity fails (the trackers).

## 2. Own measurement (D, derived from data on this machine)

Measured 2026-10-28, scratch probes in the session scratchpad. One folder `C:\t\p417\fx` and the fence (HEAD 167fdb40 of the module) armed on its drive spelling:

| Spelling | `samefile` with the root | fence at HEAD |
|---|---|---|
| drive, `\\?\C:\`, `\\.\C:\`, volume GUID, `subst` drive | True | WROTE |
| `\\localhost\c$`, `\\LOCALHOST\C$`, `\\127.0.0.1\c$`, `\\[::1]\c$`, `\\<machine>\c$` | True | **REFUSED** |
| `\\?\UNC\localhost\c$`, `\\?\GLOBALROOT\Device\Mup\localhost\c$` | True | **REFUSED** |
| a drive mapped by `net use` onto `\\localhost\c$` | True | **REFUSED** |

Seven of thirteen spellings of one folder are refused, and every refused one is routed through the SMB redirector (`realpath` returns it as `\\host\share\...`). Over the admin share, `realpath` DOES resolve a junction server-side (`\\localhost\c$\...\fx\j` gives `\\localhost\c$\...\live`), and `lstat` reports the reparse point. A junction inside the root onto a folder outside it is refused in every spelling, correctly, and must stay refused.

## 3. Design candidates, and the rule fixed BEFORE measuring

- **OLD**: the module at 167fdb40 (HEAD). Spelling only.
- **ADMIN** (the narrow alternative): translate `\\<any host>\X$\rest` to `X:\rest` when `samefile` confirms the two folders are one, then the ordinary rule. Covers the measured spellings. It cannot cover a NAMED share, and it is a second notion of identity beside the store guard's.
- **NEW** (proposed): keep the spelling test first, unchanged. A write the spellings place outside every root is then read by identity. Walk up from the write's `realpath`-resolved folder until a folder's `(st_dev, st_ino)` (nonzero) is a root's. RE-SPELL the target as that root's own spelling plus the walked tail. Require the re-spelt folder to have the same identity as the write's folder. Then re-read the re-spelt path through `_norm` and `_inside` exactly as a plain write is read. A junction on the tail is therefore resolved by the local file system, and a write landing outside is still refused. It is counted under `identity`. This is the store guard's mechanism (CL-392), so the two owners read one folder the same way. The re-spell-and-re-read step is the second, independent confirmation the counter-source requires.
- **BLIND** (the trap): NEW without the re-spell-and-re-read step, walking from the LEXICAL folder (abspath only). It must be shown to let a write out, or the step is not shown to matter.

**Pre-registered rule (fixed 2026-10-28, before the gate's first run).** On fixed seeds 20261028 and 7 plus one fresh seed, NEW is adopted if and only if all of the following hold:
- I1: NEW allows no write whose truth is OUTSIDE.
- I2: NEW allows every redirector-routed write whose truth is INSIDE.
- I3: OLD refuses at least one of them, so the fault reproduces.
- I4: NEW refuses nothing OLD allowed inside.
- I5: BLIND lets at least one write out.
- I6: on every draw whose path crosses no junction and whose truth is not NONE, NEW's "inside" equals the store guard's "under the root".

ADMIN is adopted instead only if NEW fails I1 and ADMIN does not. Where NEW and ADMIN tie on every measured count, NEW stands. This tie rule is stated now, before measuring: the row's defect is the two owners disagreeing, NEW is the store guard's own reading, and ADMIN would be a third. Truth comes from Windows itself: the same spelling is opened with no fence in a twin folder, and the file created is found by a literal listing that does not follow junctions. A NONE truth (the open failed) is excluded from every rate.

## 4. Results

`scripts/mc_cl417_fence_identity.py`, fixed seeds 20261028 and 7 and the fresh seed 91827, 300 draws each (900; 812 with a truth: 496 INSIDE, 316 OUTSIDE, 88 NONE). Recorded under the gate's folder in `artifacts/`, dated 2026-10-28.

| Fence | escapes (allowed, landed outside) | false refusals (refused, landed inside) |
|---|---|---|
| OLD (167fdb40) | 0 | **349** (every redirector form, and every root armed in its share spelling) |
| NEW | **0** | **0** |
| ADMIN | 0 | 69 (every one a root armed in its share spelling: the translation runs on the target, never the root) |
| BLIND | **146** (a junction inside the root onto `other`, by every spelling; and `root.` read as `root` by the lexical walk) | 0 |

Of 361 redirector-routed writes landing inside, OLD refused 318, ADMIN 38, NEW 0. On all 593 draws that cross no junction, NEW's reading equals `suite_store_guard`'s (I6). NEW refused nothing OLD allowed (I4). Verdict GREEN, 6 of 6 invariants. **By the rule fixed in §3, NEW is adopted.** ADMIN does not tie: it loses on false refusals, and it would have been a third notion of identity.

## 5. Break test (each tried against NEW)

1. **A false identity match (the counter-source).** NEW's first form trusted ONE `(st_dev, st_ino)` comparison plus the re-read. The unit twin `test_twin_an_identity_match_alone_does_not_open_the_fence` made every folder report one id, and then made the live SIBLING report the root's id. Both let the live write OUT, because with an empty tail the re-read just places the name under the root. Fixed by `_same_place`: the matched folder must carry the root's NAME, and its parent must have the root's parent's identity, which must differ from its own. A false match now needs a same-named folder under a parent of the same id, which is the root itself. All three collisions (constant, sibling, same-named folder elsewhere) are refused. The first full gate run (GREEN) was on the pre-fix form; it is superseded, and the recorded run is on the final code. Trials counted: two designs of NEW, one gate run each, both reported here.
2. **A junction on the way out.** A junction inside the root onto a live folder, reached through the share. Over SMB `realpath` resolves it server-side, and the re-read resolves it locally besides. Refused in every spelling (gate, `root\jout`; unit twin). BLIND, without the re-spell-and-re-read step, let 146 such writes out.
3. **`root.`, a different folder Win32 alone can name.** Literal prefixed spellings not in normal form skip identity entirely (`_exact`). Refused (gate).
4. **Cost.** The identity reading runs only for a write the spelling test has already refused, so a write the fence allowed before costs the same as before. A refused write costs a few `stat` calls (about 4 us each, per R-CL392 §2).
5. **The checklist.** No holdout or labels are involved: truth is Windows' own placement of the file, read after the fact on a twin folder. Small N per cell: the thinnest drawn cell with a false refusal under OLD has 3 draws, and the claims rest on the totals (361 redirector-inside, 593 compared). No cost model and no ruling is touched. Duplicate module: the identity reading restates six lines of `suite_store_guard._identity` rather than importing it, because importing it would load pytest and an autouse fixture into every harness that arms the fence. The two owners now share one SEMANTICS (I6, measured), which is what the row asked for.

## 6. Known gaps (each a LIMIT)

- A NAMED share whose name differs from the root folder's (`\\host\myshare` onto `C:\t\fx`) is refused, fail-closed: `_same_place` requires the root's name. It is unmeasured here, because creating a share needs elevation and this session is not elevated.
- A HARD-LINKED FILE inside a root whose other name is outside: the fence decides by folder, so a write to the inside name changes the outside file. Pre-existing, unchanged by this fold, and the estate makes no hard links.
- A file system reporting no file id (`st_ino` 0) gets no identity reading: the write is refused as before.
- The fence remains a tripwire on Python-level writes (PEP 578); a junction swapped in between the check and the open (TOCTTOU) is not caught, as for every name-based check.

**Agreement:** the three legs agree. The A sources say one folder has many spellings and that an allowlist is decided by object identity (Landlock). The D probes show 7 of 13 spellings of one folder refused, all of them through the redirector and all sharing one identity. The simulation (900 drawn worlds against Windows' own answer) shows the pre-fold fence falsely refusing 349 writes, NEW refusing none and letting none out, and NEW agreeing with the store guard on every junction-free draw. They disagree on one point, which is the counter-source's: identity is not trustworthy on its own. That is why NEW confirms every match by the folder's name and its parent's identity before re-reading the path by spelling.
