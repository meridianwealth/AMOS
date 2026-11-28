r"""`G11 CP-ENV-DOTENV` — the credential is found where it lives, and never leaks.

The row's pin: *"the daily fee arm produces a FEE row, not just a public-quote
row, and the nightly COST DRIFT line stops reading SKIPPED."* That was verified
live on 2026-09-26 against Kraken's own TradeVolume endpoint (addendum 433); what
is pinned here is the reader's contract, because the defect it closes was a
reader looking in the wrong place and saying nothing.

`scripts/mc_secret_env.py` sweeps the file SHAPES — comments, blanks, `export`,
quotes, `=` inside a value, duplicate keys, prefix-colliding keys — over 3,000
generated files with sentinel values, and asserts no sentinel reaches any output.
These tests hold the named cases.
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex import secret_env as se

KRAKEN_KEYS = ("KRAKEN_API_KEY", "KRAKEN_API_SECRET")


@pytest.fixture()
def env_file(tmp_path):
    def write(text: str):
        p = tmp_path / ".env"
        p.write_text(text, encoding="utf-8")
        return p
    return write


# ─────────────────────────────── clause 1: the environment wins

def test_an_exported_value_wins_over_the_file(env_file, monkeypatch):
    """The standard dotenv contract, and load-bearing here: CI and the daemon
    manager set credentials explicitly, and a file silently overriding them
    would make a scheduled run disagree with a manual one."""
    p = env_file("MC_KEY=from_file\n")
    monkeypatch.setenv("MC_KEY", "from_environment")
    assert se.get("MC_KEY", path=p) == "from_environment"


def test_the_file_is_used_when_the_environment_is_silent(env_file, monkeypatch):
    p = env_file("MC_KEY=from_file\n")
    monkeypatch.delenv("MC_KEY", raising=False)
    assert se.get("MC_KEY", path=p) == "from_file"


def test_load_into_environ_never_overwrites_and_reports_lengths(env_file, monkeypatch):
    p = env_file("MC_A=aaaa\nMC_B=bbbbbb\n")
    monkeypatch.setenv("MC_A", "already_set")
    monkeypatch.delenv("MC_B", raising=False)
    loaded = se.load_into_environ(("MC_A", "MC_B"), path=p)
    assert loaded == {"MC_B": 6}, "MC_A was already set and must not be touched"
    assert os.environ["MC_A"] == "already_set"
    assert os.environ["MC_B"] == "bbbbbb"


# ─────────────────────────────── clause 2: an EXACT key match

@pytest.mark.parametrize("decoy", ["MC_KEY_OLD", "MC_KEY_BACKUP", "MC_KEY2",
                                   "XMC_KEY", "PREFIX_MC_KEY"])
def test_a_prefix_or_suffix_colliding_key_never_satisfies_the_real_one(
        env_file, monkeypatch, decoy):
    """**THE DEFECT `market_data._api_key` HAS.** It matches with
    `startswith`, so a backup key listed first wins."""
    monkeypatch.delenv("MC_KEY", raising=False)
    p = env_file(f"{decoy}=decoy_value\nMC_KEY=real_value\n")
    assert se.get("MC_KEY", path=p) == "real_value"
    p2 = env_file(f"{decoy}=decoy_value\n")
    assert se.get("MC_KEY", path=p2) is None


# ─────────────────────────────── clause 3: nothing leaks

def test_require_raises_naming_the_key_and_never_a_value(env_file, monkeypatch):
    monkeypatch.delenv("MC_ABSENT", raising=False)
    p = env_file("MC_OTHER=a_secret_value_that_must_not_appear\n")
    with pytest.raises(se.SecretAbsent) as exc:
        se.require("MC_ABSENT", path=p)
    text = str(exc.value) + repr(exc.value)
    assert "MC_ABSENT" in text
    assert "a_secret_value_that_must_not_appear" not in text


def test_present_reports_lengths_and_absent_reports_names(env_file, monkeypatch):
    monkeypatch.delenv("MC_KEY", raising=False)
    monkeypatch.delenv("MC_GONE", raising=False)
    p = env_file("MC_KEY=0123456789\n")
    assert se.present(("MC_KEY", "MC_GONE"), path=p) == {"MC_KEY": 10}
    assert se.absent(("MC_KEY", "MC_GONE"), path=p) == ["MC_GONE"]
    assert "0123456789" not in repr(se.present(("MC_KEY",), path=p))


# ─────────────────────────────── the shapes a .env file actually takes

@pytest.mark.parametrize("line,expected", [
    ("MC_KEY=plain", "plain"),
    ("MC_KEY='single quoted'", "single quoted"),
    ('MC_KEY="double quoted"', "double quoted"),
    ("export MC_KEY=exported", "exported"),
    ("  MC_KEY=leading space  ", "leading space"),
    ("MC_KEY=has=equals=inside", "has=equals=inside"),
    ("MC_KEY=", None),
])
def test_the_shapes_a_dotenv_file_takes(env_file, monkeypatch, line, expected):
    """`=` inside a value matters concretely: `KRAKEN_API_SECRET` is 88
    characters of base64 and base64 pads with `=`."""
    monkeypatch.delenv("MC_KEY", raising=False)
    p = env_file(f"# a comment\n\n{line}\n")
    assert se.get("MC_KEY", path=p) == expected


def test_a_later_line_wins_as_a_shell_would_resolve_it(env_file, monkeypatch):
    monkeypatch.delenv("MC_KEY", raising=False)
    p = env_file("MC_KEY=first\nMC_KEY=second\n")
    assert se.get("MC_KEY", path=p) == "second"


def test_an_empty_value_counts_as_absent(env_file, monkeypatch):
    """A key exported as the empty string is not a credential."""
    monkeypatch.delenv("MC_KEY", raising=False)
    p = env_file("MC_KEY=\n")
    assert se.get("MC_KEY", path=p) is None
    assert se.absent(("MC_KEY",), path=p) == ["MC_KEY"]


def test_an_absent_file_is_an_absence_and_not_a_crash(tmp_path, monkeypatch):
    """`market_data._api_key` raises `FileNotFoundError` from `read_text` when
    there is no `.env`, which reads as a bug rather than as "no credential
    configured"."""
    monkeypatch.delenv("MC_KEY", raising=False)
    missing = tmp_path / "not_here"
    assert se.from_env_file(missing) == {}
    assert se.get("MC_KEY", path=missing) is None


