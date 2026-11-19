"""I51 HC-ARCH-DRIFT — does the ruling a constant CLAIMS as its source
actually state the constant's value?

**THE GAP, NAMED BEFORE THE BUILD (R3).** The checker reads architecture →
code (spec requirements absent, components unimplemented) and not the
reverse. The ARCHITECTURE checker's governance conformance
(`adaptive_apex/health/checkers/architecture.py`) checks that a cited
ruling id EXISTS (orphan citations) and that a binding ruling is cited by a
test (enforcement points). Nothing checks that the value a module says it
took from a ruling is the value the ruling states. Measured 2026-10-05: 86
numeric module constants cite an owner (a register ruling, a master H-rule,
or an ARCH-06 section) within their comment; one of them reads *"H19's
threshold, reused … Nothing new is chosen"* for 0.10, and H19 states no
0.10 anywhere — a provenance R1 says must exist, asserted and absent.

**WHAT THIS DOES.** For every module-level numeric constant whose OWN comment
block (the contiguous comment lines directly above it, and its inline
comment) cites an owner, it resolves the owner's text — the register's
verbatim ruling, the v10 master's H-key (``H2`` resolves ``H2_power_target``),
or the ARCH-06 vault section (narrowed to the numbered subsection when the
file has one) — and classifies the pair:

  AGREE       the value appears in the owner's text (decimal, trailing-zero,
              percent and percentage-point forms; a weeks figure for a DAYS
              constant at x7 and a per-week figure for a PER_YEAR constant at
              x52 — the only conversions, chosen a priori and stated)
  UNBACKED    the comment CLAIMS the value comes from the owner (ruled,
              named, reused, nothing new is chosen, "<owner>'s") and the
              owner's text does not state it — two owners disagree on the
              provenance, both quoted, no presumption of which is right
              (R4 clause a)
  SILENT      the owner is cited for context and no claim is made about the
              value: not a finding
  UNRESOLVED  the owner's text cannot be read (an id the register lacks is
              the orphan-citation check's; a §-number with no vault file; a
              § that belongs to another document — "AMOS §", "ACS-§",
              "SAS-§", a research note's own section — is never read as
              ARCH-06, per CLAUDE.md's 2026-09-10 note)
  CONDITIONAL the owner states the value, but it is a register ruling whose
              consequent waits on a `trigger_condition` the lens cannot
              evaluate (added 2026-10-14, L26 (c)): not a finding, never an
              AGREE, and it backs no sibling citation

The same classifier reads numeric `config/` YAML scalars (L26 (c)), since
two ruled money-path numbers live there and were invisible to it.

One receipt, ``HC.arch.cited_values``, in SHADOW (H68): AMBER on any
UNBACKED pair, naming each with the comment's claim and the owner it names.

**WHAT IT DOES NOT DO.** It does not say which owner is right — the code may
carry a ruling the record never wrote down, or the record may have lost a
clause. It does not read prose numbers in the owner ("three") or inequality
("at least 250") as a stated value: such a pair reads UNBACKED and is named,
because a claim of "ruled" deserves a citation a reader can find. It reads
module-level constants only, and only those whose comment cites an owner.
"""
from __future__ import annotations

import ast
import glob
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from adaptive_apex.governance.vault_path import vault_root as _vault_root

from .ledger import CheckReceipt

QUESTION = "HC.arch.cited_values"
DEFAULT_VAULT = str(_vault_root())     # F100: the one resolver
ARCH_DIR = "01-architecture"
MASTER = "amos_health_checker_v10.yaml"
SCAN_ROOTS = ("adaptive_apex", "scripts")

_CITE = re.compile(r"(?<![\w§-])(R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+[a-z]?|H\d{1,2}[a-z]?|§\s?\d{1,2}(?:\.\d+)*)(?![\w])")
#: a § preceded (within 40 chars) by one of these belongs to another document
_OTHER_DOC = re.compile(r"(AMOS|ACS-|SAS-|research/|\.md|\bnote\b|v2\.1|\bsection of)", re.I)
_CLAIM = re.compile(r"\b(ruled|named|reused|re-derived|nothing new|the ruled)\b|"
                    r"\b(?:H\d+[a-z]?|§\s?[\d.]+|R-[A-Z0-9-]+\d)'s\b", re.I)
