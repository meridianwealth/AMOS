"""MC gate for F25's fold (CL-242 and register row L26 (c)) — does every ruling the record states is owed
reach a reader, and does the cited-values lens see the two money-path numbers that live in config?

THE GAPS (R3), named before the build:
  * CL-242: `adaptive_apex/alerts/rulings.py` read only the FIRST RULINGS paragraph of a block, so a raise in
    a dated note's own RULINGS line reached no queue; `_retired_by_note` read a note FILED "under addendum N"
    as settling N, so every sitting note under 665 retired every raise 665 still owed; and a decision stated
    owed only in PROSE (665 and 686 on the 25 bps floor) was on no RULINGS line, so nothing named it.
  * L26 (c): `adaptive_apex/health/cited_values.py` read `.py` constants only and found no pair for either
    economics-gate ruling, because both numbers are `config/system.yaml` keys; and a ruling whose value
    holds only until a trigger (the haircut's) would read AGREE on the value it now says should have moved.
research/R-CL242-sitting-reach.md is the reasoning.

FOUR LEGS, each on the SHIPPED code and, on the same path, on each plant:
  L1 LEDGERS    seeded ledgers of 2-5 addenda: a first RULINGS paragraph owed or quiet; notes with their own
                raise, a restatement of their own addendum's raise, a quiet note, a sitting note FILED under
                the addendum ruling something else, a "the five of N were carried as resolved" note; item-level
                dispositions (`ADD-N`, `ADD-N.rK`) placed before or after the notes; an owed PROSE sentence.
                Truth by the module's stated convention, computed here independently. Scored on
                `_ledger_items`. CIRCULAR: grammar and reader share an author; it proves the reader keeps
                its convention under order and noise, nothing more.
  L2 PROSE      seeded block bodies of owed, conditional, negated, quoted (one quote SPANNING a sentence end),
                code-span, given, provisional, owed-by-a-session and narrative sentences, with markup and
                random wrapping. Scored on `_body_prose` -> `prose_sentence`. CIRCULAR, as L1.
  L3 REAL       the live ledger: (a) no item the pre-fold reader (commit 4a86d82) queued is lost; (b) ADD-665
                is queued; (c) CL-242's two sentences read OWED; (d) `_retired_by_note`'s prefilter equals a
                full-ledger search for every addendum from 500; (e) the live config pairs both economics
                rulings and reads the haircut's conditional owner as CONDITIONAL.
  L4 CONFIG     seeded YAML scalars citing a stating owner, a silent owner, a conditional owner, with and
                without a claim word, plus shapes the reader must not read; each scalar's `.py` twin must
                classify identically (one classifier).

THE PLANTS, each MUST read RED: first paragraph only (L1); "under addendum N" retires N (L1, L3); a
restatement asked again (L1); a bare disposition retires a later note (L1); prose put into the queue (L1);
quotations stripped per sentence (L2); negation ignored (L2); the prefilter keyed on "addendum N" alone (L1,
L3); a conditional owner read as stating (L3, L4); the YAML reader absent (L3, L4).

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.

    py -3.14 scripts/mc_cl242_sitting_reach.py --run-on 2026-10-14 [--n 400]
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import importlib.util
import json
import random
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.health import cited_values as CV  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["first RULINGS paragraph only: a note's own raise reaches no queue (L1)",
            "a note FILED under addendum N retires N's raises, the old rule (L1, L3)",
            "a note restating its own addendum's raise is asked again (L1)",
            "a bare ADD-N disposition retires a note written after it (L1)",
            "a prose detection put into his queue (L1)",
            "quotations stripped per sentence, so a quote spanning a sentence end is read as prose (L2)",
            "the prose negation cue ignored (L2)",
            "the retirement prefilter keyed on 'addendum N' alone, losing 'of N ... carried as resolved' (L1, L3)",
            "a conditional owner read as stating its value (L3, L4)",
            "the YAML reader absent (L3, L4)",
            "a ruled-held item whose row has left the deferred watch, read as held rather than lost (L3)"],
    "green": ["rulings_paragraphs, _note_items, _retired_by_note, _note_part_retired, _restates_own, "
              "prose_sentence, _body_prose and prose_audit in adaptive_apex/alerts/rulings.py; _classify and "
              "yaml_pairs_in in adaptive_apex/health/cited_values.py, as shipped"],
    "same_path": ("every leg runs one scorer over the shipped functions; a plant replaces exactly one module "
                  "attribute for the duration of its run and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT_DIR = REPO / "artifacts" / "cl242_sitting_reach"
PRE_FOLD = "4a86d823febc19c1545e34d0f1790a52a20ba126"
# L3 (a)'s oracle constant RE-POINTED under R-F118-2 (RULED, addendum 936), as its own act (session A9,
# 2026-11-18, F35): a ledger item the pre-fold reader queued may leave the queue ONLY where a later RATIFIED
# ruling holds its question to an occasion, and only while the row it names is on `rulings.deferred_watch`
# (CL-703, addendum 1189). ADD-1060's raise names CL-221 alone; R-CL221-1 (Hussain, "yes", addendum 1060)
# holds the futures question until the first strategies reach T2 and Stage 1 is exited. Asking it now would
# be the re-ask R2 forbids. Each id maps to (the ruling that moved it, the row whose watch must carry it).
RULED_HELD = {"ADD-1060": ("R-CL221-1, addendum 1060", "CL-221")}


# ------------------------------------------------------------------ L1 ledgers --

def ledger_world(rng: random.Random):
    """(ledger text, the ids the convention says are queued)."""
    blocks, truth, base = [], set(), 600 + rng.randrange(0, 300)
    count = rng.randint(2, 5)
    tail: list = []
    for j in range(count):
        n = base + j
        first_owed = rng.random() < 0.6
        lines = [f"## Addendum {n} — world {j} (2026-10-1{j})", "", f"Body of {n}."]
        if rng.random() < 0.3:
            lines += ["", "The cap on this path is owed a ruling, and stays so."]          # prose: never queued
        lines += ["", "RULINGS: " + (f"none taken. ONE RAISED for Hussain: whether X{n}." if first_owed
                                     else "none taken and none raised."), ""]
        first_alive = first_owed
        if first_owed and rng.random() < 0.15:                                             # bare, BEFORE notes
            lines += [f"*Dated note 2026-10-15 (F25) — ADD-{n} RULED: \"yes\", line {j}.*", ""]
            first_alive = False
        k, notes = 1, []
        for _ in range(rng.randint(0, 3)):
            kind = rng.choice(["raise", "restate", "quiet", "sitting", "carried"])
            if kind == "raise":
                k += 1
                lines += [f"*Dated note 2026-10-16, under addendum {n}.* More.", "",
                          f"RULINGS: ONE RAISED for Hussain: whether Y{n}{k}.", ""]
                notes.append(f"ADD-{n}.r{k}")
            elif kind == "restate":
                k += 1
                lines += [f"*Dated note 2026-10-16, under addendum {n}.* Suite.", "",
                          f"RULINGS: none taken by this note; addendum {n}'s raised item stands.", ""]
            elif kind == "quiet":
                k += 1
                lines += [f"*Dated note 2026-10-16, under addendum {n}.* Suite.", "",
                          "RULINGS: none taken and none raised.", ""]
            elif kind == "sitting":
                k += 1
                lines += [f"*Dated note 2026-10-16, under addendum {n} (the rulings sitting) — CL-{9 + j} RULED.* "
                          "Hussain, verbatim: *\"yes\"*, ratified.", "", f"RULINGS: one taken, CL-{9 + j}'s cap.", ""]
            else:
                lines += [f"*Dated note 2026-10-16:* the five of {n} were carried as resolved.", ""]
                first_alive = False
        if first_alive:
            truth.add(f"ADD-{n}")
        truth |= set(notes)
        for nid in notes:                                                                  # item-level, at end
            if rng.random() < 0.25:
                tail.append(f"*Dated note 2026-10-20 (F25) — {nid} RULED: \"no\", line 1.*")
                truth.discard(nid)
        if rng.random() < 0.1:                                                             # bare, AFTER all
            tail.append(f"*Dated note 2026-10-20 (F25) — ADD-{n} RULED: \"yes to all\", line 2.*")
            truth = {t for t in truth if not (t == f"ADD-{n}" or t.startswith(f"ADD-{n}."))}
        blocks.append("\n".join(lines))
    text = "# ledger\n\n" + "\n".join(blocks) + "\n" + "\n\n".join(tail) + "\n"
    return text, truth


def run_l1(worlds, tmp: Path):
    bad, path = 0, tmp / "MILESTONE_LEDGER.md"
    for text, truth in worlds:
        path.write_text(text, encoding="utf-8")
        got = {i.id for i in RL._ledger_items(str(tmp), vault=str(tmp))}
        bad += got != truth
    return [bad, len(worlds)]


# ------------------------------------------------------------------ L2 prose --

OWED = ["{s} is owed a ruling.", "{s}'s own ruling stays owed.", "Still owed: {s}.", "{s} is NOT ruled.",
        "{s} is a BLANK BRACKET and is not ruled.", "Blocked on: Hussain's ruling on {s}.",
        "That cap is Hussain's call.", "{s} needs a ruling before it moves."]
NOT_OWED = ["No ruling is owed for {s}.", "No blank bracket was encountered for {s}.",
            "{s} was RULED by Hussain and is no longer owed a ruling.",
            "{s} is self-resolved provisionally, awaiting his confirm.",
            "The figures for {s} are owed by a dedicated session.",
            "`{s} owed a ruling` is the cue.", "The sitting put {s} to him as a BLANK BRACKET.",
            "He wrote \"{s} is owed a ruling. It was\" in the note.", "{s} was measured twice."]
COND = ["Owed when {s} is first set: which applies."]
SUBJECTS = ["the floor", "the **haircut**", "L", "the retention rule", "CL-41 (i)", "the margin"]


def prose_world(rng: random.Random):
    sents, want = [], []
    for _ in range(rng.randint(2, 7)):
        pool, kind = rng.choice([(OWED, "OWED"), (NOT_OWED, ""), (COND, "CONDITIONAL")])
        sents.append(rng.choice(pool).format(s=rng.choice(SUBJECTS)))
        want.append(kind)
    width = rng.randint(30, 110)
    body = "## Addendum 700 — w\n" + "\n\n".join(textwrap.fill(s, width) for s in sents) + "\n\nRULINGS: none raised.\n"
    return body, sorted(k for k in want if k)


def run_l2(worlds):
    bad = 0
    for body, want in worlds:
        got = sorted(k for k in (RL.prose_sentence(s) for s in RL._body_prose(body)) if k)
        bad += got != want
    return [bad, len(worlds)]


# ------------------------------------------------------------------ L4 config --

#: synthetic owner ids, BUILT so no full id stands in this file's text: the estate's orphan scan reads
#: scripts/ and would report a literal one as a citation of a ruling the register lacks (found by the suite)
STA, SIL, TRG = (f"R-{k}-1" for k in ("STA", "SIL", "TRG"))
REG = {STA: "the bar is 0.5 of the edge.", SIL: "a haircut applies to the edge.",
       TRG: "it moves from 0.5 to 0.75 only when the trigger holds; until then it stays at 0.5."}


def config_world(rng: random.Random):
    """(yaml source, its .py twin built from the KEY rows only, truth). The twin is never made by deleting
    lines from the YAML: a deleted row's comment would merge into the next key's block (found by this
    gate's first run, 40 of 120 worlds)."""
    rows, krows, truth = [], [], []
    for i in range(rng.randint(1, 5)):
        cites = rng.sample(sorted(REG), rng.randint(1, 2))
        claim = rng.random() < 0.5
        text = f"{'ruled' if claim else 'see'} 0.5, " + " and ".join(cites)
        if rng.random() < 0.5:
            rows.append(f"# {text}\nkey_{i}: 0.5")
            krows.append(f"# {text}\nKEY_{i} = 0.5")
        else:
            rows.append(f"key_{i}: 0.5  # {text}")
            krows.append(f"KEY_{i} = 0.5  # {text}")
        backed = any(c == STA for c in cites)
        for c in cites:
            st = ("CONDITIONAL" if c == TRG else "AGREE" if (c == STA or backed)
                  else "UNBACKED" if claim else "SILENT")
            truth.append((f"key_{i}", c, st))
        if rng.random() < 0.3:
            rows.append(f"# {text}\nflow_{i}: {{x: 0.5}}")                                  # never read
            krows.append("")
    return "\n".join(rows) + "\n", "\n".join(krows) + "\n", sorted(truth)


def run_l4(worlds):
    bad = 0
    owners = CV.Owners(REG, {}, "", "", conditional=[TRG])
    for src, py, truth in worlds:
        got = sorted((p.name, p.owner, p.state) for p in CV.yaml_pairs_in("c.yaml", src, owners))
        twin = sorted((p.name.lower(), p.owner, p.state) for p in CV.pairs_in("c.py", py, owners))
        bad += got != truth or twin != truth
    return [bad, len(worlds)]


# ------------------------------------------------------------------ L3 real --

def _pre_fold_reader():
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/alerts/rulings.py"], cwd=REPO,
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(src)
    spec = importlib.util.spec_from_file_location("adaptive_apex.alerts._rulings_pre_fold", f.name)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "adaptive_apex.alerts"
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


_FULL: dict = {}


def run_l3(pre_reader, tmp: Path):
    """BOTH readers read ONE copy of the ledger's bytes. The first version read the live file for the
    shipped reader on every leg against a pre-fold reading taken once at the start; the ledger is appended
    by other sessions while the gate runs, so on 2026-10-14 every plant 'lost' five items the pre-fold
    reader no longer queued either (addendum 714 landed mid-run) - a stale baseline, not a defect."""
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    if _FULL.get("key") != hash(text):                      # the references do not depend on any plant
        _FULL.clear()
        _FULL["key"] = hash(text)
    snap = tmp / "l3"
    snap.mkdir(exist_ok=True)
    (snap / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")
    if "pre" not in _FULL:
        _FULL["pre"] = {i.id for i in pre_reader._ledger_items(str(snap), vault=None)}
    pre_ids = _FULL["pre"]
    got = {i.id for i in RL._ledger_items(str(snap), vault=None)}
    lost = sorted(pre_ids - got)
    held = [i for i in lost if i in RULED_HELD]
    watched = {r["id"] for r in RL.deferred_watch()} if held else set()
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    block = {int(parts[i]): parts[i + 1] for i in range(len(parts) - 2, 0, -2)}
    s665 = [s for s in RL._body_prose(block[665]) if "min_net_edge_bps" in s and "owed a ruling" in s]
    s686 = [s for s in RL._body_prose(block[686]) if "floor's own ruling stays owed" in s]
    nums = sorted({int(n) for n in re.findall(r"^## Addendum (\d+)", text, re.M) if int(n) >= RL.LEDGER_FROM})

    def full(n):
        return bool(re.search(rf"\bnote\b[^\n]{{0,200}}(?<!\bunder )\baddendum {n}\b[^\n]{{0,600}}\b(RESOLVED|ratif\w*|confirm\w*|taken)\b", text, re.I)
                    or re.search(rf"\bnote\b[^\n]{{0,60}}\b(RATIFICATION|RESOLUTION)\b[^\n]{{0,60}}\baddendum {n}\b", text, re.I)
                    or re.search(rf"\bof {n}\b[^\n]{{0,80}}\b(carried as resolved|resolved|ratified)\b", text, re.I))
    if "ref" not in _FULL:
        _FULL["ref"] = {n: full(n) for n in nums}
    differ = [n for n in nums if RL._retired_by_note(text, n) != _FULL["ref"][n]]
    pairs = [p for p in CV.scan(str(REPO), roots=()) if p.path == "config/system.yaml"]
    owners = {p.owner for p in pairs}
    hc = {p.owner: p.state for p in pairs if p.name == "edge_realization_haircut"}
    checks = {"no_item_lost": [i for i in lost if i not in RULED_HELD] == [],
              "held_items_watched": all(RULED_HELD[i][1] in watched for i in held),
              "add_665_queued": "ADD-665" in got,
              "cl242_sentences_owed": bool(s665 and s686) and all(RL.prose_sentence(s) == "OWED" for s in s665 + s686),
              "prefilter_equals_full_search": differ == [],
              "config_pairs_both_rulings": {"R-ECON-1", "R-ECON-2"} <= owners,
              "haircut_conditional_never_agree": hc.get("R-ECON-2") == "CONDITIONAL" and "AGREE" not in hc.values()}
    return {"checks": checks, "lost": lost, "held": {i: RULED_HELD[i][0] for i in held}, "prefilter_differs": differ[:10],
            "gained": sorted(got - pre_ids), "queued": len(got), "pre_fold_queued": len(pre_ids)}


# ------------------------------------------------------------------ plants --

def _swap(mod, name, value):
    @contextlib.contextmanager
    def cm():
        old = getattr(mod, name)
        setattr(mod, name, value)
        try:
            yield
        finally:
            setattr(mod, name, old)
    return cm()


def _old_retired_by_note(text, n):
    return bool(re.search(rf"\bnote\b[^\n]{{0,200}}\baddendum {n}\b[^\n]{{0,600}}\b(RESOLVED|ratif\w*|confirm\w*|taken)\b", text, re.I)
                or re.search(rf"\bnote\b[^\n]{{0,60}}\b(RATIFICATION|RESOLUTION)\b[^\n]{{0,60}}\baddendum {n}\b", text, re.I)
                or re.search(rf"\bof {n}\b[^\n]{{0,80}}\b(carried as resolved|resolved|ratified)\b", text, re.I))


def _narrow_prefilter(text, n):
    lines = "\n".join(ln for ln in RL._ledger_lines(text) if f"addendum {n}" in ln)
    return bool(re.search(rf"\bnote\b[^\n]{{0,200}}(?<!\bunder )\baddendum {n}\b[^\n]{{0,600}}\b(RESOLVED|ratif\w*|confirm\w*|taken)\b", lines, re.I)
                or re.search(rf"\bnote\b[^\n]{{0,60}}\b(RATIFICATION|RESOLUTION)\b[^\n]{{0,60}}\baddendum {n}\b", lines, re.I)
                or re.search(rf"\bof {n}\b[^\n]{{0,80}}\b(carried as resolved|resolved|ratified)\b", lines, re.I))


def _bare_anywhere(text, n, part, label, located):
    return RL._disposed(text, rf"\bADD-{n}\.{part}(?![.\w])") or RL._disposed(text, rf"\bADD-{n}(?![.\w])", 0)


_shipped_items = RL._ledger_items


def _prose_in_queue(repo, vault=None):
    out = _shipped_items(repo, vault)
    out += [RL.Item(id=a["id"], source="ledger", title="", waits_on=a["sentence"], proposed="", frees=0,
                    tier=5, age_key=0, one_way=False) for a in RL.prose_audit(repo, vault)]
    return out


def _per_sentence_quotes(body):
    keep, last = [], 0
    for m in RL._PARAGRAPH.finditer(body or ""):
        keep.append(body[last:m.start()]); last = m.end()
    keep.append((body or "")[last:])
    keep[0] = keep[0].split("\n", 1)[1] if "\n" in keep[0] else ""
    out = []
    for para in re.split(r"\n\s*\n", RL._STRUCK.sub(" ", "\n".join(keep))):
        if not para.lstrip().startswith("|"):
            out.extend(RL._PROSE_QUOTE.sub(" ", s) for s in RL._sentences(" ".join(para.split())))
    return out


class _CondBlind(CV.Owners):
    def __init__(self, *a, **k):
        k["conditional"] = ()
        super().__init__(*a, **k)


PLANTS = {
    "first_paragraph_only": lambda: _swap(RL, "_note_items", lambda *a, **k: []),
    "filed_under_retires": lambda: _swap(RL, "_retired_by_note", _old_retired_by_note),
    "restatement_asked_again": lambda: _swap(RL, "_restates_own", lambda s, n: False),
    "bare_retires_later_note": lambda: _swap(RL, "_note_part_retired", _bare_anywhere),
    "prose_in_queue": lambda: _swap(RL, "_ledger_items", _prose_in_queue),
    "quotes_per_sentence": lambda: _swap(RL, "_body_prose", _per_sentence_quotes),
    "negation_ignored": lambda: _swap(RL, "_PROSE_NEGATED", re.compile(r"(?!x)x")),
    "prefilter_addendum_only": lambda: _swap(RL, "_retired_by_note", _narrow_prefilter),
    "conditional_read_as_stating": lambda: _swap(CV, "Owners", _CondBlind),
    "yaml_reader_absent": lambda: _swap(CV, "yaml_pairs_in", lambda *a, **k: []),
    # R-F118-2's re-point must not hide a loss: a held item whose row has left the deferred watch is lost
    "held_item_unwatched": lambda: _swap(RL, "deferred_watch", lambda *a, **k: []),
}


def _legs(l1, l2, l4, pre_reader, tmp):
    r = {"L1": run_l1(l1, tmp), "L2": run_l2(l2), "L4": run_l4(l4)}
    r["L3"] = run_l3(pre_reader, tmp)
    r["red"] = r["L1"][0] > 0 or r["L2"][0] > 0 or r["L4"][0] > 0 or not all(r["L3"]["checks"].values())
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--out", default=None, help="write here instead of the dated record (a trial run)")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    l1, l2, l4 = [], [], []
    for s in seeds:
        rng = random.Random(s)
        l1 += [ledger_world(rng) for _ in range(a.n)]
        l2 += [prose_world(rng) for _ in range(a.n)]
        l4 += [config_world(rng) for _ in range(a.n)]
    pre_reader = _pre_fold_reader()
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "pre_fold_commit": PRE_FOLD}
    with tempfile.TemporaryDirectory() as tmp:
        green = _legs(l1, l2, l4, pre_reader, Path(tmp))
        out["green"] = green
        out["plants"] = {}
        for name, plant in PLANTS.items():
            with plant():
                r = _legs(l1, l2, l4, pre_reader, Path(tmp))
            out["plants"][name] = {"result": "RED" if r["red"] else "GREEN", **r}
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    ran = len(out["plants"])
    out["verdict"] = ("GREEN" if not green["red"] and reds == ran else "RED") + \
        f" — {reds} of {ran} plants RED; shipped: L1 {green['L1'][0]}/{green['L1'][1]} ledgers misrouted, " \
        f"L2 {green['L2'][0]}/{green['L2'][1]} prose worlds misread, L4 {green['L4'][0]}/{green['L4'][1]} " \
        f"config worlds misclassified, L3 {sum(green['L3']['checks'].values())}/{len(green['L3']['checks'])} live checks"
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out or OUT_DIR / f"mc_cl242_{a.run_on}.json")
    print(out["verdict"])
    print("  L3 live:", green["L3"]["checks"], "gained", green["L3"]["gained"])
    for name, p in out["plants"].items():
        failed = [k for k, v in p["L3"]["checks"].items() if not v]
        print(f"  plant {name}: {p['result']}  L1 {p['L1'][0]}  L2 {p['L2'][0]}  L4 {p['L4'][0]}  L3 failed {failed}")
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
