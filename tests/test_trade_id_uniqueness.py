"""trade_id must separate trades that share a symbol and a timestamp.

Open item #30. `build_trade_id` was `f"{symbol}:{entry_ts}"` — a symbol plus a
timestamp and nothing else, so two trades on the same symbol at the same bar
collide by construction.

~~Every record in `artifacts/paper/entries.jsonl`, `exits.jsonl` and
`realized_trades.jsonl` carries the single value
`BTC-USD:2026-06-10T00:00:00Z`: 110 rows, one distinct id.~~

*(Struck 2026-08-05, open item #45. Wrong on both figures, and no replacement
count is given here — a row count in a docstring is the same defect that made
CLAUDE.md wrong six times. Measured: those files hold rows under the colliding
pre-fix id AND rows under the post-fix `…:0:paper` form, so "one distinct id"
has not been true since the fix landed. The "110" was most likely counted from
a dirty working tree — test byproduct was leaking into this evidence directory
until #45 separated it, which is exactly how a count taken by eye goes wrong.
The pre-fix rows are still there; count them yourself if you need a number.)*

Those records are left in place as evidence; this is the forward fix.

The bar index and mode are not a new convention — they are lifted from
`strategy_testing/t1_strategy_tester.py`'s `f"{symbol}:{ts}:{bar_index}:{mode}"`,
which had the collision-resistant form all along.
"""
from adaptive_apex.runtime.open_positions import OpenPaperPosition
from adaptive_apex.runtime.paper_bot import PaperBot
from adaptive_apex.runtime.trade_recorder import TradeRecorder

SYMBOL = "BTC-USD"
TS = "2026-06-10T00:00:00Z"


def _recorder(tmp_path):
    return TradeRecorder(output_dir=str(tmp_path))


def test_same_symbol_and_timestamp_different_bar_index_are_distinct(tmp_path):
    """The exact collision that motivated the fix."""
    recorder = _recorder(tmp_path)
    first = recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=0, mode="paper")
    second = recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=1, mode="paper")
    assert first != second
    assert first == "BTC-USD:2026-06-10T00:00:00Z:0:paper"
    assert second == "BTC-USD:2026-06-10T00:00:00Z:1:paper"


def test_the_old_two_component_form_would_have_collided(tmp_path):
    """Documents what was wrong: the old key is a strict prefix of both ids."""
    recorder = _recorder(tmp_path)
    ids = {
        recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=index, mode="paper")
        for index in range(10)
    }
    assert len(ids) == 10, "ten bars must yield ten ids"
    assert all(i.startswith(f"{SYMBOL}:{TS}") for i in ids)


def test_mode_separates_otherwise_identical_trades(tmp_path):
    recorder = _recorder(tmp_path)
    paper = recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=3, mode="paper")
    replay = recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=3, mode="replay")
    assert paper != replay


def test_id_matches_the_strategy_tester_pattern(tmp_path):
    """Same four components, same order, same separator — not a second scheme."""
    recorder = _recorder(tmp_path)
    built = recorder.build_trade_id(symbol=SYMBOL, entry_ts=TS, bar_index=7, mode="paper")
    assert built == f"{SYMBOL}:{TS}:{7}:{'paper'}"


def test_bar_index_is_held_on_the_position_so_the_id_is_stable(tmp_path):
    """Entry, exit and snapshot must all derive the same id for one trade.

    The ordinal is stored on the position rather than read from the bot's live
    counter; otherwise a snapshot taken later would compute a different id for
    the same trade, which is the same defect wearing different clothes.
    """
    bot = PaperBot(recorder=_recorder(tmp_path))
    position = OpenPaperPosition(
        symbol=SYMBOL, venue="kraken", quantity=1.0, entry_price=100.0, entry_ts=TS,
        stop_bps=100.0, target_bps=200.0, horizon_days=5, model_name="stub",
        expected_gross_edge_bps=0.0, expected_cost_bps=0.0, expected_net_edge_bps=0.0,
        expected_edge_to_cost=0.0, realistic_net_edge_bps=0.0,
        realistic_edge_to_cost=0.0, entry_bar_index=4,
    )
    bot.position_book.open(position)

    at_entry = bot.recorder.build_trade_id(
        symbol=position.symbol, entry_ts=position.entry_ts,
        bar_index=position.entry_bar_index, mode=bot.mode)

    bot._bar_index = 99          # the run has moved on
    snapshot = bot.open_positions_snapshot()

    assert len(snapshot) == 1
    assert snapshot[0]["trade_id"] == at_entry
    assert snapshot[0]["trade_id"] == f"{SYMBOL}:{TS}:4:paper"


def test_restore_does_not_reissue_an_ordinal_already_in_use(tmp_path):
    """A restarted bot must not hand a restored position's index to a new trade."""
    bot = PaperBot(recorder=_recorder(tmp_path))
    restored = bot.restore_state({
        "positions": {
            SYMBOL: {
                "symbol": SYMBOL, "venue": "kraken", "quantity": 1.0,
                "entry_price": 100.0, "entry_ts": TS, "entry_bar_index": 12,
            }
        }
    })
    assert restored["status"] != "RESTORE_BLOCKED"
    assert bot._bar_index >= 12
