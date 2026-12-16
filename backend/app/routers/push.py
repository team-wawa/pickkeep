from fastapi import APIRouter, HTTPException

from app import config

router = APIRouter()


@router.get("/push-subscriptions/public-key")
def public_key():
    """브라우저가 구독할 때 쓰는 VAPID 공개 키. 공개 키라 로그인 없이 준다."""
    if not config.USE_PUSH:
        raise HTTPException(503, "서버에 웹 푸시 설정이 없어요. (backend/.env 의 VAPID 키 확인)")
    return {"public_key": config.VAPID_PUBLIC_KEY}
