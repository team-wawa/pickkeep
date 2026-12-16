from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_user_id
from app.request_schemas import NOT_NULL_ACTION_FIELDS, NOT_NULL_CAPTURE_FIELDS, ActionCreate, CaptureUpdate
from app.routers.common import db_call, reject_nulls, require_user
from app.services import capture_store
from app.services.action_defaults import fill_lead_time
from app.services.action_response import to_action_detail, to_capture_detail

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


def _capture_detail(uid: str, capture_id: str) -> dict:
    row = db_call("원본을 불러오지", capture_store.get_capture, uid, capture_id)
    if row is None:
        raise HTTPException(404, "원본을 찾을 수 없어요.")
    return to_capture_detail(row, capture_store.image_url(row.get("image_path")))


@router.get("/captures/{capture_id}")
def get_capture(capture_id: UUID, user_id: Optional[str] = Depends(get_user_id)):
    """원본 + 행동 상세. 원본 이미지는 1시간 동안 열 수 있는 주소(image_url)로 보낸다."""
    uid = require_user(user_id)
    return _capture_detail(uid, str(capture_id))


@router.patch("/captures/{capture_id}")
def update_capture(
    capture_id: UUID,
    body: CaptureUpdate,
    user_id: Optional[str] = Depends(get_user_id),
):
    """원본 제목·설명·동네 수정. 예) {"title": "MT 공지"}. 응답은 GET /captures/{id} 와 같다."""
    uid = require_user(user_id)
    changes = body.changes()
    if not changes:
        raise HTTPException(400, "바꿀 내용을 보내 주세요.")
    reject_nulls(changes, NOT_NULL_CAPTURE_FIELDS)

    updated = db_call("원본을 고치지", capture_store.update_capture, uid, str(capture_id), changes)
    if not updated:
        raise HTTPException(404, "원본을 찾을 수 없어요.")
    return _capture_detail(uid, str(capture_id))


@router.delete("/captures/{capture_id}")
def delete_capture(capture_id: UUID, user_id: Optional[str] = Depends(get_user_id)):
    """원본 삭제. 행동·알림·공유 링크·공유 체크는 DB가 같이 지우고, Storage 이미지도 지운다."""
    uid = require_user(user_id)
    row = db_call("원본을 지우지", capture_store.delete_capture, uid, str(capture_id))
    if row is None:
        raise HTTPException(404, "원본을 찾을 수 없어요.")
    capture_store.remove_image(row.get("image_path"))
    return {"id": str(capture_id), "deleted": True}
