from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app import config
from app.auth import get_user_id
from app.services.action_response import to_action_response
from app.services.date_range import parse_range
from app.services.db import list_actions_in_range

router = APIRouter()


@router.get("/actions")
def list_actions(
    from_: str = Query(
        ..., alias="from", description="시작 시각 (포함). ISO 8601, 예: 2026-12-07T00:00:00+09:00"
    ),
    to: str = Query(..., description="끝 시각 (포함 안 함). ISO 8601"),
    user_id: Optional[str] = Depends(get_user_id),
):
    """내 행동 중 기간 안의 것을 날짜순으로 돌려준다. (홈 대시보드·캘린더 공용)

    날짜가 없는 행동(visit 등)은 포함하지 않는다.
    """
    try:
        start, end = parse_range(from_, to)
    except ValueError as e:
        raise HTTPException(400, str(e))

    # Supabase 설정이 없으면(키 없이 화면만 만들 때) 저장된 게 없으므로 빈 목록
    if not config.USE_DB or user_id is None:
        return []

    try:
        rows = list_actions_in_range(user_id, start, end)
    except Exception as e:
        raise HTTPException(500, f"일정을 불러오지 못했어요: {e}")
    return [to_action_response(row) for row in rows]
