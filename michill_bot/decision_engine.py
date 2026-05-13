import json
from dataclasses import asdict

from michill_bot.decision_schema import DecisionPayload, parse_decision_payload


SYSTEM_PROMPT = (
    'You are the primary paper-trading decision engine. '
    'Return strict JSON only. Never add markdown. '
    'Prefer no trade when evidence is weak. '
    'Respect risk constraints and explain invalidation clearly.'
)


def _compact_open_positions(open_positions: dict) -> list[dict]:
    compact_positions = []
    for ticker, pos in list(open_positions.items())[:10]:
        compact_positions.append({
            'ticker': ticker,
            'entry_price': pos.get('entry_price'),
            'last_price': pos.get('last_price'),
            'qty': pos.get('qty'),
            'notional': pos.get('notional'),
            'stop_price': pos.get('stop_price'),
            'signal_score': pos.get('signal_score'),
            'bot_score': pos.get('bot_score', pos.get('signal_score')),
            'unrealized_pnl_pct': pos.get('unrealized_pnl_pct'),
            'tp1_hit': pos.get('tp1_hit'),
            'lane_score': pos.get('lane_score'),
        })
    return compact_positions


def _compact_risk_guard(risk_guard: dict) -> dict:
    account_state = risk_guard.get('account_state') or {}
    return {
        'blocked': risk_guard.get('blocked'),
        'mode': risk_guard.get('mode'),
        'reason': risk_guard.get('reason'),
        'daily_drawdown_pct': risk_guard.get('daily_drawdown_pct'),
        'total_drawdown_pct': risk_guard.get('total_drawdown_pct'),
        'loss_streak': risk_guard.get('loss_streak'),
        'open_position_count': account_state.get('open_position_count'),
        'open_exposure_pct': account_state.get('open_exposure_pct'),
        'largest_position_pct': account_state.get('largest_position_pct'),
    }


def _compact_strategy_state(strategy_state: dict) -> dict:
    params = strategy_state.get('params') or {}
    return {
        'stage': strategy_state.get('stage'),
        'score': strategy_state.get('score'),
        'baseline_score': strategy_state.get('baseline_score'),
        'source': strategy_state.get('source'),
        'params': {
            'threshold_score': params.get('threshold_score'),
            'min_funding': params.get('min_funding'),
            'max_funding': params.get('max_funding'),
            'min_oi_h1': params.get('min_oi_h1'),
            'max_oi_24': params.get('max_oi_24'),
        },
    }


def build_decision_context(summary: dict, candidates: list[dict], open_positions: dict, risk_guard: dict, strategy_state: dict, llm_memories: list[dict] | None = None) -> dict:
    trimmed_candidates = []
    for item in candidates[:5]:
        trimmed_candidates.append({
            'ticker': item.get('ticker'),
            'price': item.get('price') or item.get('market', {}).get('markPrice'),
            'stage': item.get('currentStageCode') or item.get('stageCode'),
            'lane_score': item.get('primaryOpportunityScore'),
            'bot_score': item.get('botScore'),
            'funding_rate': item.get('fundingRate'),
            'oi_h1': (item.get('oiWindows') or item.get('oi') or {}).get('h1'),
            'oi_h24': (item.get('oiWindows') or item.get('oi') or {}).get('h24'),
        })
    return {
        'generated_at': summary.get('generatedAt'),
        'candidate_count': len(candidates),
        'candidates': trimmed_candidates,
        'open_positions': _compact_open_positions(open_positions),
        'risk_guard': _compact_risk_guard(risk_guard),
        'strategy_state': _compact_strategy_state(strategy_state),
        'llm_memories': list(llm_memories or [])[:5],
    }


def fallback_decision(reason: str) -> dict:
    return {
        'actions': [],
        'notes': '',
        'meta': {
            'fallback': True,
            'reason': reason,
        },
    }


class DecisionEngine:
    def __init__(self, llm_client):
        self.llm_client = llm_client

    def decide(self, summary: dict, candidates: list[dict], open_positions: dict, risk_guard: dict, strategy_state: dict, llm_memories: list[dict] | None = None) -> dict:
        context = build_decision_context(summary, candidates, open_positions, risk_guard, strategy_state, llm_memories=llm_memories)
        messages = [
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {
                'role': 'user',
                'content': (
                    'Return a JSON object with keys actions and notes. '
                    'Each action must include action, ticker, confidence, thesis, invalidation, '
                    'requested_stop_loss_pct, requested_take_profit_pct, holding_horizon, risk_note, experiment_tag.\n\n'
                    f'Context:\n{json.dumps(context, ensure_ascii=False)}'
                ),
            },
        ]
        try:
            response = self.llm_client.chat(messages)
            payload: DecisionPayload = parse_decision_payload(response.content)
            return {
                'actions': [asdict(action) for action in payload.actions],
                'notes': payload.notes,
                'meta': {
                    'fallback': False,
                    'raw': response.raw,
                },
            }
        except Exception as exc:
            return fallback_decision(str(exc))
