"""F280 / CL-1129, R-CL1129-1 option O2 (RULED by Hussain 2026-12-22, ledger addendum 1863, "yes"):
the live IBKR account id leaves the tracked config for `IBKR_ACCOUNT_ID` (the environment, then the live
tree's untracked `.env`), and every reader and the one writer follow it.

PLANTS (red on HEAD d58b83b22): the tracked config still carries a value; the order path, the backfill and the
G4 guard cannot see an id held only in the home; the probe writes the id into the config.
TWINS (green on HEAD and after): the environment wins over `.env`; the writer keeps every other line and only
an EXACT key; an explicit caller value still works; an explicit `env` mapping reads no file.

S11: only synthetic ids appear here, and no assertion compares a value read from the real config, so a
failure can never print the live id (`has_value` is a bool before it is asserted).
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SYN = "U0000017"      # synthetic, shape only
SYN2 = "U0000029"


def _probe():
    spec = importlib.util.spec_from_file_location("ibkr_probe_prepare_t", REPO / "scripts" / "ibkr_probe_prepare.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _backfill():
    spec = importlib.util.spec_from_file_location("ibkr_backfill_t", REPO / "tools" / "ibkr_backfill.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- plants

def test_plant_tracked_config_holds_no_account_id():
    ib = (yaml.safe_load((REPO / "config" / "system.yaml").read_text(encoding="utf-8")) or {}).get("ibkr") or {}
    has_value = ib.get("account_id") is not None
    assert not has_value, "config/system.yaml ibkr.account_id carries a value (withheld): O2 keeps it null"
    assert ib.get("account_id_env_var") == "IBKR_ACCOUNT_ID"


def test_plant_order_path_reads_the_home(monkeypatch):
    from adaptive_apex.execution import live_factory
    monkeypatch.setenv("IBKR_ACCOUNT_ID", SYN)
    ad = live_factory._build_live_adapter("ibkr", {"gateway_url": "https://127.0.0.1:5000", "account_id": None,
                                                   "account_id_env_var": "IBKR_ACCOUNT_ID"})
    assert ad.state.cfg.account_id == SYN


def test_plant_resolver_reads_dotenv_when_environment_lacks_it(monkeypatch, tmp_path):
    from adaptive_apex.connectors import ibkr_account
    monkeypatch.delenv("IBKR_ACCOUNT_ID", raising=False)
    env = tmp_path / ".env"
    env.write_text(f"OTHER=1\nIBKR_ACCOUNT_ID={SYN}\n", encoding="utf-8")
    assert ibkr_account.account_id({"account_id": None}, path=env) == SYN


def test_plant_backfill_reads_the_home(monkeypatch):
    monkeypatch.setenv("IBKR_ACCOUNT_ID", SYN)
    reads_home = _backfill()._account() == SYN      # a bool: on HEAD this reader returned the REAL id (S11)
    assert reads_home, "tools/ibkr_backfill.py _account did not read IBKR_ACCOUNT_ID (its value withheld)"


def test_plant_guard_arms_from_the_live_dotenv(monkeypatch, tmp_path):
    from adaptive_apex.governance import backup as B
    monkeypatch.delenv("IBKR_ACCOUNT_ID", raising=False)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "system.yaml").write_text("ibkr:\n  account_id: null\n", encoding="utf-8")
    (tmp_path / ".env").write_text(f"IBKR_ACCOUNT_ID={SYN}\n", encoding="utf-8")
    assert B.private_values(str(tmp_path)) == (SYN,)


def test_plant_probe_writes_the_home_not_the_config(tmp_path):
    cfg = tmp_path / "system.yaml"
    cfg.write_text("# kept comment\nibkr:\n  account_id: null\n  symbol_to_conid:\n    SGLN: \"1\"\n",
                   encoding="utf-8")
    env = tmp_path / ".env"
    _probe().record_probe_values(cfg, SYN, "SGLN", "86656185", env_path=env)
    text = cfg.read_text(encoding="utf-8")
    assert SYN not in text and "# kept comment" in text
    assert (yaml.safe_load(text)["ibkr"]["symbol_to_conid"]["SGLN"]) == "86656185"
    assert yaml.safe_load(text)["ibkr"]["account_id"] is None
    from adaptive_apex import secret_env
    assert secret_env.from_env_file(env).get("IBKR_ACCOUNT_ID") == SYN


def test_plant_probe_moves_the_id_a_commit_carried(tmp_path):
    from adaptive_apex.governance import git_env
    repo = tmp_path / "r"
    (repo / "config").mkdir(parents=True)
    (repo / "config" / "system.yaml").write_text(f'ibkr:\n  account_id: "{SYN}"\n', encoding="utf-8")
    for args in (["init", "-q"], ["add", "config/system.yaml"],
                 ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "c"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, env=git_env.scratch_env(tmp_path),
                       capture_output=True)
    assert _probe().account_from_commit(repo, "HEAD") == SYN


# ---------------------------------------------------------------- twins

def test_twin_environment_wins_over_dotenv(monkeypatch, tmp_path):
    from adaptive_apex.connectors import ibkr_account
    env = tmp_path / ".env"
    env.write_text(f"IBKR_ACCOUNT_ID={SYN2}\n", encoding="utf-8")
    monkeypatch.setenv("IBKR_ACCOUNT_ID", SYN)
    assert ibkr_account.account_id({}, path=env) == SYN


def test_twin_explicit_section_value_when_home_empty_and_none_otherwise(monkeypatch, tmp_path):
    from adaptive_apex.connectors import ibkr_account
    monkeypatch.delenv("IBKR_ACCOUNT_ID", raising=False)
    missing = tmp_path / "no.env"
    assert ibkr_account.account_id({"account_id": SYN}, path=missing) == SYN
    assert ibkr_account.account_id({"account_id": None}, path=missing) is None
    assert ibkr_account.masked(SYN) == "U0…17" and SYN not in ibkr_account.masked(SYN)


def test_twin_writer_keeps_every_other_line_and_an_exact_key(tmp_path):
    from adaptive_apex import secret_env
    env = tmp_path / ".env"
    before = ("# c\r\nIBKR_ACCOUNT_ID_OLD=keep\r\nIBKR_ACCOUNT_ID=U0000001\r\nKRAKEN_API_KEY=x=y\r\n"
              "export IBKR_ACCOUNT_ID=U0000002\r\n")
    env.write_bytes(before.encode("utf-8"))
    assert secret_env.set_value("IBKR_ACCOUNT_ID", SYN, path=env) == len(SYN)
    after = env.read_bytes().decode("utf-8")
    assert after == "# c\r\nIBKR_ACCOUNT_ID_OLD=keep\r\nIBKR_ACCOUNT_ID=" + SYN + "\r\nKRAKEN_API_KEY=x=y\r\n"
    got = secret_env.from_env_file(env)
    assert got["IBKR_ACCOUNT_ID"] == SYN and got["IBKR_ACCOUNT_ID_OLD"] == "keep" and got["KRAKEN_API_KEY"] == "x=y"


def test_twin_writer_creates_and_refuses_without_the_value(tmp_path):
    from adaptive_apex import secret_env
    env = tmp_path / "sub" / ".env"
    secret_env.set_value("IBKR_ACCOUNT_ID", SYN, path=env)
    assert secret_env.from_env_file(env) == {"IBKR_ACCOUNT_ID": SYN}
    bad = "U00\n00017"
    with pytest.raises(ValueError) as e:
        secret_env.set_value("IBKR_ACCOUNT_ID", bad, path=env)
    assert bad not in str(e.value) and "U00" not in str(e.value)


def test_plant_a_test_cannot_write_the_live_dotenv():
    """Measured 2026-12-23: a test calling the probe with no path appended a synthetic id to the LIVE `.env`.
    Under pytest the one writer refuses the live file; nothing is written."""
    from adaptive_apex import secret_env
    live = secret_env.env_file_path()

    def mark():                          # stat only: a test never reads the credential store's content
        if not live.is_file():
            return None
        st = live.stat()
        return (st.st_size, st.st_mtime_ns)
    before = mark()
    with pytest.raises(PermissionError):
        secret_env.set_value("IBKR_ACCOUNT_ID", SYN)
    assert mark() == before


def test_twin_explicit_env_mapping_reads_no_file(tmp_path):
    from adaptive_apex.governance import backup as B
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "system.yaml").write_text("ibkr:\n  account_id: null\n", encoding="utf-8")
    (tmp_path / ".env").write_text(f"IBKR_ACCOUNT_ID={SYN}\n", encoding="utf-8")
    assert B.private_values(str(tmp_path), env={}) == ()
    assert B.private_values(str(tmp_path), env={}, env_file=str(tmp_path / ".env")) == (SYN,)
    assert B.private_values(str(tmp_path), env={"IBKR_ACCOUNT_ID": SYN2}) == (SYN2,)
