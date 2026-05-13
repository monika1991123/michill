from pathlib import Path
import json

from michill_bot.evolution_runtime import load_jsonl
from michill_bot.runner import collect_llm_decision, run_once


def _build_summary(ticker: str = 'AAA', price: float = 1.0, stage: str = 'FOLLOWABLE', lane_score: float = 85.0):
    return {
        'generatedAt': '2026-05-05T12:00:00Z',
        'earlyRadar': [
            {
                'ticker': ticker,
                'price': price,
                'directionCode': 'LONG',
                'currentStageCode': stage,
                'primaryOpportunityLaneCode': 'CONTRACT_START',
                'primaryOpportunityScore': lane_score,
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


def test_run_once_writes_trade_journal_and_uses_active_strategy(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _build_summary(lane_score=72.0)

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'active_strategy.json').write_text(
        '{\n'
        '  "stage": "promoted",\n'
        '  "score": 0.61,\n'
        '  "params": {\n'
        '    "threshold_score": 65.0,\n'
        '    "min_funding": -0.00025,\n'
        '    "max_funding": 0.0001,\n'
        '    "min_oi_h1": 4.0,\n'
        '    "min_oi_24": 0.0,\n'
        '    "max_oi_24": 45.0,\n'
        '    "min_price_24h": -8.0,\n'
        '    "max_price_24h": 18.0,\n'
        '    "w_lane": 0.28,\n'
        '    "w_oi1h": 0.18,\n'
        '    "w_oi24h": 0.14,\n'
        '    "w_heat": 0.14,\n'
        '    "w_mentions": 0.1,\n'
        '    "w_authors": 0.06,\n'
        '    "w_price": 0.06,\n'
        '    "w_funding": 0.04\n'
        '  }\n'
        '}',
        encoding='utf-8',
    )

    result = run_once(tmp_path)

    journal = load_jsonl(state_dir / 'trade_journal.jsonl')
    assert len(journal) == 1
    assert journal[0]['event_type'] == 'entry'
    assert journal[0]['ticker'] == 'AAA'
    assert journal[0]['strategy_stage'] == 'promoted'
    assert journal[0]['strategy_score'] == 0.61
    assert result['strategy_state']['stage'] == 'promoted'
    assert result['strategy_state']['params']['threshold_score'] == 65.0
    assert journal[0]['notional'] == 200.0
    assert result['entry_notifications'][0].find('风险预算=16.0000U') == -1


def test_run_once_respects_stricter_default_when_no_active_strategy(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _build_summary(lane_score=68.0)

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True})

    result = run_once(tmp_path)

    journal_path = tmp_path / 'state' / 'trade_journal.jsonl'
    assert load_jsonl(journal_path) == []
    assert result['candidate_count'] == 0
    assert result['strategy_state']['stage'] == 'default'


def test_run_once_promotes_paper_candidate_after_trade_threshold(monkeypatch, tmp_path):
    class FakeClient:
        calls = 0

        def summary(self):
            FakeClient.calls += 1
            return _build_summary(ticker=f'T{FakeClient.calls}', lane_score=88.0)

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True})

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'paper_candidate_strategy.json').write_text(
        '{\n'
        '  "stage": "paper",\n'
        '  "paper_trade_target": 2,\n'
        '  "paper_trade_count": 1,\n'
        '  "score": 0.73,\n'
        '  "baseline_score": 0.73,\n'
        '  "params": {\n'
        '    "threshold_score": 65.0,\n'
        '    "min_funding": -0.00025,\n'
        '    "max_funding": 0.0001,\n'
        '    "min_oi_h1": 4.0,\n'
        '    "min_oi_24": 0.0,\n'
        '    "max_oi_24": 45.0,\n'
        '    "min_price_24h": -8.0,\n'
        '    "max_price_24h": 18.0,\n'
        '    "w_lane": 0.28,\n'
        '    "w_oi1h": 0.18,\n'
        '    "w_oi24h": 0.14,\n'
        '    "w_heat": 0.14,\n'
        '    "w_mentions": 0.1,\n'
        '    "w_authors": 0.06,\n'
        '    "w_price": 0.06,\n'
        '    "w_funding": 0.04\n'
        '  }\n'
        '}',
        encoding='utf-8',
    )

    result = run_once(tmp_path)

    active_path = state_dir / 'active_strategy.json'
    promoted_path = state_dir / 'promoted_strategy.json'
    paper_path = state_dir / 'paper_candidate_strategy.json'
    assert active_path.exists()
    assert promoted_path.exists()
    assert not paper_path.exists()
    journal = load_jsonl(state_dir / 'trade_journal.jsonl')
    assert journal[-1]['strategy_stage'] == 'promoted'
    assert result['strategy_state']['stage'] == 'promoted'
    assert result['promotion_event']['promoted'] is True


