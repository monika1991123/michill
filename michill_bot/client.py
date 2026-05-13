import requests


class MichillClient:
    def __init__(self, base_url: str = 'https://michill.ai'):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})

    def summary(self) -> dict:
        return self.session.get(f'{self.base_url}/api/summary', timeout=20).json()

    def ticker_search(self, ticker: str) -> dict:
        return self.session.get(f'{self.base_url}/api/ticker-search', params={'q': ticker}, timeout=20).json()
