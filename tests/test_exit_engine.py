from pathlib import Path

from michill_bot.ledger import PaperLedger
from michill_bot.runner import apply_exit_rules


def test_take_profit_one_reduces_half_position(tmp_path: Path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=1000.0)
    ledger.record_entry('AAA', entry_price=10.0, qty=10.0, notional=100.0, stop_price=9.2, signal_score=0.8)
    market = {'AAA': {'ticker': 'AAA', 'price': 11.3, 'stageCode': 'WAIT_PULLBACK', 'layerCode': 'CANDIDATE', 'oiWindows': {'h1': 4.0, 'h24': 10.0}}}
    apply_exit_rules(ledger, market, now_iso='2026-05-05T10:00:00Z', max_holding_hours=24)
    assert ledger.open_positions['AAA']['qty'] == 5.0
    assert ledger.open_positions['AAA']['tp1_hit'] is True


def test_take_profit_two_closes_position_and_sets_cooldown(tmp_path: Path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=1000.0)
    ledger.record_entry('AAA', entry_price=10.0, qty=10.0, notional=100.0, stop_price=9.2, signal_score=0.8)
    market = {'AAA': {'ticker': 'AAA', 'price': 12.8, 'stageCode': 'WAIT_PULLBACK', 'layerCode': 'CANDIDATE', 'oiWindows': {'h1': 4.0, 'h24': 10.0}}}
    apply_exit_rules(ledger, market, now_iso='2026-05-05T10:00:00Z', max_holding_hours=24)
    assert 'AAA' not in ledger.open_positions
    assert 'AAA' in ledger.cooldowns
    assert ledger.closed_positions[-1]['reason'] == 'take_profit_2'


def test_stale_signal_exit_when_avoid_or_risk(tmp_path: Path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=1000.0)
    ledger.record_entry('AAA', entry_price=10.0, qty=10.0, notional=100.0, stop_price=9.2, signal_score=0.8)
    market = {'AAA': {'ticker': 'AAA', 'price': 10.1, 'stageCode': 'AVOID', 'layerCode': 'RISK', 'oiWindows': {'h1': -1.0, 'h24': -5.0}}}
    apply_exit_rules(ledger, market, now_iso='2026-05-05T10:00:00Z', max_holding_hours=24)
    assert 'AAA' not in ledger.open_positions
    assert ledger.closed_positions[-1]['reason'] == 'stale_signal'
