"""Set scalar values in a HAND-COMMENTED YAML file without touching anything
else in it — CL-102 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/ibkr_probe_prepare.py`
wrote two values into `config/system.yaml` by load, modify, `yaml.safe_dump`.
Every VALUE survived and every COMMENT was deleted: 262 lines to 77 and 170
comment lines to 0 on 2026-10-05, including the governance block stating that
editing the file cannot grant authority. That is not a PyYAML bug. YAML 1.2.2
§3.2.3.3 (A, the normative specification) says comments "must not have any
effect on the serialization tree or representation graph", so ANY
load-then-dump round trip is lossy by the specification's own model. The
estate had no way to change a value in a commented config and keep its prose.

**WHAT THIS DOES.** `set_scalars` locates each target with PyYAML's own
COMPOSER — every node carries its exact start and end mark — and changes
only that span: a scalar's characters are replaced in place, and an absent
LEAF key is inserted as one line at its parent mapping's indent, after the
parent's last entry. Then it PROVES the result and refuses rather than writes
when either proof fails:
  1. the edited text parses to exactly the original parse with the edits
     applied — nothing else moved;
  2. every line that was not edited is byte-identical and in order, and the
     line count moved by exactly the number of inserted lines.
`write_scalars` does the same to a file, keeping its line ending, through a
private temp file and `durable_replace.replace`, so a daemon reading the
config sees the old file or the new one, never a torn one.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It refuses, by name, every
shape it cannot edit provably — a flow mapping, a duplicate key, a non-scalar
or multi-line target, an absent intermediate mapping — instead of guessing,
and it serves any hand-maintained YAML in the estate, not the one probe.

**THE CONTRARY SOURCES, AND WHY NOT THEM.** ruamel.yaml (B, an open-source
round-trip library; not installed here) preserves comments by re-emitting the
whole document, and its own documentation lists edge cases where layout
moves; a whole-document re-emit is the thing that went wrong. A machine-owned
overlay file (the Kubernetes server-side-apply field-ownership model, git's
config includes — A as specifications) keeps machine and human values apart,
at the cost of a second place a value lives: 44 modules read
`config/system.yaml` and the probe's two values reach order placement
(`execution/live_ibkr_adapter.py`), so moving them is a money-path change this
fault does not justify.

**MEASURED (D, `scripts/mc_f22_harness_hygiene.py`, arm YAML).** On the real
`config/system.yaml` (269 lines, 176 comments) six edits including the
probe's own act kept 176 of 176 comments and changed at most one line;
`safe_dump` of the same file keeps 0 and 77 lines. A seeded fuzz of 3,000
commented worlds lost no comment and raised nothing; five planted traps were
each refused by name.

**LIMITS, STATED.** Block mappings only, string keys only, single-line
scalar targets only. An inserted value is written double-quoted (a JSON
string is a valid YAML double-quoted scalar); a comment on the line of a
REPLACED scalar is kept because only the scalar's span changes. Anchors and
aliases on the path are not resolved — such a document is refused by proof 1
if an edit would move another value. Determinism: pure text in, text out.
"""

from __future__ import annotations

import copy
import json
import os
from typing import Dict, Tuple

import yaml

Path_ = Tuple[str, ...]


class EditRefused(ValueError):
    """The edit could not be made PROVABLY; nothing was written."""


