"""F46 REGISTER-SHAPE-UNWATCHED (CL-146, CL-161) — the break test.

Does `adaptive_apex/governance/register_shape.py` (a) see a re-render by
either editor on this machine, (b) never raise on the estate's own committed
registers, and (c) restore a re-rendered register without changing one cell's
content — while the three repairs reached for on 2026-10-08 fail visibly?

THE WRITERS ARE THE REAL ONES, PORTED, NOT IMAGINED.
  obsidian  Obsidian 1.14.4 `rebuildTable`/`getTableString` (app.js): the ONE
            table the cursor is in, every row completed to the widest, cell =
            "| " + text + pad, width max(5, longest+2) in UTF-16 units. This
            port reproduces the real 2026-10-08 damage 142/143 rows byte for
            byte (the 143rd is the owner's uncommitted edit) — leg `real`.
  vscode    Markdown All in One 3.6.3 `formatTable`: EVERY table, each row
            keeps its own cell count, widths in characters.

WORLDS. A committed version of the register drawn from the vault's own git
history, then edited the way sessions edit it between commits — new rows
appended to the fault log, cells of existing rows extended, some of them rows
carrying a BARE pipe — and only then re-rendered. The oracle is the edited
text before the writer ran; it never calls the module under test.

LEGS
  history   every committed version of every site register: the detector
            must read SOUND on all of them (its false-positive rate on the
            estate's own data, the handover's "measure what a guard refuses
            on REAL data").
  real      the two damaged files kept from 2026-10-08, restored from the
            commit that was HEAD at the time: every bare-pipe row byte-exact,
            zero content changes.
  worlds    planted worlds per seed, both writers, three snapshot states
            (none / stale / fresh).

The gate is GREEN when: detection 100%; zero WRONG rows (a row whose bytes
differ from the oracle where they were knowable — any RESTORED row, any row
unedited since the commit — or whose content differs at all); a refusal only
where an edited bare-pipe row has no snapshot holding it; history 0 flags;
real 0 content changes; the healthy twin untouched; every plant RED on every
seed; two fixed runs byte-identical.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance.id_registry import DEFAULT_VAULT, _cells  # noqa: E402
from adaptive_apex.governance.id_registry import _is_rule_row as _is_rule  # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_f46_register_shape.json"
FIXED_SEEDS = (20261009, 20261010)
WORLDS_PER_SEED = 60
FORENSIC = Path(os.environ.get("LOCALAPPDATA", "")) / "Temp" / "claude" / \
    "C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod" / \
    "7fa63f23-e72d-44d3-8086-05de7870677a" / "scratchpad"
#: F118 / CL-432, a section 46.3 repair (prediction: artifacts/f118_f46_repair_prediction_2026-11-04.md,
#: R-F118-1): the worlds' bases are the versions AS OF this vault commit, never the newest 60. The newest
#: window moved past every over-wide row, so three plants and the residue leg lost every eligible world on
#: unchanged code. f6226fc is the newest version carrying the stressor before this gate's own record; its
#: child 6ca6d2e carries 0 over-wide rows (measured), which is why a pin there read residue 29 of 30.
BASES_AS_OF = "f6226fcee051a53ce3a30f3c45eb020cfdfedbcd"
REAL_CASES = (("open-items.MANGLED-BACKUP.md", "0037794"),
              ("open-items.MANGLED-2.md", "6f0f063"))

R24 = {
    "red": [
        "GIT-CHECKOUT repair (take the last commit's file): loses every row "
        "written since it — the route a reader reaches for first",
        "SPLIT-AND-REJOIN repair (rebuild every row of the damaged table from "
        "its cells): freezes `| ρ₁ |` into an unedited bare-pipe row — the "
        "trap session -10's first draft fell into",
        "WHITESPACE-COLLAPSE verifier (compare cells with whitespace removed "
        "against the commit): reads a damaged, UNREPAIRED file as 'no content "
        "lost' — the check run on 2026-10-08",
        "EVERY-LINE-ONE-WIDTH detector (this build's own first draft): blind "
        "to the VS Code writer on a table holding an over-wide row, and to a "
        "re-render sessions then edited over",
        "ROWS-ONLY repair verified by 'the sites parse' (what ran on "
        "2026-10-08): passes the padded delimiter row it leaves — the residue "
        "the live register carried until this fold",
    ],
    "green": [
        "the healthy twin: the same edited worlds with NO writer run — the "
        "detector reads SOUND and restore() changes nothing",
        "history: every committed version of every site register reads SOUND",
    ],
    "same_path": "every arm goes through register_shape.diagnose and restore "
                 "on the same world; the plants replace only the repair or "
                 "the detector",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "the run day as YYYYMMDD"},
}


# ---------------------------------------------------------------- writers --

def _split(line: str) -> List[str]:
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def _w16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def _wchar(s: str) -> int:
    return sum(1 for ch in s if not unicodedata.combining(ch))


def obsidian(text: str, table_no: int) -> str:
    """Obsidian 1.14.4 Live Preview, on ONE table."""
    lines = text.split("\n")
    t = RS.tables(text)[table_no]
    rows = [_split(l) for l in lines[t.first:t.last + 1]]
    n = max(len(r) for r in rows)
    rows = [r + [""] * (n - len(r)) for r in rows]
    W = [max(5, max(_w16(r[i]) for k, r in enumerate(rows) if k != 1) + 2) for i in range(n)]
    out = []
    for k, r in enumerate(rows):
        if k == 1:
            out.append("".join("| " + "-" * (W[i] - 2) + " " for i in range(n)) + "|")
        else:
            out.append("".join("| " + r[i] + " " * (W[i] - _w16(r[i]) - 1) for i in range(n)) + "|")
    return "\n".join(lines[:t.first] + out + lines[t.last + 1:])


def vscode(text: str) -> str:
    """Markdown All in One 3.6.3, on EVERY table."""
    lines = text.split("\n")
    for t in reversed(RS.tables(text)):
        rows = [_split(l) for l in lines[t.first:t.last + 1]]
        n = max(len(r) for r in rows)
        W = [3] * n
        for k, r in enumerate(rows):
            if k == 1:
                continue
            for i, c in enumerate(r):
                W[i] = max(W[i], _wchar(c))
        out = []
        for k, r in enumerate(rows):
            if k == 1:
                out.append("| " + " | ".join("-" * W[i] for i in range(len(r))) + " |")
            else:
                out.append("| " + " | ".join(c + " " * (W[i] - _wchar(c)) for i, c in enumerate(r)) + " |")
        lines[t.first:t.last + 1] = out
    return "\n".join(lines)


# ---------------------------------------------------------------- plants --

def plant_git_checkout(damaged: str, head: str) -> str:
    return head


def plant_split_rejoin(damaged: str) -> str:
    lines = damaged.split("\n")
    for t in RS.tables(damaged):
        if not RS.inspect_table(t).rerendered:
            continue
        for k in range(t.first, t.last + 1):
            c = _split(lines[k])
            while c and c[-1] == "":
                c.pop()
            lines[k] = "| " + " | ".join(c) + " |"
    return "\n".join(lines)


def plant_collapse_verifier(damaged: str, head: str) -> bool:
    """True = 'no content lost'. The comparison run on 2026-10-08."""
    def cells(t):
        out = []
        for l in t.split("\n"):
            if l.startswith("|") and not re.fullmatch(r"[\s|:-]+", l):
                out.extend(re.sub(r"\s+", "", c) for c in l.split("|") if c.strip())
        return out
    d, h = set(cells(damaged)), cells(head)
    return all(c in d for c in h)


def plant_parse_only(text: str) -> bool:
    """True = 'repaired'. The verification run after the 2026-10-08 repair:
    the declared sites parse again. It passes the delimiter-row residue."""
    return RS._parse_error(text, "open-items.md") is None


def residue(pre: str, damaged: str, table_no: int) -> str:
    """What a rows-only repair leaves: every row back, the writer's padded
    delimiter row still in place — the live register's state on 2026-10-09."""
    P, D = pre.split("\n"), damaged.split("\n")
    tp, td = RS.tables(pre)[table_no], RS.tables(damaged)[table_no]
    P[tp.first + 1] = D[td.first + 1]
    return "\n".join(P)