def test_collect_llm_decision_respects_disabled_mode(monkeypatch, tmp_path):
    monkeypatch.setenv('MICHILL_DECISION_MODE', 'disabled')

    decision = collect_llm_decision(tmp_path, {'generatedAt': '2026-05-05T12:00:00Z'}, [], {}, {'mode': 'paper_active'}, {'stage': 'default'})

    assert decision['enabled'] is False
    assert decision['mode'] == 'disabled'
    assert decision['meta']['reason'] == 'decision_mode_disabled'


def test_run_once_skips_llm_call_on_unchanged_heartbeat(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return {
                'generatedAt': '2026-05-05T12:00:00Z',
                'earlyRadar': [],
            }

    class FailingLLMClient:
        def __init__(self, model_config):
            raise AssertionError('LLM client should not be constructed on unchanged heartbeat')

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
    monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FailingLLMClient)
    monkeypatch.setenv('MICHILL_DECISION_MODE', 'paper_active')

    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'last_summary_state.json').write_text(
        json.dumps({
            'candidate_count': 0,
            'open_positions': [],
            'equity': 5000.0,
            'risk_mode': 'paper_active',
        }, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    (tmp_path / 'config.yaml').write_text(
        'model:\n'
        '  default: gpt-5.4\n'
        '  provider: custom:business\n'
        '  base_url: http://localhost:8080/v1\n',
        encoding='utf-8',
    )

    result = run_once(tmp_path)

    assert result['heartbeat_mode'] is True
    assert result['llm_decision']['enabled'] is False
    assert result['llm_decision']['mode'] == 'paper_active'
    assert result['llm_decision']['meta']['reason'] == 'skipped_heartbeat_no_change'


def test_run_once_uses_rule_based_entries_when_llm_fallbacks_in_paper_active(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _build_summary(lane_score=72.0)

    class FallbackLLMClient:
        def __init__(self, model_config):
            self.model_config = model_config

    class FallbackDecisionEngine:
        def __init__(self, client):
            self.client = client

        def decide(self, summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=None):
            return {
                'actions': [],
                'notes': '',
                'meta': {'fallback': True, 'reason': 'llm_503'},
            }

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
    monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FallbackLLMClient)
    monkeypatch.setattr('michill_bot.runner.DecisionEngine', FallbackDecisionEngine)
    monkeypatch.delenv('MICHILL_DECISION_MODE', raising=False)

    (tmp_path / 'config.yaml').write_text(
        'model:\n'
        '  default: gpt-5.4\n'
        '  provider: custom:business\n'
        '  base_url: http://localhost:8080/v1\n',
        encoding='utf-8',
    )

    result = run_once(tmp_path)

    journal = load_jsonl(tmp_path / 'state' / 'trade_journal.jsonl')
    assert len(journal) == 1
    assert journal[0]['event_type'] == 'entry'
    assert journal[0]['ticker'] == 'AAA'
    assert result['candidate_count'] == 1
    assert result['entry_notifications']
    assert result['llm_decision']['meta']['fallback'] is True


def test_run_once_uses_rule_based_entries_when_llm_fallbacks_in_paper_active(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return _build_summary(lane_score=72.0)

    class FallbackLLMClient:
        def __init__(self, model_config):
            self.model_config = model_config

    class FallbackDecisionEngine:
        def __init__(self, client):
            self.client = client

        def decide(self, summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=None):
            return {
                'actions': [],
                'notes': '',
                'meta': {'fallback': True, 'reason': 'llm_503'},
            }

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
    monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FallbackLLMClient)
    monkeypatch.setattr('michill_bot.runner.DecisionEngine', FallbackDecisionEngine)
    monkeypatch.setenv('MICHILL_DECISION_MODE', 'paper_active')

    (tmp_path / 'config.yaml').write_text(
        'model:\n'
        '  default: gpt-5.4\n'
        '  provider: custom:business\n'
        '  base_url: http://localhost:8080/v1\n',
        encoding='utf-8',
    )

    result = run_once(tmp_path)

    journal = load_jsonl(tmp_path / 'state' / 'trade_journal.jsonl')
    assert len(journal) == 1
    assert journal[0]['event_type'] == 'entry'
    assert journal[0]['ticker'] == 'AAA'
    assert result['candidate_count'] == 1
    assert len(result['entry_notifications']) == 1
    assert result['llm_decision']['meta']['fallback'] is True


def test_run_once_paper_active_executes_only_llm_buy(monkeypatch, tmp_path):
     class FakeClient:
         def summary(self):
             return _build_summary(lane_score=72.0)

     class FakeLLMClient:
         def __init__(self, model_config):
             self.model_config = model_config

     class FakeDecisionEngine:
         def __init__(self, client):
             self.client = client

         def decide(self, summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=None):
             return {
                 'actions': [
                     {
                         'action': 'BUY',
                         'ticker': 'AAA',
                         'confidence': 0.91,
                         'thesis': 'buy the breakout',
                         'invalidation': 'funding spike',
                         'requested_stop_loss_pct': 0.08,
                         'requested_take_profit_pct': 0.20,
                         'holding_horizon': '8h',
                         'risk_note': 'small size',
                         'experiment_tag': 'paper-buy',
                     }
                 ],
                 'notes': 'paper active ok',
                 'meta': {'fallback': False},
             }

     monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
     monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
     monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FakeLLMClient)
     monkeypatch.setattr('michill_bot.runner.DecisionEngine', FakeDecisionEngine)
     monkeypatch.setenv('MICHILL_DECISION_MODE', 'paper_active')

     (tmp_path / 'config.yaml').write_text(
         'model:\n'
         '  default: gpt-5.4\n'
         '  provider: custom:business\n'
         '  base_url: http://localhost:8080/v1\n',
         encoding='utf-8',
     )

     result = run_once(tmp_path)
     journal = load_jsonl(tmp_path / 'state' / 'trade_journal.jsonl')

     assert result['llm_decision']['mode'] == 'paper_active'
     assert len(result['entry_notifications']) == 1
     assert journal[-1]['event_type'] == 'entry'
     assert journal[-1]['ticker'] == 'AAA'


def test_run_once_paper_active_skips_when_llm_declines(monkeypatch, tmp_path):
     class FakeClient:
         def summary(self):
             return _build_summary(lane_score=72.0)

     class FakeLLMClient:
         def __init__(self, model_config):
             self.model_config = model_config

     class FakeDecisionEngine:
         def __init__(self, client):
             self.client = client

         def decide(self, summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=None):
             return {
                 'actions': [
                     {
                         'action': 'SKIP',
                         'ticker': 'AAA',
                         'confidence': 0.95,
                         'thesis': 'not worth it',
                         'invalidation': 'none',
                         'requested_stop_loss_pct': 0.08,
                         'requested_take_profit_pct': 0.20,
                         'holding_horizon': '8h',
                         'risk_note': 'do nothing',
                         'experiment_tag': 'paper-skip',
                     }
                 ],
                 'notes': 'skip it',
                 'meta': {'fallback': False},
             }

     monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
     monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
     monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FakeLLMClient)
     monkeypatch.setattr('michill_bot.runner.DecisionEngine', FakeDecisionEngine)
     monkeypatch.setenv('MICHILL_DECISION_MODE', 'paper_active')

     (tmp_path / 'config.yaml').write_text(
         'model:\n'
         '  default: gpt-5.4\n'
         '  provider: custom:business\n'
         '  base_url: http://localhost:8080/v1\n',
         encoding='utf-8',
     )

     result = run_once(tmp_path)

     assert result['candidate_count'] == 1
     assert result['entry_notifications'] == []
     assert load_jsonl(tmp_path / 'state' / 'trade_journal.jsonl') == []


