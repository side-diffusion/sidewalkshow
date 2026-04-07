import {
  Drawer,
  Box,
  Typography,
  Stack,
  Chip,
  Divider,
  IconButton,
  Link,
  Tooltip,
} from "@mui/material";
import CloseIcon from "@mui/icons-material/Close";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import KeyIcon from "@mui/icons-material/Key";
import StarIcon from "@mui/icons-material/Star";
import type { AdCopy, CopyType } from "../types";

const TYPE_CONFIG: Record<CopyType, { label: string; color: "primary" | "success" | "default"; icon: JSX.Element }> = {
  key: { label: "Key Copy", color: "primary", icon: <KeyIcon fontSize="small" /> },
  usp: { label: "USP Copy", color: "success", icon: <StarIcon fontSize="small" /> },
  unknown: { label: "미분류", color: "default", icon: <></> },
};

const SITE_LABEL: Record<string, string> = { tvcf: "TVCF", kobaco: "KOBACO" };

interface Props {
  copy: AdCopy | null;
  onClose: () => void;
}

export default function DetailDrawer({ copy, onClose }: Props) {
  if (!copy) return null;

  const cfg = TYPE_CONFIG[copy.copy_type] ?? TYPE_CONFIG.unknown;

  return (
    <Drawer
      anchor="right"
      open={!!copy}
      onClose={onClose}
      PaperProps={{ sx: { width: { xs: "100%", sm: 460 } } }}
    >
      <Box sx={{ p: 3, height: "100%", display: "flex", flexDirection: "column" }}>
        {/* Header */}
        <Stack direction="row" alignItems="center" justifyContent="space-between" mb={2}>
          <Typography variant="h6" fontWeight={700}>
            광고 카피 상세
          </Typography>
          <IconButton onClick={onClose} size="small">
            <CloseIcon />
          </IconButton>
        </Stack>

        {/* Type badge */}
        <Chip
          icon={cfg.icon}
          label={cfg.label}
          color={cfg.color}
          sx={{ alignSelf: "flex-start", mb: 2, fontWeight: 700, fontSize: "0.85rem" }}
        />

        <Divider sx={{ mb: 2 }} />

        {/* Meta info */}
        <Stack spacing={1.5} mb={3}>
          <InfoRow label="브랜드" value={copy.brand} />
          <InfoRow label="제품" value={copy.product} />
          <InfoRow
            label="사이트"
            value={SITE_LABEL[copy.source_site] ?? copy.source_site}
          />
          {copy.aired_date && (
            <InfoRow label="온에어 날짜" value={copy.aired_date} />
          )}
        </Stack>

        <Divider sx={{ mb: 2 }} />

        {/* Copy text */}
        <Typography variant="overline" color="text.secondary" gutterBottom>
          광고 카피
        </Typography>
        <Box
          sx={{
            bgcolor: copy.copy_type === "key" ? "#E3F2FD" : copy.copy_type === "usp" ? "#E8F5E9" : "#F5F5F5",
            borderRadius: 2,
            p: 2,
            mb: 2,
            border: "1px solid",
            borderColor: copy.copy_type === "key" ? "primary.light" : copy.copy_type === "usp" ? "success.light" : "divider",
          }}
        >
          <Typography variant="body1" sx={{ lineHeight: 1.8, whiteSpace: "pre-wrap" }}>
            {copy.copy_text}
          </Typography>
        </Box>

        {/* Classification reason */}
        {copy.classification_reason && (
          <>
            <Typography variant="overline" color="text.secondary" gutterBottom>
              AI 분류 이유
            </Typography>
            <Box
              sx={{
                bgcolor: "#FFFDE7",
                borderRadius: 2,
                p: 2,
                mb: 3,
                border: "1px solid #FFF9C4",
              }}
            >
              <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.7 }}>
                {copy.classification_reason}
              </Typography>
            </Box>
          </>
        )}

        <Box sx={{ flex: 1 }} />

        {/* Source link */}
        <Divider sx={{ mb: 2 }} />
        <Tooltip title="원본 광고 페이지 열기">
          <Link
            href={copy.source_url}
            target="_blank"
            rel="noopener noreferrer"
            underline="hover"
            sx={{ display: "flex", alignItems: "center", gap: 0.5, fontSize: "0.85rem" }}
          >
            <OpenInNewIcon fontSize="small" />
            원본 광고 보기
          </Link>
        </Tooltip>
      </Box>
    </Drawer>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <Stack direction="row" spacing={1} alignItems="baseline">
      <Typography variant="caption" color="text.secondary" sx={{ minWidth: 80, flexShrink: 0 }}>
        {label}
      </Typography>
      <Typography variant="body2" fontWeight={500}>
        {value}
      </Typography>
    </Stack>
  );
}
