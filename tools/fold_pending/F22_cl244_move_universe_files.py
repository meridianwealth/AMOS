"""R-CL244-5 — the two MACHINE-WRITTEN universe files leave `config/` for
`data/prospecting/` (ledger addenda 717 / 783 / 786; session prod-c5,
2026-10-17). Phase 1 of two, run ONCE on the live tree:

  1. seed `data/prospecting/<name>` from the legacy `config/<name>` copy where
     the new file is absent (`universe_files.migrate`), and prove the two
     byte-identical afterwards;
  2. regenerate the CL-167 `.gitignore` block so the new live stores (class S)
     are ignored tonight, not when a session next regenerates it.

It never deletes the legacy copies. The running loops loaded the OLD code,
which reads `config/`; removing the copies before they restart onto the
committed code would silently shrink the creation loop's universe to the hand
file. Phase 2 — removing the two legacy copies from git and from disk — is a
later act, taken once `scripts/daemon_manager.py status` shows every loop on a
commit at or after the one that carried this change.
"""
from __future__ import annotations

import filecmp
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def main() -> int:
    from adaptive_apex.prospecting import universe_files as UF
    out = UF.migrate(REPO)
    for name, state in out.items():
        new, old = UF.machine_path(name, REPO), UF.legacy_path(name, REPO)
        same = old.exists() and new.exists() and filecmp.cmp(old, new, shallow=False)
        print(f"{name}: {state}; legacy {'present' if old.exists() else 'absent'}; "
              f"new {'present' if new.exists() else 'absent'}; byte-identical: {same}")
        if state == "seeded" and not same:
            print("REFUSE: the seed does not equal its legacy source")
            return 1
    r = subprocess.run([sys.executable, str(REPO / "tools" / "evidence_snapshot.py"), "gitignore", "--write"],
                       capture_output=True, text=True, cwd=str(REPO))
    print(r.stdout.strip()[-600:])
    if r.returncode != 0:
        print("gitignore regeneration failed:", r.stderr.strip()[-400:])
        return 1
    chk = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q",
                          "data/prospecting/instrument_universe_synced.yaml"], capture_output=True)
    print("new synced file ignored by git:", chk.returncode == 0)
    return 0 if chk.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
