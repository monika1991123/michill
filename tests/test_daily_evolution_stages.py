import json
from pathlib import Path

import daily_evolution


def _summary():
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
                'priceChangePercent': 6.0,
                'maxGainPct': 14.0,
                'heatScore': 1200.0,
                'mentions': 12,
                'uniqueAuthors': 6,
            }
        ],
    }


def _ranked(objective=0.22, threshold_score=65.0):
    return [
        {
            'objective': objective,
            'params': {
                'threshold_score': threshold_score,
                'min_funding': -0.00025,
                'max_funding': 0.00005,
                'min_oi_h1': 3.0,
                'min_oi_24': 0.0,
                'max_oi_24': 45.0,
                'min_price_24h': -8.0,
                'max_price_24h': 12.0,
                'w_lane': 0.28,
                'w_oi1h': 0.18,
                'w_oi24h': 0.14,
                'w_heat': 0.14,
                'w_mentions': 0.1,
                'w_authors': 0.06,
                'w_price': 0.06,
                'w_funding': 0.04,
            },
            'result': {
                'trades': 4,
                'win_rate': 0.75,
                'avg_return': 8.0,
                'net_return': 0.09,
                'profit_factor': 2.4,
                'max_drawdown': 0.03,
            },
        }
    ]


def test_daily_evolution_creates_paper_candidate_instead_of_direct_promote(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _summary()

    monkeypatch.setattr(daily_evolution, 'MichillClient', FakeClient)
    monkeypatch.setattr(daily_evolution, 'evolve', lambda summary: _ranked(objective=0.24, threshold_score=66.0))

    daily_evolution.main(tmp_path)

    state_dir = tmp_path / 'state'
    paper_path = state_dir / 'paper_candidate_strategy.json'
    active_path = state_dir / 'active_strategy.json'
    promoted_path = state_dir / 'promoted_strategy.json'
    assert paper_path.exists()
    assert active_path.exists()
    assert not promoted_path.exists()

    paper = json.loads(paper_path.read_text(encoding='utf-8'))
    active = json.loads(active_path.read_text(encoding='utf-8'))
    assert paper['stage'] == 'paper'
    assert paper['paper_trade_count'] == 0
    assert paper['paper_trade_target'] == 3
    assert paper['params']['threshold_score'] == 66.0
    assert active['stage'] == 'default'


def test_daily_evolution_keeps_existing_paper_candidate_when_no_better_backtest(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _summary()

    monkeypatch.setattr(daily_evolution, 'MichillClient', FakeClient)
    monkeypatch.setattr(daily_evolution, 'evolve', lambda summary: _ranked(objective=0.12, threshold_score=70.0))

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'paper_candidate_strategy.json').write_text(json.dumps({
        'stage': 'paper',
        'score': 0.18,
        'baseline_score': 0.18,
        'paper_trade_count': 1,
        'paper_trade_target': 3,
        'params': _ranked(objective=0.18, threshold_score=64.0)[0]['params'],
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    daily_evolution.main(tmp_path)

    paper = json.loads((state_dir / 'paper_candidate_strategy.json').read_text(encoding='utf-8'))
    assert paper['params']['threshold_score'] == 64.0
    assert paper['paper_trade_count'] == 1


def test_daily_evolution_promotes_paper_candidate_after_trade_threshold(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _summary()

    monkeypatch.setattr(daily_evolution, 'MichillClient', FakeClient)
    monkeypatch.setattr(daily_evolution, 'evolve', lambda summary: _ranked(objective=0.19, threshold_score=68.0))

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    candidate = {
        'stage': 'paper',
        'score': 0.19,
        'baseline_score': 0.19,
        'paper_trade_count': 3,
        'paper_trade_target': 3,
        'params': _ranked(objective=0.19, threshold_score=68.0)[0]['params'],
    }
    (state_dir / 'paper_candidate_strategy.json').write_text(json.dumps(candidate, ensure_ascii=False, indent=2), encoding='utf-8')
    (state_dir / 'trade_journal.jsonl').write_text('', encoding='utf-8')

    daily_evolution.main(tmp_path)

    active = json.loads((state_dir / 'active_strategy.json').read_text(encoding='utf-8'))
    promoted = json.loads((state_dir / 'promoted_strategy.json').read_text(encoding='utf-8'))
    assert active['stage'] == 'promoted'
    assert promoted['stage'] == 'promoted'
    assert active['params']['threshold_score'] == 68.0
    assert not (state_dir / 'paper_candidate_strategy.json').exists()
