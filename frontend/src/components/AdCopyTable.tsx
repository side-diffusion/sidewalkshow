import { useMemo, useState } from "react";
import {
  Card,
  CardContent,
  Box,
  Stack,
  Tabs,
  Tab,
  TextField,
  InputAdornment,
  Chip,
  Typography,
  Tooltip,
  IconButton,
} from "@mui/material";
import { DataGrid, type GridColDef, type GridRenderCellParams } from "@mui/x-data-grid";
import SearchIcon from "@mui/icons-material/Search";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import type { AdCopy, CopyType } from "../types";

const COPY_TYPE_CONFIG: Record<CopyType, { label: string; color: "primary" | "success" | "default" }> = {
  key: { label: "Key Copy", color: "primary" },
  usp: { label: "USP Copy", color: "success" },
  unknown: { label: "미분류", color: "default" },
};

const SITE_LABEL: Record<string, string> = {
  tvcf: "TVCF",
  kobaco: "KOBACO",
};

interface Props {
  copies: AdCopy[];
  allCopies: AdCopy[];
  filterType: string;
  onFilterTypeChange: (t: string) => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onRowClick: (copy: AdCopy) => void;
}

export default function AdCopyTable({
  copies,
  allCopies,
  filterType,
  onFilterTypeChange,
  searchQuery,
  onSearchChange,
  onRowClick,
}: Props) {
  const [paginationModel, setPaginationModel] = useState({ page: 0, pageSize: 25 });

  const counts = useMemo(
    () => ({
      all: allCopies.length,
      key: allCopies.filter((c) => c.copy_type === "key").length,
      usp: allCopies.filter((c) => c.copy_type === "usp").length,
      unknown: allCopies.filter((c) => c.copy_type === "unknown").length,
    }),
    [allCopies]
  );

  const columns: GridColDef[] = useMemo(
    () => [
      {
        field: "copy_type",
        headerName: "유형",
        width: 110,
        renderCell: (params: GridRenderCellParams<AdCopy>) => {
          const cfg = COPY_TYPE_CONFIG[params.value as CopyType] ?? COPY_TYPE_CONFIG.unknown;
          return (
            <Chip
              label={cfg.label}
              color={cfg.color}
              size="small"
              sx={{ fontWeight: 700, fontSize: "0.72rem", minWidth: 80 }}
            />
          );
        },
      },
      {
        field: "source_site",
        headerName: "사이트",
        width: 90,
        renderCell: (params: GridRenderCellParams<AdCopy>) => (
          <Chip
            label={SITE_LABEL[params.value as string] ?? params.value}
            size="small"
            variant="outlined"
            sx={{ fontSize: "0.7rem" }}
          />
        ),
      },
      { field: "brand", headerName: "브랜드", width: 130 },
      { field: "product", headerName: "제품", width: 150 },
      {
        field: "copy_text",
        headerName: "광고 카피",
        flex: 1,
        minWidth: 250,
        renderCell: (params: GridRenderCellParams<AdCopy>) => (
          <Tooltip title={params.value as string} placement="top" arrow>
            <Typography
              variant="body2"
              sx={{
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
                maxWidth: "100%",
                lineHeight: 1.4,
              }}
            >
              {params.value as string}
            </Typography>
          </Tooltip>
        ),
      },
      {
        field: "classification_reason",
        headerName: "분류 이유",
        width: 200,
        renderCell: (params: GridRenderCellParams<AdCopy>) => (
          <Tooltip title={params.value as string} placement="top" arrow>
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
            >
              {params.value as string}
            </Typography>
          </Tooltip>
        ),
      },
      {
        field: "aired_date",
        headerName: "온에어 날짜",
        width: 120,
        renderCell: (params: GridRenderCellParams<AdCopy>) =>
          params.value ? (
            <Typography variant="caption">{params.value as string}</Typography>
          ) : (
            <Typography variant="caption" color="text.disabled">
              —
            </Typography>
          ),
      },
      {
        field: "source_url",
        headerName: "링크",
        width: 60,
        sortable: false,
        renderCell: (params: GridRenderCellParams<AdCopy>) => (
          <Tooltip title="원본 광고 보기" placement="top">
            <IconButton
              size="small"
              href={params.value as string}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
            >
              <OpenInNewIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        ),
      },
    ],
    []
  );

  return (
    <Card>
      <CardContent sx={{ pb: 0 }}>
        {/* Tabs */}
        <Stack direction={{ xs: "column", sm: "row" }} alignItems={{ sm: "center" }} spacing={2} mb={1}>
          <Tabs
            value={filterType}
            onChange={(_, v) => onFilterTypeChange(v)}
            sx={{ minHeight: 40, "& .MuiTab-root": { minHeight: 40, py: 0 } }}
          >
            <Tab label={`전체 (${counts.all})`} value="all" />
            <Tab
              label={`Key Copy (${counts.key})`}
              value="key"
              sx={{ color: "primary.main" }}
            />
            <Tab
              label={`USP Copy (${counts.usp})`}
              value="usp"
              sx={{ color: "success.main" }}
            />
            {counts.unknown > 0 && (
              <Tab label={`미분류 (${counts.unknown})`} value="unknown" />
            )}
          </Tabs>

          <Box sx={{ flex: 1 }} />

          <TextField
            size="small"
            placeholder="브랜드, 제품, 카피 검색…"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            }}
            sx={{ minWidth: 240 }}
          />
        </Stack>
      </CardContent>

      <Box sx={{ height: 520 }}>
        <DataGrid
          rows={copies}
          columns={columns}
          paginationModel={paginationModel}
          onPaginationModelChange={setPaginationModel}
          pageSizeOptions={[25, 50, 100]}
          disableRowSelectionOnClick={false}
          onRowClick={(params) => onRowClick(params.row as AdCopy)}
          density="comfortable"
          sx={{
            border: "none",
            "& .MuiDataGrid-row[data-copy-type='key']": { bgcolor: "#E3F2FD" },
            "& .MuiDataGrid-row[data-copy-type='usp']": { bgcolor: "#E8F5E9" },
          }}
          getRowClassName={(params) => `row-type-${(params.row as AdCopy).copy_type}`}
          slotProps={{
            noRowsOverlay: {
              sx: { flexDirection: "column", gap: 1 },
            },
          }}
        />
      </Box>
    </Card>
  );
}
