import type { ReactNode } from "react";
import {
  AppBar,
  Toolbar,
  Typography,
  Box,
  Chip,
  Tooltip,
} from "@mui/material";
import CampaignIcon from "@mui/icons-material/Campaign";
import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <Box sx={{ display: "flex", flexDirection: "column", minHeight: "100vh" }}>
      <AppBar position="sticky" elevation={0}>
        <Toolbar sx={{ gap: 2 }}>
          <CampaignIcon sx={{ fontSize: 32 }} />
          <Box>
            <Typography variant="h6" component="div" sx={{ lineHeight: 1.2, fontWeight: 700 }}>
              광고 카피 크롤러
            </Typography>
            <Typography variant="caption" sx={{ opacity: 0.8, fontSize: "0.7rem" }}>
              Ad Copy Intelligence Platform
            </Typography>
          </Box>

          <Box sx={{ flex: 1 }} />

          <Tooltip title="Claude AI로 Key Copy / USP Copy 자동 분류">
            <Chip
              icon={<AutoAwesomeIcon sx={{ fontSize: "1rem !important" }} />}
              label="AI 분류"
              size="small"
              sx={{
                bgcolor: "rgba(255,255,255,0.15)",
                color: "white",
                borderColor: "rgba(255,255,255,0.3)",
                fontWeight: 600,
                "& .MuiChip-icon": { color: "#FFD54F" },
              }}
              variant="outlined"
            />
          </Tooltip>
        </Toolbar>
      </AppBar>

      <Box component="main" sx={{ flex: 1 }}>
        {children}
      </Box>

      <Box
        component="footer"
        sx={{
          py: 1.5,
          textAlign: "center",
          bgcolor: "background.paper",
          borderTop: "1px solid",
          borderColor: "divider",
        }}
      >
        <Typography variant="caption" color="text.secondary">
          광고 카피 크롤러 — Claude AI 기반 Key / USP Copy 분류 시스템
        </Typography>
      </Box>
    </Box>
  );
}