def test_run_once_paper_active_executes_llm_sell_on_existing_position(monkeypatch, tmp_path):
     class FakeClient:
         def summary(self):
             return _build_summary(lane_score=72.0)

     class FakeLLMClient:
         def __init__(self, model_config):
             self.model_config = model_config

     class FakeDecisionEngine:
         def __init__(self, client):
             self.client = client

         def decide(self, summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=None):
             return {
                 'actions': [
                     {
                         'action': 'SELL',
                         'ticker': 'AAA',
                         'confidence': 0.88,
                         'thesis': 'take risk off',
                         'invalidation': 'reclaim highs',
                         'requested_stop_loss_pct': 0.08,
                         'requested_take_profit_pct': 0.20,
                         'holding_horizon': '1h',
                         'risk_note': 'exit now',
                         'experiment_tag': 'paper-sell',
                     }
                 ],
                 'notes': 'sell it',
                 'meta': {'fallback': False},
             }

     monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
     monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True, 'text': text})
     monkeypatch.setattr('michill_bot.runner.OpenAICompatibleLLMClient', FakeLLMClient)
     monkeypatch.setattr('michill_bot.runner.DecisionEngine', FakeDecisionEngine)
     monkeypatch.setenv('MICHILL_DECISION_MODE', 'paper_active')

     state_dir = tmp_path / 'state'
     state_dir.mkdir()
     (state_dir / 'paper_ledger.json').write_text(json.dumps({
         'initial_equity': 5000.0,
         'cash': 4800.0,
         'equity': 5000.0,
         'peak_equity': 5000.0,
         'daily_baseline_equity': 5000.0,
         'daily_baseline_date': '2026-05-05',
         'open_positions': {
             'AAA': {
                 'ticker': 'AAA',
                 'entry_price': 1.0,
                 'qty': 200.0,
                 'notional': 200.0,
                 'stop_price': 0.92,
                 'signal_score': 0.8,
                 'opened_at': '2026-05-05T10:00:00Z',
                 'tp1_hit': False
             }
         },
         'closed_positions': [],
         'events': [],
         'cooldowns': {},
         'loss_streak': 0,
         'mode': 'paper_active'
     }, ensure_ascii=False, indent=2), encoding='utf-8')

     (tmp_path / 'config.yaml').write_text(
         'model:\n'
         '  default: gpt-5.4\n'
         '  provider: custom:business\n'
         '  base_url: http://localhost:8080/v1\n',
         encoding='utf-8',
     )

     result = run_once(tmp_path)
     ledger = json.loads((state_dir / 'paper_ledger.json').read_text(encoding='utf-8'))
     journal = load_jsonl(state_dir / 'trade_journal.jsonl')
     memories = load_jsonl(state_dir / 'llm_memory.jsonl')

     assert result['exit_notifications']
     assert ledger['open_positions'] == {}
     assert journal[-1]['event_type'] == 'exit'
     assert journal[-1]['ticker'] == 'AAA'
     assert memories[-1]['ticker'] == 'AAA'
     assert memories[-1]['lesson_type'] == 'risk'


