"""C2 (charter build order, 2026-09-19): bounded envelope arguments on the
executor — a declared arg must be present and fullmatch its rule, an
undeclared arg is refused, a value is one argv element (never a shell
string), `<arg:name>` substitutes in argv and in the witness path, the map
and the projection carry the rules / the validated values. CMD-007 and
CMD-008 are mapped with rules that admit exactly a spec component number
and a module path under adaptive_apex/.
"""
from __future__ import annotations

import json
import os
import re
import time

from adaptive_apex.runtime import command_executor as cx
from adaptive_apex.reporting import runs_projection as rp

T0 = 1_800_000_000.0

WRITE_ARG = ("import os,sys,json; v=sys.argv[1]; os.makedirs('data/out', exist_ok=True); "
             "open('data/out/art_'+v+'.json','w').write(json.dumps({'v': v}))")


def _runner(cmd, rules, argv=("-c", WRITE_ARG, "<arg:n>"),
            artefact="data/out/art_<arg:n>.json"):
    return cx.Runner(cmd, "run.test", "Test " + cmd, tuple(argv), artefact,
                     20, "test runner", arg_rules=rules)


def _input(iid, cmd, args=None, nonce="n-argsxxxx"):
    env = {"cmd": cmd, "nonce": nonce, "valid_until": "2100-01-01T00:00:00Z",
           "risk": "none", "rev": "full", "context": "CTX"}
    if args is not None:
        env["args"] = args
    return {"id": iid, "requester": "hussain", "purpose": "test",
            "object": "command", "payload": json.dumps(env),
            "ts": "2026-09-19T10:00:00Z", "rev": False, "sim": False}


def _charter(tmp_path):
    c = tmp_path / "charter"
    (c / "state").mkdir(parents=True, exist_ok=True)
    return str(c)


def _run(tmp_path, inp, runner_map):
    charter = _charter(tmp_path)
    with open(cx.inputs_ledger_path(charter), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(inp) + "\n")
    cx.poll_once(str(tmp_path), charter, now=T0, clock=time.time, pid=7,
                 runner_map=runner_map)
    rows, _ = cx.read_rows(cx.runs_path(str(tmp_path)))
    return cx.fold(rows), rows


def test_resolve_args_refuses_missing_undeclared_and_non_matching():
    r = _runner("CMD-A", {"n": r"[1-9]"})
    assert cx.resolve_args(r, {"n": "7"}) == ({"n": "7"}, None)
    assert cx.resolve_args(r, {"n": 7}) == ({"n": "7"}, None)
    assert "missing" in cx.resolve_args(r, {})[1]
    assert "not declared" in cx.resolve_args(r, {"n": "7", "x": "1"})[1]
    assert "does not match" in cx.resolve_args(r, {"n": "77"})[1]
    assert "does not match" in cx.resolve_args(r, {"n": "7; rm -rf /"})[1]
    assert "not a string" in cx.resolve_args(r, {"n": True})[1]
    assert "not a string" in cx.resolve_args(r, {"n": ["7"]})[1]
    plain = cx.Runner("CMD-P", "t", "T", ("-c", "pass"), None, 5, "n")
    assert cx.resolve_args(plain, {}) == ({}, None)
    assert "not declared" in cx.resolve_args(plain, {"n": "1"})[1]


def test_a_value_is_one_argv_element_and_the_witness_path_substitutes(tmp_path):
    folded, rows = _run(tmp_path, _input("inp-a1", "CMD-A", {"n": "7"}),
                        {"CMD-A": _runner("CMD-A", {"n": r"[1-9]"})})
    r = folded["run-inp-a1"]
    assert r["state"] == "verified", r
    assert r["args"] == {"n": "7"}
    assert "art_7.json" in r["detail"]
    assert os.path.exists(os.path.join(str(tmp_path), "data/out/art_7.json"))
    argv = cx._child_argv(_runner("CMD-A", {"n": r"[1-9]"}), "2026-09-19", {"n": "7"})
    assert argv[-1] == "7" and all("<arg:" not in a for a in argv)


def test_a_refused_arg_runs_nothing_and_says_why(tmp_path):
    folded, rows = _run(tmp_path, _input("inp-a2", "CMD-A", {"n": "7; echo pwned"}),
                        {"CMD-A": _runner("CMD-A", {"n": r"[1-9]"})})
    r = folded["run-inp-a2"]
    assert r["state"] == "failed" and "REFUSED" in r["detail"] and "does not match" in r["detail"]
    assert [x["state"] for x in rows] == ["failed"]
    assert not os.path.exists(os.path.join(str(tmp_path), "data/out"))
    folded, _ = _run(tmp_path, _input("inp-a3", "CMD-A", None, nonce="n-other001"),
                     {"CMD-A": _runner("CMD-A", {"n": r"[1-9]"})})
    assert "missing" in folded["run-inp-a3"]["detail"]


def test_the_map_and_the_projection_carry_rules_and_values(tmp_path):
    m = cx.map_rows({"CMD-A": _runner("CMD-A", {"n": r"[1-9]"})})
    assert m["CMD-A"]["args"] == {"n": r"[1-9]"}
    assert cx.map_rows()["CMD-006"]["args"] is None
    _run(tmp_path, _input("inp-a4", "CMD-A", {"n": "3"}),
         {"CMD-A": _runner("CMD-A", {"n": r"[1-9]"})})
    p = rp.project(str(tmp_path), now=T0)
    assert p["recent"][0]["args"] == {"n": "3"}


def test_cmd_007_and_008_admit_exactly_a_component_and_a_module():
    c7 = cx.COMMAND_MAP["CMD-007"]
    for ok in ("1", "9", "10", "34", "50"):
        assert cx.resolve_args(c7, {"component": ok})[1] is None, ok
    for bad in ("0", "51", "007", "34 ", "3.4", "-1", "x"):
        assert cx.resolve_args(c7, {"component": bad})[1], bad
    c8 = cx.COMMAND_MAP["CMD-008"]
    for ok in ("health/watcher.py", "reporting/crew_projection.py", "runtime/x.py"):
        assert cx.resolve_args(c8, {"module": ok})[1] is None, ok
    # "adaptive_apex/health/watcher.py" is ADMITTED: the runner strips the package prefix itself
    assert cx.resolve_args(c8, {"module": "adaptive_apex/health/watcher.py"})[1] is None
    for bad in ("../secrets.py", "health/watcher", "/etc/passwd", "a b.py", "H/x.py", "health/../x.py"):
        assert cx.resolve_args(c8, {"module": bad})[1], bad
    assert "<arg:component>" in c7.artefact and "<today>" in c7.artefact
    assert c8.artefact.startswith("data/runs/selftests/") and "<today>" in c8.artefact
    for cmd in ("CMD-007", "CMD-008"):
        script = cx.COMMAND_MAP[cmd].argv[0]
        assert os.path.exists(os.path.join(cx.REPO, script)), script


def test_parse_envelope_keeps_a_dict_args_and_drops_anything_else():
    env, why = cx.parse_envelope(_input("i", "CMD-A", {"n": "1"}), T0)
    assert why is None and env["args"] == {"n": "1"}
    bad = _input("i", "CMD-A")
    bad["payload"] = json.dumps({**json.loads(bad["payload"]), "args": ["1"]})
    env, why = cx.parse_envelope(bad, T0)
    assert why is None and env["args"] == {}
