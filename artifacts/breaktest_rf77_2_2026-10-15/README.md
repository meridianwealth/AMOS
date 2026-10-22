# Break test of R-F77-2, and the reproduction of fault CL-266 (2026-10-15, session prod-f77)

R-F77-2 was the one F77 reading not covered by `artifacts/breaktest_provisionals_2026-10-14/`
(its prereg names R-F77-1, -3, -4). Under addendum 718 rule 4 it was break-tested before
presentation: `prereg.md` (before the run), `DEVIATION.md`, `sim.py`, `results.json`,
`out.txt`, verdict in `RESULT.md` — HOLDS.

`repcut/`: the reproduction, on the real `breadth_admission` functions, of the 2026-10-14
break test's fault candidate 6 (the `REP_CUT_RHO` boundary step), logged through the door
as CL-266: `step.py` / `step.json` (the step at the cut) and `add.py` / `add_out.txt`
(adding a family reads FALL). `MANIFEST.sha256` hashes every file here.
