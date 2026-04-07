from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from sse_starlette.sse import EventSourceResponse

from crawlers import KobacoCrawler, TvcfCrawler
from crawlers.base import BaseCrawler
from models import (
    AdCopy,
    CrawlJobSummary,
    CrawlRequest,
    CrawlStatus,
    RawAdData,
    SiteInfo,
    SSEEvent,
)
from services.classifier import CopyClassifier
from services.exporter import export_to_excel

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s  %(message)s")
logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ #
# In-memory job store
# ------------------------------------------------------------------ #

_jobs: dict[str, CrawlJobSummary] = {}
_results: dict[str, list[AdCopy]] = {}
_event_queues: dict[str, asyncio.Queue] = {}

# ------------------------------------------------------------------ #
# Site registry
# ------------------------------------------------------------------ #

SITES: dict[str, SiteInfo] = {
    "tvcf": SiteInfo(
        id="tvcf",
        name="TVCF",
        url="https://www.tvcf.co.kr",
        description="대한민국 대표 TV CF 광고 데이터베이스",
    ),
    "kobaco": SiteInfo(
        id="kobaco",
        name="KOBACO",
        url="https://www.kobaco.co.kr",
        description="한국방송광고진흥공사 공익광고 아카이브",
    ),
}

CRAWLER_MAP: dict[str, type[BaseCrawler]] = {
    "tvcf": TvcfCrawler,
    "kobaco": KobacoCrawler,
}

# ------------------------------------------------------------------ #
# App
# ------------------------------------------------------------------ #


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Ad Copy Crawler API starting up")
    yield
    logger.info("Ad Copy Crawler API shutting down")


