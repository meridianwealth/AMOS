#!/usr/bin/env python3
"""
sectiongraph.py — build the real cross-reference graph for the AMOS vault.

Obsidian's link graph only sees [[wikilinks]] (204 edges in this vault).
The actual architectural dependency graph is carried in prose as
section-symbol references (795 instances). This tool parses those.

Canonical sections are declared by `section: NN` frontmatter in
01-architecture/. A reference is any inline occurrence of the section
symbol followed by digits. References to a section a note declares
locally (e.g. FIX1's own numbered clauses) are classified as self-refs
and excluded from the cross-note graph.

Usage:
    python3 sectiongraph.py <vault-path> [command]

Commands:
    backlinks <N>    who references section N
    outbound <file>  what a note references
    orphans          canonical sections nothing references
    broken           references to sections that do not exist
    ambiguous        section numbers claimed by more than one file
    emit [outfile]   generate an Obsidian-native backlinks index (wikilinks)
    report           full summary (default)
    json             dump the whole graph as JSON
"""

import sys
import re
import json
import os
from collections import defaultdict

SECTION_SYMBOL = "\u00a7"  # §

# Windows consoles often default to a codepage that cannot encode §.
# Force UTF-8 on stdout so output is identical across platforms.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# a reference: § followed by digits, optionally dotted subsections
REF_RE = re.compile(SECTION_SYMBOL + r"(\d+)(?:\.(\d+(?:\.\d+)*))?")

# A local anchor DECLARES a note's own numbered clause rather than citing
# architecture. Only two forms count, both requiring an explicit declaration
# marker. Table rows (| §46 |), list items (- §46) and wrapped continuation
# lines (    §46.8 ...) are CITATIONS, not declarations.
#   heading form:  ## §3 — Title
#   bold form:     **§3.1 — Title**
LOCAL_ANCHOR_RE = re.compile(
    r"^\s*(?:"
    r"#{1,6}\s*" + SECTION_SYMBOL + r"(\d+)"
    r"|"
    r"\*\*" + SECTION_SYMBOL + r"(\d+)(?:\.\d+)*\s*[\u2014\u2013-]"
    r")"
)

FRONTMATTER_SECTION_RE = re.compile(r"^section:\s*(\d+)\s*$", re.MULTILINE)

# A note may declare itself a companion rather than canonical text, either
# explicitly in frontmatter (role: companion) or by naming its canonical
# parent in the body ("Canonical text: [[S43-governance-gates]]").
ROLE_COMPANION_RE = re.compile(r"^role:\s*companion\s*$", re.MULTILINE | re.IGNORECASE)
CANONICAL_POINTER_RE = re.compile(
    r"^\s*(?:>\s*)?Canonical text:\s*\[\[([^\]|#]+)", re.MULTILINE | re.IGNORECASE
)

SKIP_DIRS = {".obsidian", ".git", ".pytest_cache", "node_modules", ".trash"}


def find_notes(vault):
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in sorted(files):
            if f.endswith(".md"):
                yield os.path.join(root, f)


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


YAML_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:", re.MULTILINE)


def frontmatter(text):
    """Return (block, malformed). Malformed = a genuine YAML block whose
    opening delimiter is not on line 1, which means Obsidian will NOT parse
    it. A `---` used as a Markdown horizontal rule is not frontmatter, so the
    block must actually contain key: value lines to count."""
    lines = text.splitlines()
    for i, line in enumerate(lines[:10]):
        if line.strip() == "---":
            for j in range(i + 1, min(len(lines), i + 40)):
                if lines[j].strip() == "---":
                    block = "\n".join(lines[i + 1:j])
                    body = [l for l in block.splitlines() if l.strip()]
                    if not body:
                        return "", False
                    # every non-blank line must look like YAML, else it is
                    # prose sitting between two horizontal rules
                    keyed = sum(1 for l in body if YAML_KEY_RE.match(l))
                    if keyed == 0 or keyed < len(body) / 2:
                        return "", False
                    return block, i != 0
            break
    return "", False


