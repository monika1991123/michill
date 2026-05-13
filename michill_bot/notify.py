import os
import requests

TELEGRAM_MESSAGE_LIMIT = 4096


def _split_telegram_message(text: str, limit: int = TELEGRAM_MESSAGE_LIMIT) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts = []
    current = ''
    for line in text.splitlines(keepends=True):
        if len(line) > limit:
            if current:
                parts.append(current)
                current = ''
            for start in range(0, len(line), limit):
                parts.append(line[start:start + limit])
            continue
        if len(current) + len(line) > limit:
            parts.append(current)
            current = line
        else:
            current += line
    if current:
        parts.append(current)
    return parts


def send_telegram_message(text: str) -> dict:
    token = os.getenv('MICHILL_TELEGRAM_BOT_TOKEN', '').strip()
    chat_id = os.getenv('MICHILL_TELEGRAM_CHAT_ID', '').strip()
    if not token or not chat_id:
        return {'ok': False, 'reason': 'missing_env'}
    url = f'https://api.telegram.org/bot{token}/sendMessage'
    results = []
    for part in _split_telegram_message(text):
        resp = requests.post(url, json={'chat_id': chat_id, 'text': part}, timeout=20)
        try:
            data = resp.json()
        except Exception:
            data = {'ok': False, 'status_code': resp.status_code, 'text': resp.text[:500]}
        results.append({'ok': resp.ok and data.get('ok', False), 'status_code': resp.status_code, 'data': data})
        if not results[-1]['ok']:
            break
    result = dict(results[-1])
    result['parts'] = len(results)
    if len(results) > 1:
        result['results'] = results
        result['ok'] = all(item['ok'] for item in results)
    return result
