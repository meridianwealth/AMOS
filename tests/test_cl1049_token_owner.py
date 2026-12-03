"""F274 / CL-1049: a process the estate starts under an S4U scheduled task owns what it makes as BUILTIN\\Administrators
(measured: the newest 3,000 files under data/ on 2026-12-03, 2,979 of them), so a `tempfile.mkdtemp` folder it makes
(DACL SYSTEM, Administrators, OWNER RIGHTS) opens for no ordinary session of the same user, and nothing removes it.
`adaptive_apex.token_owner.own_as_user` sets the process's default owner to its own user SID at package import.

research/R-CL1049-s4u-default-owner.md.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
USER = "S-1-5-21-1-2-3-1002"
ADMINS = "S-1-5-32-544"


class _Token:
    """A token reading and a setter, so the decision is planted without an S4U task."""

    def __init__(self, owner, user=USER, refuse=None):
        self.owner, self.user, self.refuse, self.calls = owner, user, refuse, []

    def read(self):
        return {"user": self.user, "owner": self.owner}

    def set_owner(self, sid):
        self.calls.append(sid)
        if self.refuse is not None:
            return self.refuse
        self.owner = sid
        return 0


def test_plant_red_an_administrators_owned_token_is_set_to_its_user():
    """THE PLANT (RED on HEAD: the module does not exist). The S4U shape: default owner Administrators."""
    from adaptive_apex import token_owner as T
    tok = _Token(ADMINS)
    res = T.own_as_user(read=tok.read, set_owner=tok.set_owner)
    assert tok.calls == [USER]
    assert res["state"] == "set" and res["was"] == ADMINS and res["now"] == USER


def test_twin_green_a_token_already_owned_by_its_user_is_left_alone():
    """THE TWIN: the interactive shape. Nothing is set."""
    from adaptive_apex import token_owner as T
    tok = _Token(USER)
    res = T.own_as_user(read=tok.read, set_owner=tok.set_owner)
    assert tok.calls == [] and res["state"] == "unchanged"


def test_a_refused_set_is_reported_and_never_raises():
    from adaptive_apex import token_owner as T
    tok = _Token(ADMINS, refuse=1307)          # ERROR_INVALID_OWNER
    res = T.own_as_user(read=tok.read, set_owner=tok.set_owner)
    assert res["state"] == "refused" and res["error"] == 1307 and res["now"] == ADMINS


def test_an_unreadable_token_is_unknown_and_sets_nothing():
    from adaptive_apex import token_owner as T

    def boom():
        raise OSError("no token")
    res = T.own_as_user(read=boom, set_owner=lambda sid: pytest.fail("set without a reading"))
    assert res["state"] == "unknown"


def test_the_package_import_records_its_result():
    """Every process that imports the package has acted once, and says what it did."""
    import adaptive_apex
    from adaptive_apex import token_owner as T
    assert adaptive_apex.TOKEN_OWNER is T.LAST, "a planted call overwrote the real record"
    assert T.LAST["state"] in ({"set", "unchanged"} if os.name == "nt" else {"unsupported"}), T.LAST


@pytest.mark.skipif(os.name != "nt", reason="Windows token")
def test_real_token_reads_and_this_process_owns_what_it_makes_as_its_user():
    """On the real token, whatever logon this suite runs under (the 02:30 nightly runs it as S4U): after the package
    import, a mkdtemp folder this process makes is owned by its own user SID."""
    from adaptive_apex import token_owner as T
    t = T.read_token()
    assert t["user"].startswith("S-1-5-21-")
    assert t["owner"] == t["user"], T.LAST
    d = tempfile.mkdtemp(prefix="cl1049-")
    try:
        assert T.path_owner(d) == t["user"]
    finally:
        os.rmdir(d)


@pytest.mark.skipif(os.name != "nt", reason="Windows token")
def test_a_child_that_never_imports_the_package_still_owns_as_the_user():
    """A plain child (no adaptive_apex import) makes a folder; it is owned by the user: the child's token is a copy of
    this process's, default owner included."""
    from adaptive_apex import token_owner as T
    code = "import tempfile,sys;sys.stdout.write(tempfile.mkdtemp(prefix='cl1049c-'))"
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout
    try:
        assert T.path_owner(out) == T.read_token()["user"]
    finally:
        os.rmdir(out)
