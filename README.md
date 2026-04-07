# 광고 카피 크롤러 (Ad Copy Crawler)

**Key Copy / USP Copy 자동 분류 & 엑셀 내보내기 웹 앱**

한국 주요 광고 레퍼런스 사이트(TVCF, KOBACO 등)에서 최근 광고 카피를 크롤링하고,
Claude AI로 **Key Copy(키 카피)**와 **USP Copy**를 자동 분류한 뒤 엑셀로 내보내는 웹 애플리케이션입니다.

---

## 주요 기능

| 기능 | 설명 |
|---|---|
| 멀티 사이트 크롤링 | TVCF, KOBACO 동시 크롤링 (사이트별 ON/OFF 선택) |
| AI 분류 | Claude claude-sonnet-4-6 기반 Key Copy / USP Copy 자동 분류 |
| 실시간 진행 | SSE(Server-Sent Events)로 크롤링·분류 진행 상황 실시간 표시 |
| 데이터 테이블 | MUI DataGrid — 유형별 탭 필터 + 전체 텍스트 검색 + 정렬 |
| 상세 보기 | 카피 클릭 시 드로어에서 AI 분류 이유까지 표시 |
| 엑셀 내보내기 | Key/USP별 색상 구분 + 요약 시트 포함 `.xlsx` 다운로드 |

---

## 기술 스택

**Backend**: Python 3.12 · FastAPI · Playwright · httpx · BeautifulSoup4 · Anthropic SDK · openpyxl  
**Frontend**: React 18 · TypeScript · Vite · Material UI v5 · MUI DataGrid · MUI X DatePickers

---

## 로컬 실행

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

cp ../.env.example ../.env
# .env 파일에 ANTHROPIC_API_KEY 입력

uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

---

## Copy 분류 기준

| 유형 | 정의 | 예시 |
|---|---|---|
| **Key Copy** | 브랜드 슬로건, 감성 헤드라인, 핵심 태그라인 | "Just Do It", "대한민국 No.1" |
| **USP Copy** | 제품 기능, 차별화 혜택, 구체적 수치 | "배터리 3일 사용", "최대 50% 할인" |

---

## API

| Method | Endpoint | 설명 |
|---|---|---|
| GET | `/api/sites` | 크롤링 가능 사이트 목록 |
| POST | `/api/crawl` | 크롤링 작업 시작 |
| GET | `/api/crawl/{job_id}/stream` | SSE 진행 이벤트 스트림 |
| GET | `/api/crawl/{job_id}/results` | 분류 결과 조회 (필터 지원) |
| GET | `/api/crawl/{job_id}/export` | Excel 파일 다운로드 |
