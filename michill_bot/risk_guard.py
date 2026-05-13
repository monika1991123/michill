from michill_bot.ledger import PaperLedger


DEFAULT_MAX_TOTAL_EXPOSURE_PCT = 80.0


def _pct_drop(reference: float, current: float) -> float:
    if reference <= 0:
        return 0.0
    return round(max(0.0, (reference - current) / reference * 100.0), 1)


def build_account_risk_state(ledger: PaperLedger) -> dict:
    equity = float(ledger.equity)
    open_notional = sum(float(pos.get('notional', 0.0)) for pos in ledger.open_positions.values())
    largest_position_notional = max((float(pos.get('notional', 0.0)) for pos in ledger.open_positions.values()), default=0.0)
    return {
        'equity': equity,
        'cash': float(ledger.cash),
        'peak_equity': float(ledger.peak_equity),
        'daily_baseline_equity': float(ledger.daily_baseline_equity),
        'daily_drawdown_pct': _pct_drop(float(ledger.daily_baseline_equity), equity),
        'total_drawdown_pct': _pct_drop(float(ledger.peak_equity), equity),
        'open_position_count': len(ledger.open_positions),
        'open_notional': round(open_notional, 4),
        'open_exposure_pct': round((open_notional / equity) * 100.0, 1) if equity > 0 else 0.0,
        'largest_position_notional': round(largest_position_notional, 4),
        'largest_position_pct': round((largest_position_notional / equity) * 100.0, 1) if equity > 0 else 0.0,
        'loss_streak': int(ledger.loss_streak),
        'mode': ledger.mode,
    }


def evaluate_risk_guard(
    ledger: PaperLedger,
    daily_loss_limit_pct: float = 3.0,
    max_total_drawdown_pct: float = 50.0,
    soft_total_drawdown_pct: float = 25.0,
    max_loss_streak: int = 3,
) -> dict:
    account_state = build_account_risk_state(ledger)
    blocked = False
    reasons = []
    mode = 'paper_active'

    if account_state['daily_drawdown_pct'] >= daily_loss_limit_pct:
        blocked = True
        reasons.append('daily_loss_limit')
        mode = 'degraded_safe'
    if account_state['loss_streak'] >= max_loss_streak:
        blocked = True
        reasons.append('loss_streak_limit')
        mode = 'degraded_safe'
    if account_state['total_drawdown_pct'] >= soft_total_drawdown_pct:
        blocked = True
        reasons.append('soft_total_drawdown')
        mode = 'degraded_safe'
    if account_state['total_drawdown_pct'] >= max_total_drawdown_pct:
        blocked = True
        reasons.append('max_total_drawdown')
        mode = 'capital_preservation'

    primary_reason = reasons[-1] if reasons else ''
    return {
        'blocked': blocked,
        'reason': primary_reason,
        'reasons': reasons,
        'mode': mode,
        'daily_drawdown_pct': account_state['daily_drawdown_pct'],
        'total_drawdown_pct': account_state['total_drawdown_pct'],
        'loss_streak': account_state['loss_streak'],
        'threshold_pct': daily_loss_limit_pct,
        'max_total_drawdown_pct': max_total_drawdown_pct,
        'account_state': account_state,
    }


def can_open_new_position(
    ledger: PaperLedger,
    proposed_notional: float,
    max_concurrent_positions: int,
    max_total_exposure_pct: float = DEFAULT_MAX_TOTAL_EXPOSURE_PCT,
) -> dict:
    account_state = build_account_risk_state(ledger)
    if len(ledger.open_positions) >= max_concurrent_positions:
        return {
            'allowed': False,
            'reason': 'max_concurrent_positions',
            'projected_open_exposure_pct': account_state['open_exposure_pct'],
        }
    if proposed_notional <= 0:
        return {
            'allowed': False,
            'reason': 'non_positive_notional',
            'projected_open_exposure_pct': account_state['open_exposure_pct'],
        }
    if ledger.cash < proposed_notional:
        return {
            'allowed': False,
            'reason': 'insufficient_cash',
            'projected_open_exposure_pct': account_state['open_exposure_pct'],
        }

    projected_open_notional = account_state['open_notional'] + proposed_notional
    projected_exposure_pct = round((projected_open_notional / ledger.equity) * 100.0, 1) if ledger.equity > 0 else 0.0
    if projected_exposure_pct > max_total_exposure_pct:
        return {
            'allowed': False,
            'reason': 'max_total_exposure',
            'projected_open_exposure_pct': projected_exposure_pct,
        }
    return {
        'allowed': True,
        'reason': '',
        'projected_open_exposure_pct': projected_exposure_pct,
    }


def apply_daily_loss_limit(initial_equity: float, current_equity: float, threshold_pct: float = 3.0):
    drawdown_pct = _pct_drop(initial_equity, current_equity)
    return {
        'blocked': drawdown_pct >= threshold_pct,
        'drawdown_pct': drawdown_pct,
        'threshold_pct': threshold_pct,
        'reason': 'daily_loss_limit' if drawdown_pct >= threshold_pct else '',
    }
