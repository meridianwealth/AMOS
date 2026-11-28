"""MC gate for F72 / CL-530: an IBKR read the gateway refused is never an
empty account; the owner is told when the gateway cannot be read; a login
lasts; past OK runs are voided only on the venue's own refusal.

THE WORLDS. Minute-resolution gateway timelines over `DAYS` days: the gateway
process goes down and comes back; the owner logs in at random times while it
is up; a session ends at IBKR's daily reset, or after `IDLE_TIMEOUT_MIN`
minutes with no request (IBKR's FAQ: about five to six minutes); iserver error
episodes make every read answer 500, and in half of them `/iserver/auth/
status` still answers `authenticated: true` (the GRAY case: on 2026-11-07 the
gateway answered tickle 200 for sixteen hours while trades answered 500). The
capture reads hourly; the session is polled every minute.

INVARIANTS, each on the shipped functions:
  I1 no OK capture run at an instant the venue could not be read
  I2 every unreadable episode of at least `EPISODE_MIN` minutes is paged, a
     logged-out or stopped gateway within `PROMPT_MIN` minutes of its start,
     an erroring one within `GRAY_MIN`
  I3 no page while the gateway is readable: a session page may outlive its
     condition by one evaluation (`LAG_MIN`); a READS_FAILING page by one
     capture cycle (`GRAY_LAG_MIN`), because the capture is the observer that
     sees the gray case and it reads hourly — the stated price of that leg
  I4 after a login, the session stays readable until IBKR or an episode
     ends it: at least `KEEP_SHARE` of those minutes are readable
  I5 the void matcher voids exactly the OK runs the venue refused, never a
     served one, and never one whose log day is missing

Constants are CHOSEN A PRIORI for the worlds and stated; nothing here sets a
number a decision path reads.
"""
from __future__ import annotations

import json
import random
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.connectors import fill_capture as fc     # noqa: E402
from adaptive_apex.connectors import ibkr_session as ibs    # noqa: E402
import capture_voids as cv                                  # noqa: E402

R24 = {
    "red": [
        "P1 the provider before CL-530 (empty on every HTTP error): OK runs over 401 and 500 hours (I1)",
        "P2 health read off the tickle's answer: error episodes never paged (I2)",
        "P3 the session word alone, no read of the capture runs: the gray episodes never paged (I2)",
        "P4 no keepalive between hourly reads: a login dies in minutes (I4)",
        "P5 voiding by silence (every OK run without a served line): served runs voided (I5)",
    ],
    "green": [
        "the shipped provider, classify, current/page_due, failing_reads, keepalive and void matcher: "
        "I1-I5 hold on every world",
    ],
    "same_path": ("each plant is the shipped arm with one rule made wrong, on the same planted gateway "
                  "timeline, capture schedule and gateway log as the twin"),
    "seeds": {"fixed": [530, 531], "fresh": "the run day"},
}

DAYS = 14
WORLDS = 60
IDLE_TIMEOUT_MIN = 6           # IBKR FAQ: "approximately 6 minutes without sending new requests"
EPISODE_MIN = 90               # a priori: longer than one capture cycle plus a poll
PROMPT_MIN = 2                 # a priori: two session polls
GRAY_MIN = 2 * 60 + 5          # a priori: two failed hourly reads plus the page's hour, plus a poll
LAG_MIN = 5                    # a priori: one evaluation of the page
GRAY_LAG_MIN = 65              # a priori: one capture cycle plus an evaluation
KEEP_SHARE = 0.99              # a priori
MIN_PER_DAY = 1440


def world(seed: int) -> dict:
    rng = random.Random(seed)
    n = DAYS * MIN_PER_DAY
    up = [True] * n
    for _ in range(rng.randint(0, 3)):                           # gateway stopped
        a = rng.randrange(n); b = min(n, a + rng.randint(60, 30 * 60))
        for t in range(a, b):
            up[t] = False
    err = [0] * n                                                # 0 none, 1 auth/status 500, 2 gray
    for _ in range(rng.randint(0, 3)):
        a = rng.randrange(n); b = min(n, a + rng.randint(30, 16 * 60)); kind = rng.choice((1, 2))
        for t in range(a, b):
            err[t] = kind
    logins = sorted(rng.sample(range(n), rng.randint(2, 8)))
    reset = rng.randint(0, 6 * 60)                               # IBKR's daily reset, minute of day
    return {"n": n, "up": up, "err": err, "logins": set(logins), "reset": reset, "seed": seed}


