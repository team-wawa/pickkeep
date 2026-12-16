from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app import config
from app.auth import get_user_id
from app.push_schemas import PushSubscriptionCreate, PushSubscriptionDelete
from app.routers.common import db_call, require_user
from app.services import push_store

router = APIRouter()


@router.get("/push-subscriptions/public-key")
def public_key():
    """브라우저가 구독할 때 쓰는 VAPID 공개 키. 공개 키라 로그인 없이 준다."""
    if not config.USE_PUSH:
        raise HTTPException(503, "서버에 웹 푸시 설정이 없어요. (backend/.env 의 VAPID 키 확인)")
    return {"public_key": config.VAPID_PUBLIC_KEY}


@router.post("/push-subscriptions", status_code=201)
def subscribe(body: PushSubscriptionCreate, user_id: Optional[str] = Depends(get_user_id)):
    """웹 푸시 구독 등록 (또는 이메일만 등록). 같은 브라우저가 다시 보내면 덮어쓴다."""
    uid = require_user(user_id)
    if body.endpoint is not None:
        row = db_call(
            "알림 구독을 저장하",
            push_store.save_push_subscription,
            uid,
            body.endpoint,
            body.keys.model_dump(),
            body.email,
        )
    else:
        row = db_call("알림 이메일을 저장하", push_store.save_email_only, uid, body.email)
    return {"id": row.get("id"), "endpoint": row.get("endpoint"), "email": row.get("email")}


@router.delete("/push-subscriptions")
def unsubscribe(body: PushSubscriptionDelete, user_id: Optional[str] = Depends(get_user_id)):
    """알림 끄기. 이 브라우저(endpoint)의 구독을 지운다."""
    uid = require_user(user_id)
    deleted = db_call("알림 구독을 지우", push_store.delete_push_subscription, uid, body.endpoint)
    if not deleted:
        raise HTTPException(404, "구독을 찾을 수 없어요.")
    return {"endpoint": body.endpoint, "deleted": True}
