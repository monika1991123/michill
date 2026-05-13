import os
import json
from datetime import datetime, timezone
from pathlib import Path

from .client import MichillClient
from .config import load_config
from .decision_engine import DecisionEngine
from .evolution_runtime import (
    append_jsonl,
    build_journal_row,
    build_llm_memory_entry,
    load_llm_memories,
    load_strategy_state,
    params_from_dict,
    promote_paper_candidate_if_ready,
    select_relevant_llm_memories,
)
from .ledger import PaperLedger, parse_iso
from .llm_client import OpenAICompatibleLLMClient
from .notify import send_telegram_message
from .risk_guard import (
    apply_daily_loss_limit as base_apply_daily_loss_limit,
    build_account_risk_state,
    can_open_new_position,
    evaluate_risk_guard,
)
from .simulator import PaperAccount
from .strategy import StrategyParams, is_candidate, rank_score

RISK_TEXT = [
    '买入逻辑：仅从早期热门候选中选择通过筛选的标的；要求信号阶段有效、评分靠前、且不在持仓/冷却名单内。',
    '仓位逻辑：模拟本金 5000U，单笔风险预算 10% 权益，单标的最大名义仓位 200U，最大并发持仓 20。',
    '卖出逻辑：先检查止损/止盈/超时/信号失效，再决定是否允许新开仓。',
    '止损规则：价格 <= 止损价 时全平。默认止损价 = 开仓价 * 0.92。',
    '止盈一档：价格 >= 开仓价 * 1.12 时减半仓，并标记 tp1_hit=true。',
    '止盈二档：价格 >= 开仓价 * 1.25 时剩余仓位全平。',
    '失效退出：信号阶段变为 AVOID 或 layerCode=RISK 时强制平仓。',
    '超时退出：持仓超过 24 小时仍未完成退出则超时平仓。',
    '冷却规则：平仓后进入 6 小时冷却，冷却期内禁止同 ticker 重复进场。',
]


def utc_now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _safe_float(value, default=0.0):
    try:
        if value is None or value == '':
            return default
        return float(value)
    except Exception:
        return default


def _format_num(value, digits=4):
    return f'{_safe_float(value):.{digits}f}'


def _compute_score_breakdown(item: dict):
    score = _safe_float(item.get('botScore'))
    if score <= 0:
        return {'stage': 0.0, 'volume': 0.0, 'oi': 0.0, 'funding': 0.0}
    price_change = min(max(_safe_float(item.get('priceChange24h')) / 100.0, 0.0), 1.0)
    volume_factor = min(_safe_float(item.get('volume24h')) / 10000000.0, 1.0)
    oi_factor = min(max(_safe_float(item.get('oiChange24h')) / 50.0, 0.0), 1.0)
    funding_factor = 1.0 - min(abs(_safe_float(item.get('fundingRate'))) / 0.01, 1.0)
    stage_factor = 1.0 if (item.get('currentStageCode') or item.get('stageCode')) == 'CONTRACT_START' else 0.5
    raw = {
        'stage': 0.28 * stage_factor,
        'volume': 0.30 * volume_factor,
        'oi': 0.24 * oi_factor,
        'funding': 0.18 * funding_factor,
    }
    raw_sum = sum(raw.values()) or 1.0
    scale = score / raw_sum
    return {k: round(v * scale, 4) for k, v in raw.items()}


def _format_breakdown(breakdown: dict):
    return ', '.join(f'{k}={v:.4f}' for k, v in breakdown.items())


def _decision_mode():
    return os.getenv('MICHILL_DECISION_MODE', 'shadow').strip().lower() or 'shadow'


def _extract_market_price(payload: dict | None, allow_generic_price: bool = True):
    if not isinstance(payload, dict):
        return None
    current = payload.get('current') or {}
    market = payload.get('market') or {}
    current_market = current.get('market') or {}
    values = [
        payload.get('currentPrice'),
        payload.get('markPrice'),
        market.get('markPrice'),
        current.get('currentPrice'),
        current_market.get('markPrice'),
    ]
    if allow_generic_price:
        values.extend([
            payload.get('price'),
            current.get('price'),
        ])
    for value in values:
        price = _safe_float(value)
        if price > 0:
            return price
    return None


def _collect_summary_market_state(node, latest_prices: dict, market_by_ticker: dict, inherited_ticker: str = ''):
    if isinstance(node, dict):
        explicit_ticker = str(node.get('ticker', '')).strip()
        ticker = explicit_ticker or inherited_ticker
        if ticker:
            price = _extract_market_price(node, allow_generic_price=bool(explicit_ticker))
            if price is not None:
                latest_prices[ticker] = price
                if explicit_ticker or ticker not in market_by_ticker:
                    market_by_ticker[ticker] = node
            elif explicit_ticker and ticker not in market_by_ticker:
                market_by_ticker[ticker] = node
        for value in node.values():
            _collect_summary_market_state(value, latest_prices, market_by_ticker, ticker)
        return
    if isinstance(node, list):
        for item in node:
            _collect_summary_market_state(item, latest_prices, market_by_ticker, inherited_ticker)