def test_run_once_uses_entry_window_when_early_radar_is_empty(monkeypatch, tmp_path):
    class FakeClient:
        def summary(self):
            return {
                'generatedAt': '2026-05-05T12:00:00Z',
                'earlyRadar': [],
                'entryWindow': [
                    {
                        'ticker': 'ACE',
                        'price': 1.0,
                        'directionCode': 'LONG',
                        'currentStageCode': 'SETUP',
                        'stageCode': 'SETUP',
                        'primaryOpportunityLaneCode': 'ACCUMULATION',
                        'opportunityStructureCode': 'BASE_BREAKOUT',
                        'primaryOpportunityScore': 88.0,
                        'fundingRate': -0.0001,
                        'oiWindows': {'h1': 6.0, 'h24': 10.0},
                        'priceChangePercent': 6.0,
                        'heatScore': 1200.0,
                        'mentions': 10,
                        'uniqueAuthors': 6,
                        'volume24h': 20000000.0,
                        'oiChange24h': 12.0,
                        'opportunityLanes': {
                            'lanes': [
                                {'code': 'ACCUMULATION', 'score': 100},
                                {'code': 'CONTRACT_START', 'score': 97},
                            ]
                        },
                    }
                ],
            }

    monkeypatch.setattr('michill_bot.runner.MichillClient', FakeClient)
    monkeypatch.setattr('michill_bot.runner.send_telegram_message', lambda text: {'ok': True})
    monkeypatch.delenv('MICHILL_DECISION_MODE', raising=False)

    result = run_once(tmp_path)

    assert result['candidate_count'] == 1
