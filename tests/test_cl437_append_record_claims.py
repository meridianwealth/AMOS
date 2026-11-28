"""CL-437 (F91, 2026-10-28): a claim on a PROVEN append-only record is recorded,
never exclusive.

A session's WHOLE claim on `MILESTONE_LEDGER.md` made peers' claims WAIT and
refused their addendum commits, although the route lands the ledger only after
the stager's no-HEAD-line-lost proof has run on the committed bytes. The worlds
here are today's three refusals (a peer holds the ledger whole; a session lands
a blob of its own lines only), each with a twin that must still refuse: a code
file claimed whole, and an append-only file the route does NOT prove. The
end-to-end worlds run `tools/safe_commit.py` in a THROWAWAY repository.
"""
from __future__ import annotations

import importlib
import inspect
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from tools import safe_commit as TSC  # noqa: E402

LEDGER = "MILESTONE_LEDGER.md"
HOLDER = ("adaptive-apex-oneclick-prod-49", "F02-GATES-THAT-CANNOT-FAIL")
#: today's three delayed ruling records (CL-437's row): who was refused
REFUSED = [("adaptive-apex-oneclick-prod-e0", "F35-RULING-RECORD"),
           ("adaptive-apex-oneclick-prod-7a", "F116-RECEIPT-CHAIN"),
           ("adaptive-apex-oneclick-prod-c5", "F03-DATA-GATE-GATES-NOTHING")]


def _held(units, who=HOLDER):
    return FCL.fold([{"verb": "claim", "session": who[0], "cluster": who[1],
                      "units": list(units), "on": "2026-10-28"}])


# ------------------------------------------------------------- the class --

def test_every_member_names_a_proof_that_exists_and_the_route_runs_it():
    assert FCL.PROVEN_APPEND_RECORDS, "the class is empty"
    for path, proof in FCL.PROVEN_APPEND_RECORDS.items():
        mod, fn = proof.rsplit(".", 1)
        assert callable(getattr(importlib.import_module(f"adaptive_apex.governance.{mod}"), fn)), proof
    # the ledger's proof is the one the route runs on the bytes it commits
    assert TSC.LEDGER in FCL.PROVEN_APPEND_RECORDS
    fn = FCL.PROVEN_APPEND_RECORDS[TSC.LEDGER].rsplit(".", 1)[1]
    assert f"{fn}(" in inspect.getsource(TSC.ledger_reasons)


def test_membership_is_by_path_and_never_by_suffix_or_rule():
    assert FCL.proven_append_record(LEDGER)
    assert FCL.proven_append_record("./" + LEDGER)
    for other in ("STRATEGY_HISTORY.md", "CLAUDE.md", "docs/MILESTONE_LEDGER.md",
                  "adaptive_apex/governance/fold_claims.py"):
        assert not FCL.proven_append_record(other), other


# ------------------------------------------------------ the claim (WAIT) --

@pytest.mark.parametrize("who", REFUSED)
def test_a_peers_whole_ledger_claim_no_longer_makes_a_claim_wait(who):
    st = _held([LEDGER, "research/R-CL430-daily-join-arms.md"])
    d = FCL.decide(st, who[0], who[1], [LEDGER])
    assert d.verb == "claim" and d.holders == [], d


def test_twin_a_code_file_claimed_whole_still_makes_a_claim_wait():
    st = _held([LEDGER, "adaptive_apex/governance/id_registry.py"])
    d = FCL.decide(st, REFUSED[0][0], REFUSED[0][1],
                   [LEDGER, "adaptive_apex/governance/id_registry.py::CL_DISPOSITION"])
    assert d.verb == "wait" and d.holders == [list(HOLDER)], d


def test_twin_an_unproven_append_only_file_still_makes_a_claim_wait():
    st = _held(["STRATEGY_HISTORY.md"])
    assert FCL.decide(st, *REFUSED[1], ["STRATEGY_HISTORY.md"]).verb == "wait"


# --------------------------------------------------- the commit (REFUSE) --

@pytest.mark.parametrize("who", REFUSED)
def test_a_peers_whole_ledger_claim_no_longer_refuses_a_ledger_commit(who):
    st = _held([LEDGER])
    assert FCL.check_commit(st, who[0], LEDGER, None) == []


def test_twin_a_code_file_claimed_whole_still_refuses_a_commit():
    p = "adaptive_apex/governance/id_registry.py"
    reasons = FCL.check_commit(_held([p]), REFUSED[0][0], p, {"CL_DISPOSITION"})
    assert reasons and "claimed WHOLE" in reasons[0]


def test_twin_an_unproven_append_only_file_still_refuses_a_commit():
    reasons = FCL.check_commit(_held(["STRATEGY_HISTORY.md"]), REFUSED[2][0],
                               "STRATEGY_HISTORY.md", None)
    assert reasons and "claimed WHOLE" in reasons[0]


def test_a_claimed_ledger_still_needs_a_session_to_commit():
    reasons = FCL.check_commit(_held([LEDGER]), None, LEDGER, None)
    assert reasons and "pass --session" in reasons[0]


# --------------------------------------------- end to end, the real route --

def _rm(d):
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(d, onerror=onerr)


HEAD_TEXT = ("# ledger\n\n## Addendum 900 — first (2026-10-28)\n\nbody one\n\n"
             "RULINGS: none.\nFILES: none.\n")
