from dataclasses import dataclass


@dataclass
class PaperAccount:
    initial_equity: float

    @property
    def equity(self) -> float:
        return self.initial_equity

    def size_position(self, entry_price: float, stop_price: float, risk_pct: float, max_notional: float):
        risk_budget = self.equity * risk_pct
        per_unit_risk = max(entry_price - stop_price, 1e-9)
        qty_by_risk = risk_budget / per_unit_risk
        qty_by_notional = max_notional / entry_price
        qty = min(qty_by_risk, qty_by_notional)
        notional = qty * entry_price
        risk = qty * per_unit_risk
        return qty, notional, risk
