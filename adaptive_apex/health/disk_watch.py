r"""THE LIVE DISK'S FREE SPACE, WATCHED — F182 / CL-717 (2026-11-13).

THE GAP, NAMED BEFORE THE BUILD (R3). Nothing in the estate read the free space
of the disk the live stores sit on. The one `shutil.disk_usage` call was
`governance/backup.py`'s, of its OWN destination, at copy time. C: fell from
2,994 GB free on 2026-11-03 to 655 GB on 2026-11-13 (A3, CL-537's leftover
release estate copies in the temp folder, 26 to 105 copies of 2.1-2.5 GB a
day) and no alert, health question or receipt named it; a session found it by
hand. With no watch, a full disk is first seen as the loops' own write
failures, one store at a time.

WHAT THIS DOES.
  * `observe(root, now)` reads `shutil.disk_usage` for each VOLUME the estate
    writes to — the live root's and the system temp folder's, deduplicated by
    drive — and appends one row per volume to `STORE_REL`, at most once per
    `SAMPLE_EVERY_S`. `disk_usage` is one system call per volume: it never
    walks a tree (the row's own measurement: a size scan of the temp folder ran
    past 300 s).
  * `assess(rows, now)` reads each volume's trend in three steps:
      1. the UPPER ENVELOPE: the most free seen in the trailing `ENVELOPE_S`
         at each sample. A burst of estate copies that its run removes (A3's
         F137) is shorter than that, so the envelope stays level through it;
         a leak lowers it.
      2. the FALL: a least-squares line through the envelope over the trailing
         `WINDOW_S` (Prometheus's `predict_linear`, on the envelope, not the
         raw samples). Only its slope is used: the envelope lags a leak by up
         to `ENVELOPE_S`, which shifts the line and not its slope.
      3. the LEVEL and the CHURN DEPTH: every sample carried to now along that
         slope. A leak puts every sample at one level; a burst sits below it.
         The level is the highest carried sample, the depth is the level less
         the lowest. Full-in is the time for the level to fall to the depth,
         so a disk whose own measured bursts would fill it pages before a
         burst does it.
    The tier, per volume:
        P0  free < `P0_FLOOR_PCT`, or full within `P0_HORIZON_S` while the
            level is under `P0_GATE_PCT`;
        P1  free < `P1_FLOOR_PCT`, or full within `P1_HORIZON_S` while the
            level is under `P1_GATE_PCT`.
    The percent GATE is the node_exporter mixin's form and Red Hat bug
    1632762's fix (a fitted line kept paging for hours after space was freed).
    In the simulation the gate was not load-bearing for that: a fit that sees
    the cleanup turns upward at once. It is kept so a disk above 40 % never
    pages on a prediction.
  * `alerts/rules.py` `disk_space` turns a tier into a candidate, and names
    the temp folder's release-estate census (`estate_copies.census`, names
    only) so the page says the likeliest cause it can see without a walk.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asks that a falling disk
be told to someone. This also: keeps the samples as a dated record, so the
daily digest can say the fall rate when nothing pages; resolves on its own when
space is freed (the gate); names the volume's roles (live stores, temp) so a
temp-only fill on another drive is not read as the live disk; and refuses to
predict from too few samples or too short a span, which is a diagnostic, never
"nothing is wrong".

THRESHOLDS, WITH THEIR PROVENANCE (R1).
  * `P1_FLOOR_PCT` 5, `P0_FLOOR_PCT` 3 — PRIMARY SOURCE: the Prometheus
    node_exporter mixin's `fsSpaceAvailableWarningThreshold` (5) and
    `fsSpaceAvailableCriticalThreshold` (3), `NodeFilesystemAlmostOutOfSpace`.
  * `P1_GATE_PCT` 40, `P0_GATE_PCT` 20 — PRIMARY SOURCE: the same mixin's
    `fsSpaceFillingUpWarningThreshold` (40) and `...CriticalThreshold` (20).
  * `P0_HORIZON_S` 24 h — CHOSEN A PRIORI against the mixin's critical 4 h: the
    responder here is one person reached by Telegram, not an on-call rota, so a
    page must leave a day; the mixin's own comment says shortening the window
    "gets more time to resolve this before problems occur".
  * `P1_HORIZON_S` 7 days — CHOSEN A PRIORI against the mixin's warning 24 h,
    for the same reason one step down: a cleanup of the estate's own leftovers
    waits on Hussain's word (A3's 817-folder removal did), and a week covers a
    sitting and a weekend. DERIVED FROM DATA as a check: at the fall measured
    2026-11-03..13 (about 234 GB a day on a 4,000 GB C:), this horizon pages
    once free falls under 40 % (about 1,600 GB, near 2026-11-09), four days
    before a session found it by hand; the mixin's 24 h would have paged at
    about 6 % free (`scripts/mc_cl717_disk_watch.py`).
  * `WINDOW_S` 24 h — CHOSEN A PRIORI, a day of the estate's own rhythm (the
    nightly runs and the day's closes).
  * `ENVELOPE_S` 12 h — CHOSEN A PRIORI, longer than the longest burst the
    simulation draws (8 h). The simulation's first run, which fitted the raw
    samples from 3 h of span, paged 15 healthy disks of 30 on the busy-day
    churn and gave four filling disks a P0 under 3 h before full; with the
    envelope and the depth, none (research/R-F182-live-disk-watch.md
    section 10).
  * `SAMPLE_EVERY_S` 15 min, `MIN_SAMPLES` 4 — CHOSEN A PRIORI: 96 rows a day
    per volume keeps the store small, and a line through fewer is not a trend.
  * `MIN_SPAN_S` 12 h — one `ENVELOPE_S`: an envelope shorter than its own
    length has not yet seen past a burst.
  * `STALE_S` 2 h — CHOSEN A PRIORI: eight missed samples; a dead alerts loop
    is the daemon alarm's to page, so a stale record is a diagnostic here.

CL-742, 2026-11-17 (research/R-CL742-disk-watch-four-step.md). CL-717's own
pre-registration, re-run unchanged, was RED, and the four steps broke the
build three ways. Each break now has a mechanism, ENABLED BY `REFINED` and
OFF by default until Hussain rules R-CL742-1 (the pre-registration's rule (c)):
  * B3, a write that stopped read as a fall and paged a healthy disk until it
    left the window (15 of 30 such worlds). PERSISTENCE: the fall counts only
    if the envelope falls in each of `PERSIST_PARTS` (3) equal parts of the
    window, each faster than `MIN_FALL_PER_DAY` (10 GB/day). A fall that is
    not sustained gives no full-in, and the digest says "a step, not a leak".
    FORM: the SRE Workbook's multiwindow alerting (both windows must agree);
    PRINCIPLE: Killick, Fearnhead & Eckley 2012 (fit after the change, not
    across it). 3 parts and 10 GB/day are CHOSEN A PRIORI (the note, s5).
  * B1, the 40 % gate held the page on a 300-600 GB/day leak until 71 h from
    3 % free. Refined, `P1_GATE_PCT` is 100 (no gate); the P0 gate stays 20 %.
  * B2, the churn reserve read one day, so a burst two days ago was
    forgotten and the next one filled the disk 1-10 h after its P0. The
    RESERVE is the larger of the window's depth and the deepest RECOVERED dip
    of the last `RESERVE_S` (7 days; a priori, a week's rhythm): what free came
    back to within `ENVELOPE_S`, so a burst counts and a leak or kept write
    does not. When the level less the reserve is under `P1_FLOOR_PCT`, P1.
  KNOWN LIMIT (the note's section 7, run 1): a write landing at the tail of a
  burst stretches the envelope's descent past one part; 2 of 40 such worlds
  still paged. Its fix owes pre-registration 3.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from typing import Callable, Dict, List, Mapping, Optional, Sequence

STORE_REL = "data/health/disk_free.jsonl"

SAMPLE_EVERY_S = 15 * 60
WINDOW_S = 24 * 3600
ENVELOPE_S = 12 * 3600
MIN_SAMPLES = 4
MIN_SPAN_S = 12 * 3600
STALE_S = 2 * 3600

P1_FLOOR_PCT = 5.0
P0_FLOOR_PCT = 3.0
P1_GATE_PCT = 40.0
P0_GATE_PCT = 20.0
P1_HORIZON_S = 7 * 86400
P0_HORIZON_S = 24 * 3600

GB = 1e9

# CL-742 (2026-11-17, research/R-CL742-disk-watch-four-step.md section 5). The
# defaults below are CL-717's as built, line for line (46,080 assessments
# identical to 624b1aa2's module): the pre-registration's rule (c) keeps the
# build as it stood until Hussain rules R-CL742-1. REFINED is O4, the option
# the four steps produced; adopting it is setting these five constants.
PERSIST_PARTS = 1
MIN_FALL_PER_DAY = 0.0
RESERVE_S = 0
RESERVE_FLOOR = False
REFINED = {
    "PERSIST_PARTS": 3,             # the fall must show in each third of the window (B3)
    "MIN_FALL_PER_DAY": 10 * GB,    # a part "falls" below -10 GB/day (a priori: 1/6 of 60)
    "RESERVE_S": 7 * 86400,         # the churn reserve reads a week of recovered dips (B2)
    "RESERVE_FLOOR": True,          # P1 when the level less the reserve is under the P1 floor
    "P1_GATE_PCT": 100.0,           # no P1 gate: the 40 % gate cost lead on a fast leak (B1)
}


def volume_of(path: str) -> str:
    """The volume a path is on: its drive (`C:`) on Windows, else its mount point."""
    p = os.path.abspath(path)
    drive = os.path.splitdrive(p)[0]
    if drive:
        return drive.upper()
    while not os.path.ismount(p):
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent
    return p


def volumes(root: str, *, tempdir: Optional[str] = None) -> Dict[str, Dict[str, object]]:
    """{volume: {"path", "roles"}} for the live root and the temp folder."""
    out: Dict[str, Dict[str, object]] = {}
    for role, path in (("live", root), ("temp", tempdir or tempfile.gettempdir())):
        v = volume_of(path)
        if v in out:
            out[v]["roles"].append(role)          # type: ignore[union-attr]
        else:
            out[v] = {"path": os.path.abspath(path), "roles": [role]}
    return out


def read(root: str) -> List[dict]:
    from adaptive_apex.governance import jsonl_rows
    p = os.path.join(root, STORE_REL)
    if not os.path.exists(p):
        return []
    return jsonl_rows.rows(p, strict=False)


def observe(root: str, *, now: float, rows: Optional[Sequence[Mapping]] = None,
            usage: Callable = shutil.disk_usage, tempdir: Optional[str] = None,
            write: bool = True) -> List[dict]:
    """Sample every due volume and append its row; return the rows written.
    A volume whose usage cannot be read writes a row carrying the error, so the
    absence of a reading is on the record, not silent."""
    from adaptive_apex.governance.locked_append import append_line
    rows = read(root) if rows is None else rows
    last: Dict[str, float] = {}
    for r in rows:
        v = r.get("volume")
        if v is not None and isinstance(r.get("at"), (int, float)):
            last[v] = max(last.get(v, float("-inf")), float(r["at"]))
    out = []
    for v, info in sorted(volumes(root, tempdir=tempdir).items()):
        if now - last.get(v, float("-inf")) < SAMPLE_EVERY_S:
            continue
        row: dict = {"at": now, "volume": v, "roles": info["roles"]}
        try:
            u = usage(info["path"])
            row.update(total=int(u.total), free=int(u.free))
        except OSError as e:
            row["error"] = repr(e)[:200]
        if write:
            append_line(os.path.join(root, STORE_REL), json.dumps(row, sort_keys=True))
        out.append(row)
    return out


def _fit(pts: Sequence[tuple]) -> tuple:
    """Least squares free = a + b*t; returns (a, b)."""
    n = len(pts)
    mt = sum(t for t, _ in pts) / n
    mf = sum(f for _, f in pts) / n
    sxx = sum((t - mt) ** 2 for t, _ in pts)
    b = 0.0 if sxx == 0 else sum((t - mt) * (f - mf) for t, f in pts) / sxx
    return mf - b * mt, b


def envelope(pts: Sequence[tuple]) -> List[tuple]:
    """[(t, upper envelope, free)]: the most free seen in the trailing
    `ENVELOPE_S` at each sample. A burst of copies that its run removes is
    shorter than the envelope and leaves it level; a leak lowers it."""
    pts = sorted(pts)
    out = []
    from collections import deque
    dq: deque = deque()
    for i, (t, f) in enumerate(pts):
        while dq and pts[dq[-1]][1] <= f:
            dq.pop()
        dq.append(i)
        while pts[dq[0]][0] < t - ENVELOPE_S:
            dq.popleft()
        out.append((t, pts[dq[0]][1], f))
    return out


def recovered_dips(pts: Sequence[tuple]) -> List[tuple]:
    """[(t, dip)]: at each sample, the most free seen in the `ENVELOPE_S` AFTER
    it, less its own free. What free came back to: a burst its run removed
    counts at its depth; a leak, or a write that is kept, counts nothing."""
    pts = sorted(pts)
    from collections import deque
    dq: deque = deque()
    out: List[tuple] = []
    for i in range(len(pts) - 1, -1, -1):
        t, f = pts[i]
        while dq and pts[dq[-1]][1] <= f:
            dq.pop()
        dq.append(i)
        while pts[dq[0]][0] > t + ENVELOPE_S:
            dq.popleft()
        out.append((t, pts[dq[0]][1] - f))
    out.reverse()
    return out


def parts_falling(win: Sequence[tuple], *, now: float) -> tuple:
    """(falling, parts): how many of `PERSIST_PARTS` equal parts of the window
    show the envelope falling faster than `MIN_FALL_PER_DAY`. A step that
    stopped falls in at most two of three; a leak falls in all."""
    k = max(1, int(PERSIST_PARTS))
    lo = now - WINDOW_S
    n = 0
    for j in range(k):
        a, b = lo + j * WINDOW_S / k, lo + (j + 1) * WINDOW_S / k
        seg = [(t, e) for t, e, _ in win if a <= t <= b]
        if k == 1:
            seg = [(t, e) for t, e, _ in win]
        if len(seg) >= 2 and _fit(seg)[1] * 86400.0 < -MIN_FALL_PER_DAY:
            n += 1
    return n, k


def assess(rows: Sequence[Mapping], *, now: float) -> Dict[str, dict]:
    """Per volume: the newest reading, the fitted fall, and the tier (or None)."""
    by: Dict[str, List[Mapping]] = {}
    for r in rows:
        if r.get("volume") is not None and isinstance(r.get("at"), (int, float)) and r["at"] <= now:
            by.setdefault(r["volume"], []).append(r)
    out: Dict[str, dict] = {}
    for v, rs in sorted(by.items()):
        rs = sorted(rs, key=lambda r: r["at"])
        good = [r for r in rs if isinstance(r.get("free"), int) and r.get("total")]
        res: dict = {"volume": v, "roles": list(rs[-1].get("roles") or []), "tier": None,
                     "reason": None, "diag": None}
        out[v] = res
        if not good:
            res["diag"] = f"disk {v}: no readable sample ({rs[-1].get('error', 'no free/total')})"
            continue
        newest = good[-1]
        res.update(at=newest["at"], free=newest["free"], total=newest["total"],
                   pct=100.0 * newest["free"] / newest["total"], rate_per_day=None, full_in_s=None)
        if now - newest["at"] > STALE_S:
            res["diag"] = f"disk {v}: newest sample {(now - newest['at']) / 3600:.1f} h old (stale; the alerts loop writes it)"
            continue
        pct = res["pct"]
        reach = max(WINDOW_S, RESERVE_S) + ENVELOPE_S
        allpts = [(float(r["at"]), float(r["free"])) for r in good if now - r["at"] <= reach]
        pts = [p for p in allpts if now - p[0] <= WINDOW_S + ENVELOPE_S]
        env = envelope(pts)
        win = [(t, e, f) for t, e, f in env if now - t <= WINDOW_S]
        if len(win) >= MIN_SAMPLES and win[-1][0] - win[0][0] >= MIN_SPAN_S:
            _, b = _fit([(t, e) for t, e, _ in win])
            falling, parts = parts_falling(win, now=now)
            sustained = b < 0 and falling == parts
            # each sample carried to NOW along the fitted fall: a leak puts every
            # one at the same level, a burst sits below it by its own depth
            # (CL-742: along a SUSTAINED fall only; a step that stopped is not one)
            bc = b if (sustained or PERSIST_PARTS <= 1) else 0.0
            carried = [f + bc * (now - t) for t, _, f in win]
            level = max(carried)
            depth = level - min(carried)
            # CL-742 (B2): the reserve is a week of RECOVERED dips, not one day's
            week = [d for t, d in recovered_dips(allpts) if now - t <= RESERVE_S] if RESERVE_S > 0 else []
            reserve = max([depth] + week)
            res["rate_per_day"] = -b * 86400.0
            res["churn_depth"] = depth
            res["reserve"] = reserve
            res["parts_falling"] = f"{falling}/{parts}"
            res["sustained"] = sustained
            res["env_pct"] = 100.0 * level / newest["total"]
            res["reserve_pct"] = 100.0 * (level - reserve) / newest["total"]
            if sustained:
                res["full_in_s"] = max(0.0, (level - reserve) / -b)
            elif level - reserve <= 0:
                res["full_in_s"] = 0.0
        else:
            res["diag"] = (f"disk {v}: {len(win)} sample(s) over "
                           f"{(win[-1][0] - win[0][0]) / 3600 if win else 0:.1f} h in the window; "
                           f"no fall rate yet (needs {MIN_SAMPLES} over {MIN_SPAN_S // 3600} h)")
        gate_pct = res.get("env_pct", pct)
        eta = res["full_in_s"]
        if pct < P0_FLOOR_PCT:
            res.update(tier="P0", reason=f"free {pct:.1f}% < {P0_FLOOR_PCT:g}% floor")
        elif eta is not None and eta <= P0_HORIZON_S and gate_pct < P0_GATE_PCT:
            res.update(tier="P0", reason=f"full in {eta / 3600:.1f} h at the fitted fall less the measured churn, free {gate_pct:.1f}% < {P0_GATE_PCT:g}%")
        elif pct < P1_FLOOR_PCT:
            res.update(tier="P1", reason=f"free {pct:.1f}% < {P1_FLOOR_PCT:g}% floor")
        elif eta is not None and eta <= P1_HORIZON_S and gate_pct < P1_GATE_PCT:
            gate = f" < {P1_GATE_PCT:g}%" if P1_GATE_PCT < 100 else ""
            res.update(tier="P1", reason=f"full in {eta / 86400:.1f} days at the fitted fall less the measured churn, free {gate_pct:.1f}%{gate}")
        elif RESERVE_FLOOR and res.get("reserve_pct") is not None and res["reserve_pct"] < P1_FLOOR_PCT:
            res.update(tier="P1", reason=f"free {gate_pct:.1f}% less its own measured bursts "
                                         f"({res['reserve'] / GB:,.0f} GB in the last "
                                         f"{RESERVE_S // 86400} days) is {res['reserve_pct']:.1f}% "
                                         f"< {P1_FLOOR_PCT:g}% floor")
    return out


def describe(res: Mapping) -> str:
    """One line for a page or the digest."""
    if res.get("free") is None:
        return res.get("diag") or f"disk {res['volume']}: unread"
    s = (f"disk {res['volume']} ({'+'.join(res.get('roles') or [])}): "
         f"{res['free'] / GB:,.0f} GB free of {res['total'] / GB:,.0f} GB ({res['pct']:.1f}%)")
    if res.get("rate_per_day") is not None:
        s += f", falling {res['rate_per_day'] / GB:,.1f} GB/day" if res["rate_per_day"] > 0 else \
             f", rising {-res['rate_per_day'] / GB:,.1f} GB/day"
    if res.get("full_in_s") is not None:
        s += f", full in {res['full_in_s'] / 86400:.1f} days at that rate"
    elif res.get("rate_per_day") and res["rate_per_day"] > 0 and res.get("sustained") is False:
        s += f", fall not sustained ({res.get('parts_falling')} parts of the window falling; a step, not a leak)"
    if res.get("reserve"):
        s += f", bursts reserve {res['reserve'] / GB:,.0f} GB"
    return s
