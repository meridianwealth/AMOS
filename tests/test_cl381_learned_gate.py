"""CL-381 (F110): the learned ledger's gate enforces signed CR-007's CONDITIONS,
not five non-empty keys (ruled by Hussain, ledger addendum 886, option a).

CR-007: "A learning event is emitted ONLY when all five are true: a named
component changed a parameter or a label; the evidence is citable (window, n,
source); a downstream effect is nameable; a receipt exists; and the change is
reproducible from the ledger."

PLANTS (each read RED on the five-key gate):
  - a lesson receipt (an observation that changed nothing) is published;
  - a candidate whose old and new values are the same passes;
  - a candidate whose recorded old value the ledger does not reproduce passes;
  - a candidate citing a ledger row that does not exist passes.
TWINS (same path, healthy): a real focus-set change, chained from a planted
fabric ledger, is published with exactly CR-007's seven contract fields.

research/R-F110-learned-gate-cr007.md carries the measurement, including why a
SHADOW_PROMOTION is not a change (0 of 23 entered the next focus).
"""

from __future__ import annotations

import importlib.util
import json
import os

from adaptive_apex.reporting import l_emitter, receipts

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTRACT = ("t", "crew", "who", "what", "ev", "eff", "rcp")


def _receipt_events():
    s = importlib.util.spec_from_file_location(
        "receipt_events_cl381", os.path.join(HERE, "scripts", "receipt_events.py"))
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    return mod


def _fabric(root, rows):
    path = os.path.join(root, "data", "prospecting", "fabric_ledger.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return path


def _focus(day, patch):
    return {"entry_id": f"{day}-focus-{patch}", "event": "FOCUS_DECISION",
            "occurred_at": day, "recorded_on": day, "patch_id": patch,
            "displaced_patch_id": None}


def _index(day, patch, v=0.1):
    return {"entry_id": f"{day}-idx-{patch}", "event": "INDEX_VALUE",
            "occurred_at": day, "recorded_on": day, "patch_id": patch,
            "expected_value": v, "displaced_patch_id": None}


def _promotion(day, new, old):
    return {"entry_id": f"{day}-promote-{new}", "event": "SHADOW_PROMOTION",
            "occurred_at": day, "recorded_on": day, "patch_id": new,
            "displaced_patch_id": old}


def _two_ticks(root, second=("A", "C")):
    rows = []
    for p in ("A", "B", "C"):
        rows.append(_index("2026-11-01", p))
    rows += [_focus("2026-11-01", "A"), _focus("2026-11-01", "B")]
    for p in ("A", "B", "C"):
        rows.append(_index("2026-11-02", p))
    rows += [_focus("2026-11-02", p) for p in second]
    return _fabric(root, rows)


def _good_candidate(root):
    _two_ticks(root)
    return {
        "t": "2026-11-02", "crew": "prospecting",
        "who": "prospecting.focus_allocator", "param": "focus set",
        "old": ["A", "B"], "new": ["A", "C"],
        "what": "focus set: -B +C", "window": "2026-11-01..2026-11-02",
        "n": 3, "source": "data/prospecting/fabric_ledger.jsonl",
        "ev": "3 patches indexed 2026-11-01..2026-11-02 (fabric ledger)",
        "eff": "next-level looks go to the focus set",
        "rcp": "rcp:abc",
        "reproduce": {"store": "data/prospecting/fabric_ledger.jsonl",
                      "field": "patch_id",
                      "old_ids": ["2026-11-01-focus-A", "2026-11-01-focus-B"],
                      "new_ids": ["2026-11-02-focus-A", "2026-11-02-focus-C"]},
    }


# ---------------------------------------------------------------- PLANTS

def test_plant_a_lesson_receipt_is_never_published(tmp_path):
    """The live fault: 39 decay-monitor lessons, each ending "Not a
    retirement", were published as learning. A lesson changes nothing."""
    root = str(tmp_path)
    receipts.append(receipts.chain_path(root), t="2026-11-01", kind="lesson",
                    event={"lesson_id": "L1", "source": "decay_monitor",
                           "strategy_id": "S-1", "cause": "none crossed, score fell",
                           "response_route": "monitor"})
    assert l_emitter._learned(root) == []


def test_plant_an_unchanged_value_is_refused(tmp_path):
    root = str(tmp_path)
    c = _good_candidate(root)
    c["new"] = list(c["old"])
    c["reproduce"]["new_ids"] = list(c["reproduce"]["old_ids"])
    assert l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root)) == []
    assert "same" in l_emitter.cr007_refusal(c, l_emitter.ledger_resolver(root))


