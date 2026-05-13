import os
from dataclasses import dataclass

import requests

from michill_bot.config import ModelConfig


@dataclass
class LLMClientResponse:
    content: str
    raw: dict


class OpenAICompatibleLLMClient:
    def __init__(self, model_config: ModelConfig):
        self.model_config = model_config
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        api_key = os.getenv(model_config.api_key_env, '').strip() or os.getenv('OPENAI_API_KEY', '').strip()
        if api_key:
            self.session.headers['Authorization'] = f'Bearer {api_key}'

    def chat(self, messages: list[dict], temperature: float = 0.2, max_tokens: int = 1200) -> LLMClientResponse:
        base_url = (self.model_config.base_url or os.getenv('BASE_URL', '')).strip()
        url = f"{base_url.rstrip('/')}/chat/completions"
        payload = {
            'model': self.model_config.default,
            'messages': messages,
            'temperature': temperature,
            'max_tokens': max_tokens,
        }
        response = None
        for attempt in range(2):
            try:
                response = self.session.post(url, json=payload, timeout=self.model_config.timeout_seconds)
                break
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                if attempt == 1:
                    raise
        response.raise_for_status()
        data = response.json()
        content = data['choices'][0]['message']['content']
        return LLMClientResponse(content=content, raw=data)