def _build_market_price_state(client: MichillClient, summary: dict, open_positions: dict):
    latest_prices = {}
    market_by_ticker = {}
    price_statuses = {}
    _collect_summary_market_state(summary, latest_prices, market_by_ticker)
    for ticker in latest_prices:
        price_statuses[ticker] = 'live_summary'
    for ticker, pos in open_positions.items():
        if price_statuses.get(ticker) == 'live_summary':
            continue
        search_result = {}
        try:
            search_result = client.ticker_search(ticker)
        except Exception:
            search_result = {}
        search_prices = {}
        search_market_by_ticker = {}
        _collect_summary_market_state(search_result, search_prices, search_market_by_ticker, ticker)
        price = _safe_float(search_prices.get(ticker))
        if price <= 0:
            price = _extract_market_price(search_result)
        if _safe_float(price) > 0:
            latest_prices[ticker] = price
            price_statuses[ticker] = 'live_search'
            if ticker not in market_by_ticker:
                market_by_ticker[ticker] = search_market_by_ticker.get(ticker) or (search_result if isinstance(search_result, dict) else {'ticker': ticker, 'price': price})
            continue
        fallback_price = _safe_float(pos.get('last_price'))
        if fallback_price > 0:
            latest_prices[ticker] = fallback_price
            previous_status = str(pos.get('price_status', '')).strip() or 'stale_last'
            if previous_status not in {'stale_last', 'entry_snapshot'}:
                previous_status = 'entry_snapshot' if abs(fallback_price - _safe_float(pos.get('entry_price'))) <= max(abs(_safe_float(pos.get('entry_price'))) * 1e-9, 1e-12) else 'stale_last'
            price_statuses[ticker] = previous_status
            if ticker not in market_by_ticker:
                market_by_ticker[ticker] = {'ticker': ticker, 'price': fallback_price}
            continue
        price_statuses[ticker] = 'missing'
    return latest_prices, market_by_ticker, price_statuses


def _is_live_price_status(status: str):
    return status in {'live_summary', 'live_search'}


def _resolve_position_price(ticker: str, pos: dict, latest_prices: dict, price_statuses: dict):
    status = str(price_statuses.get(ticker, '')).strip() or 'missing'
    live_price = _safe_float(latest_prices.get(ticker))
    if live_price > 0:
        return live_price, status
    fallback_price = _safe_float(pos.get('last_price'))
    if fallback_price > 0:
        fallback_status = status if status in {'stale_last', 'entry_snapshot'} else 'stale_last'
        return fallback_price, fallback_status
    entry_price = _safe_float(pos.get('entry_price'))
    if entry_price > 0:
        return entry_price, 'entry_snapshot'
    return 0.0, 'missing'


def _format_price_status(status: str):
    labels = {
        'live_summary': '实时',
        'live_search': '实时',
        'stale_last': '陈旧',
        'entry_snapshot': '开仓快照',
        'missing': '缺失',
    }
    return labels.get(status, status or '未知')


def _format_position_price(pos: dict):
    status = str(pos.get('price_status', '')).strip()
    if status == 'missing':
        return '不可用'
    price_text = _format_num(pos.get('last_price'), 6)
    if status in {'stale_last', 'entry_snapshot'}:
        return f'{price_text}({_format_price_status(status)})'
    return price_text


def collect_llm_decision(base_dir: Path, summary: dict, candidates: list[dict], open_positions: dict, risk_guard: dict, strategy_state: dict, llm_memories: list[dict] | None = None):
    mode = _decision_mode()
    config_path = Path(base_dir) / 'config.yaml'
    if mode == 'disabled':
        return {
            'enabled': False,
            'mode': 'disabled',
            'actions': [],
            'notes': '',
            'meta': {'fallback': True, 'reason': 'decision_mode_disabled'},
        }
    if not config_path.exists():
        return {
            'enabled': False,
            'mode': 'disabled',
            'actions': [],
            'notes': '',
            'meta': {'fallback': True, 'reason': 'missing_config'},
        }
    if mode not in {'shadow', 'paper_active'}:
        return {
            'enabled': False,
            'mode': mode,
            'actions': [],
            'notes': '',
            'meta': {'fallback': True, 'reason': 'unsupported_decision_mode'},
        }
    try:
        app_config = load_config(config_path)
        client = OpenAICompatibleLLMClient(app_config.model)
        engine = DecisionEngine(client)
        decision = engine.decide(summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=llm_memories)
        decision['enabled'] = True
        decision['mode'] = mode
        return decision
    except Exception as exc:
        return {
            'enabled': True,
            'mode': mode,
            'actions': [],
            'notes': '',
            'meta': {'fallback': True, 'reason': str(exc)},
        }


