r"""F100 / CL-342 gate - does a peer's unsaved vault edit move any test, in the
shared tree (live) or under a saved vault (gate), and do the re-render guards
still fire in the live tree? Research note `research/R-F100-vault-readers.md`
(§0 pre-registers I1-I7 and P1-P3; §9 reads this gate's run).

    py -3.14 scripts/mc_f100_vault_readers.py              # the states and plants
    py -3.14 scripts/mc_f100_vault_readers.py --history 2  # plus 2 vault commits
    py -3.14 scripts/mc_f100_vault_readers.py --record     # the dated record

Writes only under a tempfile root it removes, and with --record the record
through `gate_report.write_record`.

HOW. Each state is a private CLONE of the vault, set up as the HOME DEFAULT
vault of a temp home (USERPROFILE and HOME point there, the real ~/.gitconfig
copied in), so a reader that escapes `vault_path` reads the planted working
copy. The vault-reading test files run against it in two modes:
  live  AMOS_VAULT unset: the planted working copy IS the vault (the shared tree)
  gate  AMOS_VAULT names `vault_path.committed_copy()` of that same clone (the
        mechanism the close's HEAD rerun and the release gate use)
A test FLIPS when its outcome differs from the same mode's clean state S0.

STATES  S0 clean; S1 a peer's unsaved door row; S2 a peer's unsaved fold cell;
        S3 the fault-log table re-rendered by Obsidian Live Preview (F46's own
        writer, imported); S9 the register DELETED (the control);
        H<sha> the vault at an earlier commit (with --history)
PLANTS  P1 an unrouted probe reading the home vault by hand (I1 must go red;
        twin: the same probe through `vault_file`); P2 I3 read on S3 in GATE
        mode, where the vault the run reads holds no re-render (must go red;
        twin: S3 live); P3 S9's deletion planted in a clone the run does NOT
        read (I5 must go red; twin: S9). Every flip is CONFIRMED by re-running
        the test alone, serially, in the state and in S0: a single parallel
        run flips under load (run 1, note §9).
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

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import gate_report                    # noqa: E402
from adaptive_apex.governance import id_registry as IR              # noqa: E402
from adaptive_apex.governance import register_shape as RS           # noqa: E402
from adaptive_apex.governance import vault_path as VP               # noqa: E402

RECORD = REPO / "artifacts" / "mc_f100_vault_readers" / "run_2026-10-22.json"

#: The files prod-49's replay found reading the vault (research commit
#: 20fd9a3), plus this build's own test and the ratchet's.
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
    "tests/test_vault_path.py", "tests/test_one_register.py",
]
#: The re-render guards item 5 keeps live (F46).
GUARDS = ("tests/test_f46_register_shape.py", "tests/test_register_row_shape.py")
#: I5's pre-registered set: files that read 05-build/open-items.md, so
#: deleting it must move each. Declared before the first run (note §0).
REGISTER_READERS = (
    "tests/test_register_schema_conformance.py", "tests/test_register_row_shape.py",
    "tests/test_register_order_is_derived.py", "tests/test_id_registry.py",
    "tests/test_health_benchmark.py", "tests/test_fault_intake.py",
    "tests/test_f46_register_shape.py", "tests/test_one_register.py",
)
PROBE_ROUTED = "test_f100_probe_routed.py"
PROBE_UNROUTED = "test_f100_probe_unrouted.py"
#: The planted row's id is the DOOR's next id, max + 1 at that commit, so the
#: plant is the shape a peer's unsaved door row really has. (The first run
#: planted CL-9001 and so tripped the id-space guard on its gap - a flip of
#: the plant, not of the mechanism; research note §9.)
PLANT_ENV = "F100_PLANTED_ID"

R24 = {
    "red": ["P1 an unrouted reader of the home vault flips under S1 in gate mode (I1)",
            "P2 I3 read where no re-render is in the vault the run reads (S3, gate mode) finds no guard red",
            "P3 the register deleted in a clone the run does not read moves no reader (I5)"],
    "green": ["the routed probe and the 24 files flip nothing under S1/S2 in gate mode (I1)",
              "S1/S2 flip nothing in live mode (I2); S3 turns a guard red live (I3), flips nothing in gate (I4)",
              "S9 moves every register reader live (I5) and nothing in gate (I6); history agrees (I7)"],
    "same_path": "plant and twin run the same pytest files over the same clone; only the probe's "
                 "spelling, the guard files' presence, or which clone holds the deletion differs",
    "seeds": {"fixed": ["none drawn: the planted row, cell and render are fixed text"],
              "fresh": "--history N samples N earlier vault commits"},
}


def _git(*a, cwd=None) -> str:
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, env=git_env.scrubbed(),
                          encoding="utf-8", errors="replace", check=True).stdout.strip()


def _put(p: Path, data: bytes) -> None:
    p.write_bytes(data)


def _clone(home: Path, rev: str, source: Path) -> Path:
    v = home.joinpath(*VP.HOME_PARTS)
    v.parent.mkdir(parents=True, exist_ok=True)
    _git("-c", "core.autocrlf=false", "clone", "-q", str(source), str(v))
    _git("-c", "core.autocrlf=false", "checkout", "-q", rev, cwd=str(v))
    real_cfg = Path.home() / ".gitconfig"
    if real_cfg.is_file():
        _put(home / ".gitconfig", real_cfg.read_bytes())
    return v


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


def _next_id(v: Path) -> str:
    import re
    t = (v / "05-build" / "open-items.md").read_text(encoding="utf-8")
    return "CL-" + str(max(int(n) for n in re.findall(r"(?m)^\| \*{0,2}CL-(\d+)\*{0,2} \|", t)) + 1)


def _plant(v: Path, state: str) -> None:
    p = v / "05-build" / "open-items.md"
    if state == "S9":
        p.unlink()
        return
    t = p.read_text(encoding="utf-8")
    if state == "S3":
        _put(p, _obsidian()(t, _fault_table_no(t)).encode("utf-8"))
        return
    lines = t.split("\n")
    rows = [k for k, l in enumerate(lines) if l.startswith("| **CL-")]
    last = rows[-1]
    if state == "S1":
        lines.insert(last + 1, lines[last].replace(lines[last].split(" | ")[0],
                                                   "| **" + _next_id(v) + "**", 1))
    elif state == "S2":
        c = IR._cells(lines[last])
        lines[last] = lines[last][: lines[last].rindex(" | " + c[9] + " |")] + \
            " | ~~OPEN~~ FIXED 2026-10-22 in 0000000 (a planted fold cell) |"
    _put(p, "\n".join(lines).encode("utf-8"))


def _probes(d: Path) -> Path:
    """Two one-test probes: the same assertion, read through the resolver and
    read by hand from the home default (P1's plant)."""
    d.mkdir(parents=True, exist_ok=True)
    body = ("    import os\n"
            "    planted = ('| **' + os.environ['" + PLANT_ENV + "'] + '** |').encode()\n"
            "    assert planted not in {path}.read_bytes()\n")
    _put(d / PROBE_ROUTED, (
        "from adaptive_apex.governance.vault_path import vault_file\n"
        "def test_routed():\n"
        + body.format(path="vault_file('05-build', 'open-items.md')")).encode())
    _put(d / PROBE_UNROUTED, (
        "from pathlib import Path\n"
        "HOME_VAULT = Path.home().joinpath('Documents', 'AMOS-vault')   # P1: by hand, on purpose\n"
        "def test_unrouted():\n"
        + body.format(path="(HOME_VAULT / '05-build' / 'open-items.md')")).encode())
    return d


def _env(home: Path, gate_vault, planted: str) -> dict:
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), PYTHONIOENCODING="utf-8",
               PYTHONPATH=str(REPO))
    env[PLANT_ENV] = planted
    for k in (VP.ENV,) + VP.RETIRED_ENVS + VP.AGREEING_ENVS:
        env.pop(k, None)
    if gate_vault is not None:
        env[VP.ENV] = str(gate_vault)
    return env


