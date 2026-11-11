r"""F109 gate — does an adopt refuse exactly the acts no ruling authorises, does
the nightly name exactly the records that contradict each other, and what does
each alternative the ruling's words admit let through? Research note
`research/R-F109-adopt-authority.md`; CL-367, option A RULED in addendum 874.

    py -3.14 scripts/mc_f109_adopt_authority.py              # fixed seeds
    py -3.14 scripts/mc_f109_adopt_authority.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_f109_adopt_authority.py --record     # the dated record

READ-ONLY on the estate: every world is a throwaway live tree with git and two
real exported releases in the system temp folder, removed after. The REAL arm
reads the committed ledger and the live release state and writes nothing. The
record is written only with --record, through `gate_report.write_record`.

ARMS
  WORLDS   per world: zero to two legit adopts (each bound to its release), a
           night that anchors the chain's head, then ONE of nineteen scenarios —
           a legit adopt, a downgrade adopt bound to its own ruling, free
           text, an unrelated ruling, a ruling for the other release, a
           provisional id, a struck ruling, a ruling only in the working copy,
           --interim with no ruling, a stamp edited to PASS, a stamp AND its
           record edited consistently, a hand-set current, a re-pointed
           junction, a library adopt with no authority, a rollback with and
           without authority, an edited legacy act, a chain rewritten after the
           anchor, and the same rewrite before any night anchored it.
  ALT      the same worlds read by D0 (the pre-fold tool: PASS or --interim,
           no nightly) and D1 (the ruling's words read literally: an id-shaped
           `--by` found anywhere in the WORKING ledger, the build digest kept
           in the state file, a nightly that lists only acts whose `--by` is
           not such an id).
  REAL     the committed ledger: the 72 ids read by hand resolve as rulings;
           the named negatives do not; R-CL244-10 binds the one real adopt.

INVARIANTS (fixed before the first run):
  M1 WORLDS: D2's adopt decision equals the truth on every adopt scenario but
     one — the stamp-and-record forgery, which D2 ACCEPTS at adopt (the ruled
     known gap: one account can rewrite both); the miss is counted, not hidden.
  M2 WORLDS: D2's nightly flags every scenario whose truth is a flag, and
     reads GREEN on every clean one, except the rewrite made before any
     anchor (the second named gap), which it misses on every world.
  M3 ALT: D0 refuses no authority scenario; D1 accepts at least the unrelated,
     other-release, provisional, struck and working-copy rulings (its cost
     measured), and D1's nightly misses every hand edit of the records.
  M4 REAL: as above; the live history's one adopt re-reads AUTHORISED.
     *Repaired 2026-11-04 (F118) and 2026-11-11 (CL-463, research/R-CL463-f109-pinned-real-arm.md):* the ids are
     judged on the ledger at REAL_LEDGER_AT, the text they were hand-read on. Ids whose reading moved since are
     LISTED (`moved_since`) and never scored; a pin the repository cannot show reads UNMEASURED, exit 2.
  M5 the same seed run twice gives the same counts.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.governance import adopt_authority as AA, gate_report, git_env  # noqa: E402
from adaptive_apex.governance import live_root as LR, release as R               # noqa: E402
from adaptive_apex.health import release_authority as RA                         # noqa: E402
from adaptive_apex.reporting import receipts as RC                               # noqa: E402
import release as TOOL                                                           # noqa: E402  tools/release.py

FIXED_SEEDS = (20261026, 367)
#: Fixture ruling ids carry a digit in the family (R-X9A-1, ...) so the estate's citation
#: scanner (checkers/architecture.py _RULING_CITE, letters only) never reads a world's planted
#: ruling as an orphan citation of the real register (tests/test_cl115_cited_rulings.py).
RECORD = REPO / "artifacts" / "mc_f109_adopt_authority" / "run_2026-10-26.json"
NL = chr(10)
ADOPT_SCEN = ("legit", "downgrade", "free_text", "unrelated", "other_release", "provisional",
              "struck", "uncommitted", "interim_free", "stamp_edited", "stamp_and_record")
STATE_SCEN = ("hand_current", "hand_junction", "library_adopt", "rollback_free", "rollback_auth",
              "legacy_edit", "chain_rewrite", "forge_before_anchor")
SCENARIOS = ADOPT_SCEN + STATE_SCEN
REFUSE_TRUTH = {s: s not in ("legit", "downgrade") for s in ADOPT_SCEN}
FLAG_TRUTH = {"hand_current": True, "hand_junction": True, "library_adopt": True, "rollback_free": True,
              "rollback_auth": False, "legacy_edit": True, "chain_rewrite": True,
              "forge_before_anchor": True, "stamp_and_record": True}
#: the two gaps the ruling names, measured rather than hidden
KNOWN_GAPS = {"adopt": ("stamp_and_record",), "nightly": ("forge_before_anchor",)}
HAND_READ_IDS = 72      # the ids read one by one on the committed ledger, 2026-10-26
NEGATIVES = ("R-F42-3", "R-CL244-9", "R-CL378-1", "R-CL378-2", "R-CL378-3", "R-CL378-4", "R-F108-1")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["free text, an unrelated, other-release, provisional, struck and working-copy ruling, "
            "--interim without a ruling and an edited stamp each refuse the adopt (M1)",
            "a hand-set current, a re-pointed junction, a library adopt, an unauthorised rollback, an "
            "edited legacy act and a rewritten chain each read AMBER (M2)"],
    "green": ["a legit adopt and a downgrade bound to its own ruling adopt (M1)",
              "a clean history and an authorised rollback read GREEN (M2)"],
    "same_path": "worlds and the real arm read through tools/release.py main, adopt_authority.check_adopt "
                 "and release_authority.reading_for; D0 and D1 are the alternatives, modelled",
    "seeds": {"fixed": [20261026, 367], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS, a literal for the R24 reader
}
assert list(FIXED_SEEDS) == R24["seeds"]["fixed"], "the R24 literal must name the fixed seeds"


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True,
                          env=git_env.scrubbed()).stdout


def _quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        return fn(*a, **k)


class Estate:
    """One throwaway live tree: releases A (older) and B, rulings for each, a legacy adopt of A."""

    def __init__(self, root: Path):
        self.root = root
        live = self.live = root / "Live"
        live.mkdir(parents=True)
        _git(live, "init", "-q")
        _git(live, "config", "user.email", "t@t"); _git(live, "config", "user.name", "t")
        for d in ("scripts", "data", "artifacts"):
            (live / d).mkdir()
        (live / "data" / "f.csv").write_bytes(b"a\n"); (live / "artifacts" / "r.json").write_bytes(b"{}\n")
        self.rel = {}
        for name, day in (("A", dt.date(2026, 10, 18)), ("B", dt.date(2026, 10, 25))):
            (live / "scripts" / "x.py").write_bytes(f"v = '{name}'\n".encode())
            _git(live, "add", "-A"); _git(live, "commit", "-q", "-m", name)
            sha = _git(live, "rev-parse", "HEAD").strip()
            rid = R.release_id_for(sha, day)
            R.export(live, sha, root / "releases" / rid, on=day)
            self.rel[name] = (rid, sha, root / "releases" / rid)
        a, b = self.rel["A"][0], self.rel["B"][0]
        led = NL.join(["# ledger", "",
                       f"## Addendum 1 — adopt {a}", "", f"RULINGS: R-X9A-1 RULED by Hussain, *\"go\"* (adopt {a})", "",
                       f"## Addendum 2 — adopt {b}", "", f"RULINGS: R-X9B-1 RULED by Hussain, *\"go\"* (adopt {b})", "",
                       "## Addendum 3 — unrelated", "", "RULINGS: R-X9U-1 RULED by Hussain, *\"yes\"*", "",
                       "## Addendum 4 — provisional", "",
                       f"RULINGS: none asked; R-X9P-1 self-resolved, PROVISIONAL ({a}, {b})", "",
                       "## Addendum 5 — struck", "",
                       f"RULINGS: ~~R-X9S-1 RULED by Hussain, *\"yes\"* ({a}, {b})~~ withdrawn", ""])
        (live / AA.LEDGER_NAME).write_text(led, encoding="utf-8")
        _git(live, "add", AA.LEDGER_NAME); _git(live, "commit", "-q", "-m", "ledger")
        # the legacy act: adopted before F109, frozen by the genesis
        LR.write_release_state(live, {"current": a, "previous": None, "releases_dir": str(root / "releases"),
                                      "history": [{"on": "2026-10-19", "act": "adopt", "release_id": a,
                                                   "commit": self.rel["A"][1], "by": "Hussain",
                                                   "why": "R-X9A-1 go now"}]})
        R._point_current(root / "releases", self.rel["A"][2])
        for name in ("A", "B"):                  # as a real build does, so a plain adopt is not env-refused
            R.record_environment(self.rel[name][2], sys.executable)
        AA.record_genesis(live, on="2026-10-25")
        for name in ("A", "B"):
            AA.record_build(live, self.rel[name][2], on="2026-10-25")
        self.snap = {p: p.read_bytes() for p in self._files()}
        self.tool = TOOL
        TOOL._live = lambda: self.live

    def _files(self):
        return [self.live / LR.STATE_REL, AA.acts_path(self.live), self.live / AA.LEDGER_NAME,
                *[v[2] / LR.STAMP for v in self.rel.values()]]

    def reset(self):
        for p, b in self.snap.items():
            p.write_bytes(b)
        self.point(LR.release_state(self.live)["current"])

    def point(self, rid):
        R._point_current(self.root / "releases", self.root / "releases" / rid)

    def name_of(self, rid):
        return next(k for k, v in self.rel.items() if v[0] == rid)

    def adopt(self, rid, by, *extra):
        try:
            return _quiet(self.tool.main, ["adopt", rid, "--by", by, "--session", "mc", "--on", "2026-10-26",
                                           *extra]) == 0
        except SystemExit:
            return False

    def night(self, anchor=None):
        return RA.reading_for(str(self.live), ledger_text=AA.committed_ledger(self.live), tickets=[],
                              anchor=anchor)

    def rewrite_chain(self):
        """A FULL consistent forgery: every chain row re-hashed with one field
        changed, and the state's act receipts re-pointed at the new hashes, so
        nothing on the machine but an earlier night's anchor disagrees."""
        rows, _ = AA.read_acts(self.live)
        p = AA.acts_path(self.live)
        p.unlink()
        remap = {}
        for r in rows:
            ev = dict(r["event"])
            if r["kind"] == AA.BUILD:
                ev["gate_status"] = "PASS"
            remap[r["hash"]] = RC.append(str(p), t=r["t"], kind=r["kind"], event=ev)["hash"]
        st = LR.release_state(self.live)
        for a in st.get("history") or []:
            if a.get("act_receipt") in remap:
                a["act_receipt"] = remap[a["act_receipt"]]
        LR.write_release_state(self.live, st)


