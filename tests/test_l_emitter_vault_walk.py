"""B3 — the drift walk against the vault (charter build order, 2026-09-18).

Planted world: a vault with three sections, a repo where code cites §1 and
§2, a test cites §1, and the register maps a package to S3. Expected states,
written before the run: §1 implemented and pinned; §2 implemented, pinned by
no test; §3 governed by register only. A fourth section cited nowhere reads
"no repo artefact cites it". The false-positive class is pinned: `§1` must
not match `§10`, and a prose "section 1" is NOT a citation (stated limit).
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.reporting import l_emitter


def _plant(tmp_path):
    v = tmp_path / "vault"
    arch = v / "01-architecture"
    arch.mkdir(parents=True)
    (arch / "00-ARCH-06-index.md").write_text("---\nsection: 0\n---\n§1 §2 §3 §10\n", encoding="utf-8")
    for n, t in ((1, "one"), (2, "two"), (3, "three"), (10, "ten")):
        (arch / f"S{n:02d}-{t}.md").write_text(f"---\nsection: {n}\n---\n# {t}\n", encoding="utf-8")
    r = tmp_path / "repo"
    (r / "adaptive_apex" / "pkg").mkdir(parents=True)
    (r / "tests").mkdir()
    (r / "config").mkdir()
    (r / "adaptive_apex" / "pkg" / "a.py").write_text("# implements §1 and §2\n", encoding="utf-8")
    (r / "adaptive_apex" / "pkg" / "b.py").write_text("# section 10 in prose only; and §10 by symbol\n", encoding="utf-8")
    (r / "tests" / "test_a.py").write_text("# pins §1\n", encoding="utf-8")
    (r / "config" / "governance_register.yaml").write_text(
        "meta:\n  status: RATIFIED test\npackages:\n  adaptive_apex/pkg:\n"
        "    status: governed\n    sections: [\"S3 domain X\"]\n", encoding="utf-8")
    return str(v), str(r)


def test_walk_states_in_a_planted_world(tmp_path):
    v, r = _plant(tmp_path)
    out = l_emitter._vault(v, r)
    assert out is not None and "error" not in out, out
    by = {s["n"]: s for s in out["sections"]}
    assert by[1]["state"] == "implemented and pinned"
    assert by[1]["code_refs"]["files"] == 1 and by[1]["test_refs"]["files"] == 1
    assert by[2]["state"] == "implemented, pinned by no test"
    assert by[3]["state"].startswith("governed by register only")
    assert by[3]["register_pkgs"] == ["adaptive_apex/pkg"]
    # §10 is cited by symbol in b.py; §1 must NOT count b.py's "§10" as a §1 hit
    assert by[10]["code_refs"]["files"] == 1
    assert "adaptive_apex/pkg/b.py" not in by[1]["code_refs"]["sample"]
    assert "citation walk" in out["generated_from"]
    assert "RATIFIED" in out["generated_from"]


def test_walk_reads_uncited_as_uncited_never_guesses(tmp_path):
    v, r = _plant(tmp_path)
    os.remove(os.path.join(r, "adaptive_apex", "pkg", "a.py"))
    os.remove(os.path.join(r, "tests", "test_a.py"))
    out = l_emitter._vault(v, r)
    by = {s["n"]: s for s in out["sections"]}
    assert by[1]["state"] == "no repo artefact cites it"
    assert by[2]["state"] == "no repo artefact cites it"


@pytest.mark.skipif(not os.path.exists(os.path.join(l_emitter.VAULT_ROOT, "01-architecture")),
                    reason="live vault not on this machine")
def test_walk_live_smoke():
    out = l_emitter._vault()
    by = {s["n"]: s for s in out["sections"]}
    assert by[46]["code_refs"]["files"] >= 20        # 282 §46 citations on 2026-09-18
    assert by[46]["state"] == "implemented and pinned"
    assert all("state" in s for s in out["sections"])