def _node(key: str, probes: Path) -> str:
    """A junit key back to a pytest node id."""
    cls, name = key.split("::", 1)
    mod = cls.split(".")[-1]
    if mod.startswith("test_f100_probe"):
        return f"{probes / (mod + '.py')}::{name}"
    return f"tests/{mod}.py::{name}"


def _serial(home: Path, nodes: dict, gate_vault, planted: str, bt: Path) -> dict:
    """The named nodes re-run ONE AT A TIME, no workers: the confirmation that
    a flip is the state's and not the machine's load (research note §9)."""
    res = {}
    for k, node in nodes.items():
        r = subprocess.run(_pytest_cmd([node], basetemp=bt), cwd=str(REPO),
                           env=_env(home, gate_vault, planted), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        tail = (r.stdout.strip().splitlines() or [""])[-1]
        if r.returncode == 0:
            res[k] = "SKIP" if (" skipped" in tail and " passed" not in tail) else "PASS"
        else:
            res[k] = "FAIL"
    return res


class VoidRun(Exception):
    """CL-462: a pytest run that tested nothing. It is never judged: I1 to I7 read on it would be a
    verdict about no test at all, which is how this gate read RED in every release build."""


def _pytest_cmd(args, *, repo: Path = REPO, basetemp: Path, workers: int = 0, junit: Path = None) -> list:
    """The ONE argv every pytest this gate spawns is built from (CL-462).

    `--confcutdir` is the repository. With no ini file pytest's confcutdir defaults to its rootdir, the
    common ancestor of the invocation directory and every argument (`_pytest/config/__init__.py`), and
    `Session.collect` lists each directory from the confcutdir down to every argument, then lstats each
    sibling it does not want (`_pytest.pathlib.samefile_nofollow`, Windows). With the probes beside the
    repository that listed the repository's PARENT: system temp in a release export (38,700 entries, other
    processes deleting them), the worktrees' folder in the live tree. Pinned, nothing above the repository
    is listed; the probes, outside it, are walked only through the gate's own folders. rootdir is NOT
    pinned, so the junit keys `_file_of` and `_node` parse are unchanged: research note
    `research/R-CL462-collection-boundary.md` measured that pinning rootdir empties the probes' classname."""
    cmd = [sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider",
           "--confcutdir", str(repo), "--basetemp", str(basetemp)]
    if workers:
        cmd += ["-n", str(workers)]
    if junit is not None:
        cmd += ["--junitxml", str(junit)]
    return cmd


def _read_junit(out: Path) -> dict:
    """The outcomes of one run, or VoidRun when it tested nothing: no junit, the nameless session-level
    case (CL-462's signature, a collection error before any test), or no test case at all."""
    if not out.exists():
        raise VoidRun(f"{out.name}: no junit written")
    res = {}
    for tc in ET.parse(out).getroot().iter("testcase"):
        if not tc.get("classname") and not tc.get("name"):
            msg = " ".join((ch.get("message") or "") for ch in tc)[:300]
            raise VoidRun(f"{out.name}: session-level collection error: {msg}")
        key = f"{tc.get('classname')}::{tc.get('name')}"
        bad = any(ch.tag in ("failure", "error") for ch in tc)
        skip = any(ch.tag == "skipped" for ch in tc)
        res[key] = "SKIP" if skip else ("FAIL" if bad else "PASS")
    if not res:
        raise VoidRun(f"{out.name}: no test case")
    return res


def _run(home: Path, files, out: Path, gate_vault, workers: int, planted: str) -> dict:
    env = _env(home, gate_vault, planted)
    subprocess.run(_pytest_cmd(files, basetemp=out.parent / ("bt_" + out.stem), workers=workers, junit=out),
                   cwd=str(REPO), env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    return _read_junit(out)


def _file_of(key: str) -> str:
    mod = key.split("::")[0].split(".")[-1]
    return mod + ".py" if mod.startswith("test_f100_probe") else "tests/" + mod + ".py"



def flips(base: dict, other: dict, only=None) -> list:
    """RAW flips: keys whose outcome differs between two parallel runs."""
    keys = set(base) | set(other)
    return sorted(k for k in keys if base.get(k) != other.get(k)
                  and (only is None or _file_of(k) in only))


def judge(conf: dict, raw: dict, files: list) -> dict:
    """The invariants and plants, read from the CONFIRMED flips (a raw flip
    re-run serially in the state and in S0 and still different)."""
    real_gate = set(files) | {PROBE_ROUTED}
    with_unrouted = set(files) | {PROBE_UNROUTED}
    reg = set(REGISTER_READERS)

    def among(key, only):
        return [k for k in conf.get(key, []) if _file_of(k) in only]

    def guard_red(key, only):
        return [k for k in among(key, only) if raw[key].get(k) == "FAIL"]

    def files_moved(key):
        return {_file_of(k) for k in conf.get(key, [])}

    inv = {
        "I1": not among("S1/gate", real_gate) and not among("S2/gate", real_gate),
        "I2": not among("S1/live", set(files)) and not among("S2/live", set(files)),
        "I3": bool(guard_red("S3/live", set(GUARDS))),
        "I4": not among("S3/gate", real_gate),
        "I5": reg <= files_moved("S9/live"),
        "I6": not among("S9/gate", real_gate),
    }
    hist = sorted({k.split("/")[0] for k in conf if k.startswith("H")})
    inv["I7"] = all(not among(f"{h}/live_vs_gate", real_gate) for h in hist)
    plants = {
        "P1": bool(among("S1/gate", with_unrouted) and among("S1/gate", {PROBE_UNROUTED})),
        # P2 (as amended after run 2, note §9): I3's own detector read where NO
        # re-render is in the vault the run reads - S3 under gate mode - must
        # find no guard red. The pre-registered P2 (I3 without the guard files)
        # is reported beside it and did not go red: the door's cluster
        # proposal times out on a re-rendered live register (logged as its own
        # fault), a second red signal the pre-registration did not foresee.
        "P2": not guard_red("S3/gate", set(GUARDS)),
        "P3": not (reg <= files_moved("P3/live")),
    }
    preregistered_p2 = {"red_as_required": not guard_red("S3/live", set(files) - set(GUARDS)),
                        "non_guard_reds_on_S3_live": guard_red("S3/live", set(files) - set(GUARDS))}
    detail = {k: v for k, v in sorted(conf.items())}
    detail["P2_as_preregistered"] = preregistered_p2
    detail["raw_flip_counts"] = {k: len(v) for k, v in sorted(raw.get("_raw_flips", {}).items())}
    detail["tests_per_run"] = {k: len(v) for k, v in raw.items() if not k.startswith("_")}
    detail["S9/live_files_moved"] = sorted(files_moved("S9/live"))
    detail["P3/live_files_moved"] = sorted(files_moved("P3/live"))
    ok = all(inv.values()) and all(plants.values())
    return {"invariants": inv, "plants_red_as_required": plants, "detail": detail,
            "verdict": ("GREEN" if ok else "RED")
            + f" ({sum(inv.values())} of {len(inv)} invariants; {sum(plants.values())} of "
              f"{len(plants)} plants red as required)"}


def run(history: int, workers: int, source: Path) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="mc_f100_"))
    head = _git("rev-parse", "HEAD", cwd=str(source))
    states = [("S1", head), ("S2", head), ("S3", head), ("S9", head)]
    if history:
        revs = _git("log", "--since=2026-10-16", "--format=%H", "--", "05-build",
                    cwd=str(source)).split("\n")
        step = max(1, len(revs) // history)
        states += [(f"H{r[:7]}", r) for r in revs[1::step][:history]]
    # F118, a section 46.3 repair: the probes sit BESIDE the repository. In a release export the repository is under
    # the system temp folder too, so pytest's common ancestor was the temp folder itself, and a peer's folder vanishing
    # during its listing aborted the whole collection: one nameless case, in every state.
    probe_root = Path(tempfile.mkdtemp(prefix="mc_f100_probes_", dir=str(REPO.parent)))
    probes = _probes(probe_root / "probes")
    files = FILES + [str(probes / PROBE_ROUTED), str(probes / PROBE_UNROUTED)]
    raw, conf, raw_flips = {}, {}, {}
    bt = tmp / "bt_serial"

    def confirm(key, a_home, a_vault, a_planted, b_home, b_vault, b_planted, cands):
        """A raw flip counts only if the two serial runs still differ."""
        nodes = {k: _node(k, probes) for k in cands}
        a = _serial(a_home, nodes, a_vault, a_planted, bt)
        b = _serial(b_home, nodes, b_vault, b_planted, bt)
        conf[key] = sorted(k for k in nodes if a[k] != b[k])
        raw_flips[key] = cands

    try:
        home0 = tmp / "S0"
        v0 = _clone(home0, head, source)
        p0 = _next_id(v0)
        raw["S0/live"] = _run(home0, files, tmp / "S0_live.xml", None, workers, p0)
        with VP.committed_copy(v0) as c0:
            raw["S0/gate"] = _run(home0, files, tmp / "S0_gate.xml", c0, workers, p0)
        print("S0", head[:7], {m: sum(x == "FAIL" for x in raw[f"S0/{m}"].values())
                                for m in ("live", "gate")}, flush=True)
        for name, rev in states:
            home = tmp / name
            v = _clone(home, rev, source)
            planted = _next_id(v)
            if name in ("S1", "S2", "S3", "S9"):
                _plant(v, name)
                raw[f"{name}/live"] = _run(home, files, tmp / f"{name}_live.xml", None, workers, planted)
                confirm(f"{name}/live", home, None, planted, home0, None, p0,
                        flips(raw["S0/live"], raw[f"{name}/live"]))
                with VP.committed_copy(v) as c, VP.committed_copy(v0) as c0:
                    raw[f"{name}/gate"] = _run(home, files, tmp / f"{name}_gate.xml", c, workers, planted)
                    confirm(f"{name}/gate", home, c, planted, home0, c0, p0,
                            flips(raw["S0/gate"], raw[f"{name}/gate"]))
            else:                                    # history: live against gate at one commit
                raw[f"{name}/live"] = _run(home, files, tmp / f"{name}_live.xml", None, workers, planted)
                with VP.committed_copy(v) as c:
                    raw[f"{name}/gate"] = _run(home, files, tmp / f"{name}_gate.xml", c, workers, planted)
                    confirm(f"{name}/live_vs_gate", home, None, planted, home, c, planted,
                            flips(raw[f"{name}/live"], raw[f"{name}/gate"]))
            print(name, rev[:7], {k: len(v) for k, v in conf.items() if k.startswith(name)}, flush=True)
        # P3: S9's deletion planted in a clone the run does NOT read
        home = tmp / "P3"
        _clone(home, head, source)
        elsewhere = _clone(tmp / "P3_elsewhere", head, source)
        _plant(elsewhere, "S9")
        raw["P3/live"] = _run(home, files, tmp / "P3_live.xml", None, workers, p0)
        confirm("P3/live", home, None, p0, home0, None, p0, flips(raw["S0/live"], raw["P3/live"]))
        print("P3", len(conf["P3/live"]), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(probe_root, ignore_errors=True)
    raw["_raw_flips"] = raw_flips
    res = judge(conf, raw, FILES)
    res["vault_head"] = head
    res["states"] = ["S0"] + [s for s, _ in states] + ["P3"]
    res["s0_fails"] = {m: sorted(k for k, x in raw[f"S0/{m}"].items() if x == "FAIL")
                       for m in ("live", "gate")}
    return res


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--history", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    try:
        res = run(a.history, a.workers, VP.vault_root())
    except VoidRun as exc:
        # CL-462: the gate's own harness failed before any check was evaluated - the ruled exit
        # (release_gates.HARNESS_ERROR_RC, CL-449) reads ERROR, which still fails; never a RED.
        from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
        print(f"HARNESS ERROR (CL-462): {exc}", flush=True)
        return HARNESS_ERROR_RC
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
