import { Card, CardContent, Typography, Stack, Chip, Box, Skeleton } from "@mui/material";
import LanguageIcon from "@mui/icons-material/Language";
import type { SiteInfo } from "../types";

interface Props {
  sites: SiteInfo[];
  selected: string[];
  onChange: (selected: string[]) => void;
}

export default function SiteSelector({ sites, selected, onChange }: Props) {
  const toggle = (id: string) => {
    onChange(
      selected.includes(id)
        ? selected.filter((s) => s !== id)
        : [...selected, id]
    );
  };

  return (
    <Card sx={{ minWidth: 280, flexShrink: 0 }}>
      <CardContent>
        <Stack direction="row" alignItems="center" spacing={1} mb={2}>
          <LanguageIcon color="primary" fontSize="small" />
          <Typography variant="subtitle1" fontWeight={600}>
            크롤링 사이트
          </Typography>
        </Stack>

        {sites.length === 0 ? (
          <Stack spacing={1}>
            {[1, 2].map((i) => (
              <Skeleton key={i} variant="rounded" height={36} />
            ))}
          </Stack>
        ) : (
          <Stack spacing={1}>
            {sites.map((site) => {
              const isSelected = selected.includes(site.id);
              return (
                <Chip
                  key={site.id}
                  label={
                    <Box>
                      <Typography variant="body2" fontWeight={600} component="span">
                        {site.name}
                      </Typography>
                      <Typography
                        variant="caption"
                        color="text.secondary"
                        component="span"
                        sx={{ ml: 0.5 }}
                      >
                        {site.url.replace("https://", "")}
                      </Typography>
                    </Box>
                  }
                  onClick={() => toggle(site.id)}
                  color={isSelected ? "primary" : "default"}
                  variant={isSelected ? "filled" : "outlined"}
                  sx={{
                    height: "auto",
                    py: 0.5,
                    justifyContent: "flex-start",
                    "& .MuiChip-label": { px: 1.5 },
                    transition: "all 0.2s",
                  }}
                />
              );
            })}
          </Stack>
        )}

        {selected.length > 0 && (
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1.5, display: "block" }}>
            {selected.length}개 사이트 선택됨
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}
