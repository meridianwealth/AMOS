"""I52 HC-GOV-INTERVAL (2026-10-05, CL-93): provisional rulings and the
sitting. Two-way: each condition that must raise has a twin that must not."""
from types import SimpleNamespace

from adaptive_apex.health import governance_interval as G

BO = """# Closure Build Order

**Opened 2026-10-02.** This file is a view.

## 6. Rulings resolved under delegation

| # | Decision | Resolution | Basis |
|---|---|---|---|
| R-1 | one | NONE | a |
| R-2 | two | x | b |
| R-6 | six | judge first | c |

## 11. One ruling withdrawn — dated addition, 2026-10-03

R-6 withdrawn for **R-6b**: the baseline holds spacing.
"""

def _ledger(*bodies):
    return "".join(f"## Addendum {n} — head ({d})\n\n{b}\n\n" for n, d, b in bodies)


def _assess(ledger, queue=(), tickets=(), run_on="2026-10-05"):
    return G.assess(run_on, build_order_text=BO, ledger_text=ledger,
                    queue_items=list(queue), tickets=list(tickets))


def test_build_order_rulings_are_dated_by_their_section_and_withdrawn_ones_drop():
    ps = {p.id: p.made_on for p in G.build_order_provisionals(BO)}
    assert ps == {"R-1": "2026-10-02", "R-2": "2026-10-02", "R-6b": "2026-10-03"}


def test_unseen_provisionals_read_amber_with_their_ages():
    a = _assess(_ledger((600, "2026-10-04", "RULINGS: one self-ruled — the bound.")))
    r = G.receipt_from("2026-10-05", a)
    assert r.outcome == "AMBER" and r.question_id == "HC.governance.interval"
    assert "4 of 4" in r.detail and "R-1 3d" in r.detail and "ADD-600 1d" in r.detail
    assert "UNMEASURED" in r.detail


def test_every_provisional_in_front_of_the_sitting_reads_green():
    q = [SimpleNamespace(id="X24", title="confirm R-1..R-2 and R-6b", waits_on="", proposed=""),
         SimpleNamespace(id="ADD-600", title="t", waits_on="", proposed="")]
    a = _assess(_ledger((600, "2026-10-04", "RULINGS: one self-ruled — the bound.")), queue=q)
    assert G.receipt_from("2026-10-05", a).outcome == "GREEN"


def test_a_reference_a_negation_and_none_are_not_new_provisionals():
    led = _ledger((601, "2026-10-04", "RULINGS: none raised. R-6b (self-resolved) stands."),
                  (602, "2026-10-04", "RULINGS: none raised, none self-resolved."),
                  (603, "2026-10-04", "RULINGS: none."))
    assert G.ledger_provisionals(led, ["R-1", "R-2", "R-6b"]) == []


def test_a_wrapped_rulings_paragraph_is_read_whole():
    # addendum 506's shape: the R-id it refers to is on the second line
    led = _ledger((604, "2026-10-04", "RULINGS: none raised. Self-resolved, standing\nuntil confirm — **R-2: the rule.**"))
    assert G.ledger_provisionals(led, ["R-2"]) == []


def test_a_past_tense_confirm_governing_the_id_settles_it_and_the_waiting_noun_does_not():
    P = G.Provisional
    settled = "R-1..R-2 confirmed by Hussain in session."
    assert G.confirmed_in_ledger(settled, P("R-1", "build_order", None, ""))
    for waiting in ("R-1..R-2 still await confirm.",
                    "standing until his confirm — **R-1: the rule**",
                    "the formulation proposed for confirm under R-1."):
        assert not G.confirmed_in_ledger(waiting, P("R-1", "build_order", None, "")), waiting


def test_a_confirm_governs_the_nearest_id_only():
    s = "RULING R-23 RESOLVED (Hussain, 2026-10-04): five steps under R-24."
    assert G.confirmed_in_ledger(s, G.Provisional("R-23", "build_order", None, ""))
    assert not G.confirmed_in_ledger(s, G.Provisional("R-24", "build_order", None, ""))


def test_tickets_settle_and_count_overturns():
    t = [{"kind": "ticket", "item": "X24", "title": "R-1", "waits_on": "", "formulation": "",
          "disposition": "OTHER"},
         {"kind": "ticket", "item": "ADD-600", "title": "", "waits_on": "", "formulation": "",
          "disposition": "ACCEPT_DEFAULT"}]
    a = _assess(_ledger((600, "2026-10-04", "RULINGS: one self-ruled — the bound.")), tickets=t)
    assert {r["id"] for r in a["waiting"]} == {"R-2", "R-6b"}
    assert (a["overturned"], a["answered"]) == (1, 2)
    assert "overturn 1 of 2 answered" in G.receipt_from("2026-10-05", a).detail


def test_shadow_withholds_the_amber_and_says_what_it_would_read():
    a = _assess(_ledger())
    r = G.receipt_from("2026-10-05", a, shadow=True)
    assert r.outcome == "SKIPPED" and r.detail.startswith("SHADOW") and "INVISIBLE" in r.detail
