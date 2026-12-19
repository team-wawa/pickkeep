from typing import Optional

from fastapi import APIRouter, Depends

from app.auth import get_user_id
from app.request_schemas import ManualCaptureCreate
from app.routers.common import db_call, require_user
from app.services import manual_store
from app.services.action_response import to_action_detail
from app.services.manual_rows import manual_capture_rows

router = APIRouter()


@router.post("/captures/manual", status_code=201)
def create_manual_capture(body: ManualCaptureCreate, user_id: Optional[str] = Depends(get_user_id)):
    """AI 분석이 실패한 캡처를 직접 정리해서 저장. 원본(manual) 1개 + 할 일 여러 개 (최대 20개).

    응답 {capture_id, actions: [...]}. 보낸 image_path 는 저장하지 않는다 (PRD 12.5).
    """
    uid = require_user(user_id)
    capture, actions = manual_capture_rows(body.model_dump(mode="json"), uid)
    saved = db_call("직접 입력 저장", manual_store.save_capture_with_actions, capture, actions)
    return {"capture_id": capture["id"], "actions": [to_action_detail(a) for a in saved]}
