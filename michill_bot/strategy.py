from dataclasses import dataclass

def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def window_bonus(value: float, low: float = 2.0, high: float = 12.0) -> float:
    if value < -8 or value > 25:
        return 0.0
    if low <= value <= high:
        return 1.0
    if value < low:
        return clamp01((value + 8) / (low + 8))
    return clamp01((25 - value) / (25 - high))


@dataclass
class StrategyParams:
    threshold_score: float = 70.0
    min_funding: float = -0.00025
    max_funding: float = 0.00010
    min_oi_h1: float = 4.0
    min_oi_24: float = 0.0
    max_oi_24: float = 45.0
    min_price_24h: float = -8.0
    max_price_24h: float = 18.0
    w_lane: float = 0.28
    w_oi1h: float = 0.18
    w_oi24h: float = 0.14
    w_heat: float = 0.14
    w_mentions: float = 0.10
    w_authors: float = 0.06
    w_price: float = 0.06
    w_funding: float = 0.04


def funding_bonus(rate: float) -> float:
    if -0.00015 <= rate <= 0:
        return 1.0
    if -0.00025 <= rate < -0.00015:
        return 0.8
    if 0 < rate <= 0.0001:
        return 0.55
    return 0.0


def _has_contract_start_lane(item: dict) -> bool:
    primary_lane = item.get('primaryOpportunityLaneCode') or item.get('opportunityStructureCode')
    if primary_lane == 'CONTRACT_START':
        return True
    opportunity_lanes = item.get('opportunityLanes') or {}
    lanes = opportunity_lanes.get('lanes') if isinstance(opportunity_lanes, dict) else []
    for lane in lanes or []:
        if isinstance(lane, dict) and lane.get('code') == 'CONTRACT_START':
            return True
    return False


def is_candidate(item: dict, params: StrategyParams) -> bool:
    stage = item.get('currentStageCode') or item.get('stageCode')
    if stage not in {'TEST', 'WAIT_CONFIRMATION', 'FOLLOWABLE', 'WAIT_PULLBACK', 'SETUP', 'PROBE'}:
        return False
    if (item.get('directionCode') or '').upper() != 'LONG':
        return False
    if not _has_contract_start_lane(item):
        return False
    if float(item.get('primaryOpportunityScore') or 0.0) < params.threshold_score:
        return False
    funding = float(item.get('fundingRate') or 0.0)
    if not (params.min_funding <= funding <= params.max_funding):
        return False
    oi = item.get('oiWindows') or item.get('oi') or {}
    oi_h1 = float(oi.get('h1') or 0.0)
    oi_h24 = float(oi.get('h24') or 0.0)
    if oi_h1 < params.min_oi_h1 or not (params.min_oi_24 <= oi_h24 <= params.max_oi_24):
        return False
    px24 = float(item.get('priceChangePercent', item.get('price24h', 0.0)) or 0.0)
    if not (params.min_price_24h <= px24 <= params.max_price_24h):
        return False
    if (item.get('layerCode') or '').upper() == 'RISK':
        return False
    if (item.get('stageCode') or '').upper() == 'AVOID':
        return False
    return True


def rank_score(item: dict, params: StrategyParams) -> float:
    oi = item.get('oiWindows') or item.get('oi') or {}
    oi_h1 = float(oi.get('h1') or 0.0)
    oi_h24 = float(oi.get('h24') or 0.0)
    heat = float(item.get('heatScore') or 0.0)
    mentions = float(item.get('mentions') or 0.0)
    authors = float(item.get('uniqueAuthors') or 0.0)
    lane_score = float(item.get('primaryOpportunityScore') or 0.0)
    px24 = float(item.get('priceChangePercent', item.get('price24h', 0.0)) or 0.0)
    funding = float(item.get('fundingRate') or 0.0)
    score = (
        params.w_lane * clamp01(lane_score / 100.0)
        + params.w_oi1h * clamp01(oi_h1 / 12.0)
        + params.w_oi24h * clamp01(oi_h24 / 25.0)
        + params.w_heat * clamp01(heat / 3000.0)
        + params.w_mentions * clamp01(mentions / 20.0)
        + params.w_authors * clamp01(authors / 20.0)
        + params.w_price * window_bonus(px24)
        + params.w_funding * funding_bonus(funding)
    )
    return round(score, 6)