#: F74 / CL-868 (session A6, 2026-11-19): a § after an author-year citation ("Cochran 1977, Sampling
#: Techniques §2.15") is that book's section, not ARCH-06's. A dated ruling ("Hussain, 2026-08-09") is
#: not an author-year: its year is followed by a dash.
_AUTHOR_YEAR = re.compile(r"\b[A-Z][a-z]+(?: et al\.?)?,? \(?(?:1[89]|20)\d\d\)?(?![-\d])")
#: a sentence that declares its OWN basis is not claiming the owner states the
#: value ("MEASURED", "derived from data", "Prior:", "above R-EST-5's floor of
#: 250") — each form found on the live tree as a false UNBACKED
_BASIS = re.compile(r"\b(measured|derived from data|a priori|prior\b|floor of|ceiling of|cap of|"
                    r"above|below|at least|at most|production is)\b", re.I)
#: ("production is": F74 / CL-868, 2026-11-19. "stated: production is R-KILL-4's 10,000" names the owner's
#: figure as a DIFFERENT one from the constant's: it attributes that figure, not this value.)
#: how near the claim must stand to the constant's own value in a comment block
#: (an inline comment is about its constant by construction). Chosen a priori:
#: a clause; "H2's 0.80" ninety words before a 3,300 is about another figure.
CLAIM_REACH = 100
_DATED_RULING = re.compile(r"Ruled by Hussain,?\s*\d{4}-\d{2}-\d{2}", re.I)
_QUOTED = re.compile(r"[\"“]([^\"”]{8,300})[\"”]")


@dataclass(frozen=True)
class Pair:
    path: str
    line: int
    name: str
    value: float
    owner: str
    state: str          # AGREE | UNBACKED | SILENT | UNRESOLVED | CONDITIONAL
    claim: str          # the constant's own comment, flattened


def comment_block(lines: List[str], start: int, end: int) -> str:
    """The contiguous comment lines directly above line ``start`` (1-based)
    and any inline comments on lines ``start``..``end``."""
    out: List[str] = []
    i = start - 2
    while i >= 0 and lines[i].lstrip().startswith("#"):
        out.insert(0, lines[i].strip().lstrip("#:").strip())
        i -= 1
    for ln in lines[start - 1:end]:
        if "#" in ln:
            out.append(ln.split("#", 1)[1].lstrip(":").strip())
    return " ".join(out)


def _forms(name: str, v: float) -> List[str]:
    out = {repr(v), str(v)}
    if float(v).is_integer():
        out |= {str(int(v)), f"{int(v):,}"}
    if isinstance(v, float):
        out |= {f"{v:.2f}", f"{v:.3f}"}
        if 0 < v < 1:
            pct = f"{v * 100:g}"
            out |= {f"{pct}%", f"{pct} %", f"{pct} per cent", f"{pct} percentage point"}
    up = name.upper()
    if up.endswith("DAYS") and float(v).is_integer() and int(v) % 7 == 0:
        w = int(v) // 7
        out |= {f"{w}-week", f"{w} week", f"{w} weeks"}
    if "PER_YEAR" in up and float(v).is_integer() and int(v) % 52 == 0:
        out.add(f"per week (initial {int(v) // 52}")
        out.add(f"{int(v) // 52} per week")
    return sorted(out)


def stated(text: str, name: str, v: float) -> bool:
    for f in _forms(name, v):
        if re.search(r"(?<![\d.,])" + re.escape(f) + r"(?![\d])", text, re.I):
            return True
    return False


def _master_block(master: dict, hid: str) -> Optional[str]:
    import yaml
    pat = re.compile(rf"^{re.escape(hid)}(?:_|$)")

    def walk(obj):
        if isinstance(obj, dict):
            for k, val in obj.items():
                if pat.match(str(k)):
                    return val
                got = walk(val)
                if got is not None:
                    return got
        elif isinstance(obj, list):
            for val in obj:
                got = walk(val)
                if got is not None:
                    return got
        return None

    got = walk(master)
    return None if got is None else yaml.safe_dump(got, allow_unicode=True, width=10000)


def _arch_text(vault: str, num: str) -> Optional[str]:
    major = num.split(".")[0]
    fs = sorted(glob.glob(os.path.join(vault, ARCH_DIR, f"S{int(major):02d}-*.md")))
    if not fs:
        return None
    text = "\n".join(open(f, encoding="utf-8", errors="replace").read() for f in fs)
    if "." in num:
        m = re.search(rf"^#+\s*§?\s*{re.escape(num)}\b.*?(?=^#+\s*§?\s*\d|\Z)", text, re.M | re.S)
        if m:
            return m.group(0)
    return text