def apply_llm_position_actions(ledger: PaperLedger, llm_decision: dict, market_by_ticker: dict, latest_prices: dict, price_statuses: dict, now_iso: str, cooldown_hours: int = 6, min_confidence: float = 0.6):
    notifications = []
    journal_rows = []
    for action in llm_decision.get('actions', []):
        action_name = str(action.get('action', '')).upper()
        ticker = action.get('ticker')
        confidence = _safe_float(action.get('confidence'))
        if action_name not in {'SELL', 'REDUCE'} or confidence < min_confidence or ticker not in ledger.open_positions:
            continue
        pos = ledger.open_positions.get(ticker)
        if not pos:
            continue
        market = market_by_ticker.get(ticker, {})
        price, price_status = _resolve_position_price(ticker, pos, latest_prices, price_statuses)
        if price <= 0 or not _is_live_price_status(price_status):
            continue
        qty_to_close = pos['qty'] if action_name == 'SELL' else pos['qty'] / 2
        reason = 'llm_sell' if action_name == 'SELL' else 'llm_reduce'
        notifications.append(format_exit_notification(ticker, reason, price, pos))
        ledger.reduce_position(ticker, price, qty_to_close, reason, now_iso)
        if action_name == 'SELL':
            ledger.set_cooldown(ticker, now_iso, cooldown_hours)
        journal_rows.append({
            'ticker': ticker,
            'reason': reason,
            'entry_price': _safe_float(pos.get('entry_price')),
            'exit_price': price,
            'qty': qty_to_close,
            'realized_pnl': (price - _safe_float(pos.get('entry_price'))) * qty_to_close,
            'opened_at': pos.get('opened_at'),
            'closed_at': now_iso,
            'signal_score': pos.get('signal_score'),
            'bot_score': pos.get('bot_score', pos.get('signal_score')),
            'market_stage': market.get('currentStageCode') or market.get('stageCode'),
            'funding_rate': market.get('fundingRate'),
            'oi_h1': ((market.get('oiWindows') or market.get('oi') or {}) or {}).get('h1'),
            'oi_h24': ((market.get('oiWindows') or market.get('oi') or {}) or {}).get('h24'),
            'lane_score': market.get('primaryOpportunityScore', pos.get('lane_score')),
        })
    return notifications, journal_rows


def select_llm_entries(picks: list[dict], llm_decision: dict, min_confidence: float = 0.6):
    allowed = {}
    for action in llm_decision.get('actions', []):
        if str(action.get('action', '')).upper() != 'BUY':
            continue
        confidence = _safe_float(action.get('confidence'))
        if confidence < min_confidence:
            continue
        ticker = str(action.get('ticker', '')).strip()
        if ticker:
            allowed[ticker] = action
    selected = []
    for item in picks:
        if item.get('ticker') in allowed:
            selected.append(item)
    return selected


def apply_daily_loss_limit(initial_equity: float, current_equity: float, threshold_pct: float = 3.0):
    return base_apply_daily_loss_limit(initial_equity=initial_equity, current_equity=current_equity, threshold_pct=threshold_pct)


def should_send_full_snapshot(previous: dict | None, current: dict):
    if not previous:
        return True
    return not (
        previous.get('candidate_count') == current.get('candidate_count')
        and previous.get('open_positions') == current.get('open_positions')
        and previous.get('risk_mode') == current.get('risk_mode')
        and round(_safe_float(previous.get('equity')), 4) == round(_safe_float(current.get('equity')), 4)
    )


def skipped_llm_decision(mode: str, reason: str):
    return {
        'enabled': False,
        'mode': mode,
        'actions': [],
        'notes': '',
        'meta': {'fallback': True, 'reason': reason},
    }


def should_skip_llm_on_heartbeat(previous_snapshot: dict | None, current_snapshot: dict, picks: list[dict], exit_notifications: list[str], llm_mode: str):
    if llm_mode not in {'shadow', 'paper_active'}:
        return False
    if picks:
        return False
    if exit_notifications:
        return False
    return not should_send_full_snapshot(previous_snapshot, current_snapshot)


