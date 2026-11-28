"""CL-342 combined fix, PROTOTYPED - never applied to the shared tree (session
prod-49, 2026-10-20). Hussain asked for one fix tested as one thing.

    py -3.14 research/cl342_vault_readers/combined_proto.py <worktree>

Patches a throwaway worktree of repo HEAD with the combined fix:
  1. ONE vault resolver: every `DEFAULT_VAULT` owner (id_registry, alerts.rulings,
     health.cited_values, health.governance_interval, health.struck_list) and
     tests/test_health_benchmark.py's VAULT_LOG honour `AMOS_VAULT`, as the
     door, the verifier, commit_route and fold_clusters already do;
  2. (gate mode is an ENVIRONMENT, not a patch: AMOS_VAULT set to a committed
     vault copy - research/cl342_vault_readers/combined_replay.py runs it);
  3. tests/test_health_benchmark.py's class check reads the fault rows AT THE
     RATCHET PIN (UNFOLDED_CL_VAULT): every row at the pin has a class, and
     every class names a row at the pin or on the vault the run reads;
  4. tests/test_fault_intake.py's `estate` fixture copies the register AT THE
     PIN into its temp folder, never the live file.
Each patch asserts its anchor matches exactly once and writes nothing else.
"""
from __future__ import annotations

import sys
from pathlib import Path

W = Path(sys.argv[1])


def rep(rel, a, b):
    p = W / rel
    s = p.read_text(encoding="utf-8")
    assert s.count(a) == 1, (rel, a[:70])
    p.write_text(s.replace(a, b), encoding="utf-8", newline="")


ENV = 'os.environ.get("AMOS_VAULT")'
rep("adaptive_apex/governance/id_registry.py",
    'DEFAULT_VAULT = Path.home() / "Documents" / "AMOS-vault"',
    'import os as _os\nDEFAULT_VAULT = Path(_os.environ.get("AMOS_VAULT") or Path.home() / "Documents" / "AMOS-vault")')
for rel in ("adaptive_apex/alerts/rulings.py", "adaptive_apex/health/cited_values.py"):
    rep(rel, 'DEFAULT_VAULT = os.path.join(os.path.expanduser("~"), "Documents", "AMOS-vault")',
        f'DEFAULT_VAULT = {ENV} or os.path.join(os.path.expanduser("~"), "Documents", "AMOS-vault")')
p = W / "adaptive_apex/health/governance_interval.py"
s = p.read_text(encoding="utf-8")
line = [l for l in s.split("\n") if l.startswith("DEFAULT_VAULT = ")]
assert len(line) == 1
rep("adaptive_apex/health/governance_interval.py", line[0],
    line[0].replace("DEFAULT_VAULT = ", f"DEFAULT_VAULT = {ENV} or ", 1))
rep("adaptive_apex/health/struck_list.py", 'DEFAULT_VAULT = Path.home() / "Documents" / "AMOS-vault"',
    'import os as _os\nDEFAULT_VAULT = Path(_os.environ.get("AMOS_VAULT") or Path.home() / "Documents" / "AMOS-vault")')

# 3. the benchmark class check, read at the ratchet pin
rep("tests/test_health_benchmark.py",
    'VAULT_LOG = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"',
    'VAULT_LOG = Path(os.environ.get("AMOS_VAULT") or Path.home() / "Documents" / "AMOS-vault") / "05-build" / "open-items.md"')
rep("tests/test_health_benchmark.py", '''    logged = set(re.findall(r"(?m)^\\| \\*{0,2}(CL-\\d+)\\*{0,2} \\|",
                            VAULT_LOG.read_text(encoding="utf-8")))
    assert logged, "no fault rows found — the fault log moved or changed shape"
    assert logged - set(bm.FAULT_CLASS) == set(), (''', '''    import subprocess as _sp
    from tests.test_one_register import UNFOLDED_CL_VAULT as _PIN
    rx = r"(?m)^\\| \\*{0,2}(CL-\\d+)\\*{0,2} \\|"
    at_pin = _sp.run(["git", "-C", str(VAULT_LOG.parents[1]), "show",
                      f"{_PIN}:05-build/open-items.md"], capture_output=True).stdout.decode("utf-8")
    pinned = set(re.findall(rx, at_pin))
    live = set(re.findall(rx, VAULT_LOG.read_text(encoding="utf-8")))
    assert pinned, "no fault rows at the ratchet pin - the pin or the log moved"
    logged = pinned
    assert logged - set(bm.FAULT_CLASS) == set(), (''')
rep("tests/test_health_benchmark.py",
    '''    assert set(bm.FAULT_CLASS) - logged == set(), "classes for rows not in the log"''',
    '''    assert set(bm.FAULT_CLASS) - (pinned | live) == set(), "classes for rows not in the log"''')

# 4. the door tests' register, copied at the pin
rep("tests/test_fault_intake.py", '''    v.write_bytes(VAULT_LOG.read_bytes())''', '''    import subprocess as _sp
    from tests.test_one_register import UNFOLDED_CL_VAULT as _PIN
    v.write_bytes(_sp.run(["git", "-C", str(VAULT_LOG.parents[1]), "show",
                           f"{_PIN}:05-build/open-items.md"], capture_output=True, check=True).stdout)''')
print("combined fix applied to", W)
