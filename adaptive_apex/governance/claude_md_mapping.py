"""Every rule of the OLD CLAUDE.md is carried by the NEW one (F164 / CL-679,
Hussain's direction in the ledger note of 6f7f115b: "a mechanical rule-mapping
guard: every rule and ruling in the old text must map to the new").

WHAT A RULE IS, mechanically:
  * every bullet of the old core's `## Standing rules` section — its FIRST
    paragraph only (the rule; the "*Why, specifically*" and dated
    sub-paragraphs are its history and live in `CLAUDE_DETAIL.md`);
  * every paragraph of the dated region that begins
    `**Standing rule` or `**Standing instruction`;
  * every rule NOTE named in `RULE_NOTES`, by its own first words, with the
    anchors that state the rule.

WHAT "CARRIED" MEANS: every ANCHOR of the rule occurs in the new text, after
whitespace is collapsed and bold markers removed. Anchors are mechanical: the
rule's bold lead, every backticked span, every ruling or fault id (`R-...`,
`R1`-`R4`, `CL-n`, `addendum n`, `§n...`), every ALL-CAPS emphasis word, and
every negation word. A verbatim rule (R1-R4, "Carry verbatim into every
handover document", and every standing rule or instruction of the dated
region, ruled as written) must occur WHOLE.

It names every missing anchor with the rule it belongs to; it never says
whether the new wording is better. Determinism: a pure function of two texts.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

NEGATIONS = ("never", "not", "no", "only", "cannot", "don't", "nothing", "none")
IDS = re.compile(r"\b(R-[A-Z0-9][A-Z0-9-]*\d|R[1-4]|CL-\d+|§\d+(?:\.[A-Z0-9]+)*(?:\([ivx]+\))?|"
                 r"[Aa]ddendum \d+)\b")
CAPS = re.compile(r"\b[A-Z]{4,}\b")
#: Bold leads of the four verbatim rules.
VERBATIM = ("R1 — PROVENANCE", "R2 — CLOSE WHEN", "R3 — BUILD THE GAP", "R4 — ROUTE BEFORE")
#: Rule notes of the dated region that are not titled "Standing ...": (first
#: words of the note, anchors that state its rule). Hand-listed, and pinned:
#: `tests/test_claude_md_rule_mapping.py` fails if a note named here no longer
#: exists in the old text, so the list cannot silently lose a member.
RULE_NOTES: Dict[str, Tuple[str, ...]] = {
    "*Dated addition, 2026-10-28 (append, not a table edit; ARCH-06 §28 AMENDED to":
        ("v1.7", "addendum 932"),
    "*Dated addition, 2026-11-04 (append, not a table edit; F139 / CL-554":
        ("closure set", "nightly promotion", "addendum 1079"),
    "*Dated addition, 2026-10-15, same day (Hussain in session; ledger addendum":
        ("hands off to the assistant", "LANDED", "FOR HUSSAIN — RULINGS",
         "FOR HUSSAIN — PROVISIONALS", "STILL OPEN IN THIS CLUSTER", "SUITE",
         "cluster board shows it done"),
    "*Dated clarification, 2026-09-10 (append; addendum 244, contradiction C4):*":
        # The governing-sections sentence is read FROM the old note, never
        # copied here: a copy is a second owner, and a section number in code
        # reads to the vault walk as code citing that section.
        ("AMENDMENT DOCUMENT",
         "03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-Split.md",
         "SENTENCE:Compliance is governed by"),
    "*Dated addition, 2026-09-10 (append; addendum 250):*":
        ("ACS-§NN", "SAS-§NN", "tests/test_standards_reconstruction.py"),
    "*Dated correction, 2026-09-11 (append):*":
        ("amos_health_checker_v10.yaml", "RATIFIED at v5"),
}


@dataclass(frozen=True)
class Rule:
    name: str
    text: str
    verbatim: bool


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("**", "").replace("\r", "")).strip()


def _paragraphs(text: str) -> List[str]:
    return [p for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n")) if p.strip()]


def rules_of(old: str) -> List[Rule]:
    text = old.replace("\r\n", "\n")
    out: List[Rule] = []
    m = re.search(r"\n## Standing rules\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("the old text has no '## Standing rules' section")
    for bullet in re.split(r"\n(?=- \*\*)", "\n" + m.group(1)):
        bullet = bullet.strip()
        if not bullet.startswith("- **"):
            continue
        # A bold lead can wrap across lines.
        lead = re.sub(r"\s+", " ", re.match(r"- \*\*(.+?)\*\*", bullet, re.S).group(1))
        verbatim = any(lead.startswith(v) for v in VERBATIM)
        body = bullet if verbatim else _paragraphs(bullet)[0]
        # The rule ends where its history begins: the "*Why, specifically:*"
        # story and the "*Extended <date>:*" notes are the rule's why, carried
        # in CLAUDE_DETAIL.md, not the rule.
        body = re.split(r"\*Why, specifically:\*|\*Extended \d{4}-\d{2}-\d{2}:\*", body)[0]
        out.append(Rule(lead.strip(), body, verbatim))
    for p in _paragraphs(text):
        if p.startswith("**Standing rule") or p.startswith("**Standing instruction"):
            # A standing rule or instruction of the dated region is short and
            # was ruled as written: it is carried WHOLE.
            out.append(Rule(re.sub(r"\s+", " ", re.match(r"\*\*(.+?)\*\*", p, re.S).group(1)),
                            p, True))
    return out


def anchors(rule: Rule) -> List[str]:
    t = rule.text
    found = [rule.name.split(".")[0].strip(" :")]
    found += re.findall(r"`([^`]+)`", t)
    found += [m.group(0) for m in IDS.finditer(t)]
    found += CAPS.findall(t)
    low = " " + re.sub(r"[^\w']+", " ", t.lower()) + " "
    found += [w for w in NEGATIONS if f" {w} " in low]
    seen, out = set(), []
    for a in found:
        if a and a not in seen:
            seen.add(a)
            out.append(a)
    return out


def unmapped(old: str, new: str) -> List[Tuple[str, str]]:
    """(rule, missing anchor) for every anchor the new text does not carry."""
    n = _norm(new)
    low = " " + re.sub(r"[^\w']+", " ", new.lower()) + " "
    missing: List[Tuple[str, str]] = []
    for r in rules_of(old):
        if r.verbatim:
            if _norm(r.text) not in n:
                missing.append((r.name, "<the whole rule, verbatim>"))
            continue
        for a in anchors(r):
            if a in NEGATIONS:
                ok = f" {a} " in low
            else:
                ok = _norm(a) in n
            if not ok:
                missing.append((r.name, a))
    old_n = old.replace("\r\n", "\n")
    for head, required in RULE_NOTES.items():
        if head not in old_n:
            missing.append((head, "<the note itself is absent from the old text>"))
            continue
        note = old_n[old_n.index(head):].split("\n\n", 1)[0]
        for a in required:
            if a.startswith("SENTENCE:"):
                m = re.search(re.escape(a[len("SENTENCE:"):]) + r".*?\.(?=\s|$)",
                              _norm(note))
                if not m:
                    missing.append((head, a + " <not found in the old note>"))
                    continue
                a = m.group(0)
            if _norm(a) not in n:
                missing.append((head, a))
    return missing


def report(missing: Sequence[Tuple[str, str]]) -> str:
    if not missing:
        return "MAPPED: every rule anchor of the old text is carried by the new."
    return "UNMAPPED:\n" + "\n".join(f"  [{r[:60]}] {a}" for r, a in missing)
