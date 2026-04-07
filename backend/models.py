from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class CopyType(str, Enum):
    KEY = "key"
    USP = "usp"
    UNKNOWN = "unknown"


class CrawlStatus(str, Enum):
    PENDING = "pending"
    CRAWLING = "crawling"
    CLASSIFYING = "classifying"
    DONE = "done"
    ERROR = "error"


class SiteInfo(BaseModel):
    id: str
    name: str
    url: str
    description: str
    enabled: bool = True


class RawAdData(BaseModel):
    """Raw scraped data before classification."""
    source_site: str
    brand: str
    product: str
    copy_text: str
    aired_date: Optional[date] = None
    source_url: str


class AdCopy(BaseModel):
    """Classified ad copy, ready for display and export."""
    id: str = Field(default_factory=lambda: str(uuid4()))
    source_site: str
    brand: str
    product: str
    copy_text: str
    copy_type: CopyType = CopyType.UNKNOWN
    classification_reason: str = ""
    aired_date: Optional[date] = None
    source_url: str
    crawled_at: datetime = Field(default_factory=datetime.utcnow)


class CrawlRequest(BaseModel):
    sites: list[str] = Field(default=["tvcf", "kobaco"], description="Site IDs to crawl")
    limit: int = Field(default=50, ge=1, le=200, description="Max items per site")
    since_date: Optional[date] = Field(default=None, description="Only crawl ads from this date onward")


class CrawlJobSummary(BaseModel):
    job_id: str
    status: CrawlStatus
    total: int = 0
    key_count: int = 0
    usp_count: int = 0
    unknown_count: int = 0
    error_message: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = None


class SSEEvent(BaseModel):
    """Server-Sent Event payload."""
    type: str  # progress | classifying | done | error | log
    message: str = ""
    site: Optional[str] = None
    count: Optional[int] = None
    total: Optional[int] = None
    batch: Optional[int] = None
    total_batches: Optional[int] = None
    key_count: Optional[int] = None
    usp_count: Optional[int] = None
    error: Optional[str] = None
