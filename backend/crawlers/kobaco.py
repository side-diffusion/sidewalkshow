from __future__ import annotations

import asyncio
import logging
import re
from datetime import date, datetime
from typing import Callable, Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from crawlers.base import BaseCrawler
from models import RawAdData

logger = logging.getLogger(__name__)

BASE_URL = "https://www.kobaco.co.kr"
# KOBACO 광고박물관 / 공익광고 목록
LIST_PATH = "/site/kobaco/01_business/02_public_ad/list.do"


class KobacoCrawler(BaseCrawler):
    """
    Crawls kobaco.co.kr (Korea Broadcasting Advertising Corp)
    for public service ad copy using httpx + BeautifulSoup.
    """

    @property
    def site_id(self) -> str:
        return "kobaco"

    @property
    def site_name(self) -> str:
        return "KOBACO"

    async def crawl(
        self,
        *,
        limit: int = 50,
        since_date: Optional[date] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[RawAdData]:
        results: list[RawAdData] = []

        async with httpx.AsyncClient(
            headers=self.HEADERS,
            follow_redirects=True,
            timeout=20.0,
        ) as client:
            detail_links = await self._collect_links(client, limit, since_date)
            total = len(detail_links)
            logger.info("[kobaco] Collected %d ad links", total)

            for idx, (url, meta) in enumerate(detail_links):
                try:
                    raw = await self._scrape_detail(client, url, meta)
                    if raw:
                        results.append(raw)
                    if progress_callback:
                        progress_callback(idx + 1, total)
                    await asyncio.sleep(self.REQUEST_DELAY)
                except Exception as exc:
                    logger.warning("[kobaco] Failed to scrape %s: %s", url, exc)

        return results

    # ------------------------------------------------------------------ #

    async def _collect_links(
        self,
        client: httpx.AsyncClient,
        limit: int,
        since_date: Optional[date],
    ) -> list[tuple[str, dict]]:
        collected: list[tuple[str, dict]] = []
        page_num = 1

        while len(collected) < limit:
            params = {"pageIndex": page_num, "searchCondition": "", "searchKeyword": ""}
            try:
                resp = await self._get_with_retry(
                    client, BASE_URL + LIST_PATH, params=params
                )
            except RuntimeError as exc:
                logger.error("[kobaco] Could not load list page %d: %s", page_num, exc)
                break

            soup = BeautifulSoup(resp.text, "lxml")
            items = soup.select("ul.list li, table tbody tr, .board_list tbody tr")

            if not items:
                break

            stop = False
            for item in items:
                if len(collected) >= limit:
                    break

                link_el = item.select_one("a[href]")
                if not link_el:
                    continue

                href = link_el["href"]
                full_url = href if href.startswith("http") else urljoin(BASE_URL, href)

                # Parse date from listing
                date_el = item.select_one("td.date, span.date, .td_date")
                aired_date: Optional[date] = None
                if date_el:
                    aired_date = _parse_date(date_el.get_text(strip=True))

                if since_date and aired_date and aired_date < since_date:
                    stop = True
                    break

                title_el = item.select_one("td.title a, .td_title a, .subject a")
                title = title_el.get_text(strip=True) if title_el else link_el.get_text(strip=True)

                collected.append((full_url, {"title": title, "aired_date": aired_date}))

            if stop or not items:
                break

            # Check next page
            next_el = soup.select_one("a.next, .pagination a[title='다음']")
            if not next_el:
                break

            page_num += 1
            await asyncio.sleep(self.REQUEST_DELAY)

        return collected[:limit]

    async def _scrape_detail(
        self,
        client: httpx.AsyncClient,
        url: str,
        meta: dict,
    ) -> Optional[RawAdData]:
        try:
            resp = await self._get_with_retry(client, url)
        except RuntimeError as exc:
            logger.warning("[kobaco] %s", exc)
            return None

        soup = BeautifulSoup(resp.text, "lxml")

        # Brand / Product
        brand_el = soup.select_one(".advertiser, .brand_name, .adv_nm, h3.title")
        brand = brand_el.get_text(strip=True) if brand_el else "KOBACO"

        title_el = soup.select_one(".view_title, h2.title, .board_view h3")
        product = (
            title_el.get_text(strip=True)
            if title_el
            else meta.get("title", "공익광고")
        )

        # Copy text
        copy_text = ""
        for selector in [".ad_copy", ".copy_area", ".content p", ".view_content p", ".board_view_content p"]:
            els = soup.select(selector)
            if els:
                texts = [el.get_text(strip=True) for el in els if el.get_text(strip=True)]
                copy_text = " / ".join(texts)
                if copy_text:
                    break

        if not copy_text:
            # Last-resort: grab all visible text from content area
            content_el = soup.select_one(".view_content, .board_view_content, .content_area")
            if content_el:
                copy_text = _clean_text(content_el.get_text(separator=" "))

        if not copy_text:
            return None

        aired_date = meta.get("aired_date")

        return RawAdData(
            source_site="kobaco",
            brand=brand,
            product=product,
            copy_text=_clean_text(copy_text),
            aired_date=aired_date,
            source_url=url,
        )


# ------------------------------------------------------------------ #

def _parse_date(text: str) -> Optional[date]:
    text = text.strip()
    for fmt in ("%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    m = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def _clean_text(text: str) -> str:
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()
