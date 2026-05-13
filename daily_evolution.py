import json
from pathlib import Path

from michill_bot.backtest import evolve
from michill_bot.client import MichillClient
from michill_bot.evolution_runtime import (
    append_jsonl,
    choose_promoted_params,
    compute_paper_metrics,
    default_strategy_state,
    load_jsonl,
    load_strategy_state,
    normalize_strategy_state,
    promote_paper_candidate_if_ready,
    should_rollback,
)


PAPER_TRADE_TARGET = 3
MIN_BACKTEST_IMPROVEMENT = 0.03
ROLLBACK_THRESHOLD = 0.08


def main(workdir='.'):
    base = Path(workdir).resolve()
    artifacts = base / 'artifacts'
    state = base / 'state'
    artifacts.mkdir(exist_ok=True)
    state.mkdir(exist_ok=True)

    client = MichillClient()
    summary = client.summary()
    ranked = evolve(summary)
    best = ranked[0]

    current_path = state / 'active_strategy.json'
    promoted_path = state / 'promoted_strategy.json'
    paper_path = state / 'paper_candidate_strategy.json'
    journal_path = state / 'trade_journal.jsonl'
    memory_path = state / 'strategy_memory.jsonl'

    current = load_strategy_state(state)
    if current.get('stage') == 'paper':
        current = default_strategy_state()
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding='utf-8')

    candidate = {'score': best['objective'], 'params': best['params']}
    paper_candidate = normalize_strategy_state(json.loads(paper_path.read_text(encoding='utf-8')), stage='paper', source_hint='migrated_legacy_paper') if paper_path.exists() else None
    if paper_candidate and paper_path.exists():
        paper_path.write_text(json.dumps(paper_candidate, ensure_ascii=False, indent=2), encoding='utf-8')

    if paper_candidate is None:
        paper_decision = choose_promoted_params(current, candidate, min_improvement=MIN_BACKTEST_IMPROVEMENT)
        if paper_decision['promote']:
            paper_candidate = {
                'stage': 'paper',
                'score': candidate['score'],
                'baseline_score': candidate['score'],
                'paper_trade_count': 0,
                'paper_trade_target': PAPER_TRADE_TARGET,
                'params': candidate['params'],
                'source': 'backtest_candidate',
            }
            paper_path.write_text(json.dumps(paper_candidate, ensure_ascii=False, indent=2), encoding='utf-8')
            append_jsonl(memory_path, {'type': 'paper_candidate', 'score': candidate['score'], 'params': candidate['params']})
    else:
        if candidate['score'] > float(paper_candidate.get('score', 0.0)) + MIN_BACKTEST_IMPROVEMENT:
            paper_candidate = {
                'stage': 'paper',
                'score': candidate['score'],
                'baseline_score': candidate['score'],
                'paper_trade_count': 0,
                'paper_trade_target': PAPER_TRADE_TARGET,
                'params': candidate['params'],
                'source': 'backtest_candidate_refresh',
            }
            paper_path.write_text(json.dumps(paper_candidate, ensure_ascii=False, indent=2), encoding='utf-8')
            append_jsonl(memory_path, {'type': 'paper_candidate_refresh', 'score': candidate['score'], 'params': candidate['params']})

    journal = load_jsonl(journal_path)
    paper_metrics = compute_paper_metrics([row for row in journal[-20:] if row.get('event_type') == 'exit'])

    promotion_event = {'promoted': False, 'reason': 'no_paper_candidate'}
    active_state = current
    if paper_candidate:
        active_state, promotion_event = promote_paper_candidate_if_ready(state, paper_candidate, entry_count=0)
        if promotion_event['promoted']:
            append_jsonl(memory_path, {'type': 'promote', 'score': active_state['score'], 'params': active_state['params']})
        else:
            active_state = current

    rollback = should_rollback(active_state, paper_metrics, rollback_threshold=ROLLBACK_THRESHOLD)
    if rollback['rollback'] and active_state.get('stage') == 'promoted' and promoted_path.exists() and paper_metrics.get('trade_count', 0) > 0:
        rollback_state = current if current.get('stage') == 'promoted' else default_strategy_state()
        current_path.write_text(json.dumps(rollback_state, ensure_ascii=False, indent=2), encoding='utf-8')
        append_jsonl(memory_path, {'type': 'rollback', 'degradation': rollback['degradation'], 'params': rollback_state['params']})
        active_state = rollback_state

    report = {
        'best_backtest': best,
        'paper_candidate_state': json.loads(paper_path.read_text(encoding='utf-8')) if paper_path.exists() else None,
        'paper_metrics': paper_metrics,
        'promotion_event': promotion_event,
        'rollback': rollback,
        'active_state': json.loads(current_path.read_text(encoding='utf-8')),
    }
    (artifacts / 'daily_evolution_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print((artifacts / 'daily_evolution_report.json').resolve())
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
