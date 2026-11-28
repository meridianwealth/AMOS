"""CL-731 (F140-CLOSE-COST, session A9, 2026-11-16): the standing loops must not reach the close.

CL-601's mechanism by a second route (logged by A3): `alerts/rules.py` imports `clear_rule`, whose
`red_returned` lazily imports `dispatcher` (bd42c7ad), and `dispatcher.read_world` lazily imported
`handoff_check` (2c408339) only to borrow `_tools_module("fold_clusters")`. That put `release_gates` and
28 `scripts/mc_` gates into the alerts and executor loops' closure, and turned
`tests/test_f98_store_writes.py`'s census red on the working line. The walker is the census's own
(`import_closure.closure`), so this pins the exact reach the census reads."""
from pathlib import Path

from adaptive_apex.governance.import_closure import closure

REPO = Path(__file__).resolve().parents[1]
CLOSE = {"adaptive_apex/governance/handoff_check.py", "adaptive_apex/governance/release_gates.py"}


def _reach(rel: str) -> set:
    got, _ = closure([REPO / rel], REPO, follow_subprocesses=False)
    out = set()
    for f in got:
        try:
            out.add(Path(f).resolve().relative_to(REPO).as_posix())
        except ValueError:
            pass
    return out


def test_plant_the_dispatcher_does_not_reach_the_close():
    """RED on dba19475: read_world's lazy import of handoff_check."""
    assert not (_reach("adaptive_apex/governance/dispatcher.py") & CLOSE)


def test_plant_clear_rule_which_the_alerts_loop_imports_does_not_reach_the_close():
    assert not (_reach("adaptive_apex/governance/clear_rule.py") & CLOSE)


def test_twin_the_close_still_reaches_itself():
    """The walker is not blind: the close's own entry still reaches handoff_check and release_gates."""
    assert CLOSE <= _reach("tools/handoff_check.py")


# ---- CL-731, second route (2026-11-16): alerts/rules.py -> estate_copies -> scratch.make_root ----------------
CLOSE_ALL = CLOSE | {"adaptive_apex/governance/red_cause_probe.py", "adaptive_apex/governance/estate_copies.py",
                     "adaptive_apex/governance/scratch.py", "adaptive_apex/governance/sealed_suite.py",
                     "adaptive_apex/governance/release.py", "tools/release.py"}


def test_plant_no_standing_loop_reaches_the_close_machinery():
    """RED on 9d98ae2e: `disk_space` imported estate_copies (a release estate's maker) to READ a census, and with
    it scratch.make_root's write. Read by the census's own `loop_reach`, the walker F98 reads."""
    from adaptive_apex.governance import store_write_census as C
    loops = C.loop_scripts(REPO)
    for name in ("alerts", "executor"):
        files, _ = C.loop_reach(loops[name], REPO)
        assert not (set(files) & CLOSE_ALL), (name, sorted(set(files) & CLOSE_ALL))


def test_twin_the_read_only_census_reads_what_the_estate_census_read(tmp_path):
    """The census moved, its answer did not: same folders, owned and unreadable counts, same family prefixes."""
    import json
    from adaptive_apex.governance import estate_census as ECS
    from adaptive_apex.governance import estate_copies as EC
    from adaptive_apex.governance import scratch
    owned = tmp_path / (EC.INVENTORY + "a")
    owned.mkdir()
    (owned / scratch.OWNER_FILE).write_text(json.dumps({"pid": 1}), encoding="utf-8")
    (tmp_path / (EC.REPLAY + "b")).mkdir()
    (tmp_path / "unrelated-c").mkdir()
    got = ECS.census(tmp_path)
    assert got == EC.census(tmp_path)
    assert got[EC.INVENTORY] == {"folders": 1, "owned": 1, "unreadable": 0}
    assert got[EC.REPLAY]["folders"] == 1 and got[EC.REPLAY]["owned"] == 0
    assert EC.PREFIXES == ECS.PREFIXES and scratch.OWNER_FILE == ECS.OWNER_FILE
