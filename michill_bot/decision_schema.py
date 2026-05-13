import json
from dataclasses import dataclass


VALID_ACTIONS = {'BUY', 'SELL', 'HOLD', 'REDUCE', 'SKIP'}


class DecisionSchemaError(ValueError):
    pass


@dataclass
class DecisionAction:
    action: str
    ticker: str
    confidence: float
    thesis: str
    invalidation: str
    requested_stop_loss_pct: float
    requested_take_profit_pct: float
    holding_horizon: str
    risk_note: str
    experiment_tag: str


@dataclass
class DecisionPayload:
    actions: list[DecisionAction]
    notes: str = ''


def _coerce_text(value, field_name: str) -> str:
    text = str(value or '').strip()
    if not text:
        raise DecisionSchemaError(f'Missing required text field: {field_name}')
    return text


def _coerce_float(value, field_name: str) -> float:
    try:
        return float(value)
    except Exception as exc:
        raise DecisionSchemaError(f'Invalid numeric field: {field_name}') from exc


def parse_decision_payload(raw_payload: str | dict) -> DecisionPayload:
    if isinstance(raw_payload, str):
        try:
            payload = json.loads(raw_payload)
        except json.JSONDecodeError as exc:
            raise DecisionSchemaError('LLM payload is not valid JSON') from exc
    else:
        payload = raw_payload

    if not isinstance(payload, dict):
        raise DecisionSchemaError('LLM payload must be a JSON object')
    raw_actions = payload.get('actions')
    if not isinstance(raw_actions, list):
        raise DecisionSchemaError('LLM payload must contain an actions list')

    actions: list[DecisionAction] = []
    for row in raw_actions:
        if not isinstance(row, dict):
            raise DecisionSchemaError('Each action must be an object')
        action = _coerce_text(row.get('action'), 'action').upper()
        if action not in VALID_ACTIONS:
            raise DecisionSchemaError(f'Unsupported action: {action}')
        confidence = _coerce_float(row.get('confidence', 0.0), 'confidence')
        if not 0.0 <= confidence <= 1.0:
            raise DecisionSchemaError('confidence must be between 0 and 1')
        actions.append(DecisionAction(
            action=action,
            ticker=_coerce_text(row.get('ticker'), 'ticker'),
            confidence=confidence,
            thesis=_coerce_text(row.get('thesis'), 'thesis'),
            invalidation=_coerce_text(row.get('invalidation'), 'invalidation'),
            requested_stop_loss_pct=_coerce_float(row.get('requested_stop_loss_pct', 0.0), 'requested_stop_loss_pct'),
            requested_take_profit_pct=_coerce_float(row.get('requested_take_profit_pct', 0.0), 'requested_take_profit_pct'),
            holding_horizon=_coerce_text(row.get('holding_horizon'), 'holding_horizon'),
            risk_note=_coerce_text(row.get('risk_note'), 'risk_note'),
            experiment_tag=str(row.get('experiment_tag', '') or '').strip(),
        ))
    return DecisionPayload(actions=actions, notes=str(payload.get('notes', '') or '').strip())
