import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path


def parse_iso(ts: str):
    return datetime.fromisoformat(ts.replace('Z', '+00:00'))


def utc_iso(dt: datetime):
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


@dataclass
class PaperLedger:
    path: Path
    initial_equity: float
    cash: float
    equity: float
    peak_equity: float
    daily_baseline_equity: float
    daily_baseline_date: str | None = None
    open_positions: dict = field(default_factory=dict)
    closed_positions: list = field(default_factory=list)
    events: list = field(default_factory=list)
    cooldowns: dict = field(default_factory=dict)
    loss_streak: int = 0
    mode: str = 'paper_active'

    @staticmethod
    def _normalize_position_schema(pos: dict):
        bot_score = pos.get('bot_score')
        if bot_score is None:
            bot_score = pos.get('signal_score')
        pos['bot_score'] = bot_score
        pos['signal_score'] = bot_score
        pos.setdefault('lane_score', pos.get('lane_score'))
        return pos

    @classmethod
    def open_or_create(cls, path: Path, initial_equity: float):
        path = Path(path)
        if path.exists():
            data = json.loads(path.read_text(encoding='utf-8'))
            open_positions = data.get('open_positions', {})
            for pos in open_positions.values():
                cls._normalize_position_schema(pos)
                pos.setdefault('opened_at', None)
                pos.setdefault('tp1_hit', False)
                if 'price_status' not in pos:
                    entry_price = float(pos.get('entry_price', 0.0) or 0.0)
                    last_price = float(pos.get('last_price', 0.0) or 0.0)
                    if last_price > 0 and abs(last_price - entry_price) <= max(abs(entry_price) * 1e-9, 1e-12):
                        pos['price_status'] = 'entry_snapshot'
                    elif last_price > 0:
                        pos['price_status'] = 'stale_last'
                    else:
                        pos['price_status'] = 'missing'
            restored_initial_equity = float(data.get('initial_equity', initial_equity))
            restored_equity = float(data.get('equity', restored_initial_equity))
            return cls(
                path=path,
                initial_equity=restored_initial_equity,
                cash=data['cash'],
                equity=restored_equity,
                peak_equity=float(data.get('peak_equity', max(restored_equity, restored_initial_equity))),
                daily_baseline_equity=float(data.get('daily_baseline_equity', restored_equity)),
                daily_baseline_date=data.get('daily_baseline_date'),
                open_positions=open_positions,
                closed_positions=data.get('closed_positions', []),
                events=data.get('events', []),
                cooldowns=data.get('cooldowns', {}),
                loss_streak=int(data.get('loss_streak', 0)),
                mode=data.get('mode', 'paper_active'),
            )
        return cls(
            path=path,
            initial_equity=initial_equity,
            cash=initial_equity,
            equity=initial_equity,
            peak_equity=initial_equity,
            daily_baseline_equity=initial_equity,
        )

    def sync_risk_markers(self, now_iso: str | None = None):
        self.peak_equity = max(float(self.peak_equity), float(self.equity), float(self.initial_equity))
        if now_iso:
            baseline_date = parse_iso(now_iso).date().isoformat()
            if self.daily_baseline_date != baseline_date:
                self.daily_baseline_date = baseline_date
                self.daily_baseline_equity = self.equity
        return {
            'peak_equity': self.peak_equity,
            'daily_baseline_equity': self.daily_baseline_equity,
            'daily_baseline_date': self.daily_baseline_date,
        }

    def set_mode(self, mode: str):
        self.mode = mode

    def mark_to_market(self, latest_prices: dict):
        unrealized = 0.0
        for ticker, pos in self.open_positions.items():
            px = latest_prices.get(ticker)
            if px is None:
                px = pos.get('last_price', pos['entry_price'])
            unrealized += (px - pos['entry_price']) * pos['qty']
        used = sum(pos['notional'] for pos in self.open_positions.values())
        self.equity = self.cash + used + unrealized
        self.sync_risk_markers()
        return self.equity

    def record_entry(self, ticker: str, entry_price: float, qty: float, notional: float, stop_price: float, bot_score: float, lane_score: float | None = None, opened_at: str | None = None):
        self.cash -= notional
        self.open_positions[ticker] = {
            'ticker': ticker,
            'entry_price': entry_price,
            'last_price': entry_price,
            'price_status': 'entry_snapshot',
            'qty': qty,
            'notional': notional,
            'stop_price': stop_price,
            'bot_score': bot_score,
            'signal_score': bot_score,
            'lane_score': lane_score,
            'opened_at': opened_at,
            'tp1_hit': False,
        }
        self.events.append({'type': 'entry', 'ticker': ticker, 'entry_price': entry_price, 'qty': qty, 'notional': notional, 'opened_at': opened_at})
        self.equity = self.cash + sum(pos['notional'] for pos in self.open_positions.values())
        self.sync_risk_markers(opened_at)

    def reduce_position(self, ticker: str, exit_price: float, qty_to_close: float, reason: str, now_iso: str):
        pos = self.open_positions[ticker]
        qty_to_close = min(qty_to_close, pos['qty'])
        proceeds = qty_to_close * exit_price
        entry_cost = qty_to_close * pos['entry_price']
        pnl = proceeds - entry_cost
        self.cash += proceeds
        pos['qty'] -= qty_to_close
        pos['notional'] = pos['qty'] * pos['entry_price']
        event = {'type': 'exit', 'ticker': ticker, 'exit_price': exit_price, 'qty': qty_to_close, 'reason': reason, 'pnl': pnl, 'closed_at': now_iso}
        self.events.append(event)
        self.closed_positions.append(event)
        if pnl < 0:
            self.loss_streak += 1
        elif pnl > 0:
            self.loss_streak = 0
        if pos['qty'] <= 1e-12:
            del self.open_positions[ticker]
        self.equity = self.cash + sum(p['notional'] for p in self.open_positions.values())
        self.sync_risk_markers(now_iso)

    def set_cooldown(self, ticker: str, now_iso: str, hours: int):
        self.cooldowns[ticker] = utc_iso(parse_iso(now_iso) + timedelta(hours=hours))

    def active_cooldowns(self, now_iso: str):
        now = parse_iso(now_iso)
        active = set()
        expired = []
        for ticker, until in self.cooldowns.items():
            if parse_iso(until) > now:
                active.add(ticker)
            else:
                expired.append(ticker)
        for ticker in expired:
            self.cooldowns.pop(ticker, None)
        return active

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            'initial_equity': self.initial_equity,
            'cash': self.cash,
            'equity': self.equity,
            'peak_equity': self.peak_equity,
            'daily_baseline_equity': self.daily_baseline_equity,
            'daily_baseline_date': self.daily_baseline_date,
            'open_positions': self.open_positions,
            'closed_positions': self.closed_positions,
            'events': self.events,
            'cooldowns': self.cooldowns,
            'loss_streak': self.loss_streak,
            'mode': self.mode,
        }
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
