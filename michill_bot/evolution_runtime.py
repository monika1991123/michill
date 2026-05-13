import json
from dataclasses import asdict
from datetime import timezone
from pathlib import Path
from statistics import mean

from .strategy import StrategyParams
from .ledger import parse_iso


DEFAULT_PAPER_TRADE_TARGET = 3


def _safe_float(value, default=0.0):
    try:
        if value is None or value == '':
            return default
        return float(value)
    except Exception:
        return default


def _lesson_from_exit(reason: str, realized_pnl: float, holding_hours: float, stage: str):
    if realized_pnl < 0 and reason == 'stop_loss':
        return 'avoid', f'若阶段 {stage or "unknown"} 的仓位触发止损，避免在相同信号质量下继续放大风险。', 0.84
    if realized_pnl < 0 and reason in {'stale_signal', 'timeout'}:
        return 'risk', f'若阶段 {stage or "unknown"} 的信号在 {holding_hours:.1f}h 内失效或拖延，降低同类 setup 优先级。', 0.78
    if realized_pnl > 0 and reason in {'take_profit_1', 'take_profit_2'}:
        return 'prefer', f'当阶段 {stage or "unknown"} 的动量延续并命中止盈时，可继续优先同类 setup。', 0.76
    if reason in {'llm_sell', 'llm_reduce'}:
        return 'risk', '当主观减仓或卖出后风险继续扩散时，优先尊重 invalidation 而不是硬扛。', 0.72
    if realized_pnl > 0:
        return 'prefer', '近期同类退出取得正收益，可保留相似 setup 的观察优先级。', 0.68
    if realized_pnl < 0:
        return 'avoid', '近期相似交易导致亏损，优先减少重复犯错而不是追加试错。', 0.68
    return 'risk', '近期相似交易没有形成优势，维持谨慎和更高确认门槛。', 0.6


def build_llm_memory_entry(exit_row: dict, market_item: dict | None = None):
    realized_pnl = _safe_float(exit_row.get('realized_pnl'))
    entry_price = _safe_float(exit_row.get('entry_price'))
    exit_price = _safe_float(exit_row.get('exit_price'))
    opened_at = exit_row.get('opened_at')
    closed_at = exit_row.get('closed_at') or exit_row.get('timestamp')
    holding_hours = 0.0
    if opened_at and closed_at:
        holding_hours = max((parse_iso(closed_at) - parse_iso(opened_at)).total_seconds() / 3600.0, 0.0)
    realized_pnl_pct = ((exit_price / entry_price) - 1.0) * 100 if entry_price > 0 and exit_price > 0 else 0.0
    stage = (market_item or {}).get('currentStageCode') or (market_item or {}).get('stageCode') or exit_row.get('market_stage') or ''
    lesson_type, lesson, confidence = _lesson_from_exit(str(exit_row.get('reason', '')), realized_pnl, holding_hours, stage)
    outcome = 'win' if realized_pnl > 0 else 'loss' if realized_pnl < 0 else 'flat'
    return {
        'timestamp': closed_at,
        'ticker': exit_row.get('ticker'),
        'side_outcome': outcome,
        'realized_pnl': realized_pnl,
        'realized_pnl_pct': round(realized_pnl_pct, 4),
        'holding_hours': round(holding_hours, 4),
        'exit_reason': exit_row.get('reason', ''),
        'entry_signal_score': _safe_float(exit_row.get('bot_score', exit_row.get('signal_score'))),
        'lesson': lesson,
        'lesson_type': lesson_type,
        'confidence': confidence,
        'market_snapshot': {
            'stage': stage,
            'funding_rate': (market_item or {}).get('fundingRate', exit_row.get('funding_rate')),
            'oi_h1': ((market_item or {}).get('oiWindows') or {}).get('h1', exit_row.get('oi_h1')),
            'oi_h24': ((market_item or {}).get('oiWindows') or {}).get('h24', exit_row.get('oi_h24')),
            'lane_score': (market_item or {}).get('primaryOpportunityScore', exit_row.get('lane_score')),
        },
    }


def select_relevant_llm_memories(memory_rows: list[dict], candidates: list[dict], open_positions: dict, limit: int = 5):
    candidate_tickers = {item.get('ticker') for item in candidates if item.get('ticker')}
    held_tickers = set(open_positions.keys())
    scored = []
    for row in memory_rows:
        ticker = row.get('ticker')
        score = 0
        if ticker in candidate_tickers:
            score += 4
        if ticker in held_tickers:
            score += 3
        if row.get('side_outcome') == 'loss':
            score += 2
        if row.get('lesson_type') == 'risk':
            score += 1
        timestamp = row.get('timestamp') or ''
        scored.append((score, timestamp, row))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    selected = []
    for score, _, row in scored:
        if score <= 0 and len(selected) >= limit:
            continue
        selected.append({
            'ticker': row.get('ticker'),
            'lesson_type': row.get('lesson_type'),
            'lesson': row.get('lesson'),
            'confidence': row.get('confidence'),
            'exit_reason': row.get('exit_reason'),
            'realized_pnl_pct': row.get('realized_pnl_pct'),
        })
        if len(selected) >= limit:
            break
    return selected


