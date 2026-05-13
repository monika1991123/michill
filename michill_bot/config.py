from dataclasses import dataclass
from pathlib import Path


@dataclass
class ModelConfig:
    default: str
    provider: str
    base_url: str
    api_key_env: str = 'OPENAI_API_KEY'
    timeout_seconds: int = 30


@dataclass
class AppConfig:
    model: ModelConfig


def _parse_scalar(value: str):
    text = value.strip()
    if text == '':
        return ''
    if text.lower() in {'true', 'false'}:
        return text.lower() == 'true'
    try:
        if '.' in text:
            return float(text)
        return int(text)
    except ValueError:
        return text.strip('"').strip("'")


def _parse_simple_yaml(text: str) -> dict:
    root: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root)]
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith('#'):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(' '))
        line = raw_line.strip()
        key, sep, value = line.partition(':')
        if not sep:
            raise ValueError(f'Invalid config line: {raw_line}')
        while indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if value.strip() == '':
            node: dict = {}
            parent[key.strip()] = node
            stack.append((indent, node))
        else:
            parent[key.strip()] = _parse_scalar(value)
    return root


def load_config(path: str | Path) -> AppConfig:
    raw = _parse_simple_yaml(Path(path).read_text(encoding='utf-8'))
    model_raw = raw.get('model', {})
    model = ModelConfig(
        default=str(model_raw.get('default', '')),
        provider=str(model_raw.get('provider', '')),
        base_url=str(model_raw.get('base_url', '')).strip(),
        api_key_env=str(model_raw.get('api_key_env', 'OPENAI_API_KEY')),
        timeout_seconds=int(model_raw.get('timeout_seconds', 30)),
    )
    return AppConfig(model=model)
