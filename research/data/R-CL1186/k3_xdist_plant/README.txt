R-CL1186-1 step 1, K3's own risk, measured 2026-12-24 (session A8) in a throwaway dir with py -3.14, pytest-xdist, junit_family=xunit1.
(The planted files are kept as t/*.py.txt so no pytest run collects them: two call os._exit. Rename to .py in a throwaway dir to rerun.)
Run 1 (t/ as first written: test_a 5 params, test_b 5 params with test_b[2] calling os._exit(1), test_c an import error, test_d skipped), -n 4:
  collect-only: "11 tests collected, 1 error"; JUnit: 12 testcases = all 11 collected (test_b[2], whose worker crashed, as <error>; test_d as <skipped>) + 1 collection-error entry (t.test_c).
  => a crashed worker's item IS reported; the report holds every collected item.
Run 2 (test_c removed; test_e added: 40 params, every 5th calls os._exit(1)), -n 2 --max-worker-restart=1:
  collect-only: "51 tests collected"; exit 1; "2 failed, 11 passed in 2.67s"; JUnit: 13 testcases.
  => once xdist stops replacing crashed workers, the rest of the suite is never reported, exit code 1, seconds elapsed short: the signature of r20261207-0ba5bb7's base side (10 of 14,871, exit 1, 64.3 s). Not proof of that side's cause (its output is gone); proof that K3 separates it and the exit code does not.
Run 2's full output: run2_max_worker_restart.txt.
