from math import isclose

from michill_bot.client import MichillClient
from michill_bot.strategy import StrategyParams, is_candidate, rank_score
from michill_bot.simulator import PaperAccount

SAMPLE = {
    'ticker': 'NEIRO',
    'currentStageCode': 'WAIT_PULLBACK',
    'directionCode': 'LONG',
    'primaryOpportunityLaneCode': 'CONTRACT_START',
    'opportunityStructureCode': 'CONTRACT_START',
    'primaryOpportunityScore': 100,
    'fundingRate': -0.00005,
    'priceChangePercent': 9.49,
    'oiWindows': {'h1': 12.9, 'h24': 16.6},
    'mentions': 17,
    'uniqueAuthors': 16,
    'heatScore': 2867,
    'layerCode': 'CANDIDATE',
    'stageCode': 'WAIT_PULLBACK',
    'price': 0.123,
}


def test_candidate_filter_accepts_valid_contract_start():
    params = StrategyParams()
    assert is_candidate(SAMPLE, params) is True


def test_candidate_filter_rejects_risk_stage():
    params = StrategyParams()
    bad = dict(SAMPLE, stageCode='AVOID')
    assert is_candidate(bad, params) is False


def test_candidate_filter_accepts_setup_stage_with_secondary_contract_start_lane():
    params = StrategyParams()
    item = dict(
        SAMPLE,
        currentStageCode='SETUP',
        stageCode='SETUP',
        primaryOpportunityLaneCode='ACCUMULATION',
        opportunityStructureCode='BASE_BREAKOUT',
        opportunityLanes={
            'lanes': [
                {'code': 'ACCUMULATION', 'score': 100},
                {'code': 'CONTRACT_START', 'score': 97},
            ]
        },
    )
    assert is_candidate(item, params) is True


def test_candidate_filter_accepts_probe_stage_with_relaxed_funding_and_oi_h1():
    params = StrategyParams(min_oi_h1=1.0, max_funding=0.0001)
    item = dict(
        SAMPLE,
        currentStageCode='PROBE',
        stageCode='PROBE',
        fundingRate=0.0001,
        oiWindows={'h1': 1.1, 'h24': 21.0},
        priceChangePercent=9.0,
    )
    assert is_candidate(item, params) is True


def test_candidate_filter_rejects_probe_stage_when_relaxed_funding_but_oi_h1_still_too_low():
    params = StrategyParams(min_oi_h1=1.0, max_funding=0.0001)
    item = dict(
        SAMPLE,
        currentStageCode='PROBE',
        stageCode='PROBE',
        fundingRate=0.0001,
        oiWindows={'h1': 0.2, 'h24': 5.0},
        priceChangePercent=5.0,
    )
    assert is_candidate(item, params) is False


def test_candidate_filter_rejects_when_contract_start_missing_from_all_lanes():
    params = StrategyParams()
    item = dict(
        SAMPLE,
        currentStageCode='SETUP',
        stageCode='SETUP',
        primaryOpportunityLaneCode='ACCUMULATION',
        opportunityStructureCode='BASE_BREAKOUT',
        opportunityLanes={
            'lanes': [
                {'code': 'ACCUMULATION', 'score': 100},
                {'code': 'DEX_LEAD', 'score': 60},
            ]
        },
    )
    assert is_candidate(item, params) is False


def test_rank_score_prefers_mild_negative_funding_and_confirmation_window():
    params = StrategyParams()
    score = rank_score(SAMPLE, params)
    assert score > 0.75


def test_paper_account_position_sizing_respects_caps():
    account = PaperAccount(initial_equity=1000.0)
    qty, notional, risk = account.size_position(entry_price=2.0, stop_price=1.9, risk_pct=0.01, max_notional=200.0)
    assert isclose(notional, 200.0)
    assert isclose(qty, 100.0)
    assert risk <= 10.01


def test_client_can_be_constructed():
    client = MichillClient()
    assert client.base_url == 'https://michill.ai'
