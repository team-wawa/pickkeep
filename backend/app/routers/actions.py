from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app import config
from app.auth import get_user_id
from app.request_schemas import NOT_NULL_ACTION_FIELDS, ActionUpdate
from app.routers.common import db_call, reject_nulls, require_user
from app.services import capture_store
from app.services.action_defaults import fill_lead_time
from app.services.action_response import to_action_detail, to_action_response
from app.services.date_range import parse_range
from app.services.db import list_actions_in_range, list_undated_actions

router = APIRouter()

LIST_ERROR = "일정을 불러오지 못했어요. 잠시 후 다시 시도해 주세요."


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
        # DB 에러 원문은 로그에만 남기고 화면에는 짧은 안내만 (#116)
        print(f"[일정 조회 오류] {e}")
        raise HTTPException(500, LIST_ERROR)
    return [to_action_response(row) for row in rows]


@router.get("/actions/undated")
def list_undated(user_id: Optional[str] = Depends(get_user_id)):
    """내 행동 중 날짜가 없고 아직 끝내지 않은 것을 최근 순으로 돌려준다. (홈 "날짜 없는 할 일")

    장소의 "가보기"(visit)는 저장 장소 탭에서 보므로 포함하지 않는다.
    응답 모양은 GET /actions 와 같다.
    """
    if not config.USE_DB or user_id is None:
        return []

    try:
        rows = list_undated_actions(user_id)
    except Exception as e:
        print(f"[날짜 없는 일정 조회 오류] {e}")
        raise HTTPException(500, LIST_ERROR)
    return [to_action_response(row) for row in rows]


@router.patch("/actions/{action_id}")
def update_action(
    action_id: UUID,
    body: ActionUpdate,
    user_id: Optional[str] = Depends(get_user_id),
):
    """행동 수정·완료 체크. 바꿀 칸만 보낸다. 예) {"status": "done"}

    날짜나 알림 시점을 바꾸면 DB 트리거가 notify_at 을 다시 계산한다.
    날짜가 새로 생겼는데 알림 시점이 없으면 행동 종류별 기본값을 넣는다.
    """
    uid = require_user(user_id)
    changes = body.changes()
    if not changes:
        raise HTTPException(400, "바꿀 내용을 보내 주세요.")
    reject_nulls(changes, NOT_NULL_ACTION_FIELDS)

    current = db_call("행동을 불러오지", capture_store.get_action, uid, str(action_id))
    if current is None:
        raise HTTPException(404, "행동을 찾을 수 없어요.")

    fill_lead_time(changes, current)
    row = db_call("행동을 고치지", capture_store.update_action, uid, str(action_id), changes)
    if row is None:
        raise HTTPException(404, "행동을 찾을 수 없어요.")
    return to_action_detail(row)


@router.delete("/actions/{action_id}")
def delete_action(action_id: UUID, user_id: Optional[str] = Depends(get_user_id)):
    """행동 삭제. 알림(notify_at)은 행동과 같은 줄이라 같이 사라지고, 공유 체크도 DB가 같이 지운다."""
    uid = require_user(user_id)
    deleted = db_call("행동을 지우지", capture_store.delete_action, uid, str(action_id))
    if not deleted:
        raise HTTPException(404, "행동을 찾을 수 없어요.")
    # 프론트 apiFetch 가 응답을 JSON 으로 읽으므로 빈 응답 대신 JSON 을 돌려준다
    return {"id": str(action_id), "deleted": True}
