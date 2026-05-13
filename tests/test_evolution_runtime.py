from michill_bot.evolution_runtime import (
    build_llm_memory_entry,
    choose_promoted_params,
    compute_paper_metrics,
    select_relevant_llm_memories,
    should_rollback,
)


def test_compute_paper_metrics_from_journal():
    journal = [
        {'realized_pnl': 10.0},
        {'realized_pnl': -5.0},
        {'realized_pnl': 8.0},
    ]
    metrics = compute_paper_metrics(journal)
    assert metrics['trade_count'] == 3
    assert metrics['win_rate'] == 2 / 3
    assert metrics['net_pnl'] == 13.0


def test_choose_promoted_params_requires_improvement_threshold():
    current = {'score': 1.02, 'params': {'min_score': 0.55}}
    candidate = {'score': 1.08, 'params': {'min_score': 0.60}}
    result = choose_promoted_params(current, candidate, min_improvement=0.03)
    assert result['promote'] is True
    assert result['params']['min_score'] == 0.60


def test_should_rollback_when_recent_paper_underperforms():
    promoted_state = {'baseline_score': 1.05}
    recent_metrics = {'score': 0.92}
    result = should_rollback(promoted_state, recent_metrics, rollback_threshold=0.08)
    assert result['rollback'] is True


def test_build_llm_memory_entry_from_exit_row():
    entry = build_llm_memory_entry(
        {
            'timestamp': '2026-05-05T12:00:00Z',
            'ticker': 'AAA',
            'reason': 'stop_loss',
            'entry_price': 1.0,
            'exit_price': 0.92,
            'realized_pnl': -8.0,
            'opened_at': '2026-05-05T10:00:00Z',
            'closed_at': '2026-05-05T12:00:00Z',
            'signal_score': 0.73,
        },
        {'currentStageCode': 'FOLLOWABLE', 'fundingRate': -0.0001, 'oiWindows': {'h1': 8.0, 'h24': 10.0}, 'primaryOpportunityScore': 88.0},
    )

    assert entry['ticker'] == 'AAA'
    assert entry['lesson_type'] == 'avoid'
    assert entry['side_outcome'] == 'loss'
    assert entry['market_snapshot']['stage'] == 'FOLLOWABLE'


def test_select_relevant_llm_memories_prioritizes_candidate_and_loss_memories():
    selected = select_relevant_llm_memories(
        [
            {'timestamp': '2026-05-05T12:00:00Z', 'ticker': 'AAA', 'side_outcome': 'loss', 'lesson_type': 'risk', 'lesson': 'be careful', 'confidence': 0.8, 'exit_reason': 'stop_loss', 'realized_pnl_pct': -8.0},
            {'timestamp': '2026-05-04T12:00:00Z', 'ticker': 'BBB', 'side_outcome': 'win', 'lesson_type': 'prefer', 'lesson': 'good setup', 'confidence': 0.7, 'exit_reason': 'take_profit_2', 'realized_pnl_pct': 14.0},
        ],
        candidates=[{'ticker': 'AAA'}],
        open_positions={},
        limit=2,
    )

    assert selected[0]['ticker'] == 'AAA'
    assert selected[0]['lesson_type'] == 'risk'
