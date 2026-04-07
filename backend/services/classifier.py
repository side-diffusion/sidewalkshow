from __future__ import annotations

import json
import logging
from typing import Callable, Optional

import anthropic

from models import AdCopy, CopyType, RawAdData

logger = logging.getLogger(__name__)

BATCH_SIZE = 20  # copies per API call — balances cost vs latency

SYSTEM_PROMPT = """당신은 대한민국 최고의 광고 카피라이터이자 광고 분석 전문가입니다.
주어진 광고 카피들을 다음 두 가지 유형으로 정확하게 분류하세요:

■ Key Copy (키 카피)
- 브랜드의 핵심 감성 메시지, 슬로건, 태그라인
- 제품보다 브랜드 이미지와 감성에 집중
- 짧고 강렬하며 기억에 남는 표현
- 예: "Just Do It", "대한민국 No.1", "생각대로 T"

■ USP Copy (USP 카피)
- Unique Selling Proposition — 차별화된 제품/서비스의 구체적 혜택
- 기능적 특장점, 수치, 성능, 혜택을 직접적으로 표현
- 경쟁 우위를 명확히 전달하는 카피
- 예: "배터리 3일 사용", "최대 50% 할인", "국내 최초 AI 탑재"

반드시 JSON 배열로만 응답하세요. 다른 텍스트는 절대 포함하지 마세요."""

USER_PROMPT_TEMPLATE = """다음 {count}개의 광고 카피를 분류해주세요.

{items}

각 카피에 대해 순서대로 JSON 배열로 응답하세요:
[
  {{"index": 0, "type": "key" 또는 "usp", "reason": "한 문장 이내의 분류 이유"}},
  ...
]"""


class CopyClassifier:
    """
    Batch-classifies ad copy into Key Copy vs USP Copy using Claude.
    Groups items in batches of BATCH_SIZE to minimize API calls.
    """

    def __init__(self, api_key: str) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)

    async def classify_all(
        self,
        raw_items: list[RawAdData],
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> list[AdCopy]:
        """Classify all raw items and return AdCopy list with types assigned."""
        if not raw_items:
            return []

        results: list[AdCopy] = []
        batches = [
            raw_items[i : i + BATCH_SIZE]
            for i in range(0, len(raw_items), BATCH_SIZE)
        ]
        total_batches = len(batches)

        for batch_idx, batch in enumerate(batches):
            logger.info(
                "[classifier] Processing batch %d/%d (%d items)",
                batch_idx + 1, total_batches, len(batch),
            )
            classified = await self._classify_batch(batch)
            results.extend(classified)

            if progress_callback:
                progress_callback(batch_idx + 1, total_batches)

        return results

    async def _classify_batch(self, batch: list[RawAdData]) -> list[AdCopy]:
        """Send one batch to Claude and parse the structured response."""
        items_text = "\n".join(
            f"[{i}] 브랜드: {item.brand} | 제품: {item.product} | 카피: {item.copy_text}"
            for i, item in enumerate(batch)
        )
        user_msg = USER_PROMPT_TEMPLATE.format(count=len(batch), items=items_text)

        try:
            response = await self._client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_msg}],
            )
            raw_json = response.content[0].text.strip()
            classifications = json.loads(raw_json)
        except (json.JSONDecodeError, IndexError, anthropic.APIError) as exc:
            logger.error("[classifier] Batch classification failed: %s", exc)
            # Fallback: mark entire batch as UNKNOWN
            return [_to_ad_copy(item, CopyType.UNKNOWN, "") for item in batch]

        # Map index → classification result
        class_map: dict[int, dict] = {c["index"]: c for c in classifications if "index" in c}

        ad_copies: list[AdCopy] = []
        for i, item in enumerate(batch):
            c = class_map.get(i, {})
            copy_type = _parse_type(c.get("type", ""))
            reason = c.get("reason", "")
            ad_copies.append(_to_ad_copy(item, copy_type, reason))

        return ad_copies


# ------------------------------------------------------------------ #

def _parse_type(value: str) -> CopyType:
    v = (value or "").lower().strip()
    if v == "key":
        return CopyType.KEY
    if v == "usp":
        return CopyType.USP
    return CopyType.UNKNOWN


def _to_ad_copy(raw: RawAdData, copy_type: CopyType, reason: str) -> AdCopy:
    return AdCopy(
        source_site=raw.source_site,
        brand=raw.brand,
        product=raw.product,
        copy_text=raw.copy_text,
        copy_type=copy_type,
        classification_reason=reason,
        aired_date=raw.aired_date,
        source_url=raw.source_url,
    )
