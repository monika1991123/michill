from michill_bot.notify import send_telegram_message


def test_send_telegram_message_missing_env(monkeypatch):
    monkeypatch.delenv('MICHILL_TELEGRAM_BOT_TOKEN', raising=False)
    monkeypatch.delenv('MICHILL_TELEGRAM_CHAT_ID', raising=False)
    result = send_telegram_message('hello')
    assert result['ok'] is False
    assert result['reason'] == 'missing_env'


def test_send_telegram_message_success(monkeypatch):
    monkeypatch.setenv('MICHILL_TELEGRAM_BOT_TOKEN', 'abc')
    monkeypatch.setenv('MICHILL_TELEGRAM_CHAT_ID', '123')

    class Resp:
        ok = True
        status_code = 200
        def json(self):
            return {'ok': True, 'result': {'message_id': 1}}

    captured = {}

    def fake_post(url, json, timeout):
        captured['url'] = url
        captured['json'] = json
        captured['timeout'] = timeout
        return Resp()

    monkeypatch.setattr('michill_bot.notify.requests.post', fake_post)
    result = send_telegram_message('ping')
    assert result['ok'] is True
    assert captured['url'] == 'https://api.telegram.org/botabc/sendMessage'
    assert captured['json']['chat_id'] == '123'
    assert captured['json']['text'] == 'ping'


def test_send_telegram_message_splits_long_messages(monkeypatch):
    monkeypatch.setenv('MICHILL_TELEGRAM_BOT_TOKEN', 'abc')
    monkeypatch.setenv('MICHILL_TELEGRAM_CHAT_ID', '123')

    class Resp:
        ok = True
        status_code = 200
        def json(self):
            return {'ok': True, 'result': {'message_id': 1}}

    sent_texts = []

    def fake_post(url, json, timeout):
        sent_texts.append(json['text'])
        return Resp()

    monkeypatch.setattr('michill_bot.notify.requests.post', fake_post)
    result = send_telegram_message('A' * 5000)
    assert result['ok'] is True
    assert result['parts'] == 2
    assert len(sent_texts) == 2
    assert all(len(text) <= 4096 for text in sent_texts)
