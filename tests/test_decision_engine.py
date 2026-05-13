from pathlib import Path

from michill_bot.config import load_config
from michill_bot.decision_engine import DecisionEngine, build_decision_context


class FakeLLMClient:
    def __init__(self, content: str, raw: dict | None = None):
        self.content = content
        self.raw = raw or {'id': 'resp_1'}

    def chat(self, messages):
        class Response:
            def __init__(self, content, raw):
                self.content = content
                self.raw = raw

        return Response(self.content, self.raw)


def test_load_config_reads_simple_yaml(tmp_path: Path):
    config_path = tmp_path / 'config.yaml'
    config_path.write_text(
        'model:\n'
        '  default: gpt-5.4\n'
        '  provider: custom:business\n'
        '  base_url: http://localhost:8080/v1\n'
        '  timeout_seconds: 15\n',
        encoding='utf-8',
    )

    config = load_config(config_path)

    assert config.model.default == 'gpt-5.4'
    assert config.model.provider == 'custom:business'
    assert config.model.base_url == 'http://localhost:8080/v1'
    assert config.model.timeout_seconds == 15


def test_build_decision_context_trims_candidates():
    context = build_decision_context(
        summary={'generatedAt': '2026-05-05T12:00:00Z'},
        candidates=[{'ticker': f'T{i}', 'price': 1.0, 'currentStageCode': 'FOLLOWABLE', 'primaryOpportunityScore': 80.0, 'botScore': 0.7, 'fundingRate': -0.0001, 'oiWindows': {'h1': 6.0, 'h24': 10.0}} for i in range(7)],
        open_positions={},
        risk_guard={'mode': 'paper_active'},
        strategy_state={'stage': 'default'},
    )

    assert context['candidate_count'] == 7
    assert len(context['candidates']) == 5
    assert context['candidates'][0]['ticker'] == 'T0'


def test_build_decision_context_includes_compact_llm_memories():
    context = build_decision_context(
        summary={'generatedAt': '2026-05-05T12:00:00Z'},
        candidates=[],
        open_positions={},
        risk_guard={'mode': 'paper_active'},
        strategy_state={'stage': 'default'},
        llm_memories=[
            {'ticker': 'AAA', 'lesson_type': 'avoid', 'lesson': 'avoid weak follow-through', 'confidence': 0.84, 'exit_reason': 'stop_loss', 'realized_pnl_pct': -8.0},
            {'ticker': 'BBB', 'lesson_type': 'prefer', 'lesson': 'prefer strong continuation', 'confidence': 0.76, 'exit_reason': 'take_profit_2', 'realized_pnl_pct': 14.2},
        ],
    )

    assert len(context['llm_memories']) == 2
    assert context['llm_memories'][0]['ticker'] == 'AAA'
    assert context['llm_memories'][0]['lesson_type'] == 'avoid'


def test_decision_engine_returns_fallback_on_invalid_json():
    engine = DecisionEngine(FakeLLMClient('not-json'))

    result = engine.decide(
        summary={'generatedAt': '2026-05-05T12:00:00Z'},
        candidates=[],
        open_positions={},
        risk_guard={'mode': 'paper_active'},
        strategy_state={'stage': 'default'},
    )

    assert result['meta']['fallback'] is True
    assert 'valid JSON' in result['meta']['reason']


def test_decision_engine_returns_normalized_actions_on_valid_payload():
    engine = DecisionEngine(FakeLLMClient('{"actions":[{"action":"buy","ticker":"AAA","confidence":0.81,"thesis":"momentum","invalidation":"funding spike","requested_stop_loss_pct":0.08,"requested_take_profit_pct":0.2,"holding_horizon":"8h","risk_note":"small size","experiment_tag":"exp-1"}],"notes":"ok"}'))

    result = engine.decide(
        summary={'generatedAt': '2026-05-05T12:00:00Z'},
        candidates=[{'ticker': 'AAA'}],
        open_positions={},
        risk_guard={'mode': 'paper_active'},
        strategy_state={'stage': 'default'},
    )

    assert result['meta']['fallback'] is False
    assert result['actions'][0]['action'] == 'BUY'
    assert result['actions'][0]['ticker'] == 'AAA'
    assert result['notes'] == 'ok'
