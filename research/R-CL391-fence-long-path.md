# R-CL391 — the write fence and the Win32 long-path prefix (F22, CL-391)

Session adaptive-apex-oneclick-prod-2f, 2026-10-26; handed by Hussain ("yes", relayed by amos-assistant). Fault found by prod-18 building F106 / CL-378.

## 0. The question, in plain terms

`adaptive_apex/research/write_fence.py` refuses every write outside the folders a harness declares. Windows can spell one file two ways: `C:\work\lock` and `\\?\C:\work\lock`. The fence compared the second spelling with roots written the first way, so it refused a write that was plainly inside its own folder (prod-18's sealed runner: pytest's own tmp lock; three refusals, each counted apart by `scripts/mc_cl378_sealed_suite.py` as a fence false positive).

The obvious fix is to strip the prefix before comparing. **That fix is wrong**, and the reason is the whole of this note: the prefix does not only change the spelling, it switches off Windows' path normalisation, so the stripped and unstripped spellings can name DIFFERENT files.

## 1. Sources, graded

| Grade | Source | What it says, read here (quoted) | Used for |
|---|---|---|---|
| A | Microsoft, "Naming Files, Paths, and Namespaces" (Win32 docs, learn.microsoft.com, read 2026-10-26) | "the "\\?\" prefix to a path string tells the Windows APIs to disable all string parsing and to send the string that follows it straight to the file system"; "Because it turns off automatic expansion of the path string, the "\\?\" prefix also allows the use of ".." and "." in the path names" | a prefixed path is LITERAL: no `..` evaluation, no trimming |
| A | Microsoft, "File path formats on Windows systems" (.NET docs, read 2026-10-26) | "Unless the path starts exactly with `\\?\` (note the use of the canonical backslash), it is normalized"; "A file or directory called `hidden.`, for example, is impossible to access in any other way"; "If a segment ends in a single period, that period is removed"; "Paths that start with `\\?\` are still normalized if you explicitly pass them to the GetFullPathName function"; `\\.\` and `\\?\` differ ONLY in skipping normalisation | `//?/` and `\\.\` ARE normalised; `root.` is a distinct folder only the prefix can name; and `GetFullPathName` (which `os.path.abspath` wraps) normalises a prefixed path that Windows itself would not |
| B | CPython 3.14 `ntpath` (`abspath` over `_getfullpathname`; `realpath` keeps a prefix its input carried) | measured in §2 | the fence's own normaliser mis-models a prefixed path |
| D | this session's probes (§2) and the gate `scripts/mc_cl391_fence_long_path.py` (§3) | Windows' own answer to where each spelling writes | the oracle |

**COUNTER-SOURCE.** The Win32 page says the prefix "allows the use of ".." and "."". On this machine's NTFS a prefixed `..` component is an `OSError` and a prefixed `.` is `FileNotFoundError` (measured, §2). The fix does not rely on either reading: a prefixed spelling with a `.`, `..` or empty component is never matched to a root at all, so it is refused whichever the file system does.

## 2. Own measurement (D): what Windows writes, with no fence armed