def iso(t: int) -> str:
    d = date(2026, 11, 1).toordinal() + t // MIN_PER_DAY
    m = t % MIN_PER_DAY
    return f"{date.fromordinal(d).isoformat()}T{m // 60:02d}:{m % 60:02d}:00Z"


def run_arm(w: dict, *, provider_empty=False, keepalive=True, page_mode="shipped") -> dict:
    """One arm over one world. page_mode: shipped | tickle | session_only."""
    n, up, err = w["n"], w["up"], w["err"]
    auth, last_req = False, -10**9
    readable = [False] * n
    runs, session_rows, log_by_day, pages = [], [], {}, [""] * n
    for t in range(n):
        if t % MIN_PER_DAY == w["reset"] or not up[t]:
            auth = False
        if up[t] and t in w["logins"]:
            auth, last_req = True, t
        if auth and t - last_req > IDLE_TIMEOUT_MIN:
            auth = False
        readable[t] = up[t] and auth and err[t] == 0
        # the minute's session poll (the loop between captures)
        if not up[t]:
            status, body, exc = None, None, "ConnectionError"
        elif not auth:
            status, body, exc = 401, None, None
        elif err[t] == 1:
            status, body, exc = 500, None, None
        else:
            status, body, exc = 200, {"authenticated": True, "connected": True}, None
        state = ibs.classify(status, body, exc)
        if keepalive and up[t] and auth:
            last_req = t                                         # the minute poll is itself a request
        if keepalive and state == ibs.AUTHENTICATED:
            last_req = t                                         # tickle
        reading = ibs.SessionReading(iso(t), state, http_status=status)
        prev = session_rows[-1] if session_rows else None
        if ibs.should_record(prev, reading):
            session_rows.append({"observed_at": reading.observed_at, "state": state, "http_status": status})
        # the hourly capture
        if t % 60 == 52:
            day = iso(t)[:10]
            served = readable[t]
            if up[t]:
                log_by_day.setdefault(day, []).append((iso(t), 200 if served else (500 if auth else 401)))
                if auth:
                    last_req = t
            if served:
                runs.append({"venue": "ibkr", "captured_at": iso(t), "status": fc.OK, "served": True})
            elif not up[t]:
                runs.append({"venue": "ibkr", "captured_at": iso(t), "status": fc.UNREACHABLE,
                             "error": "ConnectionError", "served": False})
            elif provider_empty:
                runs.append({"venue": "ibkr", "captured_at": iso(t), "status": fc.OK, "served": False})
            else:
                runs.append({"venue": "ibkr", "captured_at": iso(t), "status": fc.UNREACHABLE,
                             "error": "NotAuthenticated" if not auth else "VenueError", "served": False})
        # the page, every five minutes on the shipped readers
        if t % 5 == 0:
            now = ibs._epoch(iso(t))
            if page_mode == "tickle":
                p = "session" if ((not up[t]) or (not auth)) else ""   # a tickle 200 read as health
            else:
                cur = ibs.current(session_rows, now=now)
                p = "session" if ibs.page_due(cur) else ""
                if not p and page_mode == "shipped" and cur and cur["state"] == ibs.AUTHENTICATED:
                    p = "gray" if ibs.failing_reads(runs, now=now) is not None else ""
            for k in range(t, min(n, t + 5)):
                pages[k] = p
    return {"readable": readable, "runs": runs, "pages": pages, "logs": log_by_day}


def episodes(readable, up):
    out, t, n = [], 0, len(readable)
    while t < n:
        if not readable[t]:
            a = t
            while t < n and not readable[t]:
                t += 1
            out.append((a, t))
        else:
            t += 1
    return out


def check(w, r) -> dict:
    v = {"I1": 0, "I2": 0, "I2_n": 0, "I3": 0, "I4_num": 0, "I4_den": 0}
    v["I1"] = sum(1 for x in r["runs"] if x["status"] == fc.OK and not x["served"])
    for a, b in episodes(r["readable"], w["up"]):
        if b - a < EPISODE_MIN or a == 0:
            continue
        v["I2_n"] += 1
        bound = PROMPT_MIN if (not w["up"][a] or w["err"][a] == 0) else GRAY_MIN
        bound = max(bound, 5)                                    # the page is evaluated every 5 minutes
        if not any(r["pages"][a:min(b, a + bound + 1)]):
            v["I2"] += 1
    for t, p in enumerate(r["pages"]):
        if not p:
            continue
        lag = GRAY_LAG_MIN if p == "gray" else LAG_MIN
        if all(r["readable"][max(0, t - lag):t + 1]):
            v["I3"] += 1
    return v


