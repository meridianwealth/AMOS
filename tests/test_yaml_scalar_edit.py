"""CL-102 (F22 `HARNESS-HYGIENE`, 2026-10-09): a value can be set in a
hand-commented YAML file without losing a comment, and an edit that cannot be
made provably is refused rather than written."""

import os
import random
import shutil
import sys

import pytest
import yaml

from adaptive_apex.governance.yaml_scalar_edit import (
    EditRefused, set_scalars, write_scalars)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL = os.path.join(REPO, "config", "system.yaml")


def _comments(text):
    return sum(1 for ln in text.splitlines() if ln.lstrip().startswith("#"))


def _real():
    with open(REAL, encoding="utf-8", newline="") as fh:
        return fh.read()


@pytest.mark.parametrize("edits", [
    {("ibkr", "account_id"): "U99999999"},
    {("ibkr", "symbol_to_conid", "SGLN"): "11111111"},
    {("ibkr", "symbol_to_conid", "NEWSYM"): "22222222"},
    {("ibkr", "account_id"): None},
])
def test_the_real_config_keeps_every_comment(edits):
    text = _real()
    new = set_scalars(text, edits)
    assert _comments(new) == _comments(text) > 100
    parsed = yaml.safe_load(new)
    for path, value in edits.items():
        node = parsed
        for k in path:
            node = node[k]
        assert node == value
    changed = [a for a, b in zip(text.splitlines(), new.splitlines()) if a != b]
    assert len(changed) <= 1


def test_safe_dump_is_what_lost_them():
    """The writer this replaces, measured on the same file: kept for the
    record of why, and so a future 'simplification' back to a dump fails."""
    text = _real()
    dumped = yaml.safe_dump(yaml.safe_load(text), sort_keys=False)
    assert _comments(dumped) == 0 < _comments(text)


def test_an_unchanged_value_changes_nothing():
    text = _real()
    current = yaml.safe_load(text)["ibkr"]["account_id"]
    assert set_scalars(text, {("ibkr", "account_id"): current}) == text


@pytest.mark.parametrize("doc,edits,why", [
    ("a: {b: 1, c: 2}\n", {("a", "b"): 5}, "flow mapping"),
    ("a:\n  b: 1\n  b: 2\n", {("a", "b"): 5}, "appears 2 times"),
    ("a:\n  b:\n    c: 1\n", {("a", "b"): 5}, "not a scalar"),
    ("a:\n  b: 1\n", {("x", "y"): 5}, "only a leaf may be added"),
    ("a:\n  b: >\n    one\n    two\n", {("a", "b"): "z"}, "spans lines"),
    ("- a\n- b\n", {("a",): 1}, "not a mapping"),
    ("a:\n  b: 1\n", {("a", "b"): [1, 2]}, "only scalars"),
])
def test_a_shape_it_cannot_edit_provably_is_refused_by_name(doc, edits, why):
    with pytest.raises(EditRefused, match=why):
        set_scalars(doc, edits)


def test_a_comment_on_the_replaced_line_stays():
    doc = "ib:\n  # why this matters\n  id: \"old\"  # set by the probe\n"
    new = set_scalars(doc, {("ib", "id"): "new"})
    assert new == "ib:\n  # why this matters\n  id: \"new\"  # set by the probe\n"


def test_an_insert_lands_at_the_parent_indent_after_its_last_entry():
    doc = ("ib:\n  map:\n    # first\n    A: \"1\"\n    # second\n    B: \"2\"\n"
           "  # belongs to the next key\n  other: 3\n")
    new = set_scalars(doc, {("ib", "map", "C"): "3"})
    assert new.splitlines()[6] == '    C: "3"'
    assert yaml.safe_load(new)["ib"]["map"] == {"A": "1", "B": "2", "C": "3"}
    assert _comments(new) == 3


def test_crlf_is_kept_on_an_insert():
    doc = "a:\r\n  # c\r\n  b: 1\r\n"
    new = set_scalars(doc, {("a", "z"): "q"})
    assert new == "a:\r\n  # c\r\n  b: 1\r\n  z: \"q\"\r\n"


def test_a_seeded_fuzz_of_commented_worlds_loses_nothing():
    rng = random.Random(20261009)
    for _ in range(400):
        out, leaves = [], []

        def block(prefix, ind, depth):
            for i in range(rng.randint(1, 4)):
                if rng.random() < .4:
                    out.append(" " * ind + f"# c{rng.random():.4f}\n")
                k = f"k{depth}_{i}"
                if depth < 2 and rng.random() < .4:
                    out.append(" " * ind + f"{k}:\n")
                    block(prefix + (k,), ind + 2, depth + 1)
                else:
                    v = rng.choice(['"s"', "12", "null", "plain", "'q'", "true"])
                    tail = "  # why\n" if rng.random() < .4 else "\n"
                    out.append(" " * ind + f"{k}: {v}{tail}")
                    leaves.append(prefix + (k,))
                if rng.random() < .2:
                    out.append("\n")
        block((), 0, 0)
        doc = "".join(out)
        path = rng.choice(leaves)
        edits = {path: rng.choice(["NEW", "a: b", "#x", None, 7])}
        if rng.random() < .5:
            edits[path[:-1] + ("added",)] = "ins"
        new = set_scalars(doc, edits)
        assert _comments(new) == _comments(doc)


def test_write_scalars_replaces_the_file_whole_and_keeps_its_bytes(tmp_path):
    cfg = tmp_path / "system.yaml"
    shutil.copyfile(REAL, cfg)
    before = cfg.read_bytes()
    write_scalars(cfg, {("ibkr", "account_id"): "U00000001"})
    after = cfg.read_bytes()
    assert after != before and len(after.splitlines()) == len(before.splitlines())
    assert sorted(os.listdir(tmp_path)) == ["system.yaml"]      # no temp left
    mtime = os.stat(cfg).st_mtime_ns
    write_scalars(cfg, {("ibkr", "account_id"): "U00000001"})   # a no-op
    assert os.stat(cfg).st_mtime_ns == mtime


def test_the_probe_writes_its_two_values_and_nothing_else(tmp_path):
    sys.path.insert(0, REPO)
    from scripts.ibkr_probe_prepare import record_probe_values
    cfg = tmp_path / "system.yaml"
    shutil.copyfile(REAL, cfg)
    text = cfg.read_text(encoding="utf-8")
    # F280 / CL-1129 (R-CL1129-1 O2, addendum 1863): the account id goes to its untracked home, never the
    # config; the test names that home, so it never writes the live tree's .env (it once did, 2026-12-23)
    env = tmp_path / ".env"
    record_probe_values(cfg, "U12345678", "ZZZZ", "424242", env_path=env)
    new = cfg.read_text(encoding="utf-8")
    assert _comments(new) == _comments(text)
    want = yaml.safe_load(text)
    want["ibkr"]["symbol_to_conid"]["ZZZZ"] = "424242"
    assert yaml.safe_load(new) == want
    assert yaml.safe_load(new)["ibkr"]["account_id"] is None
    from adaptive_apex import secret_env
    assert secret_env.from_env_file(env) == {"IBKR_ACCOUNT_ID": "U12345678"}
    assert "Editing this file cannot grant authority" in new
