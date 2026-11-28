# R-F22-sixth-fold — four harness rows: an absent record read as zero, a red that drops its cause, a freeze that holds every store whole, a driver that leaves its scratch

F22 `HARNESS-HYGIENE`, handed to session A2 on 2026-11-11 (Hussain at the
terminal, recorded by amos-assistant). Rows: CL-546, CL-644, CL-659, CL-661.
Each reads Needs a ruling: no. Base: cfd9aad6.

## 1. Route (R4, in order)

| Row | The claim, its FILE and QUOTE | The step that answered |
|---|---|---|
| CL-546 | `adaptive_apex/reporting/l_emitter.py` `_tiers`: `reg = _count_lines(os.path.join(root, "data/tester/registry.jsonl")) or 0` | Step 2, the failing thing's own neighbour: `_tail_jsonl`'s docstring in the same file says *"None = the store is ABSENT/unreadable; [] = present but empty. Conflating the two lets a missing ledger read as a quiet one"*. The `or 0` contradicts it, and so does `t2 = ... or {}` on the next line, which the row does not name. Clause (a): the contradiction IS the finding. |
| CL-644 | the row: *"its did-not-move locator compares against a HEAD another session advances mid-run"* | Steps 2 to 5 REFUTE the row's own mechanism. The test builds a private repository under `tmp_path`, and `head_commit` and `files_changed_since` take that path. `conftest.py` line 180 strips every `GIT_*` variable, so an inherited `GIT_DIR` cannot reach it (measured: the file passes with `GIT_DIR` set to the live git dir). 360 stressed runs (24 processes × 15, under a 16-worker suite) were all green. Step 5, the store of what happened: amos-assistant confirms no close run recorded the failure text, and prod-3d's worktree is gone. **The original failure text is unrecoverable.** Clause (b): silence is not an explanation. The defect that survives is the one the code shows: `head_commit` and `files_changed_since` turn every way git can fail to answer (a process the machine cannot start, a timeout, a git error) into a bare `None`, and the test reads `None` as `assert head and head != old` with no message. A red caused by the machine therefore reads as a wrong freshness verdict, and nobody can tell which. |
| CL-659 | `tests/frozen_stores.py` `_blob` (`blobs[key] = fh.read()`) and `fake_open` (`return io.StringIO(data.decode(enc, errs))`) | Step 4, the consumer: `tests/test_l_metamorphic.py` runs `build_l` twice inside one freeze. Step 5: A5's 48 runs (addendum 1150): 9 MemoryError at lines 136 and 151, 39 byte-identical. |
| CL-661 | `scripts/run_presample_rejudge.py` `run`: `scratch = pathlib.Path(tempfile.mkdtemp(prefix="f70_presample_"))`, never removed | Step 2, the primary documentation (A): Python's `tempfile`: *"the user of mkdtemp() is responsible for deleting the temporary directory and its contents when done with it."* |

## 2. Check what exists

- `tools/capability_inventory.py --check sandbox`, `--check scratch`: `research/loop_sandbox.py` has `redirect_loop_paths` and `live_paths_left`. Nothing scopes a scratch to a run. `TemporaryDirectory` is the standard library's own.
- `git_env.scrubbed` (CL-358) is THE one git environment, reused rather than restated.
- `red_cause.py` (F140) already labels a red ENV by re-probing at the same commits. CL-644 does not duplicate it: it makes the red name its own cause, which is the input any such labeller, and any person, reads.
- `activity.py`'s ABSENT and UNREAD words are the estate's existing vocabulary for an absent record (F129).

## 3. Differential