def edited_over(rng: random.Random, pre: str, damaged: str, table_no: int,
                share: float = 0.4) -> Tuple[str, str]:
    """(oracle, residue world): sessions edit `share` of a re-rendered table's
    rows AFTER the re-render, each edited row returning to the house style.
    The oracle is the same edits applied to the pre-damage text."""
    P, D = pre.split("\n"), damaged.split("\n")
    tp, td = RS.tables(pre)[table_no], RS.tables(damaged)[table_no]
    width = len(_cells(tp.lines[0]))
    rows = [k for k in range(2, len(tp.lines)) if len(_cells(tp.lines[k])) == width]
    for k in rng.sample(rows, int(len(rows) * share)):
        c = _cells(P[tp.first + k])
        c[1] = c[1] + f" (edited after the re-render, r{rng.randint(100, 999)})"
        new = "| " + " | ".join(x.replace("|", "\\|") for x in c) + " |"
        P[tp.first + k] = new
        D[td.first + k] = new
    return "\n".join(P), "\n".join(D)


def writer_aligned(t) -> bool:
    """GROUND TRUTH for the history leg, independent of the detector: at least
    half of the table's non-delimiter rows carry a padding run before a pipe.
    The house style pads nothing; an aligning writer pads nearly every row."""
    rows = [l for k, l in enumerate(t.lines) if k != 1]
    return len(t.lines) >= 3 and sum(bool(re.search(r"\S  +\|", l)) for l in rows) * 2 >= len(rows)


