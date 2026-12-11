"""F121 / CL-1387: the suite holds no credential, and a failing test's report shows none.

Plants (RED on 1fbc6563, before the fix): a child pytest, loading this repository's conftest, runs two
failing tests whose last frame is `subprocess.run(..., env=...)`, so pytest's long traceback prints the
`env` argument. The child carries a fake credential-named variable and a fake ordinary one, both named to
sort FIRST so they fall inside pytest's truncated argument repr.

  test_plant_a_credential_in_the_environment_is_not_printed   RED on HEAD: the value was printed
  test_plant_a_credential_put_back_by_code_is_scrubbed        RED on HEAD: the value was printed
  test_twin_an_ordinary_variable_is_still_printed            GREEN both: debug arguments still shown

Every value here is a fake made for the test; no real credential is read or printed.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import credential_law as CL

ROOT = Path(__file__).resolve().parents[1]
FAKE_NAME = "AAA_PLANT1387_API_KEY"
FAKE_VALUE = "zq7plantSECRETvalue"
PLAIN_NAME = "AAA_PLANT1387_SETTING"
PLAIN_VALUE = "zq7plantVISIBLEvalue"

CHILD_TESTS = '''
import os, subprocess, sys
from pathlib import Path

def test_env_inherited():
    subprocess.run([sys.executable, "-c", "raise SystemExit(3)"], env=dict(os.environ), check=True)

def test_env_put_back():
    env = dict(os.environ)
    env["AAA_PLANT1387_API_KEY"] = Path(__file__).with_name("value.txt").read_text()
    subprocess.run([sys.executable, "-c", "raise SystemExit(3)"], env=env, check=True)
'''


@pytest.fixture(scope="module")
def child_output(tmp_path_factory) -> dict:
    d = tmp_path_factory.mktemp("cl1387")
    (d / "test_child_1387.py").write_text(CHILD_TESTS, encoding="utf-8")
    (d / "value.txt").write_text(FAKE_VALUE, encoding="utf-8")
    # the child gets only the fakes: no real credential-named variable, even on a tree without the fix
    env = {k: v for k, v in os.environ.items() if not CL.secret_var(k)}
    env.update({FAKE_NAME: FAKE_VALUE, PLAIN_NAME: PLAIN_VALUE, "PYTHONPATH": str(ROOT)})
    env.pop("PYTEST_ADDOPTS", None)
    out = {}
    for node in ("test_env_inherited", "test_env_put_back"):
        r = subprocess.run([sys.executable, "-m", "pytest", "-p", "conftest", "-q", "-p", "no:cacheprovider",
                            f"test_child_1387.py::{node}"], cwd=d, env=env, capture_output=True, text=True,
                           timeout=300)
        out[node] = r.stdout + r.stderr
        assert "1 failed" in out[node], out[node][-2000:].replace(FAKE_VALUE, "<plant>")
    return out


def test_plant_a_credential_in_the_environment_is_not_printed(child_output):
    assert FAKE_VALUE not in child_output["test_env_inherited"]


def test_plant_a_credential_put_back_by_code_is_scrubbed(child_output):
    text = child_output["test_env_put_back"]
    assert FAKE_VALUE not in text
    assert "<secret>" in text


def test_twin_an_ordinary_variable_is_still_printed(child_output):
    assert PLAIN_VALUE in child_output["test_env_inherited"]


def test_withhold_drops_credential_names_and_returns_values_only():
    env = {"GITHUB_TOKEN": "abcdefgh", "IBKR_PASS": "hunter22", "SHORT_KEY": "ab", "PATH": "/bin",
           "KEY": "loopvar", "MY_SETTING": "x"}
    vals = CL.withhold(env)
    assert sorted(vals) == ["abcdefgh", "hunter22"]          # the short value is withheld but not listed
    assert env == {"PATH": "/bin", "KEY": "loopvar", "MY_SETTING": "x"}


def test_this_suite_process_holds_no_credential_named_variable():
    assert [k for k in os.environ if CL.secret_var(k)] == []
