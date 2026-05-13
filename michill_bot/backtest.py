import json
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
from statistics import mean

from .client import MichillClient
from .strategy import StrategyParams, is_candidate, rank_score


@dataclass
class BacktestTrade:
    ticker: str
    score: float
    ret_pct: float


@dataclass
class BacktestResult:
    trades: int
    win_rate: float
    avg_return: float
    net_return: float
    profit_factor: float
    max_drawdown: float


def simulate_from_summary(summary: dict, params: StrategyParams) -> BacktestResult:
    trades = []
    for item in summary.get('earlyRadar', []):
        if not is_candidate(item, params):
            continue
        score = rank_score(item, params)
        future = float(item.get('maxGainPct') or item.get('marketRadarSignal', {}).get('maxGain') or item.get('priceChangePercent') or 0.0)
        ret = min(max(future, -8.0), 25.0)
        trades.append(BacktestTrade(ticker=item.get('ticker', '?'), score=score, ret_pct=ret))
    if not trades:
        return BacktestResult(0, 0.0, 0.0, 0.0, 0.0, 0.0)
    rets = [t.ret_pct for t in trades]
    wins = [r for r in rets if r > 0]
    losses = [-r for r in rets if r < 0]
    equity = 1000.0
    peak = equity
    max_dd = 0.0
    for r in rets:
        equity *= (1 + r / 100.0 * 0.1)
        peak = max(peak, equity)
        dd = (peak - equity) / peak if peak else 0.0
        max_dd = max(max_dd, dd)
    gross_profit = sum(wins)
    gross_loss = sum(losses)
    pf = gross_profit / gross_loss if gross_loss else float('inf')
    return BacktestResult(
        trades=len(trades),
        win_rate=len(wins) / len(trades),
        avg_return=mean(rets),
        net_return=(equity - 1000.0) / 1000.0,
        profit_factor=pf if pf != float('inf') else 99.0,
        max_drawdown=max_dd,
    )


def objective(result: BacktestResult) -> float:
    return 0.45 * result.net_return + 0.25 * result.win_rate + 0.20 * min(result.profit_factor, 5) / 5 - 0.10 * result.max_drawdown


def evolve(summary: dict):
    grid = {
        'threshold_score': [65.0, 70.0, 75.0],
        'min_oi_h1': [3.0, 4.0, 6.0],
        'max_price_24h': [12.0, 18.0],
        'max_funding': [0.00005, 0.0001],
    }
    results = []
    for vals in product(*grid.values()):
        params = StrategyParams(
            threshold_score=vals[0],
            min_oi_h1=vals[1],
            max_price_24h=vals[2],
            max_funding=vals[3],
        )
        bt = simulate_from_summary(summary, params)
        score = objective(bt)
        results.append({'params': asdict(params), 'result': asdict(bt), 'objective': score})
    results.sort(key=lambda x: x['objective'], reverse=True)
    return results


def main():
    client = MichillClient()
    summary = client.summary()
    results = evolve(summary)
    out_dir = Path('artifacts')
    out_dir.mkdir(exist_ok=True)
    (out_dir / 'evolution_results.json').write_text(json.dumps(results[:20], ensure_ascii=False, indent=2), encoding='utf-8')
    best = results[0]
    (out_dir / 'best_params.json').write_text(json.dumps(best, ensure_ascii=False, indent=2), encoding='utf-8')
    report = [
        '# Evolution Report',
        '',
        '## Best objective',
        str(best['objective']),
        '',
        '## Best params',
        json.dumps(best['params'], ensure_ascii=False, indent=2),
        '',
        '## Result',
        json.dumps(best['result'], ensure_ascii=False, indent=2),
    ]
    (out_dir / 'evolution_report.md').write_text('\n'.join(report), encoding='utf-8')
    print((out_dir / 'best_params.json').resolve())
    print(json.dumps(best, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
