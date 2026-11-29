"""
External API clients for fetching sports data.
"""

import httpx
from typing import Optional, Dict, List, Any
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class TheOddsAPIClient:
    """Client for The Odds API (https://the-odds-api.com)."""

    BASE_URL = "https://api.the-odds-api.com/v4"

    def __init__(self, api_key: str = settings.THE_ODDS_API_KEY):
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def get_sports(self) -> Optional[List[Dict[str, Any]]]:
        """Get available sports from The Odds API."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/sports",
                params={"apiKey": self.api_key},
            )
            response.raise_for_status()
            data = response.json()
            return data.get("data", [])
        except httpx.HTTPError as e:
            logger.error(f"The Odds API error fetching sports: {e}")
            return None

    async def get_odds(
        self,
        sport_key: str,
        markets: str = "h2h",
        odds_format: str = "decimal",
        region: str = "us",
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get odds for a specific sport.

        Args:
            sport_key: Sport key from The Odds API (e.g., 'soccer_epl')
            markets: Comma-separated markets (e.g., 'h2h,spreads,totals')
            odds_format: 'decimal' or 'american'
            region: 'us', 'eu', 'au', 'us2', 'us3', 'us4'

        Returns:
            List of events with odds or None if error
        """
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/sports/{sport_key}/odds",
                params={
                    "apiKey": self.api_key,
                    "markets": markets,
                    "odds_format": odds_format,
                    "region": region,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("data", [])
        except httpx.HTTPError as e:
            logger.error(f"The Odds API error fetching odds for {sport_key}: {e}")
            return None

    async def get_event_odds(
        self, sport_key: str, event_id: str, markets: str = "h2h", odds_format: str = "decimal"
    ) -> Optional[Dict[str, Any]]:
        """Get odds for a specific event."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/sports/{sport_key}/events/{event_id}/odds",
                params={
                    "apiKey": self.api_key,
                    "markets": markets,
                    "odds_format": odds_format,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("data")
        except httpx.HTTPError as e:
            logger.error(f"The Odds API error fetching event odds: {e}")
            return None


class APISpectsClient:
    """Client for API-Sports (https://api-sports.io)."""

    BASE_URL = "https://v1.api-football.com"

    def __init__(self, api_key: str = settings.API_SPORTS_KEY):
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            headers={"x-apisports-key": api_key},
            timeout=10.0,
        )

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def get_fixtures(
        self, league_id: int, season: int, limit: int = 100
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get fixtures (events) for a league.

        Args:
            league_id: League ID in API-Sports
            season: Season year
            limit: Max results

        Returns:
            List of fixtures or None if error
        """
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/fixtures",
                params={
                    "league": league_id,
                    "season": season,
                    "limit": limit,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", [])
        except httpx.HTTPError as e:
            logger.error(f"API-Sports error fetching fixtures: {e}")
            return None

    async def get_fixture(self, fixture_id: int) -> Optional[Dict[str, Any]]:
        """Get details for a specific fixture."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/fixtures",
                params={"id": fixture_id},
            )
            response.raise_for_status()
            data = response.json()
            response_data = data.get("response", [])
            return response_data[0] if response_data else None
        except httpx.HTTPError as e:
            logger.error(f"API-Sports error fetching fixture: {e}")
            return None

    async def get_teams(self, league_id: int, season: int) -> Optional[List[Dict[str, Any]]]:
        """Get teams for a league."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/teams",
                params={
                    "league": league_id,
                    "season": season,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", [])
        except httpx.HTTPError as e:
            logger.error(f"API-Sports error fetching teams: {e}")
            return None

    async def get_statistics(self, fixture_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed statistics for a fixture."""
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/fixtures/statistics",
                params={"fixture": fixture_id},
            )
            response.raise_for_status()
            data = response.json()
            response_data = data.get("response", [])
            return response_data if response_data else None
        except httpx.HTTPError as e:
            logger.error(f"API-Sports error fetching statistics: {e}")
            return None


class ExternalAPIPool:
    """Pool of external API clients."""

    def __init__(self):
        self.odds_api = TheOddsAPIClient()
        self.sports_api = APISpectsClient()

    async def close_all(self):
        """Close all API clients."""
        await self.odds_api.close()
        await self.sports_api.close()


# Global API pool instance
_api_pool: Optional[ExternalAPIPool] = None


async def get_api_pool() -> ExternalAPIPool:
    """Get or create the global API pool."""
    global _api_pool
    if _api_pool is None:
        _api_pool = ExternalAPIPool()
    return _api_pool
