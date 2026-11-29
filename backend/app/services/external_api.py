"""
External API clients for fetching sports betting data from Kalshi and Polymarket.
"""

import httpx
from typing import Optional, Dict, List, Any
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class KalshiClient:
    """Client for Kalshi Trade API (https://kalshi.com/api)."""

    BASE_URL = "https://external-api.kalshi.com/trade-api/v2"

    def __init__(self, api_key: str = settings.KALSHI_API_KEY):
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
            timeout=10.0,
        )

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def get_exchange_status(self) -> Optional[Dict[str, Any]]:
        """Get exchange status."""
        try:
            response = await self.client.get(f"{self.BASE_URL}/exchange/status")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Kalshi error fetching exchange status: {e}")
            return None

    async def get_markets(self, limit: int = 100) -> Optional[List[Dict[str, Any]]]:
        """Get available markets from Kalshi."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/markets",
                params={"limit": limit, "status": "open"},
            )
            response.raise_for_status()
            data = response.json()
            return data.get("markets", [])
        except httpx.HTTPError as e:
            logger.error(f"Kalshi error fetching markets: {e}")
            return None

    async def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Get details for a specific market."""
        try:
            response = await self.client.get(f"{self.BASE_URL}/markets/{market_id}")
            response.raise_for_status()
            data = response.json()
            return data.get("market")
        except httpx.HTTPError as e:
            logger.error(f"Kalshi error fetching market {market_id}: {e}")
            return None

    async def get_order_book(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Get order book for a market."""
        try:
            response = await self.client.get(f"{self.BASE_URL}/markets/{market_id}/order_book")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Kalshi error fetching order book for {market_id}: {e}")
            return None


class PolymarketClient:
    """Client for Polymarket Data API (https://polymarket.com)."""

    BASE_URL = "https://data-api.polymarket.com/v2"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def get_markets(self, limit: int = 100, offset: int = 0) -> Optional[List[Dict[str, Any]]]:
        """Get available markets from Polymarket."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/markets",
                params={"limit": limit, "offset": offset},
            )
            response.raise_for_status()
            data = response.json()
            return data.get("data", []) if isinstance(data, dict) else data
        except httpx.HTTPError as e:
            logger.error(f"Polymarket error fetching markets: {e}")
            return None

    async def get_market(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Get details for a specific market."""
        try:
            response = await self.client.get(f"{self.BASE_URL}/markets/{market_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Polymarket error fetching market {market_id}: {e}")
            return None

    async def get_positions(self, user_address: str, limit: int = 100) -> Optional[List[Dict[str, Any]]]:
        """Get positions for a user address."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/positions",
                params={"user": user_address, "limit": limit},
            )
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, list) else data.get("data", [])
        except httpx.HTTPError as e:
            logger.error(f"Polymarket error fetching positions for {user_address}: {e}")
            return None

    async def get_order_book(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Get order book for a market."""
        try:
            response = await self.client.get(f"{self.BASE_URL}/markets/{market_id}/book")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Polymarket error fetching order book for {market_id}: {e}")
            return None


class ExternalAPIPool:
    """Pool of external API clients."""

    def __init__(self):
        self.kalshi = KalshiClient()
        self.polymarket = PolymarketClient()

    async def close_all(self):
        """Close all API clients."""
        await self.kalshi.close()
        await self.polymarket.close()


# Global API pool instance
_api_pool: Optional[ExternalAPIPool] = None


async def get_api_pool() -> ExternalAPIPool:
    """Get or create the global API pool."""
    global _api_pool
    if _api_pool is None:
        _api_pool = ExternalAPIPool()
    return _api_pool
