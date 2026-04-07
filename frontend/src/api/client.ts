import axios from "axios";
import type { AdCopy, CrawlJobSummary, CrawlRequest, SiteInfo, SSEEvent } from "../types";

const api = axios.create({
  baseURL: "/api",
  timeout: 30_000,
  headers: { "Content-Type": "application/json" },
});

// ---- REST ----------------------------------------------------------------

export const fetchSites = (): Promise<SiteInfo[]> =>
  api.get<SiteInfo[]>("/sites").then((r) => r.data);

export const startCrawl = (req: CrawlRequest): Promise<CrawlJobSummary> =>
  api.post<CrawlJobSummary>("/crawl", req).then((r) => r.data);

export const fetchResults = (
  jobId: string,
  params?: { copy_type?: string; search?: string; site?: string }
): Promise<AdCopy[]> =>
  api.get<AdCopy[]>(`/crawl/${jobId}/results`, { params }).then((r) => r.data);

export const fetchJobStatus = (jobId: string): Promise<CrawlJobSummary> =>
  api.get<CrawlJobSummary>(`/crawl/${jobId}/status`).then((r) => r.data);

export const getExportUrl = (jobId: string): string =>
  `/api/crawl/${jobId}/export`;

// ---- SSE -----------------------------------------------------------------

export interface SSESubscription {
  close: () => void;
}

export const subscribeToProgress = (
  jobId: string,
  onEvent: (event: SSEEvent) => void,
  onDone?: () => void,
  onError?: (err: Event) => void
): SSESubscription => {
  const es = new EventSource(`/api/crawl/${jobId}/stream`);

  es.onmessage = (e) => {
    try {
      const event: SSEEvent = JSON.parse(e.data);
      onEvent(event);
      if (event.type === "done" || event.type === "error") {
        es.close();
        onDone?.();
      }
    } catch {
      // ignore malformed frames
    }
  };

  es.onerror = (e) => {
    onError?.(e);
    es.close();
    onDone?.();
  };

  return { close: () => es.close() };
};