def _render(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise EditRefused(f"only scalars may be set, not {type(value).__name__}")


def _child(mapping, key):
    hits = [(k, v) for k, v in mapping.value
            if isinstance(k, yaml.ScalarNode) and k.value == key]
    if len(hits) > 1:
        raise EditRefused(f"key {key!r} appears {len(hits)} times")
    return hits[0] if hits else None


def _apply(obj, path: Path_, value) -> None:
    for k in path[:-1]:
        obj = obj.setdefault(k, {})
    obj[path[-1]] = value


def set_scalars(text: str, edits: Dict[Path_, object]) -> str:
    """Return `text` with each `path -> value` set, or raise `EditRefused`."""
    if not edits:
        return text
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    if not isinstance(root, yaml.MappingNode):
        raise EditRefused("the document is not a mapping")
    replace: Dict[int, Tuple[int, int, str]] = {}
    inserts: Dict[int, list] = {}
    for path, value in edits.items():
        path = tuple(path)
        node = root
        for depth, key in enumerate(path):
            where = ".".join(path[:depth]) or "<root>"
            if not isinstance(node, yaml.MappingNode):
                raise EditRefused(f"{where} is not a mapping")
            if node.flow_style:
                raise EditRefused(f"{where} is a flow mapping")
            hit = _child(node, key)
            last = depth == len(path) - 1
            if hit is None:
                if not last:
                    raise EditRefused(f"{'.'.join(path[:depth + 1])} is absent; "
                                      "only a leaf may be added")
                if not node.value:
                    raise EditRefused(f"{where} is empty; its indent is unknown")
                col = node.value[0][0].start_mark.column
                end = node.value[-1][1].end_mark
                at = end.line + (1 if end.column > 0 else 0)
                inserts.setdefault(at, []).append(
                    " " * col + f"{key}: {_render(value)}{newline}")
                break
            vnode = hit[1]
            if last:
                if not isinstance(vnode, yaml.ScalarNode):
                    raise EditRefused(f"{'.'.join(path)} is not a scalar")
                s, e = vnode.start_mark, vnode.end_mark
                if s.line != e.line:
                    raise EditRefused(f"{'.'.join(path)} spans lines")
                if s.line in replace:
                    raise EditRefused(f"two edits on line {s.line + 1}")
                replace[s.line] = (s.column, e.column, _render(value))
            node = vnode
    out = []
    inserted_at = set()
    for i in range(len(lines) + 1):
        for ins in inserts.get(i, []):
            if out and not out[-1].endswith(("\n", "\r")):
                out[-1] += newline
            inserted_at.add(len(out))
            out.append(ins)
        if i == len(lines):
            break
        ln = lines[i]
        if i in replace:
            a, b, r = replace[i]
            ln = ln[:a] + r + ln[b:]
        out.append(ln)
    new = "".join(out)
    # PROOF 1 — the parse is exactly the intended one.
    want = copy.deepcopy(yaml.safe_load(text))
    for path, value in edits.items():
        _apply(want, tuple(path), value)
    if yaml.safe_load(new) != want:
        raise EditRefused("the edited text does not parse to the intended values")
    # PROOF 2 — with exactly the inserted lines removed, every line is the
    # original, byte for byte; a replaced line differs only inside its
    # scalar's span. (Only the original's LAST line may gain a newline, where
    # an insert after it needed one.)
    new_lines = new.splitlines(keepends=True)
    if len(new_lines) != len(lines) + len(inserted_at):
        raise EditRefused("the line count moved by more than the inserted lines")
    kept = [ln for j, ln in enumerate(new_lines) if j not in inserted_at]
    for i, (old, got) in enumerate(zip(lines, kept)):
        if i == len(lines) - 1:
            old, got = old.rstrip("\r\n"), got.rstrip("\r\n")
        if i in replace:
            a, b, r = replace[i]
            if got[:a] != old[:a] or got[a + len(r):] != old[b:]:
                raise EditRefused(f"line {i + 1} changed outside its scalar")
        elif got != old:
            raise EditRefused(f"unedited line {i + 1} changed")
    return new


def write_scalars(path, edits: Dict[Path_, object]) -> str:
    """Apply `set_scalars` to the file at `path` and replace it whole.
    Returns the new text; writes nothing when nothing changes."""
    from adaptive_apex.runtime import durable_replace
    path = os.fspath(path)
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    new = set_scalars(text, edits)
    if new == text:
        return new
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        durable_replace.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return new
