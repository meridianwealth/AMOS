"""The four emitter changes of the 2026-09-18 charter-UI session, pinned.

A11  asOf carries ONE date; the tester cycle lives in loops.cycle_on.
A2   receipts.recent rows carry the chain's own hash and prev_hash.
B-070 inputs: the bridge's signed-inputs ledger reaches L — newest first,
     payload bounded, an absent ledger a stated true zero.
B1   vault: the section graph from the MANDATED parser — every edge endpoint
     canonical, hottest first is the section the report names, an absent
     vault omits the key rather than inventing one.

Planted worlds where the fact can be planted; one live smoke where the
question is about this estate's actual vault.
"""
from __future__ import annotations

import json
import os
import re

import pytest

from adaptive_apex.reporting import l_emitter


# ------------------------------------------------------------ A11
def test_asof_carries_exactly_one_date_and_no_cycle():
    s = l_emitter._as_of(l_emitter.REPO, 1.79e9)
    assert "tester cycle" not in s
    assert len(re.findall(r"\d{4}-\d{2}-\d{2}", s)) == 0
    assert re.match(r"^[A-Z][a-z]{2} \d{2} [A-Z][a-z]{2}, \d{2}:\d{2}$", s), s


def test_meta_carries_the_cycle_that_left_asof(tmp_path):
    lp = tmp_path / "data" / "tester"
    lp.mkdir(parents=True)
    (lp / "loop_progress.jsonl").write_text(
        json.dumps({"cycle_on": "2026-09-03"}) + "\n", encoding="utf-8")
    assert l_emitter._tester_cycle(str(tmp_path)) == "2026-09-03"
    assert l_emitter._tester_cycle(str(tmp_path / "void")) == \
        "no cycle on record"
    # the schema closes `loops` (additionalProperties false) and leaves
    # `meta` additive: the cycle lives in meta, and NOT in loops.
    obj = l_emitter.build_l(now=1.79e9)
    assert obj is not None
    assert "tester_cycle" in obj["meta"]
    assert "cycle_on" not in obj["loops"]


# ------------------------------------------------------------ A2
def test_receipts_recent_rows_carry_the_chain_hash(tmp_path, monkeypatch):
    from adaptive_apex.reporting import receipts
    root = tmp_path
    (root / "data" / "receipts").mkdir(parents=True)
    path = receipts.chain_path(str(root))
    # planted through the module's OWN append path, so the chain verifies
    rows = [receipts.append(path, t=f"2026-06-0{i+1}", kind="fill",
                            event={"n": i}) for i in range(3)]
    out = l_emitter._receipts(str(root))
    assert out is not None and out["recent"], out
    newest = out["recent"][0]
    assert newest["hash"] == rows[-1]["hash"]
    assert newest["prev_hash"] == rows[-1]["prev_hash"]
    assert newest["seq"] == 2
    # CR-027's fields are untouched
    assert {"id", "kind", "t", "signed"} <= set(newest)


# ------------------------------------------------------------ B-070
def test_inputs_absent_ledger_is_a_stated_true_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(tmp_path))
    out = l_emitter._inputs()
    assert out["count"] == 0 and out["recent"] == []
    assert "absent" in out["ledger"]


def test_inputs_newest_first_bounded_and_flagged(tmp_path, monkeypatch):
    st = tmp_path / "state"
    st.mkdir()
    lines = []
    for i in range(12):
        lines.append(json.dumps({"id": f"inp-{i:04d}", "requester": "hussain",
                                 "purpose": "p" * 300, "object": "preference",
                                 "payload": "x" * 500,
                                 "ts": "2026-09-18T00:00:00Z",
                                 "rev": i == 11, "sim": True}))
    (st / "inputs.jsonl").write_text("\n".join(lines) + "\n",
                                     encoding="utf-8")
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(tmp_path))
    out = l_emitter._inputs()
    assert out["count"] == 12 and out["ledger"] == "present"
    assert len(out["recent"]) == 8
    assert out["recent"][0]["id"] == "inp-0011"          # newest first
    assert out["recent"][0]["rev"] is True
    assert out["recent"][0]["sim"] is True
    assert len(out["recent"][0]["what"]) == 160           # bounded
    assert len(out["recent"][0]["purpose"]) == 120


# ------------------------------------------------------------ B1
def _plant_vault(root):
    arch = root / "01-architecture"
    arch.mkdir(parents=True)
    (arch / "00-ARCH-06-index.md").write_text(
        "---\nsection: 0\n---\n# index\n§1 §2 §3\n", encoding="utf-8")
    (arch / "S01-one.md").write_text(
        "---\nsection: 1\n---\n# One\nsee §2 and §3\n", encoding="utf-8")
    (arch / "S02-two.md").write_text(
        "---\nsection: 2\n---\n# Two\nrests on §1\n", encoding="utf-8")
    (arch / "S03-three-words-here.md").write_text(
        "---\nsection: 3\n---\n# Three\nno refs, and §99 is nothing\n",
        encoding="utf-8")
    (root / "03-decisions").mkdir()
    (root / "03-decisions" / "DR-x.md").write_text(
        "---\ntitle: dr\n---\n cites §2 twice: §2\n", encoding="utf-8")


def test_vault_absent_omits_the_key(tmp_path):
    assert l_emitter._vault(str(tmp_path / "nowhere")) is None


def test_vault_planted_world_graph(tmp_path):
    _plant_vault(tmp_path)
    v = l_emitter._vault(str(tmp_path))
    assert v is not None and "error" not in v, v
    ns = [s["n"] for s in v["sections"]]
    assert 1 in ns and 2 in ns and 3 in ns
    canon = set(ns)
    assert all(a in canon and b in canon for a, b in v["edges"]), v["edges"]
    assert [1, 2] in v["edges"] and [1, 3] in v["edges"] and [2, 1] in v["edges"]
    s3 = next(s for s in v["sections"] if s["n"] == 3)
    assert s3["title"] == "Three words here"
    assert s3["cites"] == []
    # §99 is cited and canonical nowhere: never an edge endpoint
    assert not any(99 in e for e in v["edges"])
    # the decision note cites §2 and is a note, not a section
    assert any(n["file"].endswith("DR-x.md") and 2 in n["cites"]
               for n in v["notes"])
    assert v["generated_from"].startswith("tools/sectiongraph.py")   # B3 appended the walk summary


@pytest.mark.skipif(not os.path.exists(os.path.join(l_emitter.VAULT_ROOT,
                                                    "01-architecture")),
                    reason="live vault not on this machine")
def test_vault_live_smoke_matches_the_mandated_report():
    v = l_emitter._vault()
    assert v is not None and "error" not in v, v
    assert len(v["sections"]) >= 45          # 51 on 2026-09-18
    assert v["hottest"][0][0] == 46          # §46, 258x on 2026-09-18
    assert v["ref_edges_total"] >= 900       # 1,080 on 2026-09-18
    canon = {s["n"] for s in v["sections"]}
    assert all(a in canon and b in canon for a, b in v["edges"])


def test_new_keys_are_in_the_slice_and_declare_sources():
    for k in ("inputs", "vault"):
        assert k in l_emitter.SLICE
        assert k in l_emitter.SECTION_SOURCES
    assert l_emitter.SECTION_SOURCES["asOf"] == []
