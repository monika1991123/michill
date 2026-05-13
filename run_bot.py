import json
from pathlib import Path

from michill_bot.client import MichillClient
from michill_bot.strategy import StrategyParams, is_candidate, rank_score


def main():
    client = MichillClient()
    params = StrategyParams()
    summary = client.summary()
    early = summary.get('earlyRadar', [])
    ranked = []
    for item in early:
        enriched = dict(item)
        enriched['price'] = enriched.get('price') or enriched.get('currentPrice') or 0.0
        if is_candidate(enriched, params):
            enriched['botScore'] = rank_score(enriched, params)
            ranked.append(enriched)
    ranked.sort(key=lambda x: x['botScore'], reverse=True)
    out = {
        'generatedAt': summary.get('generatedAt'),
        'source': 'michill.ai/api/summary',
        'candidateCount': len(ranked),
        'topCandidates': ranked[:10],
    }
    out_dir = Path('artifacts')
    out_dir.mkdir(exist_ok=True)
    target = out_dir / 'latest_candidates.json'
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(target.resolve())
    print(json.dumps(out, ensure_ascii=False, indent=2)[:4000])


if __name__ == '__main__':
    main()
