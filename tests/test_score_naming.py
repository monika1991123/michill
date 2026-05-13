from pathlib import Path

from michill_bot.ledger import PaperLedger
from michill_bot.runner import build_telegram_message, format_entry_notification
from michill_bot.evolution_runtime import build_llm_memory_entry


def test_ledger_persists_bot_score_and_lane_score_with_legacy_compat(tmp_path: Path):
    ledger = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)

    ledger.record_entry(
        'AAA',
        entry_price=2.0,
        qty=50.0,
        notional=100.0,
        stop_price=1.84,
        bot_score=0.82,
        lane_score=88.0,
        opened_at='2026-05-05T00:00:00Z',
    )
    ledger.save()

    restored = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)
    pos = restored.open_positions['AAA']
    assert pos['bot_score'] == 0.82
    assert pos['lane_score'] == 88.0
    assert pos['signal_score'] == 0.82


def test_ledger_restores_legacy_signal_score_as_bot_score(tmp_path: Path):
    (tmp_path / 'ledger.json').write_text(
        '{\n'
        '  "initial_equity": 5000.0,\n'
        '  "cash": 4900.0,\n'
        '  "equity": 5000.0,\n'
        '  "peak_equity": 5000.0,\n'
        '  "daily_baseline_equity": 5000.0,\n'
        '  "open_positions": {\n'
        '    "AAA": {\n'
        '      "ticker": "AAA",\n'
        '      "entry_price": 2.0,\n'
        '      "last_price": 2.0,\n'
        '      "qty": 50.0,\n'
        '      "notional": 100.0,\n'
        '      "stop_price": 1.84,\n'
        '      "signal_score": 0.77,\n'
        '      "opened_at": "2026-05-05T00:00:00Z",\n'
        '      "tp1_hit": false\n'
        '    }\n'
        '  },\n'
        '  "closed_positions": [],\n'
        '  "events": [],\n'
        '  "cooldowns": {},\n'
        '  "loss_streak": 0,\n'
        '  "mode": "paper_active"\n'
        '}',
        encoding='utf-8',
    )

    restored = PaperLedger.open_or_create(tmp_path / 'ledger.json', initial_equity=5000.0)
    pos = restored.open_positions['AAA']
    assert pos['bot_score'] == 0.77
    assert pos['signal_score'] == 0.77
    assert pos.get('lane_score') is None


def test_telegram_message_uses_bot_score_label_not_signal_score():
    payload = {
        'generated_at': '2026-05-05T12:00:00Z',
        'equity': 1000.0,
        'cash': 900.0,
        'open_positions': {
            'AAA': {
                'qty': 10.0,
                'entry_price': 2.5,
                'last_price': 2.6,
                'stop_price': 2.3,
                'bot_score': 0.88,
                'signal_score': 0.88,
                'lane_score': 91.0,
                'tp1_hit': False,
                'price_status': 'live_summary',
                'unrealized_pnl': 1.0,
                'unrealized_pnl_pct': 4.0,
                'distance_to_stop_pct': 13.0,
                'distance_to_tp1_pct': 7.0,
                'distance_to_tp2_pct': 18.0,
            }
        },
        'candidates': [],
        'exit_notifications': [],
        'entry_notifications': [],
        'event_messages': {},
        'risk_guard': {
            'blocked': False,
            'mode': 'paper_active',
            'account_state': {'peak_equity': 1000.0, 'open_exposure_pct': 10.0, 'largest_position_pct': 10.0},
        },
        'heartbeat_mode': False,
    }

    text = build_telegram_message(payload)
    assert 'Bot评分=0.8800' in text
    assert 'Lane评分=91.0000' in text
    assert '信号评分=' not in text


def test_entry_notification_uses_explicit_bot_and_lane_labels():
    item = {
        'ticker': 'AAA',
        'botScore': 0.8123,
        'primaryOpportunityScore': 87.0,
        'currentStageCode': 'FOLLOWABLE',
        'score_breakdown': {'lane': 0.5, 'funding': 0.2},
    }
    text = format_entry_notification(item, price=1.0, stop_price=0.92, tp1=1.12, tp2=1.25, notional=100.0, risk=10.0)
    assert 'Bot评分=0.8123' in text
    assert 'Lane评分=87.0000' in text


def test_llm_memory_entry_reads_bot_score_and_legacy_signal_score():
    row = {
        'ticker': 'AAA',
        'entry_price': 1.0,
        'exit_price': 1.1,
        'qty': 100.0,
        'opened_at': '2026-05-05T10:00:00Z',
        'closed_at': '2026-05-05T12:00:00Z',
        'bot_score': 0.73,
        'lane_score': 88.0,
        'reason': 'take_profit_1',
    }
    market = {'currentStageCode': 'FOLLOWABLE', 'fundingRate': -0.0001, 'oiWindows': {'h1': 8.0, 'h24': 10.0}, 'primaryOpportunityScore': 88.0}
    entry = build_llm_memory_entry(row, market)
    assert entry['entry_signal_score'] == 0.73
    assert entry['market_snapshot']['lane_score'] == 88.0

    legacy_row = dict(row)
    legacy_row.pop('bot_score')
    legacy_row['signal_score'] = 0.69
    legacy_entry = build_llm_memory_entry(legacy_row, market)
    assert legacy_entry['entry_signal_score'] == 0.69
