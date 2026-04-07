from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import date
from typing import AsyncIterator, Optional

import httpx

from models import RawAdData

logger = logging.getLogger(__name__)


class BaseCrawler(ABC):
    """Abstract base crawler with retry logic and rate limiting."""

    MAX_RETRIES: int = 3
    BACKOFF_BASE: float = 2.0
    REQUEST_DELAY: float = 1.0  # seconds between requests

    HEADERS: dict[str, str] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    @property
    @abstractmethod
    def site_id(self) -> str:
        """Unique site identifier (e.g. 'tvcf')."""

    @property
    @abstractmethod
    def site_name(self) -> str:
        """Human-readable site name."""

    @abstractmethod
    async def crawl(
        self,
        *,
        limit: int,
        since_date: Optional[date],
        progress_callback: Optional[AsyncIterator] = None,
    ) -> list[RawAdData]:
        """Crawl the site and return raw ad data."""

    # ------------------------------------------------------------------ #
    # Shared helpers
    # ------------------------------------------------------------------ #

    async def _get_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
        **kwargs,
    ) -> httpx.Response:
        """GET with exponential backoff retry."""
        last_exc: Exception | None = None
        for attempt in range(self.MAX_RETRIES):
            try:
                await asyncio.sleep(self.REQUEST_DELAY * attempt)
                resp = await client.get(url, **kwargs)
                resp.raise_for_status()
                return resp
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last_exc = exc
                wait = self.BACKOFF_BASE ** attempt
                logger.warning(
                    "[%s] Attempt %d failed for %s — retrying in %.1fs: %s",
                    self.site_id, attempt + 1, url, wait, exc,
                )
                await asyncio.sleep(wait)
        raise RuntimeError(
            f"[{self.site_id}] All {self.MAX_RETRIES} attempts failed for {url}"
        ) from last_exc
