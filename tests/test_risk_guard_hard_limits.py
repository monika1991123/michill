import json

from michill_bot.ledger import PaperLedger
from michill_bot.risk_guard import build_account_risk_state, can_open_new_position, evaluate_risk_guard
from michill_bot.runner import run_once


class FakeClient:
    def summary(self):
        return {
            'generatedAt': '2026-05-05T12:00:00Z',
            'earlyRadar': [
                {
                    'ticker': 'AAA',
                    'price': 1.0,
                    'directionCode': 'LONG',
                    'currentStageCode': 'FOLLOWABLE',
                    'primaryOpportunityLaneCode': 'CONTRACT_START',
                    'primaryOpportunityScore': 88.0,
                    'fundingRate': -0.0001,
                    'oiWindows': {'h1': 8.0, 'h24': 10.0},
                    'priceChangePercent': 5.0,
                    'heatScore': 1200.0,
                    'mentions': 10,
                    'uniqueAuthors': 6,
                    'volume24h': 20000000.0,
                    'oiChange24h': 12.0,
                }
            ],
        }


def test_build_account_risk_state_reports_drawdown_and_exposure(tmp_path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)
    ledger.record_entry('AAA', entry_price=2.0, qty=100.0, notional=200.0, stop_price=1.84, signal_score=0.8, opened_at='2026-05-05T00:00:00Z')
    ledger.equity = 4800.0
    ledger.peak_equity = 5200.0
    ledger.daily_baseline_equity = 5000.0

    state = build_account_risk_state(ledger)

    assert state['open_notional'] == 200.0
    assert state['open_exposure_pct'] == 4.2
    assert state['daily_drawdown_pct'] == 4.0
    assert state['total_drawdown_pct'] == 7.7


def test_evaluate_risk_guard_enters_capital_preservation_on_large_total_drawdown(tmp_path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)
    ledger.equity = 3000.0
    ledger.cash = 3000.0
    ledger.peak_equity = 7000.0
    ledger.daily_baseline_equity = 3000.0

    guard = evaluate_risk_guard(ledger, daily_loss_limit_pct=3.0, soft_total_drawdown_pct=25.0, max_total_drawdown_pct=50.0, max_loss_streak=3)

    assert guard['blocked'] is True
    assert guard['mode'] == 'capital_preservation'
    assert guard['reason'] == 'max_total_drawdown'
    assert guard['total_drawdown_pct'] == 57.1


def test_can_open_new_position_blocks_when_projected_exposure_too_high(tmp_path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)
    ledger.cash = 1200.0
    ledger.equity = 5000.0
    ledger.open_positions = {
        'AAA': {'ticker': 'AAA', 'entry_price': 1.0, 'qty': 3800.0, 'notional': 3800.0, 'stop_price': 0.92, 'signal_score': 0.9}
    }

    decision = can_open_new_position(ledger, proposed_notional=300.0, max_concurrent_positions=20)

    assert decision['allowed'] is False
    assert decision['reason'] == 'max_total_exposure'
    assert decision['projected_open_exposure_pct'] == 82.0


def test_run_once_blocks_new_entries_in_capital_preservation_mode(monkeypatch, tmp_path):
    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'paper_ledger.json').write_text(json.dumps({
        'initial_equity': 5000.0,
        'cash': 3000.0,
        'equity': 3000.0,
        'peak_equity': 7000.0,
        'daily_baseline_equity': 3000.0,
        'daily_baseline_date': '2026-05-05',
        'open_positions': {},
        'closed_positions': [],
        'events': [],
        'cooldowns': {},
        'loss_streak': 0,
        'mode': 'paper_active',
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    result = run_once(tmp_path)
    persisted = json.loads((state_dir / 'paper_ledger.json').read_text(encoding='utf-8'))

    assert result['candidate_count'] == 0
    assert result['risk_guard']['blocked'] is True
    assert result['risk_guard']['mode'] == 'capital_preservation'
    assert persisted['mode'] == 'capital_preservation'