def claims_value(name: str, v: float, block: str, inline: str) -> bool:
    """Does the comment claim THIS constant's value comes from a cited owner?"""
    if inline and _CLAIM.search(inline) and not _BASIS.search(inline):
        return True
    for c in _CLAIM.finditer(block):
        lo, hi = max(0, c.start() - CLAIM_REACH), c.end() + CLAIM_REACH
        window = block[lo:hi]
        if stated(window, name, v) and not _BASIS.search(window):
            return True
    return False


def quoted_ruling_backs(name: str, v: float, block: str, ledger: str) -> bool:
    """A dated "Ruled by Hussain" quote in the comment that carries the value
    and is found verbatim in the ledger backs the value from the ledger."""
    if not ledger or not _DATED_RULING.search(block):
        return False
    norm = lambda s: re.sub(r"[\s*_]+", " ", s).strip()
    led = norm(ledger)
    for q in _QUOTED.finditer(block):
        if stated(q.group(1), name, v) and norm(q.group(1)) in led:
            return True
    return False


class Owners:
    """Resolves an owner citation to its text. Injected readers keep it testable.

    ``conditional`` names the register rulings whose consequent waits on a
    `trigger_condition` (L26 (c), 2026-10-14). Such an owner states a value
    only under a condition this lens cannot evaluate: the haircut ruling says the
    haircut "stays at 0.5" *until* KC4 decides promotions, and that trigger
    measured TRUE on 2026-10-07 (ledger addendum 629). Reading its "0.5" as
    AGREE would certify the one value the ruling now says should have moved."""

    def __init__(self, register: Dict[str, str], master: dict, vault: str, ledger: str = "",
                 conditional: Iterable[str] = ()):
        self.register, self.master, self.vault, self.ledger = register, master, vault, ledger
        self.conditional = frozenset(conditional)

    def text(self, cite: str, before: str) -> Optional[str]:
        if cite.startswith("R-"):
            return self.register.get(cite)
        if cite.startswith("H"):
            return _master_block(self.master, cite)
        if _OTHER_DOC.search(before[-40:]) or _AUTHOR_YEAR.search(before[-40:]):
            return None
        return _arch_text(self.vault, cite.replace("§", "").strip())


def pairs_in(path: str, src: str, owners: Owners) -> List[Pair]:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    lines = src.splitlines()
    out: List[Pair] = []
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        tgt = node.targets[0] if isinstance(node, ast.Assign) else node.target
        val = node.value
        if not (isinstance(tgt, ast.Name) and tgt.id.isupper() and isinstance(val, ast.Constant)
                and isinstance(val.value, (int, float)) and not isinstance(val.value, bool)):
            continue
        end = node.end_lineno or node.lineno
        claim = comment_block(lines, node.lineno, end)
        inline = " ".join(ln.split("#", 1)[1] for ln in lines[node.lineno - 1:end] if "#" in ln)
        out += _classify(path, node.lineno, tgt.id, val.value, claim, inline, owners)
    return out


def _classify(path: str, line: int, name: str, value: float, claim: str, inline: str,
              owners: Owners, forms_name: Optional[str] = None) -> List[Pair]:
    """One classifier for every reader: a module constant and a config value
    are judged by the same rule, never by two. ``forms_name`` keys the value
    forms (a YAML key upper-cased); ``name`` is what is reported."""
    key = forms_name or name
    if key.upper().endswith("_VERSION"):
        # F74 / CL-868 (session A6, 2026-11-19): a version counter numbers a criterion set. It is an
        # identifier, never a ruled quantity ("version 3 = the three ruled §42 criteria" cites §42 for
        # the criteria, not for the 3).
        return []
    found: List[Tuple[str, Optional[str]]] = []
    for m in _CITE.finditer(claim):
        cite = m.group(1).replace(" ", "")
        if cite not in dict(found):
            found.append((cite, owners.text(cite, claim[:m.start()])))
    if not found:
        return []
    # one agreeing owner backs the constant: a superseded id cited beside
    # the one that states it (R-KILL-2 beside R-KILL-4) is not a finding. A
    # CONDITIONAL owner backs nothing, its own pair or a sibling's.
    backed = any(t is not None and c not in owners.conditional and stated(t, key, value) for c, t in found) \
        or quoted_ruling_backs(key, value, claim, owners.ledger)
    claimed = claims_value(key, value, claim, inline)
    out: List[Pair] = []
    for cite, text in found:
        if text is None:
            state = "UNRESOLVED"
        elif cite in owners.conditional and stated(text, key, value):
            state = "CONDITIONAL"
        elif stated(text, key, value) or backed:
            state = "AGREE"
        elif claimed:
            state = "UNBACKED"
        else:
            state = "SILENT"
        out.append(Pair(path, line, name, value, cite, state, claim[:300]))
    return out


