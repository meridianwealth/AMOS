"""F149 / CL-616 amended (541c3144): the history-case sampler, its blindness and the Wilson bound.
Plants RED, twins GREEN; git is injected, no real repository or model is touched."""
from __future__ import annotations

import collections

import pytest

from adaptive_apex.governance import role_cases as RC

REG = "\n".join([
    "| **CL-1** | **[X]** f | `adaptive_apex/a.py` (x) | the loop reads a stale number every night and nobody is told about it | e | w | eng | no | — | FIXED (aaaaaaaa1) |",
    "| **CL-2** | **[X]** f | `adaptive_apex/b.py` | the loop reads a stale number every night and nobody is told about it | e | w | eng | no | — | FOLDED_DONE (bbbbbbbb2) |",
    "| **CL-3** | **[X]** f | `adaptive_apex/c.py` | open | e | w | eng | no | — | OPEN |",
    "| **CL-4** | **[X]** f | no module here | x | e | w | eng | no | — | FIXED (cccccccc3) |",
])
FC = {"CL-1": "K05", "CL-2": "K07", "CL-3": "K05", "CL-4": "K01"}


def _git(files, parent="p0", grep=""):
    def git(args):
        if args[0] == "show":
            return 0, files.get(args[-1], "")
        if args[0] == "rev-parse":
            return 0, parent + "\n"
        if args[0] == "grep":
            return 0, grep
        return 1, ""
    return git


def test_candidates_need_a_done_status_a_commit_and_a_module_and_folded_done_counts():
    cs = RC.candidates(REG, FC)
    assert [c.cl for c in cs] == ["CL-1", "CL-2"]
    assert cs[1].klass == "K07" and cs[0].where_module == "adaptive_apex/a.py"


def test_twin_a_clean_case_is_eligible_with_the_fix_files_as_its_answer():
    c = RC.candidates(REG, FC)[0]
    files = {"aaaaaaaa1": "adaptive_apex/a.py\nadaptive_apex/health/benchmark.py\ntests/test_a.py\n"}
    h = RC.resolve(c, _git(files))
    assert h.eligible and h.loci == ("adaptive_apex/a.py",) and h.parent == "p0"


def test_plant_a_fix_that_does_not_change_the_named_module_is_not_a_case():
    c = RC.candidates(REG, FC)[0]
    h = RC.resolve(c, _git({"aaaaaaaa1": "adaptive_apex/other.py\n"}))
    assert not h.eligible and "does not change" in h.why


def test_plant_an_id_surviving_in_code_excludes_the_case_but_a_stripped_record_does_not():
    c = RC.candidates(REG, FC)[0]
    files = {"aaaaaaaa1": "adaptive_apex/a.py\n"}
    leaky = RC.resolve(c, _git(files, grep="p0:adaptive_apex/z.py\n"))
    assert not leaky.eligible and leaky.leaks == ("adaptive_apex/z.py",)
    stripped = RC.resolve(c, _git(files, grep="p0:MILESTONE_LEDGER.md\np0:research/R-x.md\np0:tests/test_a.py\n"))
    assert stripped.eligible


def test_plant_a_pack_naming_its_answer_file_is_excluded():
    c = RC.Candidate("CL-9", "K05", "dddddddd4", "adaptive_apex/kappa_estimate.py",
                     "the kappa_estimate module names a script and the loops grow far past their budget")
    h = RC.resolve(c, _git({"dddddddd4": "adaptive_apex/kappa_estimate.py\n"}))
    assert not h.eligible and h.leaks == ("kappa_estimate",)


def test_redaction_removes_paths_and_backticked_spans():
    t = RC.redact("`adaptive_apex/x.py` broke scripts/mc_y.py and z.json at 3 sites")
    assert "adaptive_apex" not in t and "mc_y" not in t and "z.json" not in t and "3 sites" in t


@pytest.mark.parametrize("path,strip", [
    ("MILESTONE_LEDGER.md", True), ("research/R-x.md", True), ("artifacts/a.json", True),
    ("tests/test_x.py", True), ("docs/notes.md", True), ("tools/fold_clusters.py", True),
    ("adaptive_apex/health/benchmark.py", True), ("adaptive_apex/x.py", False), ("scripts/loop_x.py", False)])
def test_the_strip_set(path, strip):
    assert RC.strip_this(path) is strip


def _pool(counts):
    out = []
    for k, n in counts.items():
        for i in range(n):
            out.append(RC.HistoryCase(f"CL-{k}-{i:03d}", k, "f", "p", "m", ("m",), "pack", eligible=True))
    return out


def test_the_draw_is_stratified_seeded_and_covers_every_class_of_two():
    pool = _pool({"K05": 39, "K00:design": 12, "K07": 4, "K03": 4, "K14": 4, "K01": 1})
    a = RC.draw(pool, 30, 616)
    b = RC.draw(pool, 30, 616)
    assert [c.cl for c in a] == [c.cl for c in b] and len(a) == 30
    by = collections.Counter(c.klass for c in a)
    assert all(by[k] >= 1 for k in ("K05", "K00:design", "K07", "K03", "K14"))
    assert by["K05"] > by["K00:design"] > by["K07"]
    assert [c.cl for c in RC.draw(pool, 30, 617)] != [c.cl for c in a]


def test_the_draw_never_takes_an_ineligible_case():
    pool = _pool({"K05": 5}) + [RC.HistoryCase("CL-bad", "K05", "f", "p", "m", (), "", eligible=False)]
    assert "CL-bad" not in [c.cl for c in RC.draw(pool, 30, 1)]


def test_wilson_lower_bound_matches_the_published_form():
    # Brown, Cai and DasGupta 2001: 24 of 30 gives a lower bound of about 0.627; 0 of n is 0; n=0 is 0
    assert RC.wilson_lower(24, 30) == pytest.approx(0.6275, abs=1e-3)
    assert RC.wilson_lower(0, 30) == 0.0 and RC.wilson_lower(0, 0) == 0.0
    assert RC.wilson_lower(30, 30) < 1.0
