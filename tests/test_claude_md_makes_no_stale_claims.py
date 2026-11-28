"""CLAUDE.md must not carry claims that go stale silently.

CLAUDE.md has now been wrong about four things: the test count (three separate
times, corrected from two different branches to two different values), the
"suite is not green" line, the credential-logging claim about
`execution/live_factory.py`, and — see the limitation section below — a fifth
claim produced *during* the work to fix the first four.

That is not four mistakes. It is one design flaw with four instances: the file
restates state that lives elsewhere, and every restatement is a copy that
drifts. This test is the mechanical half of the fix. It cannot be the whole fix.

WHAT THIS TEST CANNOT DO — READ THIS BEFORE TRUSTING A PASS
============================================================

**A passing run is not evidence that CLAUDE.md is correct.** It is evidence
that CLAUDE.md does not contain the specific shapes of error we have already
been burned by. Those are different claims and the gap between them is where
the next error will live.

Specifically:

1. **Assertion (d) is a blocklist, and a blocklist is incomplete by
   construction.** It matches the phrasings that produced known failures. A
   wrong claim worded differently passes. "Milestone 1 removes it" would have
   passed every check here on the day it became false.

2. **Prose that is wrong but well-formed passes everything.** A sentence naming
   a real file, citing a real line, containing no bare count, and avoiding
   every blocked phrase can still assert something untrue about what the code
   does. Nothing mechanical catches that. The fifth error was exactly this
   shape: a statement that only one cost schedule was populated, when three
   are. It was well-formed, cited nothing false, and was caught by a human
   ordering a re-verification — not by any check in this file.

3. **Struck text is deliberately exempt** (see `_strip_retracted`). Corrections in
   this repo are strike-with-dated-note, never silent rewrite, so the original
   wrong text stays in the file by design. Scanning it would fire on every
   correctly-executed correction and train everyone to ignore this test. The
   cost of that exemption: a claim can be "corrected" by wrapping it in `~~`
   without the correction being true.

So: this test lowers the floor. It does not raise the ceiling. The ceiling is
the restructure that removes state from this file altogether.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from adaptive_apex.governance.vault_path import vault_root as _vault_root

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"

# Paths in CLAUDE.md are written the way a reader would say them, not as
# repo-relative paths — `execution/cost_registry.py` means
# `adaptive_apex/execution/cost_registry.py`. Resolution tries each root.
#: Roots that are part of THIS repository and are always present.
REPO_ROOTS = [
    REPO_ROOT,
    REPO_ROOT / "adaptive_apex",
]

#: Roots granted to the session from outside the repository, each with the
#: path prefixes that belong to it. **These may legitimately be absent** — in
#: a fresh clone, in CI, or in a worktree that is not a sibling of them.
#:
#: Open item #49, fixed 2026-08-06. These used to sit inside `SEARCH_ROOTS` as
#: though `~/Documents/AMOS-vault` and `../meridian-reference` were facts about
#: the world. They are facts about one machine. A detached worktree at any
#: commit failed assertion (a) and reported that CLAUDE.md named a
#: non-existent path — **a defect in this test's world-model, reported as a
#: defect in the document it audits**, which is the worst direction for an
#: auditing test to be wrong in.
#:
#: The fix is the distinction drawn twice elsewhere in this repo: an absent
#: grant makes a path UNVERIFIABLE, not missing. "Checked and clean" and "not
#: able to check" must not produce the same green tick.
EXTERNAL_ROOTS = {
    "vault": (
        _vault_root(),
        ("~/Documents/AMOS-vault", "00-", "01-", "02-", "03-", "04-", "05-",
         "06-"),
    ),
    "meridian-reference": (
        REPO_ROOT.parent / "meridian-reference",
        ("meridian-reference",),
    ),
    # Added 2026-09-22: CLAUDE.md points at the charter repo (the walker and
    # its census, the research notes this track writes). It is granted to
    # every session of the charter UI track, exactly as the vault is granted
    # to the architecture work. Its top-level directories do not exist in
    # this repo, so the prefixes below cannot claim a OneClick path.
    "charter": (
        REPO_ROOT.parent / "apex_wiring_charter_v41" / "charter",
        ("verify/", "research/", "contract/", "ui/", "design/", "bridge/",
         "state/", "scripts/sweep.js", "scripts/charter_audit.js",
         "scripts/check_contract.py", "scripts/gen_design_yaml.js",
         "scripts/extract_contract.py"),
    ),
}

SEARCH_ROOTS = (REPO_ROOTS + [p for p, _ in EXTERNAL_ROOTS.values()]
                + [REPO_ROOT.parent])


def _external_owner(tok: str):
    """Which granted directory a path token belongs to, if any.

    Prefix-matched rather than "try every root and see": a token that fails to
    resolve should be attributed to the root that WOULD hold it, so an absent
    vault excuses vault paths and nothing else. Excusing every unresolved path
    whenever any grant is missing would turn assertion (a) off on exactly the
    machines least likely to notice.
    """
    for name, (_, prefixes) in EXTERNAL_ROOTS.items():
        if any(tok.startswith(p) for p in prefixes):
            return name
    return None


#: How CLAUDE.md spells the vault. CL-587 (F118, 2026-11-17): the spelling is
#: resolved through the vault resolver, never through `~`: the sealed suite's
#: live lane points HOME at its own folder and AMOS_VAULT at a vault COPY, so
#: `expanduser` named a folder that is not the vault and test_a read the vault
#: path as missing while the vault was there.
VAULT_SPELLING = "~/Documents/AMOS-vault"


def _expand(tok: str, vault: Path = None) -> Path:
    """`~/Documents/AMOS-vault/` is how a human writes it and how CLAUDE.md
    writes it. Without expansion it resolves to a literal `~` directory and
    assertion (a) reports a real path as missing. The vault spelling resolves
    to the vault the resolver names (`vault_path.vault_root`), which is the
    default folder on this machine and the copy inside a sealed run."""
    if tok == VAULT_SPELLING or tok.startswith(VAULT_SPELLING + "/"):
        root = vault if vault is not None else EXTERNAL_ROOTS["vault"][0]
        rest = tok[len(VAULT_SPELLING):].lstrip("/")
        return Path(root) / rest if rest else Path(root)
    return Path(tok).expanduser()


def _command_paths(tok: str) -> list:
    """CL-819 (F164, 2026-11-17): the paths a backticked span PROMISES.

    A span with whitespace is a COMMAND (`py -3.14 tools/where.py <words>`);
    since the F164 split CLAUDE.md carries five, and test_a read each whole
    command as one path that does not exist, in every tree. A command
    promises the files it runs, so each word shaped like a repository path is
    checked, and placeholders (`<N>`), variables (`$HOME`), options (`-q`)
    and quoted words are not paths. A span that is a slash command
    (`/build-method`) promises its skill file. Anything else is one path."""
    if re.match(r"^/[a-z0-9][a-z0-9-]*$", tok):
        return [f".claude/skills/{tok[1:]}/SKILL.md"]
    if not re.search(r"\s", tok):
        return [tok]
    out = []
    for w in tok.split():
        if w[:1] in "-<$\"'" or any(c in w for c in "<>$\"'"):
            continue
        if re.search(r"\.(py|md|ya?ml)$", w) or ("/" in w and not w.startswith("/")):
            out.append(w)
    return out


def _excluded_here(root: Path = None) -> tuple:
    """The trees THIS tree's release stamp says its export left out (CL-587).

    The sealed suite's live lane runs in an export (`release.export`), which
    carries no `legend/` and records that in its stamp's `excluded`. A path
    under a declared exclusion cannot be checked here, exactly as a path in
    an absent grant cannot (open item #49): UNVERIFIABLE, never missing. The
    live tree and a worktree carry no stamp, so nothing is excused there."""
    from adaptive_apex.governance import live_root as _LR
    st = _LR.stamp(root if root is not None else REPO_ROOT) or {}
    return tuple(str(e).strip("/") for e in (st.get("excluded") or ()))


def _audit_paths(text: str, repo_root: Path = None, vault: Path = None,
                 excluded: tuple = None) -> tuple:
    """(missing, unverifiable) over every backticked span of `text`: test_a's
    whole judgement, a function so the plants below can run it on a world of
    their own (CL-587, CL-819)."""
    repo_root = repo_root if repo_root is not None else REPO_ROOT
    roots = ([repo_root, repo_root / "adaptive_apex"]
             + [p for p, _ in EXTERNAL_ROOTS.values()] + [repo_root.parent])
    vault_dir = Path(vault) if vault is not None else EXTERNAL_ROOTS["vault"][0]
    excluded = _excluded_here(repo_root) if excluded is None else excluded
    tokens = set(re.findall(r"`([^`\n]+)`", text))
    missing, unverifiable = [], []
    for span in sorted(tokens):
        if span in NOT_A_PATH:
            continue
        if not re.search(r"\.(py|md|ya?ml)$", span) and "/" not in span:
            continue
        for tok in _command_paths(span):
            p = _expand(tok, vault_dir)
            # a RELATIVE token is read under the roots only: read bare it
            # resolved against the process's working directory, which is
            # whatever tree pytest was started in, not the tree audited
            if tok.endswith("/"):          # directory reference
                found = (p.is_absolute() and p.is_dir()) or any((r / tok).is_dir() for r in roots)
            else:
                found = (p.is_absolute() and p.exists()) or any((r / tok).exists() for r in roots)
            if found:
                continue
            top = tok.strip("/").split("/")[0]
            owner = _external_owner(tok)
            if top in excluded:
                unverifiable.append(f"{tok} (excluded by this export's stamp)")
            elif owner is not None and not (vault_dir if owner == "vault"
                                            else EXTERNAL_ROOTS[owner][0]).exists():
                # The grant is not present here, so this path cannot be checked.
                # Open item #49: NOT a claim that it is missing.
                unverifiable.append(f"{tok} (needs {owner})")
            else:
                missing.append(tok if tok == span else f"{tok} (in `{span}`)")
    return missing, unverifiable

# Not paths, and each is here for a stated reason rather than because it was
# inconvenient. Anything added to this list weakens assertion (a).
NOT_A_PATH = {
    "01-architecture/S{NN}-*.md",   # glob placeholder, not a filename
    "python -m pytest tests/ -q",   # a command
    "pipeline/pipeline.py",         # meridian-reference, explicitly NOT ported
}


#: F164 / CL-679 (ruled, ledger notes 0d3eed58 and 680102f8): CLAUDE.md was
#: split into a short core, CLAUDE_DETAIL.md (its old core, verbatim) and
#: POINTERS.md (its dated pointer tables and notes, verbatim). Every claim this
#: test checks may sit in any of the three, so all three are read whenever they
#: exist; before the split only CLAUDE.md exists and nothing changes.
SPLIT_FILES = ("POINTERS.md", "CLAUDE_DETAIL.md")


def _text() -> str:
    parts = [CLAUDE_MD.read_text(encoding="utf-8")]
    for name in SPLIT_FILES:
        p = REPO_ROOT / name
        if p.exists():
            parts.append(p.read_text(encoding="utf-8"))
    return "\n".join(parts)


# Bound before any monkeypatch, so the mutation check can build "real file plus
# one known-bad line" rather than replacing the file wholesale.
_text_original = _text


def _strip_retracted(text: str) -> str:
    """Remove retracted text: ``~~struck~~`` spans and ``*(correction notes)*``.

    Both are **retained wrong text, kept on purpose** so a correction can be
    audited rather than taken on trust. Neither may be scanned as a live claim.

    The correction-note exemption was added after the first run of this test:
    it fired on line 16, which *quotes* the stale "not currently green" claim in
    order to retract it. Firing on a correctly-executed retraction is worse than
    not firing at all — it teaches everyone to ignore the test, and the natural
    way to silence it is to delete the quotation, destroying the audit trail the
    correction exists to create.

    Cost of the exemption, stated so it is not discovered later: a live claim
    wrapped in `~~` or in `*( )*` is invisible to assertions (c) and (d). See
    limitation 3.
    """
    text = re.sub(r"~~.*?~~", "", text, flags=re.DOTALL)
    text = re.sub(r"\*\(.*?\)\*", "", text, flags=re.DOTALL)
    return text


def test_a_every_file_path_mentioned_exists():
    """A path that has moved or been deleted is the cheapest kind of stale."""
    # Backtick spans must not cross a newline: `[^`]+` across a whole document
    # matches everything between two unrelated backticks and produces garbage
    # "paths". Caught by the first run of this test against the real file.
    # The judgement is `_audit_paths` (CL-587, CL-819), so the plants below
    # can run it on worlds of their own.
    missing, unverifiable = _audit_paths(_text())

    assert not missing, (
        "CLAUDE.md names paths that do not exist: " + ", ".join(missing)
        + (f"  [unverifiable here: {', '.join(unverifiable)}]"
           if unverifiable else ""))


def _world(tmp_path):
    """A repository and a vault of the plants' own: `tools/real.py`, the
    skill `/real-skill`, `legend/` absent, and a vault holding one note."""
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    (repo / "tools" / "real.py").write_text("", encoding="utf-8")
    (repo / ".claude" / "skills" / "real-skill").mkdir(parents=True)
    (repo / ".claude" / "skills" / "real-skill" / "SKILL.md").write_text("", encoding="utf-8")
    vault = tmp_path / "a vault copy"
    (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "note.md").write_text("", encoding="utf-8")
    return repo, vault


def test_cl819_plant_a_command_naming_a_missing_script_reads_missing(tmp_path):
    """RED plant (CL-819): a command whose script does not exist is a stale
    claim, and the script is what is named, not the whole command."""
    repo, vault = _world(tmp_path)
    missing, _ = _audit_paths("`py -3.14 tools/gone.py <words or a path>`", repo, vault, ())
    assert missing == ["tools/gone.py (in `py -3.14 tools/gone.py <words or a path>`)"]
    missing, _ = _audit_paths("`/gone-skill`", repo, vault, ())
    assert missing == [".claude/skills/gone-skill/SKILL.md (in `/gone-skill`)"]


def test_cl819_twin_a_command_naming_a_real_script_is_clean(tmp_path):
    """GREEN twin: the same shapes, naming files that exist, are not stale —
    placeholders, variables, options and arguments are not paths."""
    repo, vault = _world(tmp_path)
    text = ("`py -3.14 tools/real.py <words or a path>` `tools/real.py check` "
            "`python tools/real.py \"$HOME/Documents/AMOS-vault\" backlinks <N>` "
            "`tools/real.py select --base <your base> --run` `/real-skill`")
    assert _audit_paths(text, repo, vault, ()) == ([], [])


def test_cl587_plant_a_path_the_export_did_not_exclude_still_reads_missing(tmp_path):
    """RED plant (CL-587): an export's stamp excuses ONLY the trees it names;
    a missing path outside them is missing in an export as everywhere."""
    repo, vault = _world(tmp_path)
    missing, unver = _audit_paths("`legend/` `notes/`", repo, vault, ("legend",))
    assert missing == ["notes/"]
    assert unver == ["legend/ (excluded by this export's stamp)"]


def test_cl587_twin_without_a_stamp_legend_absent_is_missing(tmp_path):
    """GREEN twin's mirror: a tree with no stamp excludes nothing, so an
    absent `legend/` is reported — the excuse is the export's, never ours."""
    repo, vault = _world(tmp_path)
    assert _excluded_here(repo) == ()
    missing, _ = _audit_paths("`legend/`", repo, vault)
    assert missing == ["legend/"]


def test_cl587_the_vault_spelling_resolves_through_the_resolver(tmp_path):
    """CL-587: `~/Documents/AMOS-vault/...` is checked in the vault the
    resolver names (a copy inside a sealed run), not under `~`."""
    repo, vault = _world(tmp_path)
    note, gone = f"{VAULT_SPELLING}/05-build/note.md", f"{VAULT_SPELLING}/05-build/gone.md"
    assert _audit_paths(f"`{note}`", repo, vault, ()) == ([], [])
    missing, _ = _audit_paths(f"`{gone}`", repo, vault, ())
    assert missing == [gone]
    _, unver = _audit_paths(f"`{gone}`", repo, tmp_path / "no vault here", ())
    assert unver == [f"{gone} (needs vault)"]


def test_cl587_an_export_stamp_names_what_it_excluded(tmp_path):
    """The excuse is read from the stamp `release.export` writes."""
    import json as _json
    repo, _ = _world(tmp_path)
    (repo / "RELEASE.json").write_text(_json.dumps({"excluded": ["data", "legend"]}),
                                       encoding="utf-8")
    assert _excluded_here(repo) == ("data", "legend")


def test_b_every_line_citation_resolves_to_a_real_line():
    """`file.py:NN` is a promise that line NN exists. Line numbers drift.

    Vacuous while CLAUDE.md contains no such citation, and deliberately kept
    anyway — it guards the ones a future edit adds. A test that only exists
    once it is already needed is a test written after the incident.
    """
    cites = re.findall(r"([A-Za-z0-9_./-]+\.(?:py|md|ya?ml)):(\d+)",
                       _strip_retracted(_text()))
    broken = []
    for path, lineno in cites:
        for root in SEARCH_ROOTS:
            p = root / path
            if p.exists():
                n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
                if int(lineno) > n:
                    broken.append(f"{path}:{lineno} (file has {n} lines)")
                break
        else:
            broken.append(f"{path}:{lineno} (file not found)")
    assert not broken, "CLAUDE.md cites lines that do not exist: " + ", ".join(broken)


# Nouns a bare count must not sit next to. Extended when bitten, never
# pre-emptively.
#
# "tests?" was the original: the test count was wrong three times, from two
# branches, at two values. "scenarios?"/"domains?" were added 2026-08-05 after
# "The 176 scenarios by domain" was found surviving in CLAUDE.md — the identical
# defect, missed because the number sat next to a different noun. It was found
# by reading the file whole, not by any check here.
#
# DELIBERATELY NOT GENERALISED to "a bare integer near any noun". That produces
# false positives on every legitimate figure — dates, version numbers, bps
# rates, the cost table's own contents — and a check that cries wolf gets
# muted, which is worse than a narrow one. The list stays targeted and grows
# only when something gets through.
#
# "edges?"/"references?"/"wikilinks?"/"backlinks?" were added 2026-08-14 under
# R-TOOL-2, after "784 §-reference edges vs ~204 [[wikilinks]]" was found in
# the vault-cross-reference section. THE THIRD INSTANCE OF ONE PATTERN: a
# bare count sitting next to a noun this list did not cover, found by reading
# the file rather than by any check here — exactly as "176 scenarios" was.
# The figure was doubly wrong: measured by a parser that could not see
# architecture bodies (R-TOOL-1), and drifted besides — 784 stated against
# 1007 actual on the day it was struck.
COUNTED_NOUNS = (r"(?:tests?|scenarios?|domains?|edges?|references?"
                 r"|wikilinks?|backlinks?)")


def test_c_no_bare_count_is_stated():
    """The failure with the longest history: a number next to a counted noun.

    The rule the file actually needs — the suite passes before your change and
    after it — needs no number at all. The same is true of every other count
    this file has carried.
    """
    # Backticked spans are identifiers, not prose claims. Stripped because the
    # widened noun list matched `02-scenarios` — a DIRECTORY NAME — and a check
    # that flags the pointer it told you to write is a check nobody keeps.
    # Counts in real claims sit outside code spans: "745 tests currently pass",
    # "The 176 scenarios by domain".
    live = re.sub(r"`[^`\n]*`", "", _strip_retracted(_text()))
    offenders = []
    for i, line in enumerate(live.splitlines(), 1):
        # Window tightened 2026-08-05 from 24 chars to 12, and punctuation
        # excluded from it. The negative controls below caught the looser
        # version matching "...2026-11-30, and tests cover it" — a date and an
        # unrelated noun in one sentence. The real shape is always tight and
        # never crosses a clause: "745 tests", "The 176 scenarios by domain".
        for m in re.finditer(rf"\b(\d{{2,}})\b[^.,;:\n]{{0,12}}?\b{COUNTED_NOUNS}\b"
                             rf"|\b{COUNTED_NOUNS}\b[^.,;:\n]{{0,12}}?\b(\d{{2,}})\b",
                             line, flags=re.IGNORECASE):
            offenders.append(f"line {i}: {m.group(0).strip()!r}")
    assert not offenders, (
        "CLAUDE.md states a test count, which goes stale silently:\n  "
        + "\n  ".join(offenders))


# Each entry is a phrasing that produced a real, dated failure in this file.
# Incomplete by construction — see limitation 1 in the module docstring.
BLOCKED_SHAPES = [
    (r"currently\s+prints", "the live_factory credential claim (struck 2026-08-05)"),
    (r"currently\s+logs", "same shape as the credential claim"),
    (r"known\s+live\s+defect", "the cost-section heading, closed by M1/M4"),
    (r"\bsuite\s+is\s+(also\s+)?not\s+(currently\s+)?green", "the line-12 claim"),
    (r"\bnot\s+currently\s+green", "the line-12 claim"),
    (r"\b\d+\s+tests?\s+(currently\s+)?pass", "the stale test-count line"),
    (r"\bcurrently\s+(fails|breaks|is\s+broken)", "same shape, unobserved variant"),
]


@pytest.mark.parametrize("pattern,why", BLOCKED_SHAPES,
                         ids=[p for p, _ in BLOCKED_SHAPES])
def test_d_known_stale_claim_shapes_are_absent(pattern, why):
    """Blocklist of shapes that have actually gone stale here before.

    This is the weakest assertion in the file and the one most likely to be
    mistaken for a guarantee. It proves the absence of known-bad phrasings and
    nothing else. See limitation 1.
    """
    live = _strip_retracted(_text())
    hits = [f"line {i}: {l.strip()[:90]}"
            for i, l in enumerate(live.splitlines(), 1)
            if re.search(pattern, l, flags=re.IGNORECASE)]
    assert not hits, (
        f"CLAUDE.md contains a claim shaped like {why}:\n  " + "\n  ".join(hits))


# The four known failures, in their original wording, as they appeared in
# CLAUDE.md on the day each was live. If a check stops firing on the very text
# it was written for, the check is decoration.
KNOWN_HISTORICAL_FAILURES = [
    ("test count, 2026-07-30 wording", "**745 tests currently pass**"),
    ("test count, original wording", "**82 tests currently pass** (`python -m pytest`)"),
    ("line 12, suite-not-green", "The suite is also NOT currently green — see the open regressions"),
    ("line 102, credential logging",
     "`execution/live_factory.py` currently prints API key/secret length and prefix"),
    ("line 121, cost section heading",
     "## Known live defect — read before touching cost"),
    # Not one of the original four. Found 2026-08-05 by reading the file whole,
    # after six error investigations and one passing test had all missed it.
    ("the 176 scenarios count", "| The 176 scenarios by domain | `02-scenarios/` |"),
    # The THIRD instance of the same pattern, found 2026-08-14 the same way —
    # by reading, not by a check. Doubly wrong: measured by a parser that
    # could not see architecture bodies (R-TOOL-1), and drifted besides.
    ("the 784 edge count", "Context: 784 §-reference edges vs ~204 [[wikilinks]]."),
]

# Ordinary prose containing numbers, which must NOT fire. Without these the
# widened noun list could be silently over-broad and nobody would notice until
# it started crying wolf.
MUST_NOT_FIRE = [
    ("a date", "Ratified 2026-07-30 by the named governance authority."),
    ("a bps figure", "Kraken BTC-USD resolves to 80 bps per side, taker."),
    ("a version", "ARCH-06 v1.6 governs; FIX3 D2 requires G4 before G5."),
    ("a number far from a counted noun",
     "The 30-day interim hold policy expires 2026-11-30, and tests cover it."),
    # Locked after a real false positive: the widened noun list matched the
    # DIRECTORY NAME in the pointer row it had just been written to protect.
    ("a directory name that looks like a count",
     "| Which scenarios exist, by domain | vault `02-scenarios/` |"),
    # Added with the R-TOOL-2 noun widening: prose that NAMES the graph
    # without counting it is the replacement text itself, and it must stay
    # silent or the correction would fire the check written to protect it.
    ("the graph described without a count",
     "The §-reference graph is several times larger than the wikilink graph."),
    ("a year near the word references",
     "Ratified 2026-08-14; cross-references are provable as graph edges."),
]


@pytest.mark.parametrize("label,line", MUST_NOT_FIRE,
                         ids=[l for l, _ in MUST_NOT_FIRE])
def test_ordinary_prose_with_numbers_does_not_fire(label, line, monkeypatch):
    """Negative controls for the widened noun list in assertion (c).

    A blocklist that fires on legitimate figures gets muted, and a muted check
    is worth less than no check. These pin the boundary: dates, rates, version
    numbers and counts distant from a counted noun all stay silent.
    """
    monkeypatch.setattr(sys.modules[__name__], "_text",
                        lambda: _text_original() + "\n" + line + "\n")
    test_c_no_bare_count_is_stated()


@pytest.mark.parametrize("label,snippet", KNOWN_HISTORICAL_FAILURES,
                         ids=[l for l, _ in KNOWN_HISTORICAL_FAILURES])
def test_each_known_historical_failure_would_be_caught(label, snippet, monkeypatch):
    """Mutation check: re-introduce each real past failure and prove it fires.

    Written because the first clean run of this file proved nothing — by then
    every known stale claim had already been struck, so a pass was consistent
    both with "the checks work" and with "the checks are decoration". These
    assertions distinguish the two.

    This does NOT extend coverage to unknown failures. It fixes the checks to
    the failures they were written for, so a later refactor cannot quietly
    hollow them out. Limitation 1 is untouched: a wrong claim worded some other
    way still passes everything here.
    """
    monkeypatch.setattr(sys.modules[__name__], "_text",
                        lambda: _text_original() + "\n" + snippet + "\n")
    fired = False
    for check in (test_c_no_bare_count_is_stated,):
        try:
            check()
        except AssertionError:
            fired = True
    for pattern, why in BLOCKED_SHAPES:
        try:
            test_d_known_stale_claim_shapes_are_absent(pattern, why)
        except AssertionError:
            fired = True
    assert fired, (
        f"No check fires on a known past failure ({label}): {snippet!r}. "
        "A check that does not catch the thing it was written for is decoration.")


def test_the_retraction_exemption_is_real_and_bounded():
    """Pins the exemption itself, so limitation 3 cannot be quietly widened.

    If `_strip_retracted` ever stopped working, assertion (d) would start firing on
    every properly-struck correction and the natural fix would be to delete the
    struck text — destroying the audit trail the strike exists to create.
    """
    assert _strip_retracted("a ~~b~~ c") == "a  c"
    assert _strip_retracted("a ~~b\nstill struck~~ c") == "a  c"
    assert _strip_retracted("no strikes here") == "no strikes here"
    # And the exemption must not swallow live text either side of a strike.
    assert "live" in _strip_retracted("live ~~dead~~ live")


def test_a_bis_the_external_grants_are_present_so_nothing_was_skipped():
    """The counterpart to (a)'s unverifiable bucket, and the reason that
    bucket is not a way of switching the check off.

    Assertion (a) excuses a path it cannot reach. On the machine this suite is
    developed on both grants ARE present, so nothing should be excused — and
    if that stops being true here, coverage has quietly narrowed and this test
    says so. Skipped, not failed, where the grants genuinely are absent: a
    fresh clone is not a defect, which is the whole of open item #49.
    """
    absent = [name for name, (path, _) in EXTERNAL_ROOTS.items()
              if not path.exists()]
    if absent:
        pytest.skip(f"external grant(s) not present here: {', '.join(absent)}")

    tokens = set(re.findall(r"`([^`\n]+)`", _text()))
    external = [t for t in sorted(tokens)
                if _external_owner(t) is not None and t not in NOT_A_PATH]
    assert external, (
        "no externally-granted path is named in CLAUDE.md — either the "
        "document changed or EXTERNAL_ROOTS' prefix list has gone stale and "
        "is matching nothing"
    )
    for tok in external:
        p = _expand(tok)
        assert p.exists() or any((r / tok).exists() for r in SEARCH_ROOTS), tok