def enrich_open_positions(open_positions: dict, latest_prices: dict, price_statuses: dict):
    enriched = {}
    for ticker, pos in open_positions.items():
        item = dict(pos)
        entry = _safe_float(pos.get('entry_price'))
        last_price, price_status = _resolve_position_price(ticker, pos, latest_prices, price_statuses)
        qty = _safe_float(pos.get('qty'))
        unrealized_pnl = (last_price - entry) * qty
        unrealized_pnl_pct = ((last_price / entry) - 1.0) * 100 if entry > 0 else 0.0
        stop = _safe_float(pos.get('stop_price'))
        tp1 = entry * 1.12
        tp2 = entry * 1.25
        item.update({
            'last_price': (last_price if last_price > 0 else None),
            'price_status': price_status,
            'unrealized_pnl': unrealized_pnl,
            'unrealized_pnl_pct': unrealized_pnl_pct,
            'distance_to_stop_pct': ((last_price / stop) - 1.0) * 100 if stop > 0 else 0.0,
            'distance_to_tp1_pct': ((tp1 / last_price) - 1.0) * 100 if last_price > 0 else 0.0,
            'distance_to_tp2_pct': ((tp2 / last_price) - 1.0) * 100 if last_price > 0 else 0.0,
        })
        enriched[ticker] = item
    return enriched


def select_entries(candidates: list, params: StrategyParams, max_positions: int, held_tickers: set, cooled_tickers: set):
    ranked = []
    for item in candidates:
        if is_candidate(item, params):
            enriched = dict(item)
            enriched['botScore'] = rank_score(enriched, params)
            enriched['score_breakdown'] = _compute_score_breakdown(enriched)
            if enriched['ticker'] not in held_tickers and enriched['ticker'] not in cooled_tickers:
                ranked.append(enriched)
    ranked.sort(key=lambda x: x['botScore'], reverse=True)
    return ranked[:max_positions]


def format_entry_notification(item: dict, price: float, stop_price: float, tp1: float, tp2: float, notional: float, risk: float):
    breakdown = item.get('score_breakdown') or _compute_score_breakdown(item)
    return (
        f"开仓 {item['ticker']}：Bot评分={item['botScore']:.4f}，Lane评分={_format_num(item.get('primaryOpportunityScore'), 4)}，阶段={item.get('currentStageCode') or item.get('stageCode')}，"
        f"入场价={_format_num(price, 6)}，止损价={_format_num(stop_price, 6)}，止盈一档={_format_num(tp1, 6)}，止盈二档={_format_num(tp2, 6)}，"
        f"仓位名义={notional:.2f}U，风险预算={risk:.2f}U，评分拆解: {_format_breakdown(breakdown)}"
    )


def format_exit_notification(ticker: str, reason: str, price: float, pos: dict):
    reason_map = {
        'stop_loss': '触发止损',
        'take_profit_1': '触发止盈一档（减半）',
        'take_profit_2': '触发止盈二档（全平）',
        'stale_signal': '信号失效退出',
        'timeout': '持仓超时退出',
        'llm_sell': 'LLM 主动卖出',
        'llm_reduce': 'LLM 主动减仓',
    }
    entry_price = _safe_float(pos.get('entry_price'))
    qty = _safe_float(pos.get('qty'))
    pnl = (price - entry_price) * qty
    pnl_pct = ((price / entry_price) - 1.0) * 100 if entry_price > 0 else 0.0
    return (
        f'平仓 {ticker}：{reason_map.get(reason, reason)}，'
        f'现价={_format_num(price, 6)}，开仓价={_format_num(entry_price, 6)}，'
        f'止损价={_format_num(pos.get("stop_price"), 6)}，'
        f'止盈一档={_format_num(entry_price * 1.12, 6)}，'
        f'止盈二档={_format_num(entry_price * 1.25, 6)}，'
        f'盈亏金额={_format_num(pnl, 4)}U，盈亏比例={pnl_pct:.2f}%'
    )


