"""CL-995 (F35, session A2; R-CL995-1 A'', PROVISIONAL on Hussain's "ys" 2026-12-05): the CL-132 gate excuses a
labelled row the shipped reader asks as a REPAIR, and only then.

Since CL-788 the reader asks a row it cannot split as ONE `UNREADABLE-fault-log` item naming it, and LS1's pinned
bytes hold three such rows (a bare pipe). `score` now lists a labelled row as MISSHAPED-AT-PIN, never scored, only when
the gate's own GFM table-grammar oracle finds it misshaped AND the reader's repair item names it.

Plants are RED on 80fde2f9; twins are GREEN on both sides. Research: `research/R-CL995-1-misshaped-at-pin.md`;
gate `scripts/mc_r_cl995_1_run2.py` (GREEN).
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl132_sitting_route as G          # noqa: E402

GOOD = "| **CL-901** | f | w | t | e | why | eng | **YES** — which bar is Hussain's | — | OPEN |"
BAD = "| **CL-902** | f | w | t | e | a|b why | eng | **YES** — which clock is Hussain's | — | OPEN |"


def _world(tmp_path, lines):
    vault = G.write_vault(tmp_path, lines)
    repo = G.write_ledger(tmp_path, G.HELD)
    return vault, repo


# ------------------------------------------------------------------ PLANTS (RED before the build)
def test_plant_a_row_asked_as_a_repair_is_listed_not_scored_hidden(tmp_path):
    vault, repo = _world(tmp_path, [GOOD + "\n", BAD + "\n"])
    r = G.score(vault, repo, {"CL-901": "queued", "CL-902": "queued"})
    assert r["misshaped_at_pin"] == ["CL-902"] and r["wrongly_hidden"] == 0


def test_plant_the_gfm_oracle_sees_a_bare_pipe_the_space_split_does_not(tmp_path):
    vault, _ = _world(tmp_path, [GOOD + "\n", BAD + "\n"])
    assert G._gfm_misshaped(vault) == {"CL-902"} and len(BAD.split(" | ")) == 10


def test_plant_both_new_plants_are_registered():
    assert {"name_everything", "misshape_silently"} <= set(G.PLANTS)


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_well_formed_row_is_scored_as_before(tmp_path):
    vault, repo = _world(tmp_path, [GOOD + "\n"])
    r = G.score(vault, repo, {"CL-901": "queued"})
    assert r["wrongly_hidden"] == 0 and r["n"] == 1