def test_plant_an_old_value_the_ledger_does_not_reproduce_is_refused(tmp_path):
    root = str(tmp_path)
    c = _good_candidate(root)
    c["old"] = ["A", "Z"]                      # forged: the ledger says A, B
    assert l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root)) == []
    assert "reproduce" in l_emitter.cr007_refusal(c, l_emitter.ledger_resolver(root))


def test_plant_a_missing_ledger_row_is_refused(tmp_path):
    root = str(tmp_path)
    c = _good_candidate(root)
    c["reproduce"]["new_ids"] = ["2026-11-02-focus-A", "2026-11-02-focus-NOPE"]
    assert l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root)) == []


def test_plant_no_resolver_means_no_reproduction_and_no_emit(tmp_path):
    """Fail closed: a gate that cannot read the ledger cannot confirm the
    change is reproducible from it."""
    c = _good_candidate(str(tmp_path))
    assert l_emitter.learned_gate([c]) == []


def test_plant_evidence_without_n_is_refused(tmp_path):
    root = str(tmp_path)
    for n in (0, None, "3"):
        c = dict(_good_candidate(root), n=n)
        assert l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root)) == [], n


def test_plant_a_store_outside_the_root_is_refused(tmp_path):
    root = str(tmp_path)
    c = _good_candidate(root)
    c["reproduce"]["store"] = "../elsewhere.jsonl"
    assert l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root)) == []


# ----------------------------------------------------------------- TWINS

def test_twin_a_complete_change_passes_with_the_contract_fields_only(tmp_path):
    root = str(tmp_path)
    c = _good_candidate(root)
    out = l_emitter.learned_gate([c], resolve=l_emitter.ledger_resolver(root))
    assert len(out) == 1
    assert tuple(sorted(out[0])) == tuple(sorted(CONTRACT))
    assert out[0]["what"] == "focus set: -B +C"


def test_twin_a_focus_change_is_chained_and_published(tmp_path):
    root = str(tmp_path)
    _two_ticks(root)
    mod = _receipt_events()
    r1 = mod.run(root)
    assert r1["chained"] == 1
    assert mod.run(root)["chained"] == 0               # idempotent
    out = l_emitter._learned(root)
    assert len(out) == 1
    row = out[0]
    assert tuple(sorted(row)) == tuple(sorted(CONTRACT))
    assert row["t"] == "2026-11-02"
    assert "-B" in row["what"] and "+C" in row["what"]
    assert "n=3" in row["ev"] and "2026-11-01..2026-11-02" in row["ev"]
    assert row["rcp"].startswith("rcp:")


def test_twin_an_unchanged_focus_set_chains_nothing(tmp_path):
    root = str(tmp_path)
    _two_ticks(root, second=("A", "B"))
    assert _receipt_events().run(root)["chained"] == 0
    assert l_emitter._learned(root) is None             # no chain was written


def test_a_shadow_promotion_alone_is_not_a_change(tmp_path):
    """Measured on the live ledger: 0 of 23 promotions entered the next
    tick's focus. A promotion is recorded and never applied, so it changed
    no parameter and is not offered."""
    root = str(tmp_path)
    rows = [_index("2026-11-01", "A"), _focus("2026-11-01", "A"),
            _promotion("2026-11-01", "C", "A"),
            _index("2026-11-02", "A"), _focus("2026-11-02", "A")]
    _fabric(root, rows)
    assert _receipt_events().run(root)["chained"] == 0