MINE = "\n## Addendum 901 — mine (2026-10-28)\n\nbody two\n\nRULINGS: none.\nFILES: none.\n"


@pytest.fixture
def world(monkeypatch):
    d = tempfile.mkdtemp(prefix="cl437_test_")
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    try:
        def g(*a):
            return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                                  check=True, env=git_env.scrubbed()).stdout.strip()
        g("init", "-q", "-b", "main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"),
                     ("core.autocrlf", "false"), ("commit.gpgsign", "false")):
            g("config", k, v)
        Path(d, LEDGER).write_text(HEAD_TEXT, encoding="utf-8", newline="\n")
        Path(d, "code.py").write_text("def f():\n    return 1\n", encoding="utf-8", newline="\n")
        g("add", LEDGER, "code.py")
        g("commit", "-q", "-m", "base")
        claims = os.path.join(d, "claims.jsonl")
        with open(claims, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"verb": "claim", "session": HOLDER[0], "cluster": HOLDER[1],
                                 "units": [LEDGER, "code.py"], "on": "2026-10-28"}) + "\n")
        yield d, g, claims
    finally:
        _rm(d)


def _route(d, claims, who, *paths_and_flags):
    return TSC.main(["-m", "cl437 world", "--claims", claims, "--session", who,
                     *paths_and_flags], repo=d)


def test_the_route_lands_my_blob_of_my_lines_under_a_peers_whole_ledger_claim(world, capsys):
    d, g, claims = world
    blob = os.path.join(d, "..", os.path.basename(d) + "_blob.md")
    Path(blob).write_text(HEAD_TEXT + MINE, encoding="utf-8", newline="\n")
    try:
        base = g("rev-parse", "HEAD")
        rc = _route(d, claims, REFUSED[0][0], "--mine", "901", "--base", base,
                    "--blob", f"{LEDGER}={blob}", LEDGER)
        out = capsys.readouterr().out
        assert rc == 0 and "COMMITTED" in out, out
        assert "body two" in g("show", f"HEAD:{LEDGER}")
    finally:
        os.remove(blob)


def test_the_proof_still_refuses_a_ledger_that_loses_a_head_line(world, capsys):
    d, g, claims = world
    before = g("rev-parse", "HEAD")
    Path(d, LEDGER).write_text((HEAD_TEXT + MINE).replace("body one\n", ""),
                               encoding="utf-8", newline="\n")
    rc = _route(d, claims, REFUSED[1][0], "--mine", "901", LEDGER)
    out = capsys.readouterr().out
    assert rc == 1 and "REFUSED: MILESTONE_LEDGER.md" in out, out
    assert g("rev-parse", "HEAD") == before


def test_twin_the_route_still_refuses_a_code_file_a_peer_claimed_whole(world, capsys):
    d, g, claims = world
    before = g("rev-parse", "HEAD")
    Path(d, "code.py").write_text("def f():\n    return 2\n", encoding="utf-8", newline="\n")
    rc = _route(d, claims, REFUSED[2][0], "code.py")
    out = capsys.readouterr().out
    assert rc == 1 and "claimed WHOLE" in out, out
    assert g("rev-parse", "HEAD") == before


# ------------------------------------------ seeded worlds, claims and commits --

def test_300_seeded_worlds_the_ledger_never_blocks_and_every_other_file_still_does():
    """Random sessions claim random unit sets over the ledger, a code file's
    functions and whole files, then try to commit. Expected, from the old rules
    with the ledger removed: a ledger unit never makes a claim wait or a commit
    refuse; every other collision reads exactly as before."""
    import random
    files = [LEDGER, "a.py", "b.md", "STRATEGY_HISTORY.md"]
    units = [LEDGER, "a.py", "a.py::f", "a.py::g", "b.md", "STRATEGY_HISTORY.md"]
    sessions = [f"s{i}" for i in range(4)]
    checked = 0
    for seed in range(300):
        rnd = random.Random(seed)
        rows = []
        for s in sessions:
            if rnd.random() < 0.7:
                rows.append({"verb": "claim", "session": s, "cluster": "C" + s,
                             "units": rnd.sample(units, rnd.randint(1, 3)), "on": "2026-10-28"})
        st = FCL.fold(rows)
        other = {s: [u for r in rows if r["session"] != s for u in r["units"]] for s in sessions}
        for s in sessions:
            want = rnd.sample(units, rnd.randint(1, 2))
            d = FCL.decide(st, s, "C" + s, want)
            mine = st.active.get((s, "C" + s))
            union = set(mine.units if mine else ()) | set(want)
            expect = bool(FCL.overlap([u for u in union if FCL.split_unit(u)[0] != LEDGER],
                                      [u for u in other[s] if FCL.split_unit(u)[0] != LEDGER]))
            assert (d.verb != "claim") == expect, (seed, s, want, d)
            for f in files:
                touched = None if not f.endswith(".py") else {"f"}
                why = FCL.check_commit(st, s, f, touched)
                if f == LEDGER:
                    assert why == [], (seed, s, why)
                elif any(FCL.split_unit(u)[0] == f and FCL.split_unit(u)[1] is None
                         for u in other[s]):
                    assert any("claimed WHOLE" in w for w in why), (seed, s, f, why)
                checked += 1
    assert checked == 300 * len(sessions) * len(files)
