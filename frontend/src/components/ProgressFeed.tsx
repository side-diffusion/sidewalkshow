import { useRef, useEffect } from "react";
import {
  Card,
  CardContent,
  Typography,
  Stack,
  LinearProgress,
  Box,
  Chip,
  Divider,
} from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import SyncIcon from "@mui/icons-material/Sync";
import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import type { CrawlJobSummary, SSEEvent } from "../types";

interface Props {
  events: SSEEvent[];
  isRunning: boolean;
  job: CrawlJobSummary | null;
}

const SITE_LABELS: Record<string, string> = {
  tvcf: "TVCF",
  kobaco: "KOBACO",
};

export default function ProgressFeed({ events, isRunning, job }: Props) {
  const logRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to top (newest events first)
  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = 0;
  }, [events.length]);

  const latestProgress = events.find(
    (e) => e.type === "progress" || e.type === "classifying"
  );
  const doneEvent = events.find((e) => e.type === "done");
  const errorEvent = events.find((e) => e.type === "error");

  const progressValue =
    latestProgress?.type === "progress" && latestProgress.count && latestProgress.total
      ? Math.round((latestProgress.count / latestProgress.total) * 80)
      : latestProgress?.type === "classifying" &&
        latestProgress.batch &&
        latestProgress.total_batches
      ? 80 + Math.round((latestProgress.batch / latestProgress.total_batches) * 20)
      : isRunning
      ? undefined  // indeterminate
      : 100;

  return (
    <Card>
      <CardContent>
        <Stack direction="row" alignItems="center" spacing={1} mb={2}>
          {doneEvent ? (
            <CheckCircleIcon color="success" fontSize="small" />
          ) : errorEvent ? (
            <ErrorIcon color="error" fontSize="small" />
          ) : (
            <SyncIcon
              color="primary"
              fontSize="small"
              sx={{ animation: isRunning ? "spin 1.5s linear infinite" : "none",
                "@keyframes spin": { from: { transform: "rotate(0deg)" }, to: { transform: "rotate(360deg)" } }
              }}
            />
          )}
          <Typography variant="subtitle1" fontWeight={600}>
            {doneEvent ? "크롤링 완료" : errorEvent ? "오류 발생" : "진행 상황"}
          </Typography>

          {/* Summary chips */}
          {doneEvent && (
            <Stack direction="row" spacing={1} sx={{ ml: "auto" }}>
              <Chip
                size="small"
                label={`Key Copy: ${doneEvent.key_count ?? 0}`}
                color="primary"
                sx={{ fontWeight: 700 }}
              />
              <Chip
                size="small"
                label={`USP Copy: ${doneEvent.usp_count ?? 0}`}
                color="success"
                sx={{ fontWeight: 700 }}
              />
              <Chip
                size="small"
                label={`총 ${doneEvent.total ?? 0}개`}
                variant="outlined"
                sx={{ fontWeight: 700 }}
              />
            </Stack>
          )}
        </Stack>

        {/* Progress bar */}
        <Box mb={2}>
          {progressValue === undefined ? (
            <LinearProgress />
          ) : (
            <LinearProgress
              variant="determinate"
              value={progressValue}
              color={errorEvent ? "error" : "primary"}
            />
          )}
        </Box>

        {/* Current action label */}
        {latestProgress && (
          <Stack direction="row" spacing={1} alignItems="center" mb={1.5}>
            {latestProgress.type === "classifying" && (
              <AutoAwesomeIcon sx={{ fontSize: "1rem", color: "#FFB300" }} />
            )}
            <Typography variant="body2" color="text.secondary">
              {latestProgress.type === "progress" && latestProgress.site
                ? `${SITE_LABELS[latestProgress.site] ?? latestProgress.site}: ${latestProgress.count ?? 0} / ${latestProgress.total ?? "?"} 수집 중`
                : latestProgress.type === "classifying"
                ? `Claude AI 분류 중: 배치 ${latestProgress.batch ?? 0} / ${latestProgress.total_batches ?? "?"}`
                : latestProgress.message}
            </Typography>
          </Stack>
        )}

        <Divider sx={{ mb: 1.5 }} />

        {/* Event log (newest first) */}
        <Box
          ref={logRef}
          sx={{
            maxHeight: 160,
            overflowY: "auto",
            display: "flex",
            flexDirection: "column",
            gap: 0.4,
          }}
        >
          {events
            .filter((e) => e.message)
            .map((e, i) => (
              <Typography
                key={i}
                variant="caption"
                sx={{
                  fontFamily: "monospace",
                  color:
                    e.type === "error"
                      ? "error.main"
                      : e.type === "done"
                      ? "success.main"
                      : "text.secondary",
                  lineHeight: 1.6,
                }}
              >
                {e.type === "error" ? "✖" : e.type === "done" ? "✔" : "›"} {e.message}
              </Typography>
            ))}
        </Box>
      </CardContent>
    </Card>
  );
}
