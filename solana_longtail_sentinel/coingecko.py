"""CoinGecko API client.

Works with no key on the public API (rate-limited), with a free Demo key
(COINGECKO_API_KEY, header x-cg-demo-api-key), or with a Pro/Analyst key
(COINGECKO_PRO_API_KEY, header x-cg-pro-api-key, pro-api host).
Every response is returned as-is; callers keep the source URL so every
number the agent prints is traceable to CoinGecko data.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoError(RuntimeError):
    pass


class CoinGecko:
    def __init__(self, api_key: str | None = None, pro_key: str | None = None,
                 timeout: float = 20.0, retries: int = 3):
        self.api_key = api_key if api_key is not None else os.getenv("COINGECKO_API_KEY", "")
        self.pro_key = pro_key if pro_key is not None else os.getenv("COINGECKO_PRO_API_KEY", "")
        self.base = PRO_BASE if self.pro_key else PUBLIC_BASE
        self.timeout = timeout
        self.retries = retries
        self.last_url = ""

    def _headers(self) -> dict:
        h = {"accept": "application/json", "user-agent": "solana-longtail-sentinel/1.0"}
        if self.pro_key:
            h["x-cg-pro-api-key"] = self.pro_key
        elif self.api_key:
            h["x-cg-demo-api-key"] = self.api_key
        return h

    def get(self, path: str, params: dict | None = None):
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        self.last_url = url
        delay = 2.0
        for attempt in range(self.retries):
            req = urllib.request.Request(url, headers=self._headers())
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < self.retries - 1:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise CoinGeckoError(f"CoinGecko HTTP {e.code} for {path}") from e
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt < self.retries - 1:
                    time.sleep(delay)
                    continue
                raise CoinGeckoError(f"CoinGecko unreachable: {e}") from e
        raise CoinGeckoError("CoinGecko retries exhausted")

    # --- endpoints used by the agent -------------------------------------
    def ping(self):
        return self.get("/ping")

    def solana_markets(self, per_page: int = 50, page: int = 1):
        """Top Solana-ecosystem coins by market cap, with 1h/24h/7d moves."""
        return self.get("/coins/markets", {
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "price_change_percentage": "1h,24h,7d",
        })

    def trending(self):
        return self.get("/search/trending")

    def simple_price(self, ids: list[str]):
        return self.get("/simple/price", {
            "ids": ",".join(ids),
            "vs_currencies": "usd",
            "include_24hr_change": "true",
            "include_24hr_vol": "true",
            "include_market_cap": "true",
        })

    def coin(self, coin_id: str):
        return self.get(f"/coins/{coin_id}", {
            "localization": "false", "tickers": "false",
            "market_data": "true", "community_data": "false",
            "developer_data": "false",
        })

    def search(self, query: str):
        return self.get("/search", {"query": query})