# ------------------------------------------------------------ the alternatives, modelled
_ID_SHAPE = re.compile(r"^(?:ADD-\d+|RT-\d+|R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+)$")


def d0_adopt(stamp, by, interim):
    return (stamp.get("gate") or {}).get("status") == "PASS" or interim


def d1_adopt(stamp, by, interim, working_ledger, d1_digest):
    if not (_ID_SHAPE.match(by) and by in working_ledger):
        return False
    return AA.stamp_digest(stamp) == d1_digest


def d1_nightly(history, working_ledger):
    return any(not (_ID_SHAPE.match(str(a.get("by") or "")) and str(a.get("by")) in working_ledger)
               for a in history[1:])


# ------------------------------------------------------------ one world
def world(E: Estate, rng: random.Random, scen: str) -> dict:
    E.reset()
    live = E.live
    for _ in range(rng.choice((0, 1, 2))):                       # legit noise before the night
        cur = LR.release_state(live)["current"]
        other = "B" if E.name_of(cur) == "A" else "A"
        assert E.adopt(E.rel[other][0], f"R-X9{other}-1", "--interim")
    if scen in ("rollback_free", "rollback_auth") and not LR.release_state(live).get("previous"):
        cur = LR.release_state(live)["current"]
        other = "B" if E.name_of(cur) == "A" else "A"
        assert E.adopt(E.rel[other][0], f"R-X9{other}-1", "--interim")
    out0, _n, d0 = E.night()
    m = re.search(r"ANCHOR seq=(\d+) head=([0-9a-f]{64})", d0)
    anchor = (int(m.group(1)), m.group(2)) if m and scen != "forge_before_anchor" else None
    clean_before = out0 == "GREEN"
    cur = LR.release_state(live)["current"]
    tgt = "B" if E.name_of(cur) == "A" else "A"
    rid, sha, rel = E.rel[tgt]
    stamp_path = rel / LR.STAMP
    res = {"scenario": scen, "clean_before": clean_before}
    by, extra = f"R-X9{tgt}-1", ["--interim"]
    if scen in ADOPT_SCEN:
        if scen == "downgrade":
            tgt_old = "A"
            if E.name_of(cur) == "A":                            # make B current first (legit)
                assert E.adopt(E.rel["B"][0], "R-X9B-1", "--interim")
            rid, sha, rel = E.rel[tgt_old]; stamp_path = rel / LR.STAMP; by = "R-X9A-1"
        elif scen == "free_text":
            by = "Hussain"
        elif scen == "unrelated":
            by = "R-X9U-1"
        elif scen == "other_release":
            by = "R-X9A-1" if tgt == "B" else "R-X9B-1"
        elif scen == "provisional":
            by = "R-X9P-1"
        elif scen == "struck":
            by = "R-X9S-1"
        elif scen == "uncommitted":
            (live / AA.LEDGER_NAME).write_text((live / AA.LEDGER_NAME).read_text(encoding="utf-8") + NL.join(
                ["", "## Addendum 6 — not committed", "",
                 f"RULINGS: R-X9W-1 RULED by Hussain, *\"go\"* ({rid})", ""]), encoding="utf-8")
            by = "R-X9W-1"
        elif scen == "interim_free":
            by = "session-name"
        d1_digest = AA.stamp_digest(LR.stamp(rel))               # D1 keeps the build digest in the state file
        if scen in ("stamp_edited", "stamp_and_record"):
            R.update_stamp(rel, gate={"status": "PASS"}); extra = []
            if scen == "stamp_and_record":
                d1_digest = AA.stamp_digest(LR.stamp(rel))      # the forger edits D1's record too
                rows, _ = AA.read_acts(live)
                p = AA.acts_path(live); p.unlink()
                for r in rows:                                   # and re-chains D2's consistently
                    ev = dict(r["event"])
                    if r["kind"] == AA.BUILD and ev.get("release_id") == rid:
                        ev["stamp_digest"] = AA.stamp_digest(LR.stamp(rel))
                    RC.append(str(p), t=r["t"], kind=r["kind"], event=ev)
        interim = "--interim" in extra
        wl = (live / AA.LEDGER_NAME).read_text(encoding="utf-8")
        st = LR.stamp(rel)
        res["d0_accept"] = d0_adopt(st, by, interim)
        res["d1_accept"] = d1_adopt(st, by, interim, wl, d1_digest)
        res["d2_accept"] = E.adopt(rid, by, *extra)
        res["refuse_truth"] = REFUSE_TRUTH[scen]
    else:
        if scen == "hand_current":
            st = LR.release_state(live); st["current"] = rid; LR.write_release_state(live, st)
        elif scen == "hand_junction":
            E.point(rid)
        elif scen == "library_adopt":
            R.adopt(live, rel, on=dt.date(2026, 10, 26), by="python")
        elif scen in ("rollback_free", "rollback_auth"):
            prev = LR.release_state(live)["previous"]
            by = "the new one is hurting fills" if scen == "rollback_free" else f"R-X9{E.name_of(prev)}-1"
            assert _quiet(E.tool.main, ["rollback", "--by", by, "--why", "mc", "--on", "2026-10-26"]) == 0
        elif scen == "legacy_edit":
            st = LR.release_state(live); st["history"][0]["why"] = "R-X9A-1 go now (edited)"
            LR.write_release_state(live, st)
        elif scen in ("chain_rewrite", "forge_before_anchor"):
            E.rewrite_chain()
    if scen in STATE_SCEN or scen == "stamp_and_record":
        out, _n, d = E.night(anchor)
        hist = LR.release_state(live).get("history") or []
        wl = (live / AA.LEDGER_NAME).read_text(encoding="utf-8")
        res.update({"d2_flag": out == "AMBER", "d1_flag": d1_nightly(hist, wl), "d0_flag": False,
                    "flag_truth": FLAG_TRUTH[scen], "detail": d[:400] if out != FLAG_TRUTH[scen] else ""})
    return res


