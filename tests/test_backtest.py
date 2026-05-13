from michill_bot.backtest import BacktestResult, objective, simulate_from_summary
from michill_bot.strategy import StrategyParams


def test_backtest_returns_empty_when_no_candidates():
    result = simulate_from_summary({'earlyRadar': []}, StrategyParams())
    assert result.trades == 0
    assert result.net_return == 0.0


def test_objective_rewards_positive_results():
    result = BacktestResult(trades=3, win_rate=0.66, avg_return=5.0, net_return=0.12, profit_factor=2.0, max_drawdown=0.04)
    assert objective(result) > 0.2
