"""CR-032 (charter, 2026-09-19): the bridge assigns every input's id on
POST, under a lock, from the ledger's own row count — and the page's
POST body is the schema record (B-074: the RCP row was refused with 422
on five counts, so no page signature had ever reached the ledger).

The charter carries no Python test tree; its bridge is pinned from here
by loading bridge/serve.py by path and running a real ThreadingHTTPServer
on a free port against a temp state dir. Skips when the charter repo is
absent (a sibling checkout, not a package).
"""
from __future__ import annotations

import importlib.util
import json
import os
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from adaptive_apex.reporting.l_emitter import CHARTER_ROOT

SERVE = os.path.join(CHARTER_ROOT, "bridge", "serve.py")
pytestmark = pytest.mark.skipif(not os.path.exists(SERVE),
                                reason="charter repo not beside this one")


def _bridge(tmp_path):
    spec = importlib.util.spec_from_file_location("apex_bridge", SERVE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    state = tmp_path / "state"
    state.mkdir()
    mod.STATE_DIR = str(state)
    mod.INPUTS_LEDGER = str(state / "inputs.jsonl")
    mod.L_PATH = str(state / "L.json")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), mod.Bridge)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return mod, httpd, httpd.server_address[1]


def _post(port, rec):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/input", data=json.dumps(rec).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _rec(iid, obj="preference", payload="theme=dark"):
    return {"id": iid, "requester": "hussain", "purpose": "pin", "object": obj,
            "payload": payload, "ts": "2026-09-19T12:00:00Z", "rev": False,
            "sim": True}


def test_bridge_assigns_ledger_ids_and_echoes_the_client_id(tmp_path):
    mod, httpd, port = _bridge(tmp_path)
    try:
        st, j = _post(port, _rec("inp-09"))
        assert st == 200 and j == {"id": "inp-0001", "state": "queued",
                                   "client_id": "inp-09"}
        st, j = _post(port, _rec("inp-09", obj="command",
                                 payload=json.dumps({"cmd": "CMD-006"})))
        assert st == 200 and j["id"] == "inp-0002"
        rows = [json.loads(l) for l in
                open(mod.INPUTS_LEDGER, encoding="utf-8") if l.strip()]
        assert [r["id"] for r in rows] == ["inp-0001", "inp-0002"]
        assert all("client_id" not in r for r in rows)      # schema record only
        assert rows[1]["object"] == "command"
    finally:
        httpd.shutdown()


def test_concurrent_posts_get_distinct_consecutive_ids(tmp_path):
    mod, httpd, port = _bridge(tmp_path)
    try:
        got = []
        lock = threading.Lock()

        def go(i):
            st, j = _post(port, _rec(f"inp-0{i}"))
            with lock:
                got.append((st, j.get("id")))
        ts = [threading.Thread(target=go, args=(i,)) for i in range(12)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(timeout=30)
        assert all(st == 200 for st, _ in got) and len(got) == 12
        ids = sorted(i for _, i in got)
        assert ids == [f"inp-{k:04d}" for k in range(1, 13)]
        rows = [json.loads(l) for l in
                open(mod.INPUTS_LEDGER, encoding="utf-8") if l.strip()]
        assert sorted(r["id"] for r in rows) == ids
    finally:
        httpd.shutdown()


def test_the_page_rcp_row_is_refused_and_the_schema_record_accepted(tmp_path):
    """B-074 as measured: the shape the page POSTed until 2026-09-19."""
    mod, httpd, port = _bridge(tmp_path)
    try:
        rcp_row = {"id": "inp-09", "what": "Ratified CR-031", "st": 0,
                   "t": "now", "rev": False, "requester": "hussain",
                   "purpose": "ruling", "object": "ruling",
                   "ts": "2026-09-19T12:00:00Z"}
        st, j = _post(port, rcp_row)
        assert st == 422 and any("payload" in p for p in j["problems"])
        st, j = _post(port, _rec("inp-09", obj="ruling",
                                 payload="Ratified CR-031"))
        assert st == 200 and j["id"] == "inp-0001"
    finally:
        httpd.shutdown()


def test_torn_tail_still_refuses_before_assigning(tmp_path):
    mod, httpd, port = _bridge(tmp_path)
    try:
        with open(mod.INPUTS_LEDGER, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(_rec("inp-0001")) + "\n")
            fh.write('{"id": "inp-0002", "object": ')
        st, j = _post(port, _rec("inp-x"))
        assert st == 503 and "INTEGRITY" in j["error"]
        assert open(mod.INPUTS_LEDGER, encoding="utf-8").read().count("\n") == 1
    finally:
        httpd.shutdown()
