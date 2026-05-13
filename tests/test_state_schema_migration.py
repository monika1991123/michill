import json

from michill_bot.evolution_runtime import default_strategy_state, load_strategy_state, promote_paper_candidate_if_ready


def test_load_strategy_state_migrates_legacy_active_file(tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'active_strategy.json').write_text(json.dumps({
        'score': 0.42,
        'params': {'threshold_score': 65.0, 'min_funding': -0.00025}
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    state = load_strategy_state(state_dir)

    assert state['stage'] == 'promoted'
    assert state['source'] == 'migrated_legacy_active'
    assert state['baseline_score'] == 0.42
    assert state['params']['threshold_score'] == 65.0


def test_load_strategy_state_migrates_legacy_paper_file(tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    (state_dir / 'paper_candidate_strategy.json').write_text(json.dumps({
        'score': 0.31,
        'params': {'threshold_score': 64.0}
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    state = load_strategy_state(state_dir)

    assert state['stage'] == 'paper'
    assert state['source'] == 'migrated_legacy_paper'
    assert state['baseline_score'] == 0.31
    assert state['paper_trade_count'] == 0
    assert state['paper_trade_target'] == 3


def test_load_strategy_state_writes_back_migrated_file(tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    active_path = state_dir / 'active_strategy.json'
    active_path.write_text(json.dumps({
        'score': 0.15,
        'params': {'threshold_score': 66.0}
    }, ensure_ascii=False, indent=2), encoding='utf-8')

    load_strategy_state(state_dir)
    persisted = json.loads(active_path.read_text(encoding='utf-8'))

    assert persisted['stage'] == 'promoted'
    assert persisted['source'] == 'migrated_legacy_active'
    assert persisted['baseline_score'] == 0.15


def test_promote_paper_candidate_preserves_schema_fields(tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    paper_state = {
        'stage': 'paper',
        'score': 0.27,
        'baseline_score': 0.27,
        'paper_trade_count': 2,
        'paper_trade_target': 3,
        'params': default_strategy_state()['params'],
        'source': 'backtest_candidate',
    }

    promoted, event = promote_paper_candidate_if_ready(state_dir, paper_state, entry_count=1)

    assert event['promoted'] is True
    assert promoted['stage'] == 'promoted'
    assert promoted['baseline_score'] == 0.27
    assert promoted['paper_trade_count'] == 3
    assert promoted['source'] == 'paper_promoted'
