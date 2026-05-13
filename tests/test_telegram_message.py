from michill_bot.runner import build_telegram_message


def test_build_telegram_message_contains_chinese_trade_details():
    summary = {
        'generated_at': '2026-05-05T09:30:00Z',
        'equity': 1008.5,
        'cash': 800.0,
        'open_positions': {
            'ABC': {
                'qty': 10,
                'entry_price': 2.5,
                'stop_price': 2.3,
                'signal_score': 0.88,
                'tp1_hit': False,
            }
        },
        'candidates': [
            {
                'ticker': 'XYZ',
                'botScore': 0.91,
                'price': 1.25,
                'stageCode': 'CONTRACT_START',
                'priceChange24h': 18.2,
                'volume24h': 5600000,
                'fundingRate': 0.0008,
                'oiChange24h': 22.1,
            }
        ],
        'exit_notifications': ['平仓 ABC：触发止盈二档，价格=3.2'],
        'entry_notifications': ['开仓 XYZ：评分=0.9100，入场价=1.25，止损价=1.15，止盈一档=1.40，止盈二档=1.56，仓位名义=125.00U，风险预算=10.00U'],
    }
    message = build_telegram_message(summary)
    assert '监控时间' in message
    assert '账户权益' in message
    assert '买入逻辑' in message
    assert '卖出逻辑' in message
    assert '止盈一档' in message
    assert '止盈二档' in message
    assert '止损价' in message
    assert '候选信号' in message
    assert '持仓明细' in message
    assert '开仓 XYZ' in message
    assert '平仓 ABC' in message


def test_build_telegram_message_empty_events_still_explains_rules():
    summary = {
        'generated_at': '2026-05-05T09:30:00Z',
        'equity': 1000.0,
        'cash': 1000.0,
        'open_positions': {},
        'candidates': [],
        'exit_notifications': [],
        'entry_notifications': [],
    }
    message = build_telegram_message(summary)
    assert '本轮无新开仓/平仓动作' in message
    assert '买入逻辑' in message
    assert '卖出逻辑' in message
