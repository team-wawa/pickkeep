from typing import Optional

from fastapi import APIRouter, Depends

from app.auth import get_user_id
from app.request_schemas import AppointmentCreate
from app.routers.common import db_call, require_user
from app.services import manual_store
from app.services.action_response import to_action_detail
from app.services.manual_rows import appointment_rows

router = APIRouter()


@router.post("/appointments", status_code=201)
def create_appointment(body: AppointmentCreate, user_id: Optional[str] = Depends(get_user_id)):
    """약속 직접 등록. 원본(manual) 1개 + appointment 행동 1개. 알림은 기본 2시간 전.

    응답 {capture_id, actions: [행동 1건]} (행동 모양은 GET /captures/{id} 의 actions 와 같다)
    """
    uid = require_user(user_id)
    capture, actions = appointment_rows(body.model_dump(mode="json"), uid)
    saved = db_call("약속 저장", manual_store.save_capture_with_actions, capture, actions)
    return {"capture_id": capture["id"], "actions": [to_action_detail(a) for a in saved]}
