"""R-TOOL-1 — sectiongraph sees architecture-to-architecture references.

`tools/sectiongraph.py` is mandated by CLAUDE.md for every "what references
§N" question, and it has never been able to answer one about the architecture
itself: `strip_code` deleted every fenced block, and 51 of 53 files in
`01-architecture/` wrap their whole body in a bare fence. It answered "does
§21 cite §35?" with a confident zero throughout the programme.

**THE NEGATIVE ASSERTION IS THE POINT OF THIS FILE.** Deleting `strip_code`
outright would satisfy every positive assertion below while reintroducing the
defect the function exists to prevent, and only
`test_a_bare_reference_inside_an_interior_snippet_still_produces_no_edge`
would notice.

The vault is granted by `--add-dir` and is legitimately absent in some
environments, so these skip on absence — never on a parse failure, which
would let a real regression read as "not checked".
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

VAULT = vault_root()                    # F100: the one resolver
ARCH = VAULT / "01-architecture"

sys.path.insert(0, str(REPO / "tools"))

needs_vault = pytest.mark.skipif(
    not ARCH.exists(),
    reason="AMOS vault not present (granted via --add-dir only)")


@pytest.fixture(scope="module")
def graph():
    import sectiongraph

    return sectiongraph.Graph(str(VAULT))


def _outbound(graph, filename):
    """Sections cited by one note, self-references excluded as the tool does."""
    key = next(k for k in graph.refs if k.endswith(filename))
    local = graph.local.get(key, set())
    return {int(sec) for sec, _sub, _line, _ctx in graph.refs[key]
            if int(sec) not in local}


# ═══════════════════════════ the signature, verified rather than assumed


@needs_vault
def test_the_whole_body_fence_signature_holds_across_every_architecture_file():
    """Exactly two bare fences, the second the LAST NON-EMPTY line.

    **Not "opens in the header region".** That rule looks right and is wrong:
    `S43-governance-gates.md` opens its fence at line 34, beneath an extended
    divergence note. Keyed to a line window, §43 alone would have stayed
    blind while every other section was fixed.

    A trailing newline is immaterial by construction — `S46` has none, which
    is why a naive count reports its closing fence at "191 of 190 lines".
    """
    import sectiongraph

    fenced = unfenced = 0
    for path in sorted(ARCH.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        fences = [i for i, line in enumerate(lines) if line.strip() == "```"]
        if not fences:
            unfenced += 1
            assert not sectiongraph.has_whole_body_fence(text)
            continue
        assert len(fences) == 2, f"{path.name} carries {len(fences)} bare fences"
        assert sectiongraph.has_whole_body_fence(text), path.name
        fenced += 1

    assert fenced == 51
    assert unfenced == 2       # 00-ARCH-06-index.md, S43-G1-redefinition…


@needs_vault
def test_s43_is_covered_despite_opening_its_fence_late():
    """The file a line-window rule would have silently excluded."""
    import sectiongraph

    text = (ARCH / "S43-governance-gates.md").read_text(encoding="utf-8")
    lines = text.split("\n")
    assert [i for i, l in enumerate(lines) if l.strip() == "```"][0] > 30
    assert sectiongraph.has_whole_body_fence(text)


# ═══════════════════════════ positive: the edges, asserted literally
#
# Literal because they are TEXT FACTS. An edge vanishing means the
# architecture text changed, and a reader should be told that rather than
# have it absorbed by a tolerant assertion.


@needs_vault
@pytest.mark.parametrize("source,cited", [
    ("S21-decision-architecture.md", 35),
    ("S21-decision-architecture.md", 51),
    ("S32-service-catalogue.md", 21),
    ("S32-service-catalogue.md", 35),
    ("S34-event-catalogue.md", 21),
    ("S35-canonical-object-model.md", 15),
    ("S35-canonical-object-model.md", 21),
    ("S35-canonical-object-model.md", 29),
])
def test_the_architecture_edges_the_fence_hid_are_now_visible(graph, source, cited):
    assert cited in _outbound(graph, source), (
        f"{source} no longer cites §{cited}. Either the architecture text "
        "changed — in which case say so and amend deliberately — or the "
        "fence-awareness fix has regressed.")


# ═══════════════════════════ NEGATIVE: the regression guard
#
# WITHOUT THIS, THE FIX IS UNTESTED.


@needs_vault
def test_a_bare_reference_inside_an_interior_snippet_still_produces_no_edge(graph):
    """**THE ONE THAT SEPARATES A FIX FROM A DELETION.**

    `FIX2-canonical-cost-registry.md` line 114 carries
    `as_of_timestamp        # MANDATORY — see §5` inside a genuine code
    snippet (fences at 106 and 115, in a 246-line file). It is the single
    spurious reference the old blanket strip existed to suppress, and it must
    stay suppressed.

    **A PRECISION THE RULING'S PHRASING LACKED, AND IT MATTERS.** "FIX2 must
    produce no edge to §5" is not the assertion: FIX2 produces FIVE §5 edges
    and always has — `§5.1`–`§5.4`, its own clause numbering, plus one
    cross-table citation. Those are unaffected by the fence and identical
    before and after. The property that actually distinguishes the fix is
    narrower: **no BARE `§5` — no sub-reference — from inside the snippet.**
    """
    key = next(k for k in graph.refs if "FIX2-canonical" in k)
    fives = [(sub, line) for sec, sub, line, _ in graph.refs[key]
             if str(sec) == "5"]

    assert fives, "FIX2's own §5.x clause numbering vanished — wrong direction"
    assert all(sub for sub, _ in fives), (
        "a BARE §5 reference appeared from FIX2. Line 114's "
        "`# MANDATORY — see §5` lives inside a code snippet and must remain "
        "stripped; an edge from it means strip_code has stopped stripping "
        "interior fences, which is the defect it exists to prevent.")
    assert not any(106 <= line <= 115 for _, line in fives), (
        "an edge was produced from inside FIX2's snippet fence")


@needs_vault
def test_an_interior_snippet_is_still_stripped_in_isolation():
    """The same property at the function, independent of any vault file."""
    import sectiongraph

    text = ("Prose citing §21.\n\n```\ncode citing §99\n```\n\nMore prose.\n")
    assert not sectiongraph.has_whole_body_fence(text)
    stripped = sectiongraph.strip_code(text)
    assert "§21" in stripped
    assert "§99" not in stripped


# ═══════════════════════════ counts as a PROPERTY, not a literal
#
# A literal 17 would break on every legitimate amendment. The invariant the
# bug violated is what is asserted.


@needs_vault
def test_no_architecture_section_is_silent_while_its_body_cites_another():
    """**THE INVARIANT THE BUG VIOLATED**, stated directly.

    Before the fix, §21 cited §35 three times in its text and the graph
    reported zero outbound references. That could not be caught by any count,
    because the count was internally consistent — it was consistently wrong.
    """
    import re

    import sectiongraph

    graph = sectiongraph.Graph(str(VAULT))
    silent = []
    for path in sorted(ARCH.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        key = next((k for k in graph.refs if k.endswith(path.name)), None)
        own = {int(n) for n in re.findall(r"section:\s*(\d+)", text)}
        cited = {int(n) for n in re.findall(r"§(\d+)", text)} - own
        seen = _outbound(graph, path.name) if key else set()
        if cited and not seen:
            silent.append((path.name, sorted(cited)))

    assert not silent, (
        f"{len(silent)} architecture section(s) cite another section in their "
        f"text while the graph reports none: {silent}")


@needs_vault
def test_the_fix_only_adds_edges_and_never_removes_one():
    """`strip_code` can only DELETE text, so the old behaviour under-reported
    and could never invent. The repaired tool must therefore be a strict
    superset — anything previously reported present stays present.

    Re-derived here rather than trusted: the old behaviour is reconstructed
    and its edges compared, so the claim is checked and not merely stated.
    """
    import re

    import sectiongraph

    def old_strip(text):
        return re.sub(r"```.*?```", "", text, flags=re.DOTALL)

    new = sectiongraph.Graph(str(VAULT))
    real, sectiongraph.strip_code = sectiongraph.strip_code, old_strip
    try:
        old = sectiongraph.Graph(str(VAULT))
    finally:
        sectiongraph.strip_code = real

    def flat(g):
        return {(k, sec, sub, line)
                for k, rs in g.refs.items() for sec, sub, line, _ in rs}

    lost = flat(old) - flat(new)
    assert not lost, f"the fix REMOVED {len(lost)} reference(s): {sorted(lost)[:5]}"
    assert len(flat(new)) > len(flat(old)), "the fix added nothing"
