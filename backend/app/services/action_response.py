"""행동 목록 응답 모양. 홈·캘린더가 쓰는 칸만 골라서 보낸다.

프론트에서는 frontend/src/api/actions.js 의 toAction() 이 이 모양을 화면용으로 바꾼다.
칸을 바꾸면 toAction() 과 PRD 12장도 같이 고친다.
"""

# 목록 화면에 보내는 칸 (근거 문장·AI 원본 같은 무거운 칸은 원본 상세 API에서)
ACTION_FIELDS = (
    "id",
    "capture_id",
    "action_type",
    "title",
    "datetime",
    "all_day",
    "location",
    "status",
    "notify_at",
    "lead_time_minutes",
    "confidence",
)


def to_action_response(row: dict) -> dict:
    """DB 행 1개 → 응답 1개. 캡처 제목은 captures.title 로 붙인다 (없으면 빈 문자열)."""
    item = {field: row.get(field) for field in ACTION_FIELDS}
    capture = row.get("captures") or {}
    item["captures"] = {"title": capture.get("title") or ""}
    return item


# 원본 상세·수정 응답에 더 보내는 칸 (프론트 toActionDetail() 이 읽는 칸)
DETAIL_FIELDS = (
    "evidence",
    "lead_time_reason",
    "quick_actions",
    "requirements",
    "edited_by_user",
    "capacity",
)


def to_action_detail(row: dict) -> dict:
    """DB 행 1개 → 상세 응답 1개 (목록 칸 + 근거 문장·실행 버튼 등)."""
    item = to_action_response(row)
    for field in DETAIL_FIELDS:
        item[field] = row.get(field)
    return item