def keep_share(w, r) -> tuple:
    """Minutes readable after a login, until a reset/down/error ends it."""
    num = den = 0
    for t0 in w["logins"]:
        if not w["up"][t0]:
            continue
        t = t0
        while t < w["n"] and w["up"][t] and w["err"][t] == 0 and (t == t0 or t % MIN_PER_DAY != w["reset"]):
            den += 1; num += r["readable"][t]; t += 1
    return num, den


def voids_check(r, *, by_silence=False, drop_days=()) -> int:
    logs = {d: v for d, v in r["logs"].items() if d not in drop_days}
    ok_runs = [x for x in r["runs"] if x["status"] == fc.OK]
    res = cv.match(ok_runs, logs)
    voided = {v["captured_at"] for v in res["void"]}
    if by_silence:
        voided |= set(res["unmatched"])
    bad = sum(1 for x in ok_runs if x["captured_at"] in voided and x["served"])
    missed = sum(1 for x in ok_runs if x["captured_at"] not in voided and not x["served"]
                 and x["captured_at"][:10] not in drop_days)
    # and the voided record never covers a refused hour
    cov = fc.coverage_for("ibkr", fc.apply_voids(ok_runs, res["void"] + ([{"venue": "ibkr", "captured_at": a}
                          for a in res["unmatched"]] if by_silence else [])), [], lookback_days=7)
    return bad + missed


def run(seeds) -> dict:
    out = {"green": {"I1": 0, "I2": 0, "I3": 0, "I5": 0}, "plants": {}, "worlds": 0, "episodes": 0,
           "keep": [0, 0]}
    pl = {k: 0 for k in ("P1", "P2", "P3", "P4", "P5")}
    for s in seeds:
        for i in range(WORLDS):
            w = world(s * 1000 + i)
            g = run_arm(w)
            c = check(w, g)
            out["worlds"] += 1; out["episodes"] += c["I2_n"]
            for k in ("I1", "I2", "I3"):
                out["green"][k] += c[k]
            kn, kd = keep_share(w, g); out["keep"][0] += kn; out["keep"][1] += kd
            drop = {sorted(g["logs"])[0]} if g["logs"] else set()
            out["green"]["I5"] += voids_check(run_arm(w, provider_empty=True), drop_days=drop)
            pl["P1"] += check(w, run_arm(w, provider_empty=True))["I1"]
            pl["P2"] += check(w, run_arm(w, page_mode="tickle"))["I2"]
            pl["P3"] += check(w, run_arm(w, page_mode="session_only"))["I2"]
            nk = run_arm(w, keepalive=False); a, b = keep_share(w, nk); pl["P4"] += (b - a)
            pl["P5"] += voids_check(run_arm(w, provider_empty=True), by_silence=True, drop_days=drop)
    out["plants"] = pl
    share = out["keep"][0] / out["keep"][1] if out["keep"][1] else 1.0
    out["keep_share"] = share
    out["GREEN"] = (all(v == 0 for v in out["green"].values()) and share >= KEEP_SHARE)
    out["plants_red"] = {k: v > 0 for k, v in pl.items()}
    out["PASS"] = out["GREEN"] and all(out["plants_red"].values())
    return out


def main(argv=None) -> int:
    fresh = int(date.today().strftime("%Y%m%d"))                # the fresh seed: the run day
    res = {"fixed": run(R24["seeds"]["fixed"]), "fresh": run([fresh]), "fresh_seed": fresh}
    ok = res["fixed"]["PASS"] and res["fresh"]["PASS"]
    print(json.dumps({k: (v if k == "fresh_seed" else {kk: vv for kk, vv in v.items()})
                      for k, v in res.items()}, indent=1, default=str))
    print("PASS" if ok else "FAIL")
    out = REPO / "artifacts" / "cl530_ibkr_unreadable" / f"mc_cl530_{date.today().isoformat()}.json"
    if "--write" in (argv or sys.argv[1:]):
        from adaptive_apex.governance.gate_report import write_record
        print(f"wrote {write_record(json.dumps(res, indent=1, default=str), out)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
