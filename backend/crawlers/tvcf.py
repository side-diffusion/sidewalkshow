from __future__ import annotations

import asyncio
import logging
import re
from datetime import date, datetime
from typing import AsyncGenerator, Callable, Optional

from playwright.async_api import async_playwright, Page, TimeoutError as PWTimeout

from crawlers.base import BaseCrawler
from models import RawAdData

logger = logging.getLogger(__name__)

BASE_URL = "https://www.tvcf.co.kr"
LIST_URL = f"{BASE_URL}/AdList/Index.aspx"


class TvcfCrawler(BaseCrawler):
    """
    Crawls tvcf.co.kr using Playwright (JS-rendered SPA).
    Extracts brand, product, copy text, air date, and detail URL.
    """

    @property
    def site_id(self) -> str:
        return "tvcf"

    @property
    def site_name(self) -> str:
        return "TVCF"

    async def crawl(
        self,
        *,
        limit: int = 50,
        since_date: Optional[date] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[RawAdData]:
        results: list[RawAdData] = []

        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=self.HEADERS["User-Agent"],
                locale="ko-KR",
                extra_http_headers={"Accept-Language": "ko-KR,ko;q=0.9"},
            )
            page = await context.new_page()

            try:
                ad_links = await self._collect_ad_links(page, limit, since_date)
                total = len(ad_links)
                logger.info("[tvcf] Collected %d ad links", total)

                for idx, (link, meta) in enumerate(ad_links):
                    try:
                        raw = await self._scrape_detail(page, link, meta)
                        if raw:
                            results.append(raw)
                        if progress_callback:
                            progress_callback(idx + 1, total)
                        await asyncio.sleep(self.REQUEST_DELAY)
                    except Exception as exc:
                        logger.warning("[tvcf] Failed to scrape %s: %s", link, exc)

            finally:
                await browser.close()

        return results

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    async def _collect_ad_links(
        self,
        page: Page,
        limit: int,
        since_date: Optional[date],
    ) -> list[tuple[str, dict]]:
        """Navigate paginated list and collect (url, meta) tuples."""
        collected: list[tuple[str, dict]] = []

        try:
            await page.goto(LIST_URL, wait_until="networkidle", timeout=30_000)
        except PWTimeout:
            await page.goto(LIST_URL, wait_until="domcontentloaded", timeout=30_000)

        page_num = 1
        while len(collected) < limit:
            await page.wait_for_selector(".ad_list", timeout=15_000)
            items = await page.query_selector_all(".ad_list li, .adlist_wrap li, li.ad-item")

            # Fallback: try generic link selectors if specific ones are empty
            if not items:
                items = await page.query_selector_all("ul.list li")

            for item in items:
                if len(collected) >= limit:
                    break

                link_el = await item.query_selector("a")
                if not link_el:
                    continue

                href = await link_el.get_attribute("href") or ""
                if not href:
                    continue
                full_url = href if href.startswith("http") else f"{BASE_URL}{href}"

                # Extract date from listing if available
                date_el = await item.query_selector(".date, .ad_date, span.date")
                aired_date: Optional[date] = None
                if date_el:
                    date_text = (await date_el.inner_text()).strip()
                    aired_date = _parse_date(date_text)

                if since_date and aired_date and aired_date < since_date:
                    # Items are typically sorted newest-first; stop early
                    return collected

                brand_el = await item.query_selector(".brand, .ad_brand, .advertiser")
                brand = (await brand_el.inner_text()).strip() if brand_el else ""

                collected.append((full_url, {"brand": brand, "aired_date": aired_date}))

            # Try to navigate to next page
            next_btn = await page.query_selector("a.next, .pagination .next, a[title='다음']")
            if not next_btn or len(collected) >= limit:
                break

            await next_btn.click()
            await page.wait_for_load_state("networkidle", timeout=15_000)
            page_num += 1
            await asyncio.sleep(self.REQUEST_DELAY)

        return collected[:limit]

    async def _scrape_detail(
        self,
        page: Page,
        url: str,
        meta: dict,
    ) -> Optional[RawAdData]:
        """Scrape a single ad detail page for copy text."""
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=20_000)
        except PWTimeout:
            logger.warning("[tvcf] Timeout loading detail: %s", url)
            return None

        # ---- Brand / Product ----
        brand = meta.get("brand", "")
        if not brand:
            brand_el = await page.query_selector(".brand_name, h2.brand, .advertiser_name, .adv_name")
            brand = (await brand_el.inner_text()).strip() if brand_el else "Unknown"

        product_el = await page.query_selector(".product_name, .ad_title, h1.title, .adtitle")
        product = (await product_el.inner_text()).strip() if product_el else ""

        # ---- Copy text (priority order) ----
        copy_text = ""

        # 1. Dedicated copy field
        for selector in [".ad_copy", ".copy_text", ".cf_copy", ".ad_script", ".caption"]:
            el = await page.query_selector(selector)
            if el:
                copy_text = (await el.inner_text()).strip()
                if copy_text:
                    break

        # 2. Fallback: <p> tags near the title area
        if not copy_text:
            paras = await page.query_selector_all(".ad_detail p, .content_area p, .detail_wrap p")
            texts = [
                (await p.inner_text()).strip()
                for p in paras
                if await p.inner_text()
            ]
            copy_text = " / ".join(t for t in texts if len(t) > 2)

        if not copy_text:
            logger.debug("[tvcf] No copy text found at %s", url)
            return None

        aired_date = meta.get("aired_date")
        if not aired_date:
            date_el = await page.query_selector(".air_date, .on_air, .date")
            if date_el:
                aired_date = _parse_date((await date_el.inner_text()).strip())

        return RawAdData(
            source_site="tvcf",
            brand=brand,
            product=product,
            copy_text=_clean_text(copy_text),
            aired_date=aired_date,
            source_url=url,
        )


# ------------------------------------------------------------------ #
# Utility functions
# ------------------------------------------------------------------ #

def _parse_date(text: str) -> Optional[date]:
    """Parse Korean date strings like '2024.03.15' or '2024-03-15'."""
    text = text.strip()
    for fmt in ("%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d", "%Y년 %m월 %d일"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    # Try extracting digits
    m = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    return None


def _clean_text(text: str) -> str:
    """Normalize whitespace and remove junk characters."""
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()
