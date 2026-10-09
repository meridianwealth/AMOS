"""CL-201 and CL-112 (F22 `HARNESS-HYGIENE`, 2026-10-09): the emit counter.

What these pin: the counter is MINTED only by `render_l`, under the emit
lock; `build_l` is pure of it; a counter that exists and cannot be read is
never reset to zero; and concurrent callers can lose an update but never send
the counter backwards by more than the number of racing callers. Every test
owns its counter on a temporary path — the property `test_l_metamorphic`
could not assert while it shared the live one (CL-112).
"""

import json
import os
import subprocess
import sys

import pytest

from adaptive_apex.reporting import l_emitter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture()
def charter(tmp_path, monkeypatch):
    root = tmp_path / "charter"
    (root / "contract").mkdir(parents=True)
    (root / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "9.9.9-test"}), encoding="utf-8")
    monkeypatch.setattr(l_emitter, "CHARTER_ROOT", str(root))
    return root


def _seq_file(charter):
    return charter / "state" / "emit_seq.txt"


def test_an_absent_counter_starts_at_one_and_counts_by_one(charter):
    assert l_emitter._emit_seq_path() == str(_seq_file(charter))
    assert [l_emitter._next_seq() for _ in range(3)] == [1, 2, 3]
    assert _seq_file(charter).read_text(encoding="utf-8") == "3"


def test_an_unreadable_counter_is_never_reset(charter, monkeypatch):
    """The CL-201 plant: the truncate-then-write window left an EMPTY file,
    which the first version read as 0 and rewrote as 1."""
    monkeypatch.setattr(l_emitter, "_SEQ_READ_DELAYS_S", (0.0, 0.0))
    _seq_file(charter).parent.mkdir(parents=True)
    for torn in ("", "27759x"):
        _seq_file(charter).write_text(torn, encoding="utf-8")
        with pytest.raises(l_emitter.SeqUnreadable):
            l_emitter._next_seq()
        assert _seq_file(charter).read_text(encoding="utf-8") == torn


def test_the_counter_is_written_whole_never_truncated_in_place(charter):
    """A reader must see the old value or the new one. The write goes to a
    private temp file and is renamed over the counter, so no temp file is
    left behind and the counter is never opened for writing in place."""
    import adaptive_apex.reporting.l_emitter as e
    opened = []

    def hook(event, args):
        if event == "open" and isinstance(args[0], str) \
                and args[0].endswith("emit_seq.txt") and args[1] \
                and any(c in args[1] for c in "wa+"):
            opened.append(args[0])
    sys.addaudithook(hook)
    e._next_seq()
    e._next_seq()
    assert opened == []
    assert sorted(os.listdir(_seq_file(charter).parent)) == ["emit_seq.txt"]


def test_build_l_is_pure_of_the_counter(charter):
    """CL-112: building L writes no counter and carries no seq."""
    obj = l_emitter.build_l(now=1.789e9)
    assert obj is not None and obj["meta"]["seq"] is None
    assert not _seq_file(charter).exists()


def test_render_l_mints_exactly_one_per_emit(charter, monkeypatch):
    monkeypatch.setattr(l_emitter, "_identity_gate", lambda obj, root: [])
    assert l_emitter.render_l(now=1.789e9) is True
    assert l_emitter.render_l(now=1.789e9) is True
    emitted = json.loads((charter / "state" / "L.json").read_text(encoding="utf-8"))
    assert emitted["meta"]["seq"] == 2
    assert _seq_file(charter).read_text(encoding="utf-8") == "2"


def test_an_emit_that_is_not_built_or_is_blocked_mints_nothing(charter, monkeypatch):
    """A seq is minted only once the emit is certain to be attempted: the
    first build of this fix minted before building, and the live counter
    then rose ~0.5 a second while L.json was not rewritten."""
    monkeypatch.setattr(l_emitter, "_identity_gate", lambda obj, root: ["planted violation"])
    monkeypatch.setattr(l_emitter, "REPO", str(charter))     # violations land in the temp root
    assert l_emitter.render_l(root=str(charter), now=1.789e9) is False
    monkeypatch.setattr(l_emitter, "build_l", lambda root, now: None)
    assert l_emitter.render_l(root=str(charter), now=1.789e9) is False
    assert not _seq_file(charter).exists()
    assert not (charter / "state" / "L.json").exists()


_WORKER = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from adaptive_apex.reporting import l_emitter as e
e.CHARTER_ROOT = sys.argv[2]
out = []
for _ in range(int(sys.argv[3])):
    try:
        out.append(e._next_seq())
    except e.SeqUnreadable:
        out.append(None)
print(json.dumps(out))
"""


def test_concurrent_unlocked_callers_never_send_the_counter_backwards(charter):
    """The CL-201 reproduction, scaled down: three processes, no lock. The
    first version left the counter at 9 and 43 after 9,000 calls. A lost
    update may repeat a value; a FALL larger than the number of racing
    callers is a reset, and must not happen."""
    workers, n = 3, 300
    ps = [subprocess.Popen([sys.executable, "-c", _WORKER, REPO, str(charter), str(n)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
          for _ in range(workers)]
    seqs = []
    for p in ps:
        out, err = p.communicate(timeout=300)
        assert p.returncode == 0, err[-500:]
        seqs.append(json.loads(out.strip().splitlines()[-1]))
    for s in seqs:
        got = [v for v in s if v is not None]
        assert len(got) == n, "an emit was skipped under contention"
        falls = [got[i - 1] - got[i] for i in range(1, len(got)) if got[i] < got[i - 1]]
        assert all(f <= workers for f in falls), f"counter fell by {max(falls)}"
    final = int(_seq_file(charter).read_text(encoding="utf-8"))
    assert final >= n, f"counter ended at {final} after {workers * n} calls"