def apply_exit_rules(ledger: PaperLedger, market_by_ticker: dict, latest_prices: dict, price_statuses: dict, now_iso: str, max_holding_hours: int, cooldown_hours: int = 6):
    notifications = []
    journal_rows = []
    for ticker in list(ledger.open_positions.keys()):
        pos = ledger.open_positions.get(ticker)
        if not pos:
            continue
        market = market_by_ticker.get(ticker, {})
        price, price_status = _resolve_position_price(ticker, pos, latest_prices, price_statuses)
        price_trigger_enabled = _is_live_price_status(price_status)
        reason = None
        qty_to_close = pos['qty']
        cooldown = False
        if price_trigger_enabled and price <= pos['stop_price']:
            reason = 'stop_loss'
            cooldown = True
        elif price_trigger_enabled and price >= pos['entry_price'] * 1.25:
            reason = 'take_profit_2'
            cooldown = True
        elif price_trigger_enabled and (not pos.get('tp1_hit')) and price >= pos['entry_price'] * 1.12:
            reason = 'take_profit_1'
            qty_to_close = pos['qty'] / 2
        elif (market.get('stageCode') or market.get('currentStageCode')) == 'AVOID' or (market.get('layerCode') or '').upper() == 'RISK':
            reason = 'stale_signal'
            cooldown = True
        else:
            opened_at = pos.get('opened_at')
            if opened_at and (parse_iso(now_iso) - parse_iso(opened_at)).total_seconds() >= max_holding_hours * 3600:
                reason = 'timeout'
                cooldown = True
        if not reason:
            continue
        notifications.append(format_exit_notification(ticker, reason, price, pos))
        ledger.reduce_position(ticker, price, qty_to_close, reason, now_iso)
        if cooldown:
            ledger.set_cooldown(ticker, now_iso, cooldown_hours)
        journal_rows.append({
            'ticker': ticker,
            'reason': reason,
            'entry_price': _safe_float(pos.get('entry_price')),
            'exit_price': price,
            'qty': qty_to_close,
            'realized_pnl': (price - _safe_float(pos.get('entry_price'))) * qty_to_close,
            'opened_at': pos.get('opened_at'),
            'closed_at': now_iso,
            'signal_score': pos.get('signal_score'),
            'bot_score': pos.get('bot_score', pos.get('signal_score')),
            'market_stage': market.get('currentStageCode') or market.get('stageCode'),
            'funding_rate': market.get('fundingRate'),
            'oi_h1': ((market.get('oiWindows') or market.get('oi') or {}) or {}).get('h1'),
            'oi_h24': ((market.get('oiWindows') or market.get('oi') or {}) or {}).get('h24'),
            'lane_score': market.get('primaryOpportunityScore', pos.get('lane_score')),
        })
        if reason == 'take_profit_1' and ticker in ledger.open_positions:
            ledger.open_positions[ticker]['tp1_hit'] = True
    return notifications, journal_rows


def build_signal_report(generated_at: str, candidates: list, open_positions: dict, equity: float, cash: float, risk_guard: dict | None = None, llm_decision: dict | None = None):
    lines = [
        '# Michill 5m Signal Report',
        '',
        f'- generated_at: {generated_at}',
        f'- equity: {equity}',
        f'- cash: {cash}',
        f'- open_positions: {len(open_positions)}',
    ]
    if risk_guard:
        lines.extend([
            f"- mode: {risk_guard.get('mode', 'paper_active')}",
            f"- total_drawdown_pct: {risk_guard.get('total_drawdown_pct', 0.0)}",
            f"- daily_drawdown_pct: {risk_guard.get('daily_drawdown_pct', 0.0)}",
            f"- loss_streak: {risk_guard.get('loss_streak', 0)}",
        ])
    if llm_decision:
        lines.extend([
            f"- llm_decision_mode: {llm_decision.get('mode', 'disabled')}",
            f"- llm_enabled: {llm_decision.get('enabled', False)}",
            f"- llm_fallback: {llm_decision.get('meta', {}).get('fallback', True)}",
        ])
    lines.extend([
        '',
        '## Top candidates',
    ])
    for item in candidates[:10]:
        lines.append(f"- {item['ticker']} score={item['botScore']:.4f} price={item.get('price', 0)} stage={item.get('currentStageCode') or item.get('stageCode')}")
    if open_positions:
        lines.extend(['', '## Open positions'])
        for ticker, pos in open_positions.items():
            lines.append(f"- {ticker} qty={pos['qty']} entry={pos['entry_price']} tp1_hit={pos.get('tp1_hit', False)}")
    if llm_decision:
        lines.extend(['', '## LLM decision'])
        if not llm_decision.get('actions'):
            lines.append(f"- no_actions reason={llm_decision.get('meta', {}).get('reason', '')}")
        else:
            for action in llm_decision.get('actions', []):
                lines.append(f"- {action.get('action')} {action.get('ticker')} confidence={action.get('confidence')} thesis={action.get('thesis')}")
    return '\n'.join(lines) + '\n'


