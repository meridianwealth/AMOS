# R-CL550-627: does Defender's on-access scan cause git exit 128 in gate scratch repositories? Pre-registration

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-16. Written and committed BEFORE any run. Hussain
added the Defender exclusion for `C:\amos-defender-test` (approved and recorded in ledger note af510042; he reported
"done", and a non-admin session cannot read the exclusion list, so this rests on his word). The folder is used only
for throwaway scratch repositories, and the result goes to amos-assistant so he can remove the exclusion.*

## Hypotheses (from `research/R-F118-station3-2026-11-16.md` section 4)

(a) On-access antivirus holds a handle on a fresh object file, and git's write or rename fails with
"Permission denied", exit 128. (b) Two git processes share one scratch repository. (c) A peer removes or holds files
under the system temp folder.

## Design (fixed now)

- **Two arms, run AT THE SAME TIME so the load matches:** IN, with repositories under `C:\amos-defender-test`
  (excluded); and OUT, with repositories under the system temp folder (`%TEMP%`, where the gates make theirs; not
  excluded).
- **Workers:** 16 per arm (32 git workers in all), each in its OWN repository. No two processes share a repository,
  so (b) is excluded by construction, and any failure here is not (b).
- **Work per worker:** 150 cycles of: write a new 4 KB file (bytes from a seeded RNG, seed = arm index x 1000 +
  worker), then `git add`, `git commit -q`, `git tag t<i>`. In all, 16 x 150 x 3 = 7,200 git commands per arm.
- **Background load:** whatever the estate is running, measured as CPU busy share at the start and end. Both arms
  see the same load because they run interleaved in one process pool.
- **Counted per arm:** commands that exit non-zero, split into exit 128 with "Permission denied" or "unable to
  write" in stderr, and any other non-zero.

## Decision rule (fixed now)

- **Supports (a):** OUT has at least 3 permission failures, IN has 0, and a one-sided Fisher exact test on
  failures per command gives p < 0.05.
- **Refutes (a) as the cause:** IN has permission failures at a rate not below OUT's (Fisher p >= 0.05 in the
  other direction, or IN >= OUT). That points to (c) or something else.
- **Not reproduced:** both arms have 0 permission failures. The experiment then does not separate the hypotheses,
  and that is reported as the result, never as support for any of them.
- One run only. Running again to obtain a result is not allowed; a second run would be a new, separately
  pre-registered experiment.