| Row | Candidate gaps | What separates them |
|---|---|---|
| CL-644 | (1) the locator compares against the LIVE HEAD (the row's); (2) an inherited `GIT_DIR`; (3) git cannot run under load and the reason is dropped | (1) the code passes the private repo by argument, refuted by reading; (2) refuted by a run with `GIT_DIR` set; (3) the only one consistent with "green alone, red only in a loaded parallel run", and with A5's measurement the same day (commit charge 218,757 of 225,437 MB). Not reproduced in 360 stressed runs at today's 41 GB free virtual memory, so (3) is the surviving explanation, not a proven one. The fix makes the next such red name its cause. |
| CL-659 | (1) the stores are too big for the machine (run serially, F157); (2) the freeze's footprint grows with the stores | (1) lowers exposure and cannot remove it (A5's own words). (2) is measured: 1.18 GB Python peak for the real pair, of which the stores' whole bytes plus decoded copies are the freeze's. |
| CL-661 | (1) the test leaks; (2) the driver leaks | A9's CL-566 build points `tempfile.tempdir` at the test's own root, so (1) no longer litters. (2) holds for every caller: the gate, a production run, and any other test. |
| CL-546 | (1) the registry; (2) every figure on the line | The T2 status has the same `or {}` shape, which the row did not name. Both are fixed. |

## 4. Gap (R3)

- **CL-546.** Missing: a reading that keeps absence apart from zero. Today the run room's tier line says "admitted 0" for a missing paper registry, and "holding at T1 0 · promoted past T2 0" for a missing or unreadable T2 status.
- **CL-644.** Missing: the reason git could not answer. Today it is dropped twice, once in `order_freshness` (a bare None) and once in the test (a bare assert). The calls also ran in the caller's environment, not the estate's one git environment, so a nightly started with `GIT_DIR` set would read another repository's HEAD.
- **CL-659.** Missing: a freeze whose cost does not grow with the stores. Today every served store is held whole, plus one decoded copy per text open. A further defect, found by the plant: a text read through the freeze kept the bytes' CRLF where the unfrozen read translates newlines, so frozen and unfrozen reads differed.
- **CL-661.** Missing: an owner for the scratch's lifetime. Today every run leaves one folder behind. The loop module is also left re-bound into a scratch that, once removed, no longer exists.

**What each build does that its check does not require.**
- CL-644: the production reason carries git's own words to the nightly's UNMEASURED receipt, and the decoy-repository case is closed.
- CL-659: text reads are now byte-for-byte what an unfrozen read returns.
- CL-661: the module comes back as found even when the run raises.
- CL-546: the T2 figures are fixed beside the registry.

## 5. Classification

None of the four is money, a venue order, the universe or compliance. None is a §51 or §46.3 amendment, an append-only rewrite or an external send. None puts a NEW NUMBER in a decision path. `CHUNK` (1 MiB) bounds the test harness's copy buffer and decides nothing. Engineering's, by the rows' own cells.

## 6. Pre-mortem: "this failed in a month; why?"

- **CL-659.** A reader opens a store handle inside the freeze and never closes it. Windows then cannot remove that one snapshot. `rmtree(ignore_errors=True)` leaves that file and removes the rest, so the leak is one store-sized file per leaked handle. Accepted and stated. The real `build_l` left nothing in 21 runs.
- **CL-659.** A store is replaced (renamed over) between the first `stat` and the first `open`. The freeze then serves the first open's bytes against the first stat's size, exactly as before. No change.
- **CL-644.** A caller depends on `head_commit` returning a string under a hostile environment. The wrappers keep their signatures and return values; only the reason is new.
- **CL-661.** A caller reads the loop's scratch after `run` returns. Searched: none does. The test and the gate read only the stores they pass in.
- **The gate's own invariant was wrong, and running it found that.** A659's first criterion, "peak under one eighth of the store", failed on 13 of 30 worlds. The fold's peak is a constant of about 2.4 MB (the copy chunk twice, plus buffers), and an eighth of a 5 to 19 MB store lies below that constant. The pre-fold peak was 1.0 to 6.0 times the store on all 30 worlds. The criterion had the wrong shape: a share of the store, where the mechanism's claim is independence from the store. It is restated as four copy chunks. No world's mechanism reading changed. The amendment is struck in place in the gate's docstring.

## 7. Research, graded