def build_telegram_message(summary: dict):
    lines = [
        '【Michill 早期热门代币监控】',
        f"监控时间：{summary['generated_at']}",
        f"账户权益：{_format_num(summary.get('equity'), 4)} U",
        f"可用现金：{_format_num(summary.get('cash'), 4)} U",
        f"当前持仓数：{len(summary.get('open_positions', {}))}",
    ]

    risk_guard = summary.get('risk_guard', {})
    if risk_guard.get('blocked'):
        lines.extend([
            '',
            '【风险闸门】',
            f"已禁止新开仓：当日回撤={risk_guard.get('daily_drawdown_pct', risk_guard.get('drawdown_pct'))}%，总回撤={risk_guard.get('total_drawdown_pct', 0.0)}%，连续亏损={risk_guard.get('loss_streak', 0)}，阈值={risk_guard.get('threshold_pct')}%，原因={risk_guard.get('reason')}",
        ])
    account_state = risk_guard.get('account_state', {})
    if account_state:
        lines.extend([
            '',
            '【账户状态】',
            f"当前模式：{risk_guard.get('mode', 'paper_active')}",
            f"峰值权益：{_format_num(account_state.get('peak_equity'), 4)} U",
            f"总暴露：{_format_num(account_state.get('open_exposure_pct'), 2)}%",
            f"最大单仓占比：{_format_num(account_state.get('largest_position_pct'), 2)}%",
        ])

    if summary.get('heartbeat_mode'):
        lines.extend(['', '【心跳模式】', '本轮市场与持仓无显著变化，发送简版巡检心跳。'])

    lines.extend([
        '',
        '【买入逻辑】',
        RISK_TEXT[0],
        RISK_TEXT[1],
        '',
        '【卖出逻辑】',
        RISK_TEXT[2],
        RISK_TEXT[3],
        RISK_TEXT[4],
        RISK_TEXT[5],
        RISK_TEXT[6],
        RISK_TEXT[7],
        RISK_TEXT[8],
        '',
        '【本轮动作汇总】',
    ])

    exit_notifications = summary.get('exit_notifications', [])
    entry_notifications = summary.get('entry_notifications', [])
    if not exit_notifications and not entry_notifications:
        lines.append('本轮无新开仓/平仓动作。')
    else:
        for item in exit_notifications:
            lines.append(f'- {item}')
        for item in entry_notifications:
            lines.append(f'- {item}')

    event_messages = summary.get('event_messages', {})
    if event_messages.get('entries'):
        lines.extend(['', '【本轮开仓事件】'])
        for item in event_messages['entries']:
            lines.append(f'- {item}')
    if event_messages.get('exits'):
        lines.extend(['', '【本轮平仓事件】'])
        for item in event_messages['exits']:
            lines.append(f'- {item}')

    lines.extend(['', '【候选信号】'])
    candidates = summary.get('candidates', [])
    if not candidates:
        lines.append('本轮无符合条件的新候选。')
    else:
        for item in candidates[:5]:
            breakdown = item.get('score_breakdown') or _compute_score_breakdown(item)
            lines.append(
                f"- {item.get('ticker')} | 评分={_format_num(item.get('botScore'), 4)} | 价格={_format_num(item.get('price'), 6)} | 阶段={item.get('currentStageCode') or item.get('stageCode')} | 24h涨跌={_format_num(item.get('priceChange24h'), 2)}% | 24h成交量={_format_num(item.get('volume24h'), 2)} | 资金费={_format_num(item.get('fundingRate'), 6)} | OI变化={_format_num(item.get('oiChange24h'), 2)}% | 评分拆解={_format_breakdown(breakdown)}"
            )

    lines.extend(['', '【持仓明细】'])
    open_positions = summary.get('open_positions', {})
    if not open_positions:
        lines.append('当前无持仓。')
    else:
        for ticker, pos in open_positions.items():
            entry = _safe_float(pos.get('entry_price'))
            stop = _safe_float(pos.get('stop_price'))
            tp1 = entry * 1.12
            tp2 = entry * 1.25
            price_status = str(pos.get('price_status', '')).strip()
            lines.append(
                f"- {ticker} | 数量={_format_num(pos.get('qty'), 6)} | 开仓价={_format_num(entry, 6)} | 最新价={_format_position_price(pos)} | 止损价={_format_num(stop, 6)} | 止盈一档={_format_num(tp1, 6)} | 止盈二档={_format_num(tp2, 6)} | Bot评分={_format_num(pos.get('bot_score', pos.get('signal_score')), 4)} | Lane评分={_format_num(pos.get('lane_score'), 4)} | 未实现盈亏={_format_num(pos.get('unrealized_pnl'), 4)}U | 未实现盈亏比例={_format_num(pos.get('unrealized_pnl_pct'), 2)}% | 距离止损={_format_num(pos.get('distance_to_stop_pct'), 2)}% | 距离止盈一档={_format_num(pos.get('distance_to_tp1_pct'), 2)}% | 距离止盈二档={_format_num(pos.get('distance_to_tp2_pct'), 2)}% | 价格状态={_format_price_status(price_status)} | tp1_hit={pos.get('tp1_hit', False)}"
            )
    return '\n'.join(lines)


def send_event_notifications(event_messages: dict):
    results = []
    for text in event_messages.get('entries', []):
        results.append(send_telegram_message(f'【开仓事件】\n{text}'))
    for text in event_messages.get('exits', []):
        results.append(send_telegram_message(f'【平仓事件】\n{text}'))
    return results