def has_whole_body_fence(text):
    """True where a bare fence wraps the note's entire body.

    THE SIGNATURE, and it is not the one you would guess. Every file in
    `01-architecture/` that carries a fence carries EXACTLY TWO bare ``` lines
    whose second is the LAST NON-EMPTY LINE of the file. Verified across all
    53 files, 2026-08-14: 51 match, 2 carry no fence at all
    (`00-ARCH-06-index.md`, `S43-G1-redefinition-and-G1-CERT.md`), and none
    carries one, three or more.

    **The opening fence's LINE NUMBER is deliberately not part of the test.**
    A rule keyed to "opens in the header region" looks right and is wrong:
    `S43-governance-gates.md` opens its fence at line 34, because it carries an
    extended prose header — a divergence-closed note — above the verbatim ARCH
    text. Keyed to a line window, §43 would have stayed silently blind while
    every other section was fixed, which is the failure mode this whole
    function is being repaired for.

    A trailing newline is irrelevant by construction:
    `S46-probability-and-stress-assessment.md` has none, so a naive count
    reports its closing fence at "191 of 190 lines". Testing against the last
    NON-EMPTY line makes the presence or absence of that newline immaterial.
    """
    lines = text.split("\n")
    fences = [i for i, line in enumerate(lines) if line.strip() == "```"]
    if len(fences) != 2:
        return False
    non_empty = [i for i, line in enumerate(lines) if line.strip()]
    return bool(non_empty) and fences[1] == non_empty[-1]


def strip_code(text):
    """Drop fenced code blocks so example syntax isn't parsed as references.

    R-TOOL-1 (ratified Hussain, 2026-08-14): a fence that wraps a note's whole
    body is NOT a code block and its contents stay parseable. Interior
    snippets elsewhere in the vault are stripped exactly as before.

    THE DEFECT THIS REPAIRS, AND ITS SCALE
    ---------------------------------------
    51 of 53 files in `01-architecture/` wrap their entire body in a bare
    fence, marking verbatim ARCH-06 text against the note's own commentary
    beneath "Source of truth: ARCH-06 v1.6. This governs." Stripping it
    deleted the architecture before parsing, so **this tool has never been
    able to see an architecture-to-architecture reference** — it answered
    "does §21 cite §35?" with a confident zero throughout the programme, while
    CLAUDE.md mandated it for exactly that question.

    The trade the old behaviour made: it suppressed 17 real architecture edges
    to suppress ONE spurious reference — `FIX2-canonical-cost-registry.md`'s
    `# MANDATORY — see §5` inside a genuine snippet. That one is still
    suppressed, and a test asserts it, because a fix that simply deleted this
    function would satisfy every positive assertion while quietly
    reintroducing the defect the function exists to prevent.

    **The architecture files are NOT unfenced**, deliberately: the fence does
    semantic work, unfencing would not remove the need to change this tool
    (the FIX2 snippet would remain parseable either way), and one file changes
    here rather than 51 — with no rendering change anywhere.
    """
    if has_whole_body_fence(text):
        return text
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


