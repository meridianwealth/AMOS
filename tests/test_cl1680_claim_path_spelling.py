"""F91 / CL-1680 (session A12, 2026-12-24): a claim on a vault file guards it under EVERY spelling.

The defect, measured by session A11 on the live claims ledger (research/data/R-F247-vault-spelling/repro.txt):
`fold_claims.norm_path` canonicalised only slashes and ``./``, so the vault register claimed as
``C:/Users/.../AMOS-vault/05-build/open-items.md`` or ``vault:05-build/open-items.md`` was a different unit
from ``05-build/open-items.md`` - the spelling `safe_commit --repo <vault>` asks `check_commit` with. `overlap`
found no collision between any two spellings, and a holder of the absolute or ``vault:`` spelling was not
protected from a peer's vault commit. Note: research/R-CL1680-claim-path-spelling.md.

RED plant: the three spellings of one vault file are ONE unit - they overlap, and `check_commit` under the
commit route's spelling refuses a peer whichever spelling the holder claimed with. A claim spelled with an
absolute path no commit is checked under is refused at claim time, never granted to guard nothing.
GREEN twin: a repo-relative path keeps its spelling, two different files never collide, and a path outside
every known root is left as given.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.governance import fold_claims as FC
from adaptive_apex.governance import vault_path as VP


def _vault(tmp_path, monkeypatch) -> Path:
    v = tmp_path / VP.HOME_PARTS[-1]
    (v / "05-build").mkdir(parents=True)
    (v / "05-build" / "open-items.md").write_text("x\n", encoding="utf-8")
    monkeypatch.setenv(VP.ENV, str(v))
    for k in VP.AGREEING_ENVS:
        monkeypatch.delenv(k, raising=False)
    return v


def _spellings(v: Path):
    absolute = str(v / "05-build" / "open-items.md")
    return ["05-build/open-items.md",
            "vault:05-build/open-items.md",
            absolute,                                   # backslashes on Windows
            absolute.replace("\\", "/"),
            # the ROOT case-changed, as a Windows path may be typed; the vault-relative part is git's, kept
            str(v).replace("\\", "/").upper() + "/05-build/open-items.md"]


def _state(holder_units, session="A3", cluster="F268"):
    st = FC.State()
    st.active[(session, cluster)] = FC.Holding(session=session, cluster=cluster, units=set(holder_units))
    return st


# ---------------------------------------------------------------------------- RED plants


def test_every_spelling_of_a_vault_file_norms_to_the_commit_routes_spelling(tmp_path, monkeypatch):
    v = _vault(tmp_path, monkeypatch)
    assert {FC.norm_path(s) for s in _spellings(v)} == {"05-build/open-items.md"}


def test_any_two_spellings_of_the_register_overlap(tmp_path, monkeypatch):
    v = _vault(tmp_path, monkeypatch)
    sp = _spellings(v)
    for a in sp:
        for b in sp:
            assert FC.overlap([a], [b]) == {a}, (a, b)


@pytest.mark.parametrize("which", range(5))
def test_the_commit_route_refuses_a_peer_whichever_spelling_the_holder_claimed(tmp_path, monkeypatch, which):
    v = _vault(tmp_path, monkeypatch)
    st = _state([_spellings(v)[which]])
    # safe_commit asks with the path relative to --repo <vault> (safe_commit.py, `FCL.check_commit(st, session, p`)
    reasons = FC.check_commit(st, "A11", "05-build/open-items.md", None)
    assert any("claimed WHOLE by A3/F268" in r for r in reasons), reasons
    assert FC.check_commit(st, "A3", "05-build/open-items.md", None) == []


def test_a_claim_written_canonical_through_the_claim_route(tmp_path, monkeypatch):
    v = _vault(tmp_path, monkeypatch)
    ledger = tmp_path / "claims.jsonl"
    FC.claim(str(ledger), "A12", "F91-X", [str(v / "05-build" / "open-items.md")], head="h", on="2026-12-24")
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert rows[-1]["units"] == ["05-build/open-items.md"]
    # and a peer asking under the `vault:` spelling WAITS on it, never granted beside it
    out = FC.claim(str(ledger), "A11", "F247-X", ["vault:05-build/open-items.md"], head="h", on="2026-12-24")
    st = FC.fold(FC.load(str(ledger)))
    assert ("A11", "F247-X") not in st.active, out


def test_an_absolute_path_outside_every_known_root_is_refused_at_claim_time(tmp_path, monkeypatch):
    _vault(tmp_path, monkeypatch)
    stray = str(tmp_path / "elsewhere" / "open-items.md")
    bad = FC.validate_units([stray])
    assert bad and "absolute" in bad[0], bad
    assert FC.validate_units(["vault:"]) and "no path" in FC.validate_units(["vault:"])[0]


# ---------------------------------------------------------------------------- GREEN twins


def test_repo_relative_paths_keep_their_spelling(tmp_path, monkeypatch):
    _vault(tmp_path, monkeypatch)
    for p in ("adaptive_apex/governance/fold_claims.py", "MILESTONE_LEDGER.md", "05-build/open-items.md"):
        assert FC.norm_path(p) == p
    assert FC.norm_path("./tools/fold_claim.py") == "tools/fold_claim.py"
    assert FC.norm_path("adaptive_apex\\governance\\x.py") == "adaptive_apex/governance/x.py"
    assert FC.validate_units(["adaptive_apex/governance/fold_claims.py::norm_path"]) == []


def test_two_different_vault_files_never_collide(tmp_path, monkeypatch):
    v = _vault(tmp_path, monkeypatch)
    a = str(v / "05-build" / "open-items.md")
    assert FC.overlap([a], ["vault:05-build/fault-build-order.md"]) == set()
    st = _state(["vault:05-build/fault-build-order.md"])
    assert FC.check_commit(st, "A11", "05-build/open-items.md", None) == []


def test_a_path_outside_every_root_is_left_as_given(tmp_path, monkeypatch):
    _vault(tmp_path, monkeypatch)
    stray = str(tmp_path / "elsewhere" / "open-items.md").replace("\\", "/")
    assert FC.norm_path(stray) == stray
    assert FC.overlap([stray], ["05-build/open-items.md"]) == set()
