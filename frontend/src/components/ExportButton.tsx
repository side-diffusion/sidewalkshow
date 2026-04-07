import { useState } from "react";
import {
  Button,
  CircularProgress,
  Tooltip,
} from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import { getExportUrl } from "../api/client";

interface Props {
  jobId: string;
  disabled: boolean;
}

export default function ExportButton({ jobId, disabled }: Props) {
  const [downloading, setDownloading] = useState(false);

  const handleExport = async () => {
    if (!jobId) return;
    setDownloading(true);
    try {
      const url = getExportUrl(jobId);
      const resp = await fetch(url);
      if (!resp.ok) throw new Error(`Export failed: ${resp.status}`);

      const blob = await resp.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download =
        resp.headers.get("content-disposition")?.match(/filename="(.+)"/)?.[1] ??
        `ad_copy_${new Date().toISOString().slice(0, 10)}.xlsx`;
      link.click();
      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      console.error("Export error:", err);
    } finally {
      setDownloading(false);
    }
  };

  return (
    <Tooltip title="분류된 광고 카피를 Excel (.xlsx) 파일로 내보내기">
      <span>
        <Button
          variant="contained"
          color="secondary"
          startIcon={
            downloading ? (
              <CircularProgress size={16} color="inherit" />
            ) : (
              <DownloadIcon />
            )
          }
          onClick={handleExport}
          disabled={disabled || downloading}
          sx={{ fontWeight: 700 }}
        >
          {downloading ? "다운로드 중…" : "Excel 내보내기"}
        </Button>
      </span>
    </Tooltip>
  );
}