class Graph:
    def __init__(self, vault):
        self.vault = os.path.abspath(vault)
        self.canonical = defaultdict(list)   # section number -> [relpath]
        self.refs = defaultdict(list)        # relpath -> [(sec, sub, line, context)]
        self.local = defaultdict(set)        # relpath -> {locally declared sec}
        self.malformed = []                  # notes whose frontmatter won't parse
        self.companions = defaultdict(list)  # section number -> [(relpath, parent)]
        self.build()

    def rel(self, path):
        return os.path.relpath(path, self.vault)

    def build(self):
        for path in find_notes(self.vault):
            rp = self.rel(path)
            raw = read(path)

            fm, malformed = frontmatter(raw)
            if malformed:
                self.malformed.append(rp)
            m = FRONTMATTER_SECTION_RE.search(fm)
            if m:
                sec = int(m.group(1))
                pointer = CANONICAL_POINTER_RE.search(raw)
                if ROLE_COMPANION_RE.search(fm) or pointer:
                    parent = pointer.group(1).strip() if pointer else "(unnamed)"
                    self.companions[sec].append((rp, parent))
                else:
                    self.canonical[sec].append(rp)

            body = strip_code(raw)
            lines = body.splitlines()

            for line in lines:
                a = LOCAL_ANCHOR_RE.match(line)
                if a:
                    # two alternation branches; whichever matched holds the number
                    num = a.group(1) or a.group(2)
                    self.local[rp].add(int(num))

            own = {int(m.group(1))} if m else set()

            for i, line in enumerate(lines, 1):
                a = LOCAL_ANCHOR_RE.match(line)
                # An anchor line may still cite other sections after the
                # declaration ("**§2.3 — Amendment to §31.**"). Skip only the
                # declaration itself, not the rest of the line.
                anchor_end = a.end() if a else -1
                for r in REF_RE.finditer(line):
                    if r.start() < anchor_end:
                        continue
                    sec = int(r.group(1))
                    sub = r.group(2)
                    if sec in own:
                        continue
                    if sec in self.local[rp] and sec not in self.canonical:
                        continue  # note's own clause numbering
                    ctx = line.strip()
                    if len(ctx) > 90:
                        s = max(0, r.start() - 40)
                        ctx = ("..." if s else "") + line[s:r.start() + 50].strip() + "..."
                    self.refs[rp].append((sec, sub, i, ctx))

    # ---- queries -------------------------------------------------------

    def backlinks(self, sec):
        out = defaultdict(list)
        for rp, rs in self.refs.items():
            for s, sub, line, ctx in rs:
                if s == sec:
                    out[rp].append((sub, line, ctx))
        return out

    def outbound(self, rp):
        seen = defaultdict(list)
        for s, sub, line, ctx in self.refs.get(rp, []):
            seen[s].append((sub, line, ctx))
        return seen

    def is_index(self, rp):
        """A table-of-contents note lists every section without citing any of
        them substantively, so its rows would mask real orphans. Detected by
        naming convention only — deliberately NOT by how many sections a note
        references, because substantive notes (open-items.md) legitimately
        reference most of them. Anything else, pass --exclude explicitly."""
        base = os.path.basename(rp).lower()
        return bool(re.match(r"^00-.*(index|map)", base))

    def indexes(self):
        return sorted(rp for rp in self.refs if self.is_index(rp))

    def referenced(self, exclude=()):
        ex = {e.replace("\\", "/") for e in exclude}
        return {
            s
            for rp, rs in self.refs.items()
            if rp.replace("\\", "/") not in ex
            for s, _, _, _ in rs
        }

    def orphans(self, count_index=False, extra_exclude=()):
        """Sections with no inbound citation. By default, citations coming
        only from an index note do NOT count as substantive — pass
        count_index=True for the raw view."""
        exclude = list(extra_exclude)
        if not count_index:
            exclude += self.indexes()
        return sorted(set(self.canonical) - self.referenced(exclude))

    def broken(self):
        out = defaultdict(set)
        for rp, rs in self.refs.items():
            for s, _, _, _ in rs:
                if s not in self.canonical:
                    out[s].add(rp)
        return out

    def ambiguous(self):
        return {s: f for s, f in self.canonical.items() if len(f) > 1}

    def hottest(self, n=15):
        c = defaultdict(int)
        for rs in self.refs.values():
            for s, _, _, _ in rs:
                c[s] += 1
        return sorted(c.items(), key=lambda x: -x[1])[:n]

    def label(self, sec):
        f = self.canonical.get(sec)
        comp = self.companions.get(sec)
        if not f:
            return "(no canonical file)"
        if len(f) == 1:
            base = os.path.basename(f[0])
            if comp:
                base += "  [+%d companion]" % len(comp)
            return base
        return " AND ".join(os.path.basename(x) for x in f) + "  <-- AMBIGUOUS"

    def as_dict(self):
        return {
            "canonical": {str(k): v for k, v in sorted(self.canonical.items())},
            "edges": {
                rp: sorted({s for s, _, _, _ in rs})
                for rp, rs in sorted(self.refs.items())
            },
        }