def test_a_change_receipt_whose_ledger_row_was_lost_is_not_published(tmp_path):
    """The receipt alone is not enough: CR-007's fifth condition is read
    against the ledger at emit time, so a receipt whose rows are gone
    stops publishing."""
    root = str(tmp_path)
    path = _two_ticks(root)
    _receipt_events().run(root)
    assert len(l_emitter._learned(root)) == 1
    _fabric(root, [json.loads(l) for l in open(path, encoding="utf-8")
                   if "2026-11-02-focus-C" not in l])
    assert l_emitter._learned(root) == []


def test_plant_two_ticks_on_one_date_are_two_values_not_their_union(tmp_path):
    """Five live dates hold several allocator ticks with different focus
    sets. Grouped by date, ticks 2026-11-02 (A, C) and 2026-11-02b (A, B)
    would merge into {A, B, C}, a set no tick ever had. Grouped by tick
    there are two changes, each reproducible from its own rows."""
    root = str(tmp_path)
    rows = [_index("2026-11-01", "A"), _focus("2026-11-01", "A"),
            _focus("2026-11-01", "B"),
            _index("2026-11-02", "A"), _focus("2026-11-02", "A"),
            _focus("2026-11-02", "C")]
    for p in ("A", "B"):
        rows.append(dict(_focus("2026-11-02", p),
                         entry_id=f"2026-11-02b-focus-{p}"))
    rows.append(dict(_index("2026-11-02", "A"), entry_id="2026-11-02b-idx-A"))
    _fabric(root, rows)
    changes = _receipt_events().focus_set_changes(rows)
    assert [c["change_id"] for c in changes] == ["focus:2026-11-02",
                                                 "focus:2026-11-02b"]
    assert [c["new"] for c in changes] == [["A", "C"], ["A", "B"]]
    assert all(c["day"] == "2026-11-02" for c in changes)
    _receipt_events().run(root)
    assert len(l_emitter._learned(root)) == 2


def test_the_resolver_reads_only_appended_bytes_and_sees_an_append(tmp_path):
    root = str(tmp_path)
    path = _fabric(root, [_focus("2026-11-01", "A")])
    resolve = l_emitter.ledger_resolver(root)
    store = "data/prospecting/fabric_ledger.jsonl"
    assert resolve(store, ["2026-11-01-focus-A"], "FOCUS_DECISION")
    assert resolve(store, ["2026-11-02-focus-B"], "FOCUS_DECISION") is None
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(_focus("2026-11-02", "B")) + "\n")
    assert resolve(store, ["2026-11-02-focus-B"], "FOCUS_DECISION")


def test_a_torn_tail_is_not_indexed_until_its_line_ends(tmp_path):
    root = str(tmp_path)
    path = _fabric(root, [_focus("2026-11-01", "A")])
    line = json.dumps(_focus("2026-11-02", "B"))
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line[:20])                          # a writer mid-append
    resolve = l_emitter.ledger_resolver(root)
    store = "data/prospecting/fabric_ledger.jsonl"
    assert resolve(store, ["2026-11-02-focus-B"], "FOCUS_DECISION") is None
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line[20:] + "\n")
    assert resolve(store, ["2026-11-02-focus-B"], "FOCUS_DECISION")


def test_a_rewritten_head_is_reindexed_from_the_start(tmp_path):
    root = str(tmp_path)
    _fabric(root, [_focus("2026-11-01", "A"), _focus("2026-11-02", "B")])
    resolve = l_emitter.ledger_resolver(root)
    store = "data/prospecting/fabric_ledger.jsonl"
    assert resolve(store, ["2026-11-01-focus-A"], "FOCUS_DECISION")
    _fabric(root, [dict(_focus("2026-11-01", "A"), entry_id="2026-11-01-focus-Z"),
                   _focus("2026-11-02", "B"), _focus("2026-11-03", "C")])
    assert resolve(store, ["2026-11-01-focus-A"], "FOCUS_DECISION") is None