def plant_one_width(t) -> bool:
    """This build's first-draft detector: every line exactly one width."""
    return (len(t.lines) >= 3 and (len({_w16(l) for l in t.lines}) == 1
                                   or len({len(l) for l in t.lines}) == 1)
            and any(re.search(r"\S  +\|", l) for l in t.lines))


# ------------------------------------------------------------------ vault --

def _git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(DEFAULT_VAULT), *a], capture_output=True,
                          text=True, encoding="utf-8", errors="replace").stdout


def history(register: str, at: Optional[str] = None) -> List[str]:
    return [h for h in _git("log", "--format=%h", *([at] if at else []),
                            "--", f"05-build/{register}").split()]


def show(rev: str, register: str) -> str:
    return _git("show", f"{rev}:05-build/{register}")


# ----------------------------------------------------------------- worlds --

FAULT_HEADER0 = "ID"


def _fault_table(text: str):
    for no, t in enumerate(RS.tables(text)):
        if _cells(t.lines[0])[:2] == ["ID", "Fault"]:
            return no, t
    return None, None


def make_world(rng: random.Random, base: str) -> Tuple[str, str, Dict]:
    """(stale_snapshot_text, pre_damage_text, meta). Edits fault-log rows the
    way sessions do between commits."""
    no, t = _fault_table(base)
    lines = base.split("\n")
    rows = list(range(t.first + 2, t.last + 1))
    width = len(_cells(t.lines[0]))
    bare = [k for k in rows if len(_cells(lines[k])) > width]
    plain = [k for k in rows if len(_cells(lines[k])) == width]
    edits: List[Tuple[str, int]] = []
    for k in rng.sample(plain, min(len(plain), rng.randint(1, 6))):
        edits.append(("plain", k))
    if bare and rng.random() < 0.5:
        edits.append(("bare", rng.choice(bare)))
    n_new = rng.randint(0, 4)
    half = len(edits) // 2
    stale = list(lines)
    for i, (kind, k) in enumerate(edits):
        tag = f" *Dated note w{rng.randint(1000, 9999)} — an edit after the commit.*"
        new = lines[k][:-2].rstrip() + tag + " |" if lines[k].endswith(" |") else lines[k] + tag
        lines[k] = new
        if i < half:
            stale[k] = new
    added = []
    for j in range(n_new):
        src = lines[rng.choice(plain)]
        c = _cells(src)
        c[0] = f"**CL-9{rng.randint(10, 99)}{j}**"
        c[-1] = "OPEN"
        added.append("| " + " | ".join(x.replace("|", "\\|") for x in c) + " |")
    lines[t.last + 1:t.last + 1] = added
    stale[t.last + 1:t.last + 1] = added[:len(added) // 2]
    meta = {"table_no": no, "edited": [(kind, k + 1) for kind, k in edits],
            "bare_edited": any(kind == "bare" for kind, _ in edits), "new_rows": n_new}
    return "\n".join(stale), "\n".join(lines), meta


def score(restored: str, oracle: str, head: str, damaged: str, proofs) -> Dict:
    """WRONG rows: content differs, or bytes differ where they were knowable."""
    O, R = oracle.split("\n"), restored.split("\n")
    H = set(head.split("\n"))
    if len(O) != len(R):
        return {"wrong": max(1, abs(len(O) - len(R))), "exact": False, "content_equal": False}
    kinds = {p.line: p.kind for p in proofs}
    wrong = 0
    for i, (o, r) in enumerate(zip(O, R)):
        if o == r:
            continue
        if RS._key(o) != RS._key(r):
            wrong += 1
        elif o in H or kinds.get(i + 1) == RS.RESTORED:
            wrong += 1                      # the bytes were knowable
    return {"wrong": wrong, "exact": restored == oracle,
            "content_equal": all(RS._key(o) == RS._key(r) for o, r in zip(O, R))}


def run_seed(seed: int, bases: List[str]) -> Dict:
    rng = random.Random(seed)
    out = {"worlds": 0, "detected": 0, "wrong_rows": 0, "exact": 0, "content_equal": 0,
           "refused_worlds": 0, "refused_unexpected": 0, "twin_untouched": 0,
           "plant": {"git_checkout_red": 0, "split_rejoin_red": 0,
                     "collapse_verifier_red": 0, "one_width_red": 0, "parse_only_red": 0},
           "plant_eligible": {"git_checkout": 0, "split_rejoin": 0,
                              "collapse_verifier": 0, "one_width": 0, "parse_only": 0},
           "residue_malformed": 0, "residue_restored_exact": 0,
           "edited_over": 0, "edited_over_detected": 0, "edited_over_sound": 0,
           "edited_over_refused": 0, "edited_over_one_width_blind": 0,
           "by_writer": {}, "by_snapshot": {}}
    for w in range(WORLDS_PER_SEED):
        base = rng.choice(bases)
        stale, pre, meta = make_world(rng, base)
        writer = "obsidian" if w % 2 == 0 else "vscode"
        snap = ("none", "stale", "fresh")[w % 3]
        damaged = obsidian(pre, meta["table_no"]) if writer == "obsidian" else vscode(pre)
        rep = RS.diagnose(damaged)
        out["worlds"] += 1
        bw = out["by_writer"].setdefault(writer, {"worlds": 0, "detected": 0})
        bw["worlds"] += 1
        if rep.verdict == RS.RERENDERED:
            out["detected"] += 1
            bw["detected"] += 1
        baselines = ([("fresh", pre)] if snap == "fresh" else
                     [("stale", stale)] if snap == "stale" else []) + [("HEAD", base)]
        r = RS.restore(damaged, baselines)
        bs = out["by_snapshot"].setdefault(snap, {"worlds": 0, "exact": 0, "refused": 0})
        bs["worlds"] += 1
        if r.refused:
            out["refused_worlds"] += 1
            bs["refused"] += 1
            # a refusal is EXPECTED only for an edited bare-pipe row the
            # baselines do not hold
            if not (meta["bare_edited"] and snap != "fresh"):
                out["refused_unexpected"] += 1
        else:
            s = score(r.text, pre, base, damaged, r.proofs)
            out["wrong_rows"] += s["wrong"]
            out["exact"] += s["exact"]
            out["content_equal"] += s["content_equal"]
            bs["exact"] += s["exact"]
        # the healthy twin: same world, no writer
        tw = RS.restore(pre, [("HEAD", base)])
        if RS.diagnose(pre).verdict == RS.SOUND and tw.text == pre and tw.tables_restored == 0:
            out["twin_untouched"] += 1
        # plants
        lost = [l for l in pre.split("\n") if l.startswith("| **CL-9")]
        if lost:
            out["plant_eligible"]["git_checkout"] += 1
            if any(l not in plant_git_checkout(damaged, base) for l in lost):
                out["plant"]["git_checkout_red"] += 1
        no, t = _fault_table(pre)
        bare_unedited = [l for l in pre.split("\n")[t.first:t.last + 1]
                         if len(_cells(l)) > len(_cells(t.lines[0])) and l in base.split("\n")]
        if writer == "obsidian" and bare_unedited:
            out["plant_eligible"]["split_rejoin"] += 1
            sr = plant_split_rejoin(damaged)
            if any(l not in sr.split("\n") for l in bare_unedited):
                out["plant"]["split_rejoin_red"] += 1
            out["plant_eligible"]["collapse_verifier"] += 1
            if plant_collapse_verifier(damaged, base) and damaged != pre:
                out["plant"]["collapse_verifier_red"] += 1
        # the residue a rows-only repair leaves (obsidian completes the table,
        # so its delimiter row is the wider one)
        if writer == "obsidian":
            res = residue(pre, damaged, meta["table_no"])
            out["plant_eligible"]["parse_only"] += 1
            rv = RS.diagnose(res).verdict
            out["residue_malformed"] += rv == RS.MALFORMED
            rr = RS.restore(res, [("HEAD", base)])
            out["residue_restored_exact"] += rr.text == pre
            if plant_parse_only(res):
                out["plant"]["parse_only_red"] += 1
            # the edited-over residue: no longer one width, still padded
            o2, rw = edited_over(rng, pre, damaged, meta["table_no"])
            out["edited_over"] += 1
            f2 = RS.inspect_table(RS.tables(rw)[meta["table_no"]])
            out["edited_over_detected"] += f2.rerendered
            out["edited_over_one_width_blind"] += not plant_one_width(RS.tables(rw)[meta["table_no"]])
            r2 = RS.restore(rw, [("HEAD", base)])
            if r2.refused:
                out["edited_over_refused"] += 1
                if not meta["bare_edited"]:
                    out["refused_unexpected"] += 1
            else:
                s2 = score(r2.text, o2, base, rw, r2.proofs)
                out["wrong_rows"] += s2["wrong"]
                out["edited_over_sound"] += RS.diagnose(r2.text).verdict == RS.SOUND
        if writer == "vscode" and meta.get("table_no") is not None:
            ft = RS.tables(damaged)[meta["table_no"]]
            if any(len(_cells(l)) > len(_cells(ft.lines[0])) for l in ft.lines):
                out["plant_eligible"]["one_width"] += 1
                if not plant_one_width(ft) and RS.inspect_table(ft).rerendered:
                    out["plant"]["one_width_red"] += 1
    return out


def leg_history() -> Dict:
    """Every committed version of every site register, every table, read by
    the detector AND by the independent ground truth `writer_aligned`.

    The first run of this leg demanded zero flags and failed on 48: the legacy
    register's table was committed ALIGNED from 502b6f0 (2026-08-07) to
    0a4156d (2026-10-06) and repaired by L08 — a real earlier re-render, which
    the detector read correctly. "History reads SOUND" was this gate's own
    false premise; the honest measure is agreement with a criterion that does
    not call the detector: false positives AND false negatives, both zero."""
    out = {"versions": 0, "tables": 0, "aligned_truth": 0, "false_pos": [], "false_neg": [],
           "malformed": [], "max_house_share": 0.0, "by_register": {}, "aligned_spans": {},
           "residue_only": 0, "max_unflagged_padded_share": 0.0}
    for reg in RS.site_registers():
        n = 0
        for rev in history(reg):
            text = show(rev, reg)
            if not text:
                continue
            n += 1
            for t in RS.tables(text):
                out["tables"] += 1
                f, truth = RS.inspect_table(t), writer_aligned(t)
                out["aligned_truth"] += truth
                tag = f"{reg}@{rev}:{f.first + 1}"
                if f.rerendered and not truth:
                    out["false_pos"].append(tag)
                if truth and not f.rerendered:
                    out["false_neg"].append(tag)
                if truth:
                    out["aligned_spans"].setdefault(f"{reg}:{_cells(t.lines[0])[0]}", []).append(rev)
                if f.malformed and not f.rerendered:
                    out["malformed"].append(tag)
                if f.residue_only:
                    out["residue_only"] += 1
                if not f.rerendered:
                    out["max_unflagged_padded_share"] = max(out["max_unflagged_padded_share"],
                                                            f.padded_share)
                if not truth and len(t.lines) >= 10:
                    share = max(RS._modal_share(t.lines, m)[0] for m in RS._MEASURES)
                    out["max_house_share"] = max(out["max_house_share"], round(share, 4))
        out["by_register"][reg] = n
        out["versions"] += n
    out["aligned_spans"] = {k: {"versions": len(v), "newest": v[0], "oldest": v[-1]}
                            for k, v in out["aligned_spans"].items()}
    return out


def leg_real() -> Dict:
    out = {"cases": 0, "content_changes": 0, "bare_rows_exact": 0, "bare_rows": 0,
           "detected": 0, "counts": {}, "unavailable": []}
    for name, rev in REAL_CASES:
        p = FORENSIC / name
        if not p.is_file():
            out["unavailable"].append(name)
            continue
        dmg = p.read_text(encoding="utf-8")
        base = show(rev, "open-items.md")
        out["cases"] += 1
        out["detected"] += RS.diagnose(dmg).verdict == RS.RERENDERED
        r = RS.restore(dmg, [("HEAD", base)])
        D, Rl, B = dmg.split("\n"), r.text.split("\n"), set(base.split("\n"))
        # a delimiter row is not content: its dashes are the writer's
        out["content_changes"] += sum(1 for a, b in zip(D, Rl)
                                      if RS._key(a) != RS._key(b)
                                      and not (_is_rule(a) and _is_rule(b)))
        for p_ in r.proofs:
            if p_.row_id in ("**CL-15**", "**CL-76**", "**CL-77**"):
                out["bare_rows"] += 1
                out["bare_rows_exact"] += Rl[p_.line - 1] in B
        for k, v in r.counts().items():
            out["counts"][k] = out["counts"].get(k, 0) + v
    return out


def judge(seeds: Dict[str, Dict], hist: Dict, real: Dict) -> Tuple[str, List[str]]:
    why: List[str] = []
    plants_run = 0
    for s, o in seeds.items():
        if o["detected"] != o["worlds"]:
            why.append(f"seed {s}: detected {o['detected']}/{o['worlds']}")
        if o["wrong_rows"]:
            why.append(f"seed {s}: {o['wrong_rows']} WRONG row(s)")
        if o["refused_unexpected"]:
            why.append(f"seed {s}: {o['refused_unexpected']} unexpected refusal(s)")
        if o["twin_untouched"] != o["worlds"]:
            why.append(f"seed {s}: twin touched in {o['worlds'] - o['twin_untouched']} world(s)")
        for p, n in o["plant"].items():
            base = p.replace("_red", "")
            el = o["plant_eligible"][base]
            if el == 0:
                why.append(f"seed {s}: plant {base} had no eligible world")
                continue
            plants_run += 1
            if n == 0:
                why.append(f"seed {s}: plant {base} never went RED ({el} eligible)")
        el = o["plant_eligible"]["parse_only"]
        if o["residue_malformed"] != el or o["residue_restored_exact"] != el:
            why.append(f"seed {s}: residue read MALFORMED {o['residue_malformed']}/{el}, "
                       f"restored exactly {o['residue_restored_exact']}/{el}")
        eo = o["edited_over"]
        if o["edited_over_detected"] != eo or o["edited_over_sound"] + o["edited_over_refused"] != eo:
            why.append(f"seed {s}: edited-over residue detected {o['edited_over_detected']}/{eo}, "
                       f"restored SOUND {o['edited_over_sound']}, refused {o['edited_over_refused']}")
    if hist["false_pos"] or hist["false_neg"]:
        why.append(f"history: {len(hist['false_pos'])} false positive(s) {hist['false_pos'][:3]}, "
                   f"{len(hist['false_neg'])} false negative(s) {hist['false_neg'][:3]}")
    # THE MARGIN, the one thing the history leg can say about the residue
    # signal independently: how close the house style ever came to it
    if hist["max_unflagged_padded_share"] > RS.RESIDUE_SHARE / 2:
        why.append(f"history: an unflagged table reached padded share "
                   f"{hist['max_unflagged_padded_share']}, within 2x of RESIDUE_SHARE")
    if not hist["aligned_truth"]:
        why.append("history: no aligned table exists in history, so the leg measured nothing "
                   "about detection")
    if real["cases"] and (real["content_changes"] or real["bare_rows_exact"] != real["bare_rows"]
                          or real["detected"] != real["cases"]):
        why.append(f"real: {real}")
    verdict = "GREEN" if not why else "RED"
    return f"{verdict} ({plants_run} plant runs across {len(seeds)} seeds)", why


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, default=None)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int(_dt.date.today().strftime("%Y%m%d"))
    bases = [show(r, "open-items.md") for r in history("open-items.md", BASES_AS_OF)[:60]]
    # a world starts from a HEALTHY register — the twin's premise; a version
    # committed with an aligned table is history, not a base (leg `history`)
    bases = [b for b in bases if b and _fault_table(b)[0] is not None
             and RS.diagnose(b).verdict == RS.SOUND]
    if not bases:           # CL-432: a pin the vault does not hold is named, never an empty draw
        print(f"RED: no base at BASES_AS_OF {BASES_AS_OF}; the vault does not hold it")
        return 1
    seeds = {str(s): run_seed(s, bases) for s in (*FIXED_SEEDS, fresh)}
    hist, real = leg_history(), leg_real()
    verdict, why = judge(seeds, hist, real)
    rep = {"gate": "mc_f46_register_shape", "verdict": verdict, "why": why,
           "bases": len(bases), "seeds": seeds, "history": hist, "real": real,
           "constants": {"ALIGNED_MIN_LINES": RS.ALIGNED_MIN_LINES,
                         "ALIGNED_SHARE": RS.ALIGNED_SHARE,
                         "WORLDS_PER_SEED": WORLDS_PER_SEED}}
    if not a.no_write:
        ARTIFACT.write_text(json.dumps(rep, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                            encoding="utf-8")
    print(verdict)
    for w in why:
        print("  -", w)
    for s, o in seeds.items():
        print(f"  seed {s}: worlds {o['worlds']} detected {o['detected']} wrong {o['wrong_rows']} "
              f"exact {o['exact']} refused {o['refused_worlds']} twin {o['twin_untouched']} "
              f"plants {o['plant']} eligible {o['plant_eligible']} snap {o['by_snapshot']}")
    print(f"  history: {hist['versions']} versions, {hist['tables']} tables, aligned (truth) "
          f"{hist['aligned_truth']}, FP {len(hist['false_pos'])}, FN {len(hist['false_neg'])}, "
          f"malformed {len(hist['malformed'])}, max house modal share {hist['max_house_share']}, "
          f"spans {hist['aligned_spans']}")
    print(f"  real: {real}")
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
