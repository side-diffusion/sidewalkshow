import { useState, useCallback, useEffect, useRef } from "react";
import { Box, Container, Stack, Alert, Snackbar } from "@mui/material";
import Layout from "./components/Layout";
import SiteSelector from "./components/SiteSelector";
import CrawlControls from "./components/CrawlControls";
import ProgressFeed from "./components/ProgressFeed";
import AdCopyTable from "./components/AdCopyTable";
import DetailDrawer from "./components/DetailDrawer";
import ExportButton from "./components/ExportButton";
import {
  fetchSites,
  startCrawl,
  fetchResults,
  subscribeToProgress,
  type SSESubscription,
} from "./api/client";
import type { AdCopy, CrawlJobSummary, CrawlRequest, SiteInfo, SSEEvent } from "./types";

export default function App() {
  // ---- Site data ----
  const [sites, setSites] = useState<SiteInfo[]>([]);
  const [selectedSites, setSelectedSites] = useState<string[]>(["tvcf", "kobaco"]);

  // ---- Crawl state ----
  const [crawlParams, setCrawlParams] = useState<Pick<CrawlRequest, "limit" | "since_date">>({
    limit: 50,
  });
  const [job, setJob] = useState<CrawlJobSummary | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [events, setEvents] = useState<SSEEvent[]>([]);
  const sseRef = useRef<SSESubscription | null>(null);

  // ---- Results ----
  const [copies, setCopies] = useState<AdCopy[]>([]);
  const [filterType, setFilterType] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCopy, setSelectedCopy] = useState<AdCopy | null>(null);

  // ---- Snackbar ----
  const [snack, setSnack] = useState<{ msg: string; severity: "success" | "error" } | null>(null);

  useEffect(() => {
    fetchSites()
      .then(setSites)
      .catch(() => setSnack({ msg: "사이트 목록 로드 실패", severity: "error" }));
  }, []);

  const handleStartCrawl = useCallback(async () => {
    if (selectedSites.length === 0) {
      setSnack({ msg: "최소 1개 사이트를 선택하세요", severity: "error" });
      return;
    }

    setIsRunning(true);
    setEvents([]);
    setCopies([]);
    setJob(null);

    try {
      const req: CrawlRequest = {
        sites: selectedSites,
        limit: crawlParams.limit,
        since_date: crawlParams.since_date,
      };

      const newJob = await startCrawl(req);
      setJob(newJob);

      sseRef.current = subscribeToProgress(
        newJob.job_id,
        (event) => {
          if (event.type !== "heartbeat") {
            setEvents((prev) => [event, ...prev].slice(0, 100));
          }
        },
        async () => {
          // SSE closed → fetch final results
          const results = await fetchResults(newJob.job_id);
          setCopies(results);
          setIsRunning(false);
          setSnack({ msg: `완료! ${results.length}개 카피 수집됨`, severity: "success" });
        },
        () => {
          setIsRunning(false);
          setSnack({ msg: "연결이 끊어졌습니다", severity: "error" });
        }
      );
    } catch (err: unknown) {
      setIsRunning(false);
      const msg = err instanceof Error ? err.message : "크롤링 시작 실패";
      setSnack({ msg, severity: "error" });
    }
  }, [selectedSites, crawlParams]);

  // Derive filtered copies
  const filteredCopies = copies.filter((c) => {
    const typeMatch = filterType === "all" || c.copy_type === filterType;
    const searchMatch =
      !searchQuery ||
      c.copy_text.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.brand.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.product.toLowerCase().includes(searchQuery.toLowerCase());
    return typeMatch && searchMatch;
  });

  return (
    <Layout>
      <Box sx={{ bgcolor: "background.default", minHeight: "calc(100vh - 64px)", py: 3 }}>
        <Container maxWidth="xl">
          <Stack spacing={3}>
            {/* Controls row */}
            <Stack direction={{ xs: "column", lg: "row" }} spacing={2} alignItems="flex-start">
              <SiteSelector
                sites={sites}
                selected={selectedSites}
                onChange={setSelectedSites}
              />
              <CrawlControls
                params={crawlParams}
                onChange={setCrawlParams}
                onStart={handleStartCrawl}
                isRunning={isRunning}
                disabled={selectedSites.length === 0}
              />
            </Stack>

            {/* Progress feed */}
            {(isRunning || events.length > 0) && (
              <ProgressFeed events={events} isRunning={isRunning} job={job} />
            )}

            {/* Results table */}
            {copies.length > 0 && (
              <>
                <Stack direction="row" justifyContent="flex-end">
                  <ExportButton jobId={job?.job_id ?? ""} disabled={isRunning || !job} />
                </Stack>
                <AdCopyTable
                  copies={filteredCopies}
                  allCopies={copies}
                  filterType={filterType}
                  onFilterTypeChange={setFilterType}
                  searchQuery={searchQuery}
                  onSearchChange={setSearchQuery}
                  onRowClick={setSelectedCopy}
                />
              </>
            )}
          </Stack>
        </Container>
      </Box>

      <DetailDrawer
        copy={selectedCopy}
        onClose={() => setSelectedCopy(null)}
      />

      <Snackbar
        open={!!snack}
        autoHideDuration={4000}
        onClose={() => setSnack(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        {snack ? (
          <Alert severity={snack.severity} onClose={() => setSnack(null)} variant="filled">
            {snack.msg}
          </Alert>
        ) : undefined}
      </Snackbar>
    </Layout>
  );
}
