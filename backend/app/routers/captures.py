from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_user_id
from app.request_schemas import NOT_NULL_ACTION_FIELDS, ActionCreate
from app.routers.common import db_call, reject_nulls, require_user
from app.services import capture_store
from app.services.action_defaults import fill_lead_time
from app.services.action_response import to_action_detail

router = APIRouter()


@router.post("/captures/{capture_id}/actions", status_code=201)
def create_action(
    capture_id: UUID,
    body: ActionCreate,
    user_id: Optional[str] = Depends(get_user_id),
):
    """원본에 행동 추가. 제목은 꼭, 나머지는 선택. 응답은 추가된 행동 1건."""
    uid = require_user(user_id)
    values = body.changes()
    values.setdefault("action_type", body.action_type)
    reject_nulls(values, NOT_NULL_ACTION_FIELDS)

    if not db_call("원본을 불러오지", capture_store.capture_exists, uid, str(capture_id)):
        raise HTTPException(404, "원본을 찾을 수 없어요.")

    # 사용자가 직접 넣은 행동: 기본은 "직접 수정함", 신뢰도 high
    values.setdefault("edited_by_user", True)
    values.setdefault("confidence", "high")
    fill_lead_time(values)
    row = {**values, "capture_id": str(capture_id), "user_id": uid}

    saved = db_call("행동을 추가하지", capture_store.insert_action, row)
    return to_action_detail(saved)
