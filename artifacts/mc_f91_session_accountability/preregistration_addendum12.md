# F91 / CL-340 — pre-registration addendum 12, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code change
below. Its SHA-1 goes into `prereg_addendum12_sha1.txt` beside it.

## The defect (CL-340, reported by amos-assistant from prod-7a's F67 close)

`run_pytest` runs pytest with `-q`. It keeps only stdout's last line and
drops both stderr and the exit code. When the run dies before its summary
prints, T says `N file(s): .....`, with no test named and no cause given.

Measured on a probe before the code: a test calling `os._exit(3)`.
- Under `-q`, stdout is one `.`, the exit code is 3, and there is no summary.
- Under `-v`, the last stdout line is `tests/test_k.py::test_b `: the test's id
  printed before it ran, with no outcome.
- stderr was empty, because pytest had captured the test's own write.

## The rule

- `run_pytest` runs with `-v` instead of `-q`, so every test's id is printed
  before the test runs. `-rfE` is unchanged, so the FAILED/ERROR summary lines
  and their parsing are unchanged.
- A run that exits non-zero, names no FAILED or ERROR test, and has no summary
  line is a RUN DIED verdict. Its text reads `RUN DIED: pytest exited <code>
  with no summary`, then the last test started (the newest id line with no
  outcome) or the last test finished, then stderr's last lines, or `stderr
  empty`. A HEAD copy's id is mapped back to the real file, as for failures.
- Pass and fail are unchanged: a died run was already BAD, and it stays BAD.
  It now says why.
- The summary tail of a normal run has its `=` rule stripped.

## Plants

| Plant | Must read |
|---|---|
| Q11: a real pytest run in which the second test calls `os._exit(3)` | T BAD; the detail carries `RUN DIED`, `exited 3` and `tests/test_q.py::test_b` |
| Q11 twin: the same test asserting False instead | T BAD naming `tests/test_q.py::test_b`, and no `RUN DIED` |

On HEAD's code Q11 must be RED, and the twin must stay green on both.