def compute_paper_metrics(journal: list[dict]):
    realized = [float(x.get('realized_pnl', 0.0)) for x in journal]
    trade_count = len(realized)
    wins = [x for x in realized if x > 0]
    losses = [x for x in realized if x < 0]
    return {
        'trade_count': trade_count,
        'win_rate': (len(wins) / trade_count) if trade_count else 0.0,
        'net_pnl': sum(realized),
        'avg_pnl': mean(realized) if realized else 0.0,
        'score': ((sum(realized) / max(trade_count, 1)) / 10.0 + (len(wins) / max(trade_count, 1))) if trade_count else 0.0,
        'loss_count': len(losses),
    }


def choose_promoted_params(current: dict, candidate: dict, min_improvement: float = 0.03):
    current_score = float(current.get('score', 0.0))
    candidate_score = float(candidate.get('score', 0.0))
    improve = candidate_score - current_score
    promote = improve >= min_improvement
    return {
        'promote': promote,
        'improvement': improve,
        'params': candidate.get('params') if promote else current.get('params'),
        'score': candidate_score if promote else current_score,
    }


def should_rollback(promoted_state: dict, recent_metrics: dict, rollback_threshold: float = 0.08):
    baseline = float(promoted_state.get('baseline_score', 0.0))
    recent = float(recent_metrics.get('score', 0.0))
    if baseline <= 0:
        return {'rollback': False, 'degradation': 0.0}
    degradation = (baseline - recent) / baseline
    return {'rollback': degradation >= rollback_threshold, 'degradation': degradation}


def append_jsonl(path: Path, row: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def load_jsonl(path: Path):
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def load_llm_memories(path: Path):
    rows = load_jsonl(path)
    rows.sort(key=lambda row: row.get('timestamp', ''), reverse=True)
    return rows


def params_from_dict(data: dict | None):
    base = asdict(StrategyParams())
    if not data:
        return StrategyParams(**base)
    for key, value in data.items():
        if key in base:
            base[key] = value
    return StrategyParams(**base)


def default_strategy_state():
    params = StrategyParams()
    return {
        'stage': 'default',
        'score': 0.0,
        'baseline_score': 0.0,
        'params': asdict(params),
        'source': 'default_params',
    }


def normalize_strategy_state(state: dict | None, stage: str, source_hint: str):
    if not state:
        normalized = default_strategy_state()
        normalized['stage'] = stage
        normalized['source'] = source_hint
        return normalized
    score = float(state.get('score', 0.0))
    params = asdict(params_from_dict(state.get('params')))
    normalized = {
        'stage': state.get('stage', stage),
        'score': score,
        'baseline_score': float(state.get('baseline_score', score)),
        'params': params,
        'source': state.get('source', source_hint),
    }
    if normalized['stage'] == 'paper':
        normalized['paper_trade_count'] = int(state.get('paper_trade_count', 0))
        normalized['paper_trade_target'] = int(state.get('paper_trade_target', DEFAULT_PAPER_TRADE_TARGET))
    return normalized


def load_strategy_state(state_dir: Path):
    state_dir = Path(state_dir)
    active_path = state_dir / 'active_strategy.json'
    paper_path = state_dir / 'paper_candidate_strategy.json'
    if active_path.exists():
        raw = json.loads(active_path.read_text(encoding='utf-8'))
        state = normalize_strategy_state(raw, stage='promoted', source_hint='migrated_legacy_active')
        active_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        return state
    if paper_path.exists():
        raw = json.loads(paper_path.read_text(encoding='utf-8'))
        state = normalize_strategy_state(raw, stage='paper', source_hint='migrated_legacy_paper')
        paper_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        return state
    return default_strategy_state()


def promote_paper_candidate_if_ready(state_dir: Path, strategy_state: dict, entry_count: int):
    state_dir = Path(state_dir)
    strategy_state = normalize_strategy_state(strategy_state, stage='paper', source_hint='backtest_candidate')
    if strategy_state.get('stage') != 'paper':
        return strategy_state, {'promoted': False, 'reason': 'not_paper_candidate'}
    updated = dict(strategy_state)
    updated['paper_trade_count'] = int(updated.get('paper_trade_count', 0)) + int(entry_count)
    paper_target = int(updated.get('paper_trade_target', DEFAULT_PAPER_TRADE_TARGET))
    paper_path = state_dir / 'paper_candidate_strategy.json'
    active_path = state_dir / 'active_strategy.json'
    promoted_path = state_dir / 'promoted_strategy.json'
    if updated['paper_trade_count'] >= paper_target:
        promoted = dict(updated)
        promoted['stage'] = 'promoted'
        promoted['source'] = 'paper_promoted'
        active_path.write_text(json.dumps(promoted, ensure_ascii=False, indent=2), encoding='utf-8')
        promoted_path.write_text(json.dumps(promoted, ensure_ascii=False, indent=2), encoding='utf-8')
        if paper_path.exists():
            paper_path.unlink()
        return promoted, {'promoted': True, 'paper_trade_count': updated['paper_trade_count'], 'paper_trade_target': paper_target}
    paper_path.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding='utf-8')
    return updated, {'promoted': False, 'paper_trade_count': updated['paper_trade_count'], 'paper_trade_target': paper_target}


def build_journal_row(event_type: str, generated_at: str, ticker: str, strategy_state: dict, payload: dict):
    row = {
        'timestamp': generated_at,
        'event_type': event_type,
        'ticker': ticker,
        'strategy_stage': strategy_state.get('stage', 'default'),
        'strategy_score': float(strategy_state.get('score', 0.0)),
    }
    row.update(payload)
    return row
