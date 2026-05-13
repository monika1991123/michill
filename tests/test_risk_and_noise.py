from michill_bot.runner import (
    apply_daily_loss_limit,
    build_telegram_message,
    should_send_full_snapshot,
)


def test_apply_daily_loss_limit_blocks_new_entries_when_drawdown_exceeded():
    guard = apply_daily_loss_limit(initial_equity=1000.0, current_equity=949.0, threshold_pct=5.0)
    assert guard['blocked'] is True
    assert guard['drawdown_pct'] == 5.1


def test_should_send_full_snapshot_false_when_no_change_and_recent():
    previous = {'candidate_count': 0, 'open_positions': ['BTC'], 'equity': 1000.0}
    current = {'candidate_count': 0, 'open_positions': ['BTC'], 'equity': 1000.0}
    assert should_send_full_snapshot(previous, current) is False


def test_build_telegram_message_contains_unrealized_pnl_and_risk_gate():
    summary = {
        'generated_at': '2026-05-05T10:00:00Z',
        'equity': 960.0,
        'cash': 760.0,
        'open_positions': {
            'ABC': {
                'qty': 100,
                'entry_price': 2.0,
                'stop_price': 1.84,
                'signal_score': 0.9,
                'tp1_hit': False,
                'last_price': 1.92,
                'unrealized_pnl': -8.0,
                'unrealized_pnl_pct': -4.0,
                'distance_to_stop_pct': -4.0,
                'distance_to_tp1_pct': 16.67,
                'distance_to_tp2_pct': 30.21,
            }
        },
        'candidates': [],
        'exit_notifications': [],
        'entry_notifications': [],
        'event_messages': {},
        'risk_guard': {
            'blocked': True,
            'drawdown_pct': 4.0,
            'threshold_pct': 3.0,
            'reason': 'daily_loss_limit',
        },
        'heartbeat_mode': True,
    }
    text = build_telegram_message(summary)
    assert '风险闸门' in text
    assert '已禁止新开仓' in text
    assert '未实现盈亏' in text
    assert '未实现盈亏比例' in text
    assert '距离止损' in text
    assert '距离止盈一档' in text
    assert '心跳模式' in text
