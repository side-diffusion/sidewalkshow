import {
  Card,
  CardContent,
  Typography,
  Stack,
  Slider,
  Button,
  Box,
  CircularProgress,
} from "@mui/material";
import { DatePicker } from "@mui/x-date-pickers/DatePicker";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import TuneIcon from "@mui/icons-material/Tune";
import dayjs, { type Dayjs } from "dayjs";
import type { CrawlRequest } from "../types";

type Params = Pick<CrawlRequest, "limit" | "since_date">;

interface Props {
  params: Params;
  onChange: (p: Params) => void;
  onStart: () => void;
  isRunning: boolean;
  disabled: boolean;
}

const LIMIT_MARKS = [
  { value: 10, label: "10" },
  { value: 50, label: "50" },
  { value: 100, label: "100" },
  { value: 200, label: "200" },
];

export default function CrawlControls({ params, onChange, onStart, isRunning, disabled }: Props) {
  const handleSinceDate = (val: Dayjs | null) => {
    onChange({ ...params, since_date: val ? val.format("YYYY-MM-DD") : undefined });
  };

  return (
    <Card sx={{ flex: 1 }}>
      <CardContent>
        <Stack direction="row" alignItems="center" spacing={1} mb={2}>
          <TuneIcon color="primary" fontSize="small" />
          <Typography variant="subtitle1" fontWeight={600}>
            크롤링 설정
          </Typography>
        </Stack>

        <Stack spacing={3}>
          {/* Limit slider */}
          <Box>
            <Typography variant="body2" color="text.secondary" gutterBottom>
              사이트당 최대 수집 수: <strong>{params.limit}개</strong>
            </Typography>
            <Slider
              value={params.limit}
              onChange={(_, v) => onChange({ ...params, limit: v as number })}
              min={10}
              max={200}
              step={10}
              marks={LIMIT_MARKS}
              valueLabelDisplay="auto"
              disabled={isRunning}
              sx={{ mt: 1 }}
            />
          </Box>

          {/* Date picker */}
          <DatePicker
            label="이 날짜 이후 광고만 수집"
            value={params.since_date ? dayjs(params.since_date) : null}
            onChange={handleSinceDate}
            disabled={isRunning}
            slotProps={{
              textField: { size: "small", fullWidth: true },
              actionBar: { actions: ["clear", "accept"] },
            }}
            maxDate={dayjs()}
          />

          {/* Start button */}
          <Button
            variant="contained"
            color="primary"
            size="large"
            startIcon={
              isRunning ? (
                <CircularProgress size={18} color="inherit" />
              ) : (
                <PlayArrowIcon />
              )
            }
            onClick={onStart}
            disabled={isRunning || disabled}
            fullWidth
            sx={{ py: 1.4, fontSize: "1rem" }}
          >
            {isRunning ? "크롤링 중…" : "크롤링 시작"}
          </Button>
        </Stack>
      </CardContent>
    </Card>
  );
}