app = FastAPI(
    title="Ad Copy Crawler API",
    description="광고 카피 크롤링 및 Key/USP 분류 서비스",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------------ #
# Routes
# ------------------------------------------------------------------ #


@app.get("/api/sites", response_model=list[SiteInfo])
async def list_sites() -> list[SiteInfo]:
    """Return the list of crawlable sites."""
    return list(SITES.values())


@app.post("/api/crawl", response_model=CrawlJobSummary, status_code=202)
async def start_crawl(req: CrawlRequest) -> CrawlJobSummary:
    """
    Kick off a new crawl job asynchronously.
    Returns a job_id; stream progress via GET /api/crawl/{job_id}/stream.
    """
    # Validate sites
    unknown = [s for s in req.sites if s not in SITES]
    if unknown:
        raise HTTPException(400, f"Unknown sites: {unknown}")

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(500, "ANTHROPIC_API_KEY not configured")

    job_id = str(uuid.uuid4())
    job = CrawlJobSummary(job_id=job_id, status=CrawlStatus.PENDING)
    _jobs[job_id] = job
    _results[job_id] = []
    _event_queues[job_id] = asyncio.Queue()

    asyncio.create_task(_run_crawl(job_id, req, api_key))
    return job


@app.get("/api/crawl/{job_id}/stream")
async def stream_progress(job_id: str) -> EventSourceResponse:
    """SSE stream delivering real-time crawl progress events."""
    if job_id not in _jobs:
        raise HTTPException(404, "Job not found")

    async def event_generator() -> AsyncGenerator[dict, None]:
        q = _event_queues.get(job_id)
        if q is None:
            return
        while True:
            try:
                event: SSEEvent = await asyncio.wait_for(q.get(), timeout=30.0)
                yield {"data": event.model_dump_json()}
                if event.type in ("done", "error"):
                    break
            except asyncio.TimeoutError:
                # Heartbeat to keep connection alive
                yield {"data": json.dumps({"type": "heartbeat"})}

    return EventSourceResponse(event_generator())


@app.get("/api/crawl/{job_id}/results", response_model=list[AdCopy])
async def get_results(
    job_id: str,
    copy_type: Optional[str] = Query(None, description="Filter: key | usp | unknown"),
    search: Optional[str] = Query(None, description="Full-text search in copy_text"),
    site: Optional[str] = Query(None, description="Filter by site id"),
) -> list[AdCopy]:
    """Return classified ad copies for a completed (or in-progress) job."""
    if job_id not in _jobs:
        raise HTTPException(404, "Job not found")

    items = _results.get(job_id, [])

    if copy_type:
        items = [i for i in items if i.copy_type.value == copy_type]
    if site:
        items = [i for i in items if i.source_site == site]
    if search:
        q = search.lower()
        items = [
            i for i in items
            if q in i.copy_text.lower()
            or q in i.brand.lower()
            or q in i.product.lower()
        ]

    return items


@app.get("/api/crawl/{job_id}/status", response_model=CrawlJobSummary)
async def get_job_status(job_id: str) -> CrawlJobSummary:
    if job_id not in _jobs:
        raise HTTPException(404, "Job not found")
    return _jobs[job_id]


@app.get("/api/crawl/{job_id}/export")
async def export_excel(job_id: str) -> Response:
    """Export results as a styled .xlsx file."""
    if job_id not in _jobs:
        raise HTTPException(404, "Job not found")

    job = _jobs[job_id]
    if job.status not in (CrawlStatus.DONE, CrawlStatus.ERROR):
        raise HTTPException(409, "Job not yet complete")

    copies = _results.get(job_id, [])
    if not copies:
        raise HTTPException(404, "No results to export")

    xlsx_bytes = export_to_excel(copies)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ad_copy_{timestamp}.xlsx"

    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ------------------------------------------------------------------ #
# Background crawl task
# ------------------------------------------------------------------ #


async def _run_crawl(job_id: str, req: CrawlRequest, api_key: str) -> None:
    job = _jobs[job_id]
    q = _event_queues[job_id]

    async def emit(event: SSEEvent) -> None:
        await q.put(event)

    try:
        job.status = CrawlStatus.CRAWLING
        all_raw: list[RawAdData] = []

        for site_id in req.sites:
            crawler_cls = CRAWLER_MAP[site_id]
            crawler = crawler_cls()

            crawled_count = 0

            def make_progress_cb(sid: str):
                def cb(count: int, total: int):
                    nonlocal crawled_count
                    crawled_count = count
                    asyncio.get_event_loop().call_soon_threadsafe(
                        lambda: asyncio.ensure_future(
                            emit(SSEEvent(
                                type="progress",
                                site=sid,
                                count=count,
                                total=total,
                                message=f"{SITES[sid].name}: {count}/{total} 수집 중",
                            ))
                        )
                    )
                return cb

            await emit(SSEEvent(
                type="log",
                site=site_id,
                message=f"{SITES[site_id].name} 크롤링 시작…",
            ))

            raw_items = await crawler.crawl(
                limit=req.limit,
                since_date=req.since_date,
                progress_callback=make_progress_cb(site_id),
            )
            all_raw.extend(raw_items)

            await emit(SSEEvent(
                type="log",
                site=site_id,
                message=f"{SITES[site_id].name}: {len(raw_items)}개 카피 수집 완료",
            ))

        # ---- Classification ----
        job.status = CrawlStatus.CLASSIFYING
        await emit(SSEEvent(
            type="log",
            message=f"총 {len(all_raw)}개 카피 분류 시작 (Claude AI)…",
        ))

        classifier = CopyClassifier(api_key=api_key)
        total_batches = max(1, (len(all_raw) + 19) // 20)

        batch_done = 0

        async def batch_progress_cb(batch: int, total: int):
            nonlocal batch_done
            batch_done = batch
            await emit(SSEEvent(
                type="classifying",
                batch=batch,
                total_batches=total,
                message=f"분류 중: 배치 {batch}/{total}",
            ))

        # Wrap callback for sync → async bridge
        def sync_batch_cb(b: int, t: int):
            asyncio.get_event_loop().call_soon_threadsafe(
                lambda: asyncio.ensure_future(batch_progress_cb(b, t))
            )

        classified = await classifier.classify_all(
            all_raw, progress_callback=sync_batch_cb
        )
        _results[job_id] = classified

        key_count = sum(1 for c in classified if c.copy_type.value == "key")
        usp_count = sum(1 for c in classified if c.copy_type.value == "usp")
        unknown_count = len(classified) - key_count - usp_count

        job.status = CrawlStatus.DONE
        job.total = len(classified)
        job.key_count = key_count
        job.usp_count = usp_count
        job.unknown_count = unknown_count
        job.finished_at = datetime.utcnow()

        await emit(SSEEvent(
            type="done",
            total=len(classified),
            key_count=key_count,
            usp_count=usp_count,
            message=f"완료! 총 {len(classified)}개 (Key: {key_count}, USP: {usp_count})",
        ))

    except Exception as exc:
        logger.exception("[crawl:%s] Unhandled error", job_id)
        job.status = CrawlStatus.ERROR
        job.error_message = str(exc)
        job.finished_at = datetime.utcnow()
        await emit(SSEEvent(type="error", error=str(exc), message=f"오류 발생: {exc}"))
