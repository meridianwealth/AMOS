"""CL-342 COMBINED-fix replay (session prod-49, 2026-10-20), derived from
replay.py: the same 11 states, each run in TWO modes against a worktree that
research/cl342_vault_readers/combined_proto.py has patched -
  live  the planted clone is the vault and AMOS_VAULT is unset (the shared tree)
  gate  AMOS_VAULT names a CLEAN clone of the same commit (the close's T rerun
        and the release gate, under fix 2)
    py -3.14 research/cl342_vault_readers/combined_replay.py --repo <worktree> [--history N]

The original docstring follows. CL-342 break test (session prod-49, 2026-10-20): which of the test files that
read the vault WORKING COPY change verdict when another session's uncommitted
edit sits there, and which catch a real editor re-render of a register.

Run from the repo root:
    py -3.14 research/cl342_vault_readers/replay.py [--history N] [--files a,b]

Writes nothing outside a temp folder it removes. Each STATE is a private clone
of the vault (core.autocrlf=false) under a temp HOME, with the repo's tests
run against it by pointing USERPROFILE/HOME there: `id_registry.DEFAULT_VAULT`
is `Path.home() / "Documents" / "AMOS-vault"`, so no test or module changes.

STATES
  S0  clean   the vault at its HEAD, as committed
  S1  door    S0 plus one planted fault row (a peer's door row, uncommitted)
  S2  cell    S0 with one fault row's Status cell rewritten (a peer's fold cell)
  S3  render  S0 with the fault-log table re-rendered by Obsidian Live Preview,
              the writer F46 located (`scripts/mc_f46_register_shape.py`
              `obsidian`, imported, not copied)
  S9  control S0 with the live register DELETED: a harness that does not read
              the clone moves nothing here, so S9 must move every file that
              reads the register, or no other state's silence means anything
  H*  history S0's tests at each of N vault commits since 2026-10-16

A FILE FLIPS on a state when any of its tests' outcomes differs from S0's.
A flip on S1/S2 is the CL-335 shape (a peer's unsaved work moves a verdict);
a RED on S3 is the protection a shape reader must keep.
research/R-CL342-vault-readers.md reads the result.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if "--repo" in sys.argv:
    REPO = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve()
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import id_registry as IR          # noqa: E402
from adaptive_apex.governance import register_shape as RS       # noqa: E402

VAULT = IR.DEFAULT_VAULT
FILES = [
    "tests/test_alerts_rulings.py", "tests/test_capability_inventory.py",
    "tests/test_cl132_sitting_ruling_route.py", "tests/test_claude_md_makes_no_stale_claims.py",
    "tests/test_f05_spawn_route.py", "tests/test_f21_governance_tooling.py",
    "tests/test_f46_register_shape.py", "tests/test_f51_register_order_eol.py",
    "tests/test_fault_intake.py", "tests/test_health_benchmark.py",
    "tests/test_id_registry.py", "tests/test_known_failures.py",
    "tests/test_record_ruling.py", "tests/test_register_order_is_derived.py",
    "tests/test_register_row_reconciliation.py", "tests/test_register_row_shape.py",
    "tests/test_register_schema_conformance.py", "tests/test_register_size_conformance.py",
    "tests/test_ruling_anchor.py", "tests/test_section_references.py",
    "tests/test_sectiongraph_fence_awareness.py", "tests/test_struck_ratchet.py",
]
COUNT_GATED = {"tests/test_register_schema_conformance.py", "tests/test_register_size_conformance.py",
               "tests/test_register_row_shape.py", "tests/test_register_order_is_derived.py",
               "tests/test_id_registry.py"}


def _git(*a, cwd=None, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=check).stdout.strip()


def _obsidian():
    spec = importlib.util.spec_from_file_location("mc_f46", REPO / "scripts" / "mc_f46_register_shape.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.obsidian


def _fault_table_no(text: str) -> int:
    site = [s for s in IR.ISSUANCE_SITES if s.header and "Needs a ruling" in s.header][0]
    for k, t in enumerate(RS.tables(text)):
        if tuple(IR._cells(text.split("\n")[t.first])) == site.header:
            return k
    raise RuntimeError("fault-log table not found")


def _clone(home: Path, rev: str) -> Path:
    v = home / "Documents" / "AMOS-vault"
    v.parent.mkdir(parents=True, exist_ok=True)
    _git("-c", "core.autocrlf=false", "clone", "-q", str(VAULT), str(v))
    _git("-c", "core.autocrlf=false", "checkout", "-q", rev, cwd=str(v))
    return v


def _plant(v: Path, state: str) -> None:
    p = v / "05-build" / "open-items.md"
    t = p.read_text(encoding="utf-8")
    lines = t.split("\n")
    rows = [k for k, l in enumerate(lines) if l.startswith("| **CL-")]
    last = rows[-1]
    if state == "S1":
        new = lines[last].replace(lines[last].split(" | ")[0], "| **CL-9001**", 1)
        lines.insert(last + 1, new)
    elif state == "S2":
        c = IR._cells(lines[last])
        lines[last] = lines[last][: lines[last].rindex(" | " + c[9] + " |")] + \
            " | ~~OPEN~~ FIXED 2026-10-20 in 0000000 (a planted fold cell) |"
    elif state == "S9":
        p.unlink()
        return
    elif state == "S3":
        t2 = _obsidian()(t, _fault_table_no(t))
        p.write_text(t2, encoding="utf-8")
        return
    p.write_text("\n".join(lines), encoding="utf-8")


def _run(home: Path, files, out: Path, gate_vault=None) -> dict:
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home),
               PYTHONIOENCODING="utf-8")
    env.pop("AMOS_VAULT", None)
    if gate_vault is not None:
        env["AMOS_VAULT"] = str(gate_vault)
    subprocess.run([sys.executable, "-m", "pytest", *files, "-q", "-p", "no:cacheprovider",
                    "-n", "8", "--basetemp", str(out.parent / ("bt_" + out.stem)),
                    "--junitxml", str(out)], cwd=str(REPO), env=env,
                   capture_output=True, text=True)
    res = {}
    for tc in ET.parse(out).getroot().iter("testcase"):
        f = tc.get("file") or tc.get("classname", "").replace(".", "/") + ".py"
        key = f"{tc.get('classname')}::{tc.get('name')}"
        bad = any(ch.tag in ("failure", "error") for ch in tc)
        skip = any(ch.tag == "skipped" for ch in tc)
        res[key] = "SKIP" if skip else ("FAIL" if bad else "PASS")
    return res


def _file_of(key: str) -> str:
    return "tests/" + key.split("::")[0].split(".")[-1] + ".py"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", type=int, default=0)
    ap.add_argument("--files", default="")
    ap.add_argument("--repo", default="")
    ap.add_argument("--only", default="", help="comma-separated state names, e.g. S0,S3,S9")
    a = ap.parse_args()
    files = a.files.split(",") if a.files else FILES
    tmp = Path(tempfile.mkdtemp(prefix="cl342_"))
    head = _git("rev-parse", "HEAD", cwd=str(VAULT))
    states = [("S0", head), ("S1", head), ("S2", head), ("S3", head), ("S9", head)]
    if a.history:
        revs = _git("log", "--since=2026-10-16", "--format=%H", "--", "05-build",
                    cwd=str(VAULT)).split("\n")
        step = max(1, len(revs) // a.history)
        states += [(f"H{r[:7]}", r) for r in revs[1::step][: a.history]]
    if a.only:
        states = [st for st in states if st[0] in a.only.split(",")]
    out = {}
    try:
        for name, rev in states:
            home = tmp / name
            v = _clone(home, rev)
            if name in ("S1", "S2", "S3", "S9"):
                _plant(v, name)
            clean = _clone(tmp / (name + "_clean"), rev)
            for mode, gv in (("live", None), ("gate", clean)):
                key = f"{name}/{mode}"
                out[key] = _run(home, files, tmp / f"{name}_{mode}.xml", gate_vault=gv)
                print(key, rev[:7], sum(x == "FAIL" for x in out[key].values()), "fail,",
                      sum(x == "SKIP" for x in out[key].values()), "skip, of",
                      len(out[key]), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    table = {}
    for f in files:
        row = {}
        for key in out:
            name, mode = key.split("/")
            base = out[f"S0/{mode}"]
            if name == "S0":
                continue
            moved = sorted(k for k in base if _file_of(k) == f and out[key].get(k) != base[k])
            row[key] = moved
        table[f] = row
    base = out["S0/live"]
    print(json.dumps({"vault_head": head,
                      "s0_fails": sorted(k for k, v in base.items() if v == "FAIL"),
                      "flips": {f: {s: len(m) for s, m in r.items()} for f, r in table.items()},
                      "flipped_tests": {f: r for f, r in table.items() if any(r.values())}},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