def main():
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    vault = sys.argv[1]
    cmd = sys.argv[2] if len(sys.argv) > 2 else "report"
    arg = sys.argv[3] if len(sys.argv) > 3 else None
    g = Graph(vault)

    if cmd == "backlinks":
        if not arg:
            print("need a section number")
            sys.exit(1)
        sec = int(arg.lstrip(SECTION_SYMBOL))
        print("%s%d  %s" % (SECTION_SYMBOL, sec, g.label(sec)))
        bl = g.backlinks(sec)
        if not bl:
            print("  nothing references it")
            return
        print("  referenced by %d note(s):\n" % len(bl))
        for rp in sorted(bl):
            print("  %s" % rp)
            for sub, line, ctx in bl[rp]:
                tag = "%s%d.%s" % (SECTION_SYMBOL, sec, sub) if sub else "%s%d" % (SECTION_SYMBOL, sec)
                print("      L%-5d %-10s %s" % (line, tag, ctx))
            print()

    elif cmd == "outbound":
        if not arg:
            print("need a file path")
            sys.exit(1)
        rp = os.path.relpath(os.path.abspath(arg), os.path.abspath(vault))
        ob = g.outbound(rp)
        print("%s references %d section(s):\n" % (rp, len(ob)))
        for s in sorted(ob):
            print("  %s%-4d %-55s (%dx)" % (SECTION_SYMBOL, s, g.label(s), len(ob[s])))

    elif cmd == "orphans":
        rest = sys.argv[3:]
        raw = "--all" in rest
        extra = [rest[i + 1] for i, a in enumerate(rest)
                 if a == "--exclude" and i + 1 < len(rest)]
        idx = g.indexes()
        o = g.orphans(count_index=raw, extra_exclude=extra)
        if raw:
            print("sections with no inbound reference at all (%d):\n" % len(o))
        else:
            print("sections with no SUBSTANTIVE citation (%d)." % len(o))
            disc = idx + extra
            if disc:
                print("Discounted: %s" % ", ".join(disc))
            print("Use --all to count index rows, --exclude PATH to add more.\n")
        for s in o:
            print("  %s%-4d %s" % (SECTION_SYMBOL, s, g.label(s)))
        if not o:
            print("  none")

    elif cmd == "broken":
        b = g.broken()
        print("references to non-existent sections (%d):\n" % len(b))
        for s in sorted(b):
            print("  %s%-4d cited by: %s" % (SECTION_SYMBOL, s, ", ".join(sorted(b[s]))))

    elif cmd == "ambiguous":
        a = g.ambiguous()
        print("section numbers claimed by more than one file (%d):\n" % len(a))
        for s in sorted(a):
            print("  %s%d" % (SECTION_SYMBOL, s))
            for f in a[s]:
                print("      %s" % f)

    elif cmd == "emit":
        # Generate a Markdown index where every § reference becomes a real
        # [[wikilink]], so Obsidian's graph and backlinks pane can see the
        # §-notation dependency structure natively.
        out = []
        out.append("---")
        out.append("tags: [generated, index]")
        out.append("---")
        out.append("")
        out.append("# Section backlinks index")
        out.append("")
        out.append("> [!warning] Generated file — do not hand-edit.")
        out.append("> Produced by `tools/sectiongraph.py emit`. Regenerate after")
        out.append("> any change to %s-references. Hand edits will be overwritten."
                   % SECTION_SYMBOL)
        out.append("")
        total = sum(len(v) for v in g.refs.values())
        out.append("%d reference edges across %d notes, %d canonical sections."
                   % (total, len(g.refs), len(g.canonical)))
        out.append("")

        amb = g.ambiguous()
        if amb:
            out.append("## Ambiguous sections")
            out.append("")
            for s in sorted(amb):
                names = ", ".join(
                    "[[%s]]" % os.path.splitext(os.path.basename(f))[0] for f in amb[s]
                )
                out.append("- **%s%d** is claimed by %s" % (SECTION_SYMBOL, s, names))
            out.append("")

        out.append("## Sections")
        out.append("")
        for sec in sorted(g.canonical):
            files = g.canonical[sec]
            heads = " / ".join(
                "[[%s]]" % os.path.splitext(os.path.basename(f))[0] for f in files
            )
            out.append("### %s%d — %s" % (SECTION_SYMBOL, sec, heads))
            out.append("")
            bl = g.backlinks(sec)
            if not bl:
                out.append("*No inbound references.*")
                out.append("")
                continue
            for rp in sorted(bl):
                stem = os.path.splitext(os.path.basename(rp))[0]
                subs = sorted({sub for sub, _, _ in bl[rp] if sub})
                detail = ""
                if subs:
                    detail = " — %s" % ", ".join(
                        "%s%d.%s" % (SECTION_SYMBOL, sec, s) for s in subs
                    )
                out.append("- [[%s]] (%dx)%s" % (stem, len(bl[rp]), detail))
            out.append("")

        text = "\n".join(out)
        if arg:
            with open(arg, "w", encoding="utf-8") as fh:
                fh.write(text)
            print("wrote %s (%d lines)" % (arg, len(out)))
        else:
            sys.stdout.write(text)

    elif cmd == "json":
        print(json.dumps(g.as_dict(), indent=2))

    else:  # report
        total = sum(len(v) for v in g.refs.values())
        print("=" * 62)
        print("  AMOS vault %s-reference graph" % SECTION_SYMBOL)
        print("=" * 62)
        print("  canonical sections   %d" % len(g.canonical))
        print("  notes with refs      %d" % len(g.refs))
        print("  reference edges      %d" % total)
        print()
        print("-- most referenced --")
        for s, n in g.hottest():
            print("  %s%-4d %-4dx  %s" % (SECTION_SYMBOL, s, n, g.label(s)))
        amb = g.ambiguous()
        if amb:
            print()
            print("-- AMBIGUOUS section numbers --")
            for s in sorted(amb):
                print("  %s%d -> %s" % (SECTION_SYMBOL, s, ", ".join(os.path.basename(f) for f in amb[s])))
        br = g.broken()
        if br:
            print()
            print("-- references with no canonical section --")
            for s in sorted(br):
                print("  %s%-4d cited by %d note(s)" % (SECTION_SYMBOL, s, len(br[s])))
        if g.malformed:
            print()
            print("-- MALFORMED frontmatter (Obsidian will not parse this) --")
            for rp in g.malformed:
                print("  %s" % rp)
        orp = g.orphans()
        if orp:
            print()
            print("-- sections with no SUBSTANTIVE citation --")
            idx = g.indexes()
            if idx:
                print("   (index notes discounted: %s)" % ", ".join(idx))
            for s in orp:
                print("  %s%-4d %s" % (SECTION_SYMBOL, s, g.label(s)))
        print()


if __name__ == "__main__":
    main()