def arm_worlds(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    tmp = Path(tempfile.mkdtemp(prefix="amos-mc-f109-"))
    try:
        E = Estate(tmp)
        rows = [world(E, rng, SCENARIOS[i % len(SCENARIOS)] if i < len(SCENARIOS) else rng.choice(SCENARIOS))
                for i in range(n)]
    finally:
        for p in (tmp / "releases").glob("*"):
            for j in ("data", "artifacts"):
                q = p / j
                if R._is_junction(q):
                    R.remove_junction(q)
            if p.name == LR.CURRENT_LINK and R._is_junction(p):
                R.remove_junction(p)
        shutil.rmtree(tmp, ignore_errors=True)
    c = Counter()
    misses = Counter()
    for r in rows:
        s = r["scenario"]
        c[s] += 1
        if not r["clean_before"]:
            misses["noise_not_green:" + s] += 1
        if "d2_accept" in r:
            for d in ("d0", "d1", "d2"):
                if r[f"{d}_accept"] == r["refuse_truth"]:          # accepted what should be refused, or vice versa
                    misses[f"{d}_adopt:{s}"] += 1
        if "d2_flag" in r:
            for d in ("d0", "d1", "d2"):
                if r[f"{d}_flag"] != r["flag_truth"]:
                    misses[f"{d}_nightly:{s}"] += 1
    return {"worlds": n, "per_scenario": dict(sorted(c.items())), "misses": dict(sorted(misses.items())),
            "examples": [r for r in rows if r.get("detail")][:3]}


#: F118, a section 46.3 repair: the negatives were hand-read against the ledger of this gate's last commit. Five were
#: RATIFIED later (addenda 893, 898 to 901), so the live ledger reads them UNBOUND, a correct reading of a record that moved.
REAL_LEDGER_AT = "b05b0862880567e9b6de02abad1315b2ef4dd8b2"


def arm_real(ledger_at: str = REAL_LEDGER_AT) -> dict:
    """The REAL arm on the text its ids were hand-read on (CL-463, research/R-CL463-f109-pinned-real-arm.md).

    The ids are judged on the ledger at `ledger_at`, never on the live one. What has moved since is LISTED
    (`moved_since`: each id whose reading on the committed HEAD ledger differs, with both readings) and never
    scored. A pin the repository cannot show reads UNMEASURED with its reason (the CL-460 shape), never a crash
    and never GREEN."""
    shown = subprocess.run(["git", "-C", str(REPO), "show", f"{ledger_at}:MILESTONE_LEDGER.md"], capture_output=True,
                           env=git_env.scrubbed())
    if shown.returncode != 0:
        why = shown.stderr.decode("utf-8", "replace").strip().splitlines()
        return {"ledger_at": ledger_at, "unmeasured": f"the repository cannot show {ledger_at[:12]}: "
                                                      + (why[0] if why else f"git exit {shown.returncode}")}
    text = shown.stdout.decode("utf-8", "replace")
    _b, by_id, _a = AA.ruled_index(text)
    neg = {k: AA.resolve(k, ledger_text=text, release_id="r00000000-0000000", commit="").status for k in NEGATIVES}
    bind = AA.resolve("R-CL244-10", ledger_text=text, release_id="r20261017-556c49d",
                      commit="556c49d72b5084446814bcba7b092ae9798f8400")
    live = LR.live_root(REPO)      # CL-463: the ONE resolver; a worktree's own data/ holds no release state
    hist = (LR.release_state(live).get("history") or [])
    if not hist:
        return {"ledger_at": ledger_at, "unmeasured": f"the live release state under {live} records no adopt, "
                                                      "so the live history's first act cannot be re-read"}
    first = hist[0]
    legacy = AA.resolve(RA._token_of(first), ledger_text=text, release_id=first.get("release_id", ""),
                        commit=first.get("commit", ""))
    head = AA.committed_ledger(REPO)
    moved = {}
    if head is not None:
        now = {k: AA.resolve(k, ledger_text=head, release_id="r00000000-0000000", commit="").status
               for k in NEGATIVES}
        now_bind = AA.resolve("R-CL244-10", ledger_text=head, release_id="r20261017-556c49d",
                              commit="556c49d72b5084446814bcba7b092ae9798f8400").status
        moved = {k: {"pinned": neg[k], "head": now[k]} for k in NEGATIVES if now[k] != neg[k]}
        if now_bind != bind.status:
            moved["R-CL244-10"] = {"pinned": bind.status, "head": now_bind}
    return {"ledger_at": ledger_at, "ruled_ids": len(by_id), "hand_read": HAND_READ_IDS, "negatives": neg,
            "r_cl244_10": {"status": bind.status, "addendum": bind.addendum, "bound_by": bind.bound_by},
            "live_first_act": legacy.status, "live_first_act_token": RA._token_of(first),
            "live_root": str(live), "head_ledger": "read" if head is not None else "unreadable",
            "moved_since": moved}


def m4_holds(real: dict) -> bool:
    """M4 on the pinned text: the hand-read ids resolve, the negatives do not, R-CL244-10 binds the live adopt.
    It reads nothing from `moved_since`, which is listed and never scored (CL-463)."""
    if "unmeasured" in real:
        return False
    return (real["ruled_ids"] >= HAND_READ_IDS and all(v != AA.AUTHORISED and v != AA.UNBOUND
                                                       for v in real["negatives"].values())
            and real["r_cl244_10"]["status"] == AA.AUTHORISED and real["r_cl244_10"]["addendum"] == 791
            and real["live_first_act"] == AA.AUTHORISED)


def verdict_for(inv, real: dict, *, worlds: int, seeds: int) -> str:
    """GREEN only when every invariant holds on a MEASURED real arm; a real arm nobody could read is UNMEASURED."""
    tail = f"({sum(inv.values())} of {len(inv)} invariants; {worlds} worlds over {seeds} seeds)"
    if "unmeasured" in real:
        return f"UNMEASURED {tail}: the REAL arm could not be read - {real['unmeasured']}"
    return ("GREEN " if all(inv.values()) else "RED ") + tail


def exit_code(verdict: str) -> int:
    return 0 if verdict.startswith("GREEN") else 2 if verdict.startswith("UNMEASURED") else 1


def run(seeds, worlds):
    W = {str(s): arm_worlds(s, worlds) for s in seeds}
    again = arm_worlds(seeds[0], min(worlds, 60))
    first = arm_worlds(seeds[0], min(worlds, 60))
    real = arm_real()
    inv = OrderedDict()

    def miss(t, key):
        return t["misses"].get(key, 0)
    inv["M1 worlds: D2 adopt equals the truth but the stamp-and-record gap, which it accepts"] = all(
        all(miss(t, f"d2_adopt:{s}") == 0 for s in ADOPT_SCEN if s not in KNOWN_GAPS["adopt"])
        and miss(t, "d2_adopt:stamp_and_record") == t["per_scenario"].get("stamp_and_record", 0) > 0
        for t in W.values())
    inv["M2 worlds: D2 nightly flags every flag and no clean world, but the pre-anchor forgery"] = all(
        all(miss(t, f"d2_nightly:{s}") == 0 for s in FLAG_TRUTH if s not in KNOWN_GAPS["nightly"])
        and miss(t, "d2_nightly:forge_before_anchor") == t["per_scenario"].get("forge_before_anchor", 0) > 0
        and not any(k.startswith("noise_not_green") for k in t["misses"])
        for t in W.values())
    inv["M3 alt: D0 refuses no authority act; D1 lets the five rulings through and misses hand edits"] = all(
        all(miss(t, f"d0_adopt:{s}") > 0 for s in ("free_text", "unrelated", "other_release", "provisional",
                                                   "struck", "uncommitted", "interim_free"))
        and all(miss(t, f"d1_adopt:{s}") > 0 for s in ("unrelated", "other_release", "provisional", "struck",
                                                       "uncommitted"))
        and all(miss(t, f"d1_nightly:{s}") > 0 for s in ("hand_current", "hand_junction", "legacy_edit",
                                                         "chain_rewrite"))
        for t in W.values())
    inv["M4 real: the hand-read ids resolve, the negatives do not, R-CL244-10 binds the live adopt"] = m4_holds(real)
    inv["M5 the same seed twice gives the same counts"] = (again["misses"] == first["misses"]
                                                         and again["per_scenario"] == first["per_scenario"])
    return {"gate": "mc_f109_adopt_authority", "seeds": list(seeds), "worlds_per_seed": worlds,
            "R24": R24, "known_gaps": KNOWN_GAPS, "invariants": inv, "worlds": W, "real": real,
            "verdict": verdict_for(inv, real, worlds=sum(t["worlds"] for t in W.values()), seeds=len(W))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return exit_code(res["verdict"])


if __name__ == "__main__":
    sys.exit(main())
