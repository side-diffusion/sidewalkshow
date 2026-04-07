export type CopyType = "key" | "usp" | "unknown";
export type CrawlStatus = "pending" | "crawling" | "classifying" | "done" | "error";

export interface SiteInfo {
  id: string;
  name: string;
  url: string;
  description: string;
  enabled: boolean;
}

export interface AdCopy {
  id: string;
  source_site: string;
  brand: string;
  product: string;
  copy_text: string;
  copy_type: CopyType;
  classification_reason: string;
  aired_date: string | null;
  source_url: string;
  crawled_at: string;
}

export interface CrawlJobSummary {
  job_id: string;
  status: CrawlStatus;
  total: number;
  key_count: number;
  usp_count: number;
  unknown_count: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface CrawlRequest {
  sites: string[];
  limit: number;
  since_date?: string;
}

export interface SSEEvent {
  type: "progress" | "classifying" | "done" | "error" | "log" | "heartbeat";
  message?: string;
  site?: string;
  count?: number;
  total?: number;
  batch?: number;
  total_batches?: number;
  key_count?: number;
  usp_count?: number;
  error?: string;
}