# ------------------------------------------------------ CONFIG VALUES (L26 c) --
#
# The lens read `.py` UPPERCASE constants only, so it found NO pair for
# either economics-gate ruling: both numbers they bind are
# `config/system.yaml` keys (register row L26, item (c); the ids are not
# written here because this package is the old orphan-scan scope, which
# `tests/test_cl115_cited_rulings.py` reproduces and would read as citing them). A numeric YAML scalar is read as a constant
# is: its comment block (the contiguous comment lines directly above it) and
# its inline comment, through `_classify`. PyYAML drops comments, so the
# reader is line-based by necessity. Read: a block-mapping `key: number` line.
# NOT read, and said so rather than guessed: a flow mapping (`{a: 1}`), a
# sequence item, a quoted number, a multi-line scalar. Call arguments were
# the row's other named carrier; they are not read (research note §4 gives the
# measurement and what re-opens it).
CONFIG_ROOTS = ("config",)
_YAML_SCALAR = re.compile(r"^\s*([A-Za-z_][\w.-]*)\s*:\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(?:#(.*))?$")


def yaml_pairs_in(path: str, src: str, owners: Owners) -> List[Pair]:
    """`pairs_in` for a YAML file: every numeric scalar whose own comments
    cite an owner. The key is upper-cased for `_forms`, so `*_days` gets the
    weeks conversion a `*_DAYS` constant gets."""
    lines = src.splitlines()
    out: List[Pair] = []
    for i, ln in enumerate(lines, 1):
        m = _YAML_SCALAR.match(ln)
        if not m:
            continue
        raw = m.group(2)
        value = float(raw) if any(ch in raw for ch in ".eE") else int(raw)
        inline = (m.group(3) or "").strip()
        claim = comment_block(lines, i, i)
        out += _classify(path, i, m.group(1), value, claim, inline, owners, forms_name=m.group(1).upper())
    return out


def scan(repo: str = ".", vault: Optional[str] = None,
         roots: Iterable[str] = SCAN_ROOTS, config_roots: Iterable[str] = CONFIG_ROOTS) -> List[Pair]:
    import yaml
    from adaptive_apex.governance import ruling_register as _rr
    vault = vault or DEFAULT_VAULT
    master_path = os.path.join(repo, MASTER)
    master = yaml.safe_load(open(master_path, encoding="utf-8")) if os.path.exists(master_path) else {}
    led_path = os.path.join(repo, "MILESTONE_LEDGER.md")
    ledger = open(led_path, encoding="utf-8", errors="replace").read() if os.path.exists(led_path) else ""
    owners = Owners({r.ruling_id: r.text for r in _rr.RULINGS}, master, vault, ledger,
                    conditional=[r.ruling_id for r in _rr.RULINGS if r.trigger_condition])
    out: List[Pair] = []
    for root in roots:
        for dp, _, fs in os.walk(os.path.join(repo, root)):
            for f in sorted(fs):
                if f.endswith(".py"):
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, repo).replace("\\", "/")
                    out += pairs_in(rel, open(p, encoding="utf-8", errors="replace").read(), owners)
    for root in config_roots:
        for dp, _, fs in os.walk(os.path.join(repo, root)):
            for f in sorted(fs):
                if f.endswith((".yaml", ".yml")):
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, repo).replace("\\", "/")
                    out += yaml_pairs_in(rel, open(p, encoding="utf-8", errors="replace").read(), owners)
    return out


# ------------------------------------------------------------ MISNAMED ids --
#
# Found by the value lens's first live run, which it could NOT itself flag:
# `regime_forecast.py` cites "R-EST-9 — THE CALIBRATION HAIRCUT. Ruled by
# Hussain, 2026-08-25" (ledger addendum 82), and the register's R-EST-9 is a
# 2026-08-14 ruling that statsmodels is a test-side oracle. One id, two
# rulings; the haircut is absent from the register. The orphan-citation check
# passes it — the id exists. A TITLE the code gives a ruling ("R-ID — Title")
# sharing NO significant word with that ruling's register text is the cheap,
# number-free signal. Measured 2026-10-05: 12 titled citations of registered
# rulings; one shares no word, and it is the collision.