# ─────────────────────────────── the live fact, reported safely

def test_this_repo_resolves_both_kraken_credentials():
    """**The row's whole premise**, asserted by LENGTH and presence only.

    Addendum 360 recorded `KRAKEN_API_KEY` at 56 characters and
    `KRAKEN_API_SECRET` at 88, both sitting in `.env` while the fee arm read
    only the process environment. Skipped by ABSENCE so a machine without the
    file is not a failure.
    """
    if se.absent(KRAKEN_KEYS):
        pytest.skip("no Kraken credentials on this machine; skipped by absence")
    lengths = se.present(KRAKEN_KEYS)
    assert lengths["KRAKEN_API_KEY"] > 20
    assert lengths["KRAKEN_API_SECRET"] > 40


# ─────────────────────────────── a known defect, pinned rather than fixed

def test_the_older_reader_now_reads_through_secret_env(tmp_path, monkeypatch):
    """RETIRED BY FUNCTION IDENTITY, 2026-10-17 (CL-244's release model,
    ledger addendum 717/783, session prod-c5): this node was
    `test_the_older_reader_still_has_its_prefix_defect`, which pinned
    `data_vendors/market_data.py::_api_key`'s `startswith` match (a backup key
    listed first won) and said of itself *"If that reader is ever fixed this
    test should start failing and be retired deliberately"*. It started
    failing when the reader was re-pointed through `secret_env` so that a
    frozen release beside the repo — which carries no `.env` — reads the LIVE
    tree's file; the prefix defect went with it. The twin below pins the
    repaired behaviour on the same planted file, so the defect cannot return
    unnoticed.
    """
    from adaptive_apex.data_vendors import market_data as md

    monkeypatch.delenv("EODHD_API_KEY", raising=False)
    (tmp_path / ".env").write_text(
        "EODHD_API_KEY_BACKUP=the_wrong_one\nEODHD_API_KEY=the_right_one\n",
        encoding="utf-8")
    monkeypatch.setattr(md, "REPO", tmp_path)

    assert md._api_key() == "the_right_one"
    assert se.get("EODHD_API_KEY", path=tmp_path / ".env") == "the_right_one"
    # and the reader asks for ITS root's live tree: a release stamp under
    # that root sends it to the live tree's `.env`, not the release's
    live = tmp_path / "live"
    live.mkdir()
    (live / ".env").write_text("EODHD_API_KEY=from_the_live_tree\n", encoding="utf-8")
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "RELEASE.json").write_text(
        '{"release_id": "r20261017-abcdef0", "commit": "abcdef0", "live_root": %s}'
        % __import__("json").dumps(str(live)), encoding="utf-8")
    monkeypatch.setattr(md, "REPO", rel)
    assert md._api_key() == "from_the_live_tree"


# ─────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-prefix-match"], True),
    (["--plant-file-wins"], True),
    (["--plant-leak-in-error"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_secret_env.py",
         "--worlds", "400", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