| Grade | Source | What it says here |
|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 | Async waits, concurrency and resource leaks are among the leading root causes. A test that fails only under load is one of these, not a logic failure. |
| A | Silva, Teixeira & d'Amorim, *Shake It! Detecting Flaky Tests Caused by Concurrency with Shaker*, ICSME 2020 (DOI 10.1109/ICSME46990.2020.00037) | Stressor tasks competing for CPU and **memory** expose flakiness that plain re-runs miss (75 known flaky tests; 61 new ones that 50 re-runs missed). This is CL-644's and CL-659's condition: red under a loaded machine, green alone. |
| A | Gyori, Shi, Hariri & Marinov, *Reliable Testing: Detecting State-Polluting Tests*, ISSTA 2015 | A test or harness that leaves shared state behind (here, a module's bindings and the temp folder) pollutes later runs. This is the case for restoring the loop module and removing the scratch. |
| A | Python documentation, `tempfile` (`mkdtemp`, `TemporaryDirectory`, `ignore_cleanup_errors` since 3.10) | `mkdtemp` makes the caller responsible for deletion. `TemporaryDirectory` removes on exit, and on Windows an open file is skipped best-effort. |
| A | Codd, *Missing Information (Applicable and Inapplicable) in Relational Databases*, SIGMOD Record 15(4), 1986 | A missing value is a mark, never a value of the domain. An absent count is not 0. |
| A | Python documentation, `io.open` and universal newlines | A text open translates `\r\n` to `\n` by default. `io.StringIO(decoded)` does not, which is why the freeze's text reads differed. |
| B | Micco, *Flaky Tests at Google and How We Mitigate Them*, Google Testing Blog, 2016 (Google sells cloud and CI services; the post sells nothing directly). **Argues the other way:** at scale, flakiness is managed by re-running and quarantining, not by fixing each test. | It shapes the decision without deciding it. The estate already re-probes (`red_cause`), and that is where Micco's approach sits. A re-run cannot tell anyone WHY a red happened, which is CL-644's gap. Quarantine would hide CL-659's determinism check, the gate that stops releases. |
| B | *Evaluating Shaker for Flaky Test Detection in Python Projects*, arXiv 2609.25528, 2026 (a preprint, not peer-reviewed, nothing sold). **Argues the other way:** in Python projects, stress-based detection did no better than re-running (37.2% against 35.8%, not significant), and most reproducible flakiness came from network and randomness, not concurrency. | It weakens any claim that stress reliably reproduces CL-644. That matches our 0 in 360. So the fix does not claim reproduction; it makes the next red self-diagnosing. |
| E | Whether CL-644's red was `OSError` or a timeout under memory exhaustion | Worth pre-registering. The gate's A644 arm injects both, and a real future red now names which. |

## 8. Reconciliation (code, vault, research)

- **CL-644.** The vault row says "compares against a HEAD another session advances". The code shows it cannot. The research, Luo and Shaker (A), says a load-only red is environmental. **Why they disagree:** the row recorded the reporter's hypothesis, written in prose during a hand-off with no failure text, as its mechanism. That is an unverified assumption, not a stale document. The reconciled picture: an environment red whose cause the code discards.
- **CL-659.** The vault (A5's row) asks for a smaller footprint. The code's docstring promised *"every READ ... return the bytes it held on first read"* but did not say *in memory*. Research (A, `io`) shows the in-memory text path changed newline semantics. **Reconciled:** a disk snapshot keeps the promise and drops the cost.
- **CL-661 and CL-546.** All three sources agree. The code was simply never given the owner and the reading the documentation and the estate's own vocabulary call for: an unbuilt intent.

## 9. Measured on this tree (derived from data, stores named)

- **CL-659: the real metamorphic pair**, `build_l` twice inside one freeze, read-only on the live tree's `data/`. A separate process per run, alternating HEAD's freeze and the fold's.
  - **Python peak:** HEAD 1,182,782,913 to 1,183,413,302 bytes; the fold 433,123,356 to 433,615,301 bytes (−63%).
  - **Process peak commit:** HEAD 1.694 to 1.697 GB; the fold 1.115 to 1.118 GB (−34%).
  - **Wall time:** 81 to 88 s for both.
  - **Byte identity:** the fold was byte-identical on 17 of 18 runs, HEAD on 8 of 8. Runs 4 to 28 recorded which keys differed, and recorded none. The one mismatch was run 1, before keys were recorded. Inside one freeze both builds read ONE snapshot per store, by construction, so a mismatch can only come from an input outside `data/` (the freeze's stated limit). HEAD's freeze has the same exposure. **Recorded as one unexplained event, not a pass.**
  - **Bypasses:** 0 on every run.
- **CL-661:** 547 `f70_presample_*` folders in the user's temp folder on 2026-11-11, the newest at 17:57. Beside them, about 120,000 other leaked scratch folders under 25 harness prefixes (the largest: `mc-hc-` 38,958, `mc-s28f-wt-` 24,535, `mc-git-promotion-` 11,871). That class is beyond this row; it is logged as its own fault (§11).
- **CL-644:** 360 stressed runs green (24 processes × 15, alongside a 16-worker full suite); free virtual memory 41.4 GB at the time.
- **CL-546:** the live registry holds 49 lines and the T2 status 49 rows, so the line reads its counts today. The absent case fires only on a fresh or broken estate, the condition a page must not lie about.

## 10. Simulation

`scripts/mc_f22_sixth_fold.py`. Pre-registered invariants I1 to I6 are in its docstring, fixed before the first run. The A659 bound was amended after it (§6). Four arms, each world run through the fold's code and through commit cfd9aad6's copy of the same file:

- **Fixed seeds 546, 644, 659, 661:** 312 worlds, **GREEN**, I1 to I6 all 0.
- **Fresh seed 20261111:** 78 worlds, **GREEN**.
- **Plants:** every planted world reads RED on the pre-fold code (A546 77 of 77, A644 87 of 87, A659 24 of 24, A661 96 of 96). Every healthy twin reads GREEN on both.
- **Scenarios the research covers that the gate checks:** a process that cannot start (Shaker's memory stress), a timeout, a git error, a decoy `GIT_DIR` (CL-358), CRLF and LF stores, a run that raises.
- **What the gate does not cover:** a real exhausted machine. It injects the failure rather than causing it, and the replication says causing it does not reliably work anyway.

## 11. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none applies. No strategy is judged and no trial is registered. The A659 arm's six worlds per seed is small, but its claim is a constant bound with a margin of 1.7× (about 2.4 MB against 4 MiB).
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. F157's serial-tail ruling (addendum 1150) stands; this lowers the memory the serial test needs. CL-358's one git environment is applied, not changed.
- **An existing module it duplicates:** none. `git_env.scrubbed`, `TemporaryDirectory` and the estate's ABSENT word are reused.
- **Breaks found and fixed:**
  - My first restore of the loop module used `redirect_loop_paths`' record, which holds strings, so a `Path` came back as a `str`. It now restores the module's own objects.
  - My first gate decoded `git show` in the locale codepage and mangled `·`. It now decodes as UTF-8.
- **The wider class, logged and not fixed here:** about 120,000 leaked scratch folders from 25 harness prefixes. Logged through the door as its own fault.

## 12. Plant first

On HEAD cfd9aad6, `tests/test_f22_sixth_fold.py` ran 11 plants RED and 2 twins GREEN:
- CL-546: "admitted 0".
- CL-644: no `head_reading`, and the decoy read the wrong HEAD (`7d29f8e != b5e7cbe`).
- CL-659: 240,006,616 bytes held for a 39,999,966-byte store, CRLF kept, no `snapshot_dir`.
- CL-661: the scratch was left behind and the module was not restored.

One twin failed on HEAD through this session's own test bug, not the freeze: a text-mode append on Windows writes CRLF. It was fixed in the test before the build. After the build, all 13 pass.

**Agreement:** all three legs agree on CL-546, CL-659 and CL-661. The graded sources (A) name the defect class. The own measurement shows its size on this tree: 547 folders; 1.18 GB down to 0.43 GB. The simulation shows the fold green, the pre-fold red, on 390 worlds. **On CL-644 the legs DISAGREE, and the disagreement is the finding:** the row's mechanism is refuted by the code. Our measurement could not reproduce the red (0 in 360), and the 2026 replication says stress need not reproduce it either. Shaker (A) says load-only reds are real and environmental. So the build makes the next one name its cause rather than claiming this one was reproduced.
