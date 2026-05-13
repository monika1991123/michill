from michill_bot.runner import build_telegram_message, format_entry_notification, format_exit_notification


def test_format_entry_notification_contains_factor_breakdown():
    item = {
        'ticker': 'XYZ',
        'botScore': 0.91,
        'price': 1.25,
        'stageCode': 'CONTRACT_START',
        'priceChange24h': 18.2,
        'volume24h': 5600000,
        'fundingRate': 0.0008,
        'oiChange24h': 22.1,
        'score_breakdown': {
            'stage': 0.25,
            'volume': 0.28,
            'oi': 0.22,
            'funding': 0.16,
        },
    }
    text = format_entry_notification(item, price=1.25, stop_price=1.15, tp1=1.40, tp2=1.56, notional=125.0, risk=10.0)
    assert '评分拆解' in text
    assert 'stage=0.2500' in text
    assert 'volume=0.2800' in text
    assert 'oi=0.2200' in text
    assert 'funding=0.1600' in text


def test_format_exit_notification_contains_pnl_and_pct():
    pos = {
        'entry_price': 2.0,
        'stop_price': 1.84,
        'qty': 50,
    }
    text = format_exit_notification('ABC', 'take_profit_2', 2.5, pos)
    assert '盈亏金额' in text
    assert '盈亏比例' in text
    assert '25.00%' in text


def test_build_telegram_message_contains_event_sections():
    summary = {
        'generated_at': '2026-05-05T09:30:00Z',
        'equity': 1008.5,
        'cash': 800.0,
        'open_positions': {},
        'candidates': [],
        'exit_notifications': ['平仓 ABC：触发止盈二档（全平），现价=2.500000，开仓价=2.000000，止损价=1.840000，止盈一档=2.240000，止盈二档=2.500000，盈亏金额=25.0000U，盈亏比例=25.00%'],
        'entry_notifications': ['开仓 XYZ：评分=0.9100，阶段=CONTRACT_START，入场价=1.250000，止损价=1.150000，止盈一档=1.400000，止盈二档=1.560000，仓位名义=125.00U，风险预算=10.00U，评分拆解: stage=0.2500, volume=0.2800, oi=0.2200, funding=0.1600'],
        'event_messages': {
            'summary': '摘要消息',
            'entries': ['开仓事件1'],
            'exits': ['平仓事件1'],
        },
    }
    text = build_telegram_message(summary)
    assert '【本轮开仓事件】' in text
    assert '【本轮平仓事件】' in text
    assert '开仓事件1' in text
    assert '平仓事件1' in text
