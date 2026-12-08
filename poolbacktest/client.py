"""CoinGecko Pro API client with source-tagged responses.

Every response is wrapped with the endpoint that produced it and the UTC
fetch time, so reports can cite each figure to its source. The API key is
read from the COINGECKO_API_KEY environment variable and sent only as the
x-cg-pro-api-key header. It is never logged or stored.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = os.environ.get("COINGECKO_BASE_URL", "https://pro-api.coingecko.com/api/v3")
CACHE_TTL_SECONDS = int(os.environ.get("POOLBACKTEST_CACHE_TTL", "300"))
NETWORK = "solana"


class ApiError(RuntimeError):
    pass


@dataclass
class Sourced:
    """A payload plus where it came from."""

    data: object
    endpoint: str
    fetched_at: str  # ISO-8601 UTC

    def cite(self) -> str:
        return f"`GET {self.endpoint}` @ {self.fetched_at}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, cache_dir: str | Path | None = None):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.cache_dir = Path(cache_dir) if cache_dir else Path(".poolbacktest-cache")
        self._calls = 0

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    @property
    def calls(self) -> int:
        return self._calls

    def get(self, path: str, params: dict | None = None, use_cache: bool = True) -> Sourced:
        query = urllib.parse.urlencode(params or {})
        endpoint = f"{path}?{query}" if query else path
        cache_file = self._cache_path(endpoint)
        if use_cache and cache_file.exists():
            age = time.time() - cache_file.stat().st_mtime
            if age < CACHE_TTL_SECONDS:
                payload = json.loads(cache_file.read_text(encoding="utf-8"))
                return Sourced(payload["data"], endpoint, payload["fetched_at"])
        if not self.configured:
            raise ApiError(
                "COINGECKO_API_KEY is not set. Copy .env.example to .env and add your key, "
                "or export COINGECKO_API_KEY."
            )
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        req = urllib.request.Request(
            url,
            headers={
                "x-cg-pro-api-key": self.api_key,
                "accept": "application/json",
                "user-agent": "poolbacktest/1.0",
            },
        )
        self._calls += 1
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            raise ApiError(f"CoinGecko HTTP {e.code} on {path}: {body}") from e
        except urllib.error.URLError as e:
            raise ApiError(f"CoinGecko request failed on {path}: {e.reason}") from e
        fetched_at = _now_iso()
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(
            json.dumps({"data": data, "fetched_at": fetched_at}), encoding="utf-8"
        )
        return Sourced(data, endpoint, fetched_at)

    def _cache_path(self, endpoint: str) -> Path:
        digest = hashlib.sha256(endpoint.encode("utf-8")).hexdigest()[:24]
        return self.cache_dir / f"{digest}.json"

    # -- Endpoint helpers -------------------------------------------------
    def ping(self) -> Sourced:
        return self.get("/ping", use_cache=False)

    def pool(self, address: str) -> Sourced:
        """Pool detail: name, reserve_in_usd, token prices, DEX."""
        return self.get(f"/onchain/networks/{NETWORK}/pools/{address}")

    def pool_ohlcv(self, address: str, timeframe: str = "hour", aggregate: int = 1,
                   limit: int = 1000) -> Sourced:
        """OHLCV candles for a pool. API returns newest-first [ts,o,h,l,c,v]."""
        return self.get(
            f"/onchain/networks/{NETWORK}/pools/{address}/ohlcv/{timeframe}",
            {"aggregate": str(aggregate), "limit": str(limit)},
        )

    def trending_pools(self) -> Sourced:
        return self.get(f"/onchain/networks/{NETWORK}/trending_pools")

    def token_pools(self, mint: str) -> Sourced:
        """All pools for a token mint, used to resolve a mint to its top pool."""
        return self.get(f"/onchain/networks/{NETWORK}/tokens/{mint}/pools")