def run_once(base_dir: Path):
    base_dir = Path(base_dir)
    state_dir = base_dir / 'state'
    reports_dir = base_dir / 'reports'
    snapshots_dir = base_dir / 'snapshots'
    state_dir.mkdir(exist_ok=True)
    reports_dir.mkdir(exist_ok=True)
    snapshots_dir.mkdir(exist_ok=True)

    simulated_equity = 5000.0
    per_trade_risk_pct = 0.10
    max_concurrent_positions = 20
    max_notional_per_position = 200.0
    daily_loss_limit_pct = 3.0
    soft_total_drawdown_pct = 25.0
    max_total_drawdown_pct = 50.0
    max_loss_streak = 3

    client = MichillClient()
    strategy_state = load_strategy_state(state_dir)
    params = params_from_dict(strategy_state.get('params'))
    summary = client.summary()
    generated_at = summary.get('generatedAt') or utc_now_iso()

    snapshot_path = snapshots_dir / f"summary_{generated_at.replace(':','-')}.json"
    snapshot_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')

    ledger = PaperLedger.open_or_create(state_dir / 'paper_ledger.json', initial_equity=simulated_equity)
    journal_path = state_dir / 'trade_journal.jsonl'
    llm_memory_path = state_dir / 'llm_memory.jsonl'
    market_items = summary.get('entryWindow') or summary.get('earlyRadar', [])
    latest_prices, market_by_ticker, price_statuses = _build_market_price_state(client, summary, ledger.open_positions)

    exit_notifications, exit_journal_rows = apply_exit_rules(ledger, market_by_ticker, latest_prices, price_statuses, generated_at, max_holding_hours=24, cooldown_hours=6)
    cooled = ledger.active_cooldowns(generated_at)
    ledger.mark_to_market(latest_prices)
    ledger.sync_risk_markers(generated_at)
    risk_guard = evaluate_risk_guard(
        ledger,
        daily_loss_limit_pct=daily_loss_limit_pct,
        max_total_drawdown_pct=max_total_drawdown_pct,
        soft_total_drawdown_pct=soft_total_drawdown_pct,
        max_loss_streak=max_loss_streak,
    )
    risk_guard['drawdown_pct'] = risk_guard['daily_drawdown_pct']
    ledger.set_mode(risk_guard['mode'])

    picks = []
    if not risk_guard['blocked']:
        picks = select_entries(market_items, params, max_positions=max(0, max_concurrent_positions - len(ledger.open_positions)), held_tickers=set(ledger.open_positions), cooled_tickers=cooled)
    last_summary_path = state_dir / 'last_summary_state.json'
    previous_snapshot = None
    if last_summary_path.exists():
        previous_snapshot = json.loads(last_summary_path.read_text(encoding='utf-8'))
    pre_llm_snapshot = {
        'candidate_count': len(picks),
        'open_positions': sorted(ledger.open_positions.keys()),
        'equity': round(ledger.equity, 4),
        'risk_mode': risk_guard['mode'],
    }
    relevant_llm_memories = select_relevant_llm_memories(load_llm_memories(llm_memory_path), picks, ledger.open_positions, limit=5)
    decision_mode = _decision_mode()
    if should_skip_llm_on_heartbeat(previous_snapshot, pre_llm_snapshot, picks, exit_notifications, decision_mode):
        llm_decision = skipped_llm_decision(decision_mode, 'skipped_heartbeat_no_change')
    else:
        llm_decision = collect_llm_decision(base_dir, summary, picks, ledger.open_positions, risk_guard, strategy_state, llm_memories=relevant_llm_memories)
    llm_exit_notifications = []
    llm_exit_journal_rows = []
    if llm_decision.get('mode') == 'paper_active' and llm_decision.get('enabled') and not llm_decision.get('meta', {}).get('fallback', True):
        llm_exit_notifications, llm_exit_journal_rows = apply_llm_position_actions(ledger, llm_decision, market_by_ticker, latest_prices, price_statuses, generated_at, cooldown_hours=6)

    account = PaperAccount(initial_equity=ledger.equity)
    entry_notifications = []
    executed_entries = []
    picks_to_execute = picks
    if llm_decision.get('mode') == 'paper_active':
        if llm_decision.get('enabled') and not llm_decision.get('meta', {}).get('fallback', True):
            picks_to_execute = select_llm_entries(picks, llm_decision)
        else:
            picks_to_execute = picks

    for item in picks_to_execute:
        price = float(item.get('price') or item.get('market', {}).get('markPrice') or 0.0)
        if price <= 0:
            continue
        stop_price = price * 0.92
        tp1 = price * 1.12
        tp2 = price * 1.25
        qty, notional, risk = account.size_position(entry_price=price, stop_price=stop_price, risk_pct=per_trade_risk_pct, max_notional=max_notional_per_position)
        entry_guard = can_open_new_position(ledger, proposed_notional=notional, max_concurrent_positions=max_concurrent_positions)
        if notional <= 0 or not entry_guard['allowed']:
            continue
        ledger.record_entry(item['ticker'], entry_price=price, qty=qty, notional=notional, stop_price=stop_price, bot_score=item['botScore'], lane_score=item.get('primaryOpportunityScore'), opened_at=generated_at)
        entry_notifications.append(format_entry_notification(item, price, stop_price, tp1, tp2, notional, risk))
        executed_entries.append(item)

    strategy_state, promotion_event = promote_paper_candidate_if_ready(state_dir, strategy_state, len(entry_notifications))

    for item in executed_entries:
        price = float(item.get('price') or item.get('market', {}).get('markPrice') or 0.0)
        if price <= 0:
            continue
        append_jsonl(journal_path, build_journal_row('entry', generated_at, item['ticker'], strategy_state, {
            'entry_price': price,
            'stop_price': price * 0.92,
            'tp1_price': price * 1.12,
            'tp2_price': price * 1.25,
            'qty': ledger.open_positions[item['ticker']]['qty'],
            'notional': ledger.open_positions[item['ticker']]['notional'],
            'signal_score': item['botScore'],
            'bot_score': item['botScore'],
            'lane_score': item.get('primaryOpportunityScore'),
            'score_breakdown': item.get('score_breakdown', {}),
            'realized_pnl': 0.0,
        }))
    for row in exit_journal_rows:
        append_jsonl(journal_path, build_journal_row('exit', generated_at, row['ticker'], strategy_state, row))
        append_jsonl(llm_memory_path, build_llm_memory_entry(dict(row), market_by_ticker.get(row['ticker'])))
    for row in llm_exit_journal_rows:
        append_jsonl(journal_path, build_journal_row('exit', generated_at, row['ticker'], strategy_state, row))
        append_jsonl(llm_memory_path, build_llm_memory_entry(dict(row), market_by_ticker.get(row['ticker'])))

    ledger.mark_to_market(latest_prices)
    open_positions = enrich_open_positions(ledger.open_positions, latest_prices, price_statuses)
    ledger.open_positions = open_positions
    risk_guard['account_state'] = build_account_risk_state(ledger)
    ledger.save()
    event_messages = {
        'summary': '',
        'entries': list(entry_notifications),
        'exits': list(exit_notifications) + list(llm_exit_notifications),
    }
    current_snapshot = {
        'candidate_count': len(picks),
        'open_positions': sorted(open_positions.keys()),
        'equity': round(ledger.equity, 4),
        'risk_mode': risk_guard['mode'],
    }
    heartbeat_mode = not should_send_full_snapshot(previous_snapshot, current_snapshot)
    last_summary_path.write_text(json.dumps(current_snapshot, ensure_ascii=False, indent=2), encoding='utf-8')

    payload = {
        'generated_at': generated_at,
        'equity': ledger.equity,
        'cash': ledger.cash,
        'open_positions': open_positions,
        'cooldowns': ledger.cooldowns,
        'candidate_count': len(picks),
        'candidates': picks,
        'exit_notifications': exit_notifications + llm_exit_notifications,
        'entry_notifications': entry_notifications,
        'event_messages': event_messages,
        'risk_guard': risk_guard,
        'llm_decision': llm_decision,
        'llm_memories': relevant_llm_memories,
        'heartbeat_mode': heartbeat_mode,
        'strategy_state': strategy_state,
        'promotion_event': promotion_event,
    }
    report_md = build_signal_report(generated_at, picks, open_positions, ledger.equity, ledger.cash, risk_guard=risk_guard, llm_decision=llm_decision)
    (reports_dir / 'latest_signal_report.md').write_text(report_md, encoding='utf-8')
    (reports_dir / 'latest_signal_report.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    notify_result = send_telegram_message(build_telegram_message(payload))
    event_results = send_event_notifications(event_messages)
    return {'generated_at': generated_at, 'ledger_path': str((state_dir / 'paper_ledger.json').resolve()), 'report_path': str((reports_dir / 'latest_signal_report.md').resolve()), 'snapshot_path': str(snapshot_path.resolve()), 'candidate_count': len(picks), 'notify_result': notify_result, 'event_results': event_results, 'risk_guard': risk_guard, 'llm_decision': llm_decision, 'heartbeat_mode': heartbeat_mode, 'strategy_state': strategy_state, 'promotion_event': promotion_event, 'entry_notifications': entry_notifications, 'exit_notifications': exit_notifications + llm_exit_notifications}
