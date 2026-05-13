from pathlib import Path

from michill_bot.ledger import PaperLedger
from michill_bot.runner import build_signal_report, select_entries
from michill_bot.strategy import StrategyParams

SAMPLE_A = {
    'ticker': 'AAA',
    'currentStageCode': 'WAIT_PULLBACK',
    'stageCode': 'WAIT_PULLBACK',
    'directionCode': 'LONG',
    'primaryOpportunityLaneCode': 'CONTRACT_START',
    'opportunityStructureCode': 'CONTRACT_START',
    'primaryOpportunityScore': 90,
    'fundingRate': -0.00005,
    'priceChangePercent': 6.0,
    'oiWindows': {'h1': 8.0, 'h24': 12.0},
    'mentions': 10,
    'uniqueAuthors': 9,
    'heatScore': 1800,
    'layerCode': 'CANDIDATE',
    'price': 2.0,
}

SAMPLE_B = {
    'ticker': 'BBB',
    'currentStageCode': 'WAIT_PULLBACK',
    'stageCode': 'WAIT_PULLBACK',
    'directionCode': 'LONG',
    'primaryOpportunityLaneCode': 'CONTRACT_START',
    'opportunityStructureCode': 'CONTRACT_START',
    'primaryOpportunityScore': 85,
    'fundingRate': -0.00002,
    'priceChangePercent': 5.0,
    'oiWindows': {'h1': 7.0, 'h24': 10.0},
    'mentions': 7,
    'uniqueAuthors': 6,
    'heatScore': 1200,
    'layerCode': 'CANDIDATE',
    'price': 4.0,
}


def test_select_entries_respects_max_positions_and_sorting():
    params = StrategyParams()
    picks = select_entries([SAMPLE_B, SAMPLE_A], params, max_positions=1, held_tickers=set(), cooled_tickers=set())
    assert len(picks) == 1
    assert picks[0]['ticker'] == 'AAA'


def test_paper_ledger_open_position_and_persist(tmp_path: Path):
    ledger_path = tmp_path / 'ledger.json'
    ledger = PaperLedger.open_or_create(ledger_path, initial_equity=5000.0)
    ledger.record_entry('AAA', entry_price=2.0, qty=50.0, notional=100.0, stop_price=1.84, bot_score=0.82)
    ledger.save()
    restored = PaperLedger.open_or_create(ledger_path, initial_equity=5000.0)
    assert 'AAA' in restored.open_positions
    assert restored.cash < 5000.0


def test_signal_report_contains_top_candidates_and_equity():
    report = build_signal_report(
        generated_at='2026-05-05T09:00:00Z',
        candidates=[dict(SAMPLE_A, botScore=0.9), dict(SAMPLE_B, botScore=0.8)],
        open_positions={'AAA': {'qty': 50.0, 'entry_price': 2.0}},
        equity=5005.0,
        cash=4900.0,
    )
    assert 'AAA' in report
    assert '5005.0' in report