#: a TITLE has a heading's shape: the id OPENS its line (after comment, bold
#: and heading marks) and a dash or colon follows. A mid-sentence clause
#: ("under R-CL-20, ZERO new trials"; "per R-CL-19 — never a re-derivation")
#: is not a title — both were read as one by the first form of this rule.
_TITLE = re.compile(r"^[\s#:*>|-]*(R-[A-Z]+(?:-[A-Z0-9]+)*-\d+[a-z]?)\*{0,2}\s*(?:—|–|:)\s*(?:the\s+)?\*{0,2}"
                    r"([A-Za-z][A-Za-z' -]{5,60}?)(?=[.*\n(;]|$)")
_STOP = {"the", "and", "for", "with", "from", "that", "this", "ruled", "hussain", "ruling",
         "which", "answers", "supersedes", "alias", "when", "into", "they", "their"}


@dataclass(frozen=True)
class Misnamed:
    path: str
    line: int
    ruling: str
    title: str


def misnamed_in(path: str, src: str, register: Dict[str, str]) -> List[Misnamed]:
    out = []
    for i, ln in enumerate(src.splitlines(), 1):
        for m in _TITLE.finditer(ln):
            rid, title = m.group(1), m.group(2).strip()
            if rid not in register or not title[:1].isupper():
                # F74 / CL-868: a title is capitalised ("R-EST-9 — THE CALIBRATION HAIRCUT"); a lower-case
                # clause after the dash is prose ("R-CL-16 — needs no profile."), read as a title before
                continue
            words = {w for w in re.findall(r"[a-z]{4,}", title.lower()) if w not in _STOP}
            if len(words) >= 2 and not any(w[:6] in register[rid] for w in words):
                out.append(Misnamed(path, i, rid, title))
    return out


def scan_misnamed(repo: str = ".", roots: Iterable[str] = SCAN_ROOTS + ("tools",)) -> List[Misnamed]:
    from adaptive_apex.governance import ruling_register as _rr
    register = {r.ruling_id: (r.text + " " + r.basis).lower() for r in _rr.RULINGS}
    out: List[Misnamed] = []
    for root in roots:
        for dp, _, fs in os.walk(os.path.join(repo, root)):
            for f in sorted(fs):
                # the register defines the ids and this lens quotes the case it
                # was built on: neither is a citation
                if f.endswith(".py") and f not in ("ruling_register.py", "cited_values.py"):
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, repo).replace("\\", "/")
                    out += misnamed_in(rel, open(p, encoding="utf-8", errors="replace").read(), register)
    return out


def receipt_from(run_on: str, pairs: List[Pair], shadow: bool = False,
                 misnamed: Optional[List[Misnamed]] = None) -> CheckReceipt:
    misnamed = misnamed or []
    from collections import Counter
    c = Counter(p.state for p in pairs)
    counts = ", ".join(f"{k} {c.get(k, 0)}" for k in ("AGREE", "UNBACKED", "SILENT", "UNRESOLVED", "CONDITIONAL"))
    bad = [p for p in pairs if p.state == "UNBACKED"]
    parts = []
    if bad:
        parts.append(f"{len(bad)} constant(s) claim a value their cited owner does not state: "
                     + "; ".join(f"{p.path}:{p.line} {p.name}={p.value:g} cites {p.owner} — \"{p.claim[:90]}\""
                                 for p in bad[:12]))
    if misnamed:
        parts.append(f"{len(misnamed)} citation(s) title a ruling its register text does not describe "
                     f"(an id naming another ruling): "
                     + "; ".join(f"{m.path}:{m.line} {m.ruling} — \"{m.title}\"" for m in misnamed[:8]))
    outcome = "AMBER" if parts else "GREEN"
    head = " | ".join(parts) if parts else \
        "every constant that claims a ruled value is stated by the owner it cites, and every titled ruling matches its id"
    detail = f"{head} || {len(pairs)} cited constants: {counts}"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: " + detail
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                        component_label="Shared truth layer", question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=f"module constants under {', '.join(SCAN_ROOTS)}; numeric "
                        f"config values under {', '.join(CONFIG_ROOTS)}; the ruling "
                        f"register; {MASTER}; vault {ARCH_DIR}", detail=detail)


def cited_values_receipt(run_on: str, repo: str = ".", vault: Optional[str] = None,
                         shadow: bool = False) -> Tuple[CheckReceipt, List[Pair]]:
    pairs = scan(repo, vault)
    return receipt_from(run_on, pairs, shadow, scan_misnamed(repo)), pairs