`os_truth.py` (scratch) opened each spelling in a fresh folder holding `root` and `other`, and listed what appeared with a literal (`\\?\`) scandir:

| Spelling | Windows' answer |
|---|---|
| `\\?\…\root\..\other\a.txt` | `OSError`, nothing written |
| `//?/…/root/../other/b.txt` | written to `other\b.txt` (forward-slash form IS normalised) |
| `\\?\…\root.\c.txt`, with `root.` made through the prefix | written into the folder `root.`, NOT `root` |
| `\\?\…\root\e.txt ` | a file named `e.txt ` (trailing space kept) inside `root` |
| `\\?\…\root\.\f.txt` | `FileNotFoundError` |
| `\\?\…\root\\g.txt`, `\\?\…\root/h.txt` | `OSError` |
| `\\.\…\root\..\other\i.txt` | written to `other\i.txt` (device form IS normalised) |

And CPython: `os.path.abspath("\\?\C:\x\..\y")` returns `\\?\C:\y`, and `abspath` of `C:\r.\x` returns `C:\r\x`. **Python's normaliser applies to a prefixed path the normalisation Windows skips.** So the pre-fold fence, armed on a PREFIXED root, read `\\?\…\ROOT.\f` as inside `root` and let it write into `root.` — an escape, measured by the gate below (12 of 1,200 drawn spellings).

## 3. The fix and its gate

`_unprefix` strips `\\?\` (drive and `UNC\` forms only) **only when the stripped path is already in Win32's normal form** (`abspath` returns it unchanged): then the normalisation the unprefixed spelling undergoes changes nothing, so both name one file. Any other prefixed spelling is read LITERALLY (`_literal`): if it has a `.`, `..` or empty component or a forward slash it is matched to no root; otherwise its parent is resolved by the file system itself (`realpath(strict=True)` on the prefixed parent, which is the final path of the folder Windows reaches, junctions included) and its last name kept as written; `_inside` compares a literal target with each root's literal spelling. `abspath`'s own prefixed outputs (from `//?/` or a long path) and the normalised `\\.\X:\` form are stripped after normalisation, where stripping is exact. A volume GUID, `GLOBALROOT` and `\\.\nul` keep their prefix and read outside every root.

The gate, `scripts/mc_cl391_fence_long_path.py`, draws a spelling (six forms: plain, `\\?\`, `//?/`, `\\.\`, `\\?\UNC\localhost\C$`; six places: `root`, `root\sub`, `other`, `root.`, a `..` hop; tails: clean, trailing space, trailing dot, `.` component, doubled separator; case flipped at 30%; root armed prefixed at 30%), takes Windows' answer in one folder with no fence, and arms each of three fences in identical folders: OLD (pre-fold, `b1557241`), NEW, and BLIND (OLD with the prefix stripped unconditionally). Seeds 20261026 and 7 fixed, 58213 fresh; 400 draws each.

| Fence | escapes (allowed, truth OUTSIDE) | false refusals (refused, truth INSIDE) | false-refusal forms |
|---|---|---|---|
| OLD | **12** | 355 | plain, `\\?\`, `//?/`, `\\.\`, UNC |
| BLIND | **46** | 196 | `//?/`, UNC |
| NEW | **0** | 75 | UNC only |

Invariants, all GREEN (5 of 5): I1 NEW lets nothing out; I2 NEW refuses none of the 82 prefixed normal-form writes inside its root (OLD refused 55 of them, the fault); I3 OLD does refuse them; I4 NEW refuses nothing OLD allowed inside; I5 BLIND lets writes out (46), so the trap is real.

## 4. Break test (adversarial, each tried against NEW)

1. **Blind strip as the fix.** Run as a mutation in a throwaway worktree: the plant passed and the twin `test_twin_a_prefixed_spelling_that_names_another_folder_is_still_refused` failed — `\\?\…\root.\escape.json` was allowed and written into `root.`. Rejected; the gate's BLIND arm measures it at 46 escapes.
2. **My first NEW.** It kept every non-normal prefixed spelling wholly literal. The gate's I4 went RED on 3 draws: a prefixed file name with a trailing space or dot inside the root (Windows writes it inside; OLD allowed it) was refused. Fixed by `_literal` resolving the parent through the file system and keeping only the last name literal.
3. **A literal `..` matched by prefix.** With literal roots, `\\?\…\scratch\..\live\x` starts with `\\?\…\scratch\` and would read inside. Windows refuses it today (§2), but the fence must not rely on that: `_exact` refuses any literal target with a `.`/`..`/empty component or a forward slash. Pinned in the twin.
4. **A junction under the root pointing out.** A literal target's parent is resolved by `realpath(strict=True)`, the file system's own final path, so a junction reads as where it leads, exactly as for a plain path.
5. **A reserved device name.** `\\?\C:\root\nul` is a real file named `nul` inside the root (the prefix makes it nameable); `abspath("C:\root\nul")` is `\\.\nul`, so it is not normal form, is read literally, and is allowed as inside. `\\.\nul` itself keeps its prefix and stays in `_DEVICES`.
6. **Non-Windows.** Every branch is behind `os.name == "nt"`; on POSIX `\\?\` is an ordinary file name and nothing changes.

## 5. Known gaps (each a LIMIT, the safe direction)

- An admin-share spelling (`\\?\UNC\localhost\C$\…` or `\\localhost\C$\…`) of a file inside a root reads outside and is REFUSED: 75 of 1,200 draws, all of them. It is an alias like a hard link, which no path reading can see; it refuses, never escapes.
- A prefixed path whose PARENT does not exist keeps its literal parent; the open fails at Windows anyway.
- The fence remains a tripwire on Python-level writes (PEP 578), never a security boundary; nothing here changes that.

## 6. Who else reads a prefix

`adaptive_apex/governance/suite_store_guard.py` `_norm` strips `\\?\` unconditionally; that guard refuses writes INTO the stores, so a blind strip errs toward refusing (`data.` read as `data`). Its `\\?\UNC\…` handling yields a relative `UNC\…` path read under the working directory, so an admin-share spelling of a live store would not be refused. Measured beside it, worse: the guard resolves its ROOTS through `realpath` but never the target, so an 8.3 short-name spelling of a live store (`C:\dev\ADAPTI~1\ADAPTI~1\data\x.json`; 8.3 names are enabled on this C:) reads outside `data/` and is not refused, while this fence resolves the same spelling to the long path. Both are the guard reading a path by its spelling rather than by the file Windows opens, in the direction that lets a live-store write through, outside this build's diff: logged through the fault door into F22, the mechanism's cluster (see the addendum's LEFTOVERS).

**Agreement:** the three legs agree. The A sources say a prefixed path is literal while `GetFullPathName` normalises it; the probes (D) show Windows writing `root.` and refusing `..` while CPython's `abspath` collapses both; the gate shows the pre-fold fence both refusing in-root writes (the fault) and letting `root.` writes out (a second defect the same mechanism caused), and the fix doing neither, on three seeds.
