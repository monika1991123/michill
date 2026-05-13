import requests

from michill_bot.config import ModelConfig
from michill_bot.llm_client import OpenAICompatibleLLMClient


def test_llm_client_retries_once_after_timeout(monkeypatch):
    config = ModelConfig(
        default='gpt-test',
        provider='custom',
        base_url='http://localhost:8080/v1',
        timeout_seconds=30,
    )
    client = OpenAICompatibleLLMClient(config)
    calls = []

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return {'choices': [{'message': {'content': '{"actions":[],"notes":"ok"}'}}]}

    def fake_post(url, json, timeout):
        calls.append((url, json, timeout))
        if len(calls) == 1:
            raise requests.exceptions.Timeout('read timed out')
        return Resp()

    monkeypatch.setattr(client.session, 'post', fake_post)
    result = client.chat([{'role': 'user', 'content': 'ping'}])
    assert result.content == '{"actions":[],"notes":"ok"}'
    assert len(calls) == 2
